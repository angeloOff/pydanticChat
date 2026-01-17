## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-05-24 - [Destructive Action Safety]
**Learning:** NiceGUI interactions are immediate by default; accidental clicks on destructive actions (like delete) cause instant data loss.
**Action:** Always implement a confirmation dialog for destructive actions using `ui.dialog` and `nonlocal` state management to intercept the event.
