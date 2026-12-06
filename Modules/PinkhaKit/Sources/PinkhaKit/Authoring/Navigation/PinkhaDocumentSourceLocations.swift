import Foundation

/// A transient, read-only view of the original canonical records in ONE open
/// document. This is neither a source index nor a durable locator/schema.
public enum PinkhaDocumentSourceLocations {
    public enum Failure: Error, Sendable, Equatable {
        case invalidScope, invalidBlocks, changed, unavailable
    }

    public struct Scope: Sendable, Hashable {
        public let spaceID: String
        public let objectID: String

        public init(spaceID: String, objectID: String) throws {
            guard valid(spaceID), valid(objectID) else { throw Failure.invalidScope }
            self.spaceID = spaceID; self.objectID = objectID
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            exact(lhs.spaceID, rhs.spaceID) && exact(lhs.objectID, rhs.objectID)
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(Data(spaceID.utf8)); hasher.combine(Data(objectID.utf8))
        }
    }

    public struct Input: Sendable {
        public let scope: Scope
        public let records: [TorahStoredAssociationRecord]
        /// The complete current native order, including non-text/root blocks.
        public let blocks: [PinkhaSemanticTextAnchorResolver.Block]
        private let recordBytes: Data

        public init(scope: Scope, records: [TorahStoredAssociationRecord],
                    blocks: [PinkhaSemanticTextAnchorResolver.Block]) throws {
            guard blocks.count <= 10_000, blocks.allSatisfy({ valid($0.id) }),
                  Set(blocks.map(\.id)).count == blocks.count else { throw Failure.invalidBlocks }
            self.scope = scope; self.records = records; self.blocks = blocks
            recordBytes = try Self.witness(records)
        }

        /// Called only at accepted-read/action boundaries, never from row bodies.
        public func matches(_ other: Self) -> Bool {
            scope == other.scope && records == other.records && recordBytes == other.recordBytes
                && blocks.count == other.blocks.count
                && zip(blocks, other.blocks).allSatisfy {
                    exact($0.id, $1.id) && $0.content == $1.content
                }
        }

        public static func sameRecords(_ lhs: [TorahStoredAssociationRecord],
                                       _ rhs: [TorahStoredAssociationRecord]) throws -> Bool {
            guard lhs == rhs else { return false }
            return try witness(lhs) == witness(rhs)
        }

        private static func witness(_ records: [TorahStoredAssociationRecord]) throws -> Data {
            struct Record: Encodable {
                let value: TorahStoredAssociationRecord
                // Original Codable intentionally omits shadow known keys. Retain
                // every public field in this transient witness as well.
                let recordUnknown: [String: TorahJSONValue]
                let itemUnknown: [String: TorahJSONValue]
                let createdBits: UInt64?
                let updatedBits: UInt64?
            }
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
            return try encoder.encode(records.map {
                Record(value: $0, recordUnknown: $0.unknownFields, itemUnknown: $0.item.unknownFields,
                    createdBits: $0.item.createdAt?.timeIntervalSinceReferenceDate.bitPattern,
                    updatedBits: $0.item.updatedAt?.timeIntervalSinceReferenceDate.bitPattern)
            })
        }
    }

    public enum Unavailable: Sendable, Equatable {
        case duplicateIdentity, invalidAnchor, missingBlock, missingAnchor, ambiguousAnchor, rootBlock
    }

    public struct Row: Sendable, Identifiable {
        public let id: String
        public let record: TorahStoredAssociationRecord
        public let anchor: PinkhaSemanticTextAnchor?
        public let fragments: [PinkhaSemanticTextAnchorResolver.Fragment]
        public let blockID: String?
        public let nativePosition: Int?
        public let preview: String
        public let unavailable: Unavailable?
        public var canReveal: Bool { blockID != nil && unavailable == nil }
    }

    private struct Address: Hashable {
        let blockID: String?
        let itemID: String
    }

    public struct Projection: Sendable {
        public let input: Input
        public let rows: [Row]
        public let foreignRecordCount: Int
        public let documentTagCount: Int
        public let internalNoteCount: Int

        public init(input: Input) throws {
            self.input = input
            var foreign = 0, tags = 0, notes = 0
            var candidates: [(Int, TorahStoredAssociationRecord)] = []
            for (index, record) in input.records.enumerated() {
                try Task.checkCancellation()
                guard exact(record.spaceId, input.scope.spaceID),
                      exact(record.objectId, input.scope.objectID) else { foreign += 1; continue }
                guard !record.item.canonicalKey.hasPrefix("anytype-note:") else { notes += 1; continue }
                guard record.blockId != nil || TorahSemanticAnchorAssociation.hasReservedMetadata(record.item) else {
                    tags += 1; continue
                }
                candidates.append((index, record))
            }
            // Deliberately use native String equivalence here to reject aliases
            // that the original collection/UI could otherwise treat as one ID.
            let counts = Dictionary(grouping: candidates, by: {
                Address(blockID: $0.1.blockId, itemID: $0.1.item.id)
            }).mapValues(\.count)
            let positions = Dictionary(uniqueKeysWithValues: input.blocks.enumerated().map {
                (Data($0.element.id.utf8), $0.offset)
            })
            var resolutions: [PinkhaSemanticTextAnchor: PinkhaSemanticTextAnchorResolver.Resolution] = [:]
            var rows: [(Int, Row)] = []
            for (index, record) in candidates {
                try Task.checkCancellation()
                let duplicate = !valid(record.item.id)
                    || counts[Address(blockID: record.blockId, itemID: record.item.id)] != 1
                let row = try Self.row(record, ordinal: index, input: input, positions: positions,
                    resolutions: &resolutions, duplicate: duplicate)
                rows.append((index, row))
            }
            self.rows = rows.sorted {
                let left = $0.1.nativePosition ?? Int.max, right = $1.1.nativePosition ?? Int.max
                return left == right ? $0.0 < $1.0 : left < right
            }.map(\.1)
            foreignRecordCount = foreign; documentTagCount = tags; internalNoteCount = notes
        }

