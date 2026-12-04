# Original note unlink permission in both engine consumers

Date: 2026-12-04. Source base: `440c5d5664e9cb03827e5496dc0c34c815a12e52`.
Task: https://app.asana.com/1/1219597879016953/project/1219604672449660/task/1221155238503899

## Product change

Both original Notes projections now pass `PresentedNote.spaceReference?.canUnlink ?? true` into the additive `TorahInspectorNote.canDelete` initializer. Linked-document rows retain their existing source-specific permission instead of inheriting the legacy default. Original local rows keep their existing behavior.

The Heart projection uses `TorahSpaceNoteReference.canUnlink`, which requires the original document capability and context-only source associations. The Any projection uses `AnyTorahSpaceNoteReference.canUnlink`, retaining its canonical and native compound-carrier checks. Neither consumer derives permission from a display tag or changes an identifier, source association, note body, repository mutation, or host authorization check.

## Coherent dependency and ownership

The additive initializer is published in original TorahInspectorKit commit `0ab744a41e9179550caab4b5d3e44d22d3931c79`, tree `f230fccb32a2f08d157c4896bf8311d4d1632546`. A later qualified successor containing that API may be selected by the original producer.

That Kit leaf preserves the original four-argument initializer function and guards the original menu and callback using both row capability and the installed host handler. Its actual full Core/UI build and five focused native methods / seven cases passed. The raw log and separately disclosed post-test receipt-wrapper error are retained in the Kit commit; its missing persisted child exit was not invented.

This dependent consumer leaf must be adopted together with the qualified original Kit Core/UI graph. Original producer intake is tracked at https://app.asana.com/1/1219597879016953/project/1219604672449660/task/1221155239678734. No active package pin, SDK producer, original editor, Journal or T7 transaction source was changed here. The existing `TORAH_INSPECTOR_KIT_ROOT` validation route is available for exact original source intake.

The private publication branch carries a reviewable dependent change. It does not move the shared integration branch or certify the current App. The original producer and integration owner retain their live jobs and files.

## Verification

Both complete changed Swift source files passed the real Xcode 27.0 / Apple Swift 6.4 grammar parser on Mac2 at 2026-12-04T03:33:52Z. Each source SHA-256 was verified before parsing. The unchanged raw `grammar-receipt.json` records both commands, exit codes zero, toolchain, host and timestamps. Receipt SHA-256: `a6aec1b09f0913084baee0250f3e9277a65b2a7036e962ab75c121ab0ec939c2`.

`git diff --check` passed. Root independently reviewed the original canonical/native `canUnlink` definitions, both mutation authorization guards, the exact Kit production changes, regression tests and native output. The two consumer source edits comprise four inserted lines and two removed lines.

Grammar parsing is not target compilation or runtime acceptance. Actual current App typechecking, original native menus, save/reopen, physical-device interaction and the release gates remain open. The focused Kit permission suite was reused without an unchanged duplicate run.

## Existing source provenance row

The existing Heart Notes row in `docs/any-engine-port/SOURCE_REFACTOR_MAP.json` now pins the actual dependent adapter blob `d9aca78ef33309aa007be366a2b0f32dbacc31af`. Only that row changed: its historical baseline, reason prefix and prior validation entries remain, and all other rows and top-level metadata are identical. This dependent-branch refresh is not installed in the shared branch before coherent consumer adoption. Original Kit successor `6316c2ddd89c98a363508df3c1723c93f9bea25f` also contains the independently reviewed Notes invalidation fix; its five methods / twelve native cases passed. No previously completed test was rerun for metadata.
