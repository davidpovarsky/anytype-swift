#if canImport(UIKit) && canImport(SwiftUI)
import Foundation
import Combine
import SwiftUI
import UIKit
import PinkhaKit
import PinkhaAnyHost
import PinkhaHanlinUI
import PinkhaTorahPresentation
import TorahInspectorCore
import TorahInspectorUI
import Loc
import DesignKit
import Assets

public struct AnyNativeDocumentView: View {
    @Bindable private var presentation: AnyDocumentPresentation
    @State private var hanlin: AnyNativeTorahHanlinEmbedding
    @State private var documentChildReserved = false
    @State private var history: AnyNativeHistoryPresentation?
    @State private var attachments: AnyNativeAttachmentsPresentation?
    @State private var showsAttachments = false
    @State private var inspectorPresented = false
    @State private var inspectorVisit: UUID?
    @State private var inspectorAction: (visit: UUID, owner: UUID, action: AnyNativeDocumentInspector.Action)?
    private let onOpenLibrary: (() -> Void)?

    public init(presentation: AnyDocumentPresentation, onOpenLibrary: (() -> Void)? = nil) {
        self.presentation = presentation
        self.onOpenLibrary = onOpenLibrary
        _hanlin = State(initialValue: AnyNativeTorahHanlinEmbedding(document: presentation))
    }

