import UIKit
import Combine
import Services
import AnytypeCore

final class BlockImageContentView: UIView, BlockContentView {
    private lazy var imageView = UIImageView()
    private lazy var tapGesture = BindableGestureRecognizer { [weak self] _ in
        guard let self else { return }
        imageViewTapHandler?(imageView)
    }
    private var currentFile: BlockFile?
    private var imageViewTapHandler: ((UIImageView) -> Void)?
    #if PINKHA_MANAGED_ORIGINAL_EDITOR
    private var managedIdentity: String?
    private var managedTask: Task<Void, Never>?
    private var managedInvalidation: AnyCancellable?
    #endif

    override init(frame: CGRect) {
        super.init(frame: frame)
        setupUIElements()
    }

    required init?(coder: NSCoder) {
        super.init(coder: coder)
        setupUIElements()
    }

    func update(with configuration: BlockImageConfiguration) {
        #if PINKHA_MANAGED_ORIGINAL_EDITOR
        if let row = configuration.managedRow, let media = configuration.managedMedia {
            imageViewTapHandler = configuration.imageViewTapHandler
            tapGesture.isEnabled = true // Current native read permission, not editing permission.
            guard managedIdentity != row.identity else { return }
            managedTask?.cancel(); managedIdentity = row.identity; currentFile = nil
            imageView.wrapper.setImage(nil)
            managedInvalidation = media.invalidated.sinkOnMain { [weak self] in
                self?.managedTask?.cancel(); self?.managedIdentity = nil
                self?.imageView.wrapper.setImage(nil); self?.tapGesture.isEnabled = false
                self?.imageViewTapHandler = nil
            }
            managedTask = Task { @MainActor [weak self, weak media] in
                guard let media else { return }
                do {
                    let image = try await media.image(for: row)
                    try Task.checkCancellation()
                    guard let self, managedIdentity == row.identity, media.row(blockID: row.blockID) == row else { return }
                    imageView.wrapper.setImage(image)
                } catch is CancellationError { }
                catch { media.report(error) }
            }
            return
        }
        managedTask?.cancel(); managedTask = nil; managedIdentity = nil; managedInvalidation = nil
        #endif
        handleFile(configuration: configuration)
        imageViewTapHandler = configuration.imageViewTapHandler
    }

    func update(with state: UICellConfigurationState) {
        #if PINKHA_MANAGED_ORIGINAL_EDITOR
        if managedIdentity != nil { tapGesture.isEnabled = true; return }
        #endif
        tapGesture.isEnabled = state.isEditing
    }
    
    func setupUIElements() {
        addGestureRecognizer(tapGesture)
        imageView.contentMode = .scaleAspectFit
        imageView.clipsToBounds = true
        imageView.isUserInteractionEnabled = true
        imageView.backgroundColor = .Shape.tertiary
        
        addSubview(imageView) {
            $0.pinToSuperview(insets: Layout.imageViewInsets)
            $0.height.equal(to: Layout.imageContentViewDefaultHeight)
        }
    }
    
    private func handleFile(configuration: BlockImageConfiguration) {
        guard let fileData = configuration.fileData else { return }
        anytypeAssert(
            fileData.state == .done,
            "Wrong state \(fileData.state) for block image"
        )
        setupImage(with: configuration)
    }
    
    func setupImage(with configuration: BlockImageConfiguration) {
        guard let file = configuration.fileData else { return }
        let oldFile = currentFile

        guard !file.metadata.targetObjectId.isEmpty else { return }

        let imageId = file.metadata.targetObjectId
        guard imageId != oldFile?.metadata.targetObjectId else { return }
        currentFile = file
                
        let imageWidth = configuration.maxWidth - Layout.imageViewInsets.right - Layout.imageViewInsets.left
        let imageSize = CGSize(width: imageWidth, height: Layout.imageContentViewDefaultHeight)
        
        let imageGuideline = ImageGuideline(size: imageSize)
        imageView.wrapper
            .imageGuideline(imageGuideline)
            .scalingType(.downsampling)
            .setImage(id: imageId)
    }
}

private extension BlockImageContentView {
    enum Layout {
        static let imageContentViewDefaultHeight: CGFloat = 250
        static let imageViewInsets = UIEdgeInsets(top: 10, left: 20, bottom: 10, right: 20)
    }
}
