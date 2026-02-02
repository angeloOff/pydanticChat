## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-05-24 - [Destructive Actions]
**Learning:** Destructive actions (like deleting data) must never happen immediately on click.
**Action:** Implement confirmation dialogs for all delete operations. For NiceGUI, define a single `ui.dialog` instance at the page root/container level and update its state dynamically to avoid DOM memory leaks from creating dialogs inside loops.
