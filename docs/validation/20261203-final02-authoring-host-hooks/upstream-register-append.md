## FINAL02 original native authoring host seams — 2026-12-03

- Scope: `EditorPageController.swift` adds only a weak `PinkhaAuthoringNativeHostModel?` presentation reference. `EditorPageView.swift` wraps its unchanged `EditorSwiftUIViewContainer` in the downstream `PinkhaAuthoringNativeHost` using the same `stateModel.viewController`.
- Purpose: allow FINAL04's existing sidebar to compose the original editor and original HomeWidgetsCoordinatorView with inherited per-window `Environment.pageNavigation`. These seams do not create a document, writer, storage owner, navigation object or global registry.
- Retention: all current factory, StateObject, controller, focus, MiniApps, Hanlin and lifecycle code remains. The forward 4cf merge retains the PRO02 provider changes and `onNativeEditorChange` callbacks; exact inverse-merge receipts preserve both parents.
- Dependency: the separately owned FINAL04 host type and view API from Asana story `1221151401194300` must be present in the combined candidate. The two-hook leaf alone is not a build-qualified product.
- Acceptance: original App typecheck, inline sidebar lifecycle, same-controller identity, real scrolling, per-window Home navigation, cancellation/retirement and current UI parity remain required. No native or visual PASS follows from source/merge verification.
