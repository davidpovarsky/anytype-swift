import Foundation
import Observation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration
import PinkhaHanlinCore
import HanlinHostContracts
@testable import PinkhaAnyRuntime
@testable import PinkhaAnyNative

@MainActor
final class NativeApplicationTests: XCTestCase {
    private func workspaceOrigin(account: String = "account", space: String = "space",
                                 network: String = "network") -> AnyNativeEngineChange.Origin {
        .workspace(.init(accountID: account, spaceID: space, displayName: "", networkID: network))
    }

    func testFailedDecisionRetainsNativeHoldAndStaleWindowCannotPublish() async throws {
        let change = AnyNativeEngineChange()
        var active = true
        let ticket = try change.begin(.accounts, ownsPresentation: { true }, isForeground: { active })
        active = false
        XCTAssertThrowsError(try change.commit(ticket) { XCTFail("Published from background") })
        active = true
        XCTAssertThrowsError(try change.commit(ticket) { throw CancellationError() })
        XCTAssertFalse(change.allowsForeground)
        let expected = UUID()
        let restored = try await change.restore(ticket, reopen: { _ in (expected, .accounts) },
            closeFailedOpen: { XCTFail("Unexpected failed restore") })
        XCTAssertEqual(restored, expected)
        XCTAssertTrue(change.allowsForeground)
        XCTAssertThrowsError(try change.commit(ticket) { XCTFail("Published stale ticket") })
    }

    func testEngineHoldRefusesForegroundAndReplayUntilMatchingCommit() throws {
        let change = AnyNativeEngineChange()
        let first = try change.begin(.accounts, ownsPresentation: { true }, isForeground: { true })
        var resumed = 0
        AnyNativeRootView.requestForeground(on: change, ownsPresentation: { true },
                                            isForeground: { true }) { resumed += 1 }
        XCTAssertFalse(change.allowsForeground)
        XCTAssertThrowsError(try change.begin(.accounts, ownsPresentation: { true }, isForeground: { true }))
        try change.commit(first)
        XCTAssertEqual(resumed, 0)
        let second = try change.begin(.accounts, ownsPresentation: { true }, isForeground: { true })
        XCTAssertThrowsError(try change.commit(first))
        XCTAssertFalse(change.allowsForeground)
        try change.commit(second)
        XCTAssertTrue(change.allowsForeground)
    }

    func testEngineRollbackReopensOnlyItsOriginalPickerOrDestination() async throws {
        let change = AnyNativeEngineChange()
        for expected in [AnyNativeEngineChange.Origin.accounts, .spaces(accountID: "account"), workspaceOrigin()] {
            let ticket = try change.begin(expected, ownsPresentation: { true }, isForeground: { true })
            AnyNativeRootView.requestForeground(on: change, ownsPresentation: { true },
                                                isForeground: { true }) { XCTFail("Duplicate reopen") }
            let generation = UUID()
            var opens = 0
            let result = try await change.restore(ticket) { origin in
                opens += 1
                XCTAssertFalse(change.allowsForeground)
                XCTAssertThrowsError(try change.commit(ticket))
                try expected.validate(origin)
                try change.validateBeforePublish(origin)
                return (generation, origin)
            } closeFailedOpen: { XCTFail("Matching destination must remain open") }
            XCTAssertEqual(result, generation)
            XCTAssertEqual(opens, 1)
            XCTAssertTrue(change.allowsForeground)
            XCTAssertThrowsError(try change.commit(ticket))
        }
    }

    func testEngineRollbackFencesAReplacedWindowBeforePublishing() async throws {
        let change = AnyNativeEngineChange()
        var live = true
        let ticket = try change.begin(workspaceOrigin(), ownsPresentation: { live }, isForeground: { true })
        var drained = false
        var replacementResumes = 0
        do {
            _ = try await change.restore(ticket) { origin in
                await Task.yield()
                live = false
                AnyNativeRootView.requestForeground(on: change, ownsPresentation: { !live },
                                                    isForeground: { true }) {
                    XCTAssertTrue(drained)
                    XCTAssertTrue(change.allowsForeground)
                    replacementResumes += 1
                }
                try change.validateBeforePublish(origin)
                XCTFail("Replaced window cannot publish the library")
                return (UUID(), origin)
            } closeFailedOpen: {
                XCTAssertFalse(change.allowsForeground)
                drained = true
            }
            XCTFail("Replaced window cannot restore")
        } catch AnyHostError.sessionClosed { }
        XCTAssertTrue(drained)
        XCTAssertEqual(replacementResumes, 1)
        XCTAssertTrue(change.allowsForeground)
    }

