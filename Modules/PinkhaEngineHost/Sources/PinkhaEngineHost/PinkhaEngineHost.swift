#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import SwiftUI
import PinkhaAnyNative
import PinkhaAnyUI
import PinkhaAnyHost
import PinkhaAnyEngine

/// The application's public boundary owns the real underlying Any actor.
/// Private native modules stay linked by this facade, without exposing their
/// type metadata as unlinked transitive API in the original application.
public final class PinkhaEmbeddedAnyApplication: Sendable {
    fileprivate let application: AnyNativeApplication
    fileprivate let credentialService: String

    public init(dataDirectory: URL, credentialService: String) throws {
        self.credentialService = credentialService
        application = try AnyNativeApplication(dataDirectory: dataDirectory,
                                              credentialService: credentialService)
    }
}

public struct PinkhaEmbeddedAnyLaunchConfiguration: Sendable {
    public let dataDirectory: URL
    public let localDraftDirectory: URL
    public let credentialService: String

    public static func current() throws -> Self {
        let configuration = try AnyNativeLaunchConfiguration.current()
        let drafts = configuration.usesSharedStore
            ? try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                          appropriateFor: nil, create: true)
            : configuration.dataDirectory
        return Self(dataDirectory: configuration.dataDirectory, localDraftDirectory: drafts,
                    credentialService: configuration.credentialService)
    }
}

/// Non-authority routing metadata from the currently mounted native owner.
/// An empty displayName means that no current cached title was available;
/// destination selection and execution always use the exact opaque IDs.
public struct PinkhaEmbeddedAnyDestinationSelection: Sendable {
    public let accountID: String
    public let spaceID: String
    public let displayName: String
    public let networkID: String
    public var grantsNativeAuthority: Bool { false }
}

/// Display/routing metadata, never a native lease or migration completion.
public struct PinkhaEmbeddedAnyImportedDocument: Sendable, Identifiable {
    public let destinationObjectID: String
    public let nativeTypeID: String
    public var id: Data { Data(destinationObjectID.utf8) }
    public var grantsNativeAuthority: Bool { false }
}

/// The facade retains the same original imported mount owned by the actual
/// workspace lifetime. Replacing a Scene route joins this exact close.
@MainActor
public final class PinkhaEmbeddedAnyImportedDocumentMount: Sendable {
    fileprivate let mount: AnyNativeImportedDocumentMount
    fileprivate init(_ mount: AnyNativeImportedDocumentMount) { self.mount = mount }

    public var destinationObjectID: String { mount.destinationObjectID }
    public var isClosed: Bool { mount.isClosed }
    public var onOpenDocument: ((String, String?) -> Void)? {
        get { mount.onOpenDocument }
        set { mount.onOpenDocument = newValue }
    }

    public func requestClose() { mount.requestClose() }
    public func closeAndDrain() async { await mount.closeAndDrain() }
}

@MainActor
public struct PinkhaEmbeddedAnyImportedDocumentView: View {
    private let content: AnyView

    public init(mount: PinkhaEmbeddedAnyImportedDocumentMount) {
        content = AnyView(AnyNativeImportedDocumentView(mount: mount.mount))
    }

    public var body: some View { content }
}

/// Lifecycle methods forward to the same original native presentation owner.
@MainActor
public final class PinkhaEmbeddedAnyPresentation {
    fileprivate let session: AnyNativePresentationSession

    public convenience init(application: PinkhaEmbeddedAnyApplication, managedWorkspace: Bool = false) {
        self.init(application: application, managedWorkspace: managedWorkspace,
                  managedReadPolicy: .disabled)
    }

    /// Selects the same original native owner's network policy explicitly.
    /// The facade's data enum adds no Runtime-module API or second engine.
    public init(application: PinkhaEmbeddedAnyApplication, managedWorkspace: Bool = false,
                managedReadPolicy: PinkhaEmbeddedManagedReadPolicy) {
        let network = AnyNativeLaunchConfiguration.network(for: application.credentialService)
        switch managedReadPolicy {
        case .disabled:
            session = AnyNativePresentationSession(application: application.application,
                network: network, managedWorkspace: managedWorkspace, managedReadPolicy: .disabled)
        case .accountACLv1:
            session = AnyNativePresentationSession(application: application.application,
                network: network, managedWorkspace: managedWorkspace, managedReadPolicy: .accountACLv1)
        }
    }

