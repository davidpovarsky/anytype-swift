import SwiftUI
import Assets
import DesignKit
import UIKit
import Observation
import PinkhaAnyRuntime
import PinkhaAnyUI
import PinkhaAnyHost
import PinkhaAnyEngine
import PinkhaSharing
import PinkhaManagedIdentity

/// An observation of the currently selected destination, never a native lease.
/// Account and Space IDs stay explicit even when cached display metadata is absent.
public struct AnyNativeDestinationSelection: Sendable {
    public let accountID: String
    public let spaceID: String
    public let displayName: String
    public let networkID: String
    public var grantsNativeAuthority: Bool { false }
}

/// Mapped destination metadata observed through the original imported owner.
/// Neither a row nor its opaque ID grants native authority.
public struct AnyNativeImportedDocumentSummary: Sendable, Identifiable {
    public let destinationObjectID: String
    public let nativeTypeID: String
    public var id: Data { Data(destinationObjectID.utf8) }
    public var grantsNativeAuthority: Bool { false }
}

/// A scene keeps this owner while switching engines. Suspension waits for real
/// document/AI work and native shutdown before another scene can use the engine.
@MainActor
public final class AnyNativePresentationSession {
    fileprivate let model: AnyNativeRootModel

    public convenience init(application: AnyNativeApplication, network: AnyEmbeddedNetwork = .official,
                            managedWorkspace: Bool = false,
                            managedIdentity: AnyNativeManagedIdentityConfiguration? = nil,
                sharedHanlinConversationForDocument: AnyLibraryPresentation.SharedHanlinConversationProvider? = nil) {
        self.init(application: application, network: network, managedWorkspace: managedWorkspace,
                  managedIdentity: managedIdentity, managedReadPolicy: .disabled,
                  sharedHanlinConversationForDocument: sharedHanlinConversationForDocument)
    }

    /// Explicit native network admission for this presentation. Merely using
    /// managed documents or linking an artifact never enables the policy.
    public init(application: AnyNativeApplication, network: AnyEmbeddedNetwork = .official,
                managedWorkspace: Bool = false,
                managedIdentity: AnyNativeManagedIdentityConfiguration? = nil,
                managedReadPolicy: AnyEmbeddedManagedReadPolicy,
                sharedHanlinConversationForDocument: AnyLibraryPresentation.SharedHanlinConversationProvider? = nil) {
        model = AnyNativeRootModel(application: application, network: network,
                                   managedWorkspace: managedWorkspace, managedIdentity: managedIdentity,
                                   managedReadPolicy: managedReadPolicy,
                                   sharedHanlinConversationForDocument: sharedHanlinConversationForDocument)
    }

    public func resume() { model.resume() }

    /// Once draining starts, even a cancelled caller receives the ticket and
    /// must finish the transition by committing or restoring the presentation.
    public func suspendForEngineChange(
        ownsPresentation: @escaping @MainActor () -> Bool,
        isForeground: @escaping @MainActor () -> Bool
    ) async throws -> UUID {
        try await model.suspendForEngineChange(ownsPresentation: ownsPresentation, isForeground: isForeground)
    }

    public func commitEngineChange(_ ticket: UUID,
                                   publish: @MainActor () throws -> Void = {}) throws {
        try model.engineChange.commit(ticket, publish: publish)
    }

    public func restoreEngineChange(_ ticket: UUID) async throws -> UUID {
        try await model.restoreEngineChange(ticket)
    }

    /// The original owner invalidates deferred host Settings actions before
    /// account/Space changes or suspension. This value grants no native access.
    public var settingsGeneration: UUID { model.settingsGeneration }
    public var isReadyForEngineChange: Bool { model.isReadyForEngineChange }

    public func selectedDestination() async throws -> AnyNativeDestinationSelection {
        try await model.selectedDestination()
    }

    /// Runs against this presentation's actual destination owner. The caller
    /// supplies its expected account/Space and awaits all work in the operation.
    public func performDestinationOperation<Value: Sendable>(
        expectedAccountID: String, expectedSpaceID: String,
        _ operation: @escaping @Sendable (
            AnyHTTPClient, AnyApplicationSession, AnyHostLease
        ) async throws -> Value
    ) async throws -> Value {
        try await model.performDestinationOperation(
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID,
            operation)
    }

    public func listImportedContent(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        archiveSource: AnyNativeImportedContextArchiveSource
    ) async throws -> [AnyNativeImportedDocumentSummary] {
        try await model.listImportedContent(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID, preservationReference: preservationReference,
            preservationJournalDirectory: preservationJournalDirectory,
            contentReference: contentReference, archiveSource: archiveSource)
    }

    public func listImportedContent(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        ordinaryPropertyReference: AnyNativeImportedOrdinaryPropertyReference,
        ordinaryPropertyJournalDirectory: URL,
        archiveSource: AnyNativeImportedContextArchiveSource
    ) async throws -> [AnyNativeImportedDocumentSummary] {
        try await model.listImportedContent(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID, preservationReference: preservationReference,
            preservationJournalDirectory: preservationJournalDirectory,
            contentReference: contentReference, ordinaryPropertyReference: ordinaryPropertyReference,
            ordinaryPropertyJournalDirectory: ordinaryPropertyJournalDirectory,
            archiveSource: archiveSource)
    }

    public func mountImportedDocument(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        archiveSource: AnyNativeImportedContextArchiveSource,
        destinationObjectID: String
    ) async throws -> AnyNativeImportedDocumentMount {
        try await model.mountImportedDocument(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID, preservationReference: preservationReference,
            preservationJournalDirectory: preservationJournalDirectory,
            contentReference: contentReference, archiveSource: archiveSource,
            destinationObjectID: destinationObjectID)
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
    ) async throws -> AnyNativeImportedDocumentMount {
        try await model.mountImportedDocument(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID, preservationReference: preservationReference,
            preservationJournalDirectory: preservationJournalDirectory,
            contentReference: contentReference, ordinaryPropertyReference: ordinaryPropertyReference,
            ordinaryPropertyJournalDirectory: ordinaryPropertyJournalDirectory,
            archiveSource: archiveSource, destinationObjectID: destinationObjectID)
    }

    /// Opens the existing editor under this presentation's single native owner.
    /// The native root must prove both the locator and stable logical identity.
    public func mountManagedDocument(
        expectedAccountID: String, expectedSpaceID: String,
        objectID: String, expectedLogicalID: UUID
    ) async throws -> AnyNativeManagedDocumentMount {
        try await model.mountManagedDocument(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID, objectID: objectID,
            expectedLogicalID: expectedLogicalID)
    }

    /// Borrows this current Any-native editor's existing managed service for
    /// one fully awaited operation. No engine, journal or account is created.
    /// Keep the service and SDK adapter inside the operation; do not retain
    /// either, launch unawaited work, or close this owner from its own operation.
    /// Account/Space changes and suspension cancel and drain the same work.
    /// A post-dispatch cancellation/owner error is not a no-commit receipt:
    /// retain the exact original intent for status reconciliation.
    public func performManagedWorkspaceOperation<Value: Sendable>(
        expectedAccountID: String, expectedSpaceID: String,
        _ operation: @escaping @Sendable (AnyManagedWorkspaceService) async throws -> Value
    ) async throws -> Value {
        try await model.performManagedWorkspaceOperation(
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID,
            operation)
    }

    /// Returns the already attached owner for original-renderer embedding.
    /// It does not construct or require the custom Pinkha library/editor view.
    /// Headless hosts may instead use AnyNativeManagedWorkspace.attach with
    /// their actual native workspace owner and its one recovery/lifetime.
    public func managedEditorWorkspace(
        expectedAccountID: String, expectedSpaceID: String
    ) async throws -> AnyNativeManagedWorkspace {
        try await model.managedEditorWorkspace(
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID)
    }

    public func suspendAndWait() async {
        model.suspend()
        await model.waitForSuspension()
    }
}

@MainActor
public struct AnyNativeRootView: View {
    @State private var model: AnyNativeRootModel
    @Environment(\.scenePhase) private var scenePhase
    private let isActive: Bool
    private let ownsPresentation: @MainActor () -> Bool
    private let isForeground: @MainActor () -> Bool
    private let recordPhase: (@MainActor (ScenePhase) -> Void)?
    private let workspaceContent: (@MainActor (AnyNativeManagedWorkspace) -> AnyView)?
    private let hostSettingsContent: (@MainActor () -> AnyView)?
    private let onHostSettingsDismissed: (@MainActor () -> Void)?
    @State private var showsHostSettings = false

    public init(application: AnyNativeApplication, network: AnyEmbeddedNetwork = .official,
                managedWorkspace: Bool = false,
                managedIdentity: AnyNativeManagedIdentityConfiguration? = nil,
                sharedHanlinConversationForDocument: AnyLibraryPresentation.SharedHanlinConversationProvider? = nil) {
        self.init(application: application, network: network, managedWorkspace: managedWorkspace,
                  managedIdentity: managedIdentity, managedReadPolicy: .disabled,
                  sharedHanlinConversationForDocument: sharedHanlinConversationForDocument)
    }

