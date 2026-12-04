# Research question kinds — focused qualification

Implementation: `e048ab6a635d20b97fdd6e1cea43c41a3b3bd50e`

Base: `a113823ccd176e5fae77bfae64a0db950ccae818`

Source tree: `dec371c961ad96dbecc6aaa27f841c8ff04ed8b2`

## Behavior

The study workspace now displays each question's saved kind and offers an optional kind filter. The four labels and their existing editor order are shared by the list and editor: Needs study, Question, Proof to check, and Unfinished answer, with the corresponding existing Hebrew labels.

The filter intersects the current-Space, Open/All, and text/resolution search criteria. It leaves source, topic and related-document cards unchanged. The original projection initializer and defaults remain available; an omitted or explicit nil kind retains the previous behavior. The filter is transient presentation state and does not change stored question metadata.

The original Open/All control identifier `pinkha-research-include-resolved` and each row's exact localized Open/Resolved accessibility value are retained. The new kind control is `pinkha-research-question-kind`.

## Executed native component check

On 2026-12-04, the complete original PinkhaKit package was built with Apple Swift 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1), targeting arm64 macOS 27. The original TorahInspectorCore dependency remained `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`.

The focused selection was `PinkhaQuestionKindFilterTests`. All three new methods passed with zero failures at 17:20:55 UTC, in 0.004 seconds of test execution:

- `testEveryStoredKindHasItsOwnCurrentSpaceRowsInOriginalOrder`: four stored kinds, current-Space exclusion, original order and unchanged encoded question records.
- `testKindFilterCombinesWithExistingOpenAllControlAndResolutionSearch`: kind plus Open/All and text/resolution search, including an empty match.
- `testOptionalKindKeepsOriginalDefaultsAndDoesNotFilterOtherBoardCards`: original initializer defaults, explicit nil, unchanged source/topic/document cards, and exact coverage/limitations.

The Swift command and wrapper both exited 0. All 207 source, package, dependency and caller inputs matched their before/after SHA256 manifest. The source and dependency checkouts were clean. Existing accepted board/repository/formatter suites were not selected again.

Native receipt SHA256: `dda5f3690c34e3efa6a86223b64729e6a0dafe99643de59dd16e57d4518400f8`

Input manifest SHA256: `0c19bf35193e6abe625d72eaf5ca55a769171e28ee9b6df382c344b7414772d8`

Native log SHA256: `34aaea263c5b5245155c3d0209df0b83a729494eebf28e0e539e161af6a67268`

## Separate App syntax check

The exact WorkspaceModel, WorkspaceView and ResearchEditors files each passed `swiftc -frontend -parse`, exit 0. The parse receipt SHA256 is `45b33054d54dfbbd332fdfa450d7dbaf9addb09cf7dd765bb03a3179a0b4b9f2`.

This is syntax qualification, not whole-App typechecking or mounted UI, VoiceOver, native save/reopen, Undo, account/Space transition, or iPhone/iPad acceptance. Those original product gates remain open.

## Source preservation

Byte comparison against the base retained the WorkspaceModel suffix beginning at `prepareSourceDrop`, the original editor save/anchor suffix, the original source-picker suffix, the question and collected-source schema prefix, and the original Open/All control/value. No original repository, native writer/reader, SDK, provider, package pin or persistence method changed.

| File | SHA256 |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchModels.swift` | `544574ba0bd61495ffb92d7b5b833c41087b180b2f341c756d36a019aec6ef26` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | `124f6ad378c3cb947f0bd9f28e51b4582895aa0f50e9f55ab81cf3c10627b9e2` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift` | `b060366333fc31c3a0dbc2de93536f3b13a3fd753724a1049553bfc3c26eaffa` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchEditors.swift` | `f1051bd607e2a53ca5f7f173321073413d7ff66e1f5796fbf2de9e8ca8e5c497` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaQuestionKindFilterTests.swift` | `1c866e9e3a9c44d1294a1bbb8e84d7c604f0e3a28a8032e7af7129c9f8c79af4` |

## Evidence custody

The closed eight-member evidence packet is 14,181 bytes, SHA256 `583d900c49ec8dc2eeeea35ee159942a93d9054b12fce1dd231ecafc1bc725e7`. Its seven payloads and manifest were independently read back and verified on the Apple build host and Google development host. Private runtime paths and logs remain in the project evidence store; this document contains the sanitized qualification only. No broad research-task or release completion is claimed.