    public func resume() { session.resume() }

    /// Keep this ticket until the matching commit or awaited rollback.
    public func suspendForEngineChange(
        ownsPresentation: @escaping @MainActor () -> Bool,
        isForeground: @escaping @MainActor () -> Bool
    ) async throws -> UUID {
        try await session.suspendForEngineChange(ownsPresentation: ownsPresentation, isForeground: isForeground)
    }

    public func commitEngineChange(_ ticket: UUID,
                                   publish: @MainActor () throws -> Void = {}) throws {
        try session.commitEngineChange(ticket, publish: publish)
    }

    /// Returns the verified presentation generation for comparison with
    /// settingsGeneration before publishing the restored window.
    public func restoreEngineChange(_ ticket: UUID) async throws -> UUID {
        try await session.restoreEngineChange(ticket)
    }

    /// Forward the same native UI lifetime; no second account or engine state.
    public var settingsGeneration: UUID { session.settingsGeneration }
    public var isReadyForEngineChange: Bool { session.isReadyForEngineChange }

    public func selectedDestination() async throws -> PinkhaEmbeddedAnyDestinationSelection {
        let selected = try await session.selectedDestination()
        return .init(accountID: selected.accountID, spaceID: selected.spaceID,
            displayName: selected.displayName, networkID: selected.networkID)
    }

    /// Forwards into the same presentation owner used by the mounted Any view.
    public func performDestinationOperation<Value: Sendable>(
        expectedAccountID: String, expectedSpaceID: String,
        _ operation: @escaping @Sendable (
            AnyHTTPClient, AnyApplicationSession, AnyHostLease
        ) async throws -> Value
    ) async throws -> Value {
        try await session.performDestinationOperation(
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID,
            operation)
    }

    public func listImportedContent(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        archiveSource: AnyNativeImportedContextArchiveSource
    ) async throws -> [PinkhaEmbeddedAnyImportedDocument] {
        let rows = try await session.listImportedContent(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID, preservationReference: preservationReference,
            preservationJournalDirectory: preservationJournalDirectory,
            contentReference: contentReference, archiveSource: archiveSource)
        try Task.checkCancellation()
        return rows.map { .init(destinationObjectID: $0.destinationObjectID, nativeTypeID: $0.nativeTypeID) }
    }

    public func listImportedContent(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        ordinaryPropertyReference: AnyNativeImportedOrdinaryPropertyReference,
        ordinaryPropertyJournalDirectory: URL,
        archiveSource: AnyNativeImportedContextArchiveSource
    ) async throws -> [PinkhaEmbeddedAnyImportedDocument] {
        let rows = try await session.listImportedContent(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID, preservationReference: preservationReference,
            preservationJournalDirectory: preservationJournalDirectory,
            contentReference: contentReference, ordinaryPropertyReference: ordinaryPropertyReference,
            ordinaryPropertyJournalDirectory: ordinaryPropertyJournalDirectory,
            archiveSource: archiveSource)
        try Task.checkCancellation()
        return rows.map { .init(destinationObjectID: $0.destinationObjectID, nativeTypeID: $0.nativeTypeID) }
    }

    public func mountImportedDocument(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        archiveSource: AnyNativeImportedContextArchiveSource,
        destinationObjectID: String
    ) async throws -> PinkhaEmbeddedAnyImportedDocumentMount {
        let mount = try await session.mountImportedDocument(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID, preservationReference: preservationReference,
            preservationJournalDirectory: preservationJournalDirectory,
            contentReference: contentReference, archiveSource: archiveSource,
            destinationObjectID: destinationObjectID)
        do {
            try Task.checkCancellation()
            return PinkhaEmbeddedAnyImportedDocumentMount(mount)
        } catch {
            await mount.closeAndDrain()
            throw error
        }
    }

