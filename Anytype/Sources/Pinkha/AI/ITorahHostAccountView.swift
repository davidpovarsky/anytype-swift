import CryptoKit
import Foundation
import Security
import SharedSettingsKit
import SwiftUI

// The shared account is independent of the host's local identity and credentials.
// Never fall back to an unscoped Keychain query or to the first saved account.
enum ITorahHostBinding {
    struct Identity: Equatable, Sendable {
        let fingerprint: String
        let label: String
    }

    enum State: Equatable, Sendable {
        case unavailable, signedOut, changed
        case candidate(Identity), linked(Identity)
    }

    private struct Snapshot: Decodable {
        let activeSubject: String?
        let sessions: [Session]
        struct Session: Decodable {
            let account: Account
            let sessionToken: String
        }
        struct Account: Decodable {
            let subject: String
            let username: String
            let display_name: String
        }
    }

    static func resolve(_ data: Data, selection: String) -> State {
        guard let snapshot = try? JSONDecoder().decode(Snapshot.self, from: data) else { return .unavailable }
        guard let active = snapshot.activeSubject, !active.isEmpty else { return .signedOut }
        let matches = snapshot.sessions.filter { $0.account.subject == active }
        guard matches.count == 1, let session = matches.first,
              !session.sessionToken.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return .unavailable }
        let digest = Data(SHA256.hash(data: Data(active.utf8))).base64EncodedString()
        let name = session.account.display_name.trimmingCharacters(in: .whitespacesAndNewlines)
        let identity = Identity(fingerprint: digest, label: name.isEmpty ? session.account.username : name)
        return digest == selection ? .linked(identity) : .candidate(identity)
    }

    static func read(selection: String) -> State {
        guard Bundle.main.bundleIdentifier == AppDescriptor.pinkha.bundleIdentifier,
              let group = Bundle.main.object(forInfoDictionaryKey: "SharedKeychainAccessGroup") as? String,
              group == "NA6HPWARQ2.com.itorah.shared.credentials",
              SharedPreferencesStore.shared.appGroupStatus == .available else { return .unavailable }
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrAccessGroup as String: group,
            kSecAttrService as String: "com.itorah.shared.account.sessions.v1",
            kSecAttrAccount as String: "sessions-snapshot-v1",
            kSecReturnData as String: true,
            kSecMatchLimit as String: kSecMatchLimitOne
        ]
        var result: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &result)
        if status == errSecItemNotFound { return .signedOut }
        guard status == errSecSuccess, let data = result as? Data else { return .unavailable }
        return resolve(data, selection: selection)
    }

    static func connect(_ requested: Identity) -> State {
        guard read(selection: "") == .candidate(requested) else { return .changed }
        let version = Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? ""
        guard let receipt = try? SharedAppClient(app: .pinkha).connect(version: version),
              receipt.keychainVerifiedAt != nil else { return .unavailable }
        let result = read(selection: requested.fingerprint)
        return result == .linked(requested) ? result : .changed
    }
}

@MainActor
struct ITorahHostAccountView: View {
    @Environment(\.locale) private var locale
    @Environment(\.scenePhase) private var scene
    @AppStorage("itorah.host.selectedSubjectHash.v1") private var selection = ""
    @State private var state: ITorahHostBinding.State?
    @State private var request: ITorahHostBinding.Identity?
    @State private var generation = 0

    private func label(_ en: String, _ he: String) -> String {
        locale.language.languageCode?.identifier == "he" ? he : en
    }

    var body: some View {
        Form {
            Section {
                switch state {
                case .none: ProgressView()
                case .signedOut: Text(label("Sign in using iTorah Account.", "יש להתחבר באפליקציית חשבון iTorah."))
                case .unavailable: Text(label("Shared storage is unavailable.", "האחסון המשותף אינו זמין."))
                case .changed: Text(label("Account changed. Refresh and choose again.", "החשבון השתנה. יש לרענן ולבחור שוב."))
                case .candidate(let identity):
                    Text(verbatim: identity.label)
                    Button(selection.isEmpty ? label("Connect this account", "חיבור החשבון הזה") :
                        label("Switch to this account", "מעבר לחשבון הזה")) {
                        request = identity
                        generation += 1
                    }
                    .accessibilityIdentifier("itorah.host.connect")
                case .linked(let identity):
                    Label(identity.label, systemImage: "checkmark.circle.fill")
                        .accessibilityIdentifier("itorah.host.connected")
                }
                if !selection.isEmpty {
                    Button(label("Disconnect on this app", "ניתוק ביישום הזה"), role: .destructive) {
                        selection = ""
                        request = nil
                        generation += 1
                    }
                }
            } footer: {
                Text(label("Your local profile and provider keys stay unchanged.",
                           "הפרופיל המקומי ומפתחות הספקים יישארו ללא שינוי."))
            }
            .disabled(state == nil)
            Section {
                Button(label("Refresh", "רענון")) { request = nil; generation += 1 }
                    .disabled(state == nil)
                if let url = URL(string: "itorahsettings://account") {
                    Link(label("Open iTorah Account", "פתיחת חשבון iTorah"), destination: url)
                }
            }
        }
        .navigationTitle(label("iTorah Account", "חשבון iTorah"))
        .onChange(of: scene) { _, _ in
            state = nil
            request = nil
            generation += 1
        }
        .task(id: generation) {
            guard scene == .active else { return }
            state = nil
            let current = selection
            let pending = request
            let result = await Task.detached(priority: .userInitiated) {
                if let pending { return ITorahHostBinding.connect(pending) }
                return ITorahHostBinding.read(selection: current)
            }.value
            guard !Task.isCancelled else { return }
            if case .linked(let account) = result, pending != nil { selection = account.fingerprint }
            request = nil
            state = result
        }
    }
}