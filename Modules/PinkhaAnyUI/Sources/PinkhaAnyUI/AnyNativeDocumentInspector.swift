#if canImport(UIKit) && canImport(SwiftUI)
import Foundation
import SwiftUI
import UIKit
import PinkhaAnyHost
import PinkhaAnyEngine
import PinkhaAnyIntegration
import PinkhaKit
import Loc
import DesignKit
import Assets

struct AnyNativeDocumentInspector: View {
    enum Action {
        case library
        case reveal(Block)
        case backlink(AnyNativeInspectorBacklink)
        case files
        case sources
        case structuralBlock(AnyDocumentPresentation.StructuralSourceScope, String)
        case related
    }

    struct Block: Identifiable, Equatable {
        let id: String
        let type: String
        let text: String

        var title: String { text.trimmingCharacters(in: .whitespacesAndNewlines) }
    }

    private enum Facet: CaseIterable, Hashable {
        case outline, tasks, search, backlinks, sources

        var title: String {
            switch self {
            case .outline: AnyNativeDocumentCopy.text("Outline")
            case .tasks: AnyNativeDocumentCopy.text("Tasks")
            case .search: AnyNativeDocumentCopy.text("Find in document")
            case .backlinks: AnyNativeDocumentCopy.text("Backlinks")
            case .sources: Loc.Pinkha.Torah.sources
            }
        }

        var emptyTitle: String {
            switch self {
            case .outline: AnyNativeDocumentCopy.text("No headings")
            case .tasks: AnyNativeDocumentCopy.text("No tasks")
            case .search: AnyNativeDocumentCopy.text("No results")
            case .backlinks, .sources: ""
            }
        }
    }

    @Bindable var presentation: AnyDocumentPresentation
    let showDocumentTools: Bool
    let showsLibrary: Bool
    let select: (Action) -> Void
    let close: () -> Void
    let isCurrent: @MainActor @Sendable () -> Bool
    @State private var facet: Facet = .outline
    @State private var query = ""
    @State private var resolvedRequest: ProjectionRequest?
    @State private var visibleBlocks: [Block] = []

    private struct ProjectionRequest: Equatable {
        let owner: UUID
        let revision: UInt64
        let structuralRevision: String?
        let facet: Facet
        let term: String
    }

    private var canBrowseBacklinks: Bool {
        showDocumentTools || (presentation.structuralEditor?.active == true &&
            presentation.structuralEditor?.read != nil)
    }

    private var backlinksProjectionIdentity: [String] {
        guard let editor = presentation.structuralEditor, let read = editor.read else { return [] }
        return [editor.id.uuidString, read.epochCID, read.projectionSHA256]
    }

    private var projectionRequest: ProjectionRequest {
        ProjectionRequest(owner: presentation.mountedOwnerID, revision: presentation.contentRevision,
            structuralRevision: presentation.structuralEditor?.read?.projectionSHA256, facet: facet,
            term: facet == .search ? query.trimmingCharacters(in: .whitespacesAndNewlines) : "")
    }

