# Original renderer: complete native profile source mapping

## Scope and status

This source-only successor starts from Swift source `9980a1e903ebf266427dc6c575cbdee256907e64`. It adds the explicit `verified-unified-managed-complete-v1` selection to the original renderer generator. It changes no editor, document, UI, package, lock, native engine, test body, capability, signing or bootstrap implementation.

The generator creates a derived project and records source declarations. It does not resolve dependencies, compile, create a native binary, start a session or grant runtime/UI/distribution acceptance. Its existing acceptance fields remain false or `NOT_VERIFIED_BY_GENERATOR`.

## Exact source and artifact contract

| Field | Required value |
| --- | --- |
| Native source | `884f17a5450f3d2a384a9572fafb6a0f2a36ad61` |
| Native full source manifest SHA-256 | `9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f` |
| External producer source profile SHA-256 | `8a4ccc44cecbe0feb25186421b3adcad6785b7ad7dc720a37b580bc5a026c8ba` |
| Swift profile | `PinkhaUnifiedManagedCompleteRuntimeProfile` |
| Swift profile SHA-256 | `5511c205806f2badc325bc54f243469174544030d71635b8f5e4ab3b7736cd88` |
| Source identity condition | `PINKHA_MANAGED_COMPLETE_RUNTIME` |
| Existing ABI condition | `PINKHA_MANAGED_NETWORK_RUNTIME` |
| One binary owner | `ProtobufMessages.Lib` |
| Future artifact path | `Dependencies/ManagedCompleteMiddleware/Lib.xcframework` |
| Required original generated entry point | `MobileStartBoundWithManagedReadPolicy`, eight string inputs |

The original producer is pinned separately at `e8b5aa329b59c3d97a04b3cc080c627f6a293356`. The external profile hash above identifies its frozen descriptor; the generator does not claim to load or verify that external file or the future artifact. Actual producer input, output SHA, ABI/typecheck, runtime version, archive and consumer checks remain root-owned prerequisites.

The selected Swift profile must match its entire frozen body. Three existing source bindings are checked against both Git HEAD and their exact hashes before generation:

- `Modules/ProtobufMessages/Package.swift` declares the sole `Lib` binary target, selects `ManagedCompleteMiddleware` and supplies the complete and existing network ABI conditions.
- `Modules/PinkhaAnyRuntime/Package.swift` classifies the complete selection as unified, uses ProtobufMessages and declares no second `AnyLib` binary in that route.
- `Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift` selects the complete profile and directly calls the original eight-input symbol under the existing ABI condition.

These are source witnesses, not a replacement manifest evaluator or runtime check. The other four original selector manifests, Runtime version/policy checks and native ownership/lifetime code are retained from exact 9980 and must remain in the consumer source closure. The generator does not inject profile/ABI conditions into the original renderer targets; the existing SwiftPM package manifests own those conditions.

## Original-profile compatibility

The two prior profile rows are unchanged. Original parsing, target construction, source membership, signing, loopback ATS, scheme, test membership, package lock copying and acceptance fields are unchanged. For an original selector, the added complete-only witness block is not entered.

The source verification procedure runs the original `fcfc024e6de95450a441710cc304fc22bf560f002ea7c696e47221a1431cf813` generator and this generator against the same clean successor Git HEAD and the same four original test-source paths, with the same project basename. Every generated project/scheme/plist/workspace/lock byte must match for `verified-unified-managed-v1`. Only the manifest's `generatorSHA256` may differ; its remaining JSON must be equal. Both output copies are retained in the external source-generation evidence directory. A second run of this generator selects the complete profile and verifies the recorded source bindings; this is Python project generation only.

## Original pending DATA selection

The original source trees and four test files are inherited from 9980 and are byte-identical to the c629 renderer input. The remaining DATA scope is exactly:

1. `ManagedAnyStructuralProjectionTests/testOriginalOrderIdentityAndOpaqueReadSurviveProjection`
2. `ManagedAnyStructuralProjectionTests/testUnsupportedStylesAndIntrinsicFontsNeverBecomeWritableParagraphs`
3. `ManagedAnyStructuralProjectionTests/testForeignScopeCannotBeReinterpretedByChangingReference`
4. `ManagedAnyStructuralProjectionTests/testIncompleteAmbiguousOrReorderedNativeTopologyIsRefused`
5. `ManagedAnyStructuralOperationProviderTests/testFullReferenceAndOwnerRunMustMatchBothModeObservations`
6. `ManagedAnyStructuralOperationProviderTests/testChangedOrInvalidFrontierWrongModeAndOpenOutcomesAreRefused`
7. `ManagedAnyStructuralOperationProviderTests/testCurrentAndPendingObservationsRetainFullOpaqueReadAndOriginalIntentIdentity`
8. `ManagedAnyStructuralOperationProviderTests/testSameFrontierOrderDoesNotRewriteTheRetainedNativeRead`

After a separately admitted complete Lib producer and coherent latest renderer build, these eight methods can run once under their own actual admission. They do not qualify complete-window writes, the generated ABI, native policy, an embedded session, genuine HTTP delivery or UIKit.

The historical R5 UIKit method explicitly requires `.pinkhaUnifiedV1`/d527. Keep that pass and its immutable source/artifact attribution. Do not select that method on the complete profile or remove its original guard. All earlier passing methods remain historical; the source generator does not rerun them.

## Consumer intake and remaining original editor work

c629/R15/R17 remain input-qualified history. No obsolete c629/d527 compile is scheduled. The intended renderer intake is a distinct successor based on this 9980 child after the new complete Lib exists and passes its original producer/runtime prerequisites. Preserve the actual qualified Mac 78-pin lock and the original owned generated-source/dependency/Hanlin custody; do not replace it with a tracked Git or Foundation resolver lock.

The existing original structural provider is read-only and calls strict v2 `open()`; the preview model has no write permissions. This mapping does not implement complete-window editing. An independently reviewed source plan must connect the actual original Anytype event/save boundary to the same bound complete-window Store, immutable intent, canonical events, original CAS, native signing and durable journal/ACK/lifetime behavior. Old v2 refusal and all historical source/effect metadata remain mandatory.
