# Consumers to review before integration

Start with [workflows and scripts](path-dependents.tsv). The [compressed TSV](path-dependents-data.tsv.gz) covers manifests, docs, source carriers, catalogs and historical evidence. These are text matches against moved paths, changed symbols and UI identifiers. They can include old examples and miss paths assembled at runtime. Config contains signing variables to preserve. The team files under .agents use the project name in prose. Neither produced a changing path.

* The external component names PinkhaAnyOriginalEditor and PinkhaFootnoteGlyphComponent stay fixed. Tools/ManagedDocuments/OriginalRenderer/generate_framework_project.py generates the former and checks literal imports. The corresponding code paths need component builds.
* The shared SDK follows its local package and import names. Routes, error codes and fixtures stay intact. Linux uses folder, order, bookmark, authoring, semantic text, Torah metadata and export identifiers. Keep the shared fixture basenames and bytes. Go, protobuf, native exports and external flags are frozen.
* SwiftGen reads the Loc resources directory through a generic stencil. Neither its configuration nor the Sourcery templates had a branded reference here. The generated Swift enum and keys change with Workspace.xcstrings. No lockfile had a matching pin. Re-resolve packages when checking the integrated graph.

## Stage 1 and external selectors

Keep the workspace, folder, project, scheme, target, test filenames, suite names and preparation selector fixed. Inside the harness, change only lookups of changed IDs and modules. The preparation file follows its parent directory move. The following locations refer to the original tree.

| Producer | Reader | Integration action |
| --- | --- | --- |
| `AnytypeTests/Pinkha/PinkhaStage1AcceptancePreparationTests.swift:9` | `PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift:1548`, `Tools/PinkhaSimulatorGate/run_wave15_acceptance.py:115`, `.github/workflows/pinkha-fast-ci.yml:139,331` | Keep `PinkhaStage1AcceptancePreparationTests/prepareRealApplicationState`. |
| `PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift:946` | `.github/workflows/pinkha-fast-ci.yml:359,366`, `Tools/PinkhaSimulatorGate/run_wave15_acceptance.py:112` | Keep `PinkhaStage1AcceptanceUITests`. |
| `AnytypeTests/Pinkha/SDK06PendingSelectionTag.swift:5` | `Tools/PinkhaSimulatorGate/sdk06_tagged_selector.py:22`, `Tools/PinkhaSimulatorGate/sdk06_original_tagged_selector.py:22` | Coordinate `pinkhaSDK06Pending23` → `ktavimSDK06Pending23` and review the pinned selector manifest before running the gate. |
| `Anytype/Sources/Pinkha/RTL/PinkhaTextDirectionUIKitAdapter.swift:183` | `Tools/PinkhaSimulatorGate/t5_native_ui_r08.py:120,124`, `PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift:1062,1236` | The UI tests follow `ktavim.stage1.`. Update the external accessibility reader in the real rename. |
| `Anytype/Sources/Pinkha/Bootstrap/PinkhaEngineSceneView.swift:1292,1361,1381` | `PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift:1070,1075,1088` | Change the prefix and the selector and choices together. |
| `Modules/PinkhaAnyHanlin/Sources/PinkhaHanlinUI/PinkhaMiniAppsPresentation.swift:13,15` | `Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyMiniAppsJournal.swift:39`, `Tools/MiniApps/current_file_isolation_results.py:38` | Keep the wire key `pinkha.engine`. Its absence selects Heart and the request bytes feed the journal digest. Keep the four metadata checks and fixture uses in `PinkhaMiniAppsNativePreparationTests.swift:600,764` and `MiniAppsNativeAcceptanceUITests.swift:880,1065`. |

## Literal review

[The independent list](allowed-changes.json) enumerates every permitted change by base path and context. Swift entries show the preceding line and the current line with one value marked. Project and catalog entries show complete lines. All allowed Swift entries are accessibility producers or selectors, localization keys or tables, SwiftPM names or source paths. No other literal changes are authorized. Review of the remaining candidates found the following uses.