    public var body: some View {
        VStack(spacing: 0) {
            if (presentation.isLoading && presentation.read == nil) || presentation.structuralChecking { AnyNativeLoading() }
            if presentation.structuralDiscoveryBlocked && !presentation.structuralChecking && presentation.structuralEditor == nil {
                StandardButton(AnyNativeDocumentCopy.text("Check document"), style: .secondarySmall) {
                    Task { await presentation.retryObservation() }
                }
                    .padding(.vertical, 8)
                    .accessibilityIdentifier("any-structural-retry-discovery")
            }
            if presentation.blocksLegacyStructuralAccess && presentation.hasLegacyDraftsForReview {
                StandardButton(AnyNativeDocumentCopy.text("Review earlier local text"), style: .secondarySmall) {
                    guard canPresentRetainedDraftReview else { return }
                    documentChildReserved = true; presentation.showsDraftReview = true
                }.padding(.vertical, 8).disabled(!canPresentRetainedDraftReview)
                    .accessibilityIdentifier("any-structural-retained-legacy-drafts")
            }
            if presentation.read != nil || presentation.canMountStructuralSurface {
                AnyNativeEditor(presentation: presentation, revision: presentation.contentRevision)
                    .overlay {
                        if presentation.orderedBlocks.isEmpty && !presentation.blocksLegacyStructuralAccess {
                            AnyNativeEmptyState(AnyNativeDocumentCopy.text("Empty document")) {
                                StandardButton(AnyNativeDocumentCopy.text("Add paragraph"), style: .secondarySmall) {
                                    presentation.recordEditorDiagnostic(.emptyButtonTapped)
                                    Task { await presentation.addParagraph() }
                                }.disabled(!presentation.canMutate)
                                    .accessibilityIdentifier("any-native-add-paragraph")
                            }
                        }
                    }
            }
            if !presentation.blocksLegacyStructuralAccess {
                writeStatus.accessibilityIdentifier("any-native-save-status")
                    .accessibilityValue(Text(presentation.writeStatusAccessibilityValue))
            }
        }
        .background(Color.Background.primary)
        .anyNativeScreenTitle(presentation.title.isEmpty ? AnyNativeDocumentCopy.text("Untitled") : presentation.title)
        .onChange(of: ObjectIdentifier(presentation)) { _, _ in
            clearDocumentInspector()
            hanlin.invalidate()
            hanlin = AnyNativeTorahHanlinEmbedding(document: presentation)
        }
        .toolbar {
            ToolbarItemGroup(placement: .topBarTrailing) {
                Button {
                    guard reserveDocumentChild() else { return }
                    presentation.torah.presentSearch(scope: .document)
                    releaseDocumentChildIfAbsent()
                } label: {
                    AnyNativeBarIcon(.CustomIcons.library)
                }.accessibilityLabel(Loc.Pinkha.Torah.sources)
                    .accessibilityIdentifier("any-native-document-sources")
                    .disabled(!canPresentDocumentChild)
                Button {
                    guard reserveDocumentChild() else { return }
                    presentation.showsProperties = true
                } label: { AnyNativeBarIcon(.X24.properties) }
                    .accessibilityLabel(AnyNativeDocumentCopy.text("Properties"))
                    .accessibilityIdentifier("any-native-document-properties")
                    .disabled(!canPresentDocumentChild)
                Menu {
                    Button(AnyNativeDocumentCopy.text("Navigate document"), systemImage: "sidebar.trailing") {
                        openDocumentInspector()
                    }
                    .accessibilityIdentifier("any-native-document-inspector.open")
                    .disabled(!canOpenDocumentInspector)
                    if presentation.canMountStructuralSurface {
                        Button(AnyNativeDocumentCopy.text("Enable editing")) {
                            Task { await presentation.beginStructuralActivation() }
                        }.disabled(!presentation.canBeginStructuralActivation)
                            .accessibilityIdentifier("any-structural-open-activation")
                    }
                    Button(PinkhaMiniAppsHostStrings.title, systemImage: PinkhaMiniAppsHostStrings.symbol) {
                        guard canPresentDocumentChild else { return }
                        presentation.presentMiniApps()
                    }.accessibilityIdentifier("any-native-miniapps")
                        .disabled(!presentation.canMutate || presentation.hasPendingEdits || !canPresentDocumentChild)
                    Button(AnyNativeDocumentCopy.text("Review results from \(PinkhaName.addOns.text)"), systemImage: "tray.and.arrow.down") {
                        guard canPresentDocumentChild else { return }
                        presentation.consumeMiniAppsResults(reviewDeferred: true)
                    }.accessibilityIdentifier("any-native-miniapps-results")
                        .disabled(!presentation.isMounted || presentation.hasPendingEdits || !canPresentDocumentChild)
                    Button(AnyNativeDocumentCopy.text("Attachments"), systemImage: "paperclip") {
                        openAttachments()
                    }.accessibilityIdentifier("any-native-attachments")
                        .disabled(!presentation.isMounted || presentation.read == nil || !canPresentDocumentChild)
                    Button(AnyNativeDocumentCopy.text("Version history"),
                           systemImage: "clock.arrow.circlepath") {
                        guard presentation.isMounted, presentation.read != nil,
                              !presentation.hasPendingEdits, reserveDocumentChild() else { return }
                        do { history = try AnyNativeHistoryPresentation(document: presentation) }
                        catch {
                            presentation.message = AnyUIErrorText.describe(error)
                            releaseDocumentChildIfAbsent()
                        }
                    }
                        .accessibilityIdentifier("any-native-document-history")
                        .disabled(!presentation.isMounted || presentation.read == nil ||
                                  presentation.hasPendingEdits || !canPresentDocumentChild)
                    Button(AnyNativeDocumentCopy.text("Transfer source associations"),
                           systemImage: "arrow.up.arrow.down") {
                        guard reserveDocumentChild() else { return }
                        presentation.showsArchiveTransfer = true
                    }
                        .accessibilityIdentifier("any-native-canonical-transfer")
                        .disabled(!canPresentDocumentChild)
                    Button(AnyNativeDocumentCopy.text("Add paragraph"), systemImage: "plus") {
                        presentation.recordEditorDiagnostic(.menuButtonTapped)
                        Task { await presentation.addParagraph() }
                    }.disabled(!presentation.canMutate)
                    AnyNativeBlockCreationMenu(presentation: presentation)
                    Button(AnyNativeDocumentCopy.text("Right to left")) {
                        Task { await presentation.setWritingStyle(direction: .rightToLeft, alignment: .natural) }
                    }.disabled(presentation.selectedBlockIDs.isEmpty || !presentation.canMutate)
                        .accessibilityIdentifier("any-native-writing-direction-rtl")
                        .accessibilityAddTraits(isSavedDirection(.rightToLeft) ? .isSelected : [])
                    Button(AnyNativeDocumentCopy.text("Left to right")) {
                        Task { await presentation.setWritingStyle(direction: .leftToRight, alignment: .natural) }
                    }.disabled(presentation.selectedBlockIDs.isEmpty || !presentation.canMutate)
                        .accessibilityIdentifier("any-native-writing-direction-ltr")
                        .accessibilityAddTraits(isSavedDirection(.leftToRight) ? .isSelected : [])
                    Menu(AnyNativeDocumentCopy.text("Text alignment")) {
                        // A native menu Picker carries its selected state into
                        // UIKit's submenu. Its value is the acknowledged native
                        // snapshot; submitting an action never changes it locally.
                        Picker(AnyNativeDocumentCopy.text("Text alignment"),
                               selection: Binding<AnyTextAlignment?>(
                                get: { savedAlignment },
                                set: { value in
                                    guard let value else { return }
                                    Task { await presentation.setWritingStyle(alignment: value) }
                                })) {
                            if savedAlignment == nil {
                                Text(AnyNativeDocumentCopy.text("Mixed alignment"))
                                    .tag(Optional<AnyTextAlignment>.none)
                            }
                            Text(AnyNativeDocumentCopy.text("Natural"))
                                .tag(AnyTextAlignment.natural as AnyTextAlignment?)
                                .accessibilityIdentifier("any-native-text-alignment-natural")
                            Text(AnyNativeDocumentCopy.text("Left"))
                                .tag(AnyTextAlignment.left as AnyTextAlignment?)
                                .accessibilityIdentifier("any-native-text-alignment-left")
                            Text(AnyNativeDocumentCopy.text("Center"))
                                .tag(AnyTextAlignment.center as AnyTextAlignment?)
                                .accessibilityIdentifier("any-native-text-alignment-center")
                            Text(AnyNativeDocumentCopy.text("Right"))
                                .tag(AnyTextAlignment.right as AnyTextAlignment?)
                                .accessibilityIdentifier("any-native-text-alignment-right")
                            Text(AnyNativeDocumentCopy.text("Justified"))
                                .tag(AnyTextAlignment.justified as AnyTextAlignment?)
                                .accessibilityIdentifier("any-native-text-alignment-justified")
                        }.pickerStyle(.inline)
                    }.disabled(presentation.selectedBlockIDs.isEmpty || !presentation.canMutate)
                        .accessibilityIdentifier("any-native-text-alignment")
                    Button(AnyNativeDocumentCopy.text("Undo last saved edit"), systemImage: "arrow.uturn.backward") {
                        Task { await presentation.undoLastNativeEdit() }
                    }.disabled(presentation.hasPendingEdits || !presentation.canMutate)
                    Button(AnyNativeDocumentCopy.text("Refresh"), systemImage: "arrow.clockwise") {
                        Task { await presentation.retryObservation() }
                    }
                } label: { AnyNativeBarIcon(.X24.more) }
                    .accessibilityLabel(AnyNativeDocumentCopy.text("Document actions"))
                    .accessibilityIdentifier("any-native-document-options")
                    .accessibilityValue(Text(savedWritingStyleDescription))
                Button {
                    guard canPresentDocumentChild else { return }
                    presentation.presentHanlin()
                } label: { AnyNativeBarIcon(.X24.chat) }
                    .accessibilityLabel(PinkhaHanlinStrings.title)
                    .accessibilityIdentifier("any-native-hanlin")
                    .disabled(!presentation.isMounted || presentation.read == nil || presentation.hasPendingEdits || !canPresentDocumentChild)
            }
        }
        .inspector(isPresented: $inspectorPresented) {
            if let visit = inspectorVisit, presentation.isMounted {
                AnyNativeDocumentInspector(presentation: presentation,
                    showDocumentTools: !presentation.blocksLegacyStructuralAccess,
                    showsLibrary: onOpenLibrary != nil,
                    select: { selectInspectorAction($0, visit: visit) },
                    close: { inspectorPresented = false },
                    isCurrent: { inspectorPresented && inspectorVisit == visit })
                    .background {
                        AnyNativeInspectorDismissal { documentInspectorDidDismiss(visit) }
                            .id(visit)
                            .allowsHitTesting(false)
                            .accessibilityHidden(true)
                    }
                    .inspectorColumnWidth(min: 280, ideal: 340, max: 460)
                    .presentationDetents([.large])
            }
        }
        .modifier(AnyTorahInspectorLayer(session: presentation.torah, host: .editor, ai: hanlin.capability,
            onInspectorDismissed: { [ownerID = presentation.mountedOwnerID, aiOwner = hanlin] in
                aiOwner.containingSurfaceDidDismiss()
                releaseDocumentChildIfAbsent()
                presentation.ownedPresentationDidDismiss(.editorInspector, ownerID: ownerID)
            }, onSearchDismissed: { [ownerID = presentation.mountedOwnerID] in
                releaseDocumentChildIfAbsent()
                presentation.ownedPresentationDidDismiss(.editorSearch, ownerID: ownerID)
            }))
        .sheet(isPresented: $presentation.showsArchiveTransfer,
               onDismiss: { releaseDocumentChildIfAbsent() }) {
            AnyNativeArchiveTransferView(document: presentation)
        }
        .sheet(isPresented: $showsAttachments, onDismiss: closeAttachments) {
            if let attachments { AnyNativeAttachmentsView(model: attachments) }
        }
        .sheet(item: $history, onDismiss: { releaseDocumentChildIfAbsent() }) { owner in
            AnyNativeHistoryView(presentation: owner)
        }
        .sheet(isPresented: $presentation.showsDraftReview,
               onDismiss: { releaseDocumentChildIfAbsent() }) { draftReview }
        .sheet(isPresented: $presentation.showsProperties,
               onDismiss: { [ownerID = presentation.mountedOwnerID] in
                   releaseDocumentChildIfAbsent()
                   presentation.ownedPresentationDidDismiss(.properties, ownerID: ownerID)
               }) {
            AnyNativePropertiesView(presentation: presentation)
        }
        .alert(AnyNativeDocumentCopy.text("Message"),
               isPresented: Binding(get: { presentation.message != nil },
                                    set: { if !$0 { presentation.message = nil } })) {
            Button(AnyNativeDocumentCopy.text("OK"), role: .cancel) {
                presentation.message = nil
            }
        } message: { Text(presentation.message ?? "") }
        .task { await presentation.load() }
        .onAppear {
            presentation.recordEditorDiagnostic(.documentAppeared)
            presentation.consumeMiniAppsResults()
        }
        .onChange(of: presentation.isMounted) { _, mounted in
            if mounted { presentation.consumeMiniAppsResults() }
            else { clearDocumentInspector() }
        }
        .onChange(of: presentation.contentRevision) { _, _ in
            presentation.consumeMiniAppsResults()
        }
        .onChange(of: presentation.canMutate) { _, _ in
            presentation.recordEditorDiagnostic(.documentReadinessChanged)
            presentation.consumeMiniAppsResults()
        }
        .onReceive(NotificationCenter.default.publisher(for: UIApplication.didBecomeActiveNotification)) { _ in
            presentation.recordEditorDiagnostic(.documentSceneChanged)
            presentation.didBecomeActive()
            presentation.consumeMiniAppsResults()
        }
        .onReceive(NotificationCenter.default.publisher(for: UIApplication.willResignActiveNotification)) { _ in
            presentation.recordEditorDiagnostic(.documentSceneChanged)
        }
        // Block-source buttons can open the retained Inspector directly. Keep
        // its ownership until onDismiss, including the closing animation.
        .onChange(of: presentation.torah.selection?.id) { _, value in
            if value != nil { yieldDocumentInspectorToTorah(); documentChildReserved = true }
        }
        .onChange(of: presentation.torah.isSearchPresented) { _, value in
            if value { yieldDocumentInspectorToTorah(); documentChildReserved = true }
        }
        .onChange(of: presentation.torah.isInspectorPending) { _, pending in
            if pending { yieldDocumentInspectorToTorah(); documentChildReserved = true }
            else { releaseDocumentChildIfAbsent() }
        }
        .background { presentation.torahNavigation.documentWitness }
        .environment(\.anyNativeTorahInspectorNavigation, presentation.torahNavigation)
        .disabled(presentation.isNavigating)
        // The UIKit controller/dismantle hook owns actual removal. Owned
        // property/inspector sheets may cover this view without retiring it.
    }

