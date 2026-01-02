## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-10-27 - [Destructive Action Safety]
**Learning:** Users can accidentally delete sessions because the delete button triggers immediately.
**Action:** Implemented a reusable `confirm_delete_dialog` pattern using `ui.dialog` at the root level. This ensures destructive actions always require explicit confirmation, following standard UX safety patterns.
