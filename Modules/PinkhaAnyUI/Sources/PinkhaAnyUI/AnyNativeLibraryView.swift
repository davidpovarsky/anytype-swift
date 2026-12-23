#if canImport(UIKit) && canImport(SwiftUI)
import Foundation
import SwiftUI
import UniformTypeIdentifiers
import DesignKit
import AnytypeCore
import Assets
import Loc
import PinkhaKit
import PinkhaAnyEngine
import PinkhaAnyIntegration
import PinkhaAnyHost

private struct AnyNativeNameRequest: Identifiable {
    let id = UUID()
    let item: AnyHierarchyItem?
    let kind: PinkhaHierarchyNodeKind
    let parentID: String?
    let isNote: Bool
    var isManaged: Bool = false
}

private struct AnyNativeBookmarkSubmission {
    let typeID: String
    let sourceURL: String
}

private struct AnyNativeNameSubmission {
    let item: AnyHierarchyItem?
    let kind: PinkhaHierarchyNodeKind
    let parentID: String?
    let isNote: Bool
    let title: String
    var bookmark: AnyNativeBookmarkSubmission? = nil
    var isManaged: Bool = false
}

/// One coherent native Space. Its account/session/creators are supplied by the
/// native application owner; this entry point has no Heart object-ID fallback.
public struct AnyNativeLibraryView: View {
    @State private var model: AnyLibraryPresentation
    @State private var path: [AnyNativeLibraryDestination] = []
    @State private var nameRequest: AnyNativeNameRequest?
    @State private var pendingNameSubmission: AnyNativeNameSubmission?
    @State private var editMode: EditMode = .inactive
    @State private var moveItem: AnyHierarchyItem?
    @State private var removeItem: AnyHierarchyItem?
    private let onRequestClose: @MainActor () async -> Void
    private let lifetime: AnyUIPresentationLifetime
    private let onManageMembers: (@MainActor () -> Void)?
    private let onOpenSettings: (@MainActor () -> Void)?

    public init(client: AnyHTTPClient, session: AnyApplicationSession,
                objects: AnyNativeObjectCreator, blocks: AnyNativeBlockCreator,
                capabilities: AnyUIFoundationCapabilities,
                onRequestClose: @escaping @MainActor () async -> Void,
                lifetime: AnyUIPresentationLifetime, recovery: AnyNativeLibraryRecovery,
                onManageMembers: (@MainActor () -> Void)? = nil,
                onOpenSettings: (@MainActor () -> Void)? = nil,
                personalNavigation: AnyNativePersonalNavigationStore? = nil,
                sharedHanlinConversationForDocument: AnyLibraryPresentation.SharedHanlinConversationProvider? = nil) {
        _model = State(initialValue: AnyLibraryPresentation(client: client, session: session,
            objects: objects, blocks: blocks, capabilities: capabilities, lifetime: lifetime, recovery: recovery,
            personalNavigation: personalNavigation,
            sharedHanlinConversationForDocument: sharedHanlinConversationForDocument))
        _path = State(initialValue: recovery.workspace == session.workspace ? recovery.navigation : [])
        self.onRequestClose = onRequestClose; self.lifetime = lifetime
        self.onManageMembers = onManageMembers
        self.onOpenSettings = onOpenSettings
    }

    /// Reuses the workspace owner's actual library instead of creating another
    /// presentation, service set, or ordinary editor cache.
    public init(presentation: AnyLibraryPresentation,
                onRequestClose: @escaping @MainActor () async -> Void,
                onManageMembers: (@MainActor () -> Void)? = nil,
                onOpenSettings: (@MainActor () -> Void)? = nil) {
        _model = State(initialValue: presentation)
        _path = State(initialValue: presentation.recovery.workspace == presentation.session.workspace
            ? presentation.recovery.navigation : [])
        self.onRequestClose = onRequestClose
        self.lifetime = presentation.lifetime
        self.onManageMembers = onManageMembers
        self.onOpenSettings = onOpenSettings
    }

    public var body: some View {
        NavigationStack(path: $path) {
            library(parentID: nil)
                .navigationDestination(for: AnyNativeLibraryDestination.self) { route in
                    switch route {
                    case .folder(let id): library(parentID: id)
                    case .document(let id, let blockID):
                        AnyNativeDocumentEntry(library: model, objectID: id, blockID: blockID) {
                            guard lifetime.isActive, model.isReady, path.last == .document(id, blockID) else { return }
                            path.removeAll()
                        }
                    case .allDocuments: documents(notesOnly: false)
                    case .notes: documents(notesOnly: true)
                    case .bin: bin
                    }
                }
        }
        .environment(\.editMode, $editMode)
        .onChange(of: path) { _, current in
            guard lifetime.isActive else { return }
            do { try model.recovery.replaceNavigation(current, workspace: model.session.workspace) }
            catch { model.message = AnyUIErrorText.describe(error) }
        }
        .task {
            model.onOpenDocument = { id, blockID in path.append(.document(id, blockID)) }
            await model.open()
            routeMiniAppsReturn()
        }
        .task(id: AnyMiniAppsReturnRouter.shared.revision) { routeMiniAppsReturn() }
        .onChange(of: model.isReady) { _, ready in
            if ready { routeMiniAppsReturn() }
            else { suspendMiniAppsReturn() }
        }
        .onDisappear { suspendMiniAppsReturn() }
        .sheet(item: $nameRequest, onDismiss: submitAfterNameDismissal) { request in
            if request.isManaged {
                AnyNativeNameSheet(title: AnyNativeDocumentCopy.text("New server-readable document"),
                    initialValue: "", commit: { title in
                        finishNaming(request, title: title, kind: .writingDocument, isNote: false)
                    }, cancel: { cancelNaming(request) })
            } else if let item = request.item {
                AnyNativeNameSheet(title: AnyNativeDocumentCopy.text("Rename"),
                    initialValue: item.title, commit: { title in
                        finishNaming(request, title: title, kind: request.kind, isNote: request.isNote)
                    }, cancel: { cancelNaming(request) })
            } else {
                AnyNativeCreationSheet(bookmarkTypes: model.bookmarkTypes, commit: { kind, isNote, title in
                    finishNaming(request, title: title, kind: kind, isNote: isNote)
                }, bookmarkCommit: { typeID, sourceURL in
                    finishNaming(request, title: "", kind: .writingDocument, isNote: false,
                        bookmark: .init(typeID: typeID, sourceURL: sourceURL))
                }, cancel: { cancelNaming(request) })
            }
        }
        .sheet(isPresented: Binding(get: { moveItem != nil }, set: { if !$0 { moveItem = nil } })) {
            if let item = moveItem { movePicker(item) }
        }
        .confirmationDialog(AnyNativeDocumentCopy.text("Move to Bin"),
            isPresented: Binding(get: { removeItem != nil }, set: { if !$0 { removeItem = nil } }),
            titleVisibility: .visible) {
                if let item = removeItem {
                    Button(item.kind == .folder ?
                        AnyNativeDocumentCopy.text("Move contents to the parent and remove folder") :
                        AnyNativeDocumentCopy.text("Move to Bin"), role: .destructive) {
                            Task { await model.remove(item) }; removeItem = nil
                        }.accessibilityIdentifier("any-native-bin-confirm-remove")
                }
                Button(AnyNativeDocumentCopy.text("Cancel"), role: .cancel) { removeItem = nil }
            }
        .alert(AnyNativeDocumentCopy.text("Message"),
               isPresented: Binding(get: { model.message != nil }, set: { if !$0 { model.message = nil } })) {
            Button(AnyNativeDocumentCopy.text("OK"), role: .cancel) { model.message = nil }
        } message: { Text(model.message ?? "") }
    }

    private func beginNaming(_ request: AnyNativeNameRequest) {
        guard lifetime.isActive, model.canWrite,
              nameRequest == nil, pendingNameSubmission == nil else { return }
        nameRequest = request
    }

    private func finishNaming(_ request: AnyNativeNameRequest, title: String,
                              kind: PinkhaHierarchyNodeKind, isNote: Bool,
                              bookmark: AnyNativeBookmarkSubmission? = nil) {
        guard nameRequest?.id == request.id else { return }
        guard lifetime.isActive, model.canWrite else {
            pendingNameSubmission = nil
            nameRequest = nil
            return
        }
        pendingNameSubmission = .init(item: request.item, kind: kind,
            parentID: request.parentID, isNote: isNote, title: title, bookmark: bookmark, isManaged: request.isManaged)
        nameRequest = nil
    }

    private func cancelNaming(_ request: AnyNativeNameRequest) {
        guard nameRequest?.id == request.id else { return }
        pendingNameSubmission = nil
        nameRequest = nil
    }

