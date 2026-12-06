# Original comparison canonical alignment — native10 handoff

## Delivered source

Native source **32c498245f6742dc4a2b170bdd92dc03d3240ce4**, initial feature source **c94fa9285346d0bbb22e1159c6c6d14e50c2f3e2**. The initial feature normally merged qualified root **4f1c272987d29c2df067b385f8ff312050790e51** before native qualification (merge **1415a8098a8d3b3a344cf09d3a559f3401fb7061**); the subsequent child only clarified documentation. All three implementation/test paths are byte-identical to c94fa928, and every other product path is the qualified root. No rollback, rewritten history, dependency change or alternative provider/editor was introduced.

Branch: codex/chatgpt-wave15-next-comparison-alignment-20261206.
Conversation: conv-255b921ab603498188a57fe1ea49dfdb.
Agent: agent-30674a23edc04dc3b3771c6d255c64dd; Heartbeat run chat-b7578f4c020e43849da5337f9fd906ab.
Asana: IDEA09 task **1219882510891343**, allocation **comment 1221199322874259** (not a task ID), source update comment1221199450850555.

Exactly three feature paths:

- Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaSourceComparisonAlignment.swift
- Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonAlignmentTests.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonView.swift

## User workflow and original boundaries

The existing two-source comparison provides a shared canonical passage list, Previous/Next and Show counterpart. Its original opt-in synchronized scrolling now uses the same accepted unique map. Coverage is reported separately for each loaded source: loaded, shared and without a loaded counterpart. The list follows the first source's actual order while both original pane arrays, edition labels, text, RTL direction and selection remain unchanged.

Only exact UTF-8 references from the same original provider and stable book/profile/installation context are aligned. The original resolved-source objects validate first. Partial ranges and different editions may share destinations; this is not a text-equivalence judgment. Duplicate targets, contradictory decoded IDs and canonically equivalent String aliases within one pane are unavailable rather than silently deduplicated. Truly zero overlap is distinct from unavailable evidence. No semantic match, cross-provider join or complete-book/space claim is made.

The original Pane/repository/provider cache, source picker, Find, Differences, retained excerpt insertion, loaded-passage insertion and reader route remain unchanged. Differences still rejects incompatible counts/order/ranges; alignment does not relax that contract. A cancellable local worker consumes only already accepted immutable documents. Its map retires on original loads, retries/source changes, insertion and departure. Explicit navigation checks the accepted result ID, full Context and both complete DTO payloads before using original scroll bindings. No provider read or write starts from a body, map scan or navigation lookup.

## Actual native qualification

Sentinel/GCP-to-Mac1 authorized strict route job **job_ba57013e5b10** ran the **full original PinkhaKit** SwiftPM graph with original **TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea**. No miniature package, stub DTO or replacement native implementation.

- UTC controller interval: **2026-12-06 10:59:15.493315–11:00:55.265507**.
- Actual native child **1052**; native/controller exit **0**; no timeout; **10 PASS, 0 failures, 0 skips**.
- Exact **273 source/App inputs** and **417 original dependency files** unchanged before/after and separately bound to original Git blobs.
- Package/pins/mirrors and prior source pointers unchanged; original dependency checkout clean.
- Original Xcode27.0 / Swift6.4 / macOS27; jobs1; no simulator.
- All **38 executed test-bundle members** copied, size/hash/mode verified and preserved before any reuse.
- Existing App View grammar parse exit0 is separate. Grammar is not App typecheck.

Command:

```text
/usr/bin/xcrun swift test --package-path /Users/m1/builds/pinkha-next-255b921a/comparison-alignment/Modules/PinkhaKit --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review --cache-path /Users/m1/caches/pinkha-next-255b921a-outline-filter --disable-automatic-resolution --jobs 1 --filter PinkhaSourceComparisonAlignmentTests
```

Executed methods:

- testCancelledLocalWorkerDoesNotReturnProjection
- testCanonicalEquivalentBytesNeverCreateSharedTargetsOrAuthority
- testDuplicateAliasesBlankAndContradictoryNativeTargetsAreRefusedOnEitherSide
- testExplicitActionRechecksBothCompleteOriginalDocumentsAndEditionPayloads
- testGenerationRetryCaptureEditionAndPaneChangesRetireNavigation
- testLongPartialMapKeepsAll4096TargetsAndExactNavigationOrder
- testOriginalTwoEditionsRetainTheirCompleteHebrewTextAndMetadata
- testPartialOverlapUsesFirstPaneOrderWithoutChangingEitherSourceOrDifferenceAdmission
- testPresentationRejectsLateDuplicateForeignErrorAndCancelledLocalResults
- testUnavailableCoverageAndExactProviderBookProfileGenerationAdmission

