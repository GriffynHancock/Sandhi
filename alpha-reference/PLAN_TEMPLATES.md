# Template Strategy Plan — Sandhi Communications

**Status:** Planning
**Date:** 2026-04
**Scope:** Message template system for astrological communications

---

## 1. Current State

Templates are currently referenced by ID strings (`saturn-return-1`, `good-omen-1`, etc.) in the event configuration, but the actual template content is stored in the database and rendered server-side via the queue workflow. The frontend shows template names as labels but cannot preview or edit content.

**Gap:** No template editor, no preview in-situ, no personalization variable browser.

---

## 2. Industry Standard Approaches

### 2.1 Email Template Formats

| Format | Description | Best For |
|--------|-------------|---------|
| **HTML with inline styles** | Plain HTML, maximum compatibility | Simple transactional email |
| **MJML** | Responsive email markup language, compiles to HTML | Rich marketing email |
| **Handlebars / Mustache** | Logic-less template syntax with `{{variable}}` | Personalization-heavy content |
| **Jinja2** | Python-native, supports conditionals and loops | Complex server-side rendering |
| **Markdown → HTML** | Simple authoring, convert to HTML on send | Practitioner-authored content |

**Recommendation for Sandhi:** **Jinja2 + Markdown hybrid**
- Template bodies written in Markdown (easy for non-technical practitioners)
- Jinja2 syntax for variable interpolation: `{{ client.name }}`, `{{ event.date }}`
- Rendered server-side to HTML before sending
- Python backend already has Jinja2 available

### 2.2 SMS Templates
SMS templates must be:
- Under 160 characters (single SMS) or explicitly marked as multi-part
- No HTML
- Carrier-safe characters (avoid smart quotes, em-dashes)
- Include opt-out instruction: "Reply STOP to unsubscribe"

---

## 3. Template Architecture

### 3.1 Database Schema Addition

```sql
CREATE TABLE IF NOT EXISTS templates (
    id              TEXT PRIMARY KEY,          -- e.g. 'saturn-return-1'
    name            TEXT NOT NULL,             -- Display name
    category        TEXT NOT NULL,             -- 'astrological', 'reminder', 'custom'
    channel         TEXT NOT NULL DEFAULT 'email', -- 'email', 'sms', 'both'
    subject         TEXT,                      -- Email subject (supports variables)
    body_markdown   TEXT NOT NULL,             -- Markdown body (Jinja2 variables)
    body_sms        TEXT,                      -- Optional SMS version
    variables       TEXT,                      -- JSON array of variable names used
    is_system       INTEGER DEFAULT 0,         -- System templates cannot be deleted
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);
```

### 3.2 Available Personalization Variables

**Client variables:**
```
{{ client.name }}          → "Griffyn Hancock"
{{ client.first_name }}    → "Griffyn"
{{ client.sun_sign }}      → "Scorpio"
{{ client.moon_sign }}     → "Pisces"
{{ client.ascendant }}     → "Cancer"
{{ client.birth_place }}   → "Melbourne, Australia"
```

**Event variables:**
```
{{ event.planet }}         → "Saturn"
{{ event.operator }}       → "Returns to"
{{ event.target }}         → "natal position"
{{ event.date }}           → "12 May 2026"
{{ event.date_long }}      → "Tuesday, 12 May 2026"
{{ event.days_away }}      → "47"
```

**Session/Booking variables (future):**
```
{{ booking.date }}
{{ booking.time }}
{{ booking.location }}
{{ practitioner.name }}
```

---

## 4. Pre-Made Template Library

### 4.1 Astrological Events (Priority — already in system)

| Template ID | Name | Trigger |
|-------------|------|---------|
| `saturn-return-1` | Saturn Return | Saturn returns to natal Saturn |
| `sade-sati-1` | Sade Sati | Saturn enters/transits Moon sign ±1 |
| `jupiter-return-1` | Jupiter Return | Jupiter returns to natal Jupiter |
| `solar-return-1` | Solar Return | Sun returns to natal position (birthday) |
| `lunar-return-1` | Lunar Return | Moon returns to natal Moon |
| `mercury-retrograde-1` | Mercury Retrograde Alert | Mercury goes retrograde |
| `eclipse-1` | Eclipse Message | Solar/Lunar eclipse in client's sign |
| `mars-activation-1` | Mars Activation | Mars transits natal Mars or Ascendant |

### 4.2 Astrological Themes

| Template ID | Name | Content Theme |
|-------------|------|---------------|
| `good-omen-1` | Good Omen | Benefic transit encouragement |
| `bad-omen-1` | Challenge Period | Malefic transit, grounding guidance |
| `transformation-1` | Transformation | Pluto/Scorpio themes |
| `blocked-energy-1` | Blocked Energy | Square/opposition aspects |
| `marriage-1` | Marriage Window | Venus/7th house transits |
| `business-1` | Business Window | Jupiter/10th house transits |

