# Two-source original shared-document review — component qualification

## Result and scope

Source `c294dafa50dbdfbcec521834d5383d89e6a68d64` adds a complete bounded **choose two collected sources → explicitly read original links → inspect their shared native documents → freshly validate and open the original target** workflow to the existing study board. The original provider, T5 index, repository producer, native owner, write path and Coordinator are unchanged.

**Actual component result: 8/8 XCTest methods PASS** on Mac1, 6 December 2026, 05:17:56–05:18:55 UTC. The full original PinkhaKit package compiled with the original pinned TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. This is component proof, not mounted App or native-provider acceptance.

The three changed/new App files passed syntax parsing. Full App typechecking, mounted SwiftUI presentation, original provider RPC execution, actual dismissal/navigation, iPad/iPhone, offline/sync integration and release gates remain **NOT_RUN** for this change.

## Source and ownership

- Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`.
- Real worker: `agent-30674a23edc04dc3b3771c6d255c64dd`.
- Heartbeat run: `chat-b7578f4c020e43849da5337f9fd906ab`.
- Asana project: `1219604672449660`; original IDEA06 parent: `1219881052322677`.
- Exact-scope claim story: `1221198087948508`, 05:01:48 UTC.
- Root journal: `1221195729950908`.
- Base: `b1f4e78220a3aaa58619e2966d5cae096710a3cb`.
- Branch: `codex/chatgpt-wave15-next-shared-documents-20261206`.
- Source commit: `c294dafa50dbdfbcec521834d5383d89e6a68d64`.
- Isolated worktree: `/Users/m1/builds/pinkha-next-255b921a/shared-documents`.

Fresh ownership reads covered Asana, Development Heartbeat, GitHub and actual registered/source worktrees before allocation. Expanded reads covered 53 Mac1 worktrees/26 common repositories, 48 Mac2 worktrees/37 common repositories and 30 present GCP worktrees. The exact scoped paths had no dirty overlap or read error. Missing GCP registrations remained **unknown**, not released ownership. Original T5/provider/SDK/formatter/grouping/restore producers remain owned; this change does not replace them.

The source-only preparation used 2,657,818 bytes against a 64 MiB estimate. The shared bare repository and other worktrees were not reset, cleaned or force-pushed. Normal publication was independently read back through GitHub: all five complete file contents and Git blob IDs match the native source.

### Exact five-path change

| Path | Change |
|---|---|
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSharedDocuments.swift` | New original-DTO intersection, full witnesses and two-sided presentation state |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsTests.swift` | Eight actual XCTest methods |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSharedDocumentsView.swift` | New explicit review UI in the existing study workflow |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | Narrow original-read and action-validation consumer methods |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift` | Existing-board entry and sheet only |

Original Model preimage blob: `094a88acacafef4498d939eafe0a24fe3b1c8750`. Original Workspace View preimage blob: `c4a1aeda74d1d5e85882fb1269f9ba3f5b1a81b4`. Both preimages and the complete source diff are retained.

## Product behavior and original contracts

The existing board already queried related documents for one active source. The new entry lets the user choose two existing captured sources and explicitly request shared returned documents. Merely opening the sheet, changing a picker, or evaluating its body does not call the provider.

The input binds the exact native Space/object, accepted source-snapshot UUID, both capture UUIDs, both complete encoded capture payloads and the selections resolved by the original `TorahAssociationInspectorSelection`. Different retained editions of the same provider/reference do not pretend to be two independent canonical queries. Visible labels are never an identity.

The projection validates every actual returned record against the selected Space and the source's original `relationshipRef`. Object/Space/reference identities use UTF-8 bytes. A composed Unicode identity and a canonically equivalent decomposed identity are distinct. Full record witnesses include all original public DTO fields: record/object/Space IDs, title, snippet, source reference, block ID, type, icons, kind, updated-at bits and unlink authority.

Only completely identical duplicate records are collapsed. Separate whole-document, note and block targets remain separate, including different targets within the same native object. The shared object key encodes exact Space/object bytes without delimiter ambiguity. The native title controls display order, with exact object bytes as a deterministic tie-breaker.

Each side retains its own original snapshot, coverage, limitations and failure. A successful first side and failed second side do not become a fabricated empty or successful intersection. Typed access loss and cancellation retire the whole pair. An ordinary per-side failure can retain the other result only after the App consumer re-admits an original native read and revalidates both complete captures. Old callbacks cannot resurrect a cancelled or superseded request.

### Explicit read and open sequence

The Model keeps the existing `readNative`/native-owner envelope and original `inspectorRepository.relatedDocuments(for:forceRefresh:)` call. Each explicit source read:

1. Validates the current accepted generation, ownership, native scope and both in-memory capture payloads.
2. Reads original stored sources and compares both complete captures.
3. Calls the unchanged provider for that side's original selection.
4. Reads original stored sources again and checks the captures.
5. Revalidates ownership, cancellation, generation, local capture payloads and returned record scope.

These are two separate authorized reads. The UI preserves their actual returned limitations and makes **no atomic database snapshot or global completeness claim**.

Opening an original record first validates the displayed record witness, then freshly repeats both original reads and reconstructs the shared projection. The exact selected record must still exist on the same side of a shared native object. An unlinked counterpart, retargeted block, changed metadata/authority, altered capture or retired generation rejects the action. The accepted record is passed to the unchanged `model.openDocument` callback.

The original Coordinator callback uses `openObject(objectID, spaceID, blockID)` and its existing `performAfterDismiss` transaction. Its actual dismissal completion revalidates native read authority and the current generation. No timer, substitute route, inferred target or new producer was introduced. Source inspection supports this chain; mounted dismissal and destination presentation remain unexecuted acceptance gates.

## Actual eight-method qualification

The original full package command was:

```sh
/usr/bin/xcrun swift test \
  --package-path /Users/m1/builds/pinkha-next-255b921a/shared-documents/Modules/PinkhaKit \
  --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-outline-filter \
  --cache-path /Users/m1/caches/pinkha-next-255b921a-outline-filter \
  --disable-automatic-resolution --jobs 1 \
  --filter PinkhaResearchSharedDocumentsTests
