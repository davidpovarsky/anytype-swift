import Foundation
import SwiftUI
import Combine
import PinkhaKit
import Services

@MainActor
final class PinkhaAuthoringSidebarModel: ObservableObject {
    @Published private(set) var rows: [PinkhaDocumentOutline.Row] = []
    @Published private(set) var activeHeadingID: String?
    @Published private(set) var error: String?
    @Published var state: PinkhaSidebarState { didSet { persist() } }

    private let document: any BaseDocumentProtocol
    private let preferences: UserDefaults
    private let preferenceKey: String
    private let jump: (String) -> Void
    private var outline: PinkhaDocumentOutline?
    private var orderedBlockIDs: [String] = []
    private var subscriptions = Set<AnyCancellable>()

    init(document: some BaseDocumentProtocol, accountID: String, windowID: String,
         preferences: UserDefaults = .standard, jump: @escaping (String) -> Void) {
        self.document = document
        self.preferences = preferences
        self.jump = jump
        self.preferenceKey = PinkhaSidebarState.preferenceKey(accountID: accountID,
            spaceID: document.spaceId, objectID: document.objectId, windowID: windowID)
        self.state = preferences.data(forKey: preferenceKey)
            .flatMap { try? JSONDecoder().decode(PinkhaSidebarState.self, from: $0) } ?? .init()
        rebuild()
        // One native stream, no per-heading subscriptions or additional search index.
        document.syncPublisher.receiveOnMain().sink { [weak self] updates in
            guard updates.contains(where: {
                switch $0 {
                case .general, .children, .block, .unhandled: return true
                default: return false
                }
            }) else { return }
            self?.rebuild()
        }.store(in: &subscriptions)
    }

    func toggle(_ blockID: String) {
        if state.collapsedHeadingIDs.contains(blockID) { state.collapsedHeadingIDs.remove(blockID) }
        else { state.collapsedHeadingIDs.insert(blockID) }
        rows = outline?.visibleRows(collapsed: state.collapsedHeadingIDs) ?? []
    }

    func navigate(_ blockID: String) {
        guard document.isOpened, orderedBlockIDs.contains(blockID) else { return }
        state.lastVisitedBlockID = blockID
        activeHeadingID = blockID
        jump(blockID)
    }

    func editorDidScroll(firstVisibleBlockID: String) {
        let id = outline?.activeHeading(firstVisibleBlockID: firstVisibleBlockID, orderedBlockIDs: orderedBlockIDs)
        if id != activeHeadingID { activeHeadingID = id }
    }

    private func rebuild() {
        let blocks = document.children
        orderedBlockIDs = blocks.map(\.id)
        let headings = blocks.compactMap { block -> PinkhaDocumentOutline.Heading? in
            guard let text = block.textContent else { return nil }
            let level: Int
            switch text.contentType {
            case .header, .toggleHeader: level = 1
            case .header2, .toggleHeader2: level = 2
            case .header3, .toggleHeader3: level = 3
            case .header4: level = 4
            default: return nil
            }
            return .init(id: block.id, title: text.text.isEmpty ? Loc.untitled : text.text, level: level)
        }
        do {
            let updated = try PinkhaDocumentOutline(headings: headings)
            state.reconcile(liveHeadingIDs: Set(headings.map(\.id)), liveBlockIDs: Set(orderedBlockIDs))
            guard updated != outline else { return }
            outline = updated
            rows = updated.visibleRows(collapsed: state.collapsedHeadingIDs)
            if let activeHeadingID, !headings.contains(where: { $0.id == activeHeadingID }) {
                self.activeHeadingID = nil
            }
            error = nil
        } catch {
            self.error = PinkhaAuthoringStrings.text("לא ניתן להציג את תוכן העניינים", "Unable to display the outline")
        }
    }

    private func persist() {
        guard let data = try? JSONEncoder().encode(state) else { return }
        preferences.set(data, forKey: preferenceKey)
    }
}

enum PinkhaAuthoringStrings {
    static func text(_ hebrew: String, _ english: String, locale: Locale = .current) -> String {
        locale.language.languageCode?.identifier == "he" ? hebrew : english
    }
}

/// `library` is the original HomeWidgetsView/Space navigation supplied by the
/// native host. No parallel Home, hierarchy or object collection is created.
struct PinkhaAuthoringSidebarView<Library: View>: View {
    @ObservedObject var model: PinkhaAuthoringSidebarModel
    @Environment(\.locale) private var locale
    @Environment(\.layoutDirection) private var direction
    let library: Library
    var openTools: (() -> Void)?

