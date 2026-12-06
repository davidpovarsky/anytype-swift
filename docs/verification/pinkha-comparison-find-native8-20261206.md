# Original source comparison: Find and passage navigation

## Delivery and acceptance boundary

This change adds an explicit Find → Previous/Next workflow to the existing Pinkha two-source comparison. It searches only the original passage text already accepted by the existing comparison panes. Results can select the original passage scroll target or use the existing original-reader action. It introduces no provider, source index, repository, editor, persistence format, network request or new text-retention policy.

Product source: **22db299cd506b3f283bd562751829391c61d33ef**. Native-qualified child: **e679d5b83d50abcf7708c36b2d3b378c1a8bc65b**. The child changes only two test-assertion hunks; the production Core and original App View remain byte-for-byte the product commit. Parent base: **391f8e09ea95d526d97f6d25f50592f1e9f2404e**, explicitly allocated after the current ownership audit. Branch: **codex/chatgpt-wave15-next-comparison-find-20261206**.

On 6 December 2026 at **06:00:19 UTC**, the actual full original PinkhaKit package, pinned to original TorahInspectorKit **fc4b0aca347e6ad9f9172231b3f06d0fba184fea**, passed all **8 focused native XCTest methods** on Mac1/Xcode 27.0. All **259 source/App inputs and 417 dependency files** were unchanged across that run. The App View received grammar and independent source review only. Full App typecheck, mounted SwiftUI, original reader presentation, iPad/iPhone, RTL/VoiceOver/keyboard and device acceptance remain **NOT_RUN**.

This is evidence for that exact component cohort. It does not assert that every frozen package input is identical to a later root integration, or that the original full App or provider has passed. Integration must preserve newer qualified changes through an ordinary merge.

## Provenance and ownership

- Conversation: conv-255b921ab603498188a57fe1ea49dfdb
- Worker: agent-30674a23edc04dc3b3771c6d255c64dd, /root/research_workspace
- Heartbeat run: chat-b7578f4c020e43849da5337f9fd906ab
- Project: Anytype / Pinkha
- Asana: IDEA09 1219882510891343; root journal1221195729950908
- Claim:1221198141111061 at05:35:17UTC; source milestone1221198090385925 at05:52:25UTC.

The fresh audit covered Asana, Development Heartbeat, public GitHub source and the actual matching worktrees on all three existing hosts. Mac1 returned 55 worktrees/26 common directories; Mac2 returned 49/37; GCP returned 30 present worktrees/one common directory. All three exact source/test paths had zero dirty/index/untracked changes and zero inspection errors. The 65 missing GCP registrations remained UNKNOWN; their absence was not interpreted as release of an owner. Existing original Pane, provider, insertion, differences, formatter, T5, history and SDK ownership was retained.

All six IDEA09 children and the nine study-idea parents were read. The later complete project rescan returned 154 tasks/100 open, with both pages exhausted. Root explicitly allocated these three downstream files:

| Path | Change |
| --- | --- |
| Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaSourceComparisonFind.swift | New transient projection, exact action witnesses and cancellable presentation state |
| Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonFindTests.swift | Eight focused native fixture methods |
| Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonView.swift | Original comparison controls, local scan lifetime and original navigation wiring |

The original View preimage is Git blob400fcdb475b1eddd8cf7f9666e0fabcc791c4a0e. Official upstream develop was freshly read as7f4faf14b1d14274564a182c223d408527ce028f. All three paths are downstream-owned; no upstream exception, Heart/protobuf/Go change, original producer change or SDK pin change was made.

The isolated worktree is /Users/m1/builds/pinkha-next-255b921a/comparison-find. Source was written on the authorized Mac, with no GCP source/build copy and no Windows dependency. Publication used normal commits and normal pushes. Public content was independently read back. The product source and the test-only child each had a clean tracked worktree after publication.

## User workflow

The existing comparison toolbar now offers Find in loaded passages. The user enters a phrase and explicitly submits it. A local worker scans immutable accepted passage DTOs; typing, rendering the body, Previous/Next and choosing a result do not call a provider or start a provider search.

The result reports each pane separately: text not loaded, no passages, ambiguous original passage targets, or the number of loaded passages searched. Edition titles come from each actual original document. An unloaded or failed pane does not become an apparently complete empty source search. The original pane error and retry controls are retained.