```

Xcode 27.0 was verified on the Mac1 host. There was no simulator, substitute package or SDK model. The eight actual method names were:

- `testCanonicalIntersectionPreservesBothOriginalTargetsAndAllFields`
- `testCapturePairRequiresDistinctCanonicalSourcesAndExactScope`
- `testExactObjectAndRecordBytesDoNotMergeDifferentTargets`
- `testForeignSpaceWrongSourceAndMissingNativeTargetsAreRejected`
- `testOpeningRequiresTheOriginalRecordInFreshSharedEvidence`
- `testPartialFailureCancellationRetirementAndLateResultsStaySeparate`
- `testReloadedCapturesMustMatchTheirCompleteRecordedPayload`
- `testThousandsOfReturnedTargetsHaveNoMissingExtraOrDuplicateSharedObjects`

The larger fixture uses 2,048 source-one objects with 6,144 actual original rows (whole-document, block target and duplicate), and 2,048 source-two objects offset by 1,024. It checks the exact 1,024-object intersection, no missing or extra identities, two retained first-side targets and one second-side target for every match. This is a structural correctness fixture, **not** a whole-UI, frame-time or performance-improvement claim. The earlier 610 ms → 9.7 ms basket benchmark remains separate original evidence.

All eight methods started and passed once. The full original package's existing warnings remain in the unmodified log; unrelated warnings were not suppressed or changed.

| Evidence | Actual result |
|---|---|
| Controller job | `job_3a4f701ba7b1` |
| Native child PID | `69733`, waited and closed |
| Native dispatch | `2026-12-06T05:17:56.011645+00:00` |
| Native terminal | `2026-12-06T05:18:55.357866+00:00` |
| Native exit / controller exit | 0 / 0 |
| Timeout | None |
| Source and App inputs | 257 unchanged before/after |
| Original dependency inputs | 417 unchanged before/after |
| Kit revision | `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, clean |
| Package.resolved / mirrors | Unchanged; no stand-in pin |
| App syntax | Three App files, within exact grammar5 receipt, passed |
| Native process closure | Actual waited child ended; its process group was empty |
| Storage lease | `ac319ef5546a67c3b4e4fe81.direct-swiftpm.json`, finished at `2026-12-06T05:18:55.559882+00:00` |