        public func selection(rowID: String) throws -> Selection {
            guard let row = rows.first(where: { exact($0.id, rowID) }), row.canReveal else {
                throw Failure.unavailable
            }
            return Selection(input: input, row: row)
        }

        private static func row(_ record: TorahStoredAssociationRecord, ordinal: Int, input: Input,
                                positions: [Data: Int],
                                resolutions: inout [PinkhaSemanticTextAnchor: PinkhaSemanticTextAnchorResolver.Resolution],
                                duplicate: Bool) throws -> Row {
            let id = [input.scope.spaceID, input.scope.objectID, record.blockId ?? "",
                      record.item.id].map { Data($0.utf8).base64EncodedString() }.joined(separator: ":")
                + ":\(ordinal)"
            var anchor: PinkhaSemanticTextAnchor?
            var fragments: [PinkhaSemanticTextAnchorResolver.Fragment] = []
            var blockID: String?
            var unavailable: Unavailable?
            if duplicate {
                unavailable = .duplicateIdentity
            } else if TorahSemanticAnchorAssociation.hasReservedMetadata(record.item) {
                do {
                    guard let semantic = try TorahSemanticAnchorAssociation.decoding(record.item, location: record.location) else {
                        throw Failure.unavailable
                    }
                    anchor = semantic.anchor
                    let resolution: PinkhaSemanticTextAnchorResolver.Resolution
                    if let cached = resolutions[semantic.anchor] { resolution = cached }
                    else {
                        resolution = try PinkhaSemanticTextAnchorResolver.resolve(semantic.anchor,
                            spaceID: input.scope.spaceID, objectID: input.scope.objectID, blocks: input.blocks)
                        resolutions[semantic.anchor] = resolution
                    }
                    switch resolution {
                    case .resolved(let current):
                        fragments = current; blockID = current.first?.blockID
                        if blockID == nil { unavailable = .missingAnchor }
                    case .missing: unavailable = .missingAnchor
                    case .ambiguous: unavailable = .ambiguousAnchor
                    }
                } catch is CancellationError { throw CancellationError() }
                catch { unavailable = .invalidAnchor }
            } else if let id = record.blockId, positions[Data(id.utf8)] != nil {
                blockID = id
            } else {
                unavailable = .missingBlock
            }
            if let target = blockID, exact(target, input.scope.objectID) {
                blockID = nil; unavailable = .rootBlock
            }
            let position = blockID.flatMap { positions[Data($0.utf8)] }
            let text: String
            if !fragments.isEmpty { text = fragments.map(\.text).joined(separator: "\n") }
            else if let position { text = input.blocks[position].content.text }
            else { text = "" }
            return Row(id: id, record: record, anchor: anchor, fragments: fragments, blockID: blockID,
                       nativePosition: position, preview: String(text.prefix(240)), unavailable: unavailable)
        }
    }

    public struct Selection: Sendable {
        private let input: Input
        private let row: Row

        fileprivate init(input: Input, row: Row) { self.input = input; self.row = row }

        /// Re-read canonical records and the complete original source first.
        /// A semantic action reveals its CURRENT first containing block; it does
        /// not invent an exact text-selection route or use a historical offset.
        public func resolve(current: Input) throws -> String {
            try Task.checkCancellation()
            guard input.matches(current), let expected = row.blockID, row.canReveal else { throw Failure.changed }
            if let anchor = row.anchor {
                guard case .resolved(let fragments) = try PinkhaSemanticTextAnchorResolver.resolve(anchor,
                    spaceID: current.scope.spaceID, objectID: current.scope.objectID, blocks: current.blocks),
                      let first = fragments.first, exact(first.blockID, expected),
                      fragments.count == row.fragments.count,
                      zip(fragments, row.fragments).allSatisfy({
                          exact($0.blockID, $1.blockID) && $0.range == $1.range && exact($0.text, $1.text)
                      }) else { throw Failure.changed }
                return first.blockID
            }
            guard current.blocks.contains(where: { exact($0.id, expected) }) else { throw Failure.changed }
            return expected
        }
    }

    public struct LoadState: Sendable {
        public struct Request: Sendable, Equatable {
            public let id: UUID
            public let scope: Scope
        }
        public enum Phase: Sendable, Equatable { case idle, loading, ready, failed }
        public private(set) var phase: Phase = .idle
        public private(set) var projection: Projection?
        private var request: Request?

        public init() {}
        @discardableResult
        public mutating func begin(scope: Scope) -> Request {
            let next = Request(id: UUID(), scope: scope)
            request = next; projection = nil; phase = .loading
            return next
        }
        public func isCurrent(_ request: Request) -> Bool { self.request == request && phase == .loading }
        @discardableResult
        public mutating func complete(_ request: Request, projection: Projection) -> Bool {
            guard isCurrent(request), projection.input.scope == request.scope else { return false }
            self.projection = projection; phase = .ready
            return true
        }
        @discardableResult
        public mutating func fail(_ request: Request) -> Bool {
            guard isCurrent(request) else { return false }
            projection = nil; self.request = nil; phase = .failed
            return true
        }
        public mutating func invalidate() {
            request = nil; projection = nil; phase = .idle
        }
    }

    private static func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    private static func valid(_ value: String) -> Bool {
        !value.isEmpty && value.utf8.count <= 1_024 && !value.contains("\0")
    }
}
