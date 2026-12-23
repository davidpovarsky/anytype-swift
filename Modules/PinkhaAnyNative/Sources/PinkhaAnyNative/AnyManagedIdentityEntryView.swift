import SwiftUI
import Assets
import PinkhaAnyRuntime
import PinkhaAnyUI
import PinkhaManagedIdentity

/// Explicit host configuration. The caller chooses the existing authorized
/// keychain group and shares this namespace/provider across its managed hosts.
public struct AnyNativeManagedIdentityConfiguration: Sendable {
    public let namespace: String
    public let recovery: any AnyManagedIdentityRecoveryProvider
    public let providerDisplayName: String

    public init(namespace: String, recovery: any AnyManagedIdentityRecoveryProvider,
                providerDisplayName: String) throws {
        guard !namespace.isEmpty, namespace.utf8.count <= 180,
              !providerDisplayName.isEmpty, providerDisplayName.utf8.count <= 160 else {
            throw AnyNativeApplicationError.invalidConfiguration
        }
        self.namespace = namespace; self.recovery = recovery
        self.providerDisplayName = providerDisplayName
    }

    /// Synthetic shared-store launch scopes stay isolated from normal accounts.
    /// The existing real App Group/keychain entitlement is still required.
    public static func managedInterop(launch: AnyNativeLaunchConfiguration) throws -> Self {
        guard launch.usesSharedStore,
              let id = try AnyManagedInteropDirectory.scopeID(for: launch.credentialService) else {
            throw AnyNativeApplicationError.invalidConfiguration
        }
        let suffix = id.uuidString.lowercased()
        let provider = try AnyManagedKeychainIdentityRecovery(
            service: "io.itorah.managed.recovery." + suffix,
            accessGroup: AnyManagedInteropDirectory.groupID)
        return try Self(namespace: "io.itorah.managed." + suffix, recovery: provider,
            providerDisplayName: "iCloud Keychain")
    }
}

/// Insert these rows inside the original account list. This
/// view retains only explicit opt-in state. The original root owns all async
/// actions, busy state, cancellation, account transitions and native shutdown.
@MainActor
public struct AnyManagedIdentityEntryView: View {
    private let configuration: AnyNativeManagedIdentityConfiguration
    private let scope: AnyManagedIdentityScope
    private let recoverableAccounts: [AnyManagedIdentityBinding]
    private let pendingAccounts: [AnyNativeAccount]
    private let available: Bool
    private let busy: Bool
    private let onCreate: @MainActor (AnyManagedIdentityConsent) -> Void
    private let onRestore: @MainActor (String, AnyManagedIdentityConsent) -> Void
    private let onRetry: @MainActor (String, AnyManagedIdentityConsent) -> Void
    private let onRefresh: @MainActor (AnyManagedIdentityConsent) -> Void
    @State private var acceptsManagedContent = false
    @State private var acceptsIdentityRecovery = false

    public init(configuration: AnyNativeManagedIdentityConfiguration,
                scope: AnyManagedIdentityScope,
                recoverableAccounts: [AnyManagedIdentityBinding],
                pendingAccounts: [AnyNativeAccount] = [],
                available: Bool, busy: Bool,
                onCreate: @escaping @MainActor (AnyManagedIdentityConsent) -> Void,
                onRestore: @escaping @MainActor (String, AnyManagedIdentityConsent) -> Void,
                onRetry: @escaping @MainActor (String, AnyManagedIdentityConsent) -> Void,
                onRefresh: @escaping @MainActor (AnyManagedIdentityConsent) -> Void) {
        self.configuration = configuration; self.scope = scope
        self.recoverableAccounts = recoverableAccounts; self.pendingAccounts = pendingAccounts
        self.available = available; self.busy = busy
        self.onCreate = onCreate; self.onRestore = onRestore
        self.onRetry = onRetry; self.onRefresh = onRefresh
    }

    public var body: some View {
        Group {
            AnyNativeSection(text("מסמכים משותפים", "Shared documents")) {
                AnyNativeNote(text("מסמכים במצב זה נשמרים באחסון מנוהל. שירות האחסון יכול לקרוא את התוכן.",
                          "Documents in this mode use managed storage. The storage service can read their content."))
                AnyNativeToggle(text("אני מסכים לשמירת תוכן באחסון מנוהל",
                            "I agree to managed content storage"), isOn: $acceptsManagedContent)
                    .accessibilityIdentifier("any-managed-content-consent")
                AnyNativeToggle(text("הפעלת שחזור זהות מוגן ללא שמירת מילות שחזור",
                            "Use protected identity recovery without managing a recovery phrase"),
                       isOn: $acceptsIdentityRecovery)
                    .accessibilityIdentifier("any-managed-identity-consent")
                Button {
                    if let consent { onCreate(consent) }
                } label: { AnyNativeRow(text("יצירת חשבון מנוהל", "Create managed account"), icon: .X24.addMembers) }
                .buttonStyle(.plain)
                .accessibilityIdentifier("any-managed-account-create")
                .disabled(!canAct || !pendingAccounts.isEmpty)
                AnyNativeNote(text("זהות החשבון נשמרת באופן מוגן ב־", "Your account identity is protected in ")
                    + configuration.providerDisplayName + ".")
            }

            if !pendingAccounts.isEmpty {
                AnyNativeSection(text("השלמת שחזור מוגן", "Finish protected recovery")) {
                    ForEach(pendingAccounts) { account in
                        Button {
                            if let consent { onRetry(account.id, consent) }
                        } label: {
                            AnyNativeRow(text("המשך לחשבון ", "Continue account ") + String(account.id.suffix(8)),
                                         icon: .X24.replace)
                        }
                        .buttonStyle(.plain)
                        .accessibilityIdentifier("any-managed-account-retry")
                        .disabled(!canAct)
                    }
                }
            }

            AnyNativeSection(text("שחזור חשבון מנוהל", "Restore managed account")) {
                Button {
                    if let consent { onRefresh(consent) }
                } label: { AnyNativeRow(text("חיפוש חשבונות לשחזור", "Find recoverable accounts"), icon: .X24.search) }
                .buttonStyle(.plain)
                .accessibilityIdentifier("any-managed-accounts-refresh")
                .disabled(!canAct)
                ForEach(recoverableAccounts, id: \.recordID) { binding in
                    Button {
                        if let consent { onRestore(binding.accountID, consent) }
                    } label: {
                        AnyNativeRow(text("פתיחת חשבון ", "Open account ") + String(binding.accountID.suffix(8)),
                                     icon: .X24.member) { AnyNativeDisclosureIndicator() }
                    }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("any-managed-account-restore")
                    .disabled(!canAct)
                }
                AnyNativeNote(text("החשבונות מופיעים כאשר השחזור המוגן זמין במכשיר הזה. לפתיחה במכשיר נוסף, השחזור המוגן צריך להיות מסונכרן גם אליו.",
                          "Accounts appear when protected recovery is available on this device. To open an account on another device, protected recovery must also be synchronized there."))
            }
        }
    }

    private var canAct: Bool { available && !busy && consent != nil }
    private var consent: AnyManagedIdentityConsent? {
        guard scope.namespace == configuration.namespace else { return nil }
        return try? AnyManagedIdentityConsent(scope: scope, providerID: configuration.recovery.identifier,
            serverReadableContentAcknowledged: acceptsManagedContent,
            protectedIdentityRecoveryAcknowledged: acceptsIdentityRecovery)
    }
    private func text(_ hebrew: String, _ english: String) -> String {
        AnyUIErrorText.text(hebrew, english)
    }
}
