# Study board filtering and adaptive presentation — 2026-12-04

## Source scope

Implementation commit: `b44ae68c26be27e68a9f3ca17def055173cea155`.

Branch: `codex/pinkha-pro02-study-board-20261204`, based on shared source
`7c95fa7529cf96f3da058034408670030aa60b24`.

The board continues to display the original collected sources, block questions, and
current-Space related documents. It adds a common query over all three card types,
topic-aware source selection, stable natural ordering for linked documents, and a
two-column presentation when sufficient width is available. Narrow windows and
accessibility Dynamic Type retain a single list. The repository, native mutation
owner, storage, provider authority, and package pins are unchanged.

The original workspace model now associates a related-document result with the
source that requested it. Changing topics or the active source cannot briefly show
a previous source's backlinks or error under the new source.

## Exact changed inputs

| File | SHA-256 |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchModels.swift` | `cbca76eba2007dd7824d2f1c2bb0f20fb44ac08dca0007970a11f0471a8e51ce` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | `de2ac11c82f6880636853db4e53bbde6a96fe61b0dddbb3a1df36fb823e531c2` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift` | `7336730e19abc7c14081b04741967e3a73df97e87b0e51708de451e75f1379b5` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchBoardProjectionTests.swift` | `289b0f66f24d9e04913054c90e391c3b16fc346b04d230c616260d97d74e3180` |

## Native component qualification

Completed at **2026-12-04 14:18:42 UTC**, on macOS arm64 with Xcode 27.2
(27B52) and Swift 6.4.2.

The original PinkhaKit Swift package was compiled using its unchanged manifest
and original TorahInspectorKit dependency at
`fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. The dependency checkout was clean.
There were no replacement modules, native-owner stubs, package-pin edits, or
simulator builds.

Focused command: `swift test --jobs 1 --filter PinkhaResearchBoardProjectionTests`,
using the original package and isolated source, scratch, dependency, and module
cache paths recorded in the private receipt.

**Result: 7 tests passed, 0 failures.** Compilation took 39.75 seconds; the selected
XCTest methods completed in 0.004 seconds:

- Search requires every term to match across displayed fields in each card.
- Hebrew diacritic-insensitive search includes permitted retained excerpts.
- Current-Space scope, question state, and original document metadata survive filtering.
- Topic choices and backlink source selection survive a document-only search.
- Linked documents have stable natural order while retaining original IDs.
- Whitespace queries preserve basket order, distinct captures, and default question visibility.
- Unavailable backlinks preserve other results and their truthful coverage limitations.

The two exact original App files also passed `swiftc -frontend -parse`. This is
syntax evidence only; it does not establish App type checking, mounted behavior,
or iPhone/iPad acceptance.

### Qualification graph and post-publication binding

Technical transport interruption meant the focused run occurred before canonical
Git publication. Its source graph was the already qualified original PinkhaKit
package at `d10cf8118a6332ee68baafd3cbb38508059a7b4e`, plus the exact four
changed inputs above. The input manifest recorded that graph, all 170 source
inputs remained unchanged during the run, and publication subsequently bound the
four hashes to `b44ae68c26be27e68a9f3ca17def055173cea155`.

A mechanical comparison additionally confirmed that the original Package.swift
and the collected-source/question model definitions preceding the changed board
projection are identical between that package base and the published source.
Accepted changes to DOCX export, reference recognition, and repository
cancellation exist in the published branch's broader base but were not part of
this focused graph. These tests exercise the exact new board projection and
original value types; they do not qualify those unrelated integrations or the
complete current App.

## Evidence integrity

Private raw evidence is retained in verified copies on the development server
and the Mac used for qualification. Only sanitized source facts are published here.

| Evidence | SHA-256 |
| --- | --- |
| Input manifest | `08c99ee47dfa539fa7bda3b9ef661c8295c89fd4c7ceae65f9c0f4ab606846c9` |
| Native receipt | `845dde39e2266e3518e560912424d157b81f55861244944432c8ab6bb62e4645` |
| Native test log | `019748a843eca14c1cd0682e89c68e8dc4ad824707e47d41793ff026d5dd92f3` |
| Empty App syntax log | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| Mac source-binding receipt | `8d01035ec39a08f2eb1c06c078ad8af41c136abe63a3302585154aa8209ebe9c` |
| Canonical source-binding receipt | `1a2f297c456046e106dc56f9aa6f2856d56cac2ae42b9cd11f59a4b5d36bc8dd` |
| Five-file private evidence archive | `af834b40991cfa0a52cd8abd24bf9623883d7f36e7184e3afc40d2bff5db0ec2` |

## Remaining product acceptance

The IDEA06 parent remains open. The original application owner must still verify
wide/narrow iPad windows, iPhone, RTL, Dynamic Type, VoiceOver, live source changes,
native navigation, refresh/relaunch, permissions, and real multi-window data.
The component results do not release SDK/native producer ownership or establish
TestFlight readiness.