    func testEngineRollbackDrainsFailedOrMismatchedOpenBeforeReleasingHold() async throws {
        let change = AnyNativeEngineChange()
        let attempts: [AnyNativeEngineChange.Origin?] = [workspaceOrigin(account: "different"),
            workspaceOrigin(space: "different"), workspaceOrigin(network: "different"),
            .accounts, .spaces(accountID: "account"), nil]
        for destination in attempts {
            let ticket = try change.begin(workspaceOrigin(), ownsPresentation: { true }, isForeground: { true })
            var drained = false
            var normalResumes = 0
            var publications = 0
            do {
                _ = try await change.restore(ticket) { _ in
                    change.recordSuspension()
                    AnyNativeRootView.requestForeground(on: change, ownsPresentation: { true },
                                                        isForeground: { true }) { normalResumes += 1 }
                    guard let destination else { throw AnyHostError.sessionClosed }
                    try change.validateBeforePublish(destination)
                    publications += 1
                    return (UUID(), destination)
                } closeFailedOpen: {
                    XCTAssertFalse(change.allowsForeground)
                    drained = true
                }
                XCTFail("An unsuccessful reopen cannot restore the window")
            } catch AnyHostError.sessionClosed {
                XCTAssertNil(destination)
            } catch AnyHostError.wrongWorkspace {
                XCTAssertNotNil(destination)
            }
            XCTAssertTrue(drained)
            XCTAssertEqual(normalResumes, 0)
            XCTAssertEqual(publications, 0)
            XCTAssertTrue(change.allowsForeground)
        }
    }

    func testStaleWindowCannotCommitOrReopenAReplacementSession() async throws {
        let change = AnyNativeEngineChange()
        var live = true
        let ticket = try change.begin(.spaces(accountID: "a"), ownsPresentation: { live }, isForeground: { true })
        live = false
        XCTAssertThrowsError(try change.commit(ticket))
        do {
            _ = try await change.restore(ticket) { _ in
                XCTFail("Stale window cannot start a reopen")
                throw AnyHostError.sessionClosed
            } closeFailedOpen: { XCTFail("No open to drain") }
            XCTFail("Stale ticket cannot succeed")
        } catch AnyHostError.sessionClosed { }
        XCTAssertTrue(change.allowsForeground)
        let next = try change.begin(.accounts, ownsPresentation: { true }, isForeground: { true })
        XCTAssertThrowsError(try change.commit(ticket))
        try change.commit(next)
    }

    func testEngineRollbackRejectsBackgroundAndCancellation() async throws {
        let change = AnyNativeEngineChange()
        var active = false
        XCTAssertThrowsError(try change.begin(.accounts, ownsPresentation: { true }, isForeground: { active }))
        active = true
        let background = try change.begin(.accounts, ownsPresentation: { true }, isForeground: { active })
        active = false
        do {
            _ = try await change.restore(background) { _ in
                XCTFail("Background suspension supersedes a pending reopen")
                throw AnyHostError.sessionClosed
            } closeFailedOpen: { XCTFail("The workspace was already suspended") }
            XCTFail("Background workspace cannot be restored")
        } catch AnyHostError.sessionClosed { }
        let ticket = try change.begin(workspaceOrigin(), ownsPresentation: { true }, isForeground: { true })
        let cancellation = Task { @MainActor in
            var drained = false
            do {
                _ = try await change.restore(ticket) { origin in
                    withUnsafeCurrentTask { $0?.cancel() }
                    await Task.yield()
                    try change.validateBeforePublish(origin)
                    XCTFail("Cancelled restore cannot publish a live window")
                    return (UUID(), origin)
                } closeFailedOpen: {
                    XCTAssertFalse(change.allowsForeground)
                    drained = true
                }
                XCTFail("Cancelled restore cannot succeed")
            } catch is CancellationError { }
            XCTAssertTrue(drained)
        }
        try await cancellation.value
        XCTAssertTrue(change.allowsForeground)
    }

    func testReplacementMountReplaysJustOnceWhenOldTicketUnwinds() async throws {
        let change = AnyNativeEngineChange()
        var oldLive = true
        let old = try change.begin(.accounts, ownsPresentation: { oldLive }, isForeground: { true })
        oldLive = false
        var events: [String] = []
        for _ in 0..<2 {
            AnyNativeRootView.requestForeground(on: change, ownsPresentation: { !oldLive },
                                                isForeground: { true }) {
                XCTAssertTrue(change.allowsForeground)
                events.append("replacement")
            }
        }
        AnyNativeRootView.requestForeground(on: change, ownsPresentation: { oldLive },
                                            isForeground: { true }) { XCTFail("Stale mount") }
        XCTAssertTrue(events.isEmpty)
        do {
            _ = try await change.restore(old) { _ in
                XCTFail("Old owner must not reopen")
                throw AnyHostError.sessionClosed
            } closeFailedOpen: { XCTFail("Old owner never opened") }
            XCTFail("Old ticket must not succeed")
        } catch AnyHostError.sessionClosed { }
        XCTAssertEqual(events, ["replacement"])
    }

