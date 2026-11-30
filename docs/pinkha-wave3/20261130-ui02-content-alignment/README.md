# UI02: content-owned automatic alignment

**Prepared source only.** This proposal is based on current `8eec48246e91fd717b35014e73c00de25d735888` and the explicit MASTER/Root request: recognized nonempty content determines automatic alignment; empty or unresolved content follows the interface; explicit formatting remains authoritative. No Swift parser, compiler, unit test, UI test or device session was invoked.

## Product change

`PinkhaWritingDirectionPolicy.resolve` already computes a content direction with the required empty/unresolved fallback. Automatic left/right alignment now uses that result rather than always using the interface direction. Its explicit persisted-alignment branch, unmarked center/justified handling, public input/output types and base-direction result remain unchanged. The function remains a pure presentation decision and requests no persistence.

`AnyNativeWritingPolicy.resolve` now passes the actual detected visible-content direction into that shared decision. Its original final `explicitDirection ?? decision.baseWritingDirection` remains exact. This distinction is necessary: an explicit native base-writing direction must remain preserved, but must not silently become an explicit *alignment* choice or defeat UI fallback for unresolved content. Native JSON, text/version fields, storage ownership and mutation paths remain unchanged.

Heart already passes the actual block text through its existing language detector to the shared policy. Its implementation is unchanged; only two explanatory comment lines are updated. The original marked-text guard, selection/focus handling, empty typing defaults, context eligibility, attributed presentation, diagnostics and persistence path remain intact. The entire native editor implementation is also unchanged.

| Input | Automatic alignment | Preserved overrides |
|---|---|---|
| Recognized English/LTR content, either UI direction | Left | Explicit alignment and native base direction remain authoritative for their separate fields |
| Recognized Hebrew/RTL content, either UI direction | Right | Same |
| Empty or unresolved content | Current UI direction | Explicit alignment; native base direction still preserved |
| Explicit left/right/center/justified | Original explicit value | No automatic write or normalization |
| Unmarked center/justified | Original stored value | Existing unambiguous-format policy remains |

This does not change language recognition heuristics, list/number markers, quote or property layouts, the locale mechanism, IME behavior, native SDK APIs or any account/engine authority.

## Existing tests and selected journeys

The original selectors are retained, including historical method names describing the superseded policy. Their expectation/display-title followers are explicit in the complete inverse; no historical test body is discarded.

- Shared policy: one existing method now checks both interface/content directions and the four automatic stored values. Two new methods cover unresolved nonempty text and stale detection after text is cleared. Existing explicit four-alignment, unmarked center/justified and multi-block tests remain.
- AnyNative: one existing method now checks both recognized content directions without changing the native JSON. Two new methods verify that explicit native base direction stays separate from automatic alignment, and that empty/unresolved text uses the UI default while preserving the original native fields.
- Heart UIKit: only three existing methods change. The display-only test starts with an opposing host alignment so it still proves a real presentation change while retaining text/marks, selection, undo and callback checks. The original glyph/hit/caret method continues both host alignments, both UI directions and both original text fixtures, now requiring content-owned left alignment. The Hebrew-in-LTR test requires right alignment. Empty-row, explicit formatting, IME, focus and persistence bodies remain unchanged.
- Stage1: the original four selectors remain. Eight existing nonempty-row calls supply their unchanged fixture text to the existing direction helper. The helper determines expected automatic alignment from that input's recognized language, not from the App's reported alignment. The empty-row call still uses UI direction. All original fixture strings, interface/device mismatch checks, navigation/UI labels, first insertion and empty caret evidence, five-block IDs, gestures, actual engine switching and cold-reopen checks remain.

The Stage1 helper uses the system NaturalLanguage module solely to derive its expected direction from the original mixed-language input. It retains the real App label assertions and does not read the claimed alignment to decide which result to expect.

The authored validation plan contains **four new methods / eight declared cases**, and **five affected existing component methods / eight declared cases**. The 16 inner shared-policy combinations are not misreported as separate Swift Testing cases. Three existing Stage1 journeys reach changed assertions; document-source entry remains unchanged. These are all **NOT_RUN** here. Root owns any finite future selection on actual new-source products; no unrelated accepted suite is requested for replay.