The fresh admission retained every nonterminal ledger reservation regardless of its age or observed PID. It reserved the then-announced engine candidate, artifact growth and shared OS margin. Actual free storage was 12,107,743,232 bytes against required 10,039,486,055 bytes; native memory estimate was 52% free and UID headroom was 1,722 processes. The public installed libproc API supplied complete bracketed counts; no claim was made that foreign compiler names were absent. No foreign process, lease, lock, source or pin was changed.

## Closed source and binary custody

The prior `fa34e0fab3009abe618f4c2bd0b0b92d044165f4` Tasks6 live and sealed 38-member bundles were checked before cache reuse. Its complete packet `04db5808c5d74f4fc221955a99a836f83858199036189e2a8b39748c45fbab94` remains intact. The prior controller's actual exit 1 and Path/Popen postflight exception were preserved, together with its separate verified closure receipt `ce6946456669396aa483b1ef59dc68e80db9bac44fb32669557ae2bd868668d8`. Only the new controller repaired that local variable shadowing. No prior test replay was used.

The new actual test bundle was copied and fully matched before any later cache use:

- Bundle: 38 regular members.
- Bundle manifest: `6c951c8eb41e200edf3bee6cb5adfcc928e51394fe3b005e3e8b261ad9a675a5`.
- Executable: 28,998,272 bytes.
- Executable SHA-256: `69b068cabc57d1e0e6cd46d0a5a5a4ec415d366335a5fee288ef5b7f469da3d9`.
- Test log SHA-256: `51c5e0d370a531758488396ed8e186bb818f596bafa66dbfa3e3126d7fb30234`.
- Runner SHA-256: `ef0f614848d100d3f45182e4a8266806d02fb524364af4d04db264f7d457fa29`.
- Native receipt SHA-256: `da6bc9fbe3e8a7964428f85a00fd7b93f67a06e9a3eebc166fe80c2a78866bf5`.

Closed packet:

```text
/Users/m1/builds/pinkha-next-255b921a/shared-documents-native/shared-documents-c294daf-evidence.tar.gz
```

- Size: 9,746,066 bytes.
- SHA-256: `575900bb7a8d35a1e7b61e2b59e81d992afbbbf2b0897ebcb39023b5fd9a8f45`.
- 763 regular members: 762 indexed members plus lowercase `manifest.json`; zero links.
- Manifest SHA-256: `dbf5eb3545092566f6dac5df8f99935265d95e6f2eb5576b130aa6eee6b29d8a`.
- Every member's bytes, SHA-256 and mode was read back and checked at `2026-12-06T05:21:33.658692+00:00`.
- Includes all 257 native source/App inputs, all 417 original dependency files, the actual complete test bundle, unmodified log/receipts, runner, prior custody, original contracts, preimages, complete diff, ownership reads, nine-idea map and independent GitHub readback.
- The packet is immutable. Later peer-review or intake receipts are separate sidecars or documentation commits.

## Broader project continuation

The latest complete project read at this handoff still lists **152 tasks / 99 open**. All nine IDEA parents and the Sidebar parent were read again; this component does not close them or the overall project.

| Idea | Current continuation boundary |
|---|---|
| 01 Source basket | Existing identity/performance and retained-excerpt work retained; original grouping/retention owners protected |
| 02 Recognition | Existing occurrence review/consent path retained; original recognizer and mounted acceptance remain separate |
| 03 Questions | Existing review/removal, source navigation, backlinks and presentation-generation safeguards retained |
| 04 Reference format | Original formatter producer retained |
| 05 Backlinks | Original T5/index/provider retained; this is a bounded consumer |
| 06 Topic board | This two-source native-document review is added to the original board; full App/provider acceptance remains open |
| 07 Revisions | Historical block preview retained; original restore/naming owner protected |
| 08 Quick Capture | Original engine/service and produced-object registration work retained |
| 09 Two-column comparison | Original comparison/difference and insertion workflows retained |

Next work requires another fresh exact-path ownership audit and a concrete missing original user workflow. No new producer, editor or global index is authorized by this evidence. Full App/SDK/native-provider/iPad/iPhone acceptance and distribution remain under the root and original owners.