    /// Accessibility reports the last native snapshot, never a submitted menu
    /// value. Pending writes retain the previous value; failures use the normal
    /// visible error path. Mixed or unavailable selections have no selected trait.
    private var selectedNativeBlocks: [AnyEditorBlock] {
        let ids = Set(presentation.selectedBlockIDs)
        guard !ids.isEmpty, let snapshot = presentation.read?.snapshot,
              ids.isSubset(of: Set(snapshot.depthFirstIDs)) else { return [] }
        let blocks = snapshot.blocks.filter { ids.contains($0.id) }
        return blocks.count == ids.count ? blocks : []
    }

    private func isSavedDirection(_ value: AnyWritingDirection) -> Bool {
        let blocks = selectedNativeBlocks
        return !blocks.isEmpty && blocks.allSatisfy { ($0.direction ?? .natural) == value }
    }

    private var savedAlignment: AnyTextAlignment? {
        let blocks = selectedNativeBlocks
        guard let first = blocks.first else { return nil }
        let value = first.alignment ?? .natural
        return blocks.allSatisfy { ($0.alignment ?? .natural) == value } ? value : nil
    }

    private var savedWritingStyleDescription: String {
        let blocks = selectedNativeBlocks
        guard let first = blocks.first else {
            return AnyNativeDocumentCopy.text("No block selected")
        }
        let direction = first.direction ?? .natural, alignment = first.alignment ?? .natural
        guard blocks.allSatisfy({ ($0.direction ?? .natural) == direction &&
                                 ($0.alignment ?? .natural) == alignment }) else {
            return AnyNativeDocumentCopy.text("Selected blocks have mixed saved styles")
        }
        let directionTitle: String
        switch direction {
        case .natural: directionTitle = AnyNativeDocumentCopy.text("Automatic direction")
        case .leftToRight: directionTitle = AnyNativeDocumentCopy.text("Left to right")
        case .rightToLeft: directionTitle = AnyNativeDocumentCopy.text("Right to left")
        }
        let alignmentTitle: String
        switch alignment {
        case .natural: alignmentTitle = AnyNativeDocumentCopy.text("Natural")
        case .left: alignmentTitle = AnyNativeDocumentCopy.text("Left")
        case .center: alignmentTitle = AnyNativeDocumentCopy.text("Center")
        case .right: alignmentTitle = AnyNativeDocumentCopy.text("Right")
        case .justified: alignmentTitle = AnyNativeDocumentCopy.text("Justified")
        }
        return AnyNativeDocumentCopy.text("Saved style: \(directionTitle), alignment \(alignmentTitle)")
    }