    public init(application: AnyNativeApplication, network: AnyEmbeddedNetwork = .official,
                managedWorkspace: Bool = false,
                managedIdentity: AnyNativeManagedIdentityConfiguration? = nil,
                managedReadPolicy: AnyEmbeddedManagedReadPolicy,
                sharedHanlinConversationForDocument: AnyLibraryPresentation.SharedHanlinConversationProvider? = nil) {
        _model = State(initialValue: AnyNativeRootModel(application: application, network: network,
                                                       managedWorkspace: managedWorkspace,
                                                       managedIdentity: managedIdentity,
                                                       managedReadPolicy: managedReadPolicy,
                                   sharedHanlinConversationForDocument: sharedHanlinConversationForDocument))
        isActive = true
        ownsPresentation = { true }
        isForeground = { true }
        recordPhase = nil
        workspaceContent = nil
        hostSettingsContent = nil
        onHostSettingsDismissed = nil
    }

    public init(session: AnyNativePresentationSession, isActive: Bool = true,
                ownsPresentation: @escaping @MainActor () -> Bool = { true },
                isForeground: @escaping @MainActor () -> Bool = { true },
                recordPhase: (@MainActor (ScenePhase) -> Void)? = nil,
                hostSettingsContent: (@MainActor () -> AnyView)? = nil,
                onHostSettingsDismissed: (@MainActor () -> Void)? = nil) {
        _model = State(initialValue: session.model)
        self.isActive = isActive
        self.ownsPresentation = ownsPresentation
        self.isForeground = isForeground
        self.recordPhase = recordPhase
        workspaceContent = nil
        self.hostSettingsContent = hostSettingsContent
        self.onHostSettingsDismissed = onHostSettingsDismissed
    }

    /// The presentation must be created with managedWorkspace:true. Account,
    /// backup, Space and background ownership stay in the same native root.
    public init<Content: View>(session: AnyNativePresentationSession, isActive: Bool = true,
        @ViewBuilder workspaceContent: @escaping @MainActor (AnyNativeManagedWorkspace) -> Content) {
        _model = State(initialValue: session.model)
        self.isActive = isActive
        ownsPresentation = { true }
        isForeground = { true }
        recordPhase = nil
        self.workspaceContent = { AnyView(workspaceContent($0)) }
        hostSettingsContent = nil
        onHostSettingsDismissed = nil
    }

    public var body: some View {
        Group {
            switch (model.engineChange.allowsForeground && ownsPresentation() ? model.page : .starting) {
            case .starting:
                AnyNativeLoading(AnyUIErrorText.text("פותחים את המרחב שלך", "Opening your Space"))
                    .frame(maxHeight: .infinity)
            case .accounts:
                accountView
            case .backup:
                backupView
            case .spaces:
                spacesView
            case .workspace:
                if let workspaceContent {
                    if let managed = model.managedWorkspace, managed.isCurrent {
                        workspaceContent(managed).id(managed.scope.generation)
                    } else {
                        AnyNativeLoading(AnyUIErrorText.text("סוגרים את המרחב", "Closing your Space"))
                            .frame(maxHeight: .infinity)
                    }
                } else if let owner = model.workspace, let lifetime = model.presentationLifetime,
                   let library = model.libraryPresentation,
                   library.session === owner.session, library.lifetime === lifetime {
                    AnyNativeLibraryView(presentation: library,
                        onRequestClose: { await model.closeWorkspace(expectedSession: owner.session) },
                        onManageMembers: { model.showMembers() },
                        onOpenSettings: hostSettingsAction)
                        .safeAreaInset(edge: .bottom) {
                            if let managed = model.managedWorkspace, managed.isCurrent {
                                AnyNativeSharedLibraryEntry(workspace: managed, library: library)
                            }
                        }
                        .id(lifetime.id)
                } else {
                    AnyNativeLoading().frame(maxHeight: .infinity)
                }
            }
        }
        .background(Color.Background.primary)
        .disabled(model.busy && model.page != .workspace)
        .alert(AnyUIErrorText.text("לא ניתן להשלים את הפעולה", "Unable to complete the operation"), isPresented: Binding(
            get: { model.errorMessage != nil },
            set: { if !$0 { model.errorMessage = nil } }
        )) {
            Button(AnyUIErrorText.text("סגור", "Close"), role: .cancel) { model.errorMessage = nil }
        } message: { Text(model.errorMessage ?? "") }
        .sheet(isPresented: Binding(get: { model.showingMembers },
                                   set: { model.showingMembers = $0 })) {
            if let service = model.sharingService {
                PinkhaSpaceMembersView(service: service)
            }
        }
        .sheet(isPresented: Binding(get: { model.showingJoin },
                                   set: { model.showingJoin = $0 })) {
            PinkhaJoinSpaceView(join: { invitation in
                try await model.joinSpace(invitation: invitation)
            })
        }
        .sheet(isPresented: $showsHostSettings, onDismiss: { onHostSettingsDismissed?() }) {
            if let hostSettingsContent { hostSettingsContent() }
        }
        .task(id: isActive) {
            guard !Task.isCancelled, ownsPresentation() else { return }
            if !isActive || scenePhase == .background {
                model.suspend()
                await model.waitForSuspension()
            } else if scenePhase == .active || recordPhase == nil {
                recordPhase?(scenePhase)
                requestForeground()
            }
        }
        .onOpenURL { url in _ = AnyMiniAppsReturnRouter.shared.receive(url) }
        .onChange(of: scenePhase) { _, phase in
            guard isActive, ownsPresentation() else { return }
            // The child can observe activation before its parent. Record it
            // synchronously so a hold released in between sees the same phase.
            recordPhase?(phase)
            if phase == .active { requestForeground() }
            if phase == .background { model.suspend() }
        }
    }

    private func requestForeground() {
        Self.requestForeground(on: model.engineChange, ownsPresentation: ownsPresentation,
                               isForeground: isForeground) { [weak model] in model?.resume() }
    }

    /// A deferred event must revalidate the same registration and its
    /// current phase at delivery, independently of the old transition ticket.
    static func requestForeground(on change: AnyNativeEngineChange,
                                  ownsPresentation: @escaping @MainActor () -> Bool,
                                  isForeground: @escaping @MainActor () -> Bool,
                                  resume: @escaping @MainActor () -> Void) {
        guard ownsPresentation() else { return }
        // The Scene fences ordinary resume while it awaits a verified restore.
        // Only the original ticket can recognize a raw activation in that gap.
        guard isForeground() else {
            change.recordRestoreActivation()
            return
        }
        if change.allowsForeground {
            resume()
        } else {
            change.deferredResume = {
                guard ownsPresentation(), isForeground() else { return }
                resume()
            }
        }
    }