    init(model: PinkhaAuthoringSidebarModel, openTools: (() -> Void)? = nil,
         @ViewBuilder library: () -> Library) {
        self.model = model
        self.openTools = openTools
        self.library = library()
    }

    var body: some View {
        VStack(spacing: 0) {
            Picker(text("ניווט", "Navigation"), selection: $model.state.page) {
                Text(text("ספרייה", "Library")).tag(PinkhaSidebarPage.library)
                Text(text("מסמך", "Document")).tag(PinkhaSidebarPage.document)
            }
            .pickerStyle(.segmented)
            .padding(12)
            .accessibilityIdentifier("pinkha.authoring.sidebar.page")
            Group {
                if model.state.page == .library { library }
                else { outline }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            if let openTools {
                Divider()
                Button(action: openTools) {
                    Label(text("כתיבה ולימוד", "Writing & study"), systemImage: "books.vertical")
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(16)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("pinkha.authoring.tools")
            }
        }
        .background(Color.Background.primary)
        .accessibilityIdentifier("pinkha.authoring.sidebar")
    }

    private var outline: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    if let error = model.error {
                        Text(error).foregroundStyle(Color.Text.secondary).padding()
                    } else if model.rows.isEmpty {
                        Text(text("כותרות המסמך יופיעו כאן", "Document headings appear here"))
                            .foregroundStyle(Color.Text.secondary).padding()
                    }
                    ForEach(model.rows) { row in
                        HStack(spacing: 8) {
                            if row.hasChildren {
                                Button { model.toggle(row.id) } label: {
                                    Image(systemName: model.state.collapsedHeadingIDs.contains(row.id)
                                        ? (direction == .rightToLeft ? "chevron.left" : "chevron.right")
                                        : "chevron.down")
                                        .frame(width: 28, height: 44)
                                }
                                .buttonStyle(.plain)
                                .accessibilityLabel(text("הרחבה או קיפול", "Expand or collapse") + " " + row.heading.title)
                            } else { Color.clear.frame(width: 28, height: 44) }
                            Button { model.navigate(row.id) } label: {
                                AnytypeText(row.heading.title, style: .previewTitle2Medium)
                                    .foregroundStyle(Color.Text.primary)
                                    .multilineTextAlignment(.leading)
                                    .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                            }
                            .buttonStyle(.plain)
                            .accessibilityAddTraits(model.activeHeadingID == row.id ? .isSelected : [])
                            .accessibilityIdentifier("pinkha.authoring.heading.\(row.id)")
                        }
                        .padding(.leading, CGFloat(row.depth) * 16 + 8)
                        .padding(.trailing, 12)
                        .background(model.activeHeadingID == row.id ? Color.primary.opacity(0.06) : Color.clear)
                        .id(row.id)
                    }
                }
            }
            .onAppear {
                if let id = model.state.lastVisitedBlockID { proxy.scrollTo(id, anchor: .center) }
            }
            .onChange(of: model.activeHeadingID) { _, id in
                if let id, model.rows.contains(where: { $0.id == id }) { proxy.scrollTo(id, anchor: .center) }
            }
        }
    }

    private func text(_ he: String, _ en: String) -> String {
        PinkhaAuthoringStrings.text(he, en, locale: locale)
    }
}

/// This composition uses the scene's actual width, not device orientation.
/// The native inspector owns presentation in compact scenes.
struct PinkhaAuthoringEditorLayout<Sidebar: View, Editor: View>: View {
    @Binding var sidebarPresented: Bool
    let inspectorPresented: Bool
    let sidebar: Sidebar
    let editor: Editor

    init(sidebarPresented: Binding<Bool>, inspectorPresented: Bool,
         @ViewBuilder sidebar: () -> Sidebar, @ViewBuilder editor: () -> Editor) {
        self._sidebarPresented = sidebarPresented
        self.inspectorPresented = inspectorPresented
        self.sidebar = sidebar()
        self.editor = editor()
    }

    var body: some View {
        GeometryReader { geometry in
            let wide = PinkhaSidebarLayout.showsAlongsideEditor(
                width: geometry.size.width, inspectorPresented: inspectorPresented)
            HStack(spacing: 0) {
                if sidebarPresented, wide {
                    sidebar.frame(width: min(320, geometry.size.width * 0.3))
                    Divider()
                }
                editor.frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            .sheet(isPresented: Binding(
                get: { sidebarPresented && !wide && !inspectorPresented },
                set: { if !$0 { sidebarPresented = false } }
            )) {
                sidebar.presentationDetents([.large])
            }
        }
    }
}