    private var canPresentDocumentChild: Bool {
        !presentation.blocksLegacyStructuralAccess && canPresentOwnedChild
    }

    private var canPresentRetainedDraftReview: Bool {
        presentation.isMounted && presentation.blocksLegacyStructuralAccess &&
            !presentation.structuralChecking && presentation.structuralEditor?.busy != true &&
            presentation.structuralEditor?.isComposing != true && canPresentOwnedChild
    }

    private var canPresentOwnedChild: Bool {
        AnyNativeDocumentNavigation.canBeginOwnedPresentation(
            isReserved: documentChildReserved,
            hasInspector: presentation.torah.selection != nil || presentation.torah.isInspectorPending,
            hasSearch: presentation.torah.isSearchPresented,
            hasNativeChild: inspectorVisit != nil || presentation.showsProperties ||
                presentation.showsArchiveTransfer || presentation.showsDraftReview || history != nil || showsAttachments,
            isNavigating: presentation.isNavigating)
    }

    private var canOpenDocumentInspector: Bool {
        guard presentation.isMounted, canPresentOwnedChild else { return false }
        if presentation.blocksLegacyStructuralAccess {
            return presentation.structuralEditor?.read != nil
        }
        return presentation.read != nil
    }

    private func openDocumentInspector() {
        guard canOpenDocumentInspector else { return }
        inspectorVisit = UUID()
        inspectorPresented = true
    }

