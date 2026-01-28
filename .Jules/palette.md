## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-05-24 - [Destructive Action Confirmation]
**Learning:** Immediate destructive actions (like delete) on hover-revealed buttons are prone to accidental clicks and poor UX.
**Action:** Implement confirmation dialogs for all destructive actions using a shared `ui.dialog` component to maintain performance and consistency.
