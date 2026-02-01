## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2026-02-01 - [NiceGUI Dialog Pattern]
**Learning:** Defining `ui.dialog` inside a loop or event handler creates multiple instances and potential memory/DOM leaks.
**Action:** Define dialogs once in the parent scope and use a state variable (e.g., `pending_delete_id`) to control which item is being acted upon.