    private func selectInspectorAction(_ action: AnyNativeDocumentInspector.Action, visit: UUID) {
        guard inspectorPresented, inspectorVisit == visit, inspectorAction == nil, presentation.isMounted else { return }
        inspectorAction = (visit, presentation.mountedOwnerID, action)
        inspectorPresented = false
    }

    private func clearDocumentInspector() {
        inspectorPresented = false
        inspectorVisit = nil
        inspectorAction = nil
    }

    private func yieldDocumentInspectorToTorah() {
        inspectorAction = nil
        inspectorPresented = false
    }

    private func documentInspectorDidDismiss(_ visit: UUID) {
        // During size-class adaptation the old child can disappear while
        // SwiftUI keeps the inspector open in a new presentation.
        guard inspectorVisit == visit, !inspectorPresented else { return }
        let request = inspectorAction
        clearDocumentInspector()
        guard let request, request.visit == visit,
              request.owner == presentation.mountedOwnerID,
              presentation.isMounted, canPresentOwnedChild else { return }
        switch request.action {
        case .library:
            onOpenLibrary?()
        case .reveal(let row):
            revealInspectorBlock(row)
        case .structuralBlock(let scope, let blockID):
            guard !Task.isCancelled, (try? presentation.requireMounted(scope.owner)) != nil,
                  presentation.structuralSourceScope == scope,
                  let read = presentation.structuralEditor?.read,
                  read.epochCID.utf8.elementsEqual(scope.epochCID.utf8),
                  let block = read.block(blockID),
                  let surface = presentation.surface, surface.isForegroundMounted else {
                presentation.message = AnyUIErrorText.describeStructural(AnyStructuralEditorError.staleInput)
                return
            }
            surface.reveal(blockID: block.id, selection: nil)
        case .backlink(let row):
            openInspectorBacklink(row)
        case .files:
            openAttachments()
        case .sources:
            guard reserveDocumentChild() else { return }
            presentation.torah.presentSearch(scope: .document)
            releaseDocumentChildIfAbsent()
        case .related:
            guard reserveDocumentChild() else { return }
            presentation.showsProperties = true
        }
    }

    private func openInspectorBacklink(_ row: AnyNativeInspectorBacklink) {
        if let target = row.structuralTarget {
            guard presentation.blocksLegacyStructuralAccess, let structural = presentation.structuralEditor,
                  structural.id == target.editorID, structural.active, let read = structural.read,
                  read.epochCID == target.epochCID, read.projectionSHA256 == target.projectionSHA256,
                  target.blockID.map({ read.block($0) != nil }) ?? true else {
                presentation.message = AnyUIErrorText.describeStructural(AnyStructuralEditorError.staleInput)
                return
            }
        } else if presentation.blocksLegacyStructuralAccess {
            return
        }

        if row.sourceObjectID == presentation.objectID {
            guard let blockID = row.sourceBlockID, let surface = presentation.surface,
                  surface.isForegroundMounted else { return }
            let present = presentation.blocksLegacyStructuralAccess
                ? presentation.structuralEditor?.read?.block(blockID) != nil
                : presentation.orderedBlocks.contains(where: { $0.id == blockID })
            guard present else {
                presentation.message = AnyNativeDocumentCopy.text("The linking section is unavailable.")
                return
            }
            surface.reveal(blockID: blockID, selection: nil)
        } else {
            presentation.requestOpenObject(row.sourceObjectID, blockID: row.sourceBlockID)
        }
    }

    private func revealInspectorBlock(_ row: AnyNativeDocumentInspector.Block) {
        guard let surface = presentation.surface, surface.isForegroundMounted else { return }
        let stillPresent: Bool
        if presentation.blocksLegacyStructuralAccess {
            stillPresent = presentation.structuralEditor?.read?.blocks.contains {
                $0.id == row.id && $0.type == row.type
            } == true
        } else {
            stillPresent = presentation.orderedBlocks.contains { $0.id == row.id && $0.type == row.type }
        }
        guard stillPresent else {
            presentation.message = AnyNativeDocumentCopy.text("This section is no longer available.")
            return
        }
        surface.reveal(blockID: row.id, selection: nil)
    }

    private func openAttachments() {
        guard reserveDocumentChild() else { return }
        do {
            attachments = try AnyNativeAttachmentsPresentation(document: presentation)
            showsAttachments = true
        } catch {
            presentation.message = AnyUIErrorText.describe(error)
            releaseDocumentChildIfAbsent()
        }
    }

    private func reserveDocumentChild() -> Bool {
        guard canPresentDocumentChild else { return false }
        documentChildReserved = true
        return true
    }

    private func releaseDocumentChildIfAbsent() {
        guard presentation.torah.selection == nil, !presentation.torah.isSearchPresented,
              !presentation.torah.isInspectorPending,
              !presentation.showsProperties, !presentation.showsArchiveTransfer,
              !presentation.showsDraftReview, history == nil, !showsAttachments else { return }
        documentChildReserved = false
    }

    private func closeAttachments() {
        let owner = attachments
        let input = owner?.pendingMiniAppsInput
        attachments = nil
        releaseDocumentChildIfAbsent()
        Task {
            await owner?.close()
            guard let input, presentation.isMounted else { return }
            AnyNativeMiniAppsCoordinator.shared.present(presentation, additionalInputs: [input])
        }
    }

