import Foundation
import Observation
import SwiftUI
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyUI

/// A verified locator for one signed managed document. The logical UUID is
/// supplied by the native creation contract; no host generates a replacement.
public struct AnyNativeManagedDocumentIdentity: Equatable, Sendable {
    public let logicalID: UUID
    public let objectID: String
    public let accountID: String
    public let spaceID: String
    public let generation: UUID

    static func decode(_ data: Data, objectID: String,
                       expectedLogicalID: UUID?,
                       scope: AnyManagedDocumentTransport.Scope) throws -> Self {
        struct NativeIdentity: Decodable {
            let contract: String
            let objectId: String
            let logicalId: String
            let fingerprint: String
        }
        guard data.count <= 65_536 else { throw AnyEngineError.readLimit }
        let value = try JSONDecoder().decode(NativeIdentity.self, from: data)
        guard value.contract == "pinkha-managed-document-creation-v2",
              value.objectId.utf8.elementsEqual(objectID.utf8),
              let logicalID = UUID(uuidString: value.logicalId),
              logicalID.uuidString.lowercased().utf8.elementsEqual(value.logicalId.utf8),
              logicalID != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0)),
              expectedLogicalID.map({ $0 == logicalID }) ?? true,
              value.fingerprint.utf8.count == 64,
              value.fingerprint.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else {
            throw AnyHostError.invalidDocument("managed logical identity")
        }
        return .init(logicalID: logicalID, objectID: objectID,
                     accountID: scope.accountID, spaceID: scope.spaceID,
                     generation: scope.generation)
    }
}

/// UI observations only. A saved state has the current Any-native editor's verified
/// native readback semantics; this does not assert delivery to another device.
public enum AnyNativeManagedEditorEvent: Equatable {
    case opened(AnyNativeManagedDocumentIdentity)
    case selectionChanged(blockIDs: [String], range: NSRange)
    case writeStateChanged(AnyEditorWriteState, nativeVersion: String?)
    case closed(AnyNativeManagedDocumentIdentity)
}

/// Borrows the mounted workspace and existing Pinkha Any-native editor. This
/// is not the historical Anytype EditorPage renderer. It starts no runtime,
/// creates no account/session/store, and never closes the parent owner.
@MainActor @Observable
public final class AnyNativeManagedDocumentMount: Sendable {
    public let id = UUID()
    public let identity: AnyNativeManagedDocumentIdentity
    public private(set) var presentation: AnyDocumentPresentation?
    public private(set) var isClosed = false
    public var onEvent: (@MainActor (AnyNativeManagedEditorEvent) -> Void)?
    public var onOpenDocument: (@MainActor (String, String?) -> Void)?

    @ObservationIgnored let workspace: AnyNativeManagedWorkspace
    @ObservationIgnored private let library: AnyLibraryPresentation
    @ObservationIgnored private var registration: UUID?
    @ObservationIgnored private var closeTask: Task<Void, Never>?
    @ObservationIgnored private var openedWasPublished = false

    private init(workspace: AnyNativeManagedWorkspace,
                 library: AnyLibraryPresentation,
                 identity: AnyNativeManagedDocumentIdentity) throws {
        self.workspace = workspace
        self.library = library
        self.identity = identity
        let editor = try library.makeHostedDocument(identity.objectID)
        self.presentation = editor
        // The original workspace retains this child through teardown. Dropping
        // a SwiftUI value cannot abandon an editor with pending native work.
        registration = try workspace.register(
            revoke: { self.requestClose() },
            drain: { await self.closeAndDrain() })
        editor.onOpenObject = { [weak self] objectID, blockID in
            guard let self, !self.isClosed, self.workspace.isCurrent else { return }
            self.onOpenDocument?(objectID, blockID)
        }
    }

    static func open(workspace: AnyNativeManagedWorkspace,
                     library: AnyLibraryPresentation,
                     objectID: String, expectedLogicalID: UUID? = nil) async throws -> Self {
        try requireBinding(workspace: workspace, library: library)
        guard library.isReady, validObjectID(objectID) else {
            throw AnyHostError.incompleteDocument
        }
        let data = try await workspace.request(method: "GET",
            path: ["v1", "spaces", workspace.scope.spaceID, "pinkha",
                   "managed-documents", objectID, "identity"], body: nil)
        try Task.checkCancellation()
        try requireBinding(workspace: workspace, library: library)
        let identity = try AnyNativeManagedDocumentIdentity.decode(data,
            objectID: objectID, expectedLogicalID: expectedLogicalID,
            scope: workspace.scope)
        return try Self(workspace: workspace, library: library, identity: identity)
    }

