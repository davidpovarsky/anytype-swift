import Foundation
import Combine
import Services
import SwiftProtobuf
import PinkhaKit

/// Consumer only: original canonical repository, original native snapshot and
/// original block reveal. No provider, source schema or editor is introduced.
@MainActor
enum PinkhaNativeSourceLocations {
    enum Failure: Error, LocalizedError {
        case unavailable, changed
        var errorDescription: String? {
            switch self {
            case .unavailable:
                PinkhaHeartAuthoringStrings.text("Linked locations are unavailable in the open document.")
            case .changed:
                PinkhaHeartAuthoringStrings.text("The document or its source links changed. Load the locations again.")
            }
        }
    }

    fileprivate struct Read {
        let input: PinkhaDocumentSourceLocations.Input
        let session: TorahEditorSession
        let source: PinkhaNativeFootnoteSourceFence
        let fields: FieldsWitness
    }

    @MainActor
    final class Loaded {
        let projection: PinkhaDocumentSourceLocations.Projection
        private let read: Read
        private let context: PinkhaNativeBlockNavigation.Context
        private let locale: Locale

        fileprivate init(read: Read, projection: PinkhaDocumentSourceLocations.Projection,
                         context: PinkhaNativeBlockNavigation.Context, locale: Locale) {
            self.read = read; self.projection = projection; self.context = context; self.locale = locale
        }

        func validate() throws {
            try validateSession(read.session, in: context)
            try read.source.validate(in: context.document)
            try read.fields.validate(in: context.document)
        }

        func request(rowID: String, in current: PinkhaNativeBlockNavigation.Context) throws -> Request {
            try validate()
            guard try current.validate() === context.validate(),
                  current.document === context.document else { throw Failure.changed }
            return try Request(selection: projection.selection(rowID: rowID), read: read,
                context: current, locale: locale)
        }
    }

    static func load(context: PinkhaNativeBlockNavigation.Context, locale: Locale) async throws -> Loaded {
        let read = try await read(context: context, locale: locale)
        let input = read.input
        let worker = Task.detached(priority: .userInitiated) {
            try PinkhaDocumentSourceLocations.Projection(input: input)
        }
        let projection = try await withTaskCancellationHandler {
            try await worker.value
        } onCancel: { worker.cancel() }
        let loaded = Loaded(read: read, projection: projection, context: context, locale: locale)
        try loaded.validate()
        return loaded
    }

    /// Captured only by an explicit row action. The Host retains this one-use
    /// request until its actual overlay dismissal, or uses an uncovered sidebar.
    @MainActor
    final class Request {
        private let selection: PinkhaDocumentSourceLocations.Selection
        private let original: Read
        private let context: PinkhaNativeBlockNavigation.Context
        private let locale: Locale
        private var consumed = false

        fileprivate init(selection: PinkhaDocumentSourceLocations.Selection, read: Read,
                         context: PinkhaNativeBlockNavigation.Context, locale: Locale) throws {
            let editor = try context.validate()
            self.selection = selection; original = read; self.locale = locale
            self.context = try .init(editor: editor, presentation: .documentOnly)
            guard self.context.document === context.document else { throw Failure.changed }
            try validateOriginal()
        }

        func open(from expectedEditor: EditorPageController,
                  validateAction: @escaping @MainActor () throws -> Void) async throws {
            guard !consumed else { throw Failure.changed }
            try validateAction()
            try validateOriginal()
            let editor = try context.validate()
            guard editor === expectedEditor else { throw Failure.changed }
            let jump = editor.beginPinkhaJump()
            try await editor.whileLatestPinkhaJump(jump) {
                try await openLatest(editor: editor, jump: jump, validateAction: validateAction)
            }
        }

        private func openLatest(editor: EditorPageController, jump: UInt64,
                                validateAction: @escaping @MainActor () throws -> Void) async throws {
            let uncovered = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered) {
                try validateAction()
                try validateSession(self.original.session, in: self.context)
            }
            guard uncovered.document === context.document else { throw Failure.changed }
            consumed = true
            let current = try await read(context: uncovered, locale: locale)
            try validateOriginal()
            guard current.session === original.session else { throw Failure.changed }
            let blockID = try selection.resolve(current: current.input)
            let document = context.document
            let source = try current.source.witness(for: [blockID], in: document)
            _ = try uncovered.validate()
            // The original helper expands actual ancestors and waits for its
            // real row/layout publications. This action does not select a range.
            try await PinkhaNativeBlockNavigation.reveal(blockID: blockID, from: editor, jump: jump) {
                _ = try uncovered.validate()
                try source.validate(in: document)
                try current.fields.validate(in: document)
            }
            _ = try uncovered.validate()
            try source.validate(in: document)
            try current.fields.validate(in: document)
        }