    func testReplacementDuringOrdinaryFailureDrainPreservesErrorAndOnlyResumesLiveOwner() async throws {
        enum ReleaseState { case active, background, removed }
        for state in [ReleaseState.active, .background, .removed] {
            let change = AnyNativeEngineChange()
            var oldLive = true
            var replacementLive = false
            var active = true
            var events: [String] = []
            let ticket = try change.begin(.accounts, ownsPresentation: { oldLive }, isForeground: { true })
            do {
                _ = try await change.restore(ticket) { _ in
                    AnyNativeRootView.requestForeground(on: change, ownsPresentation: { oldLive },
                                                        isForeground: { true }) { XCTFail("Old holder resumed") }
                    throw AnyNativeApplicationError.closed
                } closeFailedOpen: {
                    await withCheckedContinuation { (gate: CheckedContinuation<Void, Never>) in
                        Task { @MainActor in
                            defer { gate.resume() }
                            oldLive = false
                            replacementLive = true
                            for _ in 0..<2 {
                                AnyNativeRootView.requestForeground(on: change,
                                    ownsPresentation: { replacementLive }, isForeground: { active }) {
                                    XCTAssertTrue(change.allowsForeground)
                                    events.append("replacement")
                                }
                            }
                            AnyNativeRootView.requestForeground(on: change, ownsPresentation: { oldLive },
                                isForeground: { true }) { XCTFail("Stale request replaced the live request") }
                            XCTAssertFalse(change.allowsForeground)
                            XCTAssertTrue(events.isEmpty)
                            active = state != .background
                            replacementLive = state != .removed
                        }
                    }
                    events.append("drained")
                }
                XCTFail("The original failure must reach the scene")
            } catch AnyNativeApplicationError.closed { }
            XCTAssertEqual(events, state == .active ? ["drained", "replacement"] : ["drained"])
            XCTAssertTrue(change.allowsForeground)
            XCTAssertThrowsError(try change.commit(ticket))
        }
    }

