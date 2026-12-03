# Current original renderer: resource and native closure

## Scope and immutable source

This is a source audit for the new **PinkhaAnyOriginalEditor** framework. The
audited input is `842131109b43bcdeb14027a7355a13dc44de681c` from the current
Anytype source line. The comparison baseline is
`c94c5db54b8582e91c681d555d23ba899fbb2921`.

The companion [resource-closure-manifest.json](resource-closure-manifest.json)
records exact source Git blobs, SHA-256 hashes of committed bytes, package
resource tree IDs, font hashes and the native artifact selector. It also records
whether each inspected source blob is identical at the baseline. This is not a
built framework manifest, a resource lookup test, a native ABI qualification or
three-app acceptance. No tests or builds were run for this audit.

The framework must use these current renderer sources and the coherent current
package graph. Historical `75a`/`e973` extracted editor sources or their
native libraries are not interchangeable with this closure.

## Application entry point and safe resource initialization

`Anytype/Sources/ApplicationLayer/AppScene.swift` is the sole `@main` found
under `Anytype`. It constructs the app delegate through
`@UIApplicationDelegateAdaptor(AppDelegate.self)`. Exclude this file from the
framework target. A host mounts the prepared original renderer directly; it does
not create an `AnytypeApp`, `AppDelegate`, application coordinator or root
Pinkha scene.

`Anytype/Sources/ApplicationLayer/AppDelegate.swift` is not a resource
initializer. Constructing it eagerly resolves original application services,
including session tracking, push notifications and middleware shutdown. Its
launch callback calls `AppConfigurator.configure()`. None of those steps is
required for the resource loaders or font registration inspected here.

Give the framework its own framework Info.plist/build metadata. The application's
`Anytype/Supporting files/Info.plist`, scene manifest, launch screen, permission
declarations and app startup policy are not resource prerequisites to copy into
the embedding host.

## Original resource owners

Keep the existing packages and their resource bundles as declared by their
manifests. Do not flatten their generated Swift sources into a different module
while leaving `Bundle.module` lookup assumptions unresolved.

| Package manifest | Original processed resource root | Loader |
| --- | --- | --- |
| `Modules/Assets/Package.swift` | `Modules/Assets/Sources/Assets/Resources` | `Sources/Assets/Generated/Assets.swift`, `Sources/Assets/Image+Create.swift` |
| `Modules/Loc/Package.swift` | `Modules/Loc/Sources/Loc/Resources` | `Sources/Loc/Generated/Strings.swift` |
| `Modules/DesignKit/Package.swift` | `Modules/DesignKit/Sources/DesignKit/Resources` | `Sources/DesignKit/Fonts/Generated/Fonts.swift` |
| `Modules/ProtobufMessages/Package.swift` | `Modules/ProtobufMessages/Sources/Loc/Resources` | `Sources/Loc/Generated/Error+Localization.swift` |

These generated loaders use their private `BundleToken`: `Bundle.module`
when built through SwiftPM and `Bundle(for: BundleToken.self)` otherwise.
The original `Services` manifest declares no resources of its own; it depends
on `ProtobufMessages` and other original modules.

The resource roots contain 1,964, 3, 6 and 1 tracked files respectively at the
audited input. Their exact recursive tree IDs and reproducible `git ls-tree`
hashes are in the JSON manifest. These counts describe source files, not the
names or contents of compiled asset catalogs or produced resource bundles.

A scoped search of the original TextEditor renderer, its PresentationLayer/Common
helpers, Services sources and Protobuf localization found no `Bundle.main`,
implicit `UIImage(named:)`, literal `Image("...")`, `UINib` or
`forResource:` dependency. The package-local font lookup is explicit and is
covered separately below. This bounded result does not certify every library
or every source file in the application.

The deliverable must retain the actual resource bundles emitted by this same
package build and make them reachable by these original loaders. Record the
produced bundle paths/hashes during framework packaging; a successful link alone
does not prove resources were embedded. Reuse the existing bundle accessors
rather than adding a fallback to the host's main bundle.

## Fonts without Heart startup

`Modules/DesignKit/Sources/DesignKit/Fonts/Generated/Fonts.swift` exposes
`FontFamily.registerAllCustomFonts()`. It visits the existing
`FontConvertible` values and registers their resource URLs with CoreText.
The regular UIKit/SwiftUI font constructors already call
`FontConvertible.registerIfNeeded()`, so explicit registration is optional.

The six committed font files are:

- `IBMPlexMono-Regular.ttf`
- `IBMPlexMono-Bold.ttf`
- `IBMPlexMono-Italic.ttf`
- `IBMPlexMono-BoldItalic.ttf`
- `Inter.ttf`
- `Riccione-Xlight.ttf`

They reside under the DesignKit resource root's `Fonts` directory; exact hashes
are recorded in the manifest. This path uses UIKit/CoreText and the DesignKit
bundle only. It does not create a Heart account, Any owner, storage journal,
native session or application delegate. No host `UIAppFonts` entry is required
by these registration calls.

The generated `FontConvertible.font(size:)` fails if the requested font cannot
be initialized. Package the original resource bundle; do not silently replace
it with a system font and claim the original renderer was qualified.

## One selected native binary in the package graph

Package resolution and build must use the explicit selector:

```text
PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-v1
```

With this selector:

1. `Modules/PinkhaAnyRuntime/Package.swift` sets its binary target list to
   `[]` and depends on the existing `ProtobufMessages` product.
2. `Modules/ProtobufMessages/Package.swift` declares the one `Lib` binary
   target at `Dependencies/ManagedMiddleware/Lib.xcframework` and enables the
   existing combined/managed compile flags.
3. `Services` and `PinkhaAnyRuntime` share that same package/module identity.
   `PinkhaAnyNative` reaches it through `PinkhaAnyRuntime`.
4. `Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift` supplies
   the original `Lib.MobileStartBoundWithResult` bridge. Its exact managed
   runtime profile is separately recorded in
   `Sources/PinkhaUnifiedManagedRuntimeProfile.swift`.

Without a unified selector, the runtime manifest may add a standalone
`AnyLib` target. A new original-renderer build must refuse a missing/wrong
selector instead of accidentally combining standalone AnyLib with Lib or a
historical extracted SDK binary.

The combined library contains original Heart and Any code in one shared Go
runtime. That binary fact alone does not establish one storage owner. The
prepared managed renderer must still borrow the existing Any
account/Space/session/journal lifetime and leave the original Heart
application/account factories uninstantiated. The existing default Heart
assembly stays unchanged for its own route.

## Framework handoff

Use a separate current-source framework target named `PinkhaAnyOriginalEditor`
with `PINKHA_MANAGED_ORIGINAL_EDITOR` on its managed provider/projection sources.
Retain the original source files and protocol implementations, exclude
`AppScene.swift`, use the explicit prepared dependency bundle, and preserve the
existing package/resource/module boundaries.

The next framework producer owns validation of its exact generated target,
resolved native graph, packaged resources and genuine renderer mount. It must
retain this audit's source pin separately from its resulting build pin and
runtime receipts. The prior custom Any-native UI and shared SDK native tests
remain evidence for those components; they are not substituted for the original
EditorPage framework's runtime acceptance.