        private func validateOriginal() throws {
            try validateSession(original.session, in: context)
            try original.source.validate(in: context.document)
            try original.fields.validate(in: context.document)
        }
    }

    private static func validateSession(_ session: TorahEditorSession,
                                        in context: PinkhaNativeBlockNavigation.Context) throws {
        let editor = try context.validate()
        guard editor.viewModel.torahSession === session,
              session.spaceId.utf8.elementsEqual(context.document.spaceId.utf8),
              session.objectId.utf8.elementsEqual(context.document.objectId.utf8) else { throw Failure.changed }
        try session.validateSearchContext(session.documentAssociationContext)
    }

    private static func read(context: PinkhaNativeBlockNavigation.Context, locale: Locale) async throws -> Read {
        let editor = try context.validate()
        let document = context.document
        // This consumer uses the original stock Object.Show contract. It does
        // not advertise a substitute route for prepared managed documents.
        guard document is BaseDocument, let owner = editor.viewModel?.pinkhaOriginalWriteOwner else {
            throw Failure.unavailable
        }
        let session = try PinkhaNativeDocumentAssociation.session(in: context)
        try validateSession(session, in: context)
        try owner.validateDocument(document)
        let scope = try PinkhaDocumentSourceLocations.Scope(spaceID: document.spaceId, objectID: document.objectId)
        let source = try PinkhaNativeFootnoteSourceFence(document: document)
        let fields = try FieldsWitness(document: document)
        let repository = AnytypeTorahAssociationRepository()
        let readRecords: @MainActor @Sendable () async throws -> [TorahStoredAssociationRecord] = {
            try validateSession(session, in: context)
            try owner.validateDocument(document)
            let records = try await repository.listAssociationRecords(objectId: scope.objectID, spaceId: scope.spaceID)
            try validateSession(session, in: context)
            try owner.validateDocument(document)
            return records
        }
        let allowed: Set<String> = ["ObjectShow", "ObjectSearch", "ObjectSearchWithMeta"]
        let before = try await owner.performRead(contextId: scope.objectID, spaceId: scope.spaceID,
            rpcNames: allowed, operation: readRecords)
        try validateSession(session, in: context)
        let snapshot = try await PinkhaNativeExportSnapshot.capture(document: document, locale: locale,
            associations: repository, forNavigation: true, nativeOwner: owner)
        try validateSession(session, in: context)
        let after = try await owner.performRead(contextId: scope.objectID, spaceId: scope.spaceID,
            rpcNames: allowed, operation: readRecords)
        try validateSession(session, in: context)
        guard try PinkhaDocumentSourceLocations.Input.sameRecords(before, after),
              snapshot.spaceID.utf8.elementsEqual(scope.spaceID.utf8),
              snapshot.objectID.utf8.elementsEqual(scope.objectID.utf8) else { throw Failure.changed }
        try source.validate(in: document)
        try fields.validate(in: document)
        try PinkhaNativeFootnoteSourceFence.validateProjection(snapshot, in: document)
        let input = try PinkhaDocumentSourceLocations.Input(scope: scope, records: after,
            blocks: snapshot.blocks.map { .init(id: $0.id, content: $0.text) })
        try validateSession(session, in: context)
        return Read(input: input, session: session, source: source, fields: fields)
    }

    /// The existing source fence covers text/marks/structure, not canonical
    /// association metadata. Retain opaque original field bytes separately.
    /// A real publication revalidates them once; layout wakes do not re-encode
    /// a large canonical payload. No field name/schema is copied or written.
    @MainActor
    fileprivate final class FieldsWitness {
        private struct Field: Equatable {
            let key: Data
            let value: Data
        }
        private struct Block: Equatable {
            let id: Data
            let fields: [Field]
        }
        private weak var document: (any BaseDocumentProtocol)?
        private let original: [Block]
        private let counter: Counter
        private var subscription: AnyCancellable?
        private var validatedGeneration: UInt64?

        init(document: any BaseDocumentProtocol) throws {
            self.document = document
            let counter = Counter()
            self.counter = counter
            subscription = document.syncPublisher.sink { @Sendable _ in counter.advance() }
            let generation = counter.current()
            original = try Self.capture(document)
            guard counter.current() == generation else { throw Failure.changed }
            validatedGeneration = nil
        }

        func validate(in document: any BaseDocumentProtocol) throws {
            try Task.checkCancellation()
            guard self.document === document else { throw Failure.changed }
            let generation = counter.current()
            guard generation != validatedGeneration else { return }
            guard try Self.capture(document) == original, counter.current() == generation else { throw Failure.changed }
            validatedGeneration = generation
        }

        private static func capture(_ document: any BaseDocumentProtocol) throws -> [Block] {
            var options = BinaryEncodingOptions()
            options.useDeterministicOrdering = true
            return try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer).orderedBlocks.map { block in
                    try Task.checkCancellation()
                    return Block(id: Data(block.id.utf8), fields: try block.fields.sorted {
                        $0.key.utf8.lexicographicallyPrecedes($1.key.utf8)
                    }.map { Field(key: Data($0.key.utf8), value: try $0.value.serializedData(options: options)) })
                }
        }
    }

    private final class Counter: @unchecked Sendable {
        private let lock = NSLock()
        private var value: UInt64 = 0
        func advance() { lock.lock(); defer { lock.unlock() }; value &+= 1 }
        func current() -> UInt64 { lock.lock(); defer { lock.unlock() }; return value }
    }
}
