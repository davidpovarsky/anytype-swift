import Factory
import Foundation
import Services

extension ObjectDetails {
    var homePickerTitle: String {
        resolvedLayoutValue == .objectType ? pluralDisplayTitle : name.withPlaceholder
    }
}

/// The engine searches stored names, so it cannot find a built-in type by the name on the screen.
@MainActor
enum HomePickerNames {
    /// The engine's results, followed by the types that match only by their shown name.
    /// The results stay as they are when there is nothing to add or the types cannot be read.
    static func adding(to found: [ObjectDetails], for text: String, spaceId: String) async -> [ObjectDetails] {
        guard !text.isEmpty, !Task.isCancelled else { return found }
        let known = Set(found.map(\.id))
        // The same types that `SearchFiltersBuilder` keeps out of the engine's results.
        var excluded: [ObjectTypeUniqueKey] = [.participant, .objectType]
        if Container.shared.spaceViewsStorage().spaceView(spaceId: spaceId)?.spaceType == .oneToOne {
            excluded.append(.chatDerived)
        }
        let ids = Container.shared.objectTypeProvider().objectTypes(spaceId: spaceId)
            .filter { !$0.hidden && !$0.isArchivedOrDeleted && !known.contains($0.id) }
            .filter { !excluded.contains($0.uniqueKey) }
            .filter { type in
                [type.pluralDisplayName, type.displayName].contains { $0.localizedStandardContains(text) }
            }
            .map(\.id)
        guard !ids.isEmpty,
              let types = try? await Container.shared.searchService().searchObjects(spaceId: spaceId, objectIds: ids)
        else { return found }
        return found + types.filter { !$0.isArchivedOrDeleted && !$0.isHiddenDiscovery }
    }
}