    var body: some View {
        let request = projectionRequest
        let sourceScope = presentation.structuralSourceScope
        VStack(spacing: 0) {
            HStack {
                Picker(AnyNativeDocumentCopy.text("Document navigation"), selection: $facet) {
                    ForEach(Facet.allCases.filter {
                        ($0 != .backlinks || canBrowseBacklinks) && ($0 != .sources || sourceScope != nil)
                    }, id: \.self) { facet in
                        Text(facet.title).tag(facet)
                    }
                }
                .pickerStyle(.menu)
                .tint(Color.Text.primary)
                .frame(maxWidth: .infinity, alignment: .leading)
                Button(action: close) {
                    AnyNativeBarIcon(.X24.close).frame(width: 44, height: 44).fixTappableArea()
                }
                .buttonStyle(.plain)
                .accessibilityLabel(AnyNativeDocumentCopy.text("Close"))
                .accessibilityIdentifier("any-native-document-inspector.close")
            }
            .padding(.horizontal, 16)
            .frame(height: 48)
            if facet == .search {
                searchBar
            }

            AnyNativePlainList {
                if showsLibrary {
                    Button { select(.library) } label: {
                        AnyNativeRow(AnyNativeDocumentCopy.text("Open library"), icon: .CustomIcons.library)
                    }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("any-native-document-inspector.library")
                }
                if facet == .sources, let sourceScope {
                    AnyStructuralInspectorSources(presentation: presentation, scope: sourceScope,
                        isCurrent: {
                            isCurrent() && facet == .sources &&
                                presentation.structuralSourceScope == sourceScope
                        }) { select(.structuralBlock(sourceScope, $0)) }
                        .id(sourceScope)
                } else if facet == .backlinks && canBrowseBacklinks {
                    AnyNativeInspectorBacklinks(document: presentation, isCurrent: isCurrent) { select(.backlink($0)) }
                        .id(backlinksProjectionIdentity)
                } else if resolvedRequest != request {
                    AnyNativeLoading()
                } else if visibleBlocks.isEmpty {
                    if facet != .search || !request.term.isEmpty {
                        AnyNativeEmptyState(facet.emptyTitle)
                    }
                } else {
                    ForEach(visibleBlocks) { block in
                        Button { select(.reveal(block)) } label: {
                            AnyNativeRow(block.title.isEmpty ? facet.title : block.title)
                        }
                        .buttonStyle(.plain)
                        .accessibilityIdentifier("any-native-document-inspector.block." + block.id)
                    }
                }
                if showDocumentTools {
                    AnyNativeSection {
                        Button { select(.files) } label: {
                            AnyNativeRow(AnyNativeDocumentCopy.text("Attachments"), icon: .X24.attachment)
                        }.buttonStyle(.plain).accessibilityIdentifier("any-native-document-inspector.files")
                        Button { select(.sources) } label: {
                            AnyNativeRow(AnyNativeDocumentCopy.text("Find a Torah source"), icon: .CustomIcons.library)
                        }.buttonStyle(.plain).accessibilityIdentifier("any-native-document-inspector.sources")
                        Button { select(.related) } label: {
                            AnyNativeRow(AnyNativeDocumentCopy.text("Related documents and linked sources"), icon: .X24.linkToExistingObject)
                        }.buttonStyle(.plain).accessibilityIdentifier("any-native-document-inspector.related")
                    }
                }
            }
        }
        .background(Color.Background.primary)
        .task(id: request) { await projectBlocks(request) }
        .onChange(of: sourceScope) { _, scope in
            if scope == nil && facet == .sources { facet = .outline }
        }
        .onChange(of: canBrowseBacklinks) { _, allowed in
            if !allowed && facet == .backlinks { facet = .outline }
        }
        .accessibilityIdentifier("any-native-document-inspector")
    }

    /// SearchBar.swift metrics; the original is owned by the app target.
    private var searchBar: some View {
        AnytypeTextField(placeholder: facet.title, font: .uxBodyRegular, text: $query)
            .foregroundStyle(Color.Text.primary)
            .accessibilityLabel(facet.title)
            .submitLabel(.search)
            .accessibilityIdentifier("any-native-document-inspector.query")
            .padding(8)
            .padding(.horizontal, 25)
            .background(Color.Background.highlightedMedium)
            .clipShape(.rect(cornerRadius: 10))
            .overlay(alignment: .leading) {
                Image(asset: .X18.search)
                    .foregroundStyle(Color.Control.secondary)
                    .padding(.leading, 9)
                    .accessibilityHidden(true)
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 10)
    }

