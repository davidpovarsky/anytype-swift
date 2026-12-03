#if canImport(SwiftUI)
import Foundation
import Observation
import SwiftUI
import PinkhaKit
import PinkhaHanlinCore
import PinkhaSharedTorah
import PinkhaAnyEngine
import PinkhaAnyIntegration
import PinkhaAnyHost

/// A synchronous receipt sink for one original personal-navigation intent.
/// It retains only operation/ownership metadata and never becomes a journal.
final class AnyNativeNavigationAcknowledgmentHolder: @unchecked Sendable {
    private let operationID: UUID
    private let workspace: AnyTorahWorkspace
    private let generation: UUID
    private let binding: AnyNativeAccountRunBinding
    private let kind: AnyNativeNavigationAcknowledgment.Kind
    private let lock = NSLock()
    private var value: AnyNativeNavigationAcknowledgment?

    init(operationID: UUID, workspace: AnyTorahWorkspace, generation: UUID,
         binding: AnyNativeAccountRunBinding, kind: AnyNativeNavigationAcknowledgment.Kind) {
        self.operationID = operationID; self.workspace = workspace
        self.generation = generation; self.binding = binding; self.kind = kind
    }

    func retain(_ acknowledgment: AnyNativeNavigationAcknowledgment) {
        guard acknowledgment.operationID == operationID,
              Self.sameWorkspace(acknowledgment.workspace, workspace),
              acknowledgment.generation == generation, acknowledgment.binding == binding,
              acknowledgment.kind == kind else { return }
        lock.lock(); defer { lock.unlock() }
        if value == nil { value = acknowledgment }
    }

    var acknowledgment: AnyNativeNavigationAcknowledgment? {
        lock.lock(); defer { lock.unlock() }
        return value
    }

    static func sameWorkspace(_ lhs: AnyTorahWorkspace, _ rhs: AnyTorahWorkspace) -> Bool {
        lhs.accountID.utf8.elementsEqual(rhs.accountID.utf8)
            && lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
    }
}

private enum AnyLibraryHomeAction: Sendable {
    case open
    case set(AnyNativeHomeSelection?)
}

private struct AnyLibraryHomeAttempt: Sendable {
    let intent: AnyPreparedNativeHomeSelection
    let acknowledgment: AnyNativeNavigationAcknowledgmentHolder
}

private enum AnyLibraryOpenError: Error { case setupMissing }

public struct AnyLibraryDocument: Identifiable, Sendable, Equatable {
    public let id: String
    public let title: String
    public let isNote: Bool
    public let snippet: String?
}

public struct AnyLibraryBinItem: Identifiable, Sendable, Equatable {
    public let id: String
    public let title: String
    public let isFolder: Bool
}

public struct AnyLibraryBookmarkCreation: Sendable {
    public let binding: AnyNativeBookmarkCreationBinding
    public let frame: AnyNativeBookmarkCreationFrame
    public let intent: AnyNativeObjectCreationIntent
}

/// Uses the unchanged hierarchy repository for parent/membership validation and
/// readback, and the same application-owned native creator/journal for dispatch.
private struct AnyLibraryBookmarkCreator: AnyHierarchyObjectCreating {
    let objects: AnyNativeObjectCreator
    let request: AnyLibraryBookmarkCreation
    var workspace: AnyTorahWorkspace { request.intent.workspace }

    func ensureHierarchyObject(plan: AnyHierarchyCreationPlan,
                               authorize: @escaping @Sendable () async throws -> Void) async throws -> String {
        guard plan.workspace == workspace, objects.workspace == workspace,
              plan.typeID == request.intent.typeID, plan.kind == .writingDocument,
              let url = request.intent.initialProperties[request.binding.sourceURLKey.ownerID]?[request.binding.sourceURLKey.propertyID]?.string else {
            throw AnyNativeCreationError.invalidIntent
        }
        let expected = try request.binding.makeIntent(frame: request.frame, mutationID: plan.mutationID,
            collections: plan.collections, initialProperties: plan.initialProperties, sourceURL: url)
        guard expected.fingerprint == request.intent.fingerprint else { throw AnyNativeCreationError.contentConflict }
        return try await objects.ensureObject(request.intent, authorize: authorize)
    }
}

public struct AnyLibraryPendingCreation: Identifiable, Sendable {
    public var id: String { plan.mutationID }
    public let plan: AnyHierarchyCreationPlan
    public let isNote: Bool
    public var bookmark: AnyLibraryBookmarkCreation? = nil
    public var error: String?
    public var confirmedObjectID: String?
}

@MainActor @Observable
public final class AnyLibraryPresentation {
    /// The original authenticated history owner resolves its current choice.
    /// Returning nil explicitly requests a new local conversation. A selected
    /// shared conversation whose identity/store is unavailable must throw.
    public typealias SharedHanlinConversationProvider = @MainActor (
        _ workspace: AnyTorahWorkspace, _ objectID: String
    ) throws -> PinkhaHanlinSharedConversationSelection?

    public enum SharedConversationError: Error { case documentSelectionChanged }

