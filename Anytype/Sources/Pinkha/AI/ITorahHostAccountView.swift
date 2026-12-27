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

    static func linkedToken(_ data: Data, selection: String) -> String? {
        guard !selection.isEmpty, case .linked = resolve(data, selection: selection),
              let snapshot = try? JSONDecoder().decode(Snapshot.self, from: data) else { return nil }
        return snapshot.sessions.first { $0.account.subject == snapshot.activeSubject }?.sessionToken
    }

    static var selectedFingerprint: String {
        UserDefaults.standard.string(forKey: "itorah.host.selectedSubjectHash.v1") ?? ""
    }

    static func activeToken(matching selection: String) throws -> String {
        guard selection == selectedFingerprint, case .success(let data) = snapshotData(),
              let token = linkedToken(data, selection: selection) else { throw SnapshotError.unavailable }
        return token
    }

    private enum SnapshotError: Error { case signedOut, unavailable }

    static func read(selection: String) -> State {
        switch snapshotData() {
        case .success(let data): return resolve(data, selection: selection)
        case .failure(.signedOut): return .signedOut
        case .failure(.unavailable): return .unavailable
        }
    }

    private static func snapshotData() -> Result<Data, SnapshotError> {
        guard Bundle.main.bundleIdentifier == AppDescriptor.pinkha.bundleIdentifier,
              let group = Bundle.main.object(forInfoDictionaryKey: "SharedKeychainAccessGroup") as? String,
              group == "NA6HPWARQ2.com.itorah.shared.credentials",
              SharedPreferencesStore.shared.appGroupStatus == .available else { return .failure(.unavailable) }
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
        if status == errSecItemNotFound { return .failure(.signedOut) }
        guard status == errSecSuccess, let data = result as? Data else { return .failure(.unavailable) }
        return .success(data)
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
    @Environment(\.openURL) private var openURL
    @AppStorage("itorah.host.selectedSubjectHash.v1") private var selection = ""
    @State private var state: ITorahHostBinding.State?
    @State private var request: ITorahHostBinding.Identity?
    @State private var generation = 0

    private func label(_ key: String.LocalizationValue) -> String {
        String(localized: key, table: "PinkhaITorahAccount", bundle: .main, locale: locale)
    }

    var body: some View {
        VStack(spacing: 0) {
            DragIndicator()
            TitleView(title: label("iTorah Account"))
            ScrollView(showsIndicators: false) {
                VStack(spacing: 0) {
                    status
                    actions
                }
                .padding(.horizontal, 20)
            }
        }
        .background(Color.Background.secondary)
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

    @ViewBuilder
    private var status: some View {
        switch state {
        case .none:
            CircleLoadingView()
                .frame(width: 24, height: 24)
                .frame(maxWidth: .infinity)
                .frame(height: 52)
        case .signedOut: statusRow(label("Signed out"))
        case .unavailable: statusRow(label("Shared storage is unavailable."))
        case .changed: statusRow(label("Account changed."))
        case .candidate(let identity): statusRow(identity.label, color: Color.Text.primary)
        case .linked(let identity):
            statusRow(identity.label, color: Color.Text.primary, isConnected: true)
                .accessibilityElement(children: .combine)
                .accessibilityIdentifier("itorah.host.connected")
        }
    }

    private func statusRow(_ text: String, color: Color = Color.Text.secondary, isConnected: Bool = false) -> some View {
        HStack(spacing: 12) {
            AnytypeText(text, style: .uxBodyRegular)
                .foregroundStyle(color)
            Spacer()
            if isConnected {
                Image(asset: .X24.tick)
                    .foregroundStyle(Color.Control.primary)
                    .accessibilityHidden(true)
            }
        }
        .frame(minHeight: 52)
        .newDivider()
    }

    @ViewBuilder
    private var actions: some View {
        Group {
            if case .candidate(let identity) = state {
                SettingsSectionItemView(
                    name: selection.isEmpty ? label("Connect this account") : label("Switch to this account"),
                    onTap: {
                        request = identity
                        generation += 1
                    }
                )
                .accessibilityIdentifier("itorah.host.connect")
            }
            SettingsSectionItemView(name: label("Refresh"), decoration: nil, onTap: {
                request = nil
                generation += 1
            })
        }
        .disabled(state == nil)
        if let url = URL(string: "itorahsettings://account") {
            SettingsSectionItemView(name: label("Open iTorah Account"), onTap: { openURL(url) })
        }
        if !selection.isEmpty {
            SettingsSectionItemView(
                name: label("Disconnect on this app"),
                textColor: .Pure.red,
                decoration: nil,
                onTap: {
                    selection = ""
                    request = nil
                    generation += 1
                }
            )
            .disabled(state == nil)
        }
    }
}
