import Foundation
import SwiftUI
import UniformTypeIdentifiers

struct DocumentPicker: View {
    
    let contentTypes: [UTType]
    let onSelect: (URL) -> Void
    let onCancel: () -> Void

    init(contentTypes: [UTType], onCancel: @escaping () -> Void = {}, onSelect: @escaping (URL) -> Void) {
        self.contentTypes = contentTypes
        self.onSelect = onSelect
        self.onCancel = onCancel
    }
    
    @Environment(\.dismiss) private var dismiss
    
    var body: some View {
        DocumentPickerWrapper(contentTypes: contentTypes, onCancel: {
            onCancel()
            dismiss()
        }) { url in
            onSelect(url)
            dismiss()
        }
        .ignoresSafeArea()
    }
}

fileprivate struct DocumentPickerWrapper: UIViewControllerRepresentable {
    
    let contentTypes: [UTType]
    let onCancel: () -> Void
    let onSelect: (URL) -> Void
    
    func makeUIViewController(context: Context) -> UIDocumentPickerViewController {
        let controller = UIDocumentPickerViewController(forOpeningContentTypes: contentTypes)
        controller.allowsMultipleSelection = false
        controller.shouldShowFileExtensions = true
        controller.delegate = context.coordinator
        return controller
    }
    
    func updateUIViewController(_ uiViewController: UIDocumentPickerViewController, context: Context) {}
    
    func makeCoordinator() -> DocumentPickerCoordinator {
        DocumentPickerCoordinator(onSelect: onSelect, onCancel: onCancel)
    }
}

fileprivate final class DocumentPickerCoordinator: NSObject, UIDocumentPickerDelegate {
    
    private let onSelect: (URL) -> Void
    private let onCancel: () -> Void
    private var didFinish = false

    init(onSelect: @escaping (URL) -> Void, onCancel: @escaping () -> Void) {
        self.onSelect = onSelect
        self.onCancel = onCancel
    }
    
    func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
        guard !didFinish else { return }
        didFinish = true
        guard let url = urls.first else {
            onCancel()
            return
        }
        onSelect(url)
    }

    func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) {
        guard !didFinish else { return }
        didFinish = true
        onCancel()
    }
}
