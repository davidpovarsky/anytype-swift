# Question presentation cost and original mutation fences — 2026-12-06

## Qualification

Product source: `7dea0ead74301dae68ef4dd992d4cffb4c409cc6`.
Exact parent: `d153d8f1b9479034caee3db745b437f1f8c10163`.
Branch: `codex/chatgpt-wave15-next-question-presentation-20261206`.
Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`.
Agent: `agent-30674a23edc04dc3b3771c6d255c64dd`.
Heartbeat: `chat-b7578f4c020e43849da5337f9fd906ab`.
Asana IDEA06: `1219881052322677`; claim: `1221197105422045`; root journal: `1221195729950908`.

**Actual original full PinkhaKit native gate: 5/5 PASS on Mac1.** The source and original dependency graph were frozen before dispatch and verified unchanged afterward. This document is an evidence-only leaf; it does not change the qualified product source.

The result qualifies the Core presentation guard, its rejection controls and the measured component cost. The App model/View changes received grammar checks and independent source reviews. Mounted App lifecycle, original SDK datastore behavior and UI frame performance remain **NOT_RUN** for this leaf.

## Product change

The source-to-questions sheet previously called the full payload witness from its SwiftUI body. That witness re-encoded the current source and every question as sorted JSON on each call. This change uses the already accepted local snapshot generation for presentation. It retains the original full payload witness before actual native reads and source/question actions.

The presentation check requires byte-exact space and object identity, the same non-nil accepted question snapshot UUID, the real original native owner, and a model that is neither loading nor saving. It does not grant native read/write authority.

All existing research mutations still use the original model save/mutate route and original owner. Save now retires the accepted generation synchronously before its first suspension. A thrown, cancelled or uncertain mutation retires it again, including any refresh that started while the mutation was pending. Success still reloads only after the original operation returns. The View never treats a pending or failed mutation as an accepted write.

The existing source/question arrays are private(set) and are published only through accepted reloads. Existing cancellation, current-generation, owner and fresh-read checks remain. This is a local presentation snapshot; it does not add cross-client observation or replace the original engine synchronization contract.

## Exact scope and ownership

Only these four product/test paths changed:

1. `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSourceQuestions.swift`
2. `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionPresentationTests.swift` (new)
3. `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift`
4. `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSourceQuestionsView.swift`

The source diff contains 274 insertions and 9 deletions. It does not change an original producer, repository, provider, Inspector coordinator, SDK, document writer or editor handler.

The 02:29:52–02:29:58 UTC ownership read covered Asana, Development Heartbeat, GitHub and current canonical worktrees: 33 Mac1, 35 Mac2 and 30 present GCP worktrees. All four exact paths were clean; the 65 absent GCP registrations were retained as absent registrations, not interpreted as released ownership. The complete Asana project pagination returned 148 tasks / 97 open. Current original modal-save and canonical-topic handoffs were read, as was the original research owner's separate read-only grouping proposal. The exclusive scope was then claimed at 02:33:45 UTC.

Original source preservation checks:

| Original code | SHA256 of exact body |
| --- | --- |
| Full `Input.validate(sources:questions:spaceID:objectID:)` | `8f4885cd89b4c9fce829c8987f975b06ad93646752dde8ea81dee77b7bd7d5ad` |
| Model `sourceQuestions(for:)`, including native reads before and after the original supplier | `7f0d310d601c5292edcde1e0f2527f676be1fa8ec3230e8b1289107554f92070` |

All ten current mutation entry paths still funnel through the original save/mutate route: collect(item), collect(transfer), remove(source), move(intent), saveGroup, toggle(question), saveQuestion, removeQuestion, quote(source), and insertComparisonExcerpt.

Root reviewed the four-path source scope CLEAR. The separate engine worker reviewed the actual @MainActor save/reload interleavings CLEAR: retirement occurs before suspension; loading during a pending save cannot present; failure retires any intervening refresh; success creates a fresh generation after the original result. These are source reviews, not App execution.

## Actual native gate

Host: Mac1 `109bcd84-6a7a-475f-9c53-0cf427912d04`.
Controller job: `job_bdf82d039b3c`.
Native child: `98789`.
Dispatch: **2026-12-06 03:07:08.721614 UTC**.
Native terminal: **2026-12-06 03:08:27.046180 UTC**.
Receipt completed: **03:08:27.324719 UTC**.
Controller finished: **03:08:27.914871 UTC**.
Child/controller exit: **0**; timeout: **false**.
Xcode 27.0 build 27A266a; Swift 6.4; macOS SDK 27.0.

Original dependency: `TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, clean.
**250 source/App inputs + 417 dependency files remained byte-identical.** Original Package.resolved, package manifest and mirror configuration remained unchanged. Git tracked status remained clean.

