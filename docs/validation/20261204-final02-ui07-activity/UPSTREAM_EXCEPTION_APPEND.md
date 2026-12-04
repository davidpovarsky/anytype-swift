## 2026-12-04 — UI07 original activity sheet accessibility

Current owner authorization: the user requested complete original UI, localization and VoiceOver execution; root delegated this disjoint UI07 file. This is a source milestone, not acceptance.

- Original path: `Anytype/Sources/PresentationLayer/Modules/Chat/Activity/Views/ChatActivityRunSheetView.swift`.
- Protected586c98 / current3b0111ed / official upstream7f4faf14 preimage: `09ec669f8b1c2eda62e1239ea21bd8625aa0ca96`.
- Candidate: `db9e372eea4d6b3cc435b01514392be70fd0d476`.
- Exception: three additive native SwiftUI accessibility modifiers on the original private header/Menu/statusIcon composition. A downstream wrapper cannot label the private Menu or remove only its sibling decorative status glyph without replacing the original sheet, which this change avoids.
- Original behavior retained: all rendered text/layout/styles, Menu/Copy as JSON action, activity model/controller, announcement policy, reserved metadata filtering and raw user/JSON data.
- Localization retained: Workspace blob88765ebb byte-identical to202d; all616 Hebrew keys and existing Loc.more are preserved.
- Validation: exact three-hunk full-file inverse and source catalogue/placeholder identity; runtime compiled plurals, VoiceOver, bidi and UI are NOT_RUN. Evidence: `docs/validation/20261204-final02-ui07-activity/`.
- Rollback: remove only the three documented modifier additions, restoring the exact original4375-byte file. Preserve other owners' later source changes.