    func testEngineReadinessTracksResumeCompletionWithoutASpace() async throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("native-readiness-" + UUID().uuidString, isDirectory: true)
        let application = try AnyNativeApplication(dataDirectory: directory,
            credentialService: "io.pinkha.native.tests." + UUID().uuidString)
        let session = AnyNativePresentationSession(application: application)
        XCTAssertFalse(session.isReadyForEngineChange)
        session.resume()
        let changed = XCTestExpectation(description: "Observed native task completion")
        let ready = withObservationTracking {
            session.isReadyForEngineChange
        } onChange: {
            Task { @MainActor in
                XCTAssertTrue(session.isReadyForEngineChange)
                changed.fulfill()
            }
        }
        XCTAssertFalse(ready)
        let observed = await XCTWaiter.fulfillment(of: [changed], timeout: 30)
        XCTAssertEqual(observed, .completed)
        guard session.isReadyForEngineChange else {
            await session.suspendAndWait()
            return XCTFail("The empty store never became ready")
        }
        let ticket = try await session.suspendForEngineChange(ownsPresentation: { true }, isForeground: { true })
        XCTAssertFalse(session.isReadyForEngineChange)
        try session.commitEngineChange(ticket)
        XCTAssertFalse(session.isReadyForEngineChange)
    }

    func testSceneFencedActivationRetriesOnlyTheInterruptedOrigin() async throws {
        let change = AnyNativeEngineChange()
        var active = true
        let expected = workspaceOrigin()
        let ticket = try change.begin(expected, ownsPresentation: { true }, isForeground: { active })
        var attempts = 0
        var drains = 0
        let reopened = UUID()
        let result = try await change.restore(ticket) { origin in
            try expected.validate(origin)
            attempts += 1
            if attempts == 1 {
                active = false
                change.recordSuspension()
                active = true
                AnyNativeRootView.requestForeground(on: change, ownsPresentation: { true },
                    isForeground: { false }) { XCTFail("Scene still fences ordinary foreground") }
                throw CancellationError()
            }
            XCTAssertEqual(drains, 1)
            try change.validateBeforePublish(origin)
            return (reopened, origin)
        } closeFailedOpen: { drains += 1 }
        XCTAssertEqual(result, reopened)
        XCTAssertEqual(attempts, 2)
        XCTAssertTrue(change.allowsForeground)
    }

    func testActivationAfterInterruptionRetainsOriginUntilVerifiedReopen() async throws {
        for activeAtRelease in [true, false] {
            let change = AnyNativeEngineChange()
            var active = true
            var events: [String] = []
            let expected = workspaceOrigin()
            let ticket = try change.begin(expected, ownsPresentation: { true }, isForeground: { active })
            let restored = UUID()
            do {
                let result = try await change.restore(ticket) { origin in
                    try expected.validate(origin)
                    XCTAssertFalse(change.allowsForeground)
                    if events.isEmpty {
                        active = false
                        change.recordSuspension()
                        active = true
                        AnyNativeRootView.requestForeground(on: change, ownsPresentation: { true },
                                                            isForeground: { active }) {
                            XCTFail("Same window cannot bypass the staged reopen")
                        }
                        throw CancellationError()
                    }
                    guard events == ["drained"] else { throw AnyHostError.sessionClosed }
                    try change.validateBeforePublish(origin)
                    events.append("validated")
                    return (restored, origin)
                } closeFailedOpen: {
                    XCTAssertTrue(events.isEmpty)
                    await Task.yield()
                    active = activeAtRelease
                    events.append("drained")
                }
                XCTAssertTrue(activeAtRelease)
                XCTAssertEqual(result, restored)
            } catch is CancellationError {
                XCTAssertFalse(activeAtRelease)
            }
            XCTAssertEqual(events, activeAtRelease ? ["drained", "validated"] : ["drained"])
            XCTAssertTrue(change.allowsForeground)
        }
    }

    func testMismatchAfterInterruptedReopenRequiresSceneRecovery() async throws {
        let change = AnyNativeEngineChange()
        let ticket = try change.begin(workspaceOrigin(), ownsPresentation: { true }, isForeground: { true })
        var starts = 0
        var drains = 0
        var normalResumes = 0
        var publications = 0
        do {
            _ = try await change.restore(ticket) { _ in
                starts += 1
                guard starts <= 2 else { throw AnyHostError.sessionClosed }
                change.recordSuspension()
                AnyNativeRootView.requestForeground(on: change, ownsPresentation: { true },
                                                    isForeground: { true }) { normalResumes += 1 }
                if starts == 1 { throw CancellationError() }
                let mismatched = self.workspaceOrigin(space: "foreign")
                try change.validateBeforePublish(mismatched)
                publications += 1
                return (UUID(), mismatched)
            } closeFailedOpen: {
                drains += 1
                XCTAssertFalse(change.allowsForeground)
            }
            XCTFail("A mismatched workspace must require recovery")
        } catch AnyHostError.wrongWorkspace { }
        XCTAssertEqual(starts, 2)
        XCTAssertEqual(drains, 2)
        XCTAssertEqual(normalResumes, 0)
        XCTAssertEqual(publications, 0)
    }

    func testRealAccountWorkspaceJournalEditorAndColdReopen() async throws {
        XCTAssertEqual(AnyEmbeddedBuild.linked, .pinkhaNativeV1,
                       "This lane must link the source-verified patched Any library.")
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("native-app-proof-" + UUID().uuidString, isDirectory: true)
        let service = "io.pinkha.native.tests." + UUID().uuidString
        let application = try AnyNativeApplication(dataDirectory: directory, credentialService: service)
        var accountID: String?
        var ownedSpaceID: String?
        do {
            try await application.start(network: .official)
            let account = try await application.createAccount()
            accountID = account.id
            XCTAssertTrue(account.needsRecoveryBackup)
            XCTAssertTrue(PinkhaHanlinAccountOwner.shared.isAvailable(account: account.id))
            let recovery = try await application.recoveryPhrase(accountID: account.id)
            XCTAssertFalse(recovery.isEmpty)
            do {
                _ = try await application.listSpaces()
                XCTFail("New account cannot bypass recovery acknowledgement.")
            } catch let error as AnyNativeApplicationError {
                XCTAssertEqual(error, .recoveryBackupRequired)
            }
            try await application.acknowledgeRecoveryBackup(accountID: account.id)
            let spaceID = try await application.createSpace(name: "Disposable native iOS acceptance")
            ownedSpaceID = spaceID
            let spaces = try await application.listSpaces()
            XCTAssertTrue(spaces.contains { $0.id == spaceID && $0.ownRole == "owner" })
            let owner = try await application.connectSpace(id: spaceID)
            let intent = try AnyNativeObjectCreationIntent(
                workspace: owner.workspace, mutationID: UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased(),
                typeID: "page", initialProperties: .object(["any": .object(["name": .string("Native iOS Hebrew")])]))
            let pageID = try await owner.session.perform { lease in
                try await owner.objects.ensureObject(intent, authorize: { try await lease.validate() })
            }
            let blockIntent = try AnyNativeBlockCreationIntent(
                workspace: owner.workspace, mutationID: UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased(),
                objectID: pageID, type: "paragraph", text: "\u{05E9}\u{05DC}\u{05D5}\u{05DD} **native**",
                style: .object(["unknownFutureStyle": .string("preserve"),
                                "pinkhaWritingDirection": .string("rightToLeft")]),
                position: AnyLexicographicPosition.middle)
            let blockID = try await owner.session.perform { lease in
                try await owner.blocks.ensureBlock(blockIntent, authorize: { try await lease.validate() })
            }
            let editor = try AnyEditorDocumentStore(client: owner.client, workspace: owner.workspace,
                                                    allowedTypeIDs: owner.capabilities.allowedTargetTypes)
            let read = try await owner.session.perform { try await editor.read(objectID: pageID, lease: $0) }
            XCTAssertEqual(read.snapshot.blocks.first?.id, blockID)
            let prepared = try editor.prepareTextEdit(read, blockID: blockID, inlineMarkdown: "Updated native text")
            let receipt = try await owner.session.perform { try await editor.apply(prepared, lease: $0) }
            XCTAssertEqual(receipt.readback, .verifiedCurrent)
            let undo = try XCTUnwrap(receipt.undo)
            let undoReceipt = try await owner.session.perform { try await editor.apply(undo, lease: $0) }
            XCTAssertEqual(undoReceipt.readback, .verifiedCurrent)
            let restored = try await owner.session.perform { try await editor.read(objectID: pageID, lease: $0) }
            XCTAssertEqual(restored.snapshot.blocks.first?.native["style"]?["unknownFutureStyle"], .string("preserve"))
            let firstGeneration = owner.session.generation
            let hanlinLifetime = try NativeAccountLifetimeWitness(accountID: account.id, spaceID: spaceID)
            try PinkhaHanlinAccountOwner.shared.register(hanlinLifetime)
            defer { PinkhaHanlinAccountOwner.shared.unregister(hanlinLifetime.session.id) }
            await application.stop()
            XCTAssertTrue(hanlinLifetime.invalidated)
            XCTAssertFalse(PinkhaHanlinAccountOwner.shared.isAvailable(account: account.id))
            do {
                _ = try await owner.session.perform { try await editor.read(objectID: pageID, lease: $0) }
                XCTFail("A revoked workspace cannot deliver content after stop.")
            } catch let error as AnyHostError { XCTAssertEqual(error, .sessionClosed) }

            try await application.start(network: .official)
            let reopenedAccount = try await application.openSavedAccount(id: account.id)
            XCTAssertEqual(reopenedAccount.id, account.id)
            XCTAssertTrue(PinkhaHanlinAccountOwner.shared.isAvailable(account: account.id))
            XCTAssertTrue(hanlinLifetime.invalidated, "Reopening cannot rearm a revoked presentation.")
            XCTAssertFalse(reopenedAccount.needsRecoveryBackup)
            let reopened = try await application.connectSpace(id: spaceID)
            XCTAssertNotEqual(reopened.session.generation, firstGeneration)
            let retriedPage = try await reopened.session.perform { lease in
                try await reopened.objects.ensureObject(intent, authorize: { try await lease.validate() })
            }
            let retriedBlock = try await reopened.session.perform { lease in
                try await reopened.blocks.ensureBlock(blockIntent, authorize: { try await lease.validate() })
            }
            XCTAssertEqual(retriedPage, pageID)
            XCTAssertEqual(retriedBlock, blockID)
            let reopenedEditor = try AnyEditorDocumentStore(client: reopened.client, workspace: reopened.workspace,
                                                            allowedTypeIDs: reopened.capabilities.allowedTargetTypes)
            let final = try await reopened.session.perform { try await reopenedEditor.read(objectID: pageID, lease: $0) }
            XCTAssertEqual(final.snapshot.blocks.count, 1)
            XCTAssertEqual(final.snapshot.blocks.first?.id, blockID)
            try await application.deleteSpace(id: spaceID)
            ownedSpaceID = nil
            try await application.signOut()
            XCTAssertFalse(PinkhaHanlinAccountOwner.shared.isAvailable(account: account.id))
            try await application.removeSavedAccount(id: account.id)
            let remembered = try await application.savedAccounts()
            XCTAssertTrue(remembered.isEmpty)
            await application.stop()
            try await AnyProtectedCreationJournal.removeAccountData(accountID: account.id)
            try FileManager.default.removeItem(at: directory)
        } catch {
            if let ownedSpaceID { try? await application.deleteSpace(id: ownedSpaceID) }
            await application.stop()
            if let accountID {
                try? AnyNativeCredentialVault(service: service).remove(accountID: accountID)
                try? await AnyProtectedCreationJournal.removeAccountData(accountID: accountID)
            }
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
    }

    func testPostAuthKeychainFailureRevokesNativeAuthorityAndRecoversSameAccount() async throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("native-keychain-fault-" + UUID().uuidString, isDirectory: true)
        let vault = try FailFirstSaveCredentialStore(service: "io.pinkha.vault.fault." + UUID().uuidString)
        let controlFault = FailSecondNativeAuthentication()
        let application = try AnyNativeApplication(dataDirectory: directory, testCredentialStore: vault,
            beforeNativeAuthentication: { try await controlFault.beforeRequest() })
        var accountID: String?
        do {
            try await application.start(network: .official)
            do {
                _ = try await application.createAccount()
                XCTFail("A failed secure save cannot report successful onboarding.")
            } catch let error as AnyNativeApplicationError {
                XCTAssertEqual(error, .secureStorageUnavailable)
            }
            let current = await application.currentAccount()
            XCTAssertNil(current)
            let pendingValue = await application.pendingRecoveryAccount()
            let pending = try XCTUnwrap(pendingValue)
            accountID = pending.id
            XCTAssertFalse(PinkhaHanlinAccountOwner.shared.isAvailable(account: pending.id))
            XCTAssertTrue(try vault.allMetadata().isEmpty)
            let secret = try await application.recoveryPhrase(accountID: pending.id)
            XCTAssertFalse(secret.isEmpty)
            let embeddedValue = await AnyEmbeddedRuntime.shared.currentSession()
            let embedded = try XCTUnwrap(embeddedValue)
            let (authBytes, authResponse) = try await URLSession.shared.data(for: embedded.authenticatedRead(path: "auth"))
            XCTAssertEqual((authResponse as? HTTPURLResponse)?.statusCode, 200)
            let nativeAuth = try JSONDecoder().decode(AnyJSON.self, from: authBytes)
            XCTAssertEqual(nativeAuth["authorized"], .bool(false))
            do {
                _ = try await application.listSpaces()
                XCTFail("Unsaved account cannot read or create documents.")
            } catch let error as AnyNativeApplicationError {
                XCTAssertEqual(error, .signedOut)
            }
            do {
                try await application.acknowledgeRecoveryBackup(accountID: pending.id + "-foreign")
                XCTFail("An unrelated backup screen cannot consume the pending credential.")
            } catch let error as AnyNativeApplicationError {
                XCTAssertEqual(error, .wrongAccount)
            }
            do {
                try await application.acknowledgeRecoveryBackup(accountID: pending.id)
                XCTFail("The injected native control failure must be reported after the secure save.")
            } catch let error as URLError {
                XCTAssertEqual(error.code, .networkConnectionLost)
            }
            let afterControlFailure = await application.currentAccount()
            let remainingPending = await application.pendingRecoveryAccount()
            XCTAssertNil(afterControlFailure)
            XCTAssertNil(remainingPending)
            let securelyAcknowledged = try vault.read(accountID: pending.id)
            XCTAssertFalse(securelyAcknowledged.needsRecoveryBackup)
            XCTAssertTrue(securelyAcknowledged.mnemonic.utf8.elementsEqual(secret.utf8))
            XCTAssertFalse(PinkhaHanlinAccountOwner.shared.isAvailable(account: pending.id))
            let afterFailureSession = await AnyEmbeddedRuntime.shared.currentSession()
            XCTAssertEqual(afterFailureSession?.generation, embedded.generation)
            let (failedAuthBytes, failedAuthResponse) = try await URLSession.shared.data(
                for: embedded.authenticatedRead(path: "auth"))
            XCTAssertEqual((failedAuthResponse as? HTTPURLResponse)?.statusCode, 200)
            let failedAuth = try JSONDecoder().decode(AnyJSON.self, from: failedAuthBytes)
            XCTAssertEqual(failedAuth["authorized"], .bool(false))
            // Retry directly from the same backup action, with no stop/restart.
            try await application.acknowledgeRecoveryBackup(accountID: pending.id)
            let attempts = await controlFault.attempts
            XCTAssertEqual(attempts, 3)
            let recovered = await application.currentAccount()
            XCTAssertEqual(recovered?.id, pending.id)
            XCTAssertEqual(recovered?.needsRecoveryBackup, false)
            XCTAssertTrue(PinkhaHanlinAccountOwner.shared.isAvailable(account: pending.id))
            let recoveredEmbedded = await AnyEmbeddedRuntime.shared.currentSession()
            XCTAssertEqual(recoveredEmbedded?.generation, embedded.generation)
            let remaining = await application.pendingRecoveryAccount()
            XCTAssertNil(remaining)
            XCTAssertTrue(try vault.read(accountID: pending.id).mnemonic.utf8.elementsEqual(secret.utf8))
            let client = try embedded.dataClient(expectedAccountID: pending.id)
            let authorized = try await client.requestJSON(method: "GET", path: ["v1", "auth"])
            XCTAssertEqual(authorized["authorized"], .bool(true))
            XCTAssertEqual(authorized["accountId"], .string(pending.id))
            await application.stop()
            try vault.remove(accountID: pending.id)
            try FileManager.default.removeItem(at: directory)
        } catch {
            await application.stop()
            if let accountID { try? vault.remove(accountID: accountID) }
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
    }

    func testRealKeychainNamespaceAndRecoveryMetadataIsolation() throws {
        let id = "A" + UUID().uuidString.replacingOccurrences(of: "-", with: "")
        let one = try AnyNativeCredentialVault(service: "io.pinkha.vault.test.one." + UUID().uuidString)
        let two = try AnyNativeCredentialVault(service: "io.pinkha.vault.test.two." + UUID().uuidString)
        let credential = AnyNativeCredential(version: 1, accountID: id, derivationIndex: 1,
            mnemonic: "synthetic non-wallet fixture", needsRecoveryBackup: true)
        defer { try? one.remove(accountID: id); try? two.remove(accountID: id) }
        try one.save(credential)
        XCTAssertEqual(try one.allMetadata().map(\.id), [id])
        XCTAssertTrue(try two.allMetadata().isEmpty)
        XCTAssertThrowsError(try two.read(accountID: id))
        XCTAssertTrue(try one.read(accountID: id).needsRecoveryBackup)
        XCTAssertEqual(String(describing: credential), "AnyNativeCredential(redacted)")
        XCTAssertEqual(String(reflecting: credential), "AnyNativeCredential(redacted)")
    }
}

