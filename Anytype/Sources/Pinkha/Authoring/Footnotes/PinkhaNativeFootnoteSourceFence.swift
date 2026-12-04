import Foundation
import Combine
import Services
import SwiftProtobuf
import PinkhaKit

/// Temporary original-input witnesses for one read/navigation. They grant no
/// authority and are never persisted as a document, revision or anchor store.
/// Callers retain their actual account/window/document/write-owner fence too.
struct PinkhaNativeFootnoteSourceFence: Sendable {
    private struct State: Equatable, Sendable {
        let id: Data
        let children: [Data]
        let text: Data?
        let marks: Data?
        let note: Data?
    }
    private struct Block: Sendable {
        let id: String
        let state: State
    }
    private let blocks: [Block]
    private let publicationWitness: PublicationWitness?

    @MainActor
    init(document: any BaseDocumentProtocol) throws {
        try self.init(blocks: PinkhaNativeBlockTraversal(rootID: document.objectId,
            container: document.infoContainer).orderedBlocks)
    }

    init(blocks: [BlockInformation]) throws {
        guard !blocks.isEmpty, Set(blocks.map(\.id)).count == blocks.count else {
            throw PinkhaNativeBlockNavigationError.changedStructure
        }
        self.blocks = try blocks.map {
            try Task.checkCancellation()
            return .init(id: $0.id, state: try Self.state($0))
        }
        publicationWitness = nil
    }

    private init(blocks: [Block], publicationWitness: PublicationWitness) {
        self.blocks = blocks
        self.publicationWitness = publicationWitness
    }

    /// Uses original text/marks/note-field bytes and real child order. It does
    /// not observe ToggleStorage/isToggled or the presentation's visible rows,
    /// so revealing a genuine collapsed ancestor does not invalidate the source.
    @MainActor
    func validate(in document: any BaseDocumentProtocol) throws {
        try publicationWitness?.validate(in: document)
        for original in blocks {
            try Task.checkCancellation()
            guard let live = document.infoContainer.get(id: original.id),
                  try Self.state(live) == original.state else {
                throw PinkhaNativeBlockNavigationError.changedStructure
            }
        }
    }

    /// Retain only the actual target/reference blocks and their ORIGINAL paths
    /// while waiting for rendered rows. No full-document scan on every wake.
    @MainActor
    func witness(for blockIDs: [String], in document: any BaseDocumentProtocol) throws -> Self {
        guard !blockIDs.isEmpty else { throw PinkhaNativeBlockNavigationError.changedStructure }
        try validate(in: document)
        let tree = try PinkhaNativeBlockTraversal(rootID: document.objectId, container: document.infoContainer)
        var included = Set<String>()
        for id in blockIDs {
            for block in try tree.path(to: id) { included.insert(block.id) }
        }
        let target = try Self(blocks: tree.orderedBlocks.filter { included.contains($0.id) })
        return .init(blocks: target.blocks,
            publicationWitness: publicationWitness ?? PublicationWitness(source: self, document: document))
    }

