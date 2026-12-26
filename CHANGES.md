# Changes

Every fix, addition or adjustment: what it was, what changed, why, and what must not be broken.
Read the entries for an area before changing it. Newest first. Major choices are in `docs/FORK_DECISIONS.md`.

## 2026-12-26 — Tables: Hebrew tables start from the right

- **Was:** the first column was on the left in every language, in the editor, Word and PDF.
- **Changed:** a table that is mostly Hebrew starts from the right, rests against the right edge, and opens at its first column when it is wider than the screen. "Insert left/right" and "Move left/right" follow the screen.
- **Why:** a learner read Hebrew tables backwards.
- **Do not break:** the stored column order never changes, English tables stay as they were, and the editor and the exports ask the same `PinkhaTableDirectionPolicy`.
- **Tests:** `PinkhaTableDirectionPolicyTests`, `SimpleTableSubscriptionLifetimeTests`, `PinkhaPDFTableExportTests`, `PinkhaDOCXMixedDirectionTests`.
