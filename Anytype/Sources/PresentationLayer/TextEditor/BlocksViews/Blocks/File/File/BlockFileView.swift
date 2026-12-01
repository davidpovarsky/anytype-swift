import UIKit
import Combine
import Services

struct BlockFileMediaData: Hashable {
    let targetObjectId: String
    let documentId: String
    let spaceId: String
}

final class BlockFileView: UIView, BlockContentView {

    // Resolves only for the ordinary document configuration. Constructing a
    // prepared native file view must not acquire a Heart document provider.
    private lazy var documentService: any OpenedDocumentsProviderProtocol =
        Container.shared.openedDocumentProvider()
    
    private var document: (any BaseDocumentProtocol)?
    private var targetObjectId: String?
    private var cancellable: AnyCancellable?
    private var presentationGeneration = UUID()
    
    override init(frame: CGRect) {
        super.init(frame: frame)
        setup()
    }

    required init?(coder: NSCoder) {
        super.init(coder: coder)
        setup()
    }

    func update(with configuration: BlockFileConfiguration) {
        switch configuration.source {
        case .prepared(let file):
            retirePresentation()
            if let file {
                handle(name: file.name, mime: file.mime, sizeInBytes: file.sizeInBytes)
            }
        case .document(let data):
            if document?.objectId != data.documentId {
                retirePresentation()
                document = documentService.document(objectId: data.documentId, spaceId: data.spaceId)
            }
            if targetObjectId != data.targetObjectId {
                targetObjectId = data.targetObjectId
                let generation = UUID()
                presentationGeneration = generation
                cancellable = document?.targetDetailsPublisher(targetObjectId: data.targetObjectId)
                    .sinkOnMain { [weak self] fileDetails in
                        guard let self, self.presentationGeneration == generation else { return }
                        self.handle(fileDetails: fileDetails)
                    }
            }
        }
    }

    private func retirePresentation() {
        presentationGeneration = UUID()
        cancellable?.cancel()
        cancellable = nil
        document = nil
        targetObjectId = nil
        titleView.text = nil
        sizeView.text = nil
        imageView.image = nil
    }

    func setup() {
        layoutUsing.anchors { $0.height.equal(to: 32) }
        addSubview(contentView) {
            $0.pinToSuperview()
        }
    
        contentView.layoutUsing.stack {
            $0.hStack(
                $0.hGap(fixed: 3),
                imageView,
                $0.hGap(fixed: 7),
                titleView,
                $0.hGap(fixed: 10),
                sizeView,
                $0.hGap()
            )
        }
        
        imageView.layoutUsing.anchors {
            $0.width.equal(to: 18)
        }
        
        translatesAutoresizingMaskIntoConstraints = true
    }
    
    // MARK: - Private
    
    private func handle(fileDetails: FileDetails) {
        handle(name: fileDetails.fileName, mime: fileDetails.fileMimeType,
               sizeInBytes: Int64(fileDetails.sizeInBytes))
    }

    private func handle(name: String, mime: String, sizeInBytes: Int64) {
        titleView.text = name
        let icon = FileIconBuilder.convert(mime: mime, fileName: name)
        imageView.image = UIImage(asset: icon)
        sizeView.text = ByteCountFormatter.fileFormatter.string(fromByteCount: sizeInBytes)
    }
    
    // MARK: - Views
    let contentView = UIView()
    
    let imageView: UIImageView  = {
        let view = UIImageView()
        view.contentMode = .center
        return view
    }()
    
    let titleView: UILabel = {
        let view = UILabel()
        view.font = .bodyRegular
        view.textColor = .Text.primary
        return view
    }()
    
    let sizeView: UILabel = {
        let view = UILabel()
        view.font = .calloutRegular
        view.textColor = .Text.secondary
        return view
    }()
}
