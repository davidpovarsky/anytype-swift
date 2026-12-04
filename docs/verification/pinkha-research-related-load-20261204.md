# Research related-document refresh

## Source scope

Base: `60bd2f065e6e7d2e7f7e0d7a02ed20babbf4b4ad`.

The existing study workspace keeps the last accepted related-document snapshot while a refresh of the exact same capture and resolved canonical selection is in progress. The original native owner must pass its existing ownership validation before this begins. Native Space and object IDs, capture UUID and the original resolved selection ID form the presentation identity; string components are compared as UTF-8 bytes. Changing the relation behind the same basket UUID therefore changes the SwiftUI task identity.

The original repository's same-instance access notification clears the snapshot and retires its in-flight request synchronously. Late success, failure and cancellation cannot restore previous rows or replace a newer result. Disappearance cancels the owned retry task and clears its presentation. A new response must contain only the exact current Space.

The previous-result loading caption is explicit. Original document records, coverage and limitations remain intact. The workspace still uses the original canonical relation, repository, native owner, native read admission and document-opening callback.

## Conservative native error handling

The actual Object.Search error contract contains only null, unknownError and badInput. Object.Show additionally describes missing/deleted objects and an upgrade requirement. The original T5 adapter classifies only the exact current-read denial/invalidation pairs.

This change does not infer transient permission from these errors or from cancellation. Every failed or cancelled native refresh clears previous rows. It does not claim offline result retention after a failed native read, and adds no error-string classification or permission decision.

## Verification status

Implementation is prepared. The five new methods in `PinkhaResearchRelatedLoadStateTests` and exact App grammar parses are **NOT_RUN** at this source checkpoint.

The new tests cover preserved original snapshot/coverage while loading, byte-distinct identities and changed selection with a stable UUID, same-source invalidation with late completion, failure/cancellation clearing, and exact current-Space/resolved-selection acceptance.

Original package tests will be run in an isolated native graph. App grammar, package execution and mounted App acceptance will be reported separately. No native-owner replacement or fake T5 service is used. Original repository authority, full App, VoiceOver, physical devices, SDK and release acceptance remain open.

## Source SHA256

| Source | SHA256 |
| --- | --- |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | `f5dd399e53543364b7962e5ecffd7cd65b5d8ad2fc97f099bb2fec4b540ad691` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift` | `c1ee39f1724cbfe392c72051f963733ab235248bd9cad99ef1b7ee6f9d5c1533` |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchRelatedLoadState.swift` | `6a75d4bfdc4a896a9dae3c33c2a70eacb0c3afd69bc4e5b83fa5c6608b8d20db` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchRelatedLoadStateTests.swift` | `2a145b32af1ce751d962f3f5aa220fb333f4d60d6171c4cd7dcaf0c74436f381` |

## Preserved original boundaries

| Boundary | Bytes | SHA256 |
| --- | ---: | --- |
| model_native_suffix | 7306 | `20ee9fce7280b2be9a268ffcd5ce0e3137285b0785dff572369f7078e76570e9` |
| model_drop_reload | 1560 | `37d2d868ba4f441de7c869240fd80d4ebf5f1e180c1b88267d5f48d8136dc238` |
| view_picker_suffix | 5157 | `6aca4001f275153a989191e5d73c961668582809245637299c1d88f9752d32be` |
| view_source_question_rows | 7726 | `ad1d4f076a951617d2f8685003e1f48a7e8eb3622e4b6d7059feb010e9608bc0` |

The native model suffix contains original collect/save/retention/anchor and `readNative` methods. The original basket/question reload and drop flow, source/question rows and picker suffix are unchanged. No provider API, index, SDK source, package pin or durable persistence was changed.
