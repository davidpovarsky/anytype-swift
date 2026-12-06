# Original Swift concurrency runtime route — static evidence, no native load

## Actual scope

The bounded read-only route inspection ran at 2026-12-06T16:43:52.159146+00:00 and finished at 2026-12-06T16:43:54.041457+00:00. It inspected the original sealed f34 distribution and Xcode 27.2 metadata, with zero compile, link, simulator or test operations. All five actual command children and groups closed. The complete retained JSON is `original-swift-concurrency-route-r1.json`, 8,262 bytes, SHA-256 `783e19af91bcdd1cb5d05ee98faf648fde575efbc6caec8862e8bedb97fb884b`.

The earlier recursive inventory reached 41 genuine arm64 frameworks (1,002,143,280 binary-file bytes) and listed 60 original resource bundles (150,070,731 regular-file bytes). These totals are not a complete framework-directory copy estimate and do not prove which resources the new component will exercise. R1 fat-header parsing, R2 transport truncation, and R3 corrected topology are retained separately.

## Exact observed load route

| Original input | Actual recorded declaration | Implication |
| --- | --- | --- |
| AmplitudeCore, arm64, simulator platform7, minimum14.0 | Weak load `@rpath/libswift_Concurrency.dylib`; first LC_RPATH `/usr/lib/swift` | Expanding this recorded runpath gives the system install name below. |
| AnytypeOriginalEditor, arm64, simulator platform7, minimum27.0 | Strong load `/usr/lib/swift/libswift_Concurrency.dylib` | The original application framework already declares the same system runtime. |
| Xcode27.2 simulator `libswift_Concurrency.tbd` | `arm64-ios-simulator` target, install name `/usr/lib/swift/libswift_Concurrency.dylib`, original previous-rpath metadata | This is the actual compiler SDK declaration for the system install name. |
| Original SDK `mach-o/dyld.h` | The documented cache lookup API supports iOS14+ and distinguishes cached images from files on disk. | A missing ordinary file alone is not a missing dynamic image. |

The AmplitudeCore load-command output SHA is `db2f4833fb607769334e7365389df066fc2328fba8796249dcaa645c513f8e37`; the original editor output SHA is `0de7b96aa883649fc6a55e2dbcff34a93b72744fc1ce4e6a0f1c16edd068747e`. The actual simulator TBD is 83,728 bytes, SHA `84ec875d01f36b4dd1dc0424de4a04f5938cec6431a7e1538fd995acf203bc40`.

The historical secondary AmplitudeCore runpath names Xcode16.1's macOS toolchain directory. It has not been changed, selected as a simulator library, or used as authority for a substitute framework. A separate Xcode27.2 back-deployment dylib was observed and hashed at `usr/lib/swift-5.5/iphonesimulator/libswift_Concurrency.dylib`; this inventory does not authorize manually embedding or redirecting that library.

## Primary contract

Apple's [Run-Path Dependent Libraries](https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/DynamicLibraries/100-Articles/RunpathDependentLibraries.html) explains how dyld expands recorded runpaths. Apple's [macOS Big Sur release notes](https://developer.apple.com/documentation/macos-release-notes/macos-big-sur-11_0_1-release-notes.md) explain why filesystem existence checks cannot establish availability of system libraries held in the dynamic-linker cache. The macOS release note is background, not proof of this particular iOS simulator's loaded image.

The independently read **actual Xcode27.2 iPhoneSimulator SDK header** is the platform-specific contract retained here: 16,351 bytes, SHA `063806f7bf9787ac1a9290eb3211e1c1e51571a3bc0f30cbb58a69647bd21d2b`. Its read at 2026-12-06T17:01:57.286541+00:00 used 11,173,888 bytes peak reader RSS and no command children.

The conclusion is a statically explained route to an original system install name. Neither a successful simulator dyld lookup nor loading the original 41-framework closure has been executed by this phase.

## Meaningful next native gates

1. Preserve the exact original f34 declarations, testable modules, original Swift5/C++ settings, current three product sources and import-only test adaptations. After fresh owner/resource admission, emit the actual component module and typecheck the unchanged original14/candidate19 fixtures. This reviewed compiler phase remains **NOT_RUN**.
2. Build a separate downstream simulator test component with the original framework/resource closure and genuine XCTest runner, on the exact compatible Xcode27.2 toolchain. Its native project, full copied-input hashes, required resource paths and measured capacity must be frozen before allocation. Reuse of an owned simulator requires a fresh explicit device handoff/ownership check; no simulator is allocated here.
3. Let the original linker and simulator loader resolve the unmodified system-runtime route. Retain actual link or dyld errors. Do not replace missing modules, rewrite install names, inject a stand-in runtime, or claim availability from a host filesystem check.
4. Run the unchanged14 service baseline before the candidate14+5 storage cohort, retain genuine original failures and every owned Task/fixture cleanup outcome. Full SpaceShare UI, real RPC ACK, original App integration and the unstructured save-and-run lifetime remain separate gates.

The current original producer is still held. No current App, runtime, simulator, or PendingShare method is reported as passed.

## Resource exception and custody

The first load-command read's parent peaked at 20,299,776 bytes, but its largest closed `otool -l` child peaked at **149,291,008 bytes**, above the announced128MiB source-read estimate. This was reported immediately to root. The original output, actual command identities, closure and measured exception are retained. No large-framework introspection was repeated; follow-up uses the captured output and small original SDK text only. All subsequent binary hashing is streamed.

A GCP receipt-materialization attempt initially stopped at a Python/JSON Boolean decoding error before writing any file. Its source-only failure is recorded separately; the actual Mac read was not replayed. The corrected materialization decoded the existing compressed receipt and verified its original length/SHA.

No original SDK/source/cache/device was changed, no producer ownership was released, and the two closed upload cache roots still await native restoration, encrypted cold readback, and fresh retirement authorization.