    /// Entry screen: logo bar and full-width buttons of PrimaryAuthView.swift.
    private var accountView: some View {
        NavigationStack {
            AnyNativePlainList {
                if !model.runtimeReady {
                    StandardButton(AnyUIErrorText.text("הפעל מחדש את המנוע", "Restart the engine"), style: .secondaryLarge) {
                        model.resume()
                    }
                    .padding(16)
                }
                if let configuration = model.managedIdentityConfiguration,
                   let scope = model.managedIdentityScope {
                    AnyManagedIdentityEntryView(configuration: configuration, scope: scope,
                        recoverableAccounts: model.managedRecoveryAccounts,
                        pendingAccounts: model.matchingPendingManagedAccounts,
                        available: model.runtimeReady, busy: model.busy,
                        onCreate: model.createManagedAccount,
                        onRestore: model.restoreManagedAccount,
                        onRetry: model.retryManagedRecovery,
                        onRefresh: model.refreshManagedAccounts)
                }
                if model.hasUnavailableManagedRecovery {
                    AnyNativeNote(AnyUIErrorText.text(
                        "החשבון ממתין לשחזור מנוהל. יש לפתוח אותו במארח שהוגדר לאותו ספק שחזור ולרשת המתאימה.",
                        "This account is waiting for managed recovery. Open it in a host configured for the same recovery provider and network."))
                        .accessibilityIdentifier("any-managed-provider-unavailable")
                }
                if !model.openableSavedAccounts.isEmpty {
                    AnyNativeSection(AnyUIErrorText.text("החשבונות במכשיר", "Accounts on this device")) {
                        ForEach(model.openableSavedAccounts) { account in
                            Button {
                                model.open(account)
                            } label: {
                                AnyNativeRow(String(account.id.suffix(8)), icon: .X24.member) {
                                    AnyNativeDisclosureIndicator()
                                }
                            }
                            .buttonStyle(.plain)
                            .accessibilityIdentifier("any-native-saved-account")
                            .disabled(!model.runtimeReady)
                        }
                    }
                }
                StandardButton(AnyUIErrorText.text("יצירת חשבון חדש", "Create a new account"),
                               inProgress: model.busy, style: .primaryLarge) { model.createAccount() }
                    .accessibilityIdentifier("any-native-account-create")
                    .disabled(!model.runtimeReady)
                    .padding(.horizontal, 16)
                    .padding(.top, 24)
                AnyNativeSection(AnyUIErrorText.text("שחזור חשבון", "Restore account")) {
                    SecureField(text: $model.restorePhrase) {
                        Text(AnyUIErrorText.text("ביטוי שחזור", "Recovery phrase"))
                            .foregroundStyle(Color.Text.tertiary)
                    }
                        .font(AnytypeFontBuilder.font(anytypeFont: .previewTitle1Regular))
                        .foregroundStyle(Color.Text.primary)
                        .accessibilityIdentifier("any-native-account-restore-phrase")
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .privacySensitive()
                        .padding(22)
                        .background(Color.Shape.transparentSecondary)
                        .clipShape(.rect(cornerRadius: 16, style: .continuous))
                        .padding(.horizontal, 16)
                    Picker(selection: $model.restoreIndex) {
                        Text("Any").tag(UInt32(1))
                        Text(AnyUIErrorText.text("חשבון Anytype קודם", "Previous Anytype account")).tag(UInt32(0))
                    } label: {
                        AnytypeText(AnyUIErrorText.text("מקור החשבון", "Account source"), style: .previewTitle1Regular)
                            .foregroundStyle(Color.Text.primary)
                    }
                    .pickerStyle(.menu)
                    .tint(Color.Text.secondary)
                    .frame(minHeight: 52)
                    .padding(.horizontal, 16)
                    StandardButton(AnyUIErrorText.text("שחזור", "Restore"), style: .secondaryLarge) { model.restoreAccount() }
                        .accessibilityIdentifier("any-native-account-restore")
                        .disabled(!model.runtimeReady || model.restorePhrase.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                        .padding(.horizontal, 16)
                    AnyNativeNote(AnyUIErrorText.text("שחזור החשבון פותח את הזהות שלך. העברת מסמכים מהגרסה הקודמת נעשית בתהליך ייבוא נפרד.", "Restoring your account restores access to your identity. Documents from the previous version are transferred through a separate import process."))
                        .padding(.bottom, 24)
                }
            }
            .navigationTitle("Pinkha")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .principal) {
                    Image(asset: .logo)
                        .foregroundStyle(Color.Control.primary)
                        .accessibilityLabel("Pinkha")
                }
                hostSettingsItem
            }
        }
    }

    /// Phrase presentation of KeyPhraseView.swift.
    private var backupView: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 0) {
                    AnytypeText(AnyUIErrorText.text("שמור את ביטוי השחזור במקום פרטי. הוא מאפשר לשחזר את החשבון אם המכשיר אבד.", "Keep your recovery phrase in a private place. You can use it to restore your account if your device is lost."),
                                style: .uxCalloutRegular)
                        .foregroundStyle(Color.Text.secondary)
                        .multilineTextAlignment(.center)
                        .padding(.horizontal, 20)
                    Spacer.fixedHeight(24)
                    if !model.recoveryText.isEmpty {
                        AnytypeText(model.recoveryText, style: .previewTitle1Regular)
                            .foregroundStyle(Color.Text.primary)
                            .multilineTextAlignment(.center)
                            .textSelection(.enabled)
                            .environment(\.layoutDirection, .leftToRight)
                            .privacySensitive()
                            .frame(maxWidth: .infinity)
                            .padding(22)
                            .background(Color.Shape.transparentSecondary)
                            .clipShape(.rect(cornerRadius: 16, style: .continuous))
                            .padding(.horizontal, 16)
                    } else {
                        StandardButton(AnyUIErrorText.text("הצגת ביטוי השחזור", "Show recovery phrase"), style: .secondaryLarge) {
                            model.showRecovery()
                        }
                        .accessibilityIdentifier("any-native-backup-show-phrase")
                        .padding(.horizontal, 16)
                    }
                    Spacer.fixedHeight(24)
                    AnyNativeToggle(AnyUIErrorText.text("שמרתי את ביטוי השחזור במקום בטוח", "I have saved my recovery phrase in a safe place"), isOn: $model.backupAcknowledged)
                        .accessibilityIdentifier("any-native-backup-acknowledged")
                    Spacer.fixedHeight(24)
                    StandardButton(AnyUIErrorText.text("המשך", "Continue"), style: .primaryLarge) { model.acknowledgeBackup() }
                        .accessibilityIdentifier("any-native-backup-continue")
                        .disabled(!model.backupAcknowledged || model.recoveryText.isEmpty)
                        .padding(.horizontal, 16)
                }
                .padding(.vertical, 24)
            }
            .background(Color.Background.primary)
            .anyNativeScreenTitle(AnyUIErrorText.text("גיבוי החשבון", "Account backup"))
        }
    }

    private var spacesView: some View {
        NavigationStack {
            AnyNativePlainList {
                ForEach(model.spaces.filter { $0.status == "active" }) { space in
                    Button {
                        model.openSpace(space)
                    } label: {
                        spaceCard(space.name.isEmpty ? AnyUIErrorText.text("ללא שם", "Untitled") : space.name)
                    }
                    .buttonStyle(.plain)
                }
                if model.spaces.isEmpty {
                    AnyNativeEmptyState(AnyUIErrorText.text("אין עדיין מרחבים", "No Spaces yet"),
                        subtitle: AnyUIErrorText.text("צור מרחב חדש כדי להתחיל.", "Create a new Space to get started."))
                }
                AnyNativeSection(AnyUIErrorText.text("מרחב חדש", "New Space")) {
                    AnyNativeTextFieldRow(AnyUIErrorText.text("שם המרחב", "Space name"), text: $model.newSpaceName)
                        .accessibilityIdentifier("any-native-space-name")
                    StandardButton(AnyUIErrorText.text("יצירת מרחב", "Create Space"), style: .primaryLarge) { model.createSpace() }
                        .accessibilityIdentifier("any-native-space-create")
                        .disabled(model.newSpaceName.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                        .padding(16)
                }
                Button { model.showingJoin = true } label: {
                    AnyNativeRow(AnyUIErrorText.text("הצטרפות למרחב", "Join a Space"), icon: .X24.addMembers)
                }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("any-native-space-join")
                Button { model.refreshSpaces() } label: {
                    AnyNativeRow(AnyUIErrorText.text("רענון מרחבים", "Refresh Spaces"), icon: .X24.replace)
                }
                    .buttonStyle(.plain)
                Button(role: .destructive) { model.signOut() } label: {
                    AnyNativeRow(AnyUIErrorText.text("יציאה מהחשבון", "Sign out"), titleColor: .Pure.red)
                }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("any-native-account-sign-out")
            }
            .anyNativeScreenTitle(AnyUIErrorText.text("המרחבים שלי", "My Spaces"))
            .toolbar { hostSettingsItem }
        }
    }

    /// NewSpaceCardLabel.swift metrics with the letter icon of SpaceIconView.swift.
    private func spaceCard(_ name: String) -> some View {
        HStack(spacing: 12) {
            AnytypeText(String(name.prefix(1)).uppercased(), style: .heading)
                .foregroundStyle(Color.Light.grey)
                .frame(width: 40, height: 40)
                .background(Color.Pure.grey)
                .clipShape(.rect(cornerRadius: 6, style: .continuous))
                .accessibilityHidden(true)
            AnytypeText(name, style: .bodySemibold)
                .foregroundStyle(Color.Text.primary)
                .lineLimit(1)
            Spacer(minLength: 0)
        }
        .padding(.horizontal, 16)
        .frame(height: 72)
        .background(Color.Shape.transparentTertiary)
        .clipShape(.rect(cornerRadius: 20, style: .continuous))
        .padding(.horizontal, 16)
        .padding(.vertical, 4)
        .fixTappableArea()
    }

    private var hostSettingsAction: (@MainActor () -> Void)? {
        guard hostSettingsContent != nil else { return nil }
        return { showsHostSettings = true }
    }

    @ToolbarContentBuilder private var hostSettingsItem: some ToolbarContent {
        if hostSettingsContent != nil {
            ToolbarItem(placement: .topBarTrailing) {
                Button { showsHostSettings = true } label: { AnyNativeBarIcon(.X24.spaceSettings) }
                    .accessibilityLabel(AnyUIErrorText.text("הגדרות", "Settings"))
                    .accessibilityIdentifier("pinkha.native.settings")
            }
        }
    }
}

/// A cancelled drain still waits for the public operation's terminal decision.
/// The typed operation never awaits this fence, so cancellation cannot form a
/// cycle between its result and the presentation's suspend-and-drain path.
@MainActor
fileprivate final class AnyNativeDestinationOperationCompletion {
    private var completed = false
    private var waiter: CheckedContinuation<Void, Never>?

    func wait() async {
        guard !completed else { return }
        await withCheckedContinuation { continuation in
            waiter = continuation
        }
    }

    func finish() {
        guard !completed else { return }
        completed = true
        let pending = waiter
        waiter = nil
        pending?.resume()
    }
}

