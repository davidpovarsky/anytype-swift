import Foundation
import Services

/// An ephemeral read of the original native childrenIds. This neither changes
/// hierarchy nor consults presentation-only ToggleStorage. Root is included.
struct PinkhaNativeBlockTraversal: Sendable {
    enum Failure: Error, LocalizedError {
        case missingBlock(String), repeatedBlock(String), identityMismatch(String), limitExceeded

        var errorDescription: String? {
            PinkhaAuthoringStrings.text(
                "לא ניתן לאמת את מבנה הבלוקים של המסמך. רענן את המסמך ונסה שוב.",
                "The document's native block structure could not be verified. Refresh it and try again.")
        }
    }

    let rootID: String
    let orderedBlocks: [BlockInformation]
    private let informationByID: [String: BlockInformation]
    private let parentByID: [String: String]

    init(rootID: String, container: any InfoContainerProtocol) throws {
        try self.init(rootID: rootID, lookup: { container.get(id: $0) })
    }

    init(rootID: String, lookup: (String) -> BlockInformation?) throws {
        guard !rootID.isEmpty else { throw Failure.missingBlock(rootID) }
        var pending: [(id: String, parent: String?)] = [(rootID, nil)]
        var ordered: [BlockInformation] = []
        var information: [String: BlockInformation] = [:]
        var parents: [String: String] = [:]
        while let next = pending.popLast() {
            try Task.checkCancellation()
            guard information.count < 100_000, pending.count < 100_000 else { throw Failure.limitExceeded }
            guard information[next.id] == nil else { throw Failure.repeatedBlock(next.id) }
            guard let block = lookup(next.id) else { throw Failure.missingBlock(next.id) }
            guard !next.id.isEmpty, block.id.utf8.elementsEqual(next.id.utf8) else {
                throw Failure.identityMismatch(next.id)
            }
            information[block.id] = block
            if let parent = next.parent { parents[block.id] = parent }
            ordered.append(block)
            guard block.childrenIds.count <= 100_000 - information.count - pending.count else {
                throw Failure.limitExceeded
            }
            // Reverse the work stack, preserving the exact native sibling order.
            for child in block.childrenIds.reversed() {
                guard !child.isEmpty else { throw Failure.missingBlock(child) }
                pending.append((child, block.id))
            }
        }
        self.rootID = rootID
        orderedBlocks = ordered
        informationByID = information
        parentByID = parents
    }

    /// The original edge path, root through target. Heading levels never become
    /// native parents, and an unreferenced block is not admitted as a document child.
    func path(to blockID: String) throws -> [BlockInformation] {
        guard let target = informationByID[blockID],
              target.id.utf8.elementsEqual(blockID.utf8) else { throw Failure.missingBlock(blockID) }
        var result = [target]
        var current = blockID
        while !current.utf8.elementsEqual(rootID.utf8) {
            guard let parent = parentByID[current], let block = informationByID[parent] else {
                throw Failure.missingBlock(current)
            }
            result.append(block)
            current = parent
        }
        return Array(result.reversed())
    }
}
