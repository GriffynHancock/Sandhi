# Plan: Session Notes — titled, tagged, markdown, collapsible timeline

## Context / outcome

Today `client.sessions` is an append-only string array (`{date, notes}`) rendered by `SessionTimeline`. The user wants the "Session Notes" section to behave like a structured journal:

- **Add** via a **+** button → opens a dropdown menu listing the client's past sessions (from `appointments` table) as a date-ordered timeline. Clicking one inserts a new Session Note pre-filled with that session's date.
- Each Session Note has fields: **Title** (text), **Date** (prefilled, editable), **Tags** (chip input), **Summary** (markdown textarea).
- Top-right of each note: **tick** while editing (click to save → switches to **pencil** at rest). Pencil click re-enters edit.
- Notes are **collapsible individually**; all start collapsed **except the most-recent**. Collapse state persists per-note via `sessionStorage` (flushed on app close, matches the Section convention).
- Collapsed header shows: title · date · tags.
- Ordered chronologically (newest first).

## Data model

Existing `clients.sessions` is TEXT(JSON array). Extend each element to `{ id, date, title, tags: string[], summary_md }`. Backward compat: old `{date, notes}` shape auto-migrated on read → `{id: uuid, date, title: "", tags: [], summary_md: notes}`.

Store on the client profile JSON, not a new table — keeps bind-mounted `uploads/` and `sandhi.db` the only persistent surfaces, matches the rest of the app.

## File map

| File | Change |
|------|--------|
| `sandhi_cli/api_v2.py` | New endpoints: `GET /api/clients/{id}/session-candidates` (past appointments for the + menu), `POST /api/clients/{id}/sessions` (append note), `PATCH /api/clients/{id}/sessions/{note_id}` (edit), `DELETE .../sessions/{note_id}` (remove). All persist into `clients.sessions` JSON. Migrate legacy shape on read. |
| `Sandhi UI/src/types/client.ts` | Replace `Session` interface with `{ id, date, title, tags, summary_md }`. |
| `Sandhi UI/src/lib/api.ts` | Add `fetchSessionCandidates`, `createSessionNote`, `updateSessionNote`, `deleteSessionNote`. |
| `Sandhi UI/src/components/SessionTimeline.tsx` | Full rewrite → renders list of `<SessionNote>` cards; parent receives `clientId`, `notes[]`, `onChange`. |
| `Sandhi UI/src/components/SessionNote.tsx` (new) | Single note card with collapse/expand, tick↔pencil toggle, markdown textarea, tag chips. Uses `useSessionBool("session.<id>.open", isMostRecent)`. |
| `Sandhi UI/src/components/SessionPicker.tsx` (new) | Dropdown/popover triggered by + button. Lists candidate appointments. Click → calls `createSessionNote(clientId, {date: apt.datetime, title: "", tags: [], summary_md: ""})`. |
| `Sandhi UI/src/components/ClientProfile.tsx` | Swap `<SessionTimeline sessions=...>` → `<SessionTimeline clientId notes onChange={refresh}>`. Put + button in `<Section right={...}>` slot. |
| `package.json` | Add `react-markdown` (render) + `remark-gfm` (tables/autolinks). Keep it minimal — one dep. |

## Architecture decisions

- **Markdown rendering**: `react-markdown` + `remark-gfm`. Edit mode = `<textarea>` + live preview toggle (keeps it simple; no WYSIWYG). Industry-standard pair.
- **No session-level auth**: matches rest of app (single-user local).
- **Tag input**: comma or Enter to commit a chip; Backspace on empty input deletes last chip. Plain array of strings. No global tag registry (yet — can derive from existing notes for autocomplete later).
- **Collapse state**: `sessionStorage` keyed by note `id`. Flushed on app close per user's earlier preference.
- **Candidates menu**: `GET /api/clients/{id}/session-candidates` returns past appointments not yet linked to a session note (match by date). Limits to 50 most recent. Sort desc.
- **Optimistic UI on edit/save**: PATCH then refresh on success; on failure, revert draft.

## Implementation steps

1. **Backend types + migration-on-read**
   - `_normalize_sessions(raw: list) -> list` helper: for each entry, if missing `id` add `uuid4().hex`; if has `notes` but not `summary_md`, alias; default `title="" tags=[]`. Apply in `format_client_dict`.
   - New endpoints (all operate on `clients.sessions` JSON):
     - `GET /api/clients/{id}/session-candidates` — `SELECT datetime, service_type, location FROM appointments WHERE client_id=? AND datetime < now ORDER BY datetime DESC LIMIT 50`, filter out dates already used in existing notes.
     - `POST /api/clients/{id}/sessions` body `{date, title?, tags?, summary_md?}` → append, return created note.
     - `PATCH /api/clients/{id}/sessions/{note_id}` → merge fields.
     - `DELETE /api/clients/{id}/sessions/{note_id}` → remove.

2. **Frontend types + api**
   - Update `Session` type; update `api.ts` with 4 new functions.

3. **`SessionNote` component**
   - Props: `note`, `isMostRecent`, `onSave(patch)`, `onDelete()`.
   - State: `editing`, `draft` (title/date/tags/summary_md).
   - Collapsed view: `▸ title · date · #tag #tag` (single row, truncate).
   - Expanded view: header row with date/title/tags inputs (readonly unless editing) + markdown area.
     - Rest mode: render `summary_md` with `react-markdown`; top-right pencil.
     - Edit mode: `<textarea>` + tick (save) + X (cancel).
   - Collapse persists via `useSessionBool("session." + note.id, isMostRecent)`.

4. **`SessionPicker` component**
   - Trigger = `<Plus>` button (passed into Section `right`).
   - On open: fetch candidates. Render vertical timeline: `{date}  {service_type}  {location}`.
   - Click row → `createSessionNote(clientId, {date: row.datetime})` → close menu → parent refetches.

5. **Rewrite `SessionTimeline`**
   - Receives `clientId`, `notes`, `onChange`. Sort notes desc by date. Render stack of `<SessionNote>` with `isMostRecent={idx === 0}`.
   - Empty state: "No session notes yet — press + to add."

6. **Wire into `ClientProfile`**
   - Inside `<Section id="sessions" title="Session Notes" right={<SessionPicker clientId={client.id} onCreate={refresh} />}>`, render `<SessionTimeline clientId={client.id} notes={client.sessions} onChange={onClientUpdated}/>`.

7. **Deps**
   - `npm install react-markdown remark-gfm` in `Sandhi UI/`.

## Verification

1. Click + on a client with past bookings → dropdown lists those dates; older first at bottom.
2. Click one → new Session Note appears at top, expanded, with that date prefilled. Title & summary empty, tag input empty.
3. Write markdown `## H2\n- a\n- b` in summary → tick → renders formatted; header shows pencil.
4. Click pencil → re-enters edit; change title; tick → header updates.
5. Add tags "moon,work" → chips appear; Backspace removes last.
6. Reload the page (same tab) → collapse state + all fields persist. Close tab, reopen → collapse reset (sessionStorage gone) but content still there (DB).
7. Add a 2nd note → the new one becomes expanded, the prior one auto-collapses to header row.
8. DELETE → note vanishes; refresh shows it stays gone.
9. Old clients with legacy `{date, notes}` shape still render — migration-on-read gave them ids + migrated `notes → summary_md`.

## Out of scope

- Rich-text WYSIWYG.
- Tag autocomplete / global tag index.
- Search across notes.
- Linking notes ↔ specific past transit events.
- Attachments on notes.

---

Ready to execute on approval.