    public private(set) var hierarchyPresentation: AnyHierarchyPresentationState
    public var hierarchy: AnyHierarchySnapshot? { hierarchyPresentation.snapshot }
    public private(set) var allDocuments: [AnyLibraryDocument] = []
    public private(set) var binItems: [AnyLibraryBinItem] = []
    public private(set) var isLoadingBin = false
    public private(set) var binReadFailed = false
    public private(set) var pendingRestores: Set<String> = []
    public private(set) var searchResults: [AnyLibraryDocument] = []
    public private(set) var pendingCreations: [AnyLibraryPendingCreation] = []
    public private(set) var bookmarkTypes: [AnyNativePropertyOwner] = []
    public private(set) var pendingMoves: Set<String> = []
    public private(set) var isLoading = false
    public private(set) var isSearching = false
    public private(set) var requiresSetup = false
    public private(set) var canWrite = false
    public private(set) var managedDocumentsAvailable = false
    public private(set) var pendingManagedDocument: AnyNativeObjectCreationIntent?
    public private(set) var isCreatingManagedDocument = false
    public private(set) var isWorkingWithHome = false
    public var message: String?
    public var searchQuery = ""
    public var onOpenDocument: ((String, String?) -> Void)?
    public var isReady: Bool { hierarchy != nil && marker != nil && operations != nil }
    @ObservationIgnored public let client: AnyHTTPClient
    @ObservationIgnored public let session: AnyApplicationSession
    @ObservationIgnored public let objects: AnyNativeObjectCreator
    @ObservationIgnored public let blocks: AnyNativeBlockCreator
    @ObservationIgnored public let capabilities: AnyUIFoundationCapabilities
    @ObservationIgnored public let lifetime: AnyUIPresentationLifetime
    @ObservationIgnored public let recovery: AnyNativeLibraryRecovery
    @ObservationIgnored public let personalNavigation: AnyNativePersonalNavigationStore?
    @ObservationIgnored private var homeSnapshot: AnyNativeHomeSnapshot?
    @ObservationIgnored private var homeTask: Task<Void, Never>?
    @ObservationIgnored private var homeRequestID: UUID?
    @ObservationIgnored private var homeAttempts: [UUID: AnyLibraryHomeAttempt] = [:]
    @ObservationIgnored private var repository: AnyHierarchyRepository?
    @ObservationIgnored private var store: AnyGuardedHTTPHierarchyRecordStore?
    @ObservationIgnored private var operations: AnyGuardedTorahOperationStore?
    @ObservationIgnored private var marker: AnyNativeNoteMarker?
    @ObservationIgnored private var propertyCatalogStore: AnyNativePropertyStore?
    @ObservationIgnored private var creationWorkflow: AnyNativeWorkflowBindings?
    @ObservationIgnored private var eligibleDocumentTypeIDs: Set<String> = []
    @ObservationIgnored private var knownDocumentTypeIDs: Set<String> = []
    @ObservationIgnored private var editors: [String: AnyDocumentPresentation] = [:]
    @ObservationIgnored private var torahSources: PinkhaSharedTorahService?
    @ObservationIgnored private let sharedHanlinConversationForDocument: SharedHanlinConversationProvider?
    @ObservationIgnored private var torahSourcesRetired = false
    @ObservationIgnored private var streamSession: AnyStreamSession?
    @ObservationIgnored private var observation: Task<Void, Never>?
    @ObservationIgnored private var searchTask: Task<Void, Never>?
    @ObservationIgnored private var catalogRefreshTask: Task<Void, Never>?
    @ObservationIgnored private var searchEpoch: UInt64 = 0
    @ObservationIgnored private var documentsReadEpoch: UInt64 = 0
    @ObservationIgnored private var binReadEpoch: UInt64 = 0
    @ObservationIgnored private var closingObservations: [Task<Void, Never>] = []
    @ObservationIgnored private var epoch = UUID()
    @ObservationIgnored private var registration: UUID?

    public init(client: AnyHTTPClient, session: AnyApplicationSession,
                objects: AnyNativeObjectCreator, blocks: AnyNativeBlockCreator,
                capabilities: AnyUIFoundationCapabilities, lifetime: AnyUIPresentationLifetime,
                recovery: AnyNativeLibraryRecovery,
                personalNavigation: AnyNativePersonalNavigationStore? = nil,
                sourceServices: PinkhaSharedTorahService? = nil,
                sharedHanlinConversationForDocument: SharedHanlinConversationProvider? = nil) {
        self.client = client; self.session = session; self.objects = objects; self.blocks = blocks
        self.capabilities = capabilities; self.lifetime = lifetime; self.recovery = recovery
        self.personalNavigation = personalNavigation
        self.torahSources = sourceServices
        self.sharedHanlinConversationForDocument = sharedHanlinConversationForDocument
        self.hierarchyPresentation = .init(workspace: session.workspace)
        registration = try? lifetime.register(revoke: { [weak self] in self?.revoke() },
                                              drain: { [weak self] in await self?.drain() })
    }

    public func open() async {
        guard lifetime.isActive, !isLoading else { return }
        isLoading = true
        defer { isLoading = false }
        let expected = epoch, feed = replaceObservationFeed()
        do {
            try recovery.requireWorkspace(session.workspace)
            let client = client, session = session
            let configuration = try await session.perform { lease in
                let schema: AnyHierarchySchema
                let marker: AnyNativeNoteMarker
                do {
                    schema = try await AnyHTTPHierarchyRecordStore.readSchema(client: client, workspace: lease.workspace)
                    marker = try await AnyNoteBootstrap.read(client: client, session: session)
                } catch AnyEngineError.http(let status, _) where status == 404 {
                    throw AnyLibraryOpenError.setupMissing
                }
                let operations = try AnyGuardedTorahOperationStore(client: client, workspace: lease.workspace)
                _ = try await operations.repository.verifyCapabilities()
                // Reader opening validates native installation; it never installs.
                let member = try await client.requestJSON(method: "GET",
                    path: ["v1", "spaces", lease.workspace.spaceID, "members", "me"])
                try AnyHTTPTorahTargetAccess.validateMember(member, workspace: lease.workspace, intent: .read)
                try await lease.validate()
                return (schema, marker, operations,
                        ["owner", "admin", "writer"].contains(member["permission"]?.string ?? ""))
            }
            try validate(expected)
            let store = try AnyGuardedHTTPHierarchyRecordStore(client: client, workspace: session.workspace,
                schema: configuration.0, engineStartedAt: session.engineStartedAt)
            try await store.verifyCapabilities()
            let workflow = try AnyNativeWorkflowBindings(client: client, session: session,
                objects: objects, blocks: blocks, noteMarker: configuration.1)
            let properties = try AnyNativePropertyStore(client: client, workspace: session.workspace,
                policy: AnyNativePropertyPolicies.workspace(schema: configuration.0, noteMarker: configuration.1))
            let catalog = try await session.perform { lease in try await properties.catalog(lease: lease) }
            try validate(expected)
            let eligible = Set(catalog.types.filter(\.documentEligible).map(\.id))
            guard !eligible.isEmpty else { throw AnyNativePropertyError.unavailableDocumentType }
            let repository = try AnyHierarchyRepository(workspace: session.workspace, store: store,
                creator: workflow, allowedTypeIDs: eligible)
            let snapshot = try await session.perform { lease in
                let value = try await repository.snapshot()
                try await lease.validate(); return value
            }
            let availableBookmarks = try await availableBookmarkTypes(in: catalog, expected: expected)
            try validate(expected)
            guard hierarchyPresentation.isCurrent(feed) else { return }
            self.store = store; self.repository = repository
            self.propertyCatalogStore = properties; self.creationWorkflow = workflow
            self.eligibleDocumentTypeIDs = eligible
            bookmarkTypes = availableBookmarks
            self.knownDocumentTypeIDs = Set(catalog.types.map(\.id))
                .union(snapshot.nativeRows.values.compactMap { $0["any"]?["type"]?.string })
            marker = configuration.1; operations = configuration.2; canWrite = configuration.3
            guard hierarchyPresentation.isCurrent(feed) else { return }
            try acceptHierarchy(snapshot, feed: feed); requiresSetup = false
            startObservation(repository, feed: feed)
            try await refreshAllDocuments(expected: expected, feed: feed)
        } catch AnyLibraryOpenError.setupMissing {
            guard epoch == expected, lifetime.isActive else { return }
            requiresSetup = true
        } catch {
            guard epoch == expected, lifetime.isActive else { return }
            message = AnyUIErrorText.describe(error)
        }
    }

