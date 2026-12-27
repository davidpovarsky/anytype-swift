#if PINKHA_DUAL_ENGINE_RUNTIME
import SwiftUI
import PinkhaEngineHost

/// Scene presents this sheet over the retained original Any root. Opening an
/// imported document adds the original editor above it; it does not replace the
/// workspace owner or construct another account session.
@MainActor
struct PinkhaImportedDocumentsView: View {
    @Bindable private var model: PinkhaImportedDocumentsPresentation
    private let onClose: @MainActor () async -> Void
    @State private var closeRequest: Task<Void, Never>?

    init(model: PinkhaImportedDocumentsPresentation,
         onClose: @escaping @MainActor () async -> Void) {
        self.model = model
        self.onClose = onClose
    }

    var body: some View {
        VStack(spacing: 0) {
            PinkhaSheetHeader(title: PinkhaMigrationText.text("Imported documents"),
                              closeTitle: PinkhaMigrationText.text("Close"),
                              closeIdentifier: "pinkha.imported-documents.close",
                              isCloseDisabled: closeRequest != nil) {
                closeBrowser()
            } trailing: {
                PinkhaSheetRefreshButton(accessibilityTitle: PinkhaMigrationText.text("Reload"),
                                         accessibilityIdentifier: "pinkha.imported-documents.reload",
                                         isLoading: model.isBusy) { model.requestReload() }
                    .disabled(model.isBusy || model.isClosed)
            }
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 0) {
                    if model.isBusy { PinkhaSheetProgressRow(text: phaseText) }
                    if let problem = model.problem {
                        PinkhaSheetMessage(text: problem)
                            .accessibilityIdentifier("pinkha.imported-documents.problem")
                    }
                    PinkhaSheetInfoRow(
                        title: PinkhaMigrationText.text("Destination"),
                        value: model.destination.displayName.isEmpty
                            ? PinkhaMigrationText.text("Space without a name") : model.destination.displayName)
                    SectionHeaderView(title: PinkhaMigrationText.text("Saved imports"))
                    if model.savedImports.isEmpty, !model.isBusy {
                        PinkhaSheetMessage(text: PinkhaMigrationText.text("No saved imports for this Space."))
                    }
                    ForEach(Array(model.savedImports.enumerated()), id: \.element.id) { index, saved in
                        if saved.selection.completed != nil {
                            Button { model.requestDocuments(for: saved) } label: {
                                savedRow(number: index + 1, completed: true)
                            }
                            .buttonStyle(.plain)
                            .disabled(model.isBusy || model.isClosed)
                        } else {
                            savedRow(number: index + 1, completed: false)
                        }
                    }
                    if model.selectedImport != nil { documents }
                }
                .padding(.horizontal, 20)
                .padding(.bottom, 20)
            }
            .scrollIndicators(.never)
        }
        .background(Color.Background.primary)
        .interactiveDismissDisabled(true)
        .sheet(item: Binding(
            get: { model.documentRoute },
            // Only an exact route-scoped close changes this value. An old
            // modal's dismissal cannot close a newer document route.
            set: { _ in }
        )) { route in
            documentSheet(route)
        }
    }

    private var phaseText: String {
        switch model.phase {
        case .idle: PinkhaMigrationText.text("Imported documents")
        case .savedImports: PinkhaMigrationText.text("Loading saved imports…")
        case .documents: PinkhaMigrationText.text("Reading imported documents…")
        case .openingDocument: PinkhaMigrationText.text("Opening document…")
        case .closingDocument: PinkhaMigrationText.text("Closing document…")
        }
    }

    @ViewBuilder
    private var documents: some View {
        SectionHeaderView(title: PinkhaMigrationText.text("Documents"))
        if model.documents.isEmpty, !model.isBusy, model.problem == nil {
            PinkhaSheetMessage(text: PinkhaMigrationText.text("No documents are available in this import."))
        }
        ForEach(Array(model.documents.enumerated()), id: \.element.id) { index, document in
            Button { model.requestOpen(document) } label: {
                row(PinkhaMigrationText.text("Imported document \(String(index + 1))"), subtitle: nil, icon: .X24.object, showsDisclosure: true)
            }
            .buttonStyle(.plain)
            .disabled(model.isBusy || model.isClosed)
        }
    }

    private func savedRow(
        number: Int,
        completed: Bool
    ) -> some View {
        row(PinkhaMigrationText.text("Saved import \(String(number))"),
            subtitle: completed
                ? PinkhaMigrationText.text("Completion recorded")
                : PinkhaMigrationText.text("This import is incomplete or uncertain. It cannot be opened here."),
            icon: .X24.space, showsDisclosure: completed)
    }

    // The migration records carry identities only. A learner cannot read those, so the rows are numbered.
    private func row(_ name: String, subtitle: String?, icon: ImageAsset, showsDisclosure: Bool) -> some View {
        HStack(spacing: 12) {
            Image(asset: icon)
                .buttonDynamicForegroundStyle()
                .frame(width: 24, height: 24)
            VStack(alignment: .leading, spacing: 0) {
                AnytypeText(name, style: .uxTitle2Medium)
                    .foregroundStyle(Color.Text.primary)
                    .lineLimit(1)
                    .truncationMode(.middle)
                if let subtitle {
                    AnytypeText(subtitle, style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                        .multilineTextAlignment(.leading)
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            if showsDisclosure {
                Image(asset: .RightAttribute.disclosure)
                    .renderingMode(.template)
                    .buttonDynamicForegroundStyle()
            }
        }
        .padding(.vertical, 9)
        .frame(minHeight: 52)
        .newDivider()
        .fixTappableArea()
    }

    private func documentSheet(
        _ route: PinkhaImportedDocumentsPresentation.DocumentRoute
    ) -> some View {
        // The embedded editor supplies its own navigation items, so this one keeps the native bar.
        NavigationStack {
            Group {
                if let editor = model.editor, !editor.mount.isClosed {
                    PinkhaEmbeddedAnyImportedDocumentView(mount: editor.mount)
                        .id(editor.id)
                } else if model.isBusy {
                    VStack(spacing: 12) {
                        CircleLoadingView()
                            .frame(width: 32, height: 32)
                        AnytypeText(phaseText, style: .uxCalloutRegular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                } else {
                    EmptyStateView(
                        title: model.problem ?? PinkhaMigrationText.text("This document is no longer open."),
                        style: .plain)
                }
            }
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button {
                        model.requestCloseDocument(routeID: route.id)
                    } label: {
                        PinkhaSheetHeaderActionLabel(title: PinkhaMigrationText.text("Close"))
                    }
                    .accessibilityLabel(PinkhaMigrationText.text("Close document"))
                    .accessibilityIdentifier("pinkha.imported-documents.close-document")
                }
            }
        }
        .interactiveDismissDisabled(true)
    }

    private func closeBrowser() {
        guard closeRequest == nil else { return }
        model.requestClose()
        // This UI callback is retained independently from model work. Its
        // closeAndDrain call joins only the model's native-work cleanup task.
        closeRequest = Task { @MainActor in
            await model.closeAndDrain()
            await onClose()
        }
    }
}
#endif
