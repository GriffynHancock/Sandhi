# Mobile Architecture Plan — Sandhi

**Status:** Planning
**Date:** 2026-04
**Scope:** Native-quality mobile experience for the Sandhi CRM

---

## 1. Recommendation: Progressive Web App (PWA) First

### Why PWA over React Native

| Factor | PWA | React Native |
|--------|-----|-------------|
| Code sharing with existing web app | ~95% reuse | ~30–50% |
| Build complexity | Low — single codebase | High — separate iOS/Android builds |
| Distribution | Direct URL, no App Store | App Store / Play Store required |
| Native feel | Good (with modern APIs) | Excellent |
| Camera / biometrics | Supported via Web APIs | Native SDK access |
| Offline support | Service Worker | Native SQLite |
| Push notifications | Web Push API (iOS 16.4+) | Full native push |
| Time to ship | 2–3 weeks | 8–12 weeks |

**Verdict:** Start with PWA. The Sandhi use case (practitioner CRM, mostly used at desk or in session) does not require native-only capabilities. Revisit React Native only if App Store presence becomes a business requirement.

---

## 2. PWA Implementation Plan

### Phase A — Foundation (1 week)

1. **Vite PWA Plugin**
   ```
   npm install vite-plugin-pwa workbox-window
   ```
   Configure in `vite.config.ts` with `injectRegister: 'auto'` and a precache manifest.

2. **Web App Manifest** (`public/manifest.json`)
   ```json
   {
     "name": "Sandhi",
     "short_name": "Sandhi",
     "theme_color": "#007acc",
     "background_color": "#1e1e1e",
     "display": "standalone",
     "orientation": "portrait-primary",
     "icons": [
       { "src": "/icon-192.png", "sizes": "192x192", "type": "image/png" },
       { "src": "/icon-512.png", "sizes": "512x512", "type": "image/png" }
     ]
   }
   ```

3. **Service Worker** (via Workbox)
   - Precache all static assets
   - Network-first for API calls (`/api/*`)
   - Cache-first for images
   - Background sync for booking creation when offline

4. **iOS Safari meta tags** in `index.html`:
   ```html
   <meta name="apple-mobile-web-app-capable" content="yes">
   <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
   ```

### Phase B — Mobile Layout (1–2 weeks)

#### Navigation Pattern
Replace the current desktop sidebar layout with a **bottom tab bar** on small screens:

```
[ Clients ] [ Bookings ] [ Comms ] [ Settings ]
```

Implementation approach: CSS media query breakpoint at `sm` (640px):
- `md:` prefix keeps desktop layout unchanged
- Below `sm`: fixed bottom nav, full-width panels, no sidebar

#### Key Screen Adaptations

| Screen | Desktop | Mobile |
|--------|---------|--------|
| Client list | Left sidebar | Full-screen list with search |
| Client profile | Right panel | Slide-in from bottom sheet |
| Bookings | Calendar grid | Month header + day list view |
| Comms | Event config table | Accordion cards |
| Booking sidebar | Right panel | Bottom sheet modal |

#### Bottom Sheet Component
Build a reusable `BottomSheet` component using the existing `Sheet` primitive from shadcn/ui:
- Slide up from bottom
- Drag-to-dismiss
- Backdrop overlay
- Snap to 50%, 90%, or full height

### Phase C — Touch Optimisation (1 week)

- **Minimum tap target:** 44×44pt on all interactive elements
- **Swipe gestures:** Left-swipe on client list items for quick actions (call, email, book)
- **Pull-to-refresh:** On client list and bookings calendar
- **Keyboard avoiding:** Scroll view adjusts when soft keyboard opens (use `visualViewport` API)
- **Long press:** Context menu on calendar events (Edit, Cancel, Reschedule)

---

## 3. Key Mobile Screens

### 3.1 Client List (Mobile)
```
┌─────────────────────────────┐
│ 🔍 Search clients...         │
├─────────────────────────────┤
│ Griffyn Hancock              │
│ ♈ Aries · Next: 12 May      │  ← tap → profile
├─────────────────────────────┤
│ Meena Sharma                 │
│ ♊ Gemini · 3 queued comms   │
└─────────────────────────────┘
         [ + New Client ]
```

### 3.2 Client Profile (Mobile)
Full-screen with sticky header (name + signs) and scrollable body:
- Photo + name + contact chips
- Upcoming bookings as horizontal scroll cards
- Queued comms as compact list
- Session chronicle as timeline

### 3.3 Bookings (Mobile)
- Month header with prev/next arrows
- Day-by-day list (not grid) for better readability
- FAB (+) to create new booking → bottom sheet

### 3.4 Comms (Mobile)
- Status bar (queued count) always visible
- Events as collapsible accordion rows (not wide table)
- "Review and Send" is a full-screen step flow (not carousel dialog)

---

## 4. Offline Strategy

| Data | Offline Behaviour |
|------|------------------|
| Client list | Cached via service worker (stale-while-revalidate) |
| Client profile | Cached per client on first view |
| Calendar appointments | Cached for current + adjacent months |
| Queue operations | Background sync — queue locally, sync when online |
| Chart images | Precached for known clients |

Use `localStorage` for a lightweight offline write queue:
```typescript
// Pseudo-code: offline booking creation
if (!navigator.onLine) {
  const pending = JSON.parse(localStorage.getItem('pendingBookings') || '[]');
  pending.push(bookingData);
  localStorage.setItem('pendingBookings', JSON.stringify(pending));
  // service worker background sync tag
  await registration.sync.register('sync-bookings');
}
```

---

## 5. API Contract (No Changes Required)

The existing FastAPI backend (`api_v2.py`) is already mobile-ready:
- All endpoints return JSON
- CORS is open (`allow_origins: ["*"]`)
- No session cookies (stateless)
- The only addition needed: WebSocket or Server-Sent Events for real-time notifications (Phase D, future)

---

## 6. Push Notifications (Future — Phase D)

When practitioners need to be notified of new bookings or queue processing results:

1. Browser Push API (`PushSubscription`) — works on iOS 16.4+ and all Android
2. Endpoint stored per device in a new `push_subscriptions` DB table
3. Backend sends via Web Push (`pywebpush` library) after queue processing or new booking

---

## 7. Timeline Summary

| Phase | Description | Duration |
|-------|-------------|----------|
| A | PWA foundation (manifest, service worker, icons) | 1 week |
| B | Mobile layout (bottom nav, responsive panels) | 1–2 weeks |
| C | Touch optimisation (gestures, targets, keyboard) | 1 week |
| D | Push notifications | 1 week (future) |

**Total to launch-ready mobile PWA:** ~3–4 weeks of frontend work.