    private var draftReview: some View {
        NavigationStack {
            AnyNativePlainList {
                AnyNativeNote(presentation.blocksLegacyStructuralAccess
                     ? AnyNativeDocumentCopy.text("Earlier local text is retained for copying. It cannot be automatically applied to the current document.")
                     : AnyUIErrorText.recoveredDrafts)
                ForEach(presentation.recoveredDrafts, id: \.blockID) { draft in
                    AnyNativeSection(AnyNativeDocumentCopy.text("Local edit")) {
                        draftText(draft.inlineMarkdown)
                        if !presentation.blocksLegacyStructuralAccess,
                           let current = presentation.read?.snapshot.blocks.first(where: { $0.id == draft.blockID }),
                           presentation.read?.snapshot.depthFirstIDs.contains(draft.blockID) == true {
                            AnyNativeStackedRow(AnyNativeDocumentCopy.text("Currently saved text"), value: current.text)
                        } else {
                            AnyNativeNote(AnyNativeDocumentCopy.text("This block is currently unavailable. Its local text is retained for copying."))
                        }
                    }
                }
                ForEach(presentation.recoveredUnmappedDrafts, id: \.blockID) { draft in
                    AnyNativeSection(AnyNativeDocumentCopy.text("Typed text retained for review")) {
                        draftText(draft.display)
                        AnyNativeNote(AnyUIErrorText.unmappedComposition)
                    }
                }
                VStack(spacing: 8) {
                    StandardButton(AnyNativeDocumentCopy.text("Review and resume saving"), style: .primaryLarge) {
                        Task { await presentation.resumeRecoveredDrafts() }
                    }.accessibilityIdentifier("any-native-resume-recovered-drafts")
                        .disabled(presentation.blocksLegacyStructuralAccess || !presentation.recoveredUnmappedDrafts.isEmpty || presentation.isComposing)
                    StandardButton(AnyNativeDocumentCopy.text("Copy local text"), style: .secondaryLarge) {
                        UIPasteboard.general.string = presentation.localDraftTextForCopy
                    }
                }
                .padding(16)
            }
            .anyNativeScreenTitle(AnyNativeDocumentCopy.text("Recovered edits"))
            .toolbar { ToolbarItem(placement: .topBarTrailing) {
                Button { presentation.showsDraftReview = false } label: {
                    AnyNativeBarText(AnyNativeDocumentCopy.text("Done"))
                }
            }}
        }
        .presentationDragIndicator(.visible)
    }

    private func draftText(_ text: String) -> some View {
        AnytypeText(text, style: .bodyRegular)
            .foregroundStyle(Color.Text.primary)
            .textSelection(.enabled)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 16)
    }

    @ViewBuilder private var writeStatus: some View {
        switch presentation.writeState {
        case .clean: EmptyView()
        case .pending: writeStatusText(AnyNativeDocumentCopy.text("Unsaved changes"))
        case .saving: writeStatusText(AnyNativeDocumentCopy.text("Saving…"))
        case .saved: writeStatusText(AnyNativeDocumentCopy.text("Saved"))
        case .conflict(let message), .uncertain(let message), .failed(let message):
            VStack(spacing: 8) {
                AnytypeText(message, style: .caption1Regular)
                    .foregroundStyle(Color.Text.primary)
                    .multilineTextAlignment(.center)
                // The three localized titles do not fit one line on a phone.
                ViewThatFits(in: .horizontal) {
                    HStack(spacing: 8) { writeRecoveryActions }
                    VStack(spacing: 8) { writeRecoveryActions }
                }
            }
            .frame(maxWidth: .infinity)
            .padding(16)
            .background(Color.Background.secondary)
        }
    }

    private func writeStatusText(_ text: String) -> some View {
        AnytypeText(text, style: .caption1Regular)
            .foregroundStyle(Color.Text.secondary)
            .padding(6)
    }

    @ViewBuilder private var writeRecoveryActions: some View {
        if presentation.requiresDraftReview {
            StandardButton(AnyNativeDocumentCopy.text("Review recovered edits"), style: .primarySmall) {
                guard reserveDocumentChild() else { return }
                presentation.showsDraftReview = true
            }.accessibilityIdentifier("any-native-review-recovered-drafts")
                .disabled(!canPresentDocumentChild)
        } else {
            StandardButton(AnyNativeDocumentCopy.text("Retry"), style: .primarySmall) {
                Task { await presentation.flush() }
            }
        }
        StandardButton(AnyNativeDocumentCopy.text("Copy local text"), style: .secondarySmall) {
            UIPasteboard.general.string = presentation.localDraftTextForCopy
        }
        StandardButton(AnyNativeDocumentCopy.text("Discard local edits"), style: .warningSmall) {
            presentation.discardLocalDrafts()
            Task { await presentation.load() }
        }
    }
}