    /// Explicit setup is a user action. A normal reader never repairs schemas.
    public func installWorkspace() async {
        guard lifetime.isActive, !isLoading else { return }
        isLoading = true
        let expected = epoch
        do {
            let client = client, session = session
            let authorize = authorization(expected)
            _ = try await session.perform { lease in
                try await AnyHTTPHierarchyRecordStore.installWiki(client: client, workspace: lease.workspace) {
                    try await lease.validate(); try await authorize()
                }
            }
            try validate(expected)
            _ = try await AnyNoteBootstrap.install(client: client, session: session)
            let operations = try AnyGuardedTorahOperationStore(client: client, workspace: session.workspace)
            try await session.perform { lease in
                try await operations.repository.install {
                    try await lease.validate(); try await authorize()
                }
            }
            try validate(expected)
            requiresSetup = false
        } catch { message = AnyUIErrorText.describe(error) }
        isLoading = false
        if !requiresSetup { await open() }
    }

    public func document(_ id: String) throws -> AnyDocumentPresentation {
        try lifetime.requireActive()
        let selection = try sharedConversation(for: id)
        if let existing = editors[id] {
            // An existing editor may still own work. Its original host must
            // drain/replace it before a different history choice is mounted.
            guard existing.sharedHanlinConversation === selection else {
                throw SharedConversationError.documentSelectionChanged
            }
            return existing
        }
        guard let marker, let operations else { throw AnyHostError.incompleteDocument }
        let model = try AnyDocumentPresentation(client: client, session: session,
            objects: objects, blocks: blocks, capabilities: capabilities, operations: operations,
            noteMarker: marker, objectID: id, lifetime: lifetime, recovery: recovery, hierarchySchema: hierarchy?.schema,
            sourceServices: try sharedTorahSources(), personalNavigation: personalNavigation,
            sharedHanlinConversation: selection)
        model.onOpenObject = { [weak self] objectID, blockID in self?.onOpenDocument?(objectID, blockID) }
        editors[id] = model
        return model
    }

    /// An imported mount owns this editor's drain. Do not put it in the
    /// ordinary document cache, which may survive a context replacement.
    func makeImportedDocument(_ id: String) throws -> AnyDocumentPresentation {
        try makeHostedDocument(id)
    }

    /// A host-owned presentation of the original editor. The caller drains this
    /// child on replacement; its native session and workspace remain borrowed.
    /// No entry is inserted into the ordinary library's editor cache.
    public func makeHostedDocument(_ id: String) throws -> AnyDocumentPresentation {
        try lifetime.requireActive()
        let selection = try sharedConversation(for: id)
        guard let marker, let operations else { throw AnyHostError.incompleteDocument }
        return try AnyDocumentPresentation(client: client, session: session,
            objects: objects, blocks: blocks, capabilities: capabilities, operations: operations,
            noteMarker: marker, objectID: id, lifetime: lifetime, recovery: recovery,
            hierarchySchema: hierarchy?.schema, sourceServices: try sharedTorahSources(),
            personalNavigation: personalNavigation, sharedHanlinConversation: selection)
    }

    private func sharedConversation(for objectID: String) throws -> PinkhaHanlinSharedConversationSelection? {
        let expected = epoch
        try lifetime.requireActive()
        let selection = try sharedHanlinConversationForDocument?(session.workspace, objectID)
        try selection?.validate()
        try validate(expected)
        return selection
    }

    /// Every original editor in this library borrows the same provider registry
    /// and original corpus runtime. Construction performs no I/O or download.
    private func sharedTorahSources() throws -> PinkhaSharedTorahService {
        try lifetime.requireActive()
        guard !torahSourcesRetired else { throw AnyHostError.sessionClosed }
        if let torahSources { return torahSources }
        let sources = try PinkhaSharedTorahService.appGroup(attribution: [.init(title: "אוצריא")])
        torahSources = sources
        return sources
    }

    /// These personal preferences require current READ authority, independently
    /// of the permission to edit shared document content.
    public func openHome() { beginHomeAction(.open) }
    public func setHome(documentID: String) { beginHomeAction(.set(.object(documentID))) }
    public func unsetHome() { beginHomeAction(.set(nil)) }

    private func beginHomeAction(_ action: AnyLibraryHomeAction) {
        guard lifetime.isActive, isReady, homeTask == nil else { return }
        guard let personalNavigation else {
            message = AnyUIErrorText.text("הניווט לבית אינו זמין כרגע.",
                                          "Home navigation is unavailable right now.")
            return
        }
        guard AnyNativeNavigationAcknowledgmentHolder.sameWorkspace(
            personalNavigation.workspace, session.workspace) else {
            message = AnyUIErrorText.describe(AnyHostError.wrongWorkspace)
            return
        }
        let expected = epoch, requestID = UUID()
        homeRequestID = requestID; isWorkingWithHome = true
        homeTask = Task { [weak self] in
            guard let self else { return }
            await performHomeAction(action, store: personalNavigation,
                                    expected: expected, requestID: requestID)
        }
    }

    private func requireHomeRequest(_ requestID: UUID, expected: UUID) throws {
        try Task.checkCancellation()
        try validate(expected)
        guard homeRequestID == requestID else { throw AnyHostError.sessionClosed }
    }

