## 2024-05-23 - [Dialog Scope Management]
**Learning:** Defining `ui.dialog` components inside container scopes (like `ui.left_drawer`) can lead to Z-index stacking context issues where the dialog appears behind the drawer or other overlays.
**Action:** Always define `ui.dialog` instances at the root level of the page function (or before entering other layout contexts) and populate/control them from within nested scopes using variable references.
