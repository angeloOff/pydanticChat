## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-05-23 - [Destructive Action Confirmation]
**Learning:** Immediate deletion of user data without confirmation is a critical UX failure, especially for "history" items which users may treat as a permanent log.
**Action:** Implemented a reusable confirmation dialog pattern using `ui.dialog`. Key pattern: Define dialog once in parent scope, update state variable (session ID) on trigger, then open.