private final class FailFirstSaveCredentialStore: AnyNativeCredentialStoring, @unchecked Sendable {
    private let lock = NSLock()
    private var rejectNextSave = true
    private let actual: AnyNativeCredentialVault
    init(service: String) throws { actual = try .init(service: service) }
    func allMetadata() throws -> [AnyNativeAccount] { try actual.allMetadata() }
    func read(accountID: String) throws -> AnyNativeCredential { try actual.read(accountID: accountID) }
    func remove(accountID: String) throws { try actual.remove(accountID: accountID) }
    func save(_ credential: AnyNativeCredential) throws {
        let refuse = lock.withLock {
            let value = rejectNextSave
            rejectNextSave = false
            return value
        }
        if refuse { throw AnyNativeVaultError.unavailable(-25291) }
        try actual.save(credential)
    }
}

private actor FailSecondNativeAuthentication {
    private(set) var attempts = 0
    func beforeRequest() throws {
        attempts += 1
        if attempts == 2 { throw URLError(.networkConnectionLost) }
    }
}

@MainActor
private final class NativeAccountLifetimeWitness: PinkhaHanlinOwnedPresentation {
    let session: HanlinHostSession
    private(set) var invalidated = false
    init(accountID: String, spaceID: String) throws {
        let namespace = try HanlinConversationNamespace(app: PinkhaHanlinEngineNamespace.any, account: accountID,
                                                        workspace: spaceID, space: spaceID)
        self.session = .init(conversationID: UUID(), context: .init(namespace: namespace,
            sceneID: UUID(), generation: UUID(), objectReference: nil,
            selectionReferences: [], sourceRevision: nil, localeIdentifier: "en"))
    }
    func invalidate() { invalidated = true }
    func revokeAndDrain() async { }
}

