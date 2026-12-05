# Related-document navigation — source-bound native qualification

## Outcome

The existing Research workspace now lets the user find admitted related rows by the original document/note kind and by their actual whole-document or passage target, and order them by their original update dates. The original row button still calls the existing `openDocument` action.

Implementation: `e804567838c63b15b803f7fc78b400f9e90bf084`  
Branch: `codex/chatgpt-wave15-next-related-navigation-20261205`  
Base: `c50293243c73413ae22514fe6cff3870b06dff7f`  
Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`  
Agent: `agent-30674a23edc04dc3b3771c6d255c64dd`  
Run: `chat-b7578f4c020e43849da5337f9fd906ab`

## Original contracts and behavior

- The projection consumes only `board.documents` after the existing search, Space and related-load admission. It adds no query, index, document store or access authority.
- Kind comes from the pinned original `TorahRelatedDocument.kind`. No human type label is inferred from an opaque `typeID` or title.
- A whole-document target has `blockID == nil`; a passage has an actual nonempty block ID. An empty block ID stays visible under All but is not relabeled as either target.
- Recent ordering uses actual `updatedAt` values, with unavailable dates last. Equal/unknown dates use the existing board's natural title order, then exact UTF-8 ID order and original position.
- Original values, distinct passage targets, snippets, title bytes, icons, `typeID`, dates and `canUnlink` survive unchanged.
- Filter selection is transient workspace presentation. The original T5 request/lifetime, canonical source identity, owner validation, coverage/limitation notices and retry action are unchanged.
- Original document navigation and all source/question writers remain unchanged. The entire Model operational suffix beginning at `prepareSourceDrop` and the View suffix beginning at `sourcePicker` were retained.

The new controls are in the existing related-documents section. It displays the original kind, whether the link targets a passage, and an update date only when the original row supplies one.

## Exact source

| Path | SHA-256 |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchRelatedDocumentList.swift` | `82ac0913919cdc7815f6b3c18fc73dd554368e3ddfa4a7746dff379033ac3bc3` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchRelatedDocumentListTests.swift` | `c5960b5a6dfa287040858d6cd8388c69b212adb24d68453581c479d6ffa90dd5` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | `9457e1de0b256489ad234165a4dd85acdecc4e9d9685fb4b25308a9084ff5932` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift` | `469fa3426148a9908933ba20a6223b366fa20c5b7e02d565bd053c62f80b371f` |

Native source checkout: `/Users/m1/builds/pinkha-next-255b921a/related-navigation-native-source`. The original development checkout is separately retained on Mac2 under `/Users/m1/builds/pinkha-next-research-255b921a/linked-documents`.

## Actual native results

Mac1 job `job_1474a4cd3cef` ran the full original PinkhaKit package with the original TorahInspectorKit revision `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, tracked-clean. No stand-in package or dependency mirror was introduced.

Start: 2026-12-05 22:08:37.818612 UTC  
End: 2026-12-05 22:10:10.410900 UTC  
Apple Swift 6.4 (`swiftlang-6.4.0.34.1`), Xcode 27.0 (`27A266a`), arm64 macOS 27.  
Build: 86.76 seconds. Selected XCTest methods: **6 passed, 0 failures**, about 0.004 seconds. These are local Debug observations, not device latency or full-product performance claims.

The six actual methods were:

1. `testDefaultOrderMatchesOriginalBoardAndMissingRowsStayEmpty`
2. `testFilteringRetainsEveryOriginalNavigationAndDisplayField`
3. `testKindFiltersUseOriginalKindWithoutGuessingFromTypeOrTitle`
4. `testNewFiltersComposeWithOriginalBoardSearchAndSpaceCoverage`
5. `testRecentOrderUsesActualDatesAndKeepsUnknownDatesLast`
6. `testTargetFiltersKeepActualDocumentAndPassageTargetsDistinct`

All **227 source inputs** were byte-identical before and after. Package files, the original pin, and both root/package `.swiftpm/configuration/mirrors.json` absence states were unchanged.

The command was:

```sh
/usr/bin/xcrun swift test \
  --package-path /Users/m1/builds/pinkha-next-255b921a/related-navigation-native-source/Modules/PinkhaKit \
  --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-related-navigation \
  --cache-path /Users/m1/caches/pinkha-next-255b921a-related-navigation \
  --disable-automatic-resolution --jobs 1 \
  --filter PinkhaResearchRelatedDocumentListTests
