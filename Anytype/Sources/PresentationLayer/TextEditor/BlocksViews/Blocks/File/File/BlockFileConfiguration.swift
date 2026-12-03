import Services
import UIKit

struct BlockFileConfiguration: BlockConfiguration {
    typealias View = BlockFileView

    let data: BlockFileMediaData?
    #if PINKHA_MANAGED_ORIGINAL_EDITOR
    var managedRow: ManagedAnyAssetRow? = nil
    init(managedRow: ManagedAnyAssetRow) { data = nil; self.managedRow = managedRow }
    #endif

    init(data: BlockFileMediaData) { self.data = data }

    var contentInsets: UIEdgeInsets {
        UIEdgeInsets(top: 1, left: 20, bottom: 1, right: 20)
    }
}
