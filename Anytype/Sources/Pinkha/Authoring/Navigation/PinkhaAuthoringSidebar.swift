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
    @Published private(set) var nativeChapters: [String: Bool] = [:]
    @Published var state: PinkhaSidebarState { didSet { if state != oldValue { persist() } } }

    private let document: any BaseDocumentProtocol
    private let preferences: UserDefaults
    private let preferenceKey: String?
    private let jump: (String) -> Void
    private let isCurrent: () -> Bool
    private let canNavigate: (String) -> Bool
    private let changeChapter: ((String, Bool) -> Void)?
    private var observing = true
    private var outline: PinkhaDocumentOutline?
    private var orderedBlockIDs: [String] = []
    private var headingByBlockID: [String: String] = [:]
    private var lastVisibleBlockID: String?
    private var subscriptions = Set<AnyCancellable>()

    init(document: some BaseDocumentProtocol, accountID: String, windowID: String,
         preferences: UserDefaults = .standard, isCurrent: @escaping () -> Bool = { true },
         canNavigate: @escaping (String) -> Bool = { _ in true },
         changeChapter: ((String, Bool) -> Void)? = nil, jump: @escaping (String) -> Void) {
        self.document = document
        self.preferences = preferences
        self.jump = jump
        self.isCurrent = isCurrent
        self.canNavigate = canNavigate
        self.changeChapter = changeChapter
        let key = accountID.isEmpty || windowID.isEmpty ? nil : PinkhaSidebarState.preferenceKey(accountID: accountID,
            spaceID: document.spaceId, objectID: document.objectId, windowID: windowID)
        self.preferenceKey = key
        self.state = key.flatMap { preferences.data(forKey: $0) }
            .flatMap { try? JSONDecoder().decode(PinkhaSidebarState.self, from: $0) } ?? .init()
        rebuild()
        // One native stream, no per-heading subscriptions or additional search index.
        document.syncPublisher.receiveOnMain()
            .throttle(for: .milliseconds(80), scheduler: RunLoop.main, latest: true)
            .sink { [weak self] updates in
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
        guard observing, isCurrent(), outline?.rows.contains(where: { $0.id == blockID }) == true else { return }
        if state.collapsedHeadingIDs.contains(blockID) { state.collapsedHeadingIDs.remove(blockID) }
        else { state.collapsedHeadingIDs.insert(blockID) }
        rows = outline?.visibleRows(collapsed: state.collapsedHeadingIDs) ?? []
    }

    func navigate(_ blockID: String) {
        guard observing, isCurrent(), document.isOpened, orderedBlockIDs.contains(blockID) else { return }
        guard canNavigate(blockID) else {
            error = PinkhaAuthoringStrings.text(
                "הכותרת אינה מוצגת כרגע בעורך. פתח את הפרק המקופל ונסה שוב.",
                "This heading is not currently visible in the editor. Expand its folded chapter and try again.")
            return
        }
        error = nil
        state.lastVisitedBlockID = blockID
        activeHeadingID = blockID
        jump(blockID)
    }

    func editorDidScroll(firstVisibleBlockID: String) {
        guard observing, isCurrent() else { return }
        lastVisibleBlockID = firstVisibleBlockID
        let id = headingByBlockID[firstVisibleBlockID]
        if id != activeHeadingID { activeHeadingID = id }
    }

    var canChangeNativeChapters: Bool { changeChapter != nil }

    func setNativeChapter(_ blockID: String, expanded: Bool) {
        guard observing, isCurrent(), nativeChapters[blockID] != nil else { return }
        error = nil
        changeChapter?(blockID, expanded)
    }

    func reportNavigationFailure(_ failure: Error) {
        guard observing, isCurrent() else { return }
        error = PinkhaAuthoringMessages.message(for: failure)
    }

    func invalidate() {
        observing = false
        subscriptions.removeAll()
        rows = []; activeHeadingID = nil; outline = nil
        nativeChapters = [:]
        orderedBlockIDs = []; headingByBlockID = [:]; lastVisibleBlockID = nil
        error = PinkhaAuthoringStrings.text("המסמך או החלון השתנו", "The document or window changed")
    }

    private func rebuild() {
        guard observing, isCurrent(), document.isOpened else { return }
        let blocks: [BlockInformation]
        do {
            blocks = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer).orderedBlocks
        } catch {
            rows = []; nativeChapters = [:]
            outline = nil; orderedBlockIDs = []; headingByBlockID = [:]; activeHeadingID = nil
            self.error = PinkhaAuthoringMessages.message(for: error)
            return
        }
        orderedBlockIDs = blocks.map(\.id)
        let headings = blocks.compactMap { block -> PinkhaDocumentOutline.Heading? in
            guard case .text(let text) = block.content else { return nil }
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
        let headingIDs = Set(headings.map(\.id))
        let chapters = Dictionary(uniqueKeysWithValues: blocks.compactMap { block -> (String, Bool)? in
            guard headingIDs.contains(block.id), block.content.isToggle, !block.childrenIds.isEmpty else { return nil }
            return (block.id, block.isToggled)
        })
        if nativeChapters != chapters { nativeChapters = chapters }
        do {
            let updated = try PinkhaDocumentOutline(headings: headings)
            var active: String?
            var byBlock: [String: String] = [:]
            byBlock.reserveCapacity(orderedBlockIDs.count)
            // Active position follows the original visible native rows, while
            // the outline above also retains headings inside closed chapters.
            for id in document.children.map(\.id) {
                if headingIDs.contains(id) { active = id }
                if let active { byBlock[id] = active }
            }
            headingByBlockID = byBlock
            var reconciled = state
            reconciled.reconcile(liveHeadingIDs: headingIDs, liveBlockIDs: Set(orderedBlockIDs))
            if reconciled != state { state = reconciled }
            if let lastVisibleBlockID {
                let active = byBlock[lastVisibleBlockID]
                if activeHeadingID != active { activeHeadingID = active }
            }
            error = nil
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
        guard observing, isCurrent(), let preferenceKey,
              let data = try? JSONEncoder().encode(state) else { return }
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
    var close: (() -> Void)?

    init(model: PinkhaAuthoringSidebarModel, openTools: (() -> Void)? = nil, close: (() -> Void)? = nil,
         @ViewBuilder library: () -> Library) {
        self.model = model
        self.openTools = openTools
        self.close = close
        self.library = library()
    }

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 8) {
                Picker(text("ניווט", "Navigation"), selection: $model.state.page) {
                    Text(text("ספרייה", "Library")).tag(PinkhaSidebarPage.library)
                    Text(text("מסמך", "Document")).tag(PinkhaSidebarPage.document)
                }
                .pickerStyle(.segmented)
                .accessibilityIdentifier("pinkha.authoring.sidebar.page")
                if let close {
                    Button(action: close) { Image(systemName: "xmark").frame(width: 44, height: 44) }
                        .buttonStyle(.plain)
                        .accessibilityLabel(text("סגירת סרגל הניווט", "Close navigation sidebar"))
                        .accessibilityIdentifier("pinkha.authoring.sidebar.close")
                }
            }
            .padding(12)
            // Only this header owns the gesture; editor and Library gestures stay original.
            .simultaneousGesture(DragGesture(minimumDistance: 24).onEnded { value in
                guard abs(value.translation.width) > max(48, abs(value.translation.height) * 1.5) else { return }
                let next = direction == .rightToLeft ? value.translation.width > 0 : value.translation.width < 0
                model.state.page = next ? .document : .library
            })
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
                                .accessibilityLabel(text("הרחבה או קיפול של תוכן העניינים", "Expand or collapse outline") + " " + row.heading.title)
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
                        .contextMenu {
                            if model.canChangeNativeChapters, let expanded = model.nativeChapters[row.id] {
                                Button {
                                    model.setNativeChapter(row.id, expanded: !expanded)
                                } label: {
                                    Label(expanded ? text("קיפול הפרק בעורך", "Collapse chapter in editor")
                                        : text("פתיחת הפרק בעורך", "Expand chapter in editor"),
                                        systemImage: expanded ? "chevron.up" : "chevron.down")
                                }
                                .accessibilityIdentifier("pinkha.authoring.chapter.disclosure.\(row.id)")
                            }
                        }
                        .id(row.id)
                    }
                }
                .scrollTargetLayout()
            }
            .scrollPosition(id: $model.state.outlineScrollAnchorID, anchor: .top)
            .onAppear {
                if let id = model.state.outlineScrollAnchorID ?? model.state.lastVisitedBlockID {
                    proxy.scrollTo(id, anchor: .top)
                }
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
    let onOverlayPresented: (() -> Void)?
    let onOverlayDismissed: (() -> Void)?
    let sidebar: Sidebar
    let editor: Editor

    init(sidebarPresented: Binding<Bool>, inspectorPresented: Bool,
         onOverlayPresented: (() -> Void)? = nil, onOverlayDismissed: (() -> Void)? = nil,
         @ViewBuilder sidebar: () -> Sidebar, @ViewBuilder editor: () -> Editor) {
        self._sidebarPresented = sidebarPresented
        self.inspectorPresented = inspectorPresented
        self.onOverlayPresented = onOverlayPresented
        self.onOverlayDismissed = onOverlayDismissed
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
                set: { if !$0, !inspectorPresented { sidebarPresented = false } }
            ), onDismiss: { onOverlayDismissed?() }) {
                sidebar.presentationDetents([.large])
                    .onAppear { onOverlayPresented?() }
            }
        }
    }
}