    private func performHomeAction(_ action: AnyLibraryHomeAction,
                                   store: AnyNativePersonalNavigationStore,
                                   expected: UUID, requestID: UUID) async {
        defer {
            if homeRequestID == requestID {
                homeRequestID = nil; homeTask = nil; isWorkingWithHome = false
            }
        }
        var retainedAttempt: AnyLibraryHomeAttempt?
        do {
            try requireHomeRequest(requestID, expected: expected)
            switch action {
            case .open:
                let current = try await session.perform { lease in
                    try await store.readHome(lease: lease)
                }
                try requireHomeRequest(requestID, expected: expected)
                homeSnapshot = current
                let destination = try await session.perform { lease in
                    try await store.requireHomeDestination(current, lease: lease)
                }
                try requireHomeRequest(requestID, expected: expected)
                switch current.value {
                case .absent:
                    message = AnyUIErrorText.text("עדיין לא נבחר מסמך בית.",
                                                  "No Home document has been selected.")
                case .selection(.empty):
                    message = AnyUIErrorText.text("הבית מוגדר כתצוגה ריקה.",
                                                  "Home is set to an empty view.")
                case .selection(.object(let objectID)):
                    guard case .object(let verifiedID)? = destination,
                          verifiedID.utf8.elementsEqual(objectID.utf8) else {
                        throw AnyNativePersonalNavigationError.invalidHome
                    }
                    onOpenDocument?(objectID, nil)
                case .selection(.builtIn), .unsupported:
                    message = AnyUIErrorText.text("תצוגת הבית שנבחרה אינה זמינה כאן.",
                                                  "The selected Home view is unavailable here.")
                }
            case .set(let selection):
                guard homeAttempts.count < 256 else {
                    throw AnyNativePersonalNavigationError.sessionAttemptLimit
                }
                let intent = try await session.perform { lease in
                    try await store.prepareHome(selection, lease: lease)
                }
                try requireHomeRequest(requestID, expected: expected)
                let acknowledgment = AnyNativeNavigationAcknowledgmentHolder(
                    operationID: intent.operationID, workspace: session.workspace,
                    generation: session.generation, binding: store.binding, kind: .home)
                let attempt = AnyLibraryHomeAttempt(intent: intent, acknowledgment: acknowledgment)
                // Save the exact prepared intent before the first dispatch.
                homeAttempts[intent.operationID] = attempt
                retainedAttempt = attempt
                let receipt = try await session.perform { lease in
                    try await self.requireHomeRequest(requestID, expected: expected)
                    return try await store.commitHome(intent, lease: lease,
                        onAcknowledged: { acknowledgment.retain($0) })
                }
                try requireHomeRequest(requestID, expected: expected)
                guard acknowledgment.acknowledgment != nil else { throw AnyHostError.writeUncertain }
                switch receipt.readback {
                case .verifiedCurrent:
                    guard let snapshot = receipt.snapshot else { throw AnyHostError.writeUncertain }
                    homeSnapshot = snapshot
                    message = selection == nil
                        ? AnyUIErrorText.text("בחירת מסמך הבית הוסרה.", "The Home document selection was cleared.")
                        : AnyUIErrorText.text("מסמך הבית עודכן.", "The Home document was updated.")
                case .nativeAcknowledgedCurrentStateUnverified:
                    homeSnapshot = nil
                    message = Self.homeAcknowledgedWithoutReadback
                }
            }
        } catch {
            guard expected == epoch, lifetime.isActive,
                  homeRequestID == requestID, !Task.isCancelled else { return }
            if retainedAttempt?.acknowledgment.acknowledgment != nil {
                homeSnapshot = nil
                message = Self.homeAcknowledgedWithoutReadback
            } else {
                message = AnyUIErrorText.describe(error)
            }
        }
    }

    private static var homeAcknowledgedWithoutReadback: String {
        AnyUIErrorText.text("השינוי בבית אושר, אך לא ניתן לבדוק את ההגדרה הנוכחית. אפשר לפתוח את הבית כדי לבדוק.",
                           "The Home change was accepted, but the current setting could not be checked. Open Home to check.")
    }

    /// The new engine route is never inferred from an ordinary create.
    public func checkManagedDocumentsAvailability() async {
        guard lifetime.isActive, isReady else { return }
        let expected = epoch, client = client
        do {
            let available = try await session.perform { lease in
                let value = try await client.requestJSON(method: "GET", path: ["v1", "pinkha", "capabilities"])
                try await lease.validate()
                return value["contract"]?.string == "pinkha-torah-native-v1"
                    && value["currentWriterObjectCreate"]?.integer == 1
                    && value["managedPlaintextDocuments"]?.integer == 1
            }
            try validate(expected)
            managedDocumentsAvailable = available
        } catch {
            if epoch == expected, lifetime.isActive { managedDocumentsAvailable = false }
        }
    }

    /// Experimental root page in All Documents; no hierarchy or Notes marker
    /// is inserted until the managed native schema supports those datasets.
    /// The caller must present explicit server-readable storage consent.
    public func createManagedDocument(title: String) async {
        guard managedDocumentsAvailable, canWrite, lifetime.isActive,
              pendingManagedDocument == nil, !isCreatingManagedDocument else { return }
        do {
            let mutationID = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
            pendingManagedDocument = try .init(workspace: session.workspace, mutationID: mutationID,
                typeID: "page", initialProperties: .object(["any": .object(["name": .string(title)])]),
                managedPlaintext: true)
            await retryManagedDocument()
        } catch { message = AnyUIErrorText.describe(error) }
    }

    /// Retry retains the same intent, not a new create. The native journal
    /// rejects an unresolved dispatch instead of silently creating a duplicate.
    public func retryManagedDocument() async {
        guard managedDocumentsAvailable, canWrite, lifetime.isActive,
              !isCreatingManagedDocument, let intent = pendingManagedDocument else { return }
        isCreatingManagedDocument = true
        defer { isCreatingManagedDocument = false }
        let expected = epoch, authorize = authorization(epoch), objects = objects
        do {
            let id = try await session.perform { lease in
                try await objects.ensureObject(intent) {
                    try await lease.validate(); try await authorize()
                }
            }
            try validate(expected)
            pendingManagedDocument = nil
            await refresh()
            try validate(expected)
            onOpenDocument?(id, nil)
        } catch {
            guard epoch == expected, lifetime.isActive else { return }
            message = AnyUIErrorText.describe(error)
        }
    }

