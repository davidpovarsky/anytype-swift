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
    private var usesPreparedImageView = false
    private var imageViewTapHandler: ((UIImageView) -> Void)?

    override init(frame: CGRect) {
        super.init(frame: frame)
        setupUIElements()
    }

    required init?(coder: NSCoder) {
        super.init(coder: coder)
        setupUIElements()
    }

    func update(with configuration: BlockImageConfiguration) {
        handleFile(configuration: configuration)
        imageViewTapHandler = configuration.imageViewTapHandler
    }

    func update(with state: UICellConfigurationState) {
        tapGesture.isEnabled = state.isEditing
    }
    
    func setupUIElements() {
        addGestureRecognizer(tapGesture)
        installImageView(imageView)
    }

    private func installImageView(_ view: UIImageView) {
        view.contentMode = .scaleAspectFit
        view.clipsToBounds = true
        view.isUserInteractionEnabled = true
        view.backgroundColor = .Shape.tertiary

        addSubview(view) {
            $0.pinToSuperview(insets: Layout.imageViewInsets)
            $0.height.equal(to: Layout.imageContentViewDefaultHeight)
        }
    }

    // Cancelling Kingfisher does not retire an already queued completion or
    // fade transition. Those callbacks may only retain the detached old view;
    // the current prepared pixels have a distinct presentation owner.
    private func setPreparedImage(_ image: UIImage?) {
        currentFile = nil
        if !usesPreparedImageView {
            let retiredView = imageView
            retiredView.isHidden = true
            retiredView.wrapper.setImage(nil)
            retiredView.removeFromSuperview()
            imageView = UIImageView()
            installImageView(imageView)
            usesPreparedImageView = true
        }
        imageView.image = image
    }
    
    private func handleFile(configuration: BlockImageConfiguration) {
        if let prepared = configuration.preparedImage {
            switch prepared {
            case .unavailable: setPreparedImage(nil)
            case .image(let image): setPreparedImage(image)
            }
            return
        }
        guard let fileData = configuration.fileData else {
            setPreparedImage(nil)
            return
        }
        if usesPreparedImageView {
            imageView.image = nil
            usesPreparedImageView = false
        }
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