    private func routeMiniAppsReturn() {
        guard lifetime.isActive, model.isReady,
              let objectID = AnyMiniAppsReturnRouter.shared.pendingObject(
                accountID: model.session.workspace.accountID, spaceID: model.session.workspace.spaceID) else { return }
        if path.last != .document(objectID, nil) { path.append(.document(objectID, nil)) }
        AnyMiniAppsReturnRouter.shared.didRoute(accountID: model.session.workspace.accountID,
            spaceID: model.session.workspace.spaceID, objectID: objectID)
    }

    private func suspendMiniAppsReturn() {
        AnyMiniAppsReturnRouter.shared.suspendNavigation(accountID: model.session.workspace.accountID,
            spaceID: model.session.workspace.spaceID)
    }

    private func submitAfterNameDismissal() {
        // Consume once only after SwiftUI reports that the owned sheet closed.
        // Merely requesting dismissal does not finish the presentation transition.
        guard let submission = pendingNameSubmission else { return }
        pendingNameSubmission = nil
        guard lifetime.isActive, model.canWrite else { return }
        Task { @MainActor in
            guard lifetime.isActive, model.canWrite else { return }
            if let item = submission.item {
                await model.rename(item, title: submission.title)
            } else if submission.isManaged {
                await model.createManagedDocument(title: submission.title)
            } else if let bookmark = submission.bookmark {
                await model.createBookmark(typeID: bookmark.typeID, sourceURL: bookmark.sourceURL,
                                           parentID: submission.parentID)
            } else {
                await model.create(title: submission.title, kind: submission.kind,
                                   parentID: submission.parentID, isNote: submission.isNote)
            }
        }
    }

