## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-05-24 - [Delete Confirmation]
**Learning:** Destructive actions like "Delete Session" were instantaneous, leading to potential data loss. NiceGUI dialogs are easy to implement but require careful state management (using `nonlocal`) when defined within closures.
**Action:** Implemented a reusable confirmation dialog pattern. Future destructive actions should reuse this pattern: define dialog once, set pending state, open dialog, perform action on confirm.
