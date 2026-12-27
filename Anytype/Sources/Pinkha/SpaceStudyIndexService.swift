import Foundation
import Combine
import Factory
import PinkhaKit
import ProtobufMessages
import Services

@MainActor
protocol SpaceStudyIndexServiceProtocol: AnyObject {
    func snapshots(spaceId: String) -> AsyncStream<PinkhaSpaceStudySnapshot>
}

extension Container {
    var spaceStudyIndexService: Factory<any SpaceStudyIndexServiceProtocol> {
        self { SpaceStudyIndexService(index: Container.shared.spaceStudyIndex()) }.singleton
    }

    var spaceStudyIndex: Factory<PinkhaSpaceStudyIndex> {
        self {
            let account = Container.shared.basicUserInfoStorage()
            return PinkhaSpaceStudyIndex(
                currentAccount: { account.usersId },
                subscribe: { spaceID, update in
                    try await SpaceStudyIndexService.subscribe(spaceID: spaceID, update: update)
                },
                makeLoader: { spaceID in
                    let manifest = StudyManifestProvider(spaceID: spaceID)
                    let accountID = account.usersId
                    return { objectID in
                        try Task.checkCancellation()
                        guard account.usersId == accountID else { throw CancellationError() }
                        // Keep the slot until Heart returns, even if the last observer leaves during Show.
                        let response = try await Task(priority: .utility) {
                            try await InvocationSettings.$privateRead.withValue(true) {
                                do {
                                    return try await ClientCommands.objectShow(.with {
                                        $0.contextID = objectID
                                        $0.objectID = objectID
                                        $0.spaceID = spaceID
                                    }).invoke(qos: .utility)
                                } catch let error as Anytype_Rpc.Object.Show.Response.Error
                                    where error.code == .notFound || error.code == .objectDeleted {
                                    throw PinkhaStudyReadError.removed
                                }
                            }
                        }.value
                        try Task.checkCancellation()
                        guard account.usersId == accountID else { throw CancellationError() }
                        let store = try StudySnapshotStore(response, spaceID: spaceID, objectID: objectID)
                        return try await store.readStudy(manifest: manifest)
                    }
                }
            )
        }.singleton
    }
}

@MainActor
private final class SpaceStudyIndexService: SpaceStudyIndexServiceProtocol {
    private let index: PinkhaSpaceStudyIndex
    private var accountObservation: AnyCancellable?

    nonisolated init(index: PinkhaSpaceStudyIndex) {
        self.index = index
    }

    func snapshots(spaceId: String) -> AsyncStream<PinkhaSpaceStudySnapshot> {
        if accountObservation == nil {
            accountObservation = Container.shared.accountManager().accountPublisher
                .map(\.id)
                .removeDuplicates()
                .sink { [weak index] _ in
                    Task { @MainActor in index?.accountDidChange() }
                }
        }
        return index.snapshots(spaceID: spaceId)
    }

    static func subscribe(spaceID: String, update: @escaping PinkhaSpaceStudyIndex.Update) async throws
        -> PinkhaSpaceStudyIndex.Stop {
        let id = InvocationSettings.privateSubscriptionPrefix + UUID().uuidString
        let storage = Container.shared.subscriptionStorageProvider().createSubscriptionStorage(subId: id)
        let filters = SearchHelper.notHiddenFilters() + [
            SearchHelper.templateScheme(include: false),
            SearchHelper.layoutFilter(DetailsLayout.editorLayouts)
        ]
        let keys = BundledPropertyKey.titleKeys + [.id, .spaceId, .resolvedLayout, .lastModifiedDate,
                                                   .isArchived, .isHidden, .isHiddenDiscovery]
        let data = SubscriptionData.search(.init(
            identifier: id, spaceId: spaceID,
            sorts: [SearchHelper.sort(relation: .lastModifiedDate, type: .desc)],
            filters: filters, limit: 0, keys: keys.map(\.rawValue), noDepSubscription: true
        ))
        // Wait for registration before stopping. Cancelling invoke early can lose the subscription receipt.
        try await Task(priority: .utility) {
            try await InvocationSettings.$privateRead.withValue(true) {
                try await storage.startOrUpdateSubscription(data: data) { state in
                    await deliver(state.items, spaceID: spaceID, update: update)
                }
            }
        }.value
        return {
            await InvocationSettings.$privateRead.withValue(true) {
                try? await storage.stopSubscription()
            }
        }
    }

    private static func deliver(_ items: [ObjectDetails], spaceID: String, update: PinkhaSpaceStudyIndex.Update) {
        update(items.compactMap { details in
            guard details.spaceId == spaceID, !details.isDeleted, !details.isArchived,
                  !details.isHidden, !details.isHiddenDiscovery,
                  DetailsLayout.editorLayouts.contains(details.resolvedLayoutValue) else { return nil }
            return PinkhaStudyDocument(objectID: details.id, title: details.displayTitle,
                                       lastModifiedDate: details.lastModifiedDate)
        })
    }
}