| Occurrence | Decision and reason |
| --- | --- |
| `PinkhaAuthoringCoordinator.swift:59`, `pinkha.authoring.open.` | Keep the UIKit menu identifier. The selection test uses a label at `PinkhaAuthoringAcceptanceUITests.swift:487–493`. Separate accessibility producers at lines 130 and 145 of the coordinator and the test at lines 478–481 change together. |
| `PinkhaNativeBlockQuestions.swift:235`, `pinkha-block-questions` | Keep the Hashable option identity used by `SelectionOptionsViewModel.swift:4–5` and `SelectionOptionsView.swift:10`. The separate accessibility modifier in `PinkhaResearchBlockQuestionsView.swift:580` changes. |
| `PinkhaDocumentAssociationsView.swift:106,204,221`, `pinkha.authoring.sources.originalOccurrenceReview` | Keep the SwiftUI identity and both scroll targets together. |
| `PinkhaReferenceRecognitionView.swift:36,97`, `pinkha.recognition.excerpt` | Keep the scroll target and Hashable view ID. Only the accessibility modifier at line 98 changes. |
| `PinkhaSpaceManifestStore.swift:15`, `PinkhaHierarchyMutationService.swift:14`, `PinkhaHierarchyRepository.swift:19`, `PinkhaTextDirectionPersistence.swift:9` | Preserve `EventLogger(category: "Pinkha")`. This custom class passes the label to Pulse storage in `Modules/Logger/Sources/Logger/Event/EventLogger.swift:28–30`. Only Logger, OSLog and os_log calls qualify. |
| `NativeApp/UITests/NativeLaunchTests.swift:1203–1205,1219,1228` | Preserve `pinkha.hanlin.connection.endpoint`, `.model`, `.credential`, `pinkha.hanlin.connect` and `pinkha.hanlin.composer` pending verification with the original Hanlin SDK. No tracked producer was found. The catalog lookup at `PinkhaHanlinStrings.swift:42` is separate. |

The reviewed view and menu identities above have no observed wire or persistent consumers. Indirect controls forward the identifier to accessibility. For example, `AnyHeartNativeSourceReviewView.swift:112–118,199–203` uses the count label only for the accessibility suffix. The five PDF path lookups locate source inputs. The eleven apparent interpolation changes in the review change Swift identifiers inside expressions, leaving the literal fragments intact.

## NSError domain consumers

No comparison with a renamed implicit Swift domain string was found in tracked product sources. `TorahSourceJSONGuardError` changes from `PinkhaKit.TorahSourceJSONGuardError` to `KtavimKit.TorahSourceJSONGuardError` under bridging, with no direct external reader identified. Keep `TorahNativeSchemaError`'s explicit domain in `TorahNativePropertySchema.swift:62`. The switches at `AnyHeartNativeSourceCaptureDiagnostics.swift:107` and `AnyEmbeddedRuntimeTests.swift:179` classify fixed system or Go domains and collapse other domains to a constant.

These sites emit raw domains. The types are statically visible candidates from the throwing paths. Open-ended callbacks and external implementations can supply other errors.

| Sink | Types to review before integration |
| --- | --- |
| `Anytype/Sources/Pinkha/Editor/PinkhaSemanticAnchorSelectionCoordinator.swift:253,296`, simulator-only diagnostic state | `TorahEditorSession.SessionError`, `TorahSemanticAnchorResolutionError`, `PinkhaSemanticTextAnchorError` and resolver failures. See `TorahEditorSession.swift:313–316,340–353,1474–1482`. |
| `Anytype/Sources/Pinkha/Torah/Properties/PinkhaPropertyPickerSelection.swift:62,68`, public OSLog field | `PinkhaPropertyPickerSelectionError` from `PropertyCreationViewModel.swift:154` and propagated property service errors. |
| `Modules/PinkhaAnyHost/Tests/PinkhaAnyHostTests/AnyDestinationNativeContentTests.swift:17,26–27`, native error JSON | `NativeDestinationControlFailure`, `AnyDestinationMigrationError`, `AnyDestinationContentVerificationError`, `AnyEngineError`, `AnyHostError`, `AnyPreparedMigrationError` and possible `PinkhaSemanticTextAnchorError` from the executor. The catch also accepts arbitrary client, filesystem and decoding failures. |

