import Foundation
import Services
import AnytypeCore

struct WritingsSubscriptionScope: Equatable, Sendable {
    /// `nil` covers every document, list and collection.
    var typeId: String?
    var onlyEditedByMe = false
}

@MainActor
protocol WritingsSubscriptionServiceProtocol: AnyObject {
    /// Last edited first. Calling again replaces the previous scope.
    func startSubscription(
        spaceId: String,
        scope: WritingsSubscriptionScope,
        limit: Int,
        update: @escaping @MainActor ([ObjectDetails]) -> Void
    ) async
}

@MainActor
final class WritingsSubscriptionService: WritingsSubscriptionServiceProtocol {

    @Injected(\.subscriptionStorageProvider)
    private var subscriptionStorageProvider: any SubscriptionStorageProviderProtocol
    @Injected(\.participantsStorage)
    private var participantsStorage: any ParticipantsStorageProtocol
    private lazy var subscriptionStorage: any SubscriptionStorageProtocol = {
        subscriptionStorageProvider.createSubscriptionStorage(subId: subscriptionId)
    }()

    private let subscriptionId = "Writings-\(UUID().uuidString)"

    nonisolated init() {}

    func startSubscription(
        spaceId: String,
        scope: WritingsSubscriptionScope,
        limit: Int,
        update: @escaping @MainActor ([ObjectDetails]) -> Void
    ) async {
        let filters: [DataviewFilter] = .builder {
            SearchHelper.notHiddenFilters()
            SearchHelper.layoutFilter(DetailsLayout.editorLayouts + DetailsLayout.listLayouts)
            SearchHelper.templateScheme(include: false)
            if let typeId = scope.typeId {
                SearchHelper.typeFilter([typeId])
            }
            if scope.onlyEditedByMe, let participantId = currentParticipantId(spaceId: spaceId) {
                SearchHelper.lastModifiedByFilter(participantId)
            }
        }

        let keys: [BundledPropertyKey] = .builder {
            BundledPropertyKey.lastModifiedDate
            BundledPropertyKey.objectListKeys
        }

        let searchData: SubscriptionData = .search(
            SubscriptionData.Search(
                identifier: subscriptionId,
                spaceId: spaceId,
                sorts: [SearchHelper.sort(relation: BundledPropertyKey.lastModifiedDate, type: .desc)],
                filters: filters,
                limit: limit,
                offset: 0,
                keys: keys.map(\.rawValue)
            )
        )

        do {
            try await subscriptionStorage.startOrUpdateSubscription(data: searchData) { data in
                await update(data.items)
            }
        } catch is CancellationError {
            return
        } catch {
            anytypeAssertionFailure("Failed to start writings subscription", info: ["error": error.localizedDescription])
        }
    }

    private func currentParticipantId(spaceId: String) -> String? {
        participantsStorage.participants.first { $0.spaceId == spaceId }?.id
    }
}
