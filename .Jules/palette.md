## 2024-05-23 - [Delete Confirmation]
**Learning:** Destructive actions like "Delete Session" were too easy to trigger accidentally (one click).
**Action:** Implemented a standard confirmation dialog pattern using `ui.dialog` at the root level to prevent clipping issues, and used a state variable to track the target ID.
