# Current MiniApps and Otzaria source/acceptance audit

## Finding

The external Otzaria adopter is present in **davidpovarsky/Maktabah**. The latest directly observed branch head is **16ecd00cebed29727cf86368da66668434f14839**, on `codex/otzaria-release-completion-20261129`. Its real iOS production presentation opens the **AnytypeOriginalEditor** SDK, captures native snapshots, and saves through the annotation owner. Its MiniApps coordinator acknowledges only a matching committed result receipt.

This is a positive **guarded external production-source adoption**. It does not establish a direct central Anytype-to-Otzaria application link, a current compiled SDK, or current end-to-end acceptance. The adapter retains `#if os(iOS) && canImport(AnytypeOriginalEditor)`; current SDK/product execution remains the owner's gate.

This audit made no source edits, host calls, compiler/test invocations, artifact downloads, Apple calls or ref changes. It whole-read and hashed 20 source bodies totaling 1,321,358 bytes and joined each to its primary Git tree entry.

## Exact external wiring

| Role | Original repository path | Git blob |
|---|---|---|
| Production UI | Source/ChavrusaText/Annotations/LocalEditor/AnnotationOriginalEditorProductionUI.swift | acad57d089e3c14c7e2ed4ec779a513663723942 |
| Native SDK adapter | Source/ChavrusaText/Annotations/LocalEditor/AnnotationOriginalEditorMount.swift | 6a625c7210b56bffea5a8f3f42876394a9599c44 |
| MiniApps receipt/ACK owner | Source/ChavrusaText/MiniApps/OtzariaMiniAppsCoordinator.swift | 2bf9ec508b79d37c342cacae3eb8f9e3ff33a0d3 |
| Account/session receive and close | Source/ChavrusaText/Annotations/LocalEditor/AnnotationOriginalEditorReceive.swift | 51e4e337c1b4ac9c9d5d423f8dadc0b65929e85d |
| Admitted write/drain lifetime | Source/ChavrusaText/Annotations/LocalEditor/AnnotationOriginalEditorLifecycle.swift | 36082d42989841439f1513426ebce28b305b9060 |
| Actual iOS source membership | Maktabah.xcodeproj/project.pbxproj | 805141949c93d201a6b2679da4355740978b2504 |

The production UI calls `AnnotationOriginalEditorMount.openLocalAnnotation`. The mount calls `AnytypeOriginalEditorModule.openExistingEditor` or `openLocalAnnotation`, obtains the actual `makeViewController()`, and captures through the SDK's native snapshot API. Native writes enter the original `prepareSave` / `save` / `saveMiniApps` paths. The MiniApps owner then checks both the receipt's mutation ID and annotation UUID before calling the original bridge ACK.

The project includes the mount and production UI in Sources phase **F30576E22FA46222005732C6**, owned by **Maktabah-iOS / F30576DD2FA46222005732C6**. This closes the loose-file membership question without claiming a runtime framework was present.

The original source adoption chain remains explicit: owner production **e6a4ea10…** → cherry-pick **6527b9b1…** → recorded release carrier **df87ef96…**. Primary tree comparisons prove the Source, Vendor, project, native-test and UI-test trees are all unchanged from df87 through the owner-note head de7 and the freshly observed 16ecd head. The three commits after de7 add one restored original settings receipt helper and five evidence files only. Full identities are in `gap-audit.json` and the original primary observations.

## Current Anytype behavior

Central source is **947f95730a7e45a1a3fc39cba369004fcfcd45d7**, tree **ce82056b8a3a74b63beeec060aed3d86db3c3678**.

The inspected source preserves these boundaries:

- The callback re-resolves the original request/result and exact engine, account, Space and document identity. Library routing requires the user's ready current session.
- Legacy capture is blocked while structural discovery or a structural document owns the surface. Capture rechecks after awaits; picker publication and launch recheck ownership. A successful mutating return stays pending when the document cannot mutate.
- The mounted coordinator clears its task before continuing R1/R2 consumption, and continues only after actual handling with the same active registration. Errors, cancellation and revoked ownership do not cause retry loops.
- Native source/result equality, durable dispatch fences, actual CAS/readback and a completed journal precede ACK. Unknown partially applied results remain refused; the newer-content preservation policy is unchanged.
- The external annotation session drains admitted revision work before closing its presentation. Its onDrained/native-await records remain distinct from remote-device acknowledgement.

No new concrete product defect was established. Adding a second adapter or substituting a package-only acceptance would not close the remaining runtime gates.

## Exact current mounted scope

The current inactive contract is `Tools/MiniApps/current_mounted_inputs.ready-false.json` (**2a8e7b83…**); its runner is **ce097147…** and admission is **a3a9aabe…**. All eight current mounted methods remain unexecuted at this scope.