struct AnyTorahInspectorLayer: ViewModifier {
    @Bindable var session: TorahEditorSession
    let host: TorahEditorSession.PresentationHost
    var ai: TorahInspectorAICapability? = nil
    var onInspectorDismissed: (() -> Void)?
    var onSearchDismissed: (() -> Void)?
    @Environment(\.locale) private var locale
    @Environment(\.anyNativeTorahInspectorNavigation) private var navigation
    @Environment(\.pinkhaTorahInspectorTheme) private var theme
    private var owns: Bool { session.presentationHost == host }
    private var selection: Binding<TorahInspectorSelection?> {
        .init(get: { owns ? session.selection : nil },
              set: { if owns { session.selection = $0 } })
    }
    private var search: Binding<Bool> {
        .init(get: { owns && session.isSearchPresented },
              set: { if owns { session.isSearchPresented = $0 } })
    }
    private var actions: TorahInspectorHostActions {
        var value = session.hostActions
        if let ai { value.ai = ai }
        let close = value.onClose
        let didDismiss = onInspectorDismissed
        // The pinned Kit calls this only from its real sheet onDismiss. Its
        // close button separately clears the selection binding first.
        value.onClose = { close?(); didDismiss?() }
        if session.repository.sourceRegistry != nil {
            value.search = session.unifiedSourceSearch(theme: theme ?? .native)
        } else {
            value.search = TorahInspectorSearchCapability { navigation in
                AnyNativeSourceSearchView(session: session, navigation: navigation)
            }
        }
        return value
    }
    func body(content: Content) -> some View {
        content
            .sheet(isPresented: search, onDismiss: {
                guard owns else { return }
                session.searchDidDismiss(); onSearchDismissed?()
            }) {
                AnyNativeSourceSearchView(session: session)
            }
            .torahInspectorSheet(selection: selection, repository: session.repository,
                entryMode: session.inspectorEntryMode, selectedTool: $session.selectedTool,
                selectedDetent: $session.selectedDetent,
                configuration: .init(availableTools: [.commentaries, .links, .relatedDocuments, .notes],
                                     allowsInlineFullSourceNavigation: true,
                                     theme: theme ?? .native),
                actions: actions)
            .torahInspectorNavigation(navigation?.hooks(for: host))
            .alert(Loc.Pinkha.Torah.title,
                isPresented: Binding(get: { owns && session.message != nil },
                    set: { if owns && !$0 { session.message = nil } })) {
                Button(Loc.ok) { session.message = nil }
            } message: { Text(session.message ?? "") }
            .task { if owns { session.updateEffectiveLocale(locale) } }
            .onChange(of: locale.identifier) { _, _ in
                if owns { session.updateEffectiveLocale(locale) }
            }
    }
}

public struct AnyNativeSourceSearchView: View {
    @State private var presenter: TorahSourcesSearchPresenter
    private let session: TorahEditorSession
    private let isEmbedded: Bool
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    public init(session: TorahEditorSession, fixedScope: Bool = false,
                onSelectValue: ((TorahAssociationItem) -> Void)? = nil,
                navigation: TorahInspectorSearchNavigation? = nil) {
        self.session = session
        isEmbedded = navigation != nil
        _presenter = State(initialValue: TorahSourcesSearchPresenter(session: session,
            context: navigation == nil ? session.associationContext : session.documentAssociationContext,
            searchScope: navigation == nil ? session.searchScope : .references,
            fixedScope: fixedScope, onSelectValue: onSelectValue,
            onOpenSelection: { [weak session] selection in
                if let navigation { navigation.navigateToFullSource(selection) }
                else { session?.openResolvedReferenceFromStandaloneSearch(selection) }
            }))
    }

    public var body: some View {
        Group {
            if isEmbedded { searchContent }
            else { NavigationStack { searchContent } }
        }
    }