    public func create(title: String, kind: PinkhaHierarchyNodeKind, parentID: String?, isNote: Bool = false) async {
        guard canWrite, let repository else { return }
        let expected = epoch
        do {
            let plan = try await session.perform { lease in
                let value = try await repository.prepareCreation(typeID: "page", title: title,
                                                                  kind: kind, parentID: parentID)
                try await lease.validate(); return value
            }
            try validate(expected)
            pendingCreations.append(.init(plan: plan, isNote: isNote))
            await retryCreation(plan.mutationID)
        } catch { message = AnyUIErrorText.describe(error) }
    }

    public func createBookmark(typeID: String, sourceURL: String, parentID: String?) async {
        guard lifetime.isActive, canWrite, !Task.isCancelled,
              bookmarkTypes.contains(where: { $0.id.utf8.elementsEqual(typeID.utf8) }),
              let properties = propertyCatalogStore, let repository else { return }
        let expected = epoch
        do {
            let objects = objects, authorize = authorization(expected)
            let prepared = try await session.perform { lease in
                let readAuthorization: @Sendable () async throws -> Void = {
                    try Task.checkCancellation()
                    try await lease.validate()
                    try await authorize()
                }
                try await readAuthorization()
                let binding = try await properties.bookmarkCreationBinding(typeID: typeID, lease: lease)
                // Native object creation does not fetch website metadata. Keep
                // Name empty; the original Rename/Properties control owns it.
                let plan = try await repository.prepareCreation(typeID: typeID, title: "",
                    kind: .writingDocument, parentID: parentID)
                try await readAuthorization()
                let reader = try await objects.makeBookmarkCreationFrameReader()
                let frame = try await reader.frame(typeID: typeID, collections: plan.collections,
                                                    authorizeRead: readAuthorization)
                let intent = try binding.makeIntent(frame: frame, mutationID: plan.mutationID,
                    collections: plan.collections, initialProperties: plan.initialProperties, sourceURL: sourceURL)
                try await readAuthorization()
                return (plan, AnyLibraryBookmarkCreation(binding: binding, frame: frame, intent: intent))
            }
            try validate(expected)
            try Task.checkCancellation()
            // Retain the original native frame and intent before any object
            // dispatch. An uncertain retry must never read a replacement frame.
            pendingCreations.append(.init(plan: prepared.0, isNote: false, bookmark: prepared.1))
            await retryCreation(prepared.0.mutationID)
        } catch {
            guard epoch == expected, lifetime.isActive, !Task.isCancelled else { return }
            message = AnyUIErrorText.describe(error)
        }
    }