Exact command:

```sh
/usr/bin/xcrun swift test \
  --package-path /Users/m1/builds/pinkha-next-255b921a/question-presentation-native-source/Modules/PinkhaKit \
  --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-outline-filter \
  --cache-path /Users/m1/caches/pinkha-next-255b921a-outline-filter \
  --disable-automatic-resolution --jobs 1 \
  --filter PinkhaResearchSourceQuestionPresentationTests
```

Actual passed methods:

- `testPresentationRequiresAcceptedGenerationAndByteExactSpaceAndObject`
- `testRetiredAndReplacedSnapshotsCannotPresentPreviouslyAcceptedRows`
- `testFullActionWitnessStillRejectsQuestionEditsAndChangedOrdering`
- `testFullActionWitnessStillRejectsRemovedRecapturedRegroupedOrRetargetedSources`
- `testTwoThousandQuestionPresentationCostKeepsOriginalFullActionValidation`

The controls cover byte-distinct Unicode-equivalent scope, nil/replaced generation, old-load retirement, fourteen question mutations/order/deletion/duplication/anchor/scope variants, seven source removal/duplication/recapture/regroup/retarget/provenance/time variants, and all 2,048 original Core fixture questions. These are meaningful rejection tests against production Core methods. They do not exercise a real user datastore or mounted application.

All four changed Swift files passed actual grammar parse with empty diagnostics. Grammar is not App typechecking.

## Measured component cost

The same native process ran five timing rounds after warmup, with 8 full witness calls and 4,096 presentation guard calls per round. Exact accepted counts were 40 and 20,480. No timing assertion or original correctness check was weakened.

| Operation | Median per call |
| --- | ---: |
| Original full payload witness for 2,048 questions | 19.6294115 ms |
| Accepted-generation presentation guard | 0.00213163232421875 ms |

Full-witness nanoseconds/call by round:
`[19629411.5, 21030489.625, 20986849, 13741802, 17555302]`.

Presentation-guard nanoseconds/call by round:
`[1068.684814453125, 2680.450439453125, 1896.097900390625, 2131.63232421875, 2150.96044921875]`.

These are costs of the two guard operations under this fixture. They are **not** whole-UI, frame, retained-excerpt rendering, network or synchronization timings. The earlier original source-basket 610 ms → 9.7 ms result is a separate benchmark and is not relabeled as this result. Full validation still runs where native reads and actions require it.

## Resource admission, routing and retained failures

The actual Mac1 gate used the worker's already owned outline-filter cache, after preserving its complete previous 87c953b native7 bundle and metadata. It did not use root's cache-docx.

Actual admission observed 22,966,530,048 bytes free, 207 user-process slots, 33% free memory, and effective per-user limit 3,500. The own disk forecast was 512 MiB, plus 4 GiB shared OS reserve and all live local leases. The original planned 10 GiB App reservation was on Mac2 and remained protected there. No simulator was created or used.

The actual direct SwiftPM lease `95a3f5e36f03842d7fa09134.direct-swiftpm.json` closed at 03:08:27.820140 UTC with state finished / exit 0. Postflight verified no own native process remained.

Earlier attempts are retained, not counted as failed tests:

- Mac2 `job_164d9a0d3e5f`: **NO_DISPATCH**, exit 75 at 02:42:45.949766 UTC. Available 15,167,168,512 bytes was below the announced 14.5 GiB total by 402,087,936 bytes. No compiler, test child or direct native lease was started.
- Mac1 `job_4339e290430d`: numeric process preflight timed out before native dispatch, storage plan or direct lease. The raw traceback, source/dependency manifests and controller are retained. Retry followed a concrete capacity event; no source or acceptance threshold changed.
- One oversized evidence response was truncated; its raw response is retained. Essential evidence was subsequently transferred in four independently checked chunks and verified as a whole.
- Packet attempts 1 and 3 rejected a preserved nested original `packet-receipt.json` under an overly broad name-only guard. The final guard compares only exact new output paths. Attempt 2 was rejected before delivery by the 2 MiB Sentinel request cap; the final small controller reads already stored files. All failures are preserved, and none changed native outcomes.