    @ViewBuilder private func library(parentID: String?) -> some View {
        @Bindable var model = model
        Group {
            if model.requiresSetup {
                AnyNativeEmptyState(AnyNativeDocumentCopy.text("Set up writing workspace")) {
                    StandardButton(AnyNativeDocumentCopy.text("Set up"), style: .secondarySmall) {
                        Task { await model.installWorkspace() }
                    }
                    .disabled(model.isLoading)
                    .accessibilityIdentifier("any-native-workspace-setup")
                }
                .frame(maxHeight: .infinity)
            } else if model.isLoading && model.hierarchy == nil {
                AnyNativeLoading().frame(maxHeight: .infinity)
            } else {
                AnyNativePlainList {
                    if !model.searchQuery.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                        AnyNativeSection(AnyNativeDocumentCopy.text("Search results")) {
                            if model.isSearching { AnyNativeLoading() }
                            ForEach(model.searchResults) { item in documentRow(item) }
                            if !model.isSearching && model.searchResults.isEmpty {
                                AnyNativeEmptyState(AnyNativeDocumentCopy.text("No results"))
                            }
                        }
                    } else {
                        if parentID == nil {
                            AnyNativeSection {
                                Button { model.openHome() } label: {
                                    AnyNativeRow(AnyNativeDocumentCopy.text("Home"), icon: .CustomIcons.home)
                                }
                                .buttonStyle(.plain)
                                .disabled(!lifetime.isActive || model.isWorkingWithHome)
                                .accessibilityIdentifier("any-native-open-home")
                                .contextMenu {
                                    Button(AnyNativeDocumentCopy.text("Clear Home document selection")) {
                                        model.unsetHome()
                                    }
                                    .disabled(!lifetime.isActive || model.isWorkingWithHome)
                                    .accessibilityIdentifier("any-native-unset-home")
                                }
                                destinationRow(.allDocuments, title: AnyNativeDocumentCopy.text("All documents"),
                                               icon: .X24.allObjects)
                                destinationRow(.notes, title: AnyNativeDocumentCopy.text("Notes"),
                                               icon: .CustomIcons.document)
                                destinationRow(.bin, title: AnyNativeDocumentCopy.text("Bin"), icon: .X24.bin)
                                    .accessibilityIdentifier("any-native-open-bin")
                            }
                        }
                        AnyNativeSection(parentID == nil ? AnyNativeDocumentCopy.text("Library") : nil) {
                            let items = model.hierarchyPresentation.children(of: parentID)
                            ForEach(items, id: \.objectID) { item in
                                hierarchyRow(item)
                                    .moveDisabled(!editMode.isEditing || !model.canWrite)
                            }
                                // Remove List reordering outside Edit mode so folder drops own the interaction.
                                .onMove(perform: editMode.isEditing && model.canWrite ? { offsets, destination in
                                    guard lifetime.isActive, model.canWrite, editMode.isEditing,
                                          offsets.count == 1, let offset = offsets.first,
                                          items.indices.contains(offset) else { return }
                                    let item = items[offset]
                                    var reordered = items.map(\.objectID)
                                    reordered.move(fromOffsets: offsets, toOffset: destination)
                                    guard let index = reordered.firstIndex(of: item.objectID) else { return }
                                    let before = index + 1 < reordered.count ? reordered[index + 1] : nil
                                    Task { await model.move(objectID: item.objectID, parentID: parentID,
                                                            beforeSiblingID: before) }
                                } : nil)
                            ForEach(model.pendingCreations.filter { $0.plan.parentID == parentID }) { pending in
                                AnyNativeRow(pending.plan.title.isEmpty ? AnyNativeDocumentCopy.text("Untitled") : pending.plan.title,
                                             icon: pending.bookmark != nil ? .X24.bookmark :
                                                (pending.plan.kind == .folder ? .CustomIcons.folder : .CustomIcons.document),
                                             titleColor: .Text.secondary) {
                                    if pending.error == nil { AnyNativeRowProgress() }
                                    else {
                                        StandardButton(AnyNativeDocumentCopy.text("Retry"), style: .secondaryXSmall) {
                                            Task { await model.retryCreation(pending.id) }
                                        }
                                    }
                                }
                                if let error = pending.error { AnyNativeNote(error) }
                            }
                        }
                        if let issues = model.hierarchy?.issues, !issues.isEmpty {
                            AnyNativeNote(AnyNativeDocumentCopy.text("Some items have a folder placement that needs repair."))
                        }
                    }
                }
                .searchable(text: $model.searchQuery, placement: .navigationBarDrawer(displayMode: .always),
                            prompt: AnyNativeDocumentCopy.text("Search documents"))
                .onChange(of: model.searchQuery) { _, _ in model.searchChanged() }
                .refreshable { await model.refresh() }
                .accessibilityIdentifier("any-native-library")
                .accessibilityValue(Text(model.pendingMoves.isEmpty ? "ready" : "saving"))
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color.Background.primary)
        .anyNativeScreenTitle(parentID.flatMap { model.hierarchyPresentation.itemsByID[$0]?.title } ??
                              AnyNativeDocumentCopy.text("Library"))
        .toolbar {
            if parentID == nil {
                ToolbarItem(placement: .topBarLeading) {
                    Button {
                        Task { lifetime.revoke(); await lifetime.drain(); await onRequestClose() }
                    } label: { AnyNativeBarText(AnyNativeDocumentCopy.text("Spaces")) }.accessibilityIdentifier("any-native-close-workspace")
                }
            }
            ToolbarItemGroup(placement: .topBarTrailing) {
                if parentID == nil, let onOpenSettings {
                    Button(action: onOpenSettings) { AnyNativeBarIcon(.X24.spaceSettings) }
                        .accessibilityLabel(Text(AnyNativeDocumentCopy.text("Settings")))
                        .accessibilityIdentifier("pinkha.native.settings")
                        .disabled(!lifetime.isActive)
                }
                if let onManageMembers {
                    Button(action: onManageMembers) { AnyNativeBarIcon(.X24.member) }
                        .accessibilityLabel(Text(AnyNativeDocumentCopy.text("Members and invitations")))
                        .accessibilityIdentifier("any-native-members")
                        .disabled(!lifetime.isActive)
                }
                if model.hierarchy != nil {
                    EditButton().disabled(!model.canWrite)
                    Button {
                        beginNaming(.init(item: nil, kind: .writingDocument,
                                          parentID: parentID, isNote: false))
                    } label: { AnyNativeBarIcon(.X24.plus) }
                        .disabled(!model.canWrite || nameRequest != nil || pendingNameSubmission != nil)
                        .accessibilityLabel(Text(AnyNativeDocumentCopy.text("Create")))
                        .accessibilityIdentifier("any-native-create-menu")
                }
            }
        }
    }

    private func destinationRow(_ destination: AnyNativeLibraryDestination, title: String,
                                icon: ImageAsset) -> some View {
        // A NavigationLink in a List adds the system chevron and selection style.
        Button { path.append(destination) } label: {
            AnyNativeRow(title, icon: icon) { AnyNativeDisclosureIndicator() }
        }
        .buttonStyle(.plain)
    }

