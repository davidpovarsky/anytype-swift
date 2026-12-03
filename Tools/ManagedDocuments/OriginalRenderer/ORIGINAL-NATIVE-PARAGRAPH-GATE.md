# Original UIKit paragraph to the shared native owner

Status: SOURCE_ONLY — NOT_COMPILED / NOT_RUN.

The new standalone test is `ManagedAnyOriginalNativeEditorTests/testOriginalUIKitParagraphUsesOneNativeOwnerAndReopensAfterSave`, in `AnytypeTests/ManagedOriginalEditor/ManagedAnyOriginalNativeEditorTests.swift`. Its original-renderer base is `7bc60135a038c16cf786a9c29dc7b7e11c12dfd2`. That base completed build-for-testing; its earlier ten projection tests did not execute because Simulator service creation failed with error 35. Neither fact qualifies this new method.

## Actual path under test

One disposable `AnyNativeApplication` opens its original native owner. The public headless `AnyNativeManagedWorkspace.attach` borrows that owner and its existing account/Space recovery journal. The SDK creates one managed document inside an awaited scoped callback. No custom Pinkha root screen, Heart owner, test backend, or second document store is introduced.

The prepared mount instantiates the current original `EditorPageController` and `TextBlockContentView`. The test finds the row by its exact native block ID, acquires its real UIKit text input, verifies a UTF-16 selection and natural Hebrew direction, then calls its original `UITextInput.insertText`. The test never invokes a model/text-service/SDK mutation for that edit. It awaits the original durable queue's signed acknowledgement and separately reads the saved native bytes.

The child then closes without closing the workspace. A fresh original mount must display the same native document and saved text under the same owner, with one acknowledgement and no echo write. Parent revocation disables the view and joins its admitted operations.

This is a UIKit input and native-storage integration gate. It does not establish physical keyboard/accessibility tapping, structural Return/merge operations, forced writing direction, three installed applications, peer synchronization, or macOS UIKit support.

## Immutable native input and execution

This method explicitly requires `AnyEmbeddedBuild.pinkhaUnifiedV1` and the retained native source `d5279d963e2ae43d554956981fd7e484e19bdfe4`. The accepted simulator Lib SHA-256 is `e7c3a6e29d7b5a88fe9ab17ddb2290bde89db806d7efcdd30d304d04e5546756`. Use the unchanged `verified-unified-managed-v1` selection. Do not relabel a newer source/structural artifact as this input.

The generator must explicitly include this new test source in addition to the desired existing source; ordinary source discovery must not silently omit it. Compile it in the actual `PinkhaAnyOriginalEditorTests` target and require discovery/result of the exact method. Use the already-owned explicit simulator destination, parallel testing disabled, and the sole shared Apple runner admission. No new native producer or previous accepted cohort is requested.

## Retained evidence

Only synthetic fixture data is used. Private failure/success-stage receipts, the native directory and original journal are retained for custody and later scoped cleanup. They contain identifiers and stage information, never secret keys or mnemonic values. UIKit screenshots and a JSON receipt are attached to XCTest. The receipt's terminal stage is only “completed-awaiting-XCTest-result”; an actual zero-failure XCTest result is required before reporting acceptance.

Source SHA-256: `9dbc24cf1056ca441cd511e39647fa17a916919a18854b044c2788836d7c6bab`.

Independent source review corrected the external test's access to an internal native network getter. The test now supplies its exact original fixture network ID as the expectation; the public attach/service still validates the actual native owner and network. No native API was expanded. The private receipt includes the retained synthetic fixture directory for custody. Compile/runtime remain NOT_RUN.
