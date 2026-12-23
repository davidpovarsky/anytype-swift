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
    let startsInNativeCapture: Bool
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var didOpenInitialCapture = false
    // The model travels with the presentation. With a separate Bool, SwiftUI kept a sheet
    // closure that had captured the earlier nil model and showed an empty sheet.
    @State private var nativeCapture: NativeCapture?
    @State private var captureModel: QuickCaptureCoordinatorViewModel?
    @State private var captured: QuickCaptureCreatedBanner?
    @State private var registration: PinkhaQuickIdeaRegistration?
    @State private var showCloseConfirmation = false
    @State private var afterCloseConfirmation: (@MainActor () -> Void)?
    @State private var kind: PinkhaIdeaWritingKind = .chiddush
    @State private var useSource = true
    @State private var busy = false
    @State private var message: String?
    @State private var addedToDocument = false
    @State private var pending: [PinkhaPendingIdeas.Reference] = []
    @State private var didLoadPending = false
    @State private var nativeTitles: [String: String] = [:]

    private struct NativeCapture: Identifiable {
        let id = UUID()
        let model: QuickCaptureCoordinatorViewModel
    }

    init(parentObjectID: String, spaceID: String, source: TorahAssociationItem?,
         metadata: any PinkhaResearchMetadataStore,
         authorize: @escaping @MainActor @Sendable () throws -> Void,
         openObject: @escaping @MainActor (String, String) -> Void,
         createdObjectOwner: @escaping @MainActor (String, String) -> EditorDocumentWriteOwner? = { _, _ in nil },
         nativeOwner: EditorDocumentWriteOwner? = nil, startsInNativeCapture: Bool = false) {
        self.parentObjectID = parentObjectID; self.spaceID = spaceID; self.source = source
        self.metadata = metadata; self.authorize = authorize; self.openObject = openObject
        self.createdObjectOwner = createdObjectOwner; self.nativeOwner = nativeOwner
        self.startsInNativeCapture = startsInNativeCapture
    }

    var body: some View {
        VStack(spacing: 0) {
            PinkhaSheetHeader(title: title("תיבת רעיונות", "Quick ideas"), closeTitle: title("סגור", "Close"),
                              closeIdentifier: "pinkha.capture.close", isCloseDisabled: busy) {
                requestClose()
            } trailing: {
                if busy { CircleLoadingView().frame(width: 24, height: 24) }
            }
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 0) {
                    if let message { PinkhaSheetMessage(text: message) }
                    if let registration, registration.requiresRegistration { registrationStatus(registration) }
                    if let captured { capturedSection(captured) }
                    if !pending.isEmpty { pendingSection }
                    if didLoadPending, pending.isEmpty, captured == nil, message == nil {
                        PinkhaSheetMessage(text: title("אין רעיונות שמורים במסמך", "This document has no saved ideas"))
                    }
                }
                .padding(.horizontal, 20)
                .padding(.bottom, 20)
            }
            .scrollIndicators(.never)
            StandardButton(title("כתוב רעיון", "Capture an idea"), style: .primaryLarge) { openCapture() }
                .disabled(busy || requiresRegistration)
                .accessibilityIdentifier("pinkha.capture.openNative")
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
        }
        .background(Color.Background.secondary)
        // The panel is dismissed only after the alert is gone: dismissing both at once drops one of them.
        .anytypeSheet(isPresented: $showCloseConfirmation, onDismiss: {
            let action = afterCloseConfirmation
            afterCloseConfirmation = nil
            action?()
        }) { closeAlert }
        .task {
            if startsInNativeCapture, !didOpenInitialCapture {
                didOpenInitialCapture = true
                openCapture()
            }
            do { try await reloadPending() }
            catch { message = title("לא ניתן לטעון כרגע את רשימת הרעיונות. התוכן נשמר במסמכים המקוריים.",
                                    "The idea list could not load. Its contents remain in the original documents.") }
        }
        .sheet(item: $nativeCapture, onDismiss: {
            if let captureModel { Task { await captureModel.onDismiss() } }
        }) {
            QuickCaptureCoordinatorView(model: $0.model)
        }
        .interactiveDismissDisabled(busy || requiresRegistration)
    }

    private var closeAlert: some View {
        BottomAlertView(
            title: title("לסגור כעת?", "Close now?"),
            message: title("הרעיון שמור במסמך המקורי, אך ההוספה לרשימת הרעיונות עדיין לא אושרה. אפשר לנסות שוב או לפתוח אותו לפני הסגירה.",
                           "Your idea is saved in its original document, but adding it to the ideas list has not been confirmed. You can retry or open it before closing.")
        ) {
            if let captured {
                BottomAlertButton(text: title("פתח במסמך המקורי", "Open original document"), style: .primary) {
                    afterCloseConfirmation = { openObject(captured.objectId, captured.spaceId); dismiss() }
                    showCloseConfirmation = false
                }
            }
            BottomAlertButton(text: title("סגור עכשיו", "Close now"), style: .warning) {
                afterCloseConfirmation = { dismiss() }
                showCloseConfirmation = false
            }
            BottomAlertButton(text: title("ביטול", "Cancel"), style: .secondary) {
                showCloseConfirmation = false
            }
        }
    }

    @ViewBuilder
    private func registrationStatus(_ registration: PinkhaQuickIdeaRegistration) -> some View {
        if registration.state == .needsRetry {
            PinkhaSheetMessage(text: title("הרעיון שמור במסמך המקורי. ההוספה לרשימת הרעיונות עדיין לא אושרה.",
                                           "Your idea is saved in its original document. Adding it to the ideas list has not been confirmed."))
            StandardButton(title("נסה להוסיף לרשימה שוב", "Retry adding to list"), style: .secondaryMedium) {
                registerPublishedIdea(registration)
            }
            .disabled(busy)
            .accessibilityIdentifier("pinkha.capture.retryRegistration")
        } else {
            PinkhaSheetProgressRow(text: title("מוסיף את הרעיון השמור לרשימה…", "Adding the saved idea to the list…"))
        }
    }

    @ViewBuilder
    private func capturedSection(_ captured: QuickCaptureCreatedBanner) -> some View {
        SectionHeaderView(title: title("הרעיון נשמר", "Idea saved"))
        VStack(alignment: .leading, spacing: 0) {
            PinkhaSheetMenuRow(title: title("סוג", "Type"), value: kind.title(hebrew: isHebrew)) {
                Picker(title("סוג", "Type"), selection: $kind) {
                    ForEach(PinkhaIdeaWritingKind.allCases) { kind in Text(kind.title(hebrew: isHebrew)).tag(kind) }
                }
                .pickerStyle(.inline)
                .labelsHidden()
            }
            if let source {
                Toggle(isOn: $useSource) {
                    AnytypeText(title("קישור למקור: ", "Link to source: ")
                                + (isHebrew ? source.labelHe : source.labelEn ?? source.canonicalKey),
                                style: .uxBodyRegular)
                        .foregroundStyle(Color.Text.primary)
                }
                .toggleStyle(SwitchToggleStyle(tint: .Control.accent50))
                .frame(minHeight: 52)
                .newDivider()
            }
            StandardButton(title("שמור סיווג", "Save classification"), style: .secondaryMedium) {
                run { try await bridge.classify(captured, kind: kind, source: useSource ? source : nil) }
            }
            .padding(.vertical, 12)
            SettingsSectionItemView(name: title("פתח במסמך המקורי", "Open original document"),
                                    imageAsset: .X24.open) {
                openObject(captured.objectId, captured.spaceId); dismiss()
            }
            SettingsSectionItemView(name: addedToDocument
                                        ? title("נוסף קישור למסמך", "Document link added")
                                        : title("הוסף למסמך או ללוח הנוכחי", "Add to current document or board"),
                                    imageAsset: addedToDocument ? .X24.tick : .X24.linkToExistingObject,
                                    decoration: nil) {
                run {
                    try await bridge.link(captured, into: parentObjectID, spaceID: spaceID)
                    addedToDocument = true
                    // Acknowledged original document link now retains this identity.
                    registration = nil
                    try await pendingStore.remove(objectID: captured.objectId)
                    try await reloadPending()
                }
            }
            .disabled(captured.spaceId != spaceID || addedToDocument)
            .accessibilityIdentifier("pinkha.capture.linkToDocument")
            SettingsSectionItemView(name: title("העבר לארכיון", "Archive"),
                                    imageAsset: .X24.bin, decoration: nil) {
                run {
                    try await bridge.archive(captured)
                    // The user explicitly archived the published object.
                    registration = nil
                    try await pendingStore.remove(objectID: captured.objectId)
                    self.captured = nil
                    try await reloadPending()
                }
            }
        }
        .disabled(busy)
    }

    @ViewBuilder
    private var pendingSection: some View {
        SectionHeaderView(title: title("להמשך עיון", "Ideas to revisit"))
        ForEach(pending) { reference in
            Button {
                guard !busy, !requiresRegistration else { return }
                captured = reference.banner; addedToDocument = false; registration = nil
            } label: {
                VStack(alignment: .leading, spacing: 0) {
                    AnytypeText(nativeTitles[reference.objectID] ?? title("פתח רעיון שמור", "Open saved idea"),
                                style: .uxTitle2Medium)
                        .foregroundStyle(Color.Text.primary)
                    AnytypeText(reference.createdAt.formatted(
                        Date.FormatStyle(date: .abbreviated, time: .omitted).locale(locale)), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
                .lineLimit(1)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.vertical, 9)
                .newDivider()
                .fixTappableArea()
            }
            .buttonStyle(.plain)
            .disabled(busy || requiresRegistration)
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

    private var bridge: PinkhaQuickIdeaBridge {
        PinkhaQuickIdeaBridge(authorize: authorize, createdObjectOwner: createdObjectOwner, nativeOwner: nativeOwner)
    }
    private var pendingStore: PinkhaPendingIdeas {
        .init(metadata: metadata, parentObjectID: parentObjectID, spaceID: spaceID, authorize: authorize)
    }
    private var requiresRegistration: Bool { registration?.requiresRegistration == true }
    private var isHebrew: Bool { locale.language.languageCode?.identifier == "he" }
    private func title(_ he: String, _ en: String) -> String { isHebrew ? he : en }

    private func openCapture() {
        guard !busy, !requiresRegistration else { return }
        message = nil
        let model = QuickCaptureCoordinatorViewModel(preferredSpaceID: spaceID) { banner in
            addedToDocument = false; nativeCapture = nil
            guard banner.spaceId.utf8.elementsEqual(spaceID.utf8) else {
                captured = nil
                message = title("הרעיון נשמר במרחב שנבחר בלכידה.", "The idea was saved in the Space selected in Quick Capture.")
                return
            }
            captured = banner
            let registration = PinkhaQuickIdeaRegistration(objectID: banner.objectId, spaceID: banner.spaceId)
            self.registration = registration
            registerPublishedIdea(registration)
        }
        captureModel = model
        nativeCapture = NativeCapture(model: model)
    }

    private func requestClose() {
        guard !busy else { return }
        if requiresRegistration { showCloseConfirmation = true }
        else { dismiss() }
    }

    private func registerPublishedIdea(_ registration: PinkhaQuickIdeaRegistration) {
        guard !busy else { return }
        busy = true; message = nil
        let store = pendingStore
        Task { @MainActor in
            defer { busy = false }
            let acknowledged = await registration.register { objectID, spaceID in
                // This DTO carries only the original published identities into the
                // existing list store. No publication or draft operation is retried.
                try await store.remember(.init(objectId: objectID, spaceId: spaceID,
                                               spaceName: "", typeName: ""))
            }
            guard acknowledged else { return }
            do { try await reloadPending() }
            catch {
                message = title("הרעיון נוסף לרשימה, אך לא ניתן לרענן אותה כרגע. אפשר לפתוח את המסמך המקורי או להמשיך לכתוב.",
                                "Your idea was added to the list, but the list could not refresh. You can open the original document or capture another idea.")
            }
        }
    }

    private func reloadPending() async throws {
        pending = try await pendingStore.list()
        didLoadPending = true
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