    private func hierarchyRow(_ item: AnyHierarchyPresentationItem) -> some View {
        AnyNativeHierarchyDropRow(session: model.session, canDrop: { sourceID in
            canDropHierarchy(sourceID, onto: item.objectID)
        }, performDrop: { sourceID in
            Task { @MainActor in
                guard canDropHierarchy(sourceID, onto: item.objectID),
                      let destination = model.hierarchy?.itemsByID[item.objectID] else { return }
                await model.move(objectID: sourceID,
                    parentID: destination.kind == .folder ? destination.objectID : destination.parentID,
                    beforeSiblingID: destination.kind == .folder ? nil : destination.objectID)
            }
        }) {
            HStack(spacing: 0) {
                Button {
                    path.append(item.kind == .folder ? .folder(item.objectID) : .document(item.objectID, nil))
                } label: {
                    HStack(spacing: 12) {
                        AnyNativeRowIcon(item.kind == .folder ? .CustomIcons.folder : .CustomIcons.document)
                        AnytypeText(item.title.isEmpty ? AnyNativeDocumentCopy.text("Untitled") : item.title,
                                    style: .previewTitle1Regular)
                            .foregroundStyle(Color.Text.primary)
                            .lineLimit(1)
                        Spacer(minLength: 0)
                        if item.isPending || model.pendingMoves.contains(item.objectID) { AnyNativeRowProgress() }
                        if item.kind == .folder { AnyNativeDisclosureIndicator() }
                    }
                    .frame(minHeight: 52)
                    .fixTappableArea()
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("any-native-hierarchy-row-\(item.objectID)")
                .contextMenu { hierarchyActions(item) }

                Menu { hierarchyActions(item) } label: {
                    AnyNativeMoreIcon()
                }
                .buttonStyle(.plain)
                .accessibilityLabel(AnyNativeDocumentCopy.text("Item actions"))
                .accessibilityIdentifier("any-native-hierarchy-actions-\(item.objectID)")

                if model.canWrite && !editMode.isEditing {
                    AnyNativeHierarchyDragHandle(session: model.session, objectID: item.objectID,
                        title: item.title.isEmpty ? AnyNativeDocumentCopy.text("Untitled") : item.title,
                        canDrag: { lifetime.isActive && model.canWrite && !editMode.isEditing
                            && !model.pendingMoves.contains(item.objectID) })
                        .frame(width: 44, height: 44)
                }
            }
            .anyNativeDivider()
            .padding(.horizontal, 16)
        }
    }

    @ViewBuilder
    private func hierarchyActions(_ item: AnyHierarchyPresentationItem) -> some View {
        if item.kind == .writingDocument {
            Button(AnyNativeDocumentCopy.text("Set as Home document"), systemImage: "house") {
                model.setHome(documentID: item.objectID)
            }
            .disabled(!lifetime.isActive || model.isWorkingWithHome)
            .accessibilityIdentifier("any-native-set-home")
        }
        Button(AnyNativeDocumentCopy.text("Rename"), systemImage: "pencil") {
            beginNaming(.init(item: item.native, kind: item.kind, parentID: item.parentID, isNote: false))
        }.disabled(!model.canWrite)
        Button(AnyNativeDocumentCopy.text("Move"), systemImage: "folder") { moveItem = item.native }
            .disabled(!model.canWrite)
            .accessibilityIdentifier("any-native-hierarchy-move")
        Button(AnyNativeDocumentCopy.text("Move to Bin"), systemImage: "trash", role: .destructive) {
            removeItem = item.native
        }.disabled(!model.canWrite)
            .accessibilityIdentifier("any-native-hierarchy-archive")
    }

    private func canDropHierarchy(_ sourceID: String, onto destinationID: String) -> Bool {
        lifetime.isActive && model.canWrite && !editMode.isEditing && sourceID != destinationID
            && !model.pendingMoves.contains(sourceID)
            && model.hierarchy?.itemsByID[sourceID] != nil
            && model.hierarchy?.itemsByID[destinationID] != nil
    }

    private func documents(notesOnly: Bool) -> some View {
        AnyNativePlainList {
            if !notesOnly && model.managedDocumentsAvailable && model.canWrite {
                AnyNativeSection {
                    if model.pendingManagedDocument != nil {
                        Button { Task { await model.retryManagedDocument() } } label: {
                            AnyNativeRow(AnyNativeDocumentCopy.text("Retry the same document creation"),
                                         icon: .X24.replace)
                        }.buttonStyle(.plain).disabled(model.isCreatingManagedDocument)
                    } else {
                        Button {
                            beginNaming(.init(item: nil, kind: .writingDocument, parentID: nil, isNote: false, isManaged: true))
                        } label: {
                            AnyNativeRow(AnyNativeDocumentCopy.text("New document without end-to-end encryption"),
                                         icon: .X24.plus)
                        }.buttonStyle(.plain).disabled(model.isCreatingManagedDocument || nameRequest != nil || pendingNameSubmission != nil)
                            .accessibilityIdentifier("any-native-create-managed-document")
                    }
                    AnyNativeNote(AnyNativeDocumentCopy.text("The server can read the document content. Access permissions remain in effect."))
                }
            }
            ForEach(model.allDocuments.filter { !notesOnly || $0.isNote }) { item in documentRow(item) }
        }
            .anyNativeScreenTitle(notesOnly ? AnyNativeDocumentCopy.text("Notes") :
                                              AnyNativeDocumentCopy.text("All documents"))
            .task(id: model.isReady) { if !notesOnly { await model.checkManagedDocumentsAvailability() } }
            .refreshable { await model.refresh(); if !notesOnly { await model.checkManagedDocumentsAvailability() } }
    }

    private var bin: some View {
        AnyNativePlainList {
            if model.isLoadingBin && model.binItems.isEmpty { AnyNativeLoading() }
            if model.binReadFailed {
                AnyNativeEmptyState(AnyNativeDocumentCopy.text("Couldn't load the Bin."), isError: true) {
                    StandardButton(AnyNativeDocumentCopy.text("Retry"), style: .secondarySmall) {
                        Task { await model.refreshBin() }
                    }
                    .disabled(!lifetime.isActive || model.isLoadingBin)
                    .accessibilityIdentifier("any-native-bin-retry")
                }
                .accessibilityElement(children: .contain)
                .accessibilityIdentifier("any-native-bin-read-failure")
            }
            ForEach(model.binItems) { item in
                AnyNativeObjectRow(item.title.isEmpty ? AnyNativeDocumentCopy.text("Untitled") : item.title,
                                   icon: item.isFolder ? .CustomIcons.folder : .CustomIcons.document) {
                    if model.pendingRestores.contains(item.id) {
                        AnyNativeRowProgress()
                    } else {
                        StandardButton(AnyNativeDocumentCopy.text("Restore"), style: .secondaryXSmall) {
                            Task { await model.restoreFromBin(objectID: item.id) }
                        }
                        .disabled(!lifetime.isActive || !model.canWrite)
                        .accessibilityIdentifier("any-native-bin-restore-" + item.id)
                    }
                }
                .accessibilityElement(children: .contain)
                .accessibilityIdentifier("any-native-bin-item-" + item.id)
            }
            if !model.isLoadingBin && !model.binReadFailed && model.binItems.isEmpty {
                AnyNativeEmptyState(AnyNativeDocumentCopy.text("The Bin is empty"))
                    .accessibilityIdentifier("any-native-bin-empty")
            }
        }
        .anyNativeScreenTitle(AnyNativeDocumentCopy.text("Bin"))
        .accessibilityIdentifier("any-native-bin")
        .task(id: model.isReady) { if model.isReady { await model.refreshBin() } }
        .refreshable { await model.refreshBin() }
    }

    private func documentRow(_ item: AnyLibraryDocument) -> some View {
        Button { path.append(.document(item.id, nil)) } label: {
            AnyNativeObjectRow(item.title.isEmpty ? AnyNativeDocumentCopy.text("Untitled") : item.title,
                               description: item.snippet, icon: .CustomIcons.document)
        }
        .buttonStyle(.plain)
        .contextMenu {
            Button(AnyNativeDocumentCopy.text("Set as Home document"), systemImage: "house") {
                model.setHome(documentID: item.id)
            }
            .disabled(!lifetime.isActive || model.isWorkingWithHome)
            .accessibilityIdentifier("any-native-set-home")
        }
    }

    private func movePicker(_ item: AnyHierarchyItem) -> some View {
        NavigationStack {
            AnyNativePlainList {
                Button {
                    moveItem = nil
                    Task { await model.move(objectID: item.objectID, parentID: nil) }
                } label: { AnyNativeRow(AnyNativeDocumentCopy.text("Library root"), icon: .CustomIcons.library) }
                    .buttonStyle(.plain)
                ForEach(model.hierarchy?.items.filter { $0.kind == .folder && $0.objectID != item.objectID } ?? [],
                        id: \.objectID) { folder in
                    Button {
                        moveItem = nil
                        Task { await model.move(objectID: item.objectID, parentID: folder.objectID) }
                    } label: { AnyNativeRow(folder.title, icon: .CustomIcons.folder) }
                        .buttonStyle(.plain)
                }
            }
            .anyNativeScreenTitle(AnyNativeDocumentCopy.text("Move to folder"))
            .toolbar { ToolbarItem(placement: .topBarLeading) {
                Button { moveItem = nil } label: { AnyNativeBarText(AnyNativeDocumentCopy.text("Cancel")) }
            }}
        }
        .presentationDragIndicator(.visible)
    }
}

private struct AnyNativeDocumentEntry: View {
    let library: AnyLibraryPresentation
    let objectID: String
    let blockID: String?
    let onOpenLibrary: () -> Void
    @State private var presentation: AnyDocumentPresentation?
    @State private var error: String?
    @State private var didReveal = false