    @ViewBuilder private var searchContent: some View {
        @Bindable var presenter = presenter
        let refreshRequest = presenter.makeAssociationRefreshRequest()
        let searchRequest = presenter.makeSearchRequest(debounce: .milliseconds(300))
            AnyNativePlainList {
                if !presenter.fixedScope, presenter.availableSearchScopes.count > 1 {
                    AnyNativeScopeTabs(scopes: presenter.availableSearchScopes, title: \.title,
                                       selection: $presenter.searchScope)
                        .accessibilityLabel(Loc.Pinkha.Torah.sources)
                }
                if !presenter.isSelectionOnly, let label = persistenceLabel {
                    HStack(spacing: 8) {
                        if presenter.persistenceState == .waiting || presenter.persistenceState == .saving {
                            AnyNativeRowProgress().accessibilityHidden(true)
                        }
                        AnytypeText(label, style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                        Spacer(minLength: 0)
                    }
                    .padding(.horizontal, 16)
                    .accessibilityElement(children: .combine)
                    .accessibilityIdentifier("any-native-source-persistence-status")
                }
                if !presenter.visibleAssociations.isEmpty {
                    AnyNativeSection(AnyNativeDocumentCopy.text("Linked")) {
                        ForEach(presenter.visibleAssociations) { item in
                            HStack(spacing: 0) {
                                Button { presenter.openAssociation(item) } label: {
                                    AnyNativeTextRow(TorahAssociationDisplayFormatter.screenLabel(for: item, among: presenter.visibleAssociations, locale: locale))
                                }.disabled(!presenter.canOpenAssociation(item))
                                    .buttonStyle(.plain)
                                    .accessibilityIdentifier("any-native-linked-source-\(item.id)")
                                    .accessibilityValue(Text(verbatim: TorahReadableIdentity.shown(item.canonicalKey, locale: locale)))
                                Button(role: .destructive) {
                                    let request = presenter.makeUnlinkRequest(item)
                                    Task { await request() }
                                }
                                    label: {
                                        Image(asset: .X24.close)
                                            .renderingMode(.template)
                                            .foregroundStyle(Color.Control.secondary)
                                            .frame(width: 44, height: 44)
                                            .fixTappableArea()
                                    }
                                    .disabled(!presenter.canEditAssociations)
                                    .buttonStyle(.plain)
                                    .accessibilityIdentifier("any-native-source-unlink-\(item.id)")
                                    .accessibilityLabel(Text(verbatim: AnyNativeDocumentCopy.text(
                                        "Unlink \(TorahAssociationDisplayFormatter.screenLabel(for: item, among: presenter.visibleAssociations, locale: locale))")))
                            }
                            .anyNativeDivider()
                            .padding(.horizontal, 16)
                        }
                    }
                }
                AnyNativeSection {
                    switch presenter.searchState {
                    case .idle: EmptyView()
                    case .loading: AnyNativeLoading()
                    case .empty: AnyNativeEmptyState(AnyNativeDocumentCopy.text("No results"))
                    case .error(let message):
                        AnyNativeEmptyState(message, isError: true) {
                            StandardButton(Loc.Pinkha.Home.retry, style: .secondarySmall) {
                                let request = presenter.makeSearchRequest()
                                Task { await request() }
                            }
                        }
                    case .results(let results):
                        ForEach(results) { result in
                            HStack(spacing: 0) {
                                Button {
                                    let request = presenter.makeOpenReferenceRequest(result)
                                    Task { await request() }
                                } label: {
                                    AnyNativeTextRow(result.title(locale: locale),
                                                     subtitle: result.subtitle(locale: locale))
                                }.disabled(result.scope != .references || presenter.isSelectionOnly)
                                    .buttonStyle(.plain)
                                    .accessibilityIdentifier("any-native-source-result-\(result.id)")
                                    .accessibilityValue(Text(verbatim: result.providerValue))
                                Button {
                                    let request = presenter.makeLinkRequest(result)
                                    Task { await request() }
                                } label: {
                                    Image(asset: presenter.isSelectionOnly ? .X24.tick : .X24.plus)
                                        .renderingMode(.template)
                                        .foregroundStyle(presenter.canEditAssociations ? Color.Control.primary : Color.Control.tertiary)
                                        .frame(width: 44, height: 44)
                                        .fixTappableArea()
                                }
                                    .disabled(!presenter.canEditAssociations)
                                    .buttonStyle(.plain)
                                    .accessibilityIdentifier(presenter.isSelectionOnly
                                        ? "any-native-source-select-\(result.id)"
                                        : "any-native-source-link-\(result.id)")
                                    .accessibilityLabel(Text(verbatim: presenter.isSelectionOnly
                                        ? AnyNativeDocumentCopy.text("Select \(result.title(locale: locale))")
                                        : AnyNativeDocumentCopy.text("Link \(result.title(locale: locale))")))
                            }
                            .anyNativeDivider()
                            .padding(.horizontal, 16)
                        }
                    }
                }
            }
            .searchable(text: $presenter.searchQuery, placement: .navigationBarDrawer(displayMode: .always),
                        prompt: Loc.search)
            .anyNativeScreenTitle(presenter.associationTargetAnchor != nil ? PinkhaSemanticAnchorUI.text(.sources) :
                (presenter.fixedScope ? presenter.searchScope.title : Loc.Pinkha.Torah.sources))
            .toolbar {
                if !isEmbedded {
                    ToolbarItem(placement: .topBarTrailing) {
                        Button { dismiss() } label: { AnyNativeBarText(AnyNativeDocumentCopy.text("Done")) }
                            .accessibilityIdentifier("any-native-source-search-done")
                    }
                }
            }
            .onChange(of: presenter.canonicalSnapshot) { _, _ in presenter.synchronizeSnapshot() }
            .onChange(of: presenter.persistenceState) { _, state in
                if state == .saved {
                    UIAccessibility.post(notification: .announcement, argument: Loc.Pinkha.Torah.Persistence.saved)
                }
            }
            .task(id: presenter.searchRequestKey) { await searchRequest() }
            .task { session.updateEffectiveLocale(locale); await refreshRequest() }
            .onDisappear { presenter.cancelPendingRequests() }
    }

    private var persistenceLabel: String? {
        switch presenter.persistenceState {
        case .waiting: Loc.Pinkha.Torah.Persistence.waiting
        case .saving: Loc.Pinkha.Torah.Persistence.saving
        case .conflict(let message): message.isEmpty ? Loc.Pinkha.Torah.Persistence.conflict : message
        case .uncertain(let message): message.isEmpty ? Loc.Pinkha.Torah.Persistence.uncertain : message
        case .error(let message): message.isEmpty ? Loc.Pinkha.Torah.Persistence.error : message
        case .saved, nil: nil
        }
    }
}

#endif
