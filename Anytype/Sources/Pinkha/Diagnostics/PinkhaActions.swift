import Core
import FeedbackUI
import SwiftUI
import AppIntents
import iTorahShortcutsKit
import iTorahShortcutsActions

@MainActor
enum PinkhaSignals {
    static let privacy = DiagnosticsPrivacy()

    static func begin(_ component: DiagnosticEvent.Component) -> @MainActor @Sendable (DiagnosticsPrivacy.OperationResult) -> Void {
        let operation = privacy.beginOperation(component)
        return { result in
            if let operation { privacy.endOperation(operation, as: result) }
        }
    }
}

struct PinkhaSupportRows: View {
    @AppStorage(PinkhaSelectionTransfer.key) private var enabled = false
    @Environment(\.locale) private var locale
    @State private var showingFeedback = false

    var body: some View {
        Toggle("iTorah Actions", isOn: $enabled)
            .accessibilityIdentifier("pinkha.actions.enabled")
            .onChange(of: enabled) { _, value in
                if !value { PinkhaSelectionTransfer.shared.cancel() }
            }
        Button { showingFeedback = true } label: {
            Label(locale.language.languageCode?.identifier == "he" ? "משוב" : "Feedback",
                  systemImage: "bubble.left")
                .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
        }
        .accessibilityIdentifier("pinkha.actions.feedback")
        .sheet(isPresented: $showingFeedback) {
            NavigationStack {
                FeedbackComposeView(privacy: PinkhaSignals.privacy, isSheet: true, transport: nil)
            }
        }
    }
}

/// Holds an expiring read capability, never a registry of spaces or documents.
/// The live owner runs its own final check after the asynchronous provider read.
@MainActor
final class PinkhaSelectionTransfer {
    nonisolated static let key = "pinkha.actions.selection.enabled"
    static let shared = PinkhaSelectionTransfer()
    private let defaults: UserDefaults
    enum Refusal: Error { case disabled, invalid, expired, revoked }
    private struct Request {
        let id: UUID
        let owner: ObjectIdentifier
        let expires: ContinuousClock.Instant
        let validate: @MainActor () throws -> Void
        let read: @MainActor () async throws -> String
        let finish: @MainActor @Sendable (DiagnosticsPrivacy.OperationResult) -> Void
    }
    private var pending: Request?
    private var consuming: UUID?
    init(defaults: UserDefaults = .standard) { self.defaults = defaults }
    var enabled: Bool { defaults.bool(forKey: Self.key) }

    func cancel(owner: ObjectIdentifier? = nil) {
        guard let request = pending, owner == nil || request.owner == owner else { return }
        pending = nil
        request.finish(.cancel)
    }

    func issue(owner: ObjectIdentifier, now: ContinuousClock.Instant = .now,
               validate: @escaping @MainActor () throws -> Void,
               read: @escaping @MainActor () async throws -> String) throws -> (UUID, URL) {
        guard enabled else { throw Refusal.disabled }
        // UIKit may still be dismissing the confirmation. Only hand off an opaque ID
        // here. Both access checks in claim require the unobscured editor.
        let id = UUID()
        var components = URLComponents()
        components.scheme = "shortcuts"
        components.host = "run-shortcut"
        components.queryItems = [.init(name: "name", value: "iTorah Actions"),
                                 .init(name: "input", value: "text"), .init(name: "text", value: id.uuidString)]
        guard let url = components.url else { throw Refusal.invalid }
        cancel()
        pending = Request(id: id, owner: owner, expires: now + .seconds(90),
                          validate: validate, read: read, finish: PinkhaSignals.begin(.actions))
        Task { [weak self] in
            try? await Task.sleep(for: .seconds(90))
            self?.complete(id, .timeout)
        }
        return (id, url)
    }

    func complete(_ id: UUID, _ result: DiagnosticsPrivacy.OperationResult) {
        guard let current = pending, current.id == id else { return }
        pending = nil
        current.finish(result)
    }

    func claim(_ reference: String) async throws -> String {
        guard let request = pending, request.id.uuidString == reference, consuming == nil else { throw Refusal.invalid }
        consuming = request.id
        defer { consuming = nil }
        do {
            try check(request)
            let value = try await request.read()
            try check(request)
            guard !value.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { throw Refusal.invalid }
            var payload = BridgePayload()
            payload.text = value
            try payload.validate()
            try BridgeShortcutRoute(name: "iTorah Actions", input: .text).validate(payload: payload, files: [])
            complete(request.id, .success)
            return value
        } catch {
            complete(request.id, error is CancellationError ? .cancel : .failure)
            throw error
        }
    }

    private func check(_ request: Request) throws {
        try Task.checkCancellation()
        guard pending?.id == request.id else { throw Refusal.revoked }
        guard enabled else { throw Refusal.disabled }
        guard ContinuousClock.now < request.expires else { throw Refusal.expired }
        try request.validate()
    }
}

struct ReceivePinkhaSelection: AppIntent {
    static let title: LocalizedStringResource = "Receive Pinkha selection"
    static let supportedModes: IntentModes = .foreground
    static let authenticationPolicy: IntentAuthenticationPolicy = .requiresLocalDeviceAuthentication
    @Parameter(title: "Request ID") var requestID: String

    @MainActor
    func perform() async throws -> some IntentResult & ReturnsValue<String> & ShowsSnippetView {
        let text = try await PinkhaSelectionTransfer.shared.claim(requestID)
        let receipt = NativeSnippetContent.richItem(title: "Pinkha", subtitle: "")
        return .result(value: text, view: NativeSnippetContentView(content: receipt))
    }
}
