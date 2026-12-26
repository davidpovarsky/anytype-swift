import AnytypeCore
import Factory
import Foundation
import Observation
import PinkhaKit
import Services

/// Adds the sample channel as a space of its own: once for a new account, and again only when the
/// learner asks for it in Settings. A channel the learner deleted is never brought back.
@MainActor
@Observable
final class PinkhaSampleChannelInstaller {
    static let shared = PinkhaSampleChannelInstaller()

    private(set) var isAdding = false
    @ObservationIgnored private var resumed: Set<String> = []

    /// Accounts whose channel was started and not finished, with the space it was written to
    /// ("" before there is one). Closing the app in the middle must not leave half a channel.
    @ObservationIgnored private var unfinished: [String: String] {
        get { UserDefaults.standard.dictionary(forKey: Self.unfinishedKey) as? [String: String] ?? [:] }
        set { UserDefaults.standard.set(newValue, forKey: Self.unfinishedKey) }
    }
    private static let unfinishedKey = "pinkha.sample-channel.unfinished.v1"

    @ObservationIgnored @Injected(\.workspaceService) private var workspaces: any WorkspaceServiceProtocol
    @ObservationIgnored @Injected(\.accountManager) private var accounts: any AccountManagerProtocol

    /// Runs beside the signup, so a problem here can never stop it.
    func addForNewAccount() {
        let account = accounts.account.id
        guard PinkhaRuntime.enabled, let channel = PinkhaSampleChannel.bundled, !account.isEmpty else { return }
        unfinished[account] = ""
        resumed.insert(account)
        Task { _ = try? await add(channel, retryAtNextLaunch: true) }
    }

    /// Once per launch, for a channel that an earlier launch did not finish.
    func resumeIfNeeded() {
        let account = accounts.account.id
        guard PinkhaRuntime.enabled, !isAdding, !account.isEmpty, unfinished[account] != nil,
              let channel = PinkhaSampleChannel.bundled, resumed.insert(account).inserted else { return }
        Task { _ = try? await add(channel, retryAtNextLaunch: true) }
    }

    /// Returns the new space. A failure removes what was written; the learner who pressed the button
    /// sees it and can press again, while a new account gets another try at the next launch.
    @discardableResult
    func add(_ channel: PinkhaSampleChannel, retryAtNextLaunch: Bool = false) async throws -> String {
        guard !isAdding else { throw CancellationError() }
        isAdding = true
        defer { isAdding = false }
        let account = accounts.account.id
        // Only a space this installer made and never finished is removed here.
        if let half = unfinished[account], !half.isEmpty { try? await workspaces.deleteSpace(spaceId: half) }
        unfinished[account] = retryAtNextLaunch ? "" : nil
        let spaceID = try await workspaces.createSpace(
            name: channel.title, iconOption: IconColorStorage.randomOption(), accessType: .private,
            useCase: .none, withChat: false, spaceType: .regular).spaceID
        unfinished[account] = spaceID
        do {
            let manifest = try await Container.shared.pinkhaBootstrapService().bootstrapSpace(spaceId: spaceID)
            let ids = try await PinkhaHeartSampleChannelWriter().write(channel, spaceID: spaceID, manifest: manifest)
            // Also spares the learner Anytype's question about choosing a homepage.
            if let home = channel.home.flatMap({ ids[$0] }) {
                try await workspaces.setHomepage(spaceId: spaceID, homepage: SpaceHomepage.object(objectId: home).rawValue)
            }
        } catch {
            // If even the removal fails the space stays recorded, and the next launch removes it.
            if (try? await workspaces.deleteSpace(spaceId: spaceID)) != nil {
                unfinished[account] = retryAtNextLaunch ? "" : nil
            }
            throw error
        }
        unfinished[account] = nil
        return spaceID
    }
}
