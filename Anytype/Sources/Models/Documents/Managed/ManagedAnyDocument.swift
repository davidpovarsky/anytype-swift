#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Combine
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
import UnifiedDocumentsSDK

/// In-memory model for the existing EditorPage renderer. Original Any snapshots
/// remain authoritative; this projection never opens Heart or persists a copy.
final class ManagedAnyDocument: BaseDocumentProtocol,
    EditorDocumentWriteLifetimeProviding, @unchecked Sendable {
    let reference: UnifiedDocumentReference
    let objectId: String
    let spaceId: String
    let mode: DocumentMode
    let infoContainer: any InfoContainerProtocol = InfoContainer()
    let detailsStorage = ObjectDetailsStorage()
    let editorWriteLifetime = EditorDocumentWriteLifetime()

    private struct State {
        var opened = false
        var retired = false
        var snapshot: UnifiedDocumentSnapshot?
        var children: [BlockInformation] = []
        var modelIDs: Set<String> = []
        var editableIDs: Set<String> = []
        var pending: ManagedAnyPendingTextEdit?
        var dispatchInFlight = false
        var reconciliationInFlight = false
        var observed: [String: ManagedAnyUndispatchedTextDraft] = [:]
        var undispatched: [String: ManagedAnyUndispatchedTextDraft] = [:]
        var nativePublicationDeferred = false
        var refreshFailed = false
        var acknowledgement: UnifiedAcknowledgement?
    }

    private let stateLock = NSLock()
    private var state = State()
    private let operations: ManagedAnyEditorOperations
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    @MainActor private var readTask: Task<Void, any Error>?

    init(reference: UnifiedDocumentReference, operations: ManagedAnyEditorOperations,
         mode: DocumentMode = .handling) throws {
        guard mode == .handling || mode == .preview else {
            throw ManagedAnyEditorError.unsupportedOperation("historicalRenderer")
        }
        self.reference = reference
        objectId = reference.nativeObjectID
        spaceId = reference.scope.spaceID
        self.operations = operations
        self.mode = mode
    }

    var children: [BlockInformation] { withState { $0.children } }
    var isOpened: Bool { withState { $0.opened && !$0.retired } }
    var isLocked: Bool {
        withState { $0.retired || (!$0.dispatchInFlight && ($0.pending != nil || !$0.undispatched.isEmpty)) }
    }
    var details: ObjectDetails? { detailsStorage.get(id: objectId) }
    var parsedProperties: ParsedProperties { .empty }
    var syncStatus: SpaceSyncStatus? { nil } // No invented peer-convergence state.
    var retainedSnapshot: UnifiedDocumentSnapshot? { withState { $0.snapshot } }
    var pendingTextEdit: ManagedAnyPendingTextEdit? { withState { $0.pending } }
    var undispatchedTextDrafts: [ManagedAnyUndispatchedTextDraft] {
        withState { state in
            state.observed.merging(state.undispatched) { _, newer in newer }
                .values.sorted { $0.blockID < $1.blockID }
        }
    }
    var hasRefreshFailure: Bool { withState { $0.refreshFailed } }
    var lastAcknowledgement: UnifiedAcknowledgement? { withState { $0.acknowledgement } }
    var editableBlockIDs: Set<String> { withState { $0.editableIDs } }

    var isEmpty: Bool {
        withState { value in
            guard let snapshot = value.snapshot else { return true }
            return snapshot.blocks.isEmpty || (snapshot.blocks.count == 1 &&
                snapshot.blocks[0].type == "paragraph" && snapshot.blocks[0].text.isEmpty)
        }
    }

    var permissions: ObjectPermissions {
        let admitted = withState { value in
            value.opened && !value.retired && !value.refreshFailed &&
                (value.dispatchInFlight || (value.pending == nil && value.undispatched.isEmpty)) &&
                !value.editableIDs.isEmpty && !Self.isArchived(value.snapshot)
        }
        var result = ObjectPermissions()
        if mode == .handling && admitted {
            result.canEditBlocks = true
            result.editBlocks = .edit
        }
        // All unrelated original actions require separately qualified adapters.
        return result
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

    /// The managed assembly's local-event callback calls this method directly.
    /// It must not send an EventsBunch into the global Heart event bus.
    @MainActor
    func refreshFromNative() async throws {
        if let pending = pendingTextEdit { throw ManagedAnyEditorError.pendingWrite(pending.operationID) }
        guard undispatchedTextDrafts.isEmpty else { throw ManagedAnyEditorError.undispatchedDraft }
        if let readTask { return try await readTask.value }
        let task = Task { @MainActor [self] in
            let admission = try admit()
            defer { admission.cancel() }
            let snapshot = try await operations.read(reference)
            try Task.checkCancellation()
            try install(snapshot)
            editorWriteLifetime.confirmOpened()
        }
        readTask = task
        defer { readTask = nil }
        try await task.value
    }

    /// Managed-local events may request a read, but cannot ACK a write or replace
    /// a pending/newer draft. The assembly invokes this instead of Heart's bus.
    @MainActor
    func receiveLocalRefresh(contextID: String) async {
        guard contextID.utf8.elementsEqual(objectId.utf8) else {
            retire()
            return
        }
        guard pendingTextEdit == nil, undispatchedTextDrafts.isEmpty else { return }
        do { try await refreshFromNative() }
        catch {
            withState { $0.refreshFailed = true }
            updates.send([.permissions])
        }
    }

    /// Synchronous revocation stops admission immediately. Already registered
    /// work remains in the same lifetime until its real callback completes.
    func retire() {
        withState { $0.retired = true }
        editorWriteLifetime.markUnavailable()
    }

    func drain() async { await editorWriteLifetime.waitForOperationsToDrain() }

    @MainActor
    func close() async throws {
        retire()
        readTask?.cancel()
        await drain()
        if let pending = pendingTextEdit {
            // The host must retain/reconcile this exact intention before it can
            // discard the model. Closing never erases a failed UI draft.
            throw ManagedAnyEditorError.pendingWrite(pending.operationID)
        }
        guard undispatchedTextDrafts.isEmpty else { throw ManagedAnyEditorError.undispatchedDraft }
        withState { $0.opened = false }
        updates.send([.permissions])
    }

    /// Called synchronously by the original action handler before it queues a
    /// task behind a prior write. Captures display input without changing the
    /// native base, making an optimistic local event into an ACK, or refreshing
    /// old native text over a newer visible draft.
    @MainActor
    func textWillEnqueue(contextID: String, blockID: String, value: MiddlewareString) throws {
        guard contextID.utf8.elementsEqual(objectId.utf8), mode == .handling else {
            throw ManagedAnyEditorError.wrongDocument
        }
        let admission = try admit()
        defer { admission.cancel() }
        try withState { state in
            guard state.opened, !state.refreshFailed, let snapshot = state.snapshot,
                  state.editableIDs.contains(blockID), !Self.isArchived(snapshot) else {
                throw UnifiedDocumentFailure.readOnlyBlock(blockID)
            }
            if state.pending != nil || !state.undispatched.isEmpty {
                try Self.retainUndispatched(in: &state, blockID: blockID, value: value)
            } else {
                try Self.requireRetainable(state, blockID: blockID, value: value)
                state.observed[blockID] = .init(base: state.observed[blockID]?.base ?? snapshot,
                                              blockID: blockID, value: value)
            }
        }
    }

    /// Completes an already-captured UI no-op against the retained authenticated
    /// native snapshot. It never clears a pending operation or turns matching
    /// display text into an ACK. A later differing draft remains untouched.
    @MainActor
    func textDidCompleteWithoutDispatch(contextID: String, blockID: String,
                                        value: MiddlewareString) throws {
        guard contextID.utf8.elementsEqual(objectId.utf8), mode == .handling else {
            throw ManagedAnyEditorError.wrongDocument
        }
        let admission = try admit()
        defer { admission.cancel() }
        let completion = try withState { state -> (Bool, UnifiedDocumentSnapshot?) in
            guard !state.retired else { throw ManagedAnyEditorError.retired }
            if let pending = state.pending { throw ManagedAnyEditorError.pendingWrite(pending.operationID) }
            guard state.opened, !state.refreshFailed, !state.dispatchInFlight,
                  !state.reconciliationInFlight, let snapshot = state.snapshot else {
                throw ManagedAnyEditorError.refreshUnavailable
            }
            let currentEditableIDs = try makeProjection(snapshot).editableIDs
            guard currentEditableIDs.contains(blockID), !Self.isArchived(snapshot),
                  let block = snapshot.blocks.first(where: { $0.id.utf8.elementsEqual(blockID.utf8) }) else {
                throw UnifiedDocumentFailure.readOnlyBlock(blockID)
            }
            let source = try ManagedAnyInlineCodec.replacing(source: block.text,
                literal: block.type == "code", with: value, spaceID: spaceId, objectID: objectId)
            guard source.utf8.elementsEqual(block.text.utf8) else {
                throw ManagedAnyEditorError.undispatchedDraft
            }
            var changed = false
            if let draft = state.observed[blockID], Self.sameText(draft.value, value) {
                state.observed.removeValue(forKey: blockID); changed = true
            }
            if let draft = state.undispatched[blockID], Self.sameText(draft.value, value) {
                state.undispatched.removeValue(forKey: blockID); changed = true
            }
            let publish = changed && state.nativePublicationDeferred &&
                state.observed.isEmpty && state.undispatched.isEmpty
            return (changed, publish ? snapshot : nil)
        }
        if let snapshot = completion.1 {
            // A preceding ACK may have retained this snapshot while a duplicate
            // UI draft prevented publication. Publish only after all drafts have
            // completed; no new read, operation identity or CAS is introduced.
            try install(snapshot)
        } else if completion.0 {
            updates.send([.permissions])
        }
    }

    @MainActor
    func setText(contextID: String, blockID: String, value: MiddlewareString) async throws {
        guard contextID.utf8.elementsEqual(objectId.utf8) else {
            throw ManagedAnyEditorError.wrongDocument
        }
        guard mode == .handling else { throw ManagedAnyEditorError.unsupportedOperation("previewWrite") }
        guard readTask == nil else { throw ManagedAnyEditorError.unsupportedOperation("refreshInProgress") }
        let admission = try admit()
        defer { admission.cancel() }
        // Per-block scheduling in the original action handler does not imply
        // global document serialization. Preserve newer UI input if another
        // block/write is awaiting ACK, without changing that original request.
        try withState { state in
            if state.pending != nil || !state.undispatched.isEmpty {
                try Self.retainUndispatched(in: &state, blockID: blockID, value: value)
                if let pending = state.pending { throw ManagedAnyEditorError.pendingWrite(pending.operationID) }
                throw ManagedAnyEditorError.undispatchedDraft
            }
        }
        let base = try withState { state -> UnifiedDocumentSnapshot in
            if let pending = state.pending {
                try Self.retainUndispatched(in: &state, blockID: blockID, value: value)
                throw ManagedAnyEditorError.pendingWrite(pending.operationID)
            }
            guard state.opened, let snapshot = state.snapshot else { throw ManagedAnyEditorError.notOpened }
            guard state.editableIDs.contains(blockID), !Self.isArchived(snapshot) else {
                throw UnifiedDocumentFailure.readOnlyBlock(blockID)
            }
            return snapshot
        }
        guard let block = base.blocks.first(where: { $0.id.utf8.elementsEqual(blockID.utf8) }) else {
            throw ManagedAnyEditorError.wrongDocument
        }
        let source = try ManagedAnyInlineCodec.replacing(source: block.text,
            literal: block.type == "code", with: value, spaceID: spaceId, objectID: objectId)
        try await operations.validate()
        if source.utf8.elementsEqual(block.text.utf8) {
            withState { state in
                if let observed = state.observed[blockID], Self.sameText(observed.value, value) {
                    state.observed.removeValue(forKey: blockID)
                }
            }
            return
        }
        let edit = ManagedAnyPendingTextEdit(operationID: UUID(), base: base,
                                            blockID: blockID, inlineSource: source)
        try withState { state in
            guard !state.retired else { throw ManagedAnyEditorError.retired }
            if let pending = state.pending {
                try Self.retainUndispatched(in: &state, blockID: blockID, value: value)
                throw ManagedAnyEditorError.pendingWrite(pending.operationID)
            }
            if !state.undispatched.isEmpty {
                try Self.retainUndispatched(in: &state, blockID: blockID, value: value)
                throw ManagedAnyEditorError.undispatchedDraft
            }
            // Consume only the exact input being admitted now. Any later or
            // other-block input observed during validation keeps its old base
            // and cannot be automatically rebased after this write's ACK.
            for (id, draft) in state.observed {
                if id != blockID || !Self.sameText(draft.value, value) {
                    state.undispatched[id] = draft
                }
            }
            state.observed.removeAll()
            state.pending = edit
            state.dispatchInFlight = true
            state.acknowledgement = nil
        }
        do {
            let result = try await operations.save(edit)
            // Retain the historical receipt before any current-read or owner
            // failure. It is never converted into a current editor CAS.
            withState { $0.acknowledgement = result.acknowledgement }
            let current: UnifiedDocumentSnapshot
            if let snapshot = result.currentSnapshot { current = snapshot }
            else { current = try await operations.read(reference) }
            try install(current, resolving: edit.operationID)
            withState { $0.dispatchInFlight = false }
            if !undispatchedTextDrafts.isEmpty { updates.send([.permissions]) }
        } catch {
            // The original UUID/base/source remains intact. A subsequent call
            // refuses this pending operation rather than overwriting it.
            withState { $0.dispatchInFlight = false }
            updates.send([.permissions])
            throw error
        }
    }

    /// User/host-selected read-only recovery. An absent native operation stays
    /// unresolved; this method cannot dispatch the pending write or clear it
    /// from matching current text. Newer undispatched UI input remains separate.
    @MainActor
    func reconcilePendingTextEdit(operationID: UUID) async throws {
        let admission = try admit()
        defer { admission.cancel() }
        let edit = try withState { state -> ManagedAnyPendingTextEdit in
            guard let pending = state.pending, pending.operationID == operationID,
                  !state.dispatchInFlight, !state.reconciliationInFlight else {
                throw ManagedAnyEditorError.invalidReceipt
            }
            state.reconciliationInFlight = true
            return pending
        }
        defer { withState { $0.reconciliationInFlight = false } }
        do {
            let result = try await operations.reconcile(edit)
            withState { $0.acknowledgement = result.acknowledgement }
            // The current native read is a separate observation, never a CAS
            // reconstructed from the historical mutation receipt.
            let current = try await operations.read(reference)
            try install(current, resolving: operationID)
            updates.send([.permissions])
        } catch {
            updates.send([.permissions])
            throw error
        }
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
    private func install(_ snapshot: UnifiedDocumentSnapshot, resolving operationID: UUID? = nil) throws {
        try operations.requireSnapshot(snapshot, reference: reference)
        let projection = try makeProjection(snapshot)
        var publish = true
        try withState { state in
            guard !state.retired else { throw ManagedAnyEditorError.retired }
            if let pending = state.pending {
                guard operationID == pending.operationID,
                      state.acknowledgement?.operationID == pending.operationID else {
                    throw ManagedAnyEditorError.pendingWrite(pending.operationID)
                }
            } else if operationID != nil { throw ManagedAnyEditorError.invalidReceipt }
            if !state.undispatched.isEmpty || !state.observed.isEmpty {
                // Retain the newly observed native state for explicit host
                // resolution, without publishing over a later original UI draft.
                for (id, draft) in state.observed { state.undispatched[id] = draft }
                state.observed.removeAll()
                state.snapshot = snapshot
                state.pending = nil
                state.nativePublicationDeferred = true
                publish = false
                return
            }
            let newIDs = Set(projection.information.map(\.id))
            for info in projection.information { infoContainer.add(info) }
            for old in state.modelIDs.subtracting(newIDs) { infoContainer.remove(id: old) }
            detailsStorage.removeAll()
            detailsStorage.add(details: projection.details)
            state.snapshot = snapshot
            state.children = projection.children
            state.modelIDs = newIDs
            state.editableIDs = projection.editableIDs
            state.opened = true
            state.pending = nil
            state.refreshFailed = false
            state.nativePublicationDeferred = false
        }
        if publish { updates.send([.general]) }
    }

    private struct Projection {
        let information: [BlockInformation]
        let children: [BlockInformation]
        let details: ObjectDetails
        let editableIDs: Set<String>
    }

    private func makeProjection(_ snapshot: UnifiedDocumentSnapshot) throws -> Projection {
        guard snapshot.native.unreachableIDs.isEmpty,
              snapshot.native.depthFirstIDs.count == snapshot.blocks.count,
              !snapshot.blocks.contains(where: { $0.id.utf8.elementsEqual(objectId.utf8) }) else {
            throw ManagedAnyEditorError.invalidHierarchy
        }
        let byID = Dictionary(uniqueKeysWithValues: snapshot.blocks.map { ($0.id, $0) })
        var childIDs: [String: [String]] = [:]
        var depth: [String: Int] = [objectId: 0]
        var information: [BlockInformation] = []
        var editableIDs = Set<String>()
        let nativeEditable = Set(snapshot.editableTextBlocks.map(\.id))
        for id in snapshot.native.depthFirstIDs {
            guard let block = byID[id] else { throw ManagedAnyEditorError.invalidHierarchy }
            let parent = block.parentID.isEmpty ? objectId : block.parentID
            guard let parentDepth = depth[parent], parentDepth < 256 else {
                throw ManagedAnyEditorError.invalidHierarchy
            }
            depth[id] = parentDepth + 1
            childIDs[parent, default: []].append(id)
        }
        for id in snapshot.native.depthFirstIDs {
            guard let block = byID[id] else { throw ManagedAnyEditorError.invalidHierarchy }
            let parent = block.parentID.isEmpty ? objectId : block.parentID
            let projected = nativeEditable.contains(id)
                ? (try? textInformation(block, parent: parent, children: childIDs[id] ?? [])) : nil
            if let projected {
                information.append(projected)
                if nativeEditable.contains(id) { editableIDs.insert(id) }
            } else {
                information.append(.init(id: id, content: .unsupported,
                    backgroundColor: nil, horizontalAlignment: .left,
                    childrenIds: childIDs[id] ?? [],
                    configurationData: .init(parentId: parent, backgroundColor: nil), fields: [:]))
            }
        }
        let root = BlockInformation(id: objectId, content: .smartblock(.init(style: .page)),
            backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: childIDs[objectId] ?? [], configurationData: .init(backgroundColor: nil), fields: [:])
        let details = ObjectDetails(id: objectId, values: [
            BundledPropertyKey.name.rawValue: Google_Protobuf_Value(stringValue: snapshot.title),
            BundledPropertyKey.spaceId.rawValue: Google_Protobuf_Value(stringValue: spaceId),
            BundledPropertyKey.resolvedLayout.rawValue:
                Google_Protobuf_Value(numberValue: Double(Anytype_Model_ObjectType.Layout.basic.rawValue))
        ])
        return .init(information: [root] + information, children: information,
                     details: details, editableIDs: editableIDs)
    }

    private func textInformation(_ block: AnyEditorBlock, parent: String,
                                 children: [String]) throws -> BlockInformation {
        let style = block.native["style"]?.object ?? [:]
        let shared: Set<String> = ["pinkhaWritingDirection", "pinkhaTextAlignment", "pinkhaAlignmentWasExplicit"]
        let kind: BlockText.Style
        var allowed = shared
        var checked = false
        var number = 1
        var fields: BlockFields = [:]
        switch block.type {
        case "paragraph": kind = .text
        case "quote": kind = .quote
        case "heading", "code":
            // The original UIKit converter derives bold/keyboard marks from
            // these block fonts. A raw MiddlewareString roundtrip is therefore
            // insufficient to prove the native inline source is unchanged.
            // Keep the original unsupported cell until an intrinsic-font-aware
            // adapter and the separate code-row input path are qualified.
            throw ManagedAnyEditorError.unsupportedOperation("intrinsicBlockFontRoundtrip")
        case "check_list_item":
            kind = .checkbox
            allowed.insert("checked")
            guard style["checked"] == nil || style["checked"]?.bool != nil else {
                throw ManagedAnyEditorError.unsupportedInline
            }
            checked = style["checked"]?.bool ?? false
        case "list_item":
            allowed.formUnion(["ordered", "number"])
            guard let ordered = style["ordered"]?.bool else { throw ManagedAnyEditorError.unsupportedInline }
            kind = ordered ? .numbered : .bulleted
            if ordered {
                guard let nativeNumber = style["number"]?.integer, (1...1_000_000).contains(nativeNumber) else {
                    throw ManagedAnyEditorError.unsupportedInline
                }
                number = Int(nativeNumber)
            } else if style["number"] != nil { throw ManagedAnyEditorError.unsupportedInline }
        default: throw ManagedAnyEditorError.unsupportedOperation("blockType")
        }
        guard Set(style.keys).isSubset(of: allowed),
              style["pinkhaWritingDirection"] == nil || block.direction != nil,
              style["pinkhaTextAlignment"] == nil || block.alignment != nil,
              style["pinkhaAlignmentWasExplicit"] == nil || style["pinkhaAlignmentWasExplicit"]?.bool != nil else {
            throw ManagedAnyEditorError.unsupportedInline
        }
        // The original renderer infers inherited/natural direction from its
        // UIKit context. It has no retained input for a native forced direction
        // yet; preserve that complete block as opaque instead of dropping it.
        guard block.direction == nil || block.direction == .natural else {
            throw ManagedAnyEditorError.unsupportedOperation("forcedParagraphDirection")
        }
        let alignment: LayoutAlignment
        switch block.alignment {
        case .center: alignment = .center
        case .right: alignment = .right
        case .justified: alignment = .justify
        case .left, .natural, nil: alignment = .left
        }
        if style["pinkhaAlignmentWasExplicit"]?.bool == true, let value = block.alignment {
            fields[PinkhaSchemaRoles.blockTextDirectionField] = Google_Protobuf_Value(stringValue: "explicit:" + value.rawValue)
        }
        let inline = try ManagedAnyInlineCodec.read(source: block.text, literal: block.type == "code",
                                                   spaceID: spaceId, objectID: objectId)
        let text = BlockText(text: inline.text, marks: inline.marks, color: nil, contentType: kind,
                             checked: checked, number: number, iconEmoji: "", iconImage: "")
        return .init(id: block.id, content: .text(text), backgroundColor: nil,
            horizontalAlignment: alignment, childrenIds: children,
            configurationData: .init(parentId: parent, backgroundColor: nil), fields: fields)
    }

    private static func isArchived(_ snapshot: UnifiedDocumentSnapshot?) -> Bool {
        guard let snapshot else { return false }
        return snapshot.nativeObject["_deletedAt"] != nil ||
            snapshot.nativeObject["any"]?["collections"]?.array?.contains(.string("bin")) == true
    }

    private static func retainUndispatched(in state: inout State, blockID: String,
                                           value: MiddlewareString) throws {
        try requireRetainable(state, blockID: blockID, value: value)
        guard let base = state.snapshot ?? state.pending?.base else {
            throw ManagedAnyEditorError.notOpened
        }
        let original = state.undispatched[blockID] ?? state.observed[blockID]
        // Coalesce only never-dispatched UI text for this exact block. The
        // immutable native request in state.pending is never changed.
        state.undispatched[blockID] = .init(base: original?.base ?? base, blockID: blockID, value: value)
        state.observed.removeValue(forKey: blockID)
    }

    private static func requireRetainable(_ state: State, blockID: String,
                                          value: MiddlewareString) throws {
        guard let base = state.snapshot ?? state.pending?.base,
              base.blocks.contains(where: { $0.id.utf8.elementsEqual(blockID.utf8) }),
              value.text.utf8.count <= 65_536, value.marks.marks.count <= 4096,
              value.marks.unknownFields == .init(),
              value.marks.marks.allSatisfy({ $0.unknownFields == .init() && $0.range.unknownFields == .init() }) else {
            throw ManagedAnyEditorError.limit
        }
        func charge(_ value: MiddlewareString) -> Int {
            value.text.utf8.count + value.marks.marks.reduce(0) { $0 + $1.param.utf8.count + 32 }
        }
        let all = state.observed.merging(state.undispatched) { _, newer in newer }
        let old = all[blockID]
        let retainedBytes = all.values.reduce(0) { $0 + charge($1.value) }
        guard (old != nil || all.count < 32),
              retainedBytes - (old.map { charge($0.value) } ?? 0) + charge(value) <= 1_048_576 else {
            throw ManagedAnyEditorError.limit
        }
    }

    private static func sameText(_ lhs: MiddlewareString, _ rhs: MiddlewareString) -> Bool {
        lhs.text.utf8.elementsEqual(rhs.text.utf8) &&
            lhs.marks.unknownFields == rhs.marks.unknownFields &&
            lhs.marks.marks.count == rhs.marks.marks.count &&
            zip(lhs.marks.marks, rhs.marks.marks).allSatisfy { a, b in
                a.type == b.type && a.hasRange == b.hasRange && a.range == b.range &&
                    a.param.utf8.elementsEqual(b.param.utf8) && a.unknownFields == b.unknownFields
            }
    }

    private func withState<Value>(_ body: (inout State) throws -> Value) rethrows -> Value {
        stateLock.lock()
        defer { stateLock.unlock() }
        return try body(&state)
    }
}
#endif