/// Retains the actual created mount across the outer E operation's final
/// delivery fence. Cleanup never waits on that outer operation's own completion.
@MainActor
fileprivate final class AnyNativeImportedMountDelivery {
    var mount: AnyNativeImportedDocumentMount?
}

@MainActor
fileprivate final class AnyNativeManagedMountDelivery {
    var mount: AnyNativeManagedDocumentMount?
}

/// One owner spans the drain and any compensating open. A foreground
/// notification cannot start another presentation while this hold is live.
@Observable
@MainActor
final class AnyNativeEngineChange {
    enum Origin {
        case accounts
        case spaces(accountID: String)
        case workspace(AnyNativeDestinationSelection)

        func validate(_ actual: Origin) throws {
            switch (self, actual) {
            case (.accounts, .accounts): return
            case let (.spaces(expected), .spaces(selected)) where expected.utf8.elementsEqual(selected.utf8):
                return
            case let (.workspace(expected), .workspace(selected)):
                guard selected.accountID.utf8.elementsEqual(expected.accountID.utf8),
                      selected.spaceID.utf8.elementsEqual(expected.spaceID.utf8),
                      selected.networkID.utf8.elementsEqual(expected.networkID.utf8) else {
                    throw AnyHostError.wrongWorkspace
                }
            default: throw AnyHostError.wrongWorkspace
            }
        }
    }

    private struct Hold {
        let ticket = UUID()
        let origin: Origin
        let ownsPresentation: @MainActor () -> Bool
        let isForeground: @MainActor () -> Bool
    }

    private var held: Hold?
    private var restoring = false
    private var interrupted = false
    private var restoreActivated = false
    @ObservationIgnored fileprivate var deferredResume: (@MainActor () -> Void)?
    var allowsForeground: Bool { held == nil }

    func begin(_ origin: Origin, ownsPresentation: @escaping @MainActor () -> Bool,
               isForeground: @escaping @MainActor () -> Bool) throws -> UUID {
        guard held == nil else { throw AnyNativeApplicationError.busy }
        guard ownsPresentation(), isForeground() else { throw AnyHostError.sessionClosed }
        let hold = Hold(origin: origin, ownsPresentation: ownsPresentation, isForeground: isForeground)
        held = hold
        return hold.ticket
    }

    fileprivate func recordRestoreActivation() {
        guard restoring, interrupted, let held,
              held.ownsPresentation(), held.isForeground() else { return }
        restoreActivated = true
    }

    func recordSuspension() {
        restoreActivated = false
        deferredResume = nil
        if restoring { interrupted = true }
    }

    func commit(_ ticket: UUID, publish: @MainActor () throws -> Void = {}) throws {
        try Task.checkCancellation()
        guard let current = held, current.ticket == ticket, !restoring,
              current.ownsPresentation(), current.isForeground() else { throw AnyHostError.sessionClosed }
        // A rejected decision leaves the original hold available for restoration.
        try publish()
        deferredResume = nil
        held = nil
    }

    func validateBeforePublish(_ origin: Origin) throws {
        guard let held else { return }
        try held.origin.validate(origin)
        try Task.checkCancellation()
        guard held.ownsPresentation() else { throw AnyHostError.sessionClosed }
        guard restoring, held.isForeground(), !interrupted else { throw CancellationError() }
    }

    func restore(_ ticket: UUID,
                 reopen: @MainActor (Origin) async throws -> (UUID, Origin),
                 closeFailedOpen: @MainActor () async -> Void) async throws -> UUID {
        guard let current = held, current.ticket == ticket, !restoring else {
            throw AnyHostError.sessionClosed
        }
        restoring = true
        defer {
            let resume = deferredResume
            deferredResume = nil
            interrupted = false
            restoreActivated = false
            restoring = false
            held = nil
            // Ownership may change during the drain, regardless of its cause.
            // The queued request rechecks the replacement's identity and phase.
            if !current.ownsPresentation() { resume?() }
        }
        guard current.ownsPresentation(), current.isForeground() else { throw AnyHostError.sessionClosed }
        while true {
            interrupted = false
            restoreActivated = false
            deferredResume = nil
            do {
                try Task.checkCancellation()
                let (generation, selected) = try await reopen(current.origin)
                try validateBeforePublish(selected)
                return generation
            } catch {
                let phaseInterruption = interrupted && error is CancellationError
                await closeFailedOpen()
                // Retry once per real suspension/activation pair. A mismatch,
                // failure or cancelled caller exits to explicit Scene recovery.
                guard phaseInterruption, !Task.isCancelled, current.ownsPresentation(),
                      current.isForeground(), restoreActivated || deferredResume != nil else { throw error }
            }
        }
    }
}

