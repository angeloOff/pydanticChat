## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-05-24 - [Destructive Action Confirmation]
**Learning:** Immediate destruction of data (like deleting sessions) without confirmation is a critical UX risk, even for simple lists.
**Action:** Always wrap destructive actions in a `ui.dialog` or confirmation step, ensuring buttons are clearly labeled "Delete" (destructive) and "Cancel".