### 4.3 Relationship Reminders (New Category)

| Template ID | Name | When |
|-------------|------|------|
| `pre-session-24h` | Session Reminder | 24 hours before appointment |
| `post-session-followup` | Post-Session Follow-up | 48 hours after appointment |
| `birthday-greeting` | Solar Return Greeting | Day of client birthday |
| `check-in-3month` | Quarterly Check-in | 3 months since last session |

### 4.4 Example Template: Saturn Return

**Subject:** `Your Saturn Return Approaches, {{ client.first_name }}`

**Body (Markdown with Jinja2):**

```markdown
Dear {{ client.first_name }},

The cosmos has marked a significant threshold in your journey.

On **{{ event.date_long }}**, Saturn completes its ~29-year orbit and returns
to the exact position it held at the moment of your birth — your **Saturn Return**.

This is one of astrology's most profound initiatory passages. The ringed planet
asks you to audit everything: your commitments, your structures, your sense of
authority. What you have built on solid ground will strengthen. What was built
on illusion will require renegotiation.

**{{ event.days_away }} days remain** until this threshold. This is a window for
intention-setting, for releasing what no longer serves, and for stepping into
the next chapter of your story with clarity and purpose.

I am holding space for your journey.

With cosmic regards,
{{ practitioner.name }}

---
*Sandhi Astrological Consultancy · Reply STOP to unsubscribe*
```

---

## 5. Template Editor UI

### 5.1 Location
Add a "Templates" section accessible from the Comms page header (alongside Routines, Queue Browser, Test Send).

### 5.2 Editor Features
- **Template list** with category filter tabs (All, Astrological, Reminders, Custom)
- **Split-pane editor:** Left = Markdown source, Right = rendered preview
- **Variable picker:** Click to insert `{{ variable }}` tokens into cursor position
- **System/custom distinction:** System templates show as read-only with "Duplicate to Edit" option
- **SMS preview toggle:** Switch between email and SMS view
- **Save / Publish** workflow

### 5.3 Variable Resolution Preview
When editing, allow entering test values:
```
client.name = "Test Client"
client.sun_sign = "Leo"
event.date = "15 Jun 2026"
```
and see the template rendered with those values.

### 5.4 Technology Stack
- Editor: `react-simplemde-editor` (Markdown) or CodeMirror for syntax highlighting
- Preview: `marked` (MD to HTML) + `DOMPurify` (sanitize)
- Jinja2 variable highlighting: regex-based token detection

---

## 6. Backend Rendering

### 6.1 Python Rendering Pipeline

```python
from jinja2 import Environment, BaseLoader
import markdown

def render_template(template_id: str, client: dict, event: dict) -> dict:
    """Renders a template with client and event context."""
    tpl = get_template_from_db(template_id)

    # Build Jinja2 context
    context = {
        'client': {
            'name': client['name'],
            'first_name': client['name'].split()[0],
            'sun_sign': client.get('solarSign', ''),
            'moon_sign': client.get('lunarSign', ''),
            'ascendant': client.get('natalSign', ''),
        },
        'event': {
            'planet': event['planet'],
            'date': format_date(event['event_date']),
            'date_long': format_date_long(event['event_date']),
            'days_away': days_until(event['event_date']),
        }
    }

    # Render Jinja2 → Markdown → HTML
    env = Environment(loader=BaseLoader())
    md_rendered = env.from_string(tpl['body_markdown']).render(context)
    html_body = markdown.markdown(md_rendered)

    # Render subject
    subject = env.from_string(tpl['subject']).render(context)

    return {
        'subject': subject,
        'html_body': html_body,
        'text_body': md_rendered,  # Plain text fallback
        'sms_body': env.from_string(tpl.get('body_sms', '')).render(context) if tpl.get('body_sms') else None
    }
```

---

## 7. Migration Plan for Existing Templates

Current templates are hardcoded in `workflow.py`. Steps to migrate:

1. **Create `templates` table** (migration `003_templates.sql`)
2. **Seed system templates** from current hardcoded strings
3. **Update `workflow.py`** to call `render_template()` from DB instead of inline strings
4. **Add `/api/templates` CRUD endpoints** (GET list, GET by ID, POST create, PATCH update, DELETE)
5. **Build frontend Template Editor** (see Section 5)

---

## 8. Timeline

| Task | Effort |
|------|--------|
| DB schema + migration | 0.5 day |
| Seed existing templates into DB | 0.5 day |
| Backend render pipeline | 1 day |
| API endpoints (CRUD) | 1 day |
| Frontend template list + viewer | 1 day |
| Frontend template editor | 2 days |
| Variable preview system | 1 day |
| **Total** | **~7 days** |