// These cases exercise the actual Native capability projector without opening an account.
extension NativeApplicationTests {
    func testNativeSharingOwnerAndAdminMemberRoleProjection() throws {
        let owner = try AnyNativeSharingService.sharingCapabilities(
            currentMember: .init(id: "owner", name: "Owner", role: .owner, status: .active),
            members: [
                .init(id: "owner", name: "Owner", role: .owner, status: .active),
                .init(id: "reader", name: "Reader", role: .reader, status: .active),
                .init(id: "writer", name: "Writer", role: .writer, status: .active),
                .init(id: "admin", name: "Admin", role: .admin, status: .active),
                .init(id: "guest", name: "Guest", role: .guest, status: .active),
                .init(id: "removed", name: "Removed", role: .reader, status: .removed),
                .init(id: "pending", name: "Pending", role: .none, status: .joining, requestID: "request")
            ], invitations: [])
        XCTAssertEqual(owner.grantableRoles.map(\.rawValue), ["reader", "writer", "admin"])
        XCTAssertEqual(owner.rolesForMemberChange("reader").filter { $0 != .reader }.map(\.rawValue), ["guest", "writer", "admin"])
        XCTAssertEqual(owner.rolesForMemberChange("writer").filter { $0 != .writer }.map(\.rawValue), ["reader", "admin"])
        XCTAssertEqual(owner.rolesForMemberChange("admin").filter { $0 != .admin }.map(\.rawValue), ["reader", "writer"])
        XCTAssertEqual(owner.editableMemberIDs, Set(["reader", "writer", "admin"]))
        XCTAssertEqual(owner.removableMemberIDs, Set(["reader", "writer", "admin", "guest"]))
        for identity in ["owner", "guest", "removed", "pending", "absent"] {
            XCTAssertTrue(owner.rolesForMemberChange(identity).isEmpty, identity)
        }
        XCTAssertTrue(owner.canCreateInvitation)
        XCTAssertTrue(owner.canRevokeInvitation)
        XCTAssertTrue(owner.canApproveRequests)

        let admin = try AnyNativeSharingService.sharingCapabilities(
            currentMember: .init(id: "admin", name: "Admin", role: .admin, status: .active),
            members: [
                .init(id: "owner", name: "Owner", role: .owner, status: .active),
                .init(id: "admin", name: "Admin", role: .admin, status: .active),
                .init(id: "other-admin", name: "Other admin", role: .admin, status: .active),
                .init(id: "reader", name: "Reader", role: .reader, status: .active),
                .init(id: "writer", name: "Writer", role: .writer, status: .active),
                .init(id: "guest", name: "Guest", role: .guest, status: .active),
                .init(id: "removed", name: "Removed", role: .reader, status: .removed),
                .init(id: "pending", name: "Pending", role: .none, status: .joining, requestID: "request")
            ], invitations: [])
        XCTAssertEqual(admin.grantableRoles.map(\.rawValue), ["reader", "writer"])
        XCTAssertEqual(admin.rolesForMemberChange("reader").filter { $0 != .reader }.map(\.rawValue), ["guest", "writer"])
        XCTAssertEqual(admin.rolesForMemberChange("writer").filter { $0 != .writer }.map(\.rawValue), ["reader"])
        XCTAssertEqual(admin.editableMemberIDs, Set(["reader", "writer"]))
        XCTAssertEqual(admin.removableMemberIDs, Set(["reader", "writer", "guest"]))
        for identity in ["owner", "admin", "other-admin", "guest", "removed", "pending", "absent"] {
            XCTAssertTrue(admin.rolesForMemberChange(identity).isEmpty, identity)
        }
        XCTAssertFalse(admin.canCreateInvitation)
        XCTAssertFalse(admin.canRevokeInvitation)
        XCTAssertTrue(admin.canApproveRequests)
        XCTAssertNotNil(owner.memberRoleOptions)
        XCTAssertNotNil(admin.memberRoleOptions)
    }

