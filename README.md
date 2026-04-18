# Sandhi

A practice-management CRM for solo astrological practitioners — Vedic, Western, and hybrid. Manages clients, bookings, and astrologically-timed client communications, with a primary focus on **proving warm-client lift** for the working astrologer.

This repo holds the **rewrite-MVP** of Sandhi. The previous alpha (which proved the engine + UI patterns) lives untouched in [`alpha-reference/`](./alpha-reference/) for reference.

---

## Repo layout

```
Sandhi/
├── docs/                    # Specs, plans, decisions — current project
│   └── superpowers/
│       ├── specs/
│       │   ├── 2026-04-16-sandhi-rebuild-design.md   # V1 vision spec (aspirational)
│       │   └── 2026-04-17-sandhi-mvp-design.md       # MVP spec (what we're building first)
│       └── plans/                                     # implementation plans (added per phase)
│
├── alpha-reference/         # OLD — frozen alpha codebase, kept for reference only
│                            #       Do not modify. New code goes at root.
│
└── README.md                # This file
```

`src/`, `tests/`, `migrations/`, etc. for the new MVP get created at root during the build sequence (see §11 of the MVP spec).

---

## Branches

| Branch | Purpose |
|---|---|
| `main` | Canonical specs + alpha-reference. Reflects "what the project IS right now." |
| `mvp` | Active MVP build. Phase 0+ code lands here. Merges back to `main` when MVP ships. |
| `aspirational` | Marker branch for V1-vision feature work, branched from `main`. Quiet until MVP is shipped. |

---

## Status

- ✅ V1 vision spec written and committed (`2026-04-16-sandhi-rebuild-design.md`)
- ✅ MVP spec written, reviewed, and committed (`2026-04-17-sandhi-mvp-design.md`)
- ⏳ Implementation plan (next: writing-plans skill turns the MVP spec into a phased build plan)
- ⏳ Phase 0 packaging spike

---

## What "MVP" means here

The MVP is a single-machine desktop app shipped via white-glove install to ≤5 Australian pilot astrologers. Its only job is to answer one question:

> **Does Sandhi reduce churn and help astrologers triage their clients for upsell?**

Everything not strictly necessary to answer that question is deferred to V1. Read the [MVP spec](./docs/superpowers/specs/2026-04-17-sandhi-mvp-design.md) for the full scope.

---

## License

TBD — pilot phase is private.