Previous cache custody: the old 38-file 87c953b bundle was copied and re-read before reuse. Its executable is 24,044,944 bytes / SHA256 `f355435612cbc8efa999b2bee9b9bbe2a35e52637820ac73412715b2b9ce9944`; old bundle manifest `669fda2987fbf47a71d527dba6d3730ca5a90ced305202f89c055cfef45e5a63`. Old source pointers remained unchanged.

## Closed evidence packet

Path:

`/Users/m1/builds/pinkha-next-255b921a/question-presentation-native/question-presentation-7dea0ea-evidence.tar.gz`

| Evidence | Value |
| --- | --- |
| Bytes | 15550514 |
| Packet SHA256 | `7116fdc68ab5d02e70769b6d841bf23221d71b6488f94c5a528f79bc525d3a42` |
| Members | 796 regular; 795 indexed + lowercase `manifest.json`; zero links |
| Manifest SHA256 | `abd6088b5b2802b3b2dc8d5b7438d00ee86adf33b2d4c9cb38ed9065cf009f96` |
| Native receipt SHA256 | `d52f2be28e86297f2540ddf99f3355943c67b9f0dec3f25fc43220465d602510` |
| Native log SHA256 | `7177db074777e8465122e7fa2ddc81622b9afe1d42b52ce6f87efcbbcb490e00` |
| Native runner SHA256 | `7c434a9031f1fc07d5d0dac57b47d96b4f596f59899d962de342090636adc794` |
| Actual executable | 27,255,232 bytes |
| Executable SHA256 | `bc2798a984821bb194b43e42fe08381886671d986381dbf084869173a5a9e53e` |
| Actual 38-file bundle manifest SHA256 | `514a4f0407e24ce6fb5c76878dd71496a7186c9dd0a3b611a6e77cba949fd846` |

Every packet member was independently read back and checked for exact size, SHA256 and mode at 2026-12-06T03:25:40.786826+00:00. It contains the exact 250 source/App and 417 dependency files, actual native receipt/log/controller/binary, prior cache custody and routing/sealing failures.

The optional complete raw Mac2 worktree command transcript remains in:
`/Users/m1/builds/pinkha-next-research-255b921a/question-presentation-native/mac2-route-evidence.json.gz`
(719,395 bytes; SHA256 `ee7196ad1e4ce7ed5677af5c6d13373d0b58bb1ff335a0575d4b8088c0dc54ac`).
All substantive source/native/grammar/ownership/no-dispatch gate evidence is already in the main packet. Root owns independent intake and encrypted archive; this leaf does not claim an archive upload.

## Continued nine-idea acceptance map

| Idea | Current component evidence and remaining boundary |
| --- | --- |
| 1 — Source basket | Original e013 identity/performance handoff retained; full single retained excerpt 97e native7 integrated. Mounted retained-reader workflow remains pending. |
| 2 — Reference recognition | Occurrence review 45ab/2834 native7 retained; original consent/provider ownership preserved. App acceptance pending. |
| 3 — Questions | Review/removal 1243/7566 native10, forward source navigation b46/ab065 native7, reverse source-to-questions 12c/1c7 native7; this leaf adds native5 presentation qualification. Real App/store acceptance remains separate. |
| 4 — Original formatting | Original canonical formatter/editor ownership retained; no duplicate formatter. |
| 5 — Backlinks | Original T5/query contract retained; related-document native6 accepted. Global/ACL/mounted acceptance remains pending. |
| 6 — Topic board | Original adaptive/canonical topic handoffs retained; accepted source-to-questions and this presentation guard. No invented topic-to-document query or index. |
| 7 — Versions/restore | Historical block preview 9a9/4aac native7 retained. Restore/checkpoint/naming remain with original owners. |
| 8 — Quick Capture | Original service/draft/lifetime remains with engine/root; published-idea registration remains with its producer. |
| 9 — Source comparison | Original panes/edition/insertion retained; comparison text differences native7 accepted. Mounted App acceptance remains pending. |

The next substantive read-only audit traces the missing Tasks-facet complete/reopen action through the original explicit `checkbox(selected:blockId:)` route. No new Tasks scope is claimed by this document. Original publication must remain the visible checked-state authority; no synthetic acknowledgement or success is inferred from that Void dispatch.
