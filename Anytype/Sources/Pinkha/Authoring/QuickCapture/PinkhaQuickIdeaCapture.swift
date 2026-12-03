import SwiftUI
import Services
import PinkhaKit
import Factory

enum PinkhaIdeaWritingKind: String, CaseIterable, Identifiable {
    case chiddush, article, research
    var id: Self { self }
    var schemaRole: String {
        switch self {
        case .chiddush: PinkhaSchemaRoles.chiddushKey
        case .article: PinkhaSchemaRoles.articleKey
        case .research: PinkhaSchemaRoles.researchKey
        }
    }
    func title(hebrew: Bool) -> String {
        switch self {
        case .chiddush: hebrew ? "חידוש" : "Chiddush"
        case .article: hebrew ? "מאמר" : "Article"
        case .research: hebrew ? "מחקר" : "Research"
        }
    }
}

@MainActor
final class PinkhaQuickIdeaBridge {
    @Injected(\.objectActionsService) private var objects: any ObjectActionsServiceProtocol
    @Injected(\.objectTypeProvider) private var types: any ObjectTypeProviderProtocol
    @Injected(\.objectLifecycleService) private var lifecycle: any ObjectLifecycleServiceProtocol
    @Injected(\.blockService) private var blocks: any BlockServiceProtocol
    @Injected(\.pinkhaBootstrapService) private var bootstrap: any PinkhaSpaceBootstrapServiceProtocol
    private let authorize: @MainActor @Sendable () throws -> Void
    private weak var nativeOwner: EditorDocumentWriteOwner?
    private let createdObjectOwner: @MainActor (String, String) -> EditorDocumentWriteOwner?

    init(authorize: @escaping @MainActor @Sendable () throws -> Void,
         createdObjectOwner: @escaping @MainActor (String, String) -> EditorDocumentWriteOwner? = { _, _ in nil },
         nativeOwner: EditorDocumentWriteOwner? = nil) {
        self.authorize = authorize; self.createdObjectOwner = createdObjectOwner; self.nativeOwner = nativeOwner
    }

    func classify(_ capture: QuickCaptureCreatedBanner, kind: PinkhaIdeaWritingKind,
                  source: TorahAssociationItem?) async throws {
        let owner = try captureOwner(objectID: capture.objectId, spaceID: capture.spaceId)
        try await owner.performMutation(spaceId: capture.spaceId, createdInContext: capture.objectId,
                                        requiredPermissions: [.changeType]) { @MainActor [self] in
            try await classifyWithOriginalOwner(capture, kind: kind, source: source)
        }
    }

    private func classifyWithOriginalOwner(_ capture: QuickCaptureCreatedBanner, kind: PinkhaIdeaWritingKind,
                                           source: TorahAssociationItem?) async throws {
        try authorize()
        guard let manifest = bootstrap.manifest(forSpaceId: capture.spaceId),
              let typeID = manifest.registeredDocumentTypes[kind.schemaRole] else {
            throw PinkhaRevisionError.invalidRevision
        }
        let type = try types.objectType(id: typeID)
        let current = try await lifecycle.openForPreview(contextId: capture.objectId, spaceId: capture.spaceId)
        guard current.rootID == capture.objectId else { throw PinkhaRevisionError.invalidRevision }
        try authorize()
        try await objects.setObjectType(objectId: capture.objectId, typeUniqueKey: type.uniqueKey)
        if let source {
            try authorize()
            let session = try TorahEditorSession(spaceId: capture.spaceId, objectId: capture.objectId)
            let authorize = self.authorize
            session.installAssociationEditingPolicy {
                do { try authorize(); return true } catch { return false }
            }
            let existing = try await session.associationSnapshot(for: session.documentAssociationContext)
            if !existing.contains(where: { $0.kind == source.kind && $0.providerID == source.providerID && $0.canonicalKey == source.canonicalKey }) {
                guard source.kind == .ref, source.providerID == "sefaria" else { throw PinkhaRevisionError.invalidRevision }
                let result = TorahEditorSession.SearchResult(id: source.id, scope: .references,
                    providerValue: source.canonicalKey, labelHe: source.labelHe, labelEn: source.labelEn,
                    fallbackTitle: source.canonicalKey, fallbackSubtitle: nil)
                _ = try await session.link(result, to: session.documentAssociationContext, rawQuery: source.canonicalKey,
                                            isCurrentRequest: {
                    do { try authorize(); return true } catch { return false }
                })
            }
        }
        try authorize()
        let confirmed = try await lifecycle.openForPreview(contextId: capture.objectId, spaceId: capture.spaceId)
        guard let details = confirmed.details.first(where: { $0.id == capture.objectId }),
              ObjectDetails(id: details.id, values: details.details.fields).type == typeID else {
            throw PinkhaRevisionError.restoreUnconfirmed
        }
    }