    func testNativeSharingNonModeratorRoleProjectionIsClosed() throws {
        let reader = try AnyNativeSharingService.sharingCapabilities(
            currentMember: .init(id: "current", name: "Current", role: .reader, status: .active),
            members: [
                .init(id: "current", name: "Current", role: .reader, status: .active),
                .init(id: "target", name: "Target", role: .writer, status: .active)
            ], invitations: [])
        let writer = try AnyNativeSharingService.sharingCapabilities(
            currentMember: .init(id: "current", name: "Current", role: .writer, status: .active),
            members: [
                .init(id: "current", name: "Current", role: .writer, status: .active),
                .init(id: "target", name: "Target", role: .reader, status: .active)
            ], invitations: [])
        let guest = try AnyNativeSharingService.sharingCapabilities(
            currentMember: .init(id: "current", name: "Current", role: .guest, status: .active),
            members: [
                .init(id: "current", name: "Current", role: .guest, status: .active),
                .init(id: "target", name: "Target", role: .reader, status: .active)
            ], invitations: [])
        for capabilities in [reader, writer, guest] {
            XCTAssertFalse(capabilities.canCreateInvitation)
            XCTAssertFalse(capabilities.canRevokeInvitation)
            XCTAssertFalse(capabilities.canApproveRequests)
            XCTAssertTrue(capabilities.grantableRoles.isEmpty)
            XCTAssertTrue(capabilities.editableMemberIDs.isEmpty)
            XCTAssertTrue(capabilities.removableMemberIDs.isEmpty)
            XCTAssertNotNil(capabilities.memberRoleOptions)
            XCTAssertEqual(capabilities.memberRoleOptions?.count, 0)
            XCTAssertTrue(capabilities.rolesForMemberChange("target").isEmpty)
        }
    }
}