Each matching passage is one result, even when the phrase occurs multiple times within it. Result order is the original first-pane array followed by the original second-pane array. There is no alphabetical resort, text deduplication or arbitrary result cap. A preview starts at the first actual hit; the full unmodified passage remains in the original pane. The result list uses a lazy stack, and the controls expose Previous, Next, position, all matching passages and Open passage in original reader. Command-G/Command-Shift-G are wired to next/previous; their mounted behavior has not been qualified.

Choosing a match updates the existing leftVisibleSegment/rightVisibleSegment binding. Original scroll synchronization, independent scrolling, adaptive two-column/narrow layout, difference markers and excerpt insertion are unchanged. Opening a match invokes the original readingSelection/openSource/dismiss path after its existing checks, rather than constructing another reader.

## Identity, lifetime and data preservation

The context binds the original PinkhaSourceComparisonInput values, both retry generations, a View-owned load generation and exact locale identifier. Those input values already include the selected capture UUID, canonical provider/reference and original captured source/version/provenance. Their original implementation is reused.

Text matching follows the existing Foundation case-insensitive/diacritic-insensitive search convention. That text-search option never normalizes canonical IDs or authorizes a changed capture. Query identity and canonical target identity remain byte-specific. Result IDs encode the original segment ID bytes with the pane identity. Duplicate IDs, noncanonical ID/ref pairs, empty targets and canonically equivalent String aliases that would collide in the existing SwiftUI scroll binding make that pane explicitly unavailable for Find navigation.

An accepted match retains the actual original TorahTextSegment, its first-hit NSRange in original UTF-16 coordinates and its original text snippet. Full sorted-JSON witnesses retain every public document field, including version, license, raw provider payload and resolved source. They are built in the local worker. The body checks accepted request context/generation; it does not repeatedly encode all documents.

Every explicit result action validates the current request/query and both full current documents before selecting or opening the original target. A match cannot silently follow a new edition or a byte-distinct target. Next/previous uses an index over accepted exact IDs and wraps in original pane order.

The View owns the local worker Task. Query change, locale change, hiding Find, insertion admission, pane load start/end and departure retire accepted/pending search state and cancel the worker. Cancellation propagates to the detached pure-text scan, which checks cancellation before and during scanning. Request UUIDs prevent duplicate or late completion/error from replacing another scan, even when its visible query is the same. Original pane ownership and repository requests are not cancelled or replaced by Find.

No original text, capture, association, source link, license or document is written by Find.

## Native verification

The actual command used the original whole package and the owned compatible warm cache:

    /usr/bin/xcrun swift test \
      --package-path /Users/m1/builds/pinkha-next-255b921a/comparison-find/Modules/PinkhaKit \
      --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-outline-filter \
      --cache-path /Users/m1/caches/pinkha-next-255b921a-outline-filter \
      --disable-automatic-resolution --jobs 1 \
      --filter PinkhaSourceComparisonFindTests

No simulator was started. The package and all its test sources compiled; only this named eight-method cohort was executed. Other test suites were not reported as run.

| Method | Evidence covered |
| --- | --- |
| testOriginalHebrewEditionTextFindsBothPanesWithoutChangingSourceBytes | Both unchanged original Hebrew editions, original attribution/license, exact pointed hit bytes and UTF-16 coordinates, no source mutation |
| testCoverageDistinguishesUnloadedEmptyAndSearchedPanes | Available partial input, absent counterpart, zero matches, empty passages and missing accepted input |
| testAmbiguousNativeScrollIDsCannotMergeDistinctCanonicalTargets | Duplicate targets, canonically equivalent UTF-8 aliases, mismatched native ID/ref, retargeted document |
| testGenerationRetryEditionCaptureAndQueryChangesRejectStaleNavigation | Both retry counters, generation, locale, changed text/edition under the same capture UUID, pane swap, changed query and unknown match |
| testActionRechecksCompleteEditionProvenanceAndBothPaneDocuments | Full text/version/raw-provenance mutations and disappearance/change of the other pane |
| testPresentationFencesLateCompletionErrorCancellationAndReload | Repeated same-query requests, duplicate/late completion, late error, cancellation and retired generation |
| testLongRepeatedPassagesNavigateAllOriginalTargetsInPaneOrderAndWrap | 2,048 passages in each pane,4,096 exact targets, repeated text/occurrences, forward/backward wrapping, case-insensitive Latin text and emoji-prefixed Hebrew UTF-16 coordinates |
| testEmptyQueryAndCancelledLocalWorkerDoNotPublishMatches | Empty query and a genuinely cancelled local Task before the scan |