    /// Original link block: the capture remains a native object, with original backlinks and navigation.
    func link(_ capture: QuickCaptureCreatedBanner, into targetObjectID: String, spaceID: String) async throws {
        guard let nativeOwner else { throw EditorDocumentWriteError.rejected(.unqualifiedDispatch) }
        try await nativeOwner.performMutation(spaceId: spaceID, createdInContext: targetObjectID) { @MainActor [self] in
            try await linkWithOriginalOwner(capture, into: targetObjectID, spaceID: spaceID)
        }
    }

    private func linkWithOriginalOwner(_ capture: QuickCaptureCreatedBanner, into targetObjectID: String,
                                      spaceID: String) async throws {
        try authorize()
        guard capture.spaceId == spaceID, capture.objectId != targetObjectID else { throw PinkhaRevisionError.invalidRevision }
        let target = try await lifecycle.openForPreview(contextId: targetObjectID, spaceId: spaceID)
        guard target.rootID == targetObjectID else { throw PinkhaRevisionError.invalidRevision }
        if target.blocks.contains(where: { $0.link.targetBlockID == capture.objectId }) { return }
        try authorize()
        _ = try await blocks.addFirstBlock(contextId: targetObjectID, info: .emptyLink(targetId: capture.objectId))
        let confirmed = try await lifecycle.openForPreview(contextId: targetObjectID, spaceId: spaceID)
        guard confirmed.blocks.contains(where: { $0.link.targetBlockID == capture.objectId }) else {
            throw PinkhaRevisionError.restoreUnconfirmed
        }
    }

    func archive(_ capture: QuickCaptureCreatedBanner) async throws {
        let owner = try captureOwner(objectID: capture.objectId, spaceID: capture.spaceId)
        try await owner.performMutation(spaceId: capture.spaceId, createdInContext: capture.objectId,
                                        requiredPermissions: [.archive]) { @MainActor [self] in
            try authorize()
            try await objects.setArchive(objectIds: [capture.objectId], true)
        }
    }

    func title(objectID: String, spaceID: String) async throws -> String {
        let owner = try captureOwner(objectID: objectID, spaceID: spaceID)
        return try await owner.performRead(contextId: objectID, spaceId: spaceID,
                                           rpcNames: ["ObjectShow"]) { @MainActor [self] in
            let view = try await lifecycle.openForPreview(contextId: objectID, spaceId: spaceID)
            guard view.rootID == objectID,
                  let details = view.details.first(where: { $0.id == objectID }) else {
                throw PinkhaRevisionError.invalidRevision
            }
            return ObjectDetails(id: details.id, values: details.details.fields).name
        }
    }

    private func captureOwner(objectID: String, spaceID: String) throws -> EditorDocumentWriteOwner {
        // The original capture/factory host must provide its actual attached owner.
        // A parent-document owner cannot authorize writes to this different object.
        guard let owner = createdObjectOwner(objectID, spaceID) else {
            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
        }
        try owner.validateOwnership()
        return owner
    }
}

/// Only native object identities are stored on the current native document.
/// The original capture service continues to own all draft and document text.
@MainActor
private struct PinkhaPendingIdeas {
    struct Reference: Codable, Equatable, Identifiable {
        let objectID: String
        let spaceID: String
        let createdAt: Date
        var id: String { objectID }
        var banner: QuickCaptureCreatedBanner {
            .init(objectId: objectID, spaceId: spaceID, spaceName: "", typeName: "")
        }
    }
    private struct Envelope: Codable {
        let schema: Int
        let parentObjectID: String
        let spaceID: String
        let references: [Reference]
    }
    static let key = "pinkha.authoring.quickIdeas.v1"
    let metadata: any PinkhaResearchMetadataStore
    let parentObjectID: String
    let spaceID: String
    let authorize: @MainActor @Sendable () throws -> Void

    func list() async throws -> [Reference] {
        try decode(await metadata.read(blockID: parentObjectID, key: Self.key))
    }

    func remember(_ capture: QuickCaptureCreatedBanner) async throws {
        // A shared document must never gain a reference to a capture in another Space.
        guard capture.spaceId == spaceID, !capture.objectId.isEmpty,
              capture.objectId != parentObjectID else { throw PinkhaRevisionError.invalidRevision }
        try await update { references in
            if !references.contains(where: { $0.objectID == capture.objectId }) {
                references.append(.init(objectID: capture.objectId, spaceID: capture.spaceId, createdAt: Date()))
            }
        }
    }

    func remove(objectID: String) async throws {
        try await update { $0.removeAll { $0.objectID == objectID } }
    }