    var body: some View {
        Group {
            if let presentation {
                AnyNativeDocumentView(presentation: presentation, onOpenLibrary: onOpenLibrary)
                    .task(id: presentation.contentRevision) {
                        await Task.yield()
                        guard !Task.isCancelled else { return }
                        reveal(presentation)
                    }
            } else if let error {
                AnyNativeEmptyState(AnyNativeDocumentCopy.text("Unable to open document"),
                                    subtitle: error, isError: true)
            } else { AnyNativeLoading() }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color.Background.primary)
        .task(id: library.isReady ? objectID : "") {
            guard library.isReady else { return }
            error = nil
            do { presentation = try library.document(objectID) }
            catch { self.error = AnyUIErrorText.describe(error) }
        }
    }

    private func reveal(_ presentation: AnyDocumentPresentation) {
        guard !didReveal, let blockID, let surface = presentation.surface else { return }
        let present = presentation.blocksLegacyStructuralAccess
            ? presentation.structuralEditor?.read?.block(blockID) != nil
            : presentation.read?.snapshot.depthFirstIDs.contains(blockID) == true
        guard present else { return }
        surface.reveal(blockID: blockID, selection: nil)
        didReveal = surface.isBlockVisible(blockID)
    }
}

private enum AnyNativeCreationKind: Hashable {
    case document, note, folder, bookmarkTypes, bookmarkURL(String)
}

private struct AnyNativeCreationSheet: View {
    let bookmarkTypes: [AnyNativePropertyOwner]
    let commit: (PinkhaHierarchyNodeKind, Bool, String) -> Void
    let bookmarkCommit: (String, String) -> Void
    let cancel: () -> Void
    @State private var path: [AnyNativeCreationKind] = []

