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
    @Published private(set) var tasks: [PinkhaNativeSidebarItems.TaskItem] = []
    @Published private(set) var attachments: [PinkhaNativeSidebarItems.AttachmentItem] = []
    @Published private(set) var links: [PinkhaNativeSidebarItems.LinkItem] = []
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
    private var taskBlockIDs: Set<String> = []
    private var attachmentBlockIDs: Set<String> = []
    private var linkBlockIDs: Set<String> = []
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
                case .general, .children, .block, .details, .permissions, .unhandled: return true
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
                "הפריט אינו מוצג כרגע בעורך. פתח את הפרק המקופל ונסה שוב.",
                "This item is not currently visible in the editor. Expand its folded chapter and try again.")
            return
        }
        error = nil
        state.lastVisitedBlockID = blockID
        activeHeadingID = outline?.rows.contains(where: { $0.id == blockID }) == true
            ? blockID : headingByBlockID[blockID]
        jump(blockID)
    }

    func rememberFacetScrollAnchor(_ blockID: String?, facet: PinkhaSidebarDocumentFacet) {
        guard observing, isCurrent(), document.isOpened else { return }
        let liveIDs: Set<String>
        switch facet {
        case .outline: return
        case .tasks: liveIDs = taskBlockIDs
        case .attachments: liveIDs = attachmentBlockIDs
        case .links: liveIDs = linkBlockIDs
        }
        var updated = state
        updated.rememberFacetScrollAnchor(blockID, facet: facet, liveBlockIDs: liveIDs)
        if updated != state { state = updated }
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
        nativeChapters = [:]; tasks = []; attachments = []; links = []
        taskBlockIDs = []; attachmentBlockIDs = []; linkBlockIDs = []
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
            rows = []; nativeChapters = [:]; tasks = []; attachments = []; links = []
            taskBlockIDs = []; attachmentBlockIDs = []; linkBlockIDs = []
            outline = nil; orderedBlockIDs = []; headingByBlockID = [:]; activeHeadingID = nil
            self.error = PinkhaAuthoringMessages.message(for: error)
            return
        }
        orderedBlockIDs = blocks.map(\.id)
        let items = PinkhaNativeSidebarItems(blocks: blocks, linkLabel: { link in
            // Use the same cached details and display rules as the original link
            // block. The existing document sync stream refreshes these labels.
            guard let details = document.detailsStorage.get(id: link.targetBlockID) else { return nil }
            let state = BlockLinkState(details: details, blockLink: link)
            return .init(title: state.titleText, archived: state.archived, deleted: state.deleted)
        }) { targetID in
            document.targetFileDetails(targetObjectId: targetID)?.name
        }
        taskBlockIDs = Set(items.tasks.map(\.id))
        attachmentBlockIDs = Set(items.attachments.map(\.id))
        linkBlockIDs = Set(items.links.map(\.id))
        if tasks != items.tasks { tasks = items.tasks }
        if attachments != items.attachments { attachments = items.attachments }
        if links != items.links { links = items.links }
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
            reconciled.reconcile(liveHeadingIDs: headingIDs, liveBlockIDs: Set(orderedBlockIDs),
                liveTaskIDs: taskBlockIDs, liveAttachmentIDs: attachmentBlockIDs, liveLinkIDs: linkBlockIDs)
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
    @FocusState private var keyboardFocusedID: String?
    @Namespace private var rotorNamespace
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
                else { documentContents }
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
        .onChange(of: model.state.page) { _, _ in keyboardFocusedID = nil }
        .onChange(of: model.state.documentFacet) { _, _ in keyboardFocusedID = nil }
        .onDisappear { keyboardFocusedID = nil }
    }

    private var documentContents: some View {
        VStack(spacing: 0) {
            Picker(text("תוכן המסמך", "Document contents"), selection: $model.state.documentFacet) {
                Text(text("כותרות", "Outline")).tag(PinkhaSidebarDocumentFacet.outline)
                Text(text("משימות", "Tasks")).tag(PinkhaSidebarDocumentFacet.tasks)
                Text(text("קבצים", "Files")).tag(PinkhaSidebarDocumentFacet.attachments)
                Text(text("קישורים", "Links")).tag(PinkhaSidebarDocumentFacet.links)
            }
            .pickerStyle(.segmented)
            .padding(.horizontal, 12)
            .padding(.bottom, 8)
            .accessibilityIdentifier("pinkha.authoring.sidebar.documentFacet")

            switch model.state.documentFacet {
            case .outline: outline
            case .tasks: tasks
            case .attachments: attachments
            case .links: links
            }
        }
    }

    private var tasks: some View {
        let items = model.tasks.map { item in
            PinkhaSidebarNavigationItem(id: item.id, label: item.text.isEmpty ? Loc.untitled : item.text)
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    facetStatus(isEmpty: model.tasks.isEmpty,
                        empty: text("משימות המסמך יופיעו כאן", "Document tasks appear here"))
                    ForEach(model.tasks) { item in
                        Button { model.navigate(item.id) } label: {
                            HStack(spacing: 10) {
                                Image(systemName: item.isChecked ? "checkmark.square" : "square")
                                    .frame(width: 24)
                                    .accessibilityHidden(true)
                                AnytypeText(item.text.isEmpty ? Loc.untitled : item.text, style: .previewTitle2Medium)
                                    .multilineTextAlignment(.leading)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                            }
                            .foregroundStyle(Color.Text.primary)
                            .frame(minHeight: 44)
                            .padding(.horizontal, 16)
                            .padding(.vertical, 4)
                            .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .accessibilityValue(item.isChecked
                            ? text("הושלמה", "Completed") : text("לא הושלמה", "Not completed"))
                        .accessibilityHint(text("מעבר למשימה בעורך", "Go to task in editor"))
                        .accessibilityIdentifier("pinkha.authoring.task.\(item.id)")
                        .pinkhaSidebarKeyboardRow(id: item.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                            proxy.scrollTo($0, anchor: .center)
                        }
                        .accessibilityRotorEntry(id: item.id, in: rotorNamespace)
                        .id(item.id)
                    }
                }
                .scrollTargetLayout()
            }
            .scrollPosition(id: Binding(
                get: { model.state.taskScrollAnchorID },
                set: { model.rememberFacetScrollAnchor($0, facet: .tasks) }
            ), anchor: .top)
            .onAppear {
                if let id = model.state.taskScrollAnchorID { proxy.scrollTo(id, anchor: .top) }
            }
            .pinkhaSidebarRotor(text("משימות המסמך", "Document tasks"), items: items, namespace: rotorNamespace) {
                proxy.scrollTo($0, anchor: .center)
            }
        }
    }

    private var attachments: some View {
        let items = model.attachments.map { item in
            PinkhaSidebarNavigationItem(id: item.id, label: attachmentTitle(item))
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    facetStatus(isEmpty: model.attachments.isEmpty,
                        empty: text("קובצי המסמך יופיעו כאן", "Document files appear here"))
                    ForEach(model.attachments) { item in
                        Button { model.navigate(item.id) } label: {
                            HStack(spacing: 10) {
                                Image(systemName: attachmentIcon(item.contentType))
                                    .frame(width: 24)
                                    .accessibilityHidden(true)
                                VStack(alignment: .leading, spacing: 3) {
                                    AnytypeText(attachmentTitle(item), style: .previewTitle2Medium)
                                        .foregroundStyle(Color.Text.primary)
                                    if let status = attachmentStatus(item.state) {
                                        Text(status).font(.caption).foregroundStyle(Color.Text.secondary)
                                    }
                                }
                                .multilineTextAlignment(.leading)
                                .frame(maxWidth: .infinity, alignment: .leading)
                            }
                            .frame(minHeight: 44)
                            .padding(.horizontal, 16)
                            .padding(.vertical, 4)
                            .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .accessibilityHint(text("מעבר לקובץ בעורך", "Go to file in editor"))
                        .accessibilityIdentifier("pinkha.authoring.attachment.\(item.id)")
                        .pinkhaSidebarKeyboardRow(id: item.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                            proxy.scrollTo($0, anchor: .center)
                        }
                        .accessibilityRotorEntry(id: item.id, in: rotorNamespace)
                        .id(item.id)
                    }
                }
                .scrollTargetLayout()
            }
            .scrollPosition(id: Binding(
                get: { model.state.attachmentScrollAnchorID },
                set: { model.rememberFacetScrollAnchor($0, facet: .attachments) }
            ), anchor: .top)
            .onAppear {
                if let id = model.state.attachmentScrollAnchorID { proxy.scrollTo(id, anchor: .top) }
            }
            .pinkhaSidebarRotor(text("קובצי המסמך", "Document files"), items: items, namespace: rotorNamespace) {
                proxy.scrollTo($0, anchor: .center)
            }
        }
    }

    private var links: some View {
        let items = model.links.map { item in
            PinkhaSidebarNavigationItem(id: item.id, label: linkAccessibilityLabel(item))
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    facetStatus(isEmpty: model.links.isEmpty,
                        empty: text("קישורי המסמך יופיעו כאן", "Document links appear here"))
                    ForEach(model.links) { item in
                        Button { model.navigate(item.id) } label: {
                            HStack(spacing: 10) {
                                Image(systemName: "link")
                                    .frame(width: 24)
                                    .accessibilityHidden(true)
                                VStack(alignment: .leading, spacing: 3) {
                                    AnytypeText(linkTitle(item), style: .previewTitle2Medium)
                                        .foregroundStyle(item.targetState == .available
                                            ? Color.Text.primary : Color.Text.secondary)
                                    if let status = linkStatus(item.targetState) {
                                        Text(status).font(.caption).foregroundStyle(Color.Text.secondary)
                                    }
                                }
                                .multilineTextAlignment(.leading)
                                .frame(maxWidth: .infinity, alignment: .leading)
                            }
                            .frame(minHeight: 44)
                            .padding(.horizontal, 16)
                            .padding(.vertical, 4)
                            .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .accessibilityLabel(linkAccessibilityLabel(item))
                        .accessibilityHint(text("מעבר לבלוק הקישור בעורך", "Go to link block in editor"))
                        .accessibilityIdentifier("pinkha.authoring.link.\(item.id)")
                        .pinkhaSidebarKeyboardRow(id: item.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                            proxy.scrollTo($0, anchor: .center)
                        }
                        .accessibilityRotorEntry(id: item.id, in: rotorNamespace)
                        .id(item.id)
                    }
                }
                .scrollTargetLayout()
            }
            .scrollPosition(id: Binding(
                get: { model.state.linkScrollAnchorID },
                set: { model.rememberFacetScrollAnchor($0, facet: .links) }
            ), anchor: .top)
            .onAppear {
                if let id = model.state.linkScrollAnchorID { proxy.scrollTo(id, anchor: .top) }
            }
            .pinkhaSidebarRotor(text("קישורי המסמך", "Document links"), items: items, namespace: rotorNamespace) {
                proxy.scrollTo($0, anchor: .center)
            }
        }
    }

    private func linkTitle(_ item: PinkhaNativeSidebarItems.LinkItem) -> String {
        item.title ?? text("קישור", "Link")
    }

    private func linkStatus(_ state: PinkhaNativeSidebarItems.LinkItem.TargetState) -> String? {
        switch state {
        case .empty: return text("לא נבחר יעד", "No target selected")
        case .unavailable: return text("פרטי היעד אינם זמינים", "Target details unavailable")
        case .archived: return text("היעד בארכיון", "Target is archived")
        case .deleted: return text("היעד נמחק", "Target is deleted")
        case .available: return nil
        }
    }

    private func linkAccessibilityLabel(_ item: PinkhaNativeSidebarItems.LinkItem) -> String {
        [linkTitle(item), linkStatus(item.targetState)].compactMap { $0 }.joined(separator: ", ")
    }

    @ViewBuilder
    private func facetStatus(isEmpty: Bool, empty: String) -> some View {
        if let error = model.error {
            Text(error).foregroundStyle(Color.Text.secondary).padding()
        } else if isEmpty {
            Text(empty).foregroundStyle(Color.Text.secondary).padding()
        }
    }

    private func attachmentTitle(_ item: PinkhaNativeSidebarItems.AttachmentItem) -> String {
        if let name = item.name, !name.isEmpty { return name }
        switch item.contentType {
        case .image: return text("תמונה", "Image")
        case .video: return text("וידאו", "Video")
        case .audio: return text("שמע", "Audio")
        case .file, .none: return text("קובץ", "File")
        }
    }

    private func attachmentIcon(_ type: FileContentType) -> String {
        switch type {
        case .image: return "photo"
        case .video: return "video"
        case .audio: return "waveform"
        case .file, .none: return "doc"
        }
    }

    private func attachmentStatus(_ state: BlockFileState) -> String? {
        switch state {
        case .empty: return Loc.Content.File.upload
        case .uploading: return Loc.Content.Common.uploading
        case .error: return Loc.Content.Common.error
        case .done: return nil
        }
    }

    private var outline: some View {
        let items = model.rows.map { PinkhaSidebarNavigationItem(id: $0.id, label: $0.heading.title) }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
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
                                .accessibilityValue(model.state.collapsedHeadingIDs.contains(row.id)
                                    ? text("מקופל", "Collapsed") : text("מורחב", "Expanded"))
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
                            .accessibilityAddTraits(.isHeader)
                            .pinkhaSidebarKeyboardRow(id: row.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                                proxy.scrollTo($0, anchor: .center)
                            }
                            .accessibilityRotorEntry(id: row.id, in: rotorNamespace)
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
            .pinkhaSidebarRotor(text("כותרות המסמך", "Document headings"), items: items, namespace: rotorNamespace) {
                proxy.scrollTo($0, anchor: .center)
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