The two original fixture files were consumed without modification:

| Fixture | SHA-256 |
| --- | --- |
| PinkhaSefariaGenesis126Miqra20261204.json | d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114 |
| PinkhaSefariaGenesis126Taamei20261204.json | f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f |

They are existing source receipts; this gate performed no live provider HTTP request. The 4,096-passage fixture is a synthetic ordering/lifetime control using the original DTOs. It proves no missing/extra canonical targets in that fixture, not mounted long-document frame performance. No timing equivalence to the separately retained610ms→9.7ms basket measurement is claimed.

### R1 retained failure and precise correction

R1, job2eea57c38a12, executed all 8 methods on product 22db and ended at05:53:54UTC with 6 PASS/2 FAIL and 3 assertion failures. Native/remote controller exit was1. The component found both original pointed editions and all4,096 passages, but my new assertions used String.folding(.diacriticInsensitive) as though it removed Hebrew niqqud. On this actual native toolchain it retained the Hebrew marks.

The failed complete source, original dependency, executed bundle, raw log, receipt, numeric admission, closure and controller were sealed before editing or cache reuse. No failure was erased or relabelled as a successful attempt.

Child e679 changes only two assertion hunks. Instead of the unsupported folding assumption, it requires the two original SHA-bound receipts' actual UTF-16 range {21,10} and exact pointed UTF-8 word bytes, plus the synthetic emoji-prefixed passage's actual range {4,7} and exact original pointed word. All eight methods, all source fixtures, all original text/count/navigation assertions and the product remain unchanged. These are stronger original-range witnesses, not relaxed matching criteria.

### R2 actual result

R2, job0a6b68589db3, dispatched its actual child 85249 at06:00:13.768510UTC and closed at06:00:19.808048UTC. All 8 methods started and passed exactly once; native and remote controller exit0, no timeout. The actual launched child exited and its own process group was empty. No assertion was made about the absence of foreign native work.

The original Kit checkout remained clean at fc4b0aca347e6ad9f9172231b3f06d0fba184fea. Source-before/source-after 259 and dependency-before/dependency-after 417 matched exactly. Package.resolved, Package.swift, mirrors and older source pointer metadata remained unchanged. The original whole executed 38-member xctest bundle was copied and every member re-read against its size/hash/mode before any later cache reuse.

| Receipt | SHA-256 |
| --- | --- |
| R2 receipt.json | 497725d1cf62934b3926250d28b5ecbe56db7b36e41fb791ce1de8ea2023dfd8 |
| R2 swift-test.log | 76734ff48bf483e395e5e515763ec68ca2ce0784401726d2711344faa6e79fcd |
| R2 controller | 003cf2e418ed9a0cf701875c3211b2adc4bcb962eac64745dda10ebf0dbee000 |
| R2 binary manifest,38 regular members | 0d0a5f048435a18c5f8cb5480aedbae925e55a40ecaa3788151d091ce6ec9195 |
| R2 executable,29,262,928 bytes | 522767310301cecf243b05c9d4d612f35f3f4fe70d7f548defb4c0e58c53c1d1 |

The direct native lease 6bb9aff2752df1eb2e8ced77.direct-swiftpm.json finished at06:00:19.992500UTC. The exclusive owned workspace/cache locks were released after the actual child closed. Root cache-docx and all foreign caches remained untouched.

Admission retained the real kernel limits, installed libproc ALL/UID/RUID counts, current memory/free disk, every nonterminal shared reservation, the then-announced PDF candidate and root archive. Device reservations with unknown future growth were not treated as released. The actual R2 free disk was 11,570,053,120 bytes against 10,710,574,695 required, with 1,681 UID slots and 51% memory free. These are run receipts, not permanent resource floors or a claim that foreign work was absent.

## Independent source review

The root independently reviewed the original View's full context and marked this bounded source change CLEAR: accepted Pane.matches/loading guards, load/query/generation retirement, local worker cancellation, exact result validation and the original scroll/read/open/dismiss route. The engine worker independently reviewed Core and all eight fixture cases against the actual fc4 DTOs and original comparison input. Its result was CLEAR for byte identity, full document witnesses, alias rejection, ranges/snippets, navigation order and request fencing.

