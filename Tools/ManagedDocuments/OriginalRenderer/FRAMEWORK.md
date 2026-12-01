# Current original renderer framework

The generated module is `PinkhaAnyOriginalEditor`. It compiles the current
original Anytype `EditorPageController`, text and table renderer and their
existing source graph. It is distinct from the historical75a
`AnytypeOriginalEditor` distribution. Source compilation, actual native mount,
legacy coexistence and distribution acceptance each require their own receipts.

Run `generate_framework_project.py` in an isolated, materialized source checkout.
It derives a separate project beside `Anytype.xcodeproj`; the original project
and application source remain unchanged. The only production source membership
exception is the original `ApplicationLayer/AppScene.swift` application entry.
The derived target compiles existing AppDelegate/AppConfigurator source but does
not invoke their startup path. The sole original application entry is excluded.
App Git hooks, Google configuration scripts and embedded app extensions are omitted.

The separate `PinkhaAnyOriginalEditorProbe` UIKit host creates only a window.
The actual native owner is explicitly prepared by selected tests or by a
consuming application and borrowed by the renderer. There is no automatic engine
boot or second storage service in the host. Original tests can be included with
repeated `--test-source` arguments; they must explicitly import
`PinkhaAnyOriginalEditor`. The generator never rewrites production or test Swift.

The environment must contain
`PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-v1` throughout both package
resolution and build. In this original supported mode, PinkhaAnyRuntime reuses
ProtobufMessages and declares no standalone AnyLib binary. ProtobufMessages
selects the single verified `Dependencies/ManagedMiddleware/Lib.xcframework`.
The generator does not download, create, replace or qualify that native artifact.
The Apple build owner must verify the exact Lib/ABI/source inputs before dispatch.

The framework directly links the existing original app's package products,
plus the current PinkhaAnyNative and UnifiedDocumentsSDK products. Original
resource bundles and dynamic dependencies must travel with the consumer graph;
see `RESOURCE-CLOSURE.md` and its source/hash manifest. Fonts are registered
through the original DesignKit resource APIs, with no original AppDelegate.
The probe embeds the same original dynamic framework products and the new
renderer framework, without adding another Lib or a historical framework.

The derived Debug framework is initially a coherent source/compile target, not
a stable binary ABI promise. The generator requires an exact matching Git HEAD and clean tracked inputs,
verifies each declared project/probe/test/lock file against that HEAD, and records
those hashes. Framework and test configurations explicitly enable
PINKHA_MANAGED_ORIGINAL_EDITOR as well as PINKHA_PREPARED_EDITOR_SDK, so the
managed source and its tests cannot be silently omitted. Its input manifest records
the derivation and required environment, but does not qualify the full exported
source/native/resource closure. Generate on Google after committing the selected source, then transfer the
derived project in the same separately verified exact source export. Do not
substitute an asserted commit in a Git-free directory. The Apple owner records
actual resolver outputs, generated package
resources, Mach-O dependencies, compile result and selected test receipts.
Publishing the source does not enable an unqualified renderer or source capability.

Example preparation (the immutable source commit and test paths must come from
the actual selected source):

```sh
PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-v1 \
python3 Tools/ManagedDocuments/OriginalRenderer/generate_framework_project.py \
  --repo /absolute/path/to/isolated/source \
  --source-commit FULL_ACTUAL_SOURCE_COMMIT
```

No Apple job is launched by preparation. Only the existing PRO-02 Apple build
owner dispatches builds/tests, and only new or concretely affected gates run.

## Explicit native artifact profiles

Generation requires one exact PINKHA_ANY_NATIVE_ARTIFACT value:

| Selector | Original native input | Profile |
| --- | --- | --- |
| verified-unified-managed-v1 | d5279d963e2ae43d554956981fd7e484e19bdfe4 | PinkhaUnifiedManagedRuntimeProfile |
| verified-unified-managed-source-v1 | 061dde6aa875bd275e1f45ce0763bee6de0d59b1 | PinkhaUnifiedManagedSourceRuntimeProfile |

The selected tracked Swift profile must exist at the actual source HEAD and
declare the frozen native commit, full source manifest and explicit compilation
condition. Its exact bytes are added to the generation receipt. The new source-v1
profile uses the separate ManagedSourceMiddleware artifact and cannot make the
retained d527 binary qualify for source operations. A checkout without that source
profile refuses source-v1 generation.

This generator verifies the selected source declaration and graph. It does not
produce or validate a native binary, establish its link closure, run a native
session, or accept the renderer UI. The Apple owner must retain the selected
environment through package resolution and compilation, verify artifact provenance
and runtime version, and report those results separately. The retained first
renderer gate on source55f42/d527 keeps its original inputs and receipts.

## Swift C++ interoperability

The current native Swift module uses C++ interoperability. Each generated
framework, probe and XCTest target explicitly sets
`SWIFT_OBJC_INTEROP_MODE = objcxx` in every inherited configuration so that its
imports use the same mode. This is target-local: the original app and its
original configuration objects are preserved by the generator's existing
structural equality check. The receipt lists the generated targets and mode.

The package dependency must also declare its own interoperability setting;
EngineHost's separate source fix is 2d5a27a5a8e1317caa91801a02365d3ecf33f11a.
The project setting does not rewrite Swift package manifests or qualify a build.
The first affected compile receipt was original-framework R3 on source55f42,
which failed while EngineHost imported PinkhaAnyNative without C++ mode. The
subsequent source2d5 R4 remains a separate, unchanged gate.

Apple documents this target setting in the [Xcode build settings reference](https://developer.apple.com/documentation/xcode/build-settings-reference).
Its [SwiftUsd package instructions](https://github.com/apple/SwiftUsd) specify
`objcxx` for C++ / Objective-C++ interoperability. Actual source compilation and
renderer tests still require the Apple owner's receipts.
