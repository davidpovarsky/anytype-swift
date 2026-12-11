/// Preserve the caller's block values and sibling order. Unknown subtrees stay
/// opaque. Code and table blocks expose only their own source.
public enum UnifiedEditableBlocks {
    public static let textKinds: Set<String> = [
        "paragraph", "heading", "list_item", "check_list_item", "code", "quote", "table"
    ]

    public static func ordered<Block>(
        _ blocks: [Block], id: KeyPath<Block, String>, parentID: KeyPath<Block, String>,
        type: KeyPath<Block, String>
    ) -> [Block] {
        let children = Dictionary(grouping: blocks) { $0[keyPath: parentID] }
        var stack = Array((children[""] ?? []).reversed())
        var visited = Set<String>(), result: [Block] = []
        while let block = stack.popLast() {
            let kind = block[keyPath: type], identifier = block[keyPath: id]
            guard textKinds.contains(kind), visited.insert(identifier).inserted else { continue }
            result.append(block)
            if kind != "code" && kind != "table" {
                stack.append(contentsOf: (children[identifier] ?? []).reversed())
            }
        }
        return result
    }
}