Check downstream telemetry and diagnostic readers before changing the modules. If a reader depends on a domain, arrange a separately reviewed explicit domain that preserves the original string and code. This toolkit does not edit error implementations.

## Stored and computed identities

* Keep implicit enum cases, CodingKeys, associated labels, Codable properties and their references. This covers AnyEmbeddedBuild, DocumentKind, AnyTorahQuoteSourceEncoding and the Stage 1 object ID. The base uses pinkhaHeart as a metadata string. The unit suite also exercises it as an implicit case. CaseIterable consumers still get the original raw values. The naming catalog uses the unbranded case suffix after `name.`.
* The changed code uses String(describing:), String(reflecting:) and type(of:) for diagnostics, probes, display, object identities and UIKit recognition. The code search found no direct persisted key built from a renamed type, interpolated metatype, _typeName or Mirror. #fileID labels a test assertion. #filePath also locates test inputs. No changed #function or bare #file reference was found. Reflection and implicit Swift NSError domains can still change with module names. Keep the explicit PinkhaKit.TorahNativeSchemaError domain and com.anytype.pinkha OSLog subsystem.
* NSClassFromString in TextViewWithPlaceholder looks up UIKit. No branded NSStringFromClass, explicit @objc runtime name, keyed archive class, storyboard/xib class, extension principal, BGTask, user activity, App Intent or Widget kind was identified. Preserve plist identities, notification names, menu identifiers, transfer types, App Groups and UTIs. The reserved pinkha.semanticAnchor.* namespace includes accessibility IDs.
* The static scanner cannot prove arbitrary runtime string construction. Recheck Shortcuts, restoration, archived objects, generated code and localized fallback paths in the built apps.

## Source hashes are a separate integration decision

The trial leaves expected hashes, payloads and provenance records intact. Renamed Swift source bytes cannot match old source hashes. Keep historical evidence attached to its original revision. Decide which checks need fresh, independently reviewed inputs before merging.

| Reader | What it checks |
| --- | --- |
| PinkhaPDFHebrewPunctuationReferenceTests.verifyPackageSources | PDFExport, PDFHebrewPunctuationTests and PDFLongBodyParagraphTests, plus a reference source binding |
| PinkhaPDFNumberedRootContextTests.testCaptureImmutableOriginalNumberedRootOracle | PDFExport and PDFLongNumberedRootFootnoteTests |
| Tools/AnyEnginePort/native_continuation_sources.py | Reviewed before/after SHA-256, Git blobs, declarations and provider fixture |
| Tools/AnyEngineValidation/native_whole_source/run_native.py | Source lengths and hashes, retained method body and resolver files |
| Tools/Validation/UnifiedDocumentsRichReadOnly12V5/mac_entry.py | SOURCE-MANIFEST.json and per-input digests |
| Tools/PinkhaHostedNativeUI/native_ui_context.py | Pinned native_ui_build_contract.json and control files |
| Tools/AnyEnginePort/refresh_reviewed_refactor_map.py | Reads EXTRACTION.json and computes Git object IDs |

At this base the PDF writer already misses the historical writer hashes. The three listed fixture files still match their pins before renaming. The Sefaria search inventory records an older commit and source digests. No active verifier referencing that inventory by filename was found. The index includes other historical manifests whose consumers may be external.

During the real rename, retain the exact original bytes of `PinkhaPDFHebrewPunctuationTests.swift`, `PinkhaPDFLongBodyParagraphTests.swift` and `PinkhaPDFLongNumberedRootFootnoteTests.swift` with the historical writer. Verify the SHA-256s at `PinkhaPDFHebrewPunctuationReferenceTests.swift:220–227` and `PinkhaPDFNumberedRootContextTests.swift:17–24`. Resolve the existing writer mismatch first. Run the original capture and renamed candidate comparisons on a Mac with PDFKit. If new references are necessary, review the source diff and rendered output independently before accepting new pins. Never replace a digest simply because the file changed, skip an assertion or rewrite historical fixtures.
