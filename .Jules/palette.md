## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2025-02-12 - [Delete Confirmation]
**Learning:** Destructive actions (like deleting a session) currently lack confirmation, leading to potential data loss. NiceGUI `ui.dialog` reuse requires careful state management with closure variables.
**Action:** Implemented a reusable confirmation dialog pattern using `nonlocal` state to intercept delete actions safely.
