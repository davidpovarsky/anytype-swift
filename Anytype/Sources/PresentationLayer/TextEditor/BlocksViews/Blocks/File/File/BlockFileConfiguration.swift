import Services
import UIKit

struct BlockFileConfiguration: BlockConfiguration {
    typealias View = BlockFileView

    enum Source: Hashable {
        case document(BlockFileMediaData)
        case prepared(EditorPreparedFilePresentation?)
    }

    let source: Source

    init(data: BlockFileMediaData) {
        source = .document(data)
    }

    /// Explicit nil is unavailable prepared content; it never selects Heart.
    init(prepared: EditorPreparedFilePresentation?) {
        source = .prepared(prepared)
    }

    var contentInsets: UIEdgeInsets {
        UIEdgeInsets(top: 1, left: 20, bottom: 1, right: 20)
    }
}
