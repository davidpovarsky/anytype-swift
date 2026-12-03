# Explicit embedded structural native hosted fixture

This source staging adds the existing, reviewed synthetic native test to the original `PinkhaAnyNativeHostedTests` target. It does not start a build or test. The shared Apple slot is held by OTZ-PRO03 and then Hanlin; dispatch requires a new concrete allocation and actual resource admission.

## Exact selection

Use both environment variables throughout package resolution and compilation:

```sh
PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-structural-v1
PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE=1
```

Select the original `NativeApp/AnyNative.xcodeproj`, scheme `PinkhaAnyNativeHostedTests`, configuration `Debug`, and set `PINKHA_MANAGED_TEST_CONDITIONS=PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE`. Select only:

```text
PinkhaAnyNativeHostedTests/AnyManagedStructuralNativeTests/testOriginalManagedSourceStructuralKeyboardAndProtectedOwnerReopen
```

The test is guarded by `DEBUG && PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE`. The original Host package separately needs the same opt-in because an Xcode test-target condition does not configure its SwiftPM dependency. Both manifests reject invalid opt-in values and reject `1` with any other or missing artifact selector. Host defines the acceptance hook only in Debug; Native defines it only on the Debug test target. No global Swift compilation override is used. Default and opt-out package graphs have no added dependencies; Release does not define this hook. Under the explicit opt-in, Native's test target declares the existing local SDK and dynamic ProtobufMessages products it directly imports. Production Native target dependencies remain unchanged.

Install only the exact retained simulator product from native source `5807ad5d23e7c842bb4c92e58dbee44f4823f2d7` under `Dependencies/ManagedStructuralMiddleware/Lib.xcframework`. Its Lib SHA-256 is `540dee2a2c47668977664d44ad54f3fa98367ddab7ffa07802c927350229212e`. The existing Runtime manifest selects no standalone AnyLib for this unified profile; ProtobufMessages supplies one original Lib. No producer or profile change is part of this staging.

## Acceptance boundary

Keep the original private TestHost entitlements, signing, loopback ATS policy, protected account vault, journal, owner, and exact runtime checks. Preserve a failed fixture's original database, private journal, protected synthetic credential and sanitized receipt. Do not export credentials, phrases, tokens, or raw private databases. Test inventory and a terminal XCTest result must prove the selected method actually executed; a successful compile or an omitted guarded method is insufficient.

The fixture covers local source/asset/structural activation, native keyboard edit/split, and same-process protected owner stop/start through the existing original store. It is not a mounted UIKit journey, OS-process crash, signed three-app identity or remote ACK proof. The production structural capability flags remain false, and the public qualified entry must still reject. Native 5807 remains an offline/build candidate: the separately discovered raw-peer signed-account transport gap has not been qualified by this test.

The source-level PBX audit verifies exactly two new objects and one append to each existing test group/source phase; every existing build configuration, package product, target and other object remains unchanged. `source-staging.json` records the exact provenance. These are static preparation checks, not Swift manifest evaluation, compilation, native execution, or product acceptance.
