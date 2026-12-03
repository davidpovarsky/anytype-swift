#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Combine
import Foundation
import PinkhaAnyHost
import Services
import UnifiedDocumentsSDK

/// A read-only BaseDocument for the CURRENT original EditorPage renderer.
/// The native structural observation remains complete and authoritative. This
/// model never activates an epoch, writes a block, opens an engine or persists
/// a projected document. Renderer-compatible paragraphs do not confer a lease.
final class ManagedAnyStructuralDocument: BaseDocumentProtocol,
    EditorDocumentWriteLifetimeProviding, @unchecked Sendable {
    let reference: UnifiedDocumentReference
    let objectId: String
    let spaceId: String
    let mode: DocumentMode = .preview
    let infoContainer: any InfoContainerProtocol = InfoContainer()
    let detailsStorage = ObjectDetailsStorage()
    let editorWriteLifetime = EditorDocumentWriteLifetime()

    private struct State {
        var opened = false
        var retired = false
        var refreshFailed = false
        var observation: ManagedAnyStructuralReadObservation?
        var children: [BlockInformation] = []
        var modelIDs: Set<String> = []
        var compatibleParagraphIDs: Set<String> = []
    }

    private let stateLock = NSLock()
    private var state = State()
    private let provider: ManagedAnyStructuralOperationProvider
    private let displayTitle: String
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    private struct AdmittedRead {
        let id: UUID
        let invalidationSequence: UInt64
        let task: Task<Void, any Error>
    }

    @MainActor private var readTask: AdmittedRead?
    @MainActor private var invalidationSequence: UInt64 = 0

    /// displayTitle is presentation context supplied by the original host. It
    /// is never written back as native metadata or inferred from block content.
    @MainActor
    init(reference: UnifiedDocumentReference,
         provider: ManagedAnyStructuralOperationProvider, displayTitle: String) throws {
        guard provider.reference == reference else { throw ManagedAnyEditorError.wrongDocument }
        guard displayTitle.utf8.count <= 16_384 else { throw ManagedAnyEditorError.limit }
        self.reference = reference
        objectId = reference.nativeObjectID
        spaceId = reference.scope.spaceID
        self.provider = provider
        self.displayTitle = displayTitle
    }

    var children: [BlockInformation] { withState { $0.children } }
    var isOpened: Bool { withState { $0.opened && !$0.retired } }
    var isLocked: Bool { true }
    var details: ObjectDetails? { detailsStorage.get(id: objectId) }
    var parsedProperties: ParsedProperties { .empty }
    var syncStatus: SpaceSyncStatus? { nil }
    var permissions: ObjectPermissions { ObjectPermissions() }
    var retainedObservation: ManagedAnyStructuralReadObservation? {
        withState { $0.observation }
    }
    var hasRefreshFailure: Bool { withState { $0.refreshFailed } }

    /// Compatibility data for a later qualified writer; preview permissions
    /// remain read-only even when a paragraph has a lossless original view.
    var compatibleParagraphIDs: Set<String> { withState { $0.compatibleParagraphIDs } }

    var isEmpty: Bool {
        withState { state in
            guard let read = state.observation?.read else { return true }
            return read.blocks.isEmpty
        }
    }

    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> {
        updates.merge(with: Just(isOpened ? [.general] : []))
            .filter { !$0.isEmpty }.eraseToAnyPublisher()
    }

    func subscibeFor(update requested: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        updates.merge(with: Just(isOpened ? requested : []))
            .map { change in
                change.contains(.general) ? requested : requested.filter { change.contains($0) }
            }
            .filter { !$0.isEmpty }.eraseToAnyPublisher()
    }

    @MainActor
    func open() async throws {
        if isOpened { return }
        try await refreshFromNative()
    }

    @MainActor
    func update() async throws { try await refreshFromNative() }

    /// One model-owned read may be joined by multiple renderer refreshes. A mode
    /// invalidation arriving during that read requires a later admission; it is
    /// never consumed by the older read merely because both callers awaited it.
    @MainActor
    func refreshFromNative() async throws {
        while true {
            try Task.checkCancellation()
            guard !withState({ $0.retired }) else { throw ManagedAnyEditorError.retired }

            let admitted: AdmittedRead
            if let existing = readTask {
                admitted = existing
            } else {
                let id = UUID()
                let sequence = invalidationSequence
                let task = Task { @MainActor [self] in
                    // Cleanup belongs to this actual task, not any one waiter.
                    // An older waiter cannot clear a subsequently admitted read.
                    defer {
                        if readTask?.id == id { readTask = nil }
                    }
                    try Task.checkCancellation()
                    let admission = try admit()
                    defer { admission.cancel() }
                    do {
                        let observation = try await provider.read()
                        try Task.checkCancellation()
                        guard sequence == invalidationSequence else { return }
                        try install(observation)
                        // This preview instance never un-retires. In particular,
                        // do not reactivate its lifetime after a concurrent retire.
                    } catch {
                        withState { $0.refreshFailed = true }
                        updates.send([.permissions])
                        throw error
                    }
                }
                admitted = AdmittedRead(id: id, invalidationSequence: sequence, task: task)
                readTask = admitted
            }

            // Cancelling one waiter does not discard a read shared with another.
            // The actual owner remains tracked until completion; close cancels
            // it and drain joins it even before its native admission begins.
            try await admitted.task.value
            try Task.checkCancellation()
            guard !withState({ $0.retired }) else { throw ManagedAnyEditorError.retired }
            if admitted.invalidationSequence == invalidationSequence { return }
        }
    }

    /// A mode event is an invalidation hint. It cannot supply renderer rows,
    /// select another provider, acknowledge a write or clear a journal entry.
    @MainActor
    func receiveModeObservation(_ observed: UnifiedDocumentEditorModeObservation) async throws {
        guard observed.document == reference else {
            retire()
            throw ManagedAnyEditorError.wrongDocument
        }
        guard observed.mode == .structuralRequired else {
            retire()
            throw AnyStructuralEditorError.unavailable
        }
        if let retained = retainedObservation {
            guard retained.ownerGeneration == observed.ownerGeneration,
                  retained.engineStartedAt.utf8.elementsEqual(observed.engineStartedAt.utf8) else {
                retire()
                throw UnifiedDocumentFailure.wrongOwner
            }
        }
        try Task.checkCancellation()
        guard !withState({ $0.retired }) else { throw ManagedAnyEditorError.retired }
        guard invalidationSequence < UInt64.max else {
            retire()
            throw ManagedAnyEditorError.limit
        }
        invalidationSequence += 1
        // A pre-existing read cannot satisfy this event. The authenticated
        // provider must perform a new full-reference/frontier join; the event
        // supplies no renderer rows, CAS, ancestor proof or acknowledgement.
        try await refreshFromNative()
    }

    func retire() {
        withState { $0.retired = true }
        editorWriteLifetime.markUnavailable()
    }

    /// The parent first retires this document, preventing any new admissions.
    /// Join the retained task as well as the original lifetime's native work:
    /// a task queued on MainActor may not have acquired its admission yet.
    @MainActor
    func drain() async {
        let retained = readTask
        await editorWriteLifetime.waitForOperationsToDrain()
        if let retained { _ = try? await retained.task.value }
    }

    @MainActor
    func close() async throws {
        retire()
        readTask?.task.cancel()
        await drain()
        withState { $0.opened = false }
        updates.send([.permissions])
    }

    private func admit() throws -> EditorDocumentWriteLifetime.Observation {
        guard let token = editorWriteLifetime.token(),
              let admission = editorWriteLifetime.admitOperation(token) else {
            throw ManagedAnyEditorError.retired
        }
        guard !withState({ $0.retired }) else {
            admission.cancel()
            throw ManagedAnyEditorError.retired
        }
        return admission
    }

    @MainActor
    private func install(_ observation: ManagedAnyStructuralReadObservation) throws {
        guard observation.reference == reference else { throw ManagedAnyEditorError.wrongDocument }
        let projection = try ManagedAnyStructuralProjection(
            read: observation.read, reference: reference, title: displayTitle)
        try withState { state in
            guard !state.retired else { throw ManagedAnyEditorError.retired }
            if let previous = state.observation {
                guard previous.ownerGeneration == observation.ownerGeneration,
                      previous.engineStartedAt.utf8.elementsEqual(observation.engineStartedAt.utf8),
                      previous.networkID.utf8.elementsEqual(observation.networkID.utf8) else {
                    throw UnifiedDocumentFailure.wrongOwner
                }
            }
            let newIDs = Set(projection.information.map(\.id))
            for information in projection.information { infoContainer.add(information) }
            for old in state.modelIDs.subtracting(newIDs) { infoContainer.remove(id: old) }
            detailsStorage.removeAll()
            detailsStorage.add(details: projection.details)
            state.observation = observation
            state.children = projection.children
            state.modelIDs = newIDs
            state.compatibleParagraphIDs = projection.editableIDs
            state.opened = true
            state.refreshFailed = false
        }
        updates.send([.general])
    }

    private func withState<Value>(_ body: (inout State) throws -> Value) rethrows -> Value {
        stateLock.lock()
        defer { stateLock.unlock() }
        return try body(&state)
    }
}
#endif
