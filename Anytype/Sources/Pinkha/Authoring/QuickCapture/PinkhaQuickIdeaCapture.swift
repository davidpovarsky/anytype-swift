import SwiftUI
import Services
import PinkhaKit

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

    init(authorize: @escaping @MainActor @Sendable () throws -> Void) { self.authorize = authorize }

    func classify(_ capture: QuickCaptureCreatedBanner, kind: PinkhaIdeaWritingKind,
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
        try authorize()
        try await objects.setArchive(objectIds: [capture.objectId], true)
    }
}

/// Reuses QuickCaptureCoordinatorView, QuickCaptureService and its recoverable native draft storage.
/// The additional sheet only classifies or links the real object after native publication succeeds.
struct PinkhaQuickIdeaCaptureView: View {
    let parentObjectID: String
    let spaceID: String
    let source: TorahAssociationItem?
    let authorize: @MainActor @Sendable () throws -> Void
    let openObject: @MainActor (String, String) -> Void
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
                            run { try await bridge.link(captured, into: parentObjectID, spaceID: spaceID); addedToDocument = true }
                        }
                        .disabled(captured.spaceId != spaceID || addedToDocument)
                        .accessibilityIdentifier("pinkha.capture.linkToDocument")
                        if addedToDocument { Label(title("נוסף קישור למסמך", "Document link added"), systemImage: "checkmark.circle") }
                        Button(title("העבר לארכיון", "Archive")) {
                            run { try await bridge.archive(captured); self.captured = nil }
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
            .sheet(isPresented: $showNativeCapture, onDismiss: {
                if let captureModel { Task { await captureModel.onDismiss() } }
            }) {
                if let captureModel { QuickCaptureCoordinatorView(model: captureModel) }
            }
        }
    }

    private var bridge: PinkhaQuickIdeaBridge { PinkhaQuickIdeaBridge(authorize: authorize) }
    private var isHebrew: Bool { locale.language.languageCode?.identifier == "he" }
    private func title(_ he: String, _ en: String) -> String { isHebrew ? he : en }

    private func openCapture() {
        message = nil
        captureModel = QuickCaptureCoordinatorViewModel { banner in
            captured = banner; addedToDocument = false; showNativeCapture = false
        }
        showNativeCapture = true
    }

    private func run(_ operation: @escaping @MainActor () async throws -> Void) {
        guard !busy else { return }
        busy = true; message = nil
        Task { @MainActor in
            defer { busy = false }
            do { try await operation() }
            catch is CancellationError { return }
            catch {
                message = title("הרעיון שמור. לא ניתן להשלים את הסיווג או הקישור כרגע; אפשר לפתוח אותו ולנסות שוב.",
                                "Your idea is saved. Classification or linking could not finish; open it and try again.")
            }
        }
    }
}