    public func mountImportedDocument(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        ordinaryPropertyReference: AnyNativeImportedOrdinaryPropertyReference,
        ordinaryPropertyJournalDirectory: URL,
        archiveSource: AnyNativeImportedContextArchiveSource,
        destinationObjectID: String
    ) async throws -> PinkhaEmbeddedAnyImportedDocumentMount {
        let mount = try await session.mountImportedDocument(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID, preservationReference: preservationReference,
            preservationJournalDirectory: preservationJournalDirectory,
            contentReference: contentReference, ordinaryPropertyReference: ordinaryPropertyReference,
            ordinaryPropertyJournalDirectory: ordinaryPropertyJournalDirectory,
            archiveSource: archiveSource, destinationObjectID: destinationObjectID)
        do {
            try Task.checkCancellation()
            return PinkhaEmbeddedAnyImportedDocumentMount(mount)
        } catch {
            await mount.closeAndDrain()
            throw error
        }
    }

    public func suspendAndWait() async { await session.suspendAndWait() }
}

@MainActor
public struct PinkhaEmbeddedAnyRootView: View {
    private let content: AnyView

    public init(session: PinkhaEmbeddedAnyPresentation) {
        content = AnyView(AnyNativeRootView(session: session.session))
    }

    /// The host provides its native settings content; the Any runtime does
    /// not borrow the hidden Heart profile or duplicate engine state.
    public init<SettingsContent: View>(session: PinkhaEmbeddedAnyPresentation,
        ownsPresentation: @escaping @MainActor () -> Bool = { true },
        isForeground: @escaping @MainActor () -> Bool = { true },
        recordPhase: (@MainActor (ScenePhase) -> Void)? = nil,
        onSettingsDismissed: @escaping @MainActor () -> Void,
        @ViewBuilder settingsContent: @escaping @MainActor () -> SettingsContent) {
        content = AnyView(AnyNativeRootView(session: session.session,
            ownsPresentation: ownsPresentation, isForeground: isForeground, recordPhase: recordPhase,
            hostSettingsContent: { AnyView(settingsContent()) },
            onHostSettingsDismissed: onSettingsDismissed))
    }

    /// Reuses the real account/backup/Space presentation. The supplied session
    /// is initialized with managedWorkspace:true; ordinary Pinkha keeps its
    /// existing library when this overload is not selected.
    public init<Content: View>(session: PinkhaEmbeddedAnyPresentation,
        @ViewBuilder workspaceContent: @escaping @MainActor (PinkhaEmbeddedManagedWorkspace) -> Content) {
        content = AnyView(AnyNativeRootView(session: session.session, workspaceContent: { workspace in
            workspaceContent(PinkhaEmbeddedManagedWorkspace(workspace))
        }))
    }

    public var body: some View { content }
}

@MainActor
public final class PinkhaEmbeddedAnyMiniAppsReturnRouter {
    public static let shared = PinkhaEmbeddedAnyMiniAppsReturnRouter()
    private init() {}

    @discardableResult
    public func receive(_ url: URL) -> Bool {
        AnyMiniAppsReturnRouter.shared.receive(url)
    }
}

// The native capture protocol is also a direct, explicit pure-Swift dependency
// of the original app; its source controller uses these public models itself.
public typealias PinkhaEmbeddedHeartSourceReview = AnyHeartNativeSourceCaptureReview

@MainActor
public struct PinkhaEmbeddedHeartSourceReviewView: View {
    private let content: AnyView

    public init(review: PinkhaEmbeddedHeartSourceReview, spaceName: String = "") {
        content = AnyView(AnyHeartNativeSourceReviewView(review: review, spaceName: spaceName))
    }

    public var body: some View { content }
}
#else
/// Legacy validation builds retain their original single Heart native graph.
public enum PinkhaEngineHostNotConfigured {}
#endif
