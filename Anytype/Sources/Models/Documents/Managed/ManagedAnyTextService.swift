#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import Services

/// Original TextServiceProtocol over the managed document. Unsupported original
/// actions are explicit refusals; none can fall through to the Heart container.
final class ManagedAnyTextService: TextServiceProtocol, Sendable {
    private let document: ManagedAnyDocument

    init(document: ManagedAnyDocument) { self.document = document }

    func setText(contextId: String, blockId: String,
                 middlewareString: MiddlewareString) async throws {
        try await document.setText(contextID: contextId, blockID: blockId, value: middlewareString)
    }

    func setTextForced(contextId: String, blockId: String,
                       middlewareString: MiddlewareString) async throws {
        // "Forced" is an original UI scheduling distinction. It does not grant
        // an unconditional native write or bypass the captured managed CAS.
        try await setText(contextId: contextId, blockId: blockId, middlewareString: middlewareString)
    }

    func checked(contextId: String, blockId: String, newValue: Bool) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("checked")
    }

    func merge(contextId: String, firstBlockId: String, secondBlockId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("merge")
    }

    func setStyle(contextId: String, blockId: String, style: Style) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("blockStyle")
    }

    func split(contextId: String, blockId: String, range: NSRange,
               style: Style, mode: SplitMode) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("split")
    }

    func setTextIcon(contextId: String, blockId: String,
                     imageObjectId: String, emojiUnicode: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("textIcon")
    }
}
#endif