    private func projectBlocks(_ request: ProjectionRequest) async {
        let textTypes: Set<String>
        switch request.facet {
        case .backlinks, .sources: return
        case .outline: textTypes = ["heading"]
        case .tasks: textTypes = ["check_list_item"]
        case .search: textTypes = ["paragraph", "heading", "list_item", "check_list_item", "code", "quote"]
        }
        var matches: [Block] = []
        if request.facet != .search || !request.term.isEmpty {
            if presentation.blocksLegacyStructuralAccess {
                if let structural = presentation.structuralEditor, structural.active {
                    for (index, block) in (structural.read?.blocks ?? []).enumerated() {
                        if index.isMultiple(of: 24) { await Task.yield() }
                        guard !Task.isCancelled, projectionRequest == request else { return }
                        guard textTypes.contains(block.type) else { continue }
                        let text = structural.source(block)
                        guard request.term.isEmpty || text.localizedStandardContains(request.term) else { continue }
                        matches.append(Block(id: block.id, type: block.type, text: text))
                    }
                }
            } else {
                for (index, block) in presentation.orderedBlocks.enumerated() {
                    if index.isMultiple(of: 24) { await Task.yield() }
                    guard !Task.isCancelled, projectionRequest == request else { return }
                    guard textTypes.contains(block.type) else { continue }
                    let text = presentation.projection(for: block).display
                    guard request.term.isEmpty || text.localizedStandardContains(request.term) else { continue }
                    matches.append(Block(id: block.id, type: block.type, text: text))
                }
            }
        }
        guard !Task.isCancelled, projectionRequest == request else { return }
        visibleBlocks = matches
        resolvedRequest = request
    }

}

/// Keep both native carriers intact. The structural editor can reveal the
/// original linked block. Its legacy TorahEditorSession is deliberately retired.
@MainActor
private struct AnyStructuralInspectorSources: View {
    let presentation: AnyDocumentPresentation
    let scope: AnyDocumentPresentation.StructuralSourceScope
    let isCurrent: @MainActor @Sendable () -> Bool
    let reveal: (String) -> Void
    @Environment(\.locale) private var locale
    @State private var listing: AnyTorahAssociationListing?
    @State private var failure: String?
    @State private var request = Request()

    private struct Request {
        let id = UUID()
        var target: AnyTorahAssociationListingEntry?
    }