## Exact candidate paths

| Path | Before Git | After Git |
|---|---|---|
| `Modules/PinkhaKit/Sources/PinkhaKit/RTL/PinkhaWritingDirectionPolicy.swift` | `a2cbf6045e2276f96ddb18de3743d32ca4482b8e` | `2afd860b5918fcf2a62bfcd4ada7db1fdf864abc` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/RTL/PinkhaWritingDirectionPolicyTests.swift` | `a121f49c730378ec9347e379dc30de6f67c1de24` | `905f8b838f199f1ae9993f1a26f06286c9206624` |
| `Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeWritingPolicy.swift` | `096cfb6ffef2bf3b3d2996056d71f97c9f2ced68` | `5386c0bb6c9d2f84b00f705ce2e095999aacef5f` |
| `Modules/PinkhaAnyUI/Tests/PinkhaAnyUITests/AnyNativeWritingPolicyTests.swift` | `4090c7e93c7b94a2de12c49d8f9ff75ab1f0a9ca` | `98890a34bd73b618e057d3e35af777dac5d00783` |
| `Anytype/Sources/Pinkha/RTL/PinkhaTextDirectionUIKitAdapter.swift` | `4556a53309c4d4cd8dc38c5c19a12d9aa274ef60` | `22ccafec61d99a2f02006a33dfe5a94f425f9ce1` |
| `AnyTypeTests/Pinkha/PinkhaTextDirectionUIKitAdapterTests.swift` | `3a502235a2337e9a3cc61a363dcaf4362322c407` | `13b395e3cca9086a73401c5c2b63be85c564c62a` |
| `PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift` | `9e1766d81529f1716f13ffb8a5f146dc4ade8e43` | `8f1c652879662a21f8f2f275830a499afb133c09` |

All seven existing paths retain mode `100644`; no case-colliding test path or new compiler membership is introduced. The existing native64/UI10 file membership remains intact. Complete current sources must still be compiled; no reduced source projection is proposed.

## Source proof and integration prerequisites

`full-source-inverse.json` contains every original and afterimage and **33 exact UTF-8 line splices across seven whole pairs**. Mechanical forward and reverse reconstruction closes for all pairs. The bounded lexical source comparison records **120 unchanged function declarations, 12 changed declarations and four additions, zero removals**. One of the 12 changes is Heart's comment-only context method. This is literal source equality, not a Swift AST or execution result.

`source.patch` contains every changed line. `primary-source-basis.json` records 11 whole-read bodies, including the unchanged persistence, empty-paragraph, native editor and renderer test evidence. `source-review.json` explains the two consumer paths, preserved boundaries and limitations. `validation-plan.json` lists exact new/affected selectors. `seal_source.py` is the local source-reconstruction control only; it imports or executes no candidate Swift.

Root must compose exact source followers before a future build/acceptance:

1. Update the `PinkhaKit` and `PinkhaAnyUI` module identities from the resulting real tree. No old App/UI receipt or current22 scope is relabeled after these module changes.
2. Current retention map `6ecac5c7c4e97eb531668d965c558aea26a25189` has 153 rows. Existing rows 5 and 100 need exact UIKit-test/adapter replacement followers. Primary baseline586 reads establish the shared policy/tests existed with the same current preimages and Stage1 existed as `4160938d504811ed130e53c78993f084d9815e36`; these three paths need explicit baseline lineage rows. The two AnyNative paths are genuinely absent from baseline586 and must not receive invented old rows. Exact data is in `admission-followers.json`.
3. Bind the new whole Stage1 source witness and any exact test-source authority that requires an old whole body. Preserve the original source/inverse and all selected methods/limits. This is an explicit UI02 source change, never a generic source waiver.

No retention map, consumer profile, workflow, final reference or runtime request was changed by this packet. Existing Hebrew18/catalog, marker/property, W1/W2 and other product work remains untouched. Root owns integration and all actual execution.