    var body: some View {
        NavigationStack(path: $path) {
            AnyNativePlainList {
                Button {
                    path.append(.document)
                } label: { AnyNativeRow(AnyNativeDocumentCopy.text("New document"), icon: .CustomIcons.document) }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("any-native-new-document")
                Button {
                    path.append(.note)
                } label: { AnyNativeRow(AnyNativeDocumentCopy.text("New Note"), icon: .X24.edit) }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("any-native-new-note")
                Button {
                    path.append(.folder)
                } label: { AnyNativeRow(AnyNativeDocumentCopy.text("New folder"), icon: .CustomIcons.folder) }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("any-native-new-folder")
                Button {
                    if let only = bookmarkTypes.first, bookmarkTypes.count == 1 {
                        path.append(.bookmarkURL(only.id))
                    } else { path.append(.bookmarkTypes) }
                } label: { AnyNativeRow(AnyNativeDocumentCopy.text("New bookmark"), icon: .X24.bookmark) }
                    .buttonStyle(.plain)
                    .disabled(bookmarkTypes.isEmpty)
                    .accessibilityIdentifier("any-native-new-bookmark")
                if bookmarkTypes.isEmpty {
                    AnyNativeNote(AnyNativeDocumentCopy.text("Bookmark creation is unavailable in this Space."))
                }
            }
            .anyNativeScreenTitle(AnyNativeDocumentCopy.text("Create"))
            .toolbar {
                if path.isEmpty {
                    ToolbarItem(placement: .topBarLeading) {
                        Button(action: cancel) { AnyNativeBarText(AnyNativeDocumentCopy.text("Cancel")) }
                    }
                }
            }
            .navigationDestination(for: AnyNativeCreationKind.self) { choice in
                switch choice {
                case .document, .note, .folder:
                    AnyNativeNameForm(title: AnyNativeDocumentCopy.text("Create"), initialValue: "",
                        commit: { title in
                            commit(choice == .folder ? .folder : .writingDocument, choice == .note, title)
                        }, cancel: cancel)
                case .bookmarkTypes:
                    AnyNativePlainList {
                        ForEach(bookmarkTypes) { type in
                            Button { path.append(.bookmarkURL(type.id)) } label: {
                                AnyNativeRow(type.name, icon: .X24.bookmark)
                            }
                            .buttonStyle(.plain)
                            .accessibilityIdentifier("any-native-bookmark-type-" + type.id)
                        }
                    }
                    .anyNativeScreenTitle(AnyNativeDocumentCopy.text("Bookmark type"))
                case .bookmarkURL(let typeID):
                    AnyNativeBookmarkURLForm(commit: { value in bookmarkCommit(typeID, value) }, cancel: cancel)
                }
            }
        }
        .presentationDetents([.medium])
        .presentationDragIndicator(.visible)
    }
}

private struct AnyNativeBookmarkURLForm: View {
    let commit: (String) -> Void
    let cancel: () -> Void
    @State private var value = ""
    @State private var submitted = false
    @State private var invalidURL = false
    @FocusState private var focused: Bool

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 0) {
                AnytypeTextField(placeholder: Loc.Set.Bookmark.Create.placeholder,
                                 font: .uxBodyRegular, text: $value)
                    .foregroundStyle(Color.Text.primary)
                    .keyboardType(.URL)
                    .autocorrectionDisabled()
                    .textInputAutocapitalization(.never)
                    .submitLabel(.done)
                    .focused($focused)
                    .accessibilityLabel(Loc.Set.Bookmark.Create.placeholder)
                    .accessibilityIdentifier("any-native-bookmark-url-input")
                    .onSubmit(submit)
                Spacer(minLength: 8)
                Button(Loc.create, action: submit)
                    .font(AnytypeFontBuilder.font(anytypeFont: .uxBodyRegular))
                    .foregroundStyle(isDisabled ? Color.Text.tertiary : Color.Control.accent100)
                    .disabled(isDisabled)
                    .accessibilityIdentifier("any-native-bookmark-create")
            }
            .padding(.horizontal, 20)
            .frame(minHeight: 48)
            Spacer().frame(height: 12)
        }
        .background(Color.Background.secondary)
        .anyNativeScreenTitle(AnyNativeDocumentCopy.text("New bookmark"))
        .toolbar {
            ToolbarItem(placement: .topBarLeading) {
                Button { focused = false; cancel() } label: {
                    AnyNativeBarText(AnyNativeDocumentCopy.text("Cancel"))
                }
            }
        }
        .alert(Loc.Set.Bookmark.Error.message, isPresented: $invalidURL) {
            Button(AnyNativeDocumentCopy.text("OK"), role: .cancel) {}
        }
        .task { focused = true }
    }

    private var isDisabled: Bool { value.isEmpty || submitted }

    private func submit() {
        guard !isDisabled else { return }
        guard let url = AnytypeURL(string: value),
              AnyNativeBookmarkCreationBinding.websiteURL(url.absoluteString) != nil else {
            invalidURL = true; return
        }
        submitted = true; focused = false
        commit(url.absoluteString)
    }
}