    var body: some View {
        let current = request
        AnyNativeSection {
            if let failure {
                AnyNativeNote(failure)
            } else if let listing {
                if !listing.canonicalConflicts.isEmpty {
                    AnyNativeNote(AnyUIErrorText.incompleteIndex)
                } else if listing.entries.isEmpty {
                    AnyNativeEmptyState(Loc.Pinkha.Torah.noDocumentLinks)
                } else {
                    ForEach(listing.entries.indices, id: \.self) { index in
                        row(listing.entries[index])
                    }
                }
            } else {
                AnyNativeLoading()
            }
            Button { request = Request() } label: {
                AnyNativeRow(AnyNativeDocumentCopy.text("Refresh"), icon: .X24.replace)
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("any-native-document-inspector.sources.refresh")
        }
        .task(id: current.id) {
            guard isActive(current) else { return }
            listing = nil
            failure = nil
            do {
                let fresh = try await presentation.structuralSources(in: scope) {
                    isActive(current)
                }
                guard isActive(current) else { return }
                if let target = current.target {
                    guard fresh.canonicalConflicts.isEmpty,
                          let blockID = verifiedBlock(for: target, in: fresh) else {
                        throw AnyStructuralEditorError.staleInput
                    }
                    guard isActive(current) else { return }
                    reveal(blockID)
                } else {
                    listing = fresh
                }
            } catch {
                guard isActive(current) else { return }
                switch error {
                case TorahAssociationRepositoryError.permissionDenied, TorahOperationReadError.permissionDenied,
                     AnyEngineError.http(status: 403, code: _):
                    failure = Loc.SpaceShare.Join.NoAccess.title
                default:
                    failure = AnyUIErrorText.describeStructural(error)
                }
            }
        }
    }

    private func isActive(_ current: Request) -> Bool {
        !Task.isCancelled && request.id == current.id && isCurrent() &&
            presentation.structuralSourceScope == scope &&
            presentation.structuralEditor?.read?.epochCID.utf8.elementsEqual(scope.epochCID.utf8) == true
    }

    @ViewBuilder private func row(_ entry: AnyTorahAssociationListingEntry) -> some View {
        switch entry {
        case .canonicalBundleV1(let record):
            let title = TorahAssociationDisplayFormatter.screenLabel(for: record.item, locale: locale)
            if record.blockId != nil {
                blockButton(title, entry: entry)
            } else {
                AnyNativeRow(title)
            }
        case .documentStructuralQuoteV1(let quote):
            if quote.effect.currentOutcome.status == .conflict ||
                quote.effect.currentOutcome.status == .pending {
                AnyNativeNote(AnyUIErrorText.incompleteIndex)
            } else if !quote.isCurrentlyReachable {
                AnyNativeNote(AnyNativeDocumentCopy.text("This section is no longer available."))
            } else if case .pinkha(let payload) = quote.display {
                let label = TorahReadableIdentity.shown(TorahAssociationDisplayFormatter.localized(
                    hebrew: payload.labelHe, english: payload.labelEn, fallback: payload.canonicalKey.isEmpty
                        ? payload.externalID : payload.canonicalKey, locale: locale), locale: locale)
                blockButton(label, entry: entry)
            } else {
                AnyNativeNote(AnyUIErrorText.incompleteIndex)
            }
        }
    }

    private func blockButton(_ title: String, entry: AnyTorahAssociationListingEntry) -> some View {
        Button {
            request = Request(target: entry)
        } label: {
            AnyNativeRow(title) { AnyNativeDisclosureIndicator() }
        }
        .buttonStyle(.plain)
    }

    private func verifiedBlock(for target: AnyTorahAssociationListingEntry,
                               in listing: AnyTorahAssociationListing) -> String? {
        for entry in listing.entries {
            switch (target, entry) {
            case (.canonicalBundleV1(let expected), .canonicalBundleV1(let current)):
                if current == expected,
                   let block = current.blockId, let expectedBlock = expected.blockId,
                   block.utf8.elementsEqual(expectedBlock.utf8),
                   current.item.id.utf8.elementsEqual(expected.item.id.utf8),
                   current.item.providerID.utf8.elementsEqual(expected.item.providerID.utf8),
                   current.item.canonicalKey.utf8.elementsEqual(expected.item.canonicalKey.utf8),
                   current.item.externalID.utf8.elementsEqual(expected.item.externalID.utf8) {
                    return block
                }
            case (.documentStructuralQuoteV1(let expected), .documentStructuralQuoteV1(let current)):
                if current.isCurrentlyReachable,
                   current.effect.changeID.utf8.elementsEqual(expected.effect.changeID.utf8),
                   current.effect.finalBlockID.utf8.elementsEqual(expected.effect.finalBlockID.utf8),
                   current.effect.sourceCaptureBytes == expected.effect.sourceCaptureBytes {
                    return current.effect.finalBlockID
                }
            default:
                continue
            }
        }
        return nil
    }
}

/// SwiftUI adapts an inspector to a sheet in compact layouts. The receipt keeps
/// that presentation separate from the document’s existing native child routes.
@MainActor
struct AnyNativeInspectorDismissal: UIViewControllerRepresentable {
    let complete: () -> Void

    func makeUIViewController(context: Context) -> Witness { Witness(complete: complete) }
    func updateUIViewController(_ controller: Witness, context: Context) {}

    static func dismantleUIViewController(_ controller: Witness, coordinator: ()) {
        controller.finish()
    }

    final class Witness: UIViewController {
        private var complete: (() -> Void)?

        init(complete: @escaping () -> Void) {
            self.complete = complete
            super.init(nibName: nil, bundle: nil)
        }

        required init?(coder: NSCoder) { return nil }

        override func viewDidDisappear(_ animated: Bool) {
            super.viewDidDisappear(animated)
            finish()
        }

        func finish() {
            guard let complete else { return }
            self.complete = nil
            if let transitionCoordinator,
               transitionCoordinator.animate(alongsideTransition: nil, completion: { context in
                   if !context.isCancelled { complete() }
               }) {
                return
            }
            Task { @MainActor in complete() }
        }
    }
}
#endif