    private func update(_ change: (inout [Reference]) -> Void) async throws {
        try authorize()
        let raw = try await metadata.read(blockID: parentObjectID, key: Self.key)
        let original = try decode(raw)
        var references = original
        change(&references)
        guard original != references else { return }
        guard references.count <= 256 else { throw PinkhaRevisionError.tooManyBookmarks }
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let replacement = String(decoding: try encoder.encode(Envelope(schema: 1,
            parentObjectID: parentObjectID, spaceID: spaceID, references: references)), as: UTF8.self)
        try authorize()
        try await metadata.compareAndSet(blockID: parentObjectID, key: Self.key,
                                         expected: raw, replacement: replacement)
        guard try await metadata.read(blockID: parentObjectID, key: Self.key) == replacement else {
            throw PinkhaRevisionError.restoreUnconfirmed
        }
    }

    private func decode(_ raw: String?) throws -> [Reference] {
        guard let raw else { return [] }
        let data = Data(raw.utf8)
        guard data.count <= 262_144,
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              Set(json.keys) == ["schema", "parentObjectID", "spaceID", "references"],
              json["schema"] as? Int == 1,
              let items = json["references"] as? [[String: Any]],
              items.allSatisfy({ Set($0.keys) == ["objectID", "spaceID", "createdAt"] }),
              let envelope = try? JSONDecoder().decode(Envelope.self, from: data),
              envelope.parentObjectID == parentObjectID, envelope.spaceID == spaceID,
              envelope.references.count <= 256,
              Set(envelope.references.map(\.objectID)).count == envelope.references.count,
              envelope.references.allSatisfy({ !$0.objectID.isEmpty && $0.spaceID == spaceID }) else {
            // Preserve unknown schemas and concurrent writers; do not silently replace the list.
            throw PinkhaRevisionError.unsupportedMetadata
        }
        return envelope.references
    }
}

/// Reuses QuickCaptureCoordinatorView, QuickCaptureService and its recoverable native draft storage.
/// The additional sheet only classifies or links the real object after native publication succeeds.
struct PinkhaQuickIdeaCaptureView: View {
    let parentObjectID: String
    let spaceID: String
    let source: TorahAssociationItem?
    let metadata: any PinkhaResearchMetadataStore
    let authorize: @MainActor @Sendable () throws -> Void
    let openObject: @MainActor (String, String) -> Void
    let createdObjectOwner: @MainActor (String, String) -> EditorDocumentWriteOwner?
    let nativeOwner: EditorDocumentWriteOwner?
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var showNativeCapture = false
    @State private var captureModel: QuickCaptureCoordinatorViewModel?
    @State private var captured: QuickCaptureCreatedBanner?
    @State private var kind: PinkhaIdeaWritingKind = .chiddush
    @State private var useSource = true
    @State private var busy = false
    @State private var message: String?
    @State private var addedToDocument = false
    @State private var pending: [PinkhaPendingIdeas.Reference] = []
    @State private var nativeTitles: [String: String] = [:]

    init(parentObjectID: String, spaceID: String, source: TorahAssociationItem?,
         metadata: any PinkhaResearchMetadataStore,
         authorize: @escaping @MainActor @Sendable () throws -> Void,
         openObject: @escaping @MainActor (String, String) -> Void,
         createdObjectOwner: @escaping @MainActor (String, String) -> EditorDocumentWriteOwner? = { _, _ in nil },
         nativeOwner: EditorDocumentWriteOwner? = nil) {
        self.parentObjectID = parentObjectID; self.spaceID = spaceID; self.source = source
        self.metadata = metadata; self.authorize = authorize; self.openObject = openObject
        self.createdObjectOwner = createdObjectOwner; self.nativeOwner = nativeOwner
    }

