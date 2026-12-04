import Foundation

/// Display rows from the original native history service. No snapshots or
/// document content are stored by this paging projection.
public struct PinkhaRevisionHistoryEntry: Identifiable, Equatable, Sendable {
    public let id: String
    public let date: Date
    public var byteID: Data { Data(id.utf8) }

    public init(id: String, date: Date) {
        self.id = id
        self.date = date
    }

    public static func == (lhs: Self, rhs: Self) -> Bool {
        lhs.id.utf8.elementsEqual(rhs.id.utf8) && lhs.date == rhs.date
    }
}

public struct PinkhaRevisionHistoryChoice: Identifiable, Equatable, Sendable {
    public let id: String
    public let names: [String]
    /// Only a timestamp returned for this exact native revision may appear here.
    public let nativeDate: Date?
    public var byteID: Data { Data(id.utf8) }

    public static func == (lhs: Self, rhs: Self) -> Bool {
        lhs.id.utf8.elementsEqual(rhs.id.utf8) && lhs.nativeDate == rhs.nativeDate
            && lhs.names.count == rhs.names.count
            && zip(lhs.names, rhs.names).allSatisfy { $0.utf8.elementsEqual($1.utf8) }
    }
}

/// A transient display projection over native pages and existing bookmarks.
/// The history service and native owner remain responsible for every read.
public struct PinkhaRevisionHistoryPage: Sendable {
    public private(set) var entries: [PinkhaRevisionHistoryEntry] = []
    public private(set) var nextCursor: String?
    private var retainedSelections: [PinkhaRevisionHistoryEntry] = []

    public init() {}

    /// Replace the newest page after a successful read, retaining only selected
    /// older rows for the comparison pickers until their next native page arrives.
    public mutating func replace(with page: [PinkhaRevisionHistoryEntry],
                                 preservingSelection selectedIDs: [String] = []) throws {
        let incoming = try Self.unique(page)
        let incomingIDs = Set(incoming.map(\.byteID))
        let selected = Set(selectedIDs.map { Data($0.utf8) })
        let retained = try Self.unique(entries + retainedSelections).filter {
            selected.contains($0.byteID) && !incomingIDs.contains($0.byteID)
        }
        entries = incoming
        retainedSelections = retained
        nextCursor = incoming.last?.id
    }

    /// Ignore a response for a cursor invalidated by refresh. Repeated or empty
    /// pages end pagination without discarding previously accepted native rows.
    @discardableResult
    public mutating func append(_ page: [PinkhaRevisionHistoryEntry], after cursor: String) throws -> Bool {
        guard let expectedCursor = nextCursor,
              expectedCursor.utf8.elementsEqual(cursor.utf8) else { return false }
        let incoming = try Self.unique(page)
        let existingIDs = Set(entries.map(\.byteID))
        let additions = incoming.filter { !existingIDs.contains($0.byteID) }
        entries.append(contentsOf: additions)
        let addedIDs = Set(additions.map(\.byteID))
        retainedSelections.removeAll { addedIDs.contains($0.byteID) }

        if let last = incoming.last, !additions.isEmpty,
           !last.id.utf8.elementsEqual(cursor.utf8), !existingIDs.contains(last.byteID) {
            nextCursor = last.id
        } else {
            nextCursor = nil
        }
        return true
    }

    /// Every existing named edition is selectable even when its native page has
    /// not been loaded. A bookmark's creation time is never used as revision time.
    public func choices(bookmarks: [PinkhaRevisionBookmark],
                        selectedIDs: [String] = []) -> [PinkhaRevisionHistoryChoice] {
        var ids: [String] = []
        var seen = Set<Data>()
        var names: [Data: [String]] = [:]
        for bookmark in bookmarks where !bookmark.nativeRevisionID.isEmpty {
            let key = Data(bookmark.nativeRevisionID.utf8)
            if seen.insert(key).inserted { ids.append(bookmark.nativeRevisionID) }
            names[key, default: []].append(bookmark.name)
        }

        var dates: [Data: Date] = [:]
        for entry in entries {
            dates[entry.byteID] = entry.date
            if seen.insert(entry.byteID).inserted { ids.append(entry.id) }
        }
        let selected = Set(selectedIDs.map { Data($0.utf8) })
        for entry in retainedSelections where selected.contains(entry.byteID) {
            dates[entry.byteID] = entry.date
            if seen.insert(entry.byteID).inserted { ids.append(entry.id) }
        }
        return ids.map {
            let key = Data($0.utf8)
            return PinkhaRevisionHistoryChoice(id: $0, names: names[key] ?? [], nativeDate: dates[key])
        }
    }

    private static func unique(_ page: [PinkhaRevisionHistoryEntry]) throws -> [PinkhaRevisionHistoryEntry] {
        guard page.allSatisfy({ !$0.id.isEmpty }) else { throw PinkhaRevisionError.invalidRevision }
        var ids = Set<Data>()
        return page.filter { ids.insert($0.byteID).inserted }
    }
}
