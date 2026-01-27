## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-05-23 - [Playwright Strict Mode]
**Learning:** Playwright's `get_by_role('button', name='Delete')` matched both the dialog action button and the session list button (aria-label="Delete session").
**Action:** Use `exact=True` or stricter locators when button labels share common words to prevent ambiguity errors in tests.