    var body: some View {
        NavigationStack {
            Form {
                if let message { Section { Text(message).foregroundStyle(.secondary) } }
                if let captured {
                    Section(title("הרעיון נשמר", "Idea saved")) {
                        Picker(title("סוג", "Type"), selection: $kind) {
                            ForEach(PinkhaIdeaWritingKind.allCases) { kind in Text(kind.title(hebrew: isHebrew)).tag(kind) }
                        }
                        if let source {
                            Toggle(isOn: $useSource) {
                                Text(title("קישור למקור: ", "Link to source: ") + (isHebrew ? source.labelHe : source.labelEn ?? source.canonicalKey))
                            }
                        }
                        Button(title("שמור סיווג", "Save classification")) {
                            run { try await bridge.classify(captured, kind: kind, source: useSource ? source : nil) }
                        }
                        Button(title("פתח במסמך המקורי", "Open original document")) {
                            openObject(captured.objectId, captured.spaceId); dismiss()
                        }
                        Button(title("הוסף למסמך או ללוח הנוכחי", "Add to current document or board")) {
                            run {
                                try await bridge.link(captured, into: parentObjectID, spaceID: spaceID)
                                addedToDocument = true
                                try await pendingStore.remove(objectID: captured.objectId)
                                try await reloadPending()
                            }
                        }
                        .disabled(captured.spaceId != spaceID || addedToDocument)
                        .accessibilityIdentifier("pinkha.capture.linkToDocument")
                        if addedToDocument { Label(title("נוסף קישור למסמך", "Document link added"), systemImage: "checkmark.circle") }
                        Button(title("העבר לארכיון", "Archive")) {
                            run {
                                try await bridge.archive(captured)
                                try await pendingStore.remove(objectID: captured.objectId)
                                self.captured = nil
                                try await reloadPending()
                            }
                        }
                    }
                    .disabled(busy)
                }
                if !pending.isEmpty {
                    Section(title("להמשך עיון", "Ideas to revisit")) {
                        ForEach(pending) { reference in
                            Button {
                                captured = reference.banner; addedToDocument = false
                            } label: {
                                VStack(alignment: .leading, spacing: 4) {
                                    Text(nativeTitles[reference.objectID] ?? title("פתח רעיון שמור", "Open saved idea"))
                                    Text(reference.createdAt, style: .date).font(.caption).foregroundStyle(.secondary)
                                }
                            }
                            .accessibilityIdentifier("pinkha.capture.pending.\(reference.objectID)")
                            .task(id: reference.objectID) {
                                // Resolve titles only for visible rows through the native objects.
                                if let name = try? await bridge.title(objectID: reference.objectID, spaceID: reference.spaceID),
                                   !Task.isCancelled, !name.isEmpty {
                                    nativeTitles[reference.objectID] = name
                                }
                            }
                        }
                    }
                    .disabled(busy)
                }
                Section {
                    Button(title("כתוב רעיון", "Capture an idea")) { openCapture() }
                        .disabled(busy)
                        .accessibilityIdentifier("pinkha.capture.openNative")
                    Text(title("הטיוטה נשמרת בעורך המקורי, ואפשר לחזור אליה גם לאחר סגירה.",
                               "The draft is saved by the original editor and can be resumed after closing."))
                        .font(.caption).foregroundStyle(.secondary)
                }
                if busy { ProgressView() }
            }
            .navigationTitle(title("תיבת רעיונות", "Quick ideas"))
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button(title("סגור", "Close")) { dismiss() } } }
            .task {
                do { try await reloadPending() }
                catch { message = title("לא ניתן לטעון כרגע את רשימת הרעיונות. התוכן נשמר במסמכים המקוריים.",
                                        "The idea list could not load. Its contents remain in the original documents.") }
            }
            .sheet(isPresented: $showNativeCapture, onDismiss: {
                if let captureModel { Task { await captureModel.onDismiss() } }
            }) {
                if let captureModel { QuickCaptureCoordinatorView(model: captureModel) }
            }
        }
    }

    private var bridge: PinkhaQuickIdeaBridge {
        PinkhaQuickIdeaBridge(authorize: authorize, createdObjectOwner: createdObjectOwner, nativeOwner: nativeOwner)
    }
    private var pendingStore: PinkhaPendingIdeas {
        .init(metadata: metadata, parentObjectID: parentObjectID, spaceID: spaceID, authorize: authorize)
    }
    private var isHebrew: Bool { locale.language.languageCode?.identifier == "he" }
    private func title(_ he: String, _ en: String) -> String { isHebrew ? he : en }

    private func openCapture() {
        message = nil
        captureModel = QuickCaptureCoordinatorViewModel { banner in
            captured = banner; addedToDocument = false; showNativeCapture = false
            run {
                try await pendingStore.remember(banner)
                try await reloadPending()
            }
        }
        showNativeCapture = true
    }

    private func reloadPending() async throws {
        pending = try await pendingStore.list()
        let ids = Set(pending.map(\.objectID))
        nativeTitles = nativeTitles.filter { ids.contains($0.key) }
    }

    private func run(_ operation: @escaping @MainActor () async throws -> Void) {
        guard !busy else { return }
        busy = true; message = nil
        Task { @MainActor in
            defer { busy = false }
            do { try await operation() }
            catch is CancellationError { return }
            catch EditorDocumentWriteError.rejected(.unqualifiedDispatch) {
                message = title("הרעיון שמור. פתח את המסמך המקורי כדי לסווג או להעביר לארכיון; ההקשר המאושר של מסמך זה אינו זמין כרגע.",
                                "Your idea is saved. Open its original document to classify or archive it; its authorized editing context is not currently available.")
            }
            catch {
                message = title("הרעיון שמור. לא ניתן לעדכן כרגע את הרשימה, הסיווג או הקישור; אפשר לפתוח אותו ולנסות שוב.",
                                "Your idea is saved. The list, classification or link could not update; open it and try again.")
            }
        }
    }
}