Those are source reviews. Neither reviewer ran a duplicate test or claimed mounted App acceptance. Root's final packet intake and integration remain separate from this worker's complete component handoff.

## Complete evidence packet

Packet:

    /Users/m1/builds/pinkha-next-255b921a/comparison-find-native/comparison-find-e679d5b-evidence.tar.gz

Size: **19,278,193 bytes**. SHA-256:

    bbf652e7f1a7162e67de7bf52c50163c3c6ba1a701b0baef4b29913e310ba319

At06:05:12UTC the packet was closed and every regular member was independently read back for size, SHA-256 and mode. There are 763 regular members: 762 indexed files plus lowercase manifest.json, no links. Manifest SHA-256:

    e6c2e9b263ace299bcbbb6a7557236f287527af1c791203c88625004f5bf93e9

It includes the complete 259 frozen source/App inputs, 417 original dependency inputs, actual 38-member R2 bundle, controllers/raw outputs, source/dependency before/after manifests, prior cache custody, closed lease, full exact-path ownership evidence, original View preimage/diffs, public readbacks and independent reviews.

The complete failed R1 is retained inside it as evidence/comparison-find-22db299-failed-r1.tar.gz, and separately at the original native evidence directory. That 9,609,937-byte packet has 732 regular members/731 indexed and SHA-2564350d3d15d886801a306163f5cb971c721503106adc8bb319e4c590cfbd24d7b. Its inner manifest hash is df9383635bbdd03ff39b5e54d0c9f4fa831790e20fec551c009272474fccf173. All inner members were re-verified again during final packet creation. It contains the original259 R1 source bytes,417 dependency bytes and 38-member executed failed bundle. An outer-manifest check alone is not a substitute for reading that inner failure archive.

The final documentation commit is made after this immutable packet. It does not alter tested source or imply an encrypted archive PUT/GET; root owns external custody and records actual transfer separately.

## Nine-idea continuation map

| Original requirement | Current scope and remaining boundary |
| --- | --- |
| IDEA01,1219881052325191 | Original e013 capture identity and basket performance custody retained; single retained-excerpt review native7 delivered. Original grouping ownership retained; mounted integration remains open. |
| IDEA02,1219878105398561 | Occurrence/context review45ab/2834 native7 delivered. Consent/recognizer remain original; mounted gate open. |
| IDEA03,1219878944126260 | Question review/removal native10; question→sources and source→questions native7 cohorts; presentation invalidation native5. Original actual datastore/App/navigation acceptance remains open. |
| IDEA04,1219855647918183 | Original formatter and document settings ownership retained; no second formatter. |
| IDEA05,1219878105398625 | Original T5/query/index retained; related navigation native6 and downstream review consumers delivered. No global coverage claim. |
| IDEA06,1219881052322677 | Original adaptive board/canonical filters retained; two-source shared-document review c294/ed636 native8 delivered and separately integrated by root. |
| IDEA07,1219878944126484 | Original historical block-preview9a9/4aac native7 delivered. Restore/name-draft owner1221200402528606 retained. |
| IDEA08,1219855647918119 | Original QuickCaptureService/Share/produced-object registration owners retained; engine/root work is separate. |
| IDEA09,1219882510891343 | Original panes/edition selection/insertion/differences retained; this Find8 component adds loaded-text navigation. Mounted source reading/RTL/rotation/keyboard/device gates remain open. |

Sidebar Tasks and original Files preview handoffs remain separate, with their own component/App evidence boundaries. This Find delivery does not close the wider project or mark the parent tasks complete.

## Integration and remaining acceptance

Use an ordinary merge of this leaf into the current qualified root branch, preserving current root PDF, shared-document, storage and original SDK work. Inspect the exact three feature paths and report component composition honestly. Do not reset the current root to this isolated base or claim the whole latest union was executed by this focused run.

Remaining gates include genuine App compilation/discovery, mounted comparison keyboard/focus and RTL accessibility, rotation/Stage Manager scroll behavior, long-source render interaction, original reader dismissal/presentation, both device classes and actual allowed provider behavior. No TestFlight or physical-device claim follows from this packet. These gates stay open with their existing owners.

A rollback, if required by actual integration evidence, should be an ordinary scoped revert on the isolated/integration branch preserving the immutable failure and success receipts, never a destructive reset or force push.
