## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2026-02-03 - [Delete Confirmation Pattern]
**Learning:** Destructive actions like deleting a session must have a confirmation dialog to prevent accidental data loss. NiceGUI allows reusing a single dialog instance by updating a state variable (e.g., `pending_delete_id`) before opening it.
**Action:** Apply this pattern to all future delete actions to ensure safety and consistent UX.
