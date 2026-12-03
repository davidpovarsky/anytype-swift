# FINAL02 RTL and native navigation acceptance handoff

This packet follows the master mapping task `1221014094580415`. The linked JSON was read in full, including all 15 VIS observations, UI-01–UI-07, A–L, 1,683 PresentationLayer paths and the 65 UI methods. The original capture set is historical observation evidence, not a runtime pass for the current candidate.

## Source provenance and completed changes

- `202d977d536f23aa90cf691c530ec26b510570cd` is an ancestor of the verified `dfed8b31e11e0358d8199032fb2fc2fc14a541ac` continuation (ahead 9, behind 0). Its UI-02 and 18-key localization changes were retained, not implemented again.
- Workspace catalog blob `88765ebbd7b5f66cbfa3746235c5d7922c73fb36` contains Hebrew for all 616 keys. The 18 added keys are Chat.Activity keys; **HE18 is not a numbered acceptance gate series**.
- UI-04 source commit `2d9dd1a45bdfe9b21cbf5209e75331a978153c11` places the original text row's leading content group and marker according to paragraph content direction while preserving manual alignment, outer app direction, active IME and original context-free behavior. No alternate editor or Home was added.
- Public navigation source commit `302960f9148519905f2a26315d5ace87fc298e08` observes the UIKit edge recognizer and iOS 26+ content recognizer, preserves UIKit delegates/targets and removes the private transition selector. Pre-26 content-swipe parity is not established.

## Current runtime gates from the actual audit

| ID | Remaining acceptance |
| --- | --- |
| UI-01 | The original property-name alignment fix is integrated in shared c2ab. Root still runs the original PropertyBlockNameAlignmentTests (2 methods / 3 cases), checking actual UILabel paragraph alignment and rendered glyph margins as well as original 40-percent columns, RTL/LTR, values and reuse. A genuine UILabel API probe resolves the attributed-text replacement/equality-guard concern, but does not accept the full row or original App. |
| UI-02 | Existing source must be accepted at runtime for English/Hebrew/mixed title, heading and paragraph blocks; empty-block app fallback; explicit left/center/right alignment; composition; persistence and reopening. |
| UI-03 | Establish the same serialized quote block in original and candidate. Inspect rule frame, visibility, clipping, color and reuse in both directions. Source contains the quote marker; no absent-rule root cause is yet established by historical screenshots. The pending native component case would provide component evidence only. |
| UI-04 | Opposite app/content direction for original numbers/bullets/quote/checkbox/toggle, nesting, wrapped continuation, indentation, caret and selection. Original requested range is 1–100; the added component explicitly checks the wide marker 100 and the other native marker styles, not all runtime list fixtures. |
| UI-05 | Determine whether Tag/Page strings are UI, seeded schema/type names, template content or editable object data. Never translate user values automatically. |
| UI-06 | Equal serialized blocks/comments, viewport, scale and scroll position are required to diagnose spacing/counters. User annotation and the black stroke visible in both historical captures are not accepted as a candidate-only defect. |
| UI-07 | Exercise actual Chat.Activity display, substitutions, plural forms, Hebrew/English bidi and VoiceOver with the already integrated 18 translations. There is no existing dedicated Chat.Activity test selector in the audited 65 methods. |

Navigation mirroring, bottom-toolbar mirroring and the visible gray callout are distinct VIS observations, not automatic regressions. Anytype's original Home/navigation is retained. Native public-gesture ownership component checks do not establish touch-driven hidden-bar gesture eligibility.

## Existing and affected test selection

`original-focus-selection.json` contains the exact retained 22 methods and their 34 argument cases from `TextBlockFocusLifecycleTests.swift`. Its current SHA-256 `2b1d3dbe3ad8c1e6e262eeea15a99e0c292dd693118f926c893f7bf9dfc8ac0b` matches the existing `focus_lifecycle_profile.py` source pin. Helpers are not counted as methods.

Changed or runtime-unaccepted component selections supplied to root:

- `PinkhaParagraphContentDirectionTests`: 3 methods / 5 argument cases, new UI-04 checks.
- `PinkhaTextBlockLeadingMarkerAdapterTests`: 5 methods / 12 cases, including updated physical marker expectations.
- `PinkhaTextBlockLeadingMarkerTests`: 2 methods / 4 cases, retained original marker rendering.
- `PinkhaTextDirectionUIKitAdapterTests`: 17 original methods, source from the integrated UI-02 behavior still needs actual UIKit acceptance.
- `PinkhaNavigationGestureBridgeTests`: all 3 original selector names actually passed on Mac1, iPhone18Pro Simulator/iOS27.0, Xcode27.0, at exact source `302960f9`. Immutable receipt `8d084ab515038296b8074e41af94bdb73e8924bf` records 3/3, zero failures/skips, both prior Mac2 failures and verified encrypted archive/restore. Reuse this accepted component result while source inputs remain equal; do not replay it as a substitute for real interactive gestures.

The separate genuine UILabel API probe passed 1 selected method with English and pointed-Hebrew fixtures, resolving only the UI01 equality-guard question. Receipt `368376dca0dbd1a5e685c3acd4b1cca2803eff02` preserves exact source, host, raw result/log hashes and native glyph observations. Full property-row/App acceptance remains NOT_RUN. Its local archive restored all 64 records; remote offload remains quota-blocked with all originals retained. This archive limitation does not apply to the separately verified native navigation archive.

Original app preparation and UI4 remain unchanged:

1. `AnytypeTests/PinkhaStage1AcceptancePreparationTests/prepareRealApplicationState()`
2. `PinkhaStage1AcceptanceUITests/PinkhaStage1AcceptanceUITests/testAppWideDirectionPersistenceAndInteractiveBack`
3. `PinkhaStage1AcceptanceUITests/PinkhaStage1AcceptanceUITests/testMultiBlockEnterCreationAndTypingLifecycle`
4. `PinkhaStage1AcceptanceUITests/PinkhaStage1AcceptanceUITests/testDocumentSourcesEntryOpensExistingSearch`
5. `PinkhaStage1AcceptanceUITests/PinkhaStage1AcceptanceUITests/testUnifiedEngineSwitchRetainsHeartDocumentAndColdReopen`

The current-product profile's iPhone/iPad × Hebrew/English × light/dark matrix is inherited (8 preparations and 32 UI invocations), not a new success threshold. Bind evidence to the actual source candidate; the historical coverage file contains older pins. The interactive-back journey already requires full-content and edge cancellation/completion plus exact text after cold reopen. Do not replace it with direct push/pop or a component ownership check.

## Scope boundaries

A–L remain the complete mapping. Physical devices, multitasking, Dynamic Type, VoiceOver, native asset/table editing, object/type actions, real multi-client lifecycle and supported Heart/Any engine routes require their own actual evidence. Neither source inspection nor component compilation establishes those passes. Root coordinates the original app runtime; structural, Properties/T4 and SDK owners retain their files and runs.

The later original authoring-host two-hook leaf `6a6c786026c62beef1063855fa68e59aad4357f0` is dependency-explicit. Actual FINAL04 companion `517ed8a38b5614aa7538ec0260bd3f9172cbd7c7` has now been read and matches the weak Host model slot and `init(editor:content:)` API. The original controller/lifecycle/provider callbacks have exact forward and inverse source proofs. A confirmed missing `isInspectorPending` guard remains with the FINAL04 Host owner; the source pair has no combined original-App typecheck or native sidebar/window acceptance in this review. The superseded Router accessor was never published. FINAL04 owns downstream authoring and its actual affected UI cases; FINAL02 owns the two original seams and the original app runner.

The sole owned Mac1 simulator was read back as Shutdown at 23:40:52 UTC on 2026-12-03, with no matching owned build process. Existing native3 and UILabel1 evidence is retained; neither selection was rerun for source integration.
