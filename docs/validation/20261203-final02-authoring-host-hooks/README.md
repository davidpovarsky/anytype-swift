# Original native authoring host integration seams

This dependency-explicit source leaf implements the two original hooks requested by FINAL04 in Asana story `1221151401194300`. It starts from shared `c2ab7fbb5b3e932f7a50cad0baf203903d54f428`.

## Exact source change

- `EditorPageController.swift`: add one weak `pinkhaAuthoringHost: PinkhaAuthoringNativeHostModel?` reference. It is presentation state only; no new writer, document, storage owner, navigation object or registry is created.
- `EditorPageView.swift`: wrap the same existing `EditorSwiftUIViewContainer(viewController: stateModel.viewController)` in `PinkhaAuthoringNativeHost(editor: stateModel.viewController) { ... }`. Its StateObject, assembly, exact controller instance, status bar, MiniApps detach, Home panel, dismissal and alert modifiers are retained.

The downstream host belongs to FINAL04 and is responsible for composing the original editor and original HomeWidgetsCoordinatorView, inheriting the actual per-window SwiftUI `pageNavigation` environment. This leaf does not implement a host substitute or change either native Home or PageNavigation. The previously explored Router accessor was never published and is not part of this change.

## Required companion source

At creation of this leaf, the precise class/view API was supplied in the above owner-authored contract, while the implementation was not yet present in public FINAL04 `ec87df2ec6bb8a10fec5152e599a5dd4d56735ea`. The combined candidate must include FINAL04's actual `PinkhaAuthoringNativeHostModel` class and `PinkhaAuthoringNativeHost.init(editor:content:)` view implementation before App typecheck. This leaf alone is not a build-qualified product. No fallback class, stub, compile-out switch or alternate editor is supplied.

The actual host source still needs an API/compilation-guard review when the owner publishes it. Its original editor content must keep the same controller/document/writer identity across sidebar visibility changes. The existing coordinator retains responsibility for mounted-owner and lifetime checks before navigation or presentation.

## Parallel provider preservation

Current shared source and forward provider source are deliberately separate inputs. The forward files in this evidence directory are exact three-way results against `4cf10365e4b5b5b5e35da13afd33eb9771376c94`; they are review artifacts and do not replace the production files in this leaf.

| File | Shared preimage | This leaf | Forward preimage | Forward merge |
| --- | --- | --- | --- | --- |
| Controller | `9efd2f80` | `f0d0f93f` | `d3c629a9` | `eb3a5ca0` |
| View | `6240f3c7` | `edbb76d0` | `ce3fbaed` | `97a723a3` |

Both merges are conflict-free. Inverse three-way merges restore each complete parent byte-for-byte, including the forward prepared-provider implementation and `onNativeEditorChange` callbacks. The source map updates only the two existing rows; all 162 rows and historical baseline/inherited evidence remain. Forward provider qualification and its own retention mapping remain with its owner.

## Verification and limits

The four complete Swift source variants passed a fresh Mac1 Swift frontend syntax parse using the original Page154 flags and the iOS27.0 Simulator SDK. The receipt records each exact Git blob, SHA256, command and empty diagnostic output. Syntax does not establish dependency resolution, typecheck, actual mounting or native behavior.

Original App typecheck and native/UI acceptance remain NOT_RUN for these hooks. The existing real gates must establish stable editor identity, sidebar show/hide, original scrolling, independent window routing, original Home actions, focus/selection, editor retirement, dismissal and current Hebrew/English UI parity. The active original App R3 source was not modified. No previously accepted native test was repeated.
