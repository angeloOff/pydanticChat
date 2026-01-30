## 2024-05-23 - [Initial Assessment]
**Learning:** Found several accessibility gaps in `gui.py`: icon-only buttons missing ARIA labels, hover-only interactive elements.
**Action:** Prioritize fixing the "Delete Session" experience as it's the most problematic (hidden action).

## 2024-05-23 - [NiceGUI Accessibility]
**Learning:** NiceGUI's `ui.icon` is not keyboard focusable by default.
**Action:** Replace clickable icons with `ui.button` using `flat` and `round` props to maintain visual style while gaining accessibility benefits (focus, enter key support).

## 2024-05-24 - [Delete Confirmation]
**Learning:** Destructive actions like deleting a session were immediate, posing a data loss risk.
**Action:** Implemented a `ui.dialog` confirmation flow. Reused a single dialog instance updating a `nonlocal` state variable (`pending_delete_id`) to avoid creating multiple dialogs in the DOM.

## 2024-05-24 - [Startup Notifications]
**Learning:** Calling `ui.notify` inside `app.on_startup` or background initialization tasks fails because no client is connected contextually.
**Action:** Use `print` or logging for startup errors, or ensure notifications are dispatched to specific clients if applicable.
