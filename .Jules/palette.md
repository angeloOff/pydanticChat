## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-05-24 - [Testing Dialogs]
**Learning:** NiceGUI dialogs use a backdrop that intercepts pointer events, causing Playwright to fail if it tries to click elements "behind" the dialog (even if ambiguously selected).
**Action:** When testing dialogs, always scope locators to the dialog container (e.g., `.q-dialog button`) to ensure the correct element is targeted and interaction is possible.