private struct AnyNativeNameSheet: View {
    let title: String
    let initialValue: String
    let commit: (String) -> Void
    let cancel: () -> Void

    var body: some View {
        NavigationStack {
            AnyNativeNameForm(title: title, initialValue: initialValue, commit: commit, cancel: cancel)
        }
        .presentationDetents([.medium])
        .presentationDragIndicator(.visible)
    }
}

private struct AnyNativeNameForm: View {
    let title: String
    let commit: (String) -> Void
    let cancel: () -> Void
    @State private var value: String
    @FocusState private var focused: Bool

    init(title: String, initialValue: String, commit: @escaping (String) -> Void,
         cancel: @escaping () -> Void) {
        self.title = title; self.commit = commit; self.cancel = cancel
        _value = State(initialValue: initialValue)
    }

    var body: some View {
        VStack(spacing: 0) {
            AnyNativeTextFieldRow(AnyNativeDocumentCopy.text("Title"), text: $value, axis: .vertical)
                .focused($focused)
                .accessibilityIdentifier("any-native-name-input")
            Spacer(minLength: 0)
        }
        .background(Color.Background.secondary)
        .anyNativeScreenTitle(title)
        .toolbar {
            ToolbarItem(placement: .topBarLeading) {
                Button {
                    focused = false
                    cancel()
                } label: { AnyNativeBarText(AnyNativeDocumentCopy.text("Cancel")) }
            }
            ToolbarItem(placement: .topBarTrailing) {
                Button {
                    focused = false
                    commit(value)
                } label: { AnyNativeBarText(AnyNativeDocumentCopy.text("Save")) }.disabled(value.utf8.count > 4096 || value.contains("\0"))
                    .accessibilityIdentifier("any-native-name-confirm")
            }
        }
        .task { focused = true }
    }
}
#endif
