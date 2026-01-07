## 2026-01-07 - Confirmation Dialog Pattern
**Learning:** Destructive actions in NiceGUI should use a single reusable `ui.dialog` instance defined at the root of the page scope. Instead of creating new dialogs or adding listeners dynamically, use a state variable (e.g., `pending_delete_id`) to track the context.
**Action:** For future destructive actions, copy the `confirm_delete_action` pattern used in `gui.py` which cleanly separates the UI component from the dynamic data it acts upon.
