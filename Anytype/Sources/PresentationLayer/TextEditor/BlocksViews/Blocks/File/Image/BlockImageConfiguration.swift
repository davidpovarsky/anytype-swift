import UIKit
import Services

struct BlockImageConfiguration: BlockConfiguration {
    typealias View = BlockImageContentView

    let blockId: String
    let maxWidth: CGFloat
    let alignment: LayoutAlignment
    @EquatableNoop private(set) var fileData: BlockFile?
    @EquatableNoop private(set) var imageViewTapHandler: (UIImageView) -> Void
    #if PINKHA_MANAGED_ORIGINAL_EDITOR
    var managedRow: ManagedAnyAssetRow? = nil
    @EquatableNoop var managedMedia: (any EditorManagedAssetMediaServices)? = nil

    init(blockId: String, maxWidth: CGFloat, alignment: LayoutAlignment,
         managedRow: ManagedAnyAssetRow, managedMedia: any EditorManagedAssetMediaServices,
         imageViewTapHandler: @escaping (UIImageView) -> Void) {
        self.blockId = blockId; self.maxWidth = maxWidth; self.alignment = alignment
        fileData = nil; self.managedRow = managedRow; self.managedMedia = managedMedia
        self.imageViewTapHandler = imageViewTapHandler
    }
    #endif

    init(
        blockId: String,
        maxWidth: CGFloat,
        alignment: LayoutAlignment,
        fileData: BlockFile,
        imageViewTapHandler: @escaping (UIImageView) -> Void
    ) {
        self.blockId = blockId
        self.maxWidth = maxWidth
        self.alignment = alignment
        self.fileData = fileData
        self.imageViewTapHandler = imageViewTapHandler
    }
}
