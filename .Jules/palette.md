## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-05-23 - [Destructive Action Safety]
**Learning:** The "Delete Session" button was immediate and hidden (hover-only), risking accidental data loss.
**Action:** Implemented a confirmation dialog (`ui.dialog`) using the `bg-slate-800` dark theme pattern to match the app, ensuring user intent before deletion.