    /// Call when the host replaces the editor. The underlying account/Space and
    /// any other editor remain available after this child drains.
    public func requestClose() {
        guard !isClosed else { return }
        isClosed = true
        let editor = presentation
        presentation = nil
        editor?.revoke()
        let callback = onEvent
        onEvent = nil
        onOpenDocument = nil
        callback?(.closed(identity))
        closeTask = Task { @MainActor in
            await editor?.drain()
            if let registration = self.registration {
                self.workspace.unregister(registration)
                self.registration = nil
            }
        }
    }

    public func closeAndDrain() async {
        requestClose()
        await closeTask?.value
    }

    func publishOpenedIfReady() {
        guard !isClosed, workspace.isCurrent, !openedWasPublished,
              presentation?.read != nil else { return }
        openedWasPublished = true
        onEvent?(.opened(identity))
    }

    func publishWriteState() {
        guard !isClosed, workspace.isCurrent, let presentation else { return }
        onEvent?(.writeStateChanged(presentation.writeState,
                                    nativeVersion: presentation.read?.nativeVersion))
    }

    func publishSelection() {
        guard !isClosed, workspace.isCurrent, let presentation else { return }
        onEvent?(.selectionChanged(blockIDs: presentation.selectedBlockIDs,
                                  range: presentation.selectedTextRange))
    }

    private static func requireBinding(workspace: AnyNativeManagedWorkspace,
                                       library: AnyLibraryPresentation) throws {
        try Task.checkCancellation()
        try library.lifetime.requireActive()
        guard workspace.isCurrent,
              workspace.scope.generation == library.session.generation,
              workspace.scope.engineStartedAt.utf8.elementsEqual(library.session.engineStartedAt.utf8),
              workspace.scope.accountID.utf8.elementsEqual(library.session.workspace.accountID.utf8),
              workspace.scope.spaceID.utf8.elementsEqual(library.session.workspace.spaceID.utf8) else {
            throw AnyHostError.wrongWorkspace
        }
    }

    private static func validObjectID(_ id: String) -> Bool {
        !id.isEmpty && id != "." && id != ".." && id.utf8.count <= 1024 &&
            id.utf8.allSatisfy { $0 >= 0x21 && $0 <= 0x7e } &&
            !id.contains("/") && !id.contains("\\") && !id.contains("?") &&
            !id.contains("#") && !id.contains("%")
    }
}

/// The existing current Pinkha Any-native editor and attachment UI. Unsupported
/// components keep that renderer's read-only capabilities. This does not mount
/// the historical Anytype EditorPage renderer. The host supplies navigation.
public struct AnyNativeManagedDocumentView: View {
    @Bindable private var mount: AnyNativeManagedDocumentMount
    @State private var showingAssets = false

    public init(mount: AnyNativeManagedDocumentMount) { self.mount = mount }

    public var body: some View {
        Group {
            if let presentation = mount.presentation, !mount.isClosed {
                AnyNativeDocumentView(presentation: presentation)
                    .toolbar {
                        if let read = presentation.read {
                            Button(AnyUIErrorText.text("קבצים מצורפים משותפים", "Shared attachments"),
                                   systemImage: "paperclip") { showingAssets = true }
                                .accessibilityIdentifier("any-managed-attachments")
                                .sheet(isPresented: $showingAssets) {
                                    AnyNativeSharedAssets(workspace: mount.workspace,
                                        objectID: mount.identity.objectID,
                                        version: read.nativeVersion)
                                }
                        }
                    }
                    .onChange(of: presentation.contentRevision) { _, _ in mount.publishOpenedIfReady() }
                    .onChange(of: presentation.writeState) { _, _ in mount.publishWriteState() }
                    .onChange(of: presentation.selectedBlockIDs) { _, _ in mount.publishSelection() }
                    .onChange(of: presentation.selectedTextRange) { _, _ in mount.publishSelection() }
                    .onAppear { mount.publishOpenedIfReady() }
            }
        }
        .id(mount.id)
    }
}