@Observable
@MainActor
fileprivate final class AnyNativeRootModel {
    enum Page: Equatable { case starting, accounts, backup, spaces, workspace }
    let application: AnyNativeApplication
    let network: AnyEmbeddedNetwork
    let managedReadPolicy: AnyEmbeddedManagedReadPolicy
    let usesManagedWorkspace: Bool
    let managedIdentityConfiguration: AnyNativeManagedIdentityConfiguration?
    let sharedHanlinConversationForDocument: AnyLibraryPresentation.SharedHanlinConversationProvider?
    var managedIdentityScope: AnyManagedIdentityScope?
    var managedRecoveryAccounts: [AnyManagedIdentityBinding] = []
    var managedWorkspace: AnyNativeManagedWorkspace?
    var page = Page.starting
    var busy = false
    var errorMessage: String?
    var savedAccounts: [AnyNativeAccount] = []
    var account: AnyNativeAccount?
    var spaces: [AnyNativeSpace] = []
    var workspace: AnyNativeWorkspaceOwner?
    var sharingService: AnyNativeSharingService?
    var showingMembers = false
    var showingJoin = false
    var presentationLifetime: AnyUIPresentationLifetime?
    var libraryRecovery: AnyNativeLibraryRecovery?
    var libraryPresentation: AnyLibraryPresentation?
    private struct RecoveryKey: Hashable {
        let accountID: String
        let spaceID: String
    }
    private var recoveries: [RecoveryKey: AnyNativeLibraryRecovery] = [:]
    var restorePhrase = ""
    var restoreIndex: UInt32 = 1
    var recoveryText = ""
    var backupAcknowledged = false
    var newSpaceName = ""
    private var operation: Task<Void, Never>?
    private var suspension: Task<Void, Never>?
    private var joining: Task<PinkhaSharingJoinResult, Error>?
    let engineChange = AnyNativeEngineChange()
    private var successfulResumeGeneration: UUID?
    private var stagedResumeFailure: (generation: UUID, error: any Error)?
    private var wantsForeground = true
    private var started = false
    var runtimeReady: Bool { started }
    private var lastAccountID: String?
    private var lastSpaceID: String?
    private var emergency: AnyEmbeddedEmergencyStop?
    private var backgroundTask = UIBackgroundTaskIdentifier.invalid
    private var epoch = UUID()
    private(set) var settingsGeneration = UUID()

    init(application: AnyNativeApplication, network: AnyEmbeddedNetwork,
         managedWorkspace: Bool = false,
         managedIdentity: AnyNativeManagedIdentityConfiguration? = nil,
         managedReadPolicy: AnyEmbeddedManagedReadPolicy,
                sharedHanlinConversationForDocument: AnyLibraryPresentation.SharedHanlinConversationProvider? = nil) {
        self.application = application; self.network = network
        self.managedReadPolicy = managedReadPolicy
        self.usesManagedWorkspace = managedWorkspace
        self.managedIdentityConfiguration = managedWorkspace ? managedIdentity : nil
        self.sharedHanlinConversationForDocument = sharedHanlinConversationForDocument
    }

    var openableSavedAccounts: [AnyNativeAccount] {
        savedAccounts.filter { $0.pendingManagedRecovery == nil }
    }

    private var pendingManagedAccounts: [AnyNativeAccount] {
        var pending = savedAccounts.filter { $0.pendingManagedRecovery != nil }
        if let account, account.pendingManagedRecovery != nil,
           !pending.contains(where: { $0.id == account.id }) {
            pending.append(account)
        }
        return pending
    }

    var matchingPendingManagedAccounts: [AnyNativeAccount] {
        guard let configuration = managedIdentityConfiguration,
              let scope = managedIdentityScope else { return [] }
        return pendingManagedAccounts.filter {
            $0.pendingManagedRecovery?.scope == scope &&
            $0.pendingManagedRecovery?.providerID == configuration.recovery.identifier
        }
    }

    var hasUnavailableManagedRecovery: Bool {
        pendingManagedAccounts.count != matchingPendingManagedAccounts.count
    }

    func resume() {
        guard engineChange.allowsForeground else { return }
        _ = startResume()
    }

    // Read the actual observed tasks, not a timer or the UI busy flag.
    // Accounts and Spaces without a selected destination are valid origins.
    var isReadyForEngineChange: Bool {
        engineChange.allowsForeground && wantsForeground && originIdle && page != .backup
    }

    private var originIdle: Bool {
        operation == nil && suspension == nil && joining == nil && page != .starting
    }

    private func engineOrigin() async throws -> AnyNativeEngineChange.Origin {
        guard originIdle else {
            throw AnyNativeApplicationError.busy
        }
        switch page {
        case .starting: throw AnyNativeApplicationError.busy
        case .accounts: return .accounts
        case .spaces:
            guard let account else { throw AnyHostError.sessionClosed }
            return .spaces(accountID: account.id)
        case .workspace: return .workspace(try await selectedDestination())
        case .backup: throw AnyNativeApplicationError.recoveryBackupRequired
        }
    }

    func suspendForEngineChange(
        ownsPresentation: @escaping @MainActor () -> Bool,
        isForeground: @escaping @MainActor () -> Bool
    ) async throws -> UUID {
        guard engineChange.allowsForeground else { throw AnyNativeApplicationError.busy }
        guard ownsPresentation(), isForeground() else { throw AnyHostError.sessionClosed }
        let generation = settingsGeneration
        let origin = try await engineOrigin()
        try Task.checkCancellation()
        guard settingsGeneration == generation else { throw AnyHostError.sessionClosed }
        let ticket = try engineChange.begin(origin, ownsPresentation: ownsPresentation, isForeground: isForeground)
        suspend(forEngineChange: true)
        await waitForSuspension()
        return ticket
    }

    func restoreEngineChange(_ ticket: UUID) async throws -> UUID {
        try await engineChange.restore(ticket) { origin in
            switch origin {
            case .accounts:
                self.lastAccountID = nil
                self.lastSpaceID = nil
            case .spaces(let accountID):
                self.lastAccountID = accountID
                self.lastSpaceID = nil
            case .workspace(let destination):
                self.lastAccountID = destination.accountID
                self.lastSpaceID = destination.spaceID
            }
            guard let opening = self.startResume() else { throw AnyNativeApplicationError.busy }
            let generation = self.settingsGeneration
            await withTaskCancellationHandler {
                await opening.value
            } onCancel: {
                opening.cancel()
            }
            try Task.checkCancellation()
            if let failure = self.stagedResumeFailure, failure.generation == generation {
                throw failure.error
            }
            if opening.isCancelled { throw CancellationError() }
            guard self.started, self.successfulResumeGeneration == generation else {
                throw AnyNativeApplicationError.closed
            }
            let actual = try await self.engineOrigin()
            guard self.settingsGeneration == generation else { throw AnyHostError.sessionClosed }
            return (generation, actual)
        } closeFailedOpen: {
            self.suspend(forEngineChange: true)
            await self.waitForSuspension()
        }
    }

    private func startResume() -> Task<Void, Never>? {
        wantsForeground = true
        guard suspension == nil, !started, operation == nil else { return nil }
        return execute(allowEngineResume: true) {
            try await self.application.startPresentationIfNeeded(network: self.network,
                managedReadPolicy: self.managedReadPolicy)
            let observed = try await self.application.presentationObservation(
                managedReadPolicy: self.managedReadPolicy)
            try Task.checkCancellation()
            guard observed.generation != nil else { throw AnyNativeApplicationError.closed }
            let saved = try observed.savedAccounts.get()
            let identityScope: AnyManagedIdentityScope?
            if let configuration = self.managedIdentityConfiguration {
                guard let networkID = observed.networkID else { throw AnyNativeApplicationError.closed }
                identityScope = try AnyManagedIdentityScope(namespace: configuration.namespace,
                                                            networkID: networkID)
            } else {
                identityScope = nil
            }
            // Publish one matching native observation without another actor
            // hop between its runtime, recovery scope and account metadata.
            self.started = true
            self.emergency = observed.emergency
            self.managedIdentityScope = identityScope
            self.savedAccounts = saved
            if let pending = observed.pendingAccount {
                try Task.checkCancellation()
                self.account = pending
                self.lastAccountID = pending.id
                self.recoveryText = ""
                self.backupAcknowledged = false
                self.page = pending.pendingManagedRecovery == nil ? .backup : .accounts
                return
            }
            try Task.checkCancellation()
            if let id = self.lastAccountID, self.savedAccounts.contains(where: { $0.id == id }) {
                let account = try await self.application.openSavedAccount(id: id)
                try Task.checkCancellation()
                try await self.didAuthenticate(account)
                if let spaceID = self.lastSpaceID, self.page == .spaces {
                    try await self.openSpaceOwned(id: spaceID)
                }
            } else {
                self.page = .accounts
            }
        }
    }

    func createManagedAccount(consent: AnyManagedIdentityConsent) {
        guard let configuration = managedIdentityConfiguration,
              let scope = managedIdentityScope else { return }
        execute {
            let receipt = try await self.application.createManagedAccount(
                scope: scope, consent: consent, recovery: configuration.recovery)
            try Task.checkCancellation()
            self.savedAccounts = try await self.application.savedAccounts()
            try await self.didAuthenticate(receipt.account)
        }
    }

    func restoreManagedAccount(accountID: String, consent: AnyManagedIdentityConsent) {
        guard let configuration = managedIdentityConfiguration,
              let scope = managedIdentityScope else { return }
        execute {
            let receipt = try await self.application.restoreManagedAccount(accountID: accountID,
                scope: scope, consent: consent, recovery: configuration.recovery)
            try Task.checkCancellation()
            self.savedAccounts = try await self.application.savedAccounts()
            try await self.didAuthenticate(receipt.account)
        }
    }

    func retryManagedRecovery(accountID: String, consent: AnyManagedIdentityConsent) {
        guard let configuration = managedIdentityConfiguration,
              let scope = managedIdentityScope else { return }
        execute {
            let receipt = try await self.application.completeManagedRecovery(accountID: accountID,
                scope: scope, consent: consent, recovery: configuration.recovery)
            try Task.checkCancellation()
            self.savedAccounts = try await self.application.savedAccounts()
            try await self.didAuthenticate(receipt.account)
        }
    }

    func refreshManagedAccounts(consent: AnyManagedIdentityConsent) {
        guard let configuration = managedIdentityConfiguration,
              let scope = managedIdentityScope else { return }
        execute {
            let accounts = try await self.application.managedRecoveryAccounts(
                scope: scope, consent: consent, recovery: configuration.recovery)
            try Task.checkCancellation()
            self.managedRecoveryAccounts = accounts
        }
    }

    func createAccount() {
        execute {
            let account = try await self.application.createAccount()
            try Task.checkCancellation()
            try await self.didAuthenticate(account)
        }
    }

    func restoreAccount() {
        let phrase = restorePhrase, index = restoreIndex
        restorePhrase = ""
        execute {
            let account = try await self.application.restoreAccount(mnemonic: phrase, derivationIndex: index)
            try Task.checkCancellation()
            try await self.didAuthenticate(account)
        }
    }

    func open(_ metadata: AnyNativeAccount) {
        execute {
            let account = try await self.application.openSavedAccount(id: metadata.id)
            try Task.checkCancellation()
            try await self.didAuthenticate(account)
        }
    }

    private func didAuthenticate(_ account: AnyNativeAccount) async throws {
        try Task.checkCancellation()
        self.account = account
        lastAccountID = account.id
        backupAcknowledged = false
        if account.pendingManagedRecovery != nil {
            recoveryText = ""
            page = .accounts
        } else if account.needsRecoveryBackup {
            let phrase = try await application.recoveryPhrase(accountID: account.id)
            try Task.checkCancellation()
            recoveryText = phrase
            page = .backup
        } else {
            try await loadSpaces()
        }
    }

    func showRecovery() {
        guard let id = account?.id else { return }
        execute {
            let phrase = try await self.application.recoveryPhrase(accountID: id)
            try Task.checkCancellation()
            self.recoveryText = phrase
        }
    }

    func acknowledgeBackup() {
        guard let id = account?.id, backupAcknowledged else { return }
        execute {
            try await self.application.acknowledgeRecoveryBackup(accountID: id)
            let observed = try await self.application.presentationObservation(
                managedReadPolicy: self.managedReadPolicy)
            try Task.checkCancellation()
            self.recoveryText = ""
            self.account = observed.account
            self.started = observed.generation != nil
            self.emergency = observed.emergency
            try await self.loadSpaces()
        }
    }

    private func loadSpaces() async throws {
        let values = try await application.listSpaces()
        try Task.checkCancellation()
        spaces = values
        page = .spaces
    }

    func refreshSpaces() { execute { try await self.loadSpaces() } }

    /// Observe the mounted owner before and after the application actor read.
    /// A snapshot may be displayed or retained as a locator; execution still
    /// enters performDestinationOperation and all original live validation.
    func selectedDestination() async throws -> AnyNativeDestinationSelection {
        try Task.checkCancellation()
        guard operation == nil, suspension == nil, joining == nil else {
            throw AnyNativeApplicationError.busy
        }
        guard let owner = workspace, let lifetime = presentationLifetime else {
            throw AnyHostError.sessionClosed
        }
        let ticket = epoch
        let selected = owner.workspace
        try requireDestinationOwner(owner, lifetime: lifetime, ticket: ticket,
            expectedAccountID: selected.accountID, expectedSpaceID: selected.spaceID)
        let networkID = try await application.selectedDestinationNetworkID(expectedSession: owner.session)
        try Task.checkCancellation()
        guard operation == nil, suspension == nil, joining == nil else {
            throw AnyNativeApplicationError.busy
        }
        try requireDestinationOwner(owner, lifetime: lifetime, ticket: ticket,
            expectedAccountID: selected.accountID, expectedSpaceID: selected.spaceID)
        let displayName = spaces.first {
            Data($0.id.utf8) == Data(selected.spaceID.utf8)
        }?.name ?? ""
        return .init(accountID: selected.accountID, spaceID: selected.spaceID,
            displayName: displayName, networkID: networkID)
    }

    /// Reserves the same slot as account/Space UI operations. Suspension cancels
    /// the typed task and waits until this call has delivered or refused its
    /// result before the application can stop or a new presentation can resume.
    func performDestinationOperation<Value: Sendable>(
        expectedAccountID: String, expectedSpaceID: String,
        _ action: @escaping @Sendable (
            AnyHTTPClient, AnyApplicationSession, AnyHostLease
        ) async throws -> Value
    ) async throws -> Value {
        try Task.checkCancellation()
        guard engineChange.allowsForeground, operation == nil, suspension == nil, joining == nil else {
            throw AnyNativeApplicationError.busy
        }
        guard let owner = workspace, let lifetime = presentationLifetime else {
            throw AnyHostError.sessionClosed
        }
        let ticket = epoch
        try requireDestinationOwner(owner, lifetime: lifetime, ticket: ticket,
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID)

        let completion = AnyNativeDestinationOperationCompletion()
        let work = Task<Value, Error> {
            try Task.checkCancellation()
            return try await owner.session.perform { lease in
                try await action(owner.client, owner.session, lease)
            }
        }
        let drain = Task<Void, Never> {
            await withTaskCancellationHandler {
                await completion.wait()
            } onCancel: {
                work.cancel()
            }
        }
        operation = drain
        busy = true
        defer {
            operation = nil
            if ticket == epoch { busy = false }
            completion.finish()
        }

        let value = try await withTaskCancellationHandler {
            try await work.value
        } onCancel: {
            work.cancel()
        }
        try Task.checkCancellation()
        // No suspension between this MainActor identity check and return.
        try requireDestinationOwner(owner, lifetime: lifetime, ticket: ticket,
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID)
        return value
    }

    func listImportedContent(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        archiveSource: AnyNativeImportedContextArchiveSource
    ) async throws -> [AnyNativeImportedDocumentSummary] {
        try await listImportedContent(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID) { client, session in
                try await AnyNativeImportedContextOwner.openContent(client: client, session: session,
                    preservationReference: preservationReference,
                    preservationJournalDirectory: preservationJournalDirectory,
                    contentReference: contentReference, archiveSource: archiveSource)
            }
    }

    func listImportedContent(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        ordinaryPropertyReference: AnyNativeImportedOrdinaryPropertyReference,
        ordinaryPropertyJournalDirectory: URL,
        archiveSource: AnyNativeImportedContextArchiveSource
    ) async throws -> [AnyNativeImportedDocumentSummary] {
        try await listImportedContent(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID) { client, session in
                try await AnyNativeImportedContextOwner.openContent(client: client, session: session,
                    preservationReference: preservationReference,
                    preservationJournalDirectory: preservationJournalDirectory,
                    contentReference: contentReference,
                    ordinaryPropertyReference: ordinaryPropertyReference,
                    ordinaryPropertyJournalDirectory: ordinaryPropertyJournalDirectory,
                    archiveSource: archiveSource)
            }
    }

    private func listImportedContent(
        expectedAccountID: String, expectedSpaceID: String,
        opening: @escaping @Sendable (
            AnyHTTPClient, AnyApplicationSession
        ) async throws -> AnyNativeImportedContextOwner
    ) async throws -> [AnyNativeImportedDocumentSummary] {
        try await performDestinationOperation(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID) { client, session, outerLease in
                let openingTask = Task { try await opening(client, session) }
                do {
                    let owner = try await withTaskCancellationHandler(operation: {
                        try await openingTask.value
                    }, onCancel: { openingTask.cancel() })
                    let rows = try await owner.withContext { context, lease in
                        try await outerLease.validate()
                        guard lease.generation == outerLease.generation,
                              Data(lease.engineStartedAt.utf8) == Data(outerLease.engineStartedAt.utf8),
                              Data(lease.workspace.accountID.utf8) == Data(outerLease.workspace.accountID.utf8),
                              Data(lease.workspace.spaceID.utf8) == Data(outerLease.workspace.spaceID.utf8),
                              let content = context.content else {
                            throw AnyHostError.wrongWorkspace
                        }
                        // Only completed content mappings are editable routes.
                        // Catalog rows and source IDs never become destination IDs.
                        return content.documents.map {
                            AnyNativeImportedDocumentSummary(
                                destinationObjectID: $0.objectID, nativeTypeID: $0.nativeTypeID)
                        }
                    }
                    await owner.closeAndDrain()
                    try await outerLease.validate()
                    return rows
                } catch {
                    openingTask.cancel()
                    // Preserve and close any actual late opening success, even
                    // if cancellation or a later observation refused delivery.
                    if case .success(let owner) = await openingTask.result {
                        await owner.closeAndDrain()
                    }
                    throw error
                }
            }
    }

    func mountImportedDocument(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        archiveSource: AnyNativeImportedContextArchiveSource,
        destinationObjectID: String
    ) async throws -> AnyNativeImportedDocumentMount {
        try await mountImportedDocument(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID) { library in
                try await AnyNativeImportedDocumentMount.open(library: library,
                    preservationReference: preservationReference,
                    preservationJournalDirectory: preservationJournalDirectory,
                    contentReference: contentReference, archiveSource: archiveSource,
                    destinationObjectID: destinationObjectID)
            }
    }

    func mountImportedDocument(
        expectedAccountID: String, expectedSpaceID: String,
        preservationReference: AnyNativeImportedContextReference,
        preservationJournalDirectory: URL,
        contentReference: AnyNativeImportedContentContextReference,
        ordinaryPropertyReference: AnyNativeImportedOrdinaryPropertyReference,
        ordinaryPropertyJournalDirectory: URL,
        archiveSource: AnyNativeImportedContextArchiveSource,
        destinationObjectID: String
    ) async throws -> AnyNativeImportedDocumentMount {
        try await mountImportedDocument(expectedAccountID: expectedAccountID,
            expectedSpaceID: expectedSpaceID) { library in
                try await AnyNativeImportedDocumentMount.open(library: library,
                    preservationReference: preservationReference,
                    preservationJournalDirectory: preservationJournalDirectory,
                    contentReference: contentReference,
                    ordinaryPropertyReference: ordinaryPropertyReference,
                    ordinaryPropertyJournalDirectory: ordinaryPropertyJournalDirectory,
                    archiveSource: archiveSource, destinationObjectID: destinationObjectID)
            }
    }

    private func mountImportedDocument(
        expectedAccountID: String, expectedSpaceID: String,
        opening: @escaping @MainActor @Sendable (
            AnyLibraryPresentation
        ) async throws -> AnyNativeImportedDocumentMount
    ) async throws -> AnyNativeImportedDocumentMount {
        try Task.checkCancellation()
        guard let owner = workspace, let lifetime = presentationLifetime,
              let library = libraryPresentation else { throw AnyHostError.sessionClosed }
        let ticket = epoch
        try requireDestinationOwner(owner, lifetime: lifetime, ticket: ticket,
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID)
        guard library.session === owner.session, library.lifetime === lifetime,
              library.isReady else { throw AnyHostError.incompleteDocument }
        let expectedSession = owner.session
        let delivery = AnyNativeImportedMountDelivery()
        do {
            let mount = try await performDestinationOperation(expectedAccountID: expectedAccountID,
                expectedSpaceID: expectedSpaceID) { _, session, lease in
                    guard session === expectedSession else { throw AnyHostError.sessionClosed }
                    let mount = try await opening(library)
                    // Retain before the original outer lease or E delivery can
                    // refuse a successful newly-created mount.
                    await MainActor.run { delivery.mount = mount }
                    try await lease.validate()
                    return mount
                }
            try Task.checkCancellation()
            try requireDestinationOwner(owner, lifetime: lifetime, ticket: ticket,
                expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID)
            guard libraryPresentation === library, delivery.mount === mount,
                  !mount.isClosed else { throw AnyHostError.sessionClosed }
            delivery.mount = nil
            return mount
        } catch {
            if let mount = delivery.mount {
                await mount.closeAndDrain()
                delivery.mount = nil
            }
            throw error
        }
    }

    func mountManagedDocument(
        expectedAccountID: String, expectedSpaceID: String,
        objectID: String, expectedLogicalID: UUID
    ) async throws -> AnyNativeManagedDocumentMount {
        try Task.checkCancellation()
        guard let owner = workspace, let lifetime = presentationLifetime,
              let library = libraryPresentation, let managed = managedWorkspace else {
            throw AnyHostError.sessionClosed
        }
        let ticket = epoch
        try requireDestinationOwner(owner, lifetime: lifetime, ticket: ticket,
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID)
        guard library.session === owner.session, library.lifetime === lifetime else {
            throw AnyHostError.wrongWorkspace
        }
        let expectedSession = owner.session
        let delivery = AnyNativeManagedMountDelivery()
        do {
            let mount = try await performDestinationOperation(expectedAccountID: expectedAccountID,
                expectedSpaceID: expectedSpaceID) { _, session, lease in
                    guard session === expectedSession else { throw AnyHostError.sessionClosed }
                    if await !library.isReady { await library.open() }
                    let mount = try await AnyNativeManagedDocumentMount.open(
                        workspace: managed, library: library, objectID: objectID,
                        expectedLogicalID: expectedLogicalID)
                    await MainActor.run { delivery.mount = mount }
                    try await lease.validate()
                    return mount
                }
            try Task.checkCancellation()
            try requireDestinationOwner(owner, lifetime: lifetime, ticket: ticket,
                expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID)
            guard libraryPresentation === library, managedWorkspace === managed,
                  delivery.mount === mount, !mount.isClosed else {
                throw AnyHostError.sessionClosed
            }
            delivery.mount = nil
            return mount
        } catch {
            if let mount = delivery.mount {
                await mount.closeAndDrain()
                delivery.mount = nil
            }
            throw error
        }
    }

    /// Reuses the exact service attached by openSpaceOwned and both existing
    /// presentation operation drains. A display scope never creates authority.
    func performManagedWorkspaceOperation<Value: Sendable>(
        expectedAccountID: String, expectedSpaceID: String,
        _ action: @escaping @Sendable (AnyManagedWorkspaceService) async throws -> Value
    ) async throws -> Value {
        try Task.checkCancellation()
        guard let owner = workspace, let lifetime = presentationLifetime,
              let managed = managedWorkspace else {
            throw AnyHostError.sessionClosed
        }
        let ticket = epoch
        try requireDestinationOwner(owner, lifetime: lifetime, ticket: ticket,
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID)
        guard managed.isCurrent,
              managed.scope.generation == owner.session.generation,
              Data(managed.scope.engineStartedAt.utf8) == Data(owner.session.engineStartedAt.utf8),
              Data(managed.scope.accountID.utf8) == Data(expectedAccountID.utf8),
              Data(managed.scope.spaceID.utf8) == Data(expectedSpaceID.utf8) else {
            throw AnyHostError.wrongWorkspace
        }
        let expectedSession = owner.session
        let value = try await performDestinationOperation(
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID
        ) { _, session, lease in
            guard session === expectedSession else { throw AnyHostError.sessionClosed }
            let value = try await managed.perform { service in
                // The already-bound service keeps its original native
                // account/run/network guard; display IDs cannot replace it.
                try await service.validate()
                return try await action(service)
            }
            try await lease.validate()
            return value
        }
        try Task.checkCancellation()
        // No suspension between the original owner identity check and delivery.
        try requireDestinationOwner(owner, lifetime: lifetime, ticket: ticket,
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID)
        guard managedWorkspace === managed, managed.isCurrent else {
            throw AnyHostError.sessionClosed
        }
        return value
    }

    func managedEditorWorkspace(
        expectedAccountID: String, expectedSpaceID: String
    ) async throws -> AnyNativeManagedWorkspace {
        guard let captured = managedWorkspace else { throw AnyHostError.sessionClosed }
        try await performManagedWorkspaceOperation(
            expectedAccountID: expectedAccountID, expectedSpaceID: expectedSpaceID
        ) { _ in () }
        // The original scoped operation validated epoch, native run and actual
        // account/Space. No suspension occurs before returning that same handle.
        guard managedWorkspace === captured, captured.isCurrent else {
            throw AnyHostError.sessionClosed
        }
        return captured
    }

    private func requireDestinationOwner(
        _ owner: AnyNativeWorkspaceOwner, lifetime: AnyUIPresentationLifetime,
        ticket: UUID, expectedAccountID: String, expectedSpaceID: String
    ) throws {
        guard ticket == epoch, wantsForeground, started, suspension == nil,
              page == .workspace, let current = workspace,
              current.session === owner.session,
              presentationLifetime === lifetime, lifetime.isActive else {
            throw AnyHostError.sessionClosed
        }
        guard let account,
              Data(account.id.utf8) == Data(expectedAccountID.utf8),
              Data(owner.client.expectedAccountID.utf8) == Data(expectedAccountID.utf8),
              Data(owner.workspace.accountID.utf8) == Data(expectedAccountID.utf8),
              Data(owner.workspace.spaceID.utf8) == Data(expectedSpaceID.utf8) else {
            throw AnyHostError.wrongWorkspace
        }
    }

    func showMembers() {
        guard page == .workspace, let workspace, presentationLifetime?.isActive == true else { return }
        do {
            sharingService = try AnyNativeSharingService(owner: workspace)
            showingMembers = true
        } catch { report(error) }
    }

    func joinSpace(invitation: String) async throws -> PinkhaSharingJoinResult {
        guard engineChange.allowsForeground, page == .spaces, started, account != nil,
              operation == nil, suspension == nil, joining == nil else {
            throw AnyNativeApplicationError.busy
        }
        settingsGeneration = UUID()
        let ticket = epoch
        let work = Task { @MainActor in
            let result = try await application.joinSpace(invitation: invitation)
            try Task.checkCancellation()
            guard ticket == epoch, wantsForeground else { throw CancellationError() }
            try await loadSpaces()
            return result
        }
        joining = work
        defer { joining = nil }
        return try await withTaskCancellationHandler {
            try await work.value
        } onCancel: { work.cancel() }
    }

    func createSpace() {
        let name = newSpaceName
        execute {
            let id = try await self.application.createSpace(name: name)
            try Task.checkCancellation()
            self.newSpaceName = ""
            try await self.openSpaceOwned(id: id)
        }
    }

    func openSpace(_ space: AnyNativeSpace) {
        execute { try await self.openSpaceOwned(id: space.id) }
    }

    private func openSpaceOwned(id: String) async throws {
        let owner = try await application.connectSpace(id: id)
        try Task.checkCancellation()
        let key = RecoveryKey(accountID: owner.workspace.accountID, spaceID: owner.workspace.spaceID)
        let recovery = recoveries[key] ?? AnyNativeLibraryRecovery(workspace: owner.workspace)
        recoveries[key] = recovery
        let lifetime = AnyUIPresentationLifetime()
        let library = AnyLibraryPresentation(client: owner.client, session: owner.session,
            objects: owner.objects, blocks: owner.blocks, capabilities: owner.capabilities,
            lifetime: lifetime, recovery: recovery, personalNavigation: owner.personalNavigation,
            sharedHanlinConversationForDocument: sharedHanlinConversationForDocument)
        let managed: AnyNativeManagedWorkspace?
        do {
            if usesManagedWorkspace {
                let networkID = try await application.selectedDestinationNetworkID(expectedSession: owner.session)
                let service = try await AnyManagedWorkspaceService.attach(client: owner.client,
                    session: owner.session, journal: owner.journal, objects: owner.objects,
                    blocks: owner.blocks, expectedNetworkID: networkID)
                try Task.checkCancellation()
                let name = spaces.first { $0.id.utf8.elementsEqual(id.utf8) }?.name ?? ""
                managed = try AnyNativeManagedWorkspace(service: service, displayName: name,
                    lifetime: lifetime, recovery: recovery, expectedNetworkID: networkID,
                    closeWorkspace: { [weak self] in
                        await self?.closeWorkspace(expectedSession: owner.session)
                    })
            } else { managed = nil }
            if !engineChange.allowsForeground {
                let networkID = try await application.selectedDestinationNetworkID(expectedSession: owner.session)
                guard started, wantsForeground, suspension == nil, lifetime.isActive,
                      let account, account.id.utf8.elementsEqual(owner.workspace.accountID.utf8),
                      owner.client.expectedAccountID.utf8.elementsEqual(account.id.utf8) else {
                    throw AnyHostError.sessionClosed
                }
                try engineChange.validateBeforePublish(.workspace(.init(accountID: account.id,
                    spaceID: owner.workspace.spaceID, displayName: "", networkID: networkID)))
            }
        } catch {
            lifetime.revoke()
            await lifetime.drain()
            try? await application.closeSpace()
            throw error
        }
        libraryRecovery = recovery
        managedWorkspace = managed
        workspace = owner
        presentationLifetime = lifetime
        libraryPresentation = library
        lastSpaceID = id
        page = .workspace
    }

    func closeWorkspace(expectedSession: AnyApplicationSession) async {
        guard workspace?.session === expectedSession else { return }
        let task = execute {
            guard self.workspace?.session === expectedSession else { return }
            self.showingMembers = false
            self.sharingService = nil
            let lifetime = self.presentationLifetime
            lifetime?.revoke()
            await lifetime?.drain()
            try await self.application.closeSpace()
            try Task.checkCancellation()
            self.workspace = nil
            self.presentationLifetime = nil
            self.libraryPresentation = nil
            self.managedWorkspace = nil
            self.lastSpaceID = nil
            try await self.loadSpaces()
        }
        await task?.value
    }

    func signOut() {
        execute {
            self.showingMembers = false
            self.showingJoin = false
            self.sharingService = nil
            self.presentationLifetime?.revoke()
            await self.presentationLifetime?.drain()
            try await self.application.signOut()
            self.workspace = nil
            self.presentationLifetime = nil
            self.libraryPresentation = nil
            self.managedWorkspace = nil
            self.account = nil
            self.lastAccountID = nil
            self.lastSpaceID = nil
            self.recoveryText = ""
            self.savedAccounts = try await self.application.savedAccounts()
            self.page = .accounts
        }
    }

    func suspend(forEngineChange: Bool = false) {
        if !forEngineChange { engineChange.recordSuspension() }
        settingsGeneration = UUID()
        wantsForeground = false
        recoveryText = ""
        restorePhrase = ""
        showingMembers = false
        showingJoin = false
        sharingService = nil
        presentationLifetime?.revoke()
        guard suspension == nil else { return }
        guard started || operation != nil || joining != nil || workspace != nil || emergency != nil else { return }
        epoch = UUID()
        let pending = operation
        pending?.cancel()
        let pendingJoin = joining
        pendingJoin?.cancel()
        let lifetime = presentationLifetime
        let stopSignal = emergency
        page = .starting
        backgroundTask = UIApplication.shared.beginBackgroundTask(withName: "Close native workspace") { [weak self] in
            stopSignal?.requestStop()
            Task { @MainActor in self?.endBackgroundTask() }
        }
        suspension = Task {
            await pending?.value
            _ = try? await pendingJoin?.value
            await lifetime?.drain()
            await application.stopPresentation(managedReadPolicy: managedReadPolicy)
            workspace = nil
            presentationLifetime = nil
            libraryPresentation = nil
            managedWorkspace = nil
            managedIdentityScope = nil
            managedRecoveryAccounts = []
            emergency = nil
            account = nil
            started = false
            busy = false
            endBackgroundTask()
            suspension = nil
            if wantsForeground { resume() }
        }
    }

    func waitForSuspension() async { await suspension?.value }

    private func endBackgroundTask() {
        guard backgroundTask != .invalid else { return }
        UIApplication.shared.endBackgroundTask(backgroundTask)
        backgroundTask = .invalid
    }

    @discardableResult
    private func execute(allowEngineResume: Bool = false,
                         _ action: @escaping @MainActor () async throws -> Void) -> Task<Void, Never>? {
        guard allowEngineResume || engineChange.allowsForeground else { return nil }
        guard operation == nil, suspension == nil, joining == nil else { return nil }
        settingsGeneration = UUID()
        let openingGeneration = settingsGeneration
        if allowEngineResume { stagedResumeFailure = nil }
        busy = true
        let ticket = epoch
        let task = Task {
            defer {
                operation = nil
                if ticket == epoch { busy = false }
            }
            do {
                try await action()
                if allowEngineResume, ticket == epoch, !Task.isCancelled {
                    successfulResumeGeneration = settingsGeneration
                }
            } catch is CancellationError { }
            catch {
                let operationError = error
                if allowEngineResume, !engineChange.allowsForeground {
                    // Do not collapse a rejected identity into the generic
                    // closed state handled by ordinary presentation startup.
                    stagedResumeFailure = (openingGeneration, operationError)
                }
                do {
                    let observed = try await application.presentationObservation(
                        managedReadPolicy: managedReadPolicy)
                    guard ticket == epoch, !Task.isCancelled else { return }
                    started = observed.generation != nil
                    emergency = observed.emergency
                    if let saved = try? observed.savedAccounts.get() { savedAccounts = saved }
                    if let pending = observed.pendingAccount {
                        account = pending
                        lastAccountID = pending.id
                        recoveryText = ""
                        backupAcknowledged = false
                        page = pending.pendingManagedRecovery == nil ? .backup : .accounts
                    } else if page == .starting || !started {
                        page = .accounts
                    }
                    report(operationError)
                } catch {
                    guard ticket == epoch, !Task.isCancelled else { return }
                    // Retain the original owner/lifetime handles for the
                    // existing awaited suspension drain, but expose no account
                    // or mounted workspace from a rejected runtime observation.
                    presentationLifetime?.revoke()
                    started = false
                    emergency = nil
                    account = nil
                    savedAccounts = []
                    spaces = []
                    managedIdentityScope = nil
                    managedRecoveryAccounts = []
                    recoveryText = ""
                    restorePhrase = ""
                    backupAcknowledged = false
                    showingMembers = false
                    showingJoin = false
                    sharingService = nil
                    page = .accounts
                    report(error)
                }
            }
        }
        operation = task
        return task
    }

    private func report(_ error: any Error) {
        // Recovery phrases, control tokens, raw responses and private push keys
        // never enter user diagnostics or logs.
        if case AnyNativeApplicationError.managedReadPolicyMismatch = error {
            errorMessage = AnyUIErrorText.text(
                "מדיניות הרשת של המסך אינה תואמת להפעלה הפעילה. סגור את ההפעלה הקיימת דרך המארח ונסה שוב.",
                "This presentation's network policy differs from the active runtime. Close the existing session through its host and try again.")
            return
        }
        if !pendingManagedAccounts.isEmpty {
            errorMessage = hasUnavailableManagedRecovery
                ? AnyUIErrorText.text(
                    "ספק השחזור של החשבון אינו זמין במארח הזה. יש להשתמש באותו ספק ובאותה רשת.",
                    "This account's recovery provider is unavailable in this host. Use the same provider and network.")
                : AnyUIErrorText.text(
                    "השחזור המוגן עדיין לא אושר. החשבון נשמר להמשך; נסה להשלים את השחזור עבור אותו חשבון.",
                    "Protected recovery is not confirmed yet. This account is retained for retry; finish recovery for the same account.")
            return
        }
        switch error {
        case AnyNativeApplicationError.recoveryBackupRequired:
            errorMessage = AnyUIErrorText.text("יש לשמור את ביטוי השחזור לפני פתיחת המרחב.",
                "Save your recovery phrase before opening the Space.")
        case AnyEngineError.writeUncertain, AnyHostError.writeUncertain:
            errorMessage = AnyUIErrorText.text("עדיין לא ניתן לאשר את תוצאת הפעולה. רענן את המרחב לפני ניסיון נוסף.",
                "The result of the operation cannot be confirmed yet. Refresh the Space before trying again.")
        case AnyEmbeddedRuntimeError.unexpectedVersion, AnyEmbeddedRuntimeError.unsupportedManagedReadPolicy,
             AnyUIActivationError.unexpectedRuntimeContract:
            errorMessage = AnyUIErrorText.text("גרסת האפליקציה אינה תואמת למנוע. יש להתקין בנייה תואמת.",
                "This app version does not match the engine. Install a matching build.")
        case AnyNativeApplicationError.secureStorageUnavailable:
            errorMessage = AnyUIErrorText.text("לא ניתן לשמור כעת את החשבון במכשיר. שמור את ביטוי השחזור המוצג במסך הגיבוי ונסה שוב; פתיחת מסמכים תתאפשר לאחר שהשמירה תאושר.",
                "Your account cannot be saved on this device right now. Keep the recovery phrase shown on the backup screen and try again. Documents will become available after saving is confirmed.")
        case AnyNativeApplicationError.busy:
            errorMessage = AnyUIErrorText.text("פעולה אחרת עדיין מסתיימת. נסה שוב לאחר סיומה.",
                "Another operation is still finishing. Try again after it completes.")
        default:
            errorMessage = AnyUIErrorText.text("הפעולה לא הושלמה. אפשר לנסות שוב או לפתוח מחדש את האפליקציה.",
                "The operation did not complete. Try again or reopen the app.")
        }
    }
}
