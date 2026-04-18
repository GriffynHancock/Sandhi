# Development Notes

## Next Steps (Future Self)

- **Database Population**: The database needs to be populated with real/test data again. The routines feature currently relies on client-side state, but a backend persistence layer (table `routines`) exists in the schema and needs to be hooked up.
- **Backend Integration**: Start hooking up the `Comms` page functions (Queueing, Routine saving) to the actual `sandhi_cli` Python functions.
  - The frontend currently sends requests to `/api/queue`, verify this flow connects fully to the CLI logic.
  - Implement the "Save Routine" backend endpoint if it doesn't exist.
- **CLI Connection**: You haven't touched the `sandhi_cli` functions in about 20 hours of dev time. Re-familiarize with `sandhi_cli/` to ensure the frontend's "Preview & Send" and "Routines" logic aligns with the backend capabilities.