```

The storage plan used job key `0569505b57e7b1f4d4b1526c`, with a 2 GiB incremental estimate. R2's preflight recorded two other `xcodebuild` process names; their full arguments were not captured, so this receipt does not claim the host was globally idle or assign them to a particular agent. The source checkout and test cache were exclusive to this worker.

## Retained failed invocation and App syntax boundary

R1 job `job_ff89a0e48bc3` ended at 22:06:53.097078 UTC with exit **64 before package compilation or XCTest**. The installed `mac-storage build` wrapper accepts Xcodebuild arguments and prepends `/usr/bin/xcodebuild`; supplying a SwiftPM command produced `invalid option '--package-path'`.

The actual wrapper source was read. Its explicit Xcodebuild-only behavior required the original manual SwiftPM command for R2. No host policy/configuration was changed. The R1 source and logs remain separate from the succeeding R2.

The two exact App files passed a real Swift grammar parse in R1. R2 reused that receipt after verifying all 227 inputs were identical, without repeating unchanged grammar checks.

- R1 native-invocation log SHA-256: `f555a936dbd118ff274d2e6cfafa47390a242869ce06f2f9cf7018aa6228f292`
- R1 receipt SHA-256, including the two-file grammar result: `f94de0328094658c3a5df97f4d3c6acaf6b71de13c7f654d03e60ce6077c5220`
- R2 native log SHA-256: `44d8f29a7d5987eafc28236b0a4fba2140386c9a834495c4810a26f1382d7330`
- R2 runner SHA-256: `5065fff23667771ac01f37c16522e76c0cba5d95b893743d2ef27cad1f0808a1`

Raw receipts, both source manifests, both runners and logs are retained at `/Users/m1/builds/pinkha-next-255b921a/related-navigation-native/`.

## Custody and remaining acceptance

The first sealing job `job_b3ed756063d0` was refused before its script ran with Mac1 `Errno 35 Resource temporarily unavailable` during later shared host pressure. It does not establish a sealed packet or archive copy. Original source, receipts and test cache were retained after that failed invocation. The successful sequel below leaves that failure unchanged.

### Successful source and native-bundle seal

At **2026-12-05 22:21:26.331420 UTC**, job `job_48cf3d0896c8` used the parent's already verified GCP → `sudo -n -u ubuntu -H` → pinned `scaleway-mac` SSH route. The exact Mac1 hostname and `m1` account were asserted. No key, host-trust, access or configuration setting was changed, and no source/build copy was created on GCP.

All 227 source inputs were re-read and matched the native manifests. The original fc4 dependency remained clean. A full-command-name/argument process check found no native process belonging to this test cache. The immutable packet contains the original source inputs, R1/R2 evidence and runners, and the **actual full XCTest bundle**. Every regular archive member was reopened and verified against its manifest.

| Artifact | Value |
| --- | --- |
| Packet path | `/Users/m1/builds/pinkha-next-255b921a/related-navigation-native/related-navigation-e804567-evidence.tar.gz` |
| Packet size / regular members | 6,755,306 bytes / 282 |
| Packet SHA-256 | `f0fc0685fb97c70371887d6f8628dc5d1a52baf6e9432b0c7f54b4130c4e3941` |
| Packet manifest SHA-256 | `d4472dd1ffd218db7489ab40b58e2d8f0f776dc8af54bb70141c6b45cda756cd` |
| Exact source manifest SHA-256 | `b08f281366c6b9f2119a36db7666dff6f583169e3a8e91991afe31e767986f14` |
| R2 receipt SHA-256 | `e5afbd2b698d7962d69367f1b40015760cb512bb82acd7aff924bae2a51bf5e9` |
| Native test executable size | 23,951,616 bytes |
| Native test executable SHA-256 | `c67821df31b26d39b781fe700cb5275a16b2c5cffb4968f4ebb6baabf7c9bb1a` |

The executable remains at `/Users/m1/caches/DerivedData/pinkha-next-255b921a-related-navigation/out/Products/Debug/PinkhaKitTests.xctest/Contents/MacOS/PinkhaKitTests`. This seal does not claim an independently executable bundle outside its original runtime. The packet is handed to the parent for independent intake and encrypted archival; neither a second-host copy nor encrypted PUT/GET is asserted by this worker at this checkpoint.

The Core results establish these six read-only projection behaviors. Actual App typecheck, mounted related-document selection/navigation, current-source changes, permissions, offline behavior, Hebrew/RTL layout, keyboard/VoiceOver, iPad/iPhone and full product acceptance remain open. The original T5 producer and broad IDEA05/IDEA06 tasks are not completed by this receipt.