The fixtures use unchanged SHA-bound original Miqra/Taamei source receipts. Synthetic overlap/order/lifetime controls exercise the original DTO/API contracts; they do not claim live-provider or device acceptance.

### Measured performance boundary

The 4,096-shared/8,192-opposite case **passed in 31.574 seconds**; the entire selected suite took31.770 seconds and the native log reports63.83 seconds of build time. These are local whole-method observations. The case includes construction, complete Context checks, thousands of navigations and assertions. It does not isolate dictionary lookup, frame time or source rendering.

Repeated full Context comparison is a concrete hypothesis for a follow-up profile, not an established speed result. Root allocated a separate evidence-driven successor after this immutable packet. The original ten methods, their native binary and the31.574-second result remain retained; no original action/identity witness will be removed to fit a performance target.

## Custody and closure

Raw receipt SHA256: **184f82334fb0e1ea19d260e82bae73fd4ab7c6e15e411336b8468158514da59e**.
Native log SHA256: **2ca34e6166f0beccc530535e7d65b96cd03fef321672f6e11eed43958e432e19**.
Runner SHA256: **299aec065f257494a1091d0a36d5b828e65058144288e637505ed19f503e6e67**.
Executed-bundle manifest SHA256: **de568034f72df7d5662b5d8f7d90af0997e182050e8c7656bf7ffec9aeb286d1**.
Executable:33,272,624bytes, SHA256188e77b6ad3c504052091543309f1f2b5e68da945a5de99004ff6be38d4ca911.

Managed lease **/Users/m1/.local/state/mac-storage/leases/79d6ddc444d0d94673def0e1.direct-swiftpm.json** finished with verified closure at **2026-12-06T11:00:55.338470+00:00**. Independent read **2026-12-06T11:02:41.080048+00:00** observed PID/group ESRCH and all three owned locks free; closure SHA256 **58f75506e62deaa34b40577f1e89924329328cbb8874e5aa4d07a4fa1dc9cad5**. Native budget released; no other owner's process/cache/device was changed.

Immutable packet:

```text
/Users/m1/builds/pinkha-next-255b921a/comparison-alignment-native/comparison-alignment-32c4982-evidence.tar.gz
```

**11350875 bytes**, SHA256 **75c4dfd505ec62aff3122c81b84158f9fd7e55046648ca69ce21a502f75c3c61**. Closed/reopened **2026-12-06T11:07:19.059840+00:00**; every size/SHA/mode verified. **794 regular members =793 indexed + manifest.json; zero links.** Manifest schema **pinkha-component-custody-v1**, SHA256 **2ab56c38524f8e5d144d604980ef9a76604f7bc685bf9ba89a501f5f65150fce**.

Prefixes: source/ exact273 compiled-or-App inputs; dependencies/TorahInspectorKit/ exact417; native/mac1-r1-warm/ actual raw receipt/log/38-member binary; source-intake/ full ownership and original-source receipts. Nine supplemental original Git bindings include two source-evidence documents, separate from compiled inputs. Original Git120000 policy/session bindings are represented by their literal Git targets without claiming those literals were compiled. All original files remain.

One GCP audit read exceeded the tool-output envelope and failed JSON parsing. The returned failure is retained; the original audit bytes were then transferred over the existing strict verified SSH connection and checked against their original hashes. This is a transport event, with no source change or native replay. The seal input was explicitly decoded and validated as a dictionary before assembly.

The public JSON accompanying this report is a labeled summary. The full raw native receipt is retained at native/mac1-r1-warm/receipt.json in the closed packet with the hash above. Root owns independent intake and encrypted archive; this worker does not assert a PUT/GET it did not perform.

## Open acceptance

Root's existing View/Pane source review and engine's independent Core/ten-fixture source review are CLEAR. **Full App typecheck, mounted comparison UI, real provider loads, actual synchronized scroll/reader presentation, iPhone/iPad, VoiceOver and device RTL acceptance are NOT_RUN.** They remain separate gates. The root PDF cohort's strict PDFKit-copy failures remain OPEN; this alignment-only filter does not qualify those behaviors.

All nine original ideas and Sidebar/workspace requirements remain in the project acceptance map. This delivery advances IDEA09's canonical alignment/navigation and keeps the original producers, editor, SDK, T5 and revision-naming ownership intact. The performance successor proceeds only after retained-source profiling and fresh scope/resource checks.