| Existing method | What its actual run would establish |
|---|---|
| AnytypeTests/PinkhaMiniAppsNativePreparationTests/prepareMiniAppsDocument() | One original local Heart account, Space and Page fixture |
| PinkhaStage1AcceptanceUITests/MiniAppsNativeAcceptanceUITests/testNativeEditorPickerTextStudioReturnAndColdReopen | Real Text Studio warm and OS cold callbacks, plus reopen |
| PinkhaStage1AcceptanceUITests/MiniAppsNativeAcceptanceUITests/testDuplicateCallbackDoesNotInsertAgain | Real callback replay without duplicate visible content or warm-process replacement |
| AnytypeTests/PinkhaMiniAppsNativePreparationTests/verifyReturnedNativeDocument() | Original native Heart readback and exact receipt/ACK identities |
| AnytypeTests/PinkhaMiniAppsNativePreparationTests/applySelectedTextAndPreserveNewerNativeContent() | Native adapter selection, formatting/newer-content and file-readback behavior |
| AnytypeTests/NativeDocumentPublicationTests/testMountedMiniAppsLatestCallbackDrainsOlderResultBeforeItsOwnAcknowledgement | Actual mounted R2 callback while R1 is being consumed; both native receipts and ACKs |
| AnytypeTests/NativeDocumentPublicationTests/testMountedMiniAppsSingleConsumptionDrainsBothAlreadyPendingResults | A single consumption starts and drains both already pending results |
| PinkhaStage1AcceptanceUITests/MiniAppsNativeAcceptanceUITests/testAnyTextStudioWarmReturnAndColdReturnAfterOriginalAccountReopen | Actual Any warm return and cold OS launch; no ACK/write before explicit saved-account and Space reopening, then readback/replay/reopen persistence |

The two mounted native methods intentionally create two producer-boundary fixture records. Their reports explicitly deny companion-execution and physical-gesture claims. The Heart native adapter method similarly uses an isolated mailbox with actual native services; it is not another UI producer journey.

The Any cold method deliberately requires real UI reopening of the saved account and Space. It does not manufacture automatic account selection from callback data. Before that interaction it requires the pending unacknowledged result and absence of the applier journal.

The contract still contains historical aa1d placeholders and a previous companion proposal. It must receive a reviewed data binding to real qualified current App/UI and companion originals before activation. Current family-fixture companion source proposals do not supply a product or justify changing the imported production SDK pin.

## Remaining original checks

The existing source already contains further checks; this audit does not add or dispatch them.

| Remaining scope | Existing selector or owner |
|---|---|
| Full file round-trip, cold reopen, cancellation and replay | MiniAppsNativeAcceptanceUITests/testNativeFilesRoundTripColdReopenCancelAndReplay; Tools/MiniApps/file_acceptance.py |
| Engine/account isolation while returns remain pending | MiniAppsNativeAcceptanceUITests/testPendingReturnsRespectEngineAndAccountAcrossColdReopen, followed by PinkhaMiniAppsNativePreparationTests/verifyEngineAccountIsolationNativeHeartReadback(); Tools/MiniApps/isolation_acceptance.py |
| Additional Any native adapter/version/retirement cases | Five existing MiniApps methods in NativeDocumentPublicationTests; keep their owner cohort separate |
| iPhone/iPad, HE/EN, light/dark, accessibility, screenshots and performance | Separate original editor matrix owned by apple_release; the eight are not that matrix |
| Current Otzaria native editor, current-ledger 5000 applicability, CloudKit and two-client synchronization | Original external owners; no duplicate migration or SDK65bc artifact intake |
| Physical device and Release/internal delivery | Separate Root-owned product and signing gates |

Exact source paths, whole hashes, method selectors and limits are in `source-joins.json` and `gap-audit.json`.

## Preserved historical evidence

The Otzaria task retains component run **46271799237** at **f3bdcde904cc3cc7c1364598e97ca5cfcd296c71**: **111 fresh**, **16 reused replay cases**, and **two SQLite process reopens**. This is component evidence, not current original-editor native acceptance.

The old 5000-record acceptance remains attached to its historical source/SDK inputs. Source preservation of the planner/catalog and original schema/SQL literals does not independently qualify the larger changed current ledger or current native Read/CAS/close lifecycle. The outstanding owner request remains explicit.

The OriginalEditor task's latest retained notes report **SDK65bc run46344236369 failed** after framework/external-consumer build/signing and before successful EN/HE runtime observation. This audit did not fetch that artifact, watch that run or replace its custodian.

## Concrete next action

Root can relay the positive external path and project membership now. Continue the sole current App/companion product owners. Once those real products and complete source/native/SDK/fixture identities are qualified, bind the original inactive harness and execute its exact eight once. Keep file/isolation, external Otzaria, current migration, CloudKit and locale/device scopes explicit; no historical source or component receipt becomes a new full-product PASS.