    private func createBookmark(_ pending: AnyLibraryPendingCreation,
                                request: AnyLibraryBookmarkCreation, expected: UUID) async throws -> AnyHierarchyItem {
        guard !pending.isNote, pending.plan.kind == .writingDocument,
              canWrite, let repository, let properties = propertyCatalogStore else {
            throw AnyNativePropertyError.readOnly
        }
        let creator = AnyLibraryBookmarkCreator(objects: objects, request: request)
        let client = client, authorize = authorization(expected)
        return try await session.perform { lease in
            let currentAuthorization: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await authorize()
                let binding = try await properties.bookmarkCreationBinding(typeID: request.binding.typeID, lease: lease)
                try request.binding.requireMatching(binding)
                let member = try await client.requestJSON(method: "GET",
                    path: ["v1", "spaces", lease.workspace.spaceID, "members", "me"],
                    authorize: { try await lease.validate(); try await authorize() })
                try AnyHTTPTorahTargetAccess.validateMember(member, workspace: lease.workspace, intent: .write)
                try Task.checkCancellation()
                try await lease.validate()
                try await authorize()
            }
            let item = try await repository.create(pending.plan, using: creator, authorize: currentAuthorization)
            let snapshot = try await properties.read(objectID: item.objectID, lease: lease)
            try request.binding.requireCreated(snapshot, intent: request.intent,
                                                objectID: item.objectID, policy: properties.policy)
            try await currentAuthorization()
            return item
        }
    }

    /// Availability is a current native observation. Submission still reads a
    /// genuine definition frame and the creator rechecks its original authority.
    private func availableBookmarkTypes(in catalog: AnyNativePropertyCatalog,
                                        expected: UUID) async throws -> [AnyNativePropertyOwner] {
        let candidates = catalog.selectableDocumentTypes.filter(AnyNativeBookmarkCreationBinding.isCandidate)
        guard !candidates.isEmpty else { return [] }
        let client = client, authorize = authorization(expected)
        return try await session.perform { lease in
            guard catalog.workspace == lease.workspace, catalog.generation == lease.generation,
                  catalog.engineStartedAt == lease.engineStartedAt else { throw AnyHostError.wrongWorkspace }
            let readAuthorization: @Sendable () async throws -> Void = {
                try Task.checkCancellation()
                try await lease.validate()
                try await authorize()
            }
            let value = try await client.requestJSON(method: "GET", path: ["v1", "pinkha", "capabilities"],
                maximumResponseBytes: 256 << 10, validateResponse: readAuthorization, authorize: readAuthorization)
            guard value["contract"]?.string == AnyUIFoundationCapabilities.contract,
                  value["currentWriterObjectCreate"]?.integer == 1 else {
                throw AnyEngineError.incompatibleSchema("current-writer native object creation unavailable")
            }
            try await readAuthorization()
            return value["nativeBookmarkObjectCreate"]?.integer == 1 ? candidates : []
        }
    }

    public func retryCreation(_ id: String) async {
        guard canWrite, let repository,
              let pending = pendingCreations.first(where: { $0.id == id }) else { return }
        let expected = epoch, authorize = authorization(epoch)
        do {
            let result: AnyHierarchyItem
            if let bookmark = pending.bookmark {
                result = try await createBookmark(pending, request: bookmark, expected: expected)
            } else if pending.isNote {
                guard let marker else { throw AnyHostError.incompleteDocument }
                let objects = objects, client = client
                let intent = try AnyNativeObjectCreationIntent(workspace: session.workspace,
                    mutationID: pending.plan.mutationID, typeID: pending.plan.typeID,
                    collections: pending.plan.collections + [marker.collectionID],
                    initialProperties: pending.plan.initialProperties)
                result = try await session.perform { lease in
                    _ = try await AnyNativeNoteMarker.verify(client: client, workspace: lease.workspace,
                                                              collectionID: marker.collectionID)
                    let id = try await objects.ensureObject(intent) {
                        try await lease.validate(); try await authorize()
                    }
                    let snapshot = try await repository.snapshot()
                    guard let item = snapshot.itemsByID[id], item.title == pending.plan.title,
                          item.parentID == pending.plan.parentID, item.position == pending.plan.position,
                          item.kind == pending.plan.kind else { throw AnyHostError.writeUncertain }
                    try await lease.validate(); return item
                }
            } else {
                result = try await session.perform { lease in
                    try await repository.create(pending.plan) { try await lease.validate(); try await authorize() }
                }
            }
            try validate(expected)
            if let offset = pendingCreations.firstIndex(where: { $0.id == id }) {
                pendingCreations[offset].confirmedObjectID = result.objectID
            }
            _ = try await refreshHierarchy(expected: expected)
            try validate(expected)
            if result.kind == .writingDocument { onOpenDocument?(result.objectID, nil) }
        } catch {
            guard epoch == expected, lifetime.isActive else { return }
            if let offset = pendingCreations.firstIndex(where: { $0.id == id }) {
                pendingCreations[offset].error = AnyUIErrorText.describe(error)
            }
        }
    }

    public func rename(_ item: AnyHierarchyItem, title: String) async {
        guard canWrite, let repository, !pendingMoves.contains(item.objectID),
              !hierarchyPresentation.hasPending(item.objectID) else { return }
        let expected = epoch, authorize = authorization(epoch)
        pendingMoves.insert(item.objectID)
        defer { pendingMoves.remove(item.objectID) }
        do {
            try hierarchyPresentation.rename(objectID: item.objectID, title: title)
            _ = try await session.perform { lease in
                try await repository.rename(objectID: item.objectID, expectedTitle: item.title, newTitle: title) {
                    try await lease.validate(); try await authorize()
                }
            }
            try validate(expected)
            hierarchyPresentation.settleAfterFeedReplacement(item.objectID)
            _ = try await refreshHierarchy(expected: expected)
        } catch {
            guard expected == epoch, lifetime.isActive else { return }
            hierarchyPresentation.settleAfterFeedReplacement(item.objectID)
            _ = try? await refreshHierarchy(expected: expected)
            guard expected == epoch, lifetime.isActive else { return }
            message = AnyUIErrorText.describe(error)
        }
    }

    public func move(objectID: String, parentID: String?, beforeSiblingID: String? = nil) async {
        guard canWrite, let repository, !pendingMoves.contains(objectID),
              !hierarchyPresentation.hasPending(objectID) else { return }
        let expected = epoch, authorize = authorization(epoch)
        pendingMoves.insert(objectID)
        defer { pendingMoves.remove(objectID) }
        do {
            let plan = try await session.perform { lease in
                let value = try await repository.prepareMove(objectID: objectID, parentID: parentID,
                                                              beforeSiblingID: beforeSiblingID)
                try await lease.validate(); return value
            }
            try validate(expected)
            try hierarchyPresentation.place(plan)
            _ = try await session.perform { lease in
                try await repository.commitPlacement(plan) { try await lease.validate(); try await authorize() }
            }
            try validate(expected)
            hierarchyPresentation.settleAfterFeedReplacement(objectID)
            _ = try await refreshHierarchy(expected: expected)
        } catch {
            guard expected == epoch, lifetime.isActive else { return }
            hierarchyPresentation.settleAfterFeedReplacement(objectID)
            _ = try? await refreshHierarchy(expected: expected)
            guard expected == epoch, lifetime.isActive else { return }
            message = AnyUIErrorText.describe(error)
        }
    }

    public func remove(_ item: AnyHierarchyItem) async {
        guard canWrite, let repository, let store else { return }
        let expected = epoch, authorize = authorization(epoch)
        do {
            if item.kind == .folder {
                let receipt = try await session.perform { lease in
                    try await repository.removeFolderSafely(objectID: item.objectID) {
                        try await lease.validate(); try await authorize()
                    }
                }
                try validate(expected)
                if !receipt.complete {
                    message = AnyUIErrorText.text(
                        "הסרת התיקייה הושלמה חלקית. התוכן שכבר הועבר נשמר. רענן לפני ניסיון נוסף.",
                        "Folder removal completed partially. Moved contents were preserved. Refresh before retrying.")
                }
            } else {
                try await session.perform { lease in
                    try await store.setArchived(objectID: item.objectID, archived: true) {
                        try await lease.validate(); try await authorize()
                    }
                }
            }
            try validate(expected); await refresh()
        } catch { message = AnyUIErrorText.describe(error) }
    }

    public func refreshBin() async {
        guard lifetime.isActive, let store else { return }
        let expected = epoch, schema = store.schema
        await refreshBin(expected: expected) {
            let rows = try await session.perform { lease in
                let rows = try await store.readArchivedRows()
                try await lease.validate()
                return try rows.map { row -> AnyLibraryBinItem in
                    guard let id = row["id"]?.string,
                          row["any"]?["name"] == nil || row["any"]?["name"]?.string != nil,
                          row[schema.collectionID]?[schema.folderPropertyID] == nil ||
                            row[schema.collectionID]?[schema.folderPropertyID]?.bool != nil else {
                        throw AnyHostError.invalidDocument("native Bin record")
                    }
                    return .init(id: id, title: row["any"]?["name"]?.string ?? "",
                        isFolder: row[schema.collectionID]?[schema.folderPropertyID]?.bool ?? false)
                }
            }
            return rows
        }
    }

    /// The production caller supplies the existing authorized native read.
    /// Keep its publication separate so a completed failure cannot retain rows
    /// from an earlier read, while older completions still cannot clear new ones.
    func refreshBin(read: @MainActor () async throws -> [AnyLibraryBinItem]) async {
        let expected = epoch
        await refreshBin(expected: expected, read: read)
    }

    private func refreshBin(expected: UUID, read: @MainActor () async throws -> [AnyLibraryBinItem]) async {
        // The epoch belongs to the caller's original store capture, before any
        // await. A revoked owner cannot stamp an older store with a newer epoch.
        guard lifetime.isActive, expected == epoch else { return }
        binReadEpoch &+= 1
        let request = binReadEpoch
        isLoadingBin = true
        binReadFailed = false
        defer { if request == binReadEpoch { isLoadingBin = false } }
        do {
            let rows = try await read()
            try validate(expected)
            guard request == binReadEpoch else { return }
            binItems = rows
            binReadFailed = false
        } catch {
            guard expected == epoch, request == binReadEpoch, lifetime.isActive else { return }
            binItems = []
            binReadFailed = true
            message = AnyUIErrorText.describe(error)
        }
    }

    /// This uses the original conditional native membership write. The item
    /// disappears from the Bin only after a fresh authorized native read.
    public func restoreFromBin(objectID: String) async {
        guard lifetime.isActive, canWrite, let store,
              binItems.contains(where: { $0.id == objectID }),
              !pendingRestores.contains(objectID) else { return }
        let expected = epoch, authorize = authorization(epoch)
        pendingRestores.insert(objectID)
        defer { pendingRestores.remove(objectID) }
        do {
            try await session.perform { lease in
                try await store.setArchived(objectID: objectID, archived: false) {
                    try await lease.validate(); try await authorize()
                }
                let stored = try await store.readObject(objectID: objectID)
                guard let collections = stored["any"]?["collections"]?.array,
                      collections.contains(.string(store.schema.collectionID)),
                      !collections.contains(.string("bin")) else {
                    throw AnyHostError.writeUncertain
                }
                try await lease.validate(); try await authorize()
            }
            try validate(expected)
            await refreshBin()
            try validate(expected)
            await refresh()
        } catch {
            guard expected == epoch, lifetime.isActive else { return }
            message = AnyUIErrorText.describe(error)
        }
    }

    public func refresh() async {
        guard repository != nil else { await open(); return }
        let expected = epoch
        do { _ = try await refreshHierarchy(expected: expected) }
        catch {
            guard expected == epoch, lifetime.isActive else { return }
            message = AnyUIErrorText.describe(error)
        }
    }

    /// A completed write is followed by a fresh native read and a new subscription.
    /// Buffered frames from the previous feed can never replace that read.
    @discardableResult
    private func refreshHierarchy(expected: UUID) async throws -> AnyHierarchySnapshot? {
        guard let properties = propertyCatalogStore, let store, let workflow = creationWorkflow else {
            throw AnyHostError.incompleteDocument
        }
        let feed = replaceObservationFeed()
        let catalog = try await session.perform { lease in try await properties.catalog(lease: lease) }
        try validate(expected)
        guard hierarchyPresentation.isCurrent(feed) else { return nil }
        let eligible = Set(catalog.types.filter(\.documentEligible).map(\.id))
        guard !eligible.isEmpty else { throw AnyNativePropertyError.unavailableDocumentType }
        let repository = try AnyHierarchyRepository(workspace: session.workspace, store: store,
                                                    creator: workflow, allowedTypeIDs: eligible)
        let snapshot = try await session.perform { lease in
            let value = try await repository.snapshot()
            try await lease.validate(); return value
        }
        let availableBookmarks = try await availableBookmarkTypes(in: catalog, expected: expected)
        try validate(expected)
        guard hierarchyPresentation.isCurrent(feed) else { return nil }
        self.repository = repository
        eligibleDocumentTypeIDs = eligible
        bookmarkTypes = availableBookmarks
        knownDocumentTypeIDs = Set(catalog.types.map(\.id))
            .union(snapshot.nativeRows.values.compactMap { $0["any"]?["type"]?.string })
        try acceptHierarchy(snapshot, feed: feed)
        startObservation(repository, feed: feed)
        try await refreshAllDocuments(expected: expected, feed: feed)
        return snapshot
    }

    private func acceptHierarchy(_ snapshot: AnyHierarchySnapshot, feed: UUID) throws {
        guard try hierarchyPresentation.receive(snapshot, feed: feed) else { return }
        pendingCreations.removeAll {
            $0.confirmedObjectID.map { snapshot.itemsByID[$0] != nil } ?? false
        }
    }

    private func refreshAllDocuments(expected: UUID, feed: UUID) async throws {
        documentsReadEpoch &+= 1
        let request = documentsReadEpoch
        guard let marker else { return }
        let client = client, allowed = eligibleDocumentTypeIDs
        let documents = try await session.perform { lease in
            let response = try await client.requestJSON(method: "POST",
                path: ["v1", "spaces", lease.workspace.spaceID, "objects", "query"],
                body: .object(["filter": .object(["$and": .array([
                    .object(["any.type": .object(["$in": .array(allowed.sorted().map(AnyJSON.string))])]),
                    .object(["any.collections": .object(["$nin": .array([.string("bin"), .string("template")])])])
                ])]), "limit": .integer(10_001), "includeTotal": .bool(true)]))
            guard let rows = response["records"]?.array, response["total"]?.integer == Int64(rows.count),
                  rows.count <= 10_000, response["hasNext"]?.bool == false else { throw AnyEngineError.readLimit }
            var seen = Set<String>()
            let result = try rows.map { row -> AnyLibraryDocument in
                guard let id = row["id"]?.string, !id.isEmpty, seen.insert(id).inserted,
                      row["spaceId"]?.string == lease.workspace.spaceID,
                      let type = row["any"]?["type"]?.string, allowed.contains(type),
                      row["any"]?["name"] == nil || row["any"]?["name"]?.string != nil else {
                    throw AnyHostError.invalidDocument("native library record")
                }
                let collections = row["any"]?["collections"]?.array ?? []
                return .init(id: id, title: row["any"]?["name"]?.string ?? "", isNote: collections.contains(.string(marker.collectionID)), snippet: nil)
            }
            try await lease.validate(); return result
        }
        try validate(expected)
        guard hierarchyPresentation.isCurrent(feed), request == documentsReadEpoch else { return }
        let folders = Set(hierarchy?.items.filter { $0.kind == .folder }.map(\.objectID) ?? [])
        allDocuments = documents.filter { !folders.contains($0.id) }.sorted {
            $0.title.localizedStandardCompare($1.title) == .orderedAscending
        }
    }

    public func searchChanged() {
        _ = searchChanged { [weak self] query in
            guard let self else { throw AnyHostError.sessionClosed }
            return try await self.searchDocuments(query)
        }
    }

    /// Typed read boundary for publication tests; production always uses the
    /// original native search and metadata authorization below.
    @discardableResult
    func searchChanged(read: @escaping @MainActor (String) async throws -> [AnyLibraryDocument]) -> Task<Void, Never>? {
        searchTask?.cancel(); searchEpoch &+= 1
        let request = searchEpoch, expected = epoch
        let query = searchQuery.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !query.isEmpty else { searchResults = []; isSearching = false; return nil }
        // The displayed rows belong to the previous query. Retire them before
        // the replacement read so a failure cannot relabel them as new results.
        searchResults = []
        isSearching = true
        searchTask = Task { [weak self] in
            do { try await Task.sleep(for: .milliseconds(300)) } catch { return }
            guard let self else { return }
            defer { if request == searchEpoch { isSearching = false } }
            do {
                let rows = try await read(query)
                try validate(expected)
                guard request == searchEpoch else { return }
                searchResults = rows
            } catch {
                guard request == searchEpoch, expected == epoch, lifetime.isActive, !Task.isCancelled else { return }
                message = AnyUIErrorText.describe(error)
            }
        }
        return searchTask
    }

    private func searchDocuments(_ query: String) async throws -> [AnyLibraryDocument] {
        let client = client, marker = marker, allowed = eligibleDocumentTypeIDs
        return try await session.perform { lease in
            let output = try await client.requestJSON(method: "POST",
                path: ["v1", "spaces", lease.workspace.spaceID, "search"],
                body: .object(["query": .string(query), "mode": .string("fts"),
                               "limit": .integer(100), "maxData": .integer(512),
                               "filter": .object(["any.collections":
                                    .object(["$nin": .array([.string("bin"), .string("template")])])])]))
            guard let hits = output["hits"]?.array, hits.count <= 100 else { throw AnyEngineError.readLimit }
            let reader = try AnyHTTPTorahRelatedDocumentReader(client: client, workspace: lease.workspace,
                allowedTypeIDs: allowed, noteCollectionIDs: marker.map { [$0.collectionID] } ?? [],
                documentTypePolicy: .nativeCanonicalEditorV1)
            var seen = Set<String>(), result: [AnyLibraryDocument] = []
            for hit in hits {
                guard let id = hit["objectId"]?.string, !id.isEmpty else { throw AnyHostError.incompleteDocument }
                guard seen.insert(id).inserted else { continue }
                do {
                    let metadata = try await reader.metadata(objectID: id)
                    result.append(.init(id: id, title: metadata.title, isNote: metadata.isNote,
                                        snippet: hit["data"]?.string))
                } catch TorahAssociationRepositoryError.targetNotFound { continue }
            }
            try await lease.validate(); return result
        }
    }

    private func replaceObservationFeed() -> UUID {
        let feed = hierarchyPresentation.beginFeed()
        let previousStream = streamSession; streamSession = nil
        let previous = observation; observation = nil
        previous?.cancel()
        if previous != nil || previousStream != nil {
            closingObservations.append(Task {
                await previousStream?.invalidate()
                await previous?.value
            })
        }
        return feed
    }

    private func startObservation(_ repository: AnyHierarchyRepository, feed: UUID) {
        guard hierarchyPresentation.isCurrent(feed), observation == nil else { return }
        let stream = AnyStreamSession(generation: feed)
        streamSession = stream
        let expected = epoch
        observation = Task { [weak self] in
            guard let self else { return }
            do {
                let updates = try await repository.watch(session: stream)
                for try await update in updates {
                    try await stream.requireActive(generation: update.generation)
                    try validate(expected)
                    guard hierarchyPresentation.isCurrent(feed) else { return }
                    let observedTypes = Set(update.snapshot.nativeRows.values.compactMap { $0["any"]?["type"]?.string })
                    if !observedTypes.isSubset(of: knownDocumentTypeIDs) {
                        // A newly synced Type is discovered by its native proof
                        // before the library admits its document rows.
                        catalogRefreshTask?.cancel()
                        catalogRefreshTask = Task { [weak self] in
                            guard let self, epoch == expected, lifetime.isActive else { return }
                            await refresh()
                        }
                        return
                    }
                    try acceptHierarchy(update.snapshot, feed: feed)
                    try await refreshAllDocuments(expected: expected, feed: feed)
                }
            } catch {
                guard expected == epoch, hierarchyPresentation.isCurrent(feed),
                      lifetime.isActive, !Task.isCancelled else { return }
                message = AnyUIErrorText.describe(error)
            }
        }
    }

    private func authorization(_ expected: UUID) -> @Sendable () async throws -> Void {
        { [weak self] in
            guard let self else { throw AnyHostError.sessionClosed }
            try await self.validate(expected)
        }
    }

    private func validate(_ expected: UUID) throws {
        try lifetime.requireActive()
        guard expected == epoch else { throw AnyHostError.sessionClosed }
    }

    public func revoke() {
        torahSourcesRetired = true
        if let sources = torahSources {
            torahSources = nil
            closingObservations.append(Task { await sources.retire() })
        }
        epoch = UUID(); canWrite = false; bookmarkTypes = []
        managedDocumentsAvailable = false; pendingManagedDocument = nil
        homeRequestID = nil; isWorkingWithHome = false; homeSnapshot = nil
        homeTask?.cancel()
        if let homeTask { closingObservations.append(homeTask) }
        homeTask = nil
        binReadEpoch &+= 1; binItems = []; isLoadingBin = false; binReadFailed = false
        _ = replaceObservationFeed(); searchTask?.cancel(); catalogRefreshTask?.cancel()
        for editor in editors.values { editor.revoke() }
    }

    public func drain() async {
        revoke()
        let stream = streamSession; streamSession = nil
        await stream?.invalidate()
        await observation?.value; observation = nil
        let closing = closingObservations; closingObservations = []
        for task in closing { await task.value }
        await searchTask?.value; searchTask = nil
        await catalogRefreshTask?.value; catalogRefreshTask = nil
        for editor in editors.values { await editor.drain() }
    }
}
#endif
