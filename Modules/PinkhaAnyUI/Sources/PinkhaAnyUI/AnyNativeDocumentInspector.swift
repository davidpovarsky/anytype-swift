#if canImport(UIKit) && canImport(SwiftUI)
import Foundation
import SwiftUI
import UIKit
import PinkhaAnyHost

struct AnyNativeDocumentInspector: View {
    enum Action {
        case library
        case reveal(Block)
        case backlink(AnyNativeInspectorBacklink)
        case files
        case sources
        case related
    }

    struct Block: Identifiable, Equatable {
        let id: String
        let type: String
        let text: String

        var title: String { text.trimmingCharacters(in: .whitespacesAndNewlines) }
    }

    private enum Facet: CaseIterable, Hashable {
        case outline, tasks, search, backlinks

        var title: String {
            switch self {
            case .outline: AnyUIErrorText.text("תוכן עניינים", "Outline")
            case .tasks: AnyUIErrorText.text("משימות", "Tasks")
            case .search: AnyUIErrorText.text("חיפוש במסמך", "Find in document")
            case .backlinks: AnyUIErrorText.text("קישורים נכנסים", "Backlinks")
            }
        }

        var emptyTitle: String {
            switch self {
            case .outline: AnyUIErrorText.text("אין כותרות במסמך", "No headings")
            case .tasks: AnyUIErrorText.text("אין משימות במסמך", "No tasks")
            case .search: AnyUIErrorText.text("אין תוצאות", "No results")
            case .backlinks: ""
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
        VStack(spacing: 0) {
            HStack {
                Picker(AnyUIErrorText.text("ניווט במסמך", "Document navigation"), selection: $facet) {
                    ForEach(Facet.allCases.filter { canBrowseBacklinks || $0 != .backlinks }, id: \.self) { facet in
                        Text(facet.title).tag(facet)
                    }
                }
                .pickerStyle(.menu)
                .frame(maxWidth: .infinity, alignment: .leading)
                Button(action: close) {
                    Image(systemName: "xmark").frame(width: 44, height: 44)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(AnyUIErrorText.text("סגירה", "Close"))
                .accessibilityIdentifier("any-native-document-inspector.close")
            }
            .padding(.horizontal)
            if facet == .search {
                TextField(facet.title, text: $query)
                    .textFieldStyle(.roundedBorder)
                    .submitLabel(.search)
                    .padding(.horizontal)
                    .padding(.bottom, 8)
                    .accessibilityIdentifier("any-native-document-inspector.query")
            }

            List {
                if showsLibrary {
                    Button(AnyUIErrorText.text("פתח ספרייה", "Open library"), systemImage: "books.vertical") {
                        select(.library)
                    }
                    .accessibilityIdentifier("any-native-document-inspector.library")
                }
                if facet == .backlinks && canBrowseBacklinks {
                    AnyNativeInspectorBacklinks(document: presentation, isCurrent: isCurrent) { select(.backlink($0)) }
                        .id(backlinksProjectionIdentity)
                } else if resolvedRequest != request {
                    ProgressView()
                } else if visibleBlocks.isEmpty {
                    if facet != .search || !request.term.isEmpty {
                        Text(facet.emptyTitle).foregroundStyle(.secondary)
                    }
                } else {
                    ForEach(visibleBlocks) { block in
                        Button { select(.reveal(block)) } label: {
                            Text(block.title.isEmpty ? facet.title : block.title)
                                .lineLimit(3)
                                .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                                .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .accessibilityIdentifier("any-native-document-inspector.block." + block.id)
                    }
                }
                if showDocumentTools {
                    Section {
                        Button(AnyUIErrorText.text("קבצים מצורפים", "Attachments"), systemImage: "paperclip") {
                            select(.files)
                        }.accessibilityIdentifier("any-native-document-inspector.files")
                        Button(AnyUIErrorText.text("חפש מקור תורני", "Find a Torah source"), systemImage: "books.vertical") {
                            select(.sources)
                        }.accessibilityIdentifier("any-native-document-inspector.sources")
                        Button(AnyUIErrorText.text("מסמכים קשורים ומקורות מקושרים", "Related documents and linked sources"),
                               systemImage: "link") {
                            select(.related)
                        }.accessibilityIdentifier("any-native-document-inspector.related")
                    }
                }
            }
            .listStyle(.plain)
        }
        .background(Color(uiColor: .systemBackground))
        .task(id: request) { await projectBlocks(request) }
        .onChange(of: canBrowseBacklinks) { _, allowed in
            if !allowed && facet == .backlinks { facet = .outline }
        }
        .accessibilityIdentifier("any-native-document-inspector")
    }

    private func projectBlocks(_ request: ProjectionRequest) async {
        let textTypes: Set<String>
        switch request.facet {
        case .backlinks: return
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