    /// Raw Object.Show and the visible native model can each be stable while
    /// event delivery is pending. Bind the WHOLE semantic projection to the
    /// actual original tree, including extra anchors outside the selected run.
    @MainActor
    static func validateProjection(_ snapshot: PinkhaDocumentExportSnapshot,
                                   in document: any BaseDocumentProtocol) throws {
        try Task.checkCancellation()
        let snapshot = try snapshot.validated(requireExportable: false)
        guard snapshot.spaceID.utf8.elementsEqual(document.spaceId.utf8),
              snapshot.objectID.utf8.elementsEqual(document.objectId.utf8) else {
            throw PinkhaNativeBlockNavigationError.changedStructure
        }
        let live = try PinkhaNativeBlockTraversal(rootID: document.objectId,
            container: document.infoContainer).orderedBlocks
        guard live.count == snapshot.blocks.count else { throw PinkhaNativeBlockNavigationError.changedStructure }
        let byID = Dictionary(uniqueKeysWithValues: snapshot.blocks.map { ($0.id, $0) })
        for block in live {
            try Task.checkCancellation()
            guard let projected = byID[block.id], projected.id.utf8.elementsEqual(block.id.utf8),
                  projected.children.count == block.childrenIds.count,
                  zip(projected.children, block.childrenIds).allSatisfy({ $0.utf8.elementsEqual($1.utf8) }) else {
                throw PinkhaNativeBlockNavigationError.changedStructure
            }
            let text = try PinkhaNativeExportSnapshot.semanticText(in: block,
                spaceID: document.spaceId, objectID: document.objectId) ?? PinkhaSemanticText(text: "")
            guard text == projected.text else { throw PinkhaNativeBlockNavigationError.changedStructure }
            let nativeAnchor: PinkhaSemanticTextAnchor?
            if let value = block.fields[PinkhaFootnoteMetadata.key] {
                switch value.kind {
                case .nullValue: nativeAnchor = nil
                case .stringValue(let marker):
                    nativeAnchor = try PinkhaFootnoteMetadata.decode(marker,
                        spaceID: document.spaceId, objectID: document.objectId)
                default: throw PinkhaNativeBlockNavigationError.changedStructure
                }
            } else { nativeAnchor = nil }
            guard nativeAnchor == projected.footnoteAnchor else { throw PinkhaNativeBlockNavigationError.changedStructure }
        }
    }

    @MainActor
    @discardableResult
    static func validateBody(anchor: PinkhaSemanticTextAnchor, bodyBlockID: String,
                             in document: any BaseDocumentProtocol) throws -> BlockInformation {
        try Task.checkCancellation()
        guard anchor.belongsTo(spaceID: document.spaceId, objectID: document.objectId),
              let block = document.infoContainer.get(id: bodyBlockID),
              block.id.utf8.elementsEqual(bodyBlockID.utf8),
              let value = block.fields[PinkhaFootnoteMetadata.key], case .stringValue(let marker) = value.kind,
              try PinkhaFootnoteMetadata.decode(marker, spaceID: document.spaceId, objectID: document.objectId) == anchor else {
            throw PinkhaNativeFootnoteNavigationError.bodyUnavailable
        }
        return block
    }

    private static func state(_ block: BlockInformation) throws -> State {
        let text: Data?
        let marks: Data?
        // The original textContent convenience accessor asserts for nontext
        // blocks. A full native tree includes its smartblock root and layouts.
        if case .text(let value) = block.content {
            text = Data(value.text.utf8)
            marks = try value.marks.serializedData()
        } else {
            text = nil; marks = nil
        }
        return .init(id: Data(block.id.utf8), children: block.childrenIds.map { Data($0.utf8) },
            text: text, marks: marks, note: try block.fields[PinkhaFootnoteMetadata.key]?.serializedData())
    }

    /// A request-local counter for actual ORIGINAL publications. The callback
    /// may arrive off-main; only this short locked counter crosses that boundary.
    /// It contains no document text, revision, persistence or dispatch authority.
    private final class PublicationCounter: @unchecked Sendable {
        private let lock = NSLock()
        private var value: UInt64 = 0
        func advance() { lock.lock(); defer { lock.unlock() }; value &+= 1 }
        func current() -> UInt64 { lock.lock(); defer { lock.unlock() }; return value }
    }

    @MainActor
    private final class PublicationWitness {
        private let source: PinkhaNativeFootnoteSourceFence
        private weak var document: (any BaseDocumentProtocol)?
        private let counter = PublicationCounter()
        private var subscription: AnyCancellable?
        private var validatedGeneration: UInt64?

        init(source: PinkhaNativeFootnoteSourceFence, document: any BaseDocumentProtocol) {
            self.source = source; self.document = document
            // Initial publications are harmless: the first validate always
            // checks the full captured source, with no assumed/drop-first event.
            subscription = document.syncPublisher.sink { @Sendable [counter] _ in counter.advance() }
        }

        func validate(in document: any BaseDocumentProtocol) throws {
            try Task.checkCancellation()
            guard self.document === document else { throw PinkhaNativeBlockNavigationError.staleContext }
            let current = counter.current()
            guard validatedGeneration != current else { return }
            try source.validate(in: document)
            guard counter.current() == current else { throw PinkhaNativeBlockNavigationError.changedStructure }
            validatedGeneration = current
        }
    }
}
