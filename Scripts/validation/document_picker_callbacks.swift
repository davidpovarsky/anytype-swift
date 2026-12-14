// Append this fixture to the exact DocumentPicker.swift source for a focused
// iOS Simulator executable. It uses the real UIKit/SwiftUI declarations and
// original coordinator; it does not present UI or establish a Hanlin roundtrip.

@main
struct DocumentPickerCallbackChecks {
    @MainActor
    static func main() throws {
        var assertions = 0
        var scenarios: [String] = []
        func expect(_ value: Bool, _ message: String) {
            guard value else { fatalError(message) }
            assertions += 1
        }

        let first = URL(fileURLWithPath: "/tmp/picker-fixture-first.txt")
        let second = URL(fileURLWithPath: "/tmp/picker-fixture-second.txt")
        let controller = UIDocumentPickerViewController(forOpeningContentTypes: [.data])

        // Existing trailing-closure and explicit onSelect calls remain accepted.
        let legacy = DocumentPicker(contentTypes: [.zip]) { _ in }
        let labeled = DocumentPicker(contentTypes: [.data], onSelect: { _ in })
        var explicitCancel = 0
        let cancellable = DocumentPicker(contentTypes: [.data], onCancel: {
            explicitCancel += 1
        }) { _ in }
        legacy.onCancel()
        labeled.onCancel()
        cancellable.onCancel()
        expect(legacy.contentTypes == [.zip], "legacy caller changed content types")
        expect(labeled.contentTypes == [.data], "labeled caller changed content types")
        expect(explicitCancel == 1, "explicit cancellation callback was not retained")
        scenarios.append("source-compatible initializers")

        var selected: [URL] = []
        var cancellations = 0
        let success = DocumentPickerCoordinator(onSelect: { selected.append($0) }, onCancel: {
            cancellations += 1
        })
        success.documentPicker(controller, didPickDocumentsAt: [first, second])
        success.documentPicker(controller, didPickDocumentsAt: [second])
        success.documentPickerWasCancelled(controller)
        success.documentPicker(controller, didPickDocumentsAt: [])
        expect(selected == [first], "selection must return only the first URL once")
        expect(cancellations == 0, "late cancellation replaced a successful selection")
        scenarios.append("success, multiple URLs and late callbacks")

        selected = []
        cancellations = 0
        let cancelled = DocumentPickerCoordinator(onSelect: { selected.append($0) }, onCancel: {
            cancellations += 1
        })
        cancelled.documentPickerWasCancelled(controller)
        cancelled.documentPickerWasCancelled(controller)
        cancelled.documentPicker(controller, didPickDocumentsAt: [first])
        expect(selected.isEmpty, "selection was delivered after cancellation")
        expect(cancellations == 1, "cancellation must be delivered once")
        scenarios.append("cancel and repeated delegate callbacks")

        selected = []
        cancellations = 0
        let empty = DocumentPickerCoordinator(onSelect: { selected.append($0) }, onCancel: {
            cancellations += 1
        })
        empty.documentPicker(controller, didPickDocumentsAt: [])
        empty.documentPicker(controller, didPickDocumentsAt: [])
        empty.documentPickerWasCancelled(controller)
        empty.documentPicker(controller, didPickDocumentsAt: [first])
        expect(selected.isEmpty, "empty selection must not become success")
        expect(cancellations == 1, "empty selection must finish as cancellation once")
        scenarios.append("empty selection")

        selected = []
        cancellations = 0
        let next = DocumentPickerCoordinator(onSelect: { selected.append($0) }, onCancel: {
            cancellations += 1
        })
        next.documentPicker(controller, didPickDocumentsAt: [second])
        expect(selected == [second], "new presentation inherited terminal state")
        expect(cancellations == 0, "new presentation inherited cancellation")
        scenarios.append("fresh coordinator after prior termination")

        selected = []
        cancellations = 0
        var reentrantSelection: DocumentPickerCoordinator?
        reentrantSelection = DocumentPickerCoordinator(onSelect: { value in
            selected.append(value)
            reentrantSelection?.documentPickerWasCancelled(controller)
            reentrantSelection?.documentPicker(controller, didPickDocumentsAt: [second])
        }, onCancel: { cancellations += 1 })
        reentrantSelection?.documentPicker(controller, didPickDocumentsAt: [first])
        expect(selected == [first], "reentrant selection escaped terminal fencing")
        expect(cancellations == 0, "reentrant cancellation escaped terminal fencing")
        reentrantSelection = nil
        scenarios.append("reentrant selection callback")

        selected = []
        cancellations = 0
        var reentrantCancel: DocumentPickerCoordinator?
        reentrantCancel = DocumentPickerCoordinator(onSelect: { selected.append($0) }, onCancel: {
            cancellations += 1
            reentrantCancel?.documentPickerWasCancelled(controller)
            reentrantCancel?.documentPicker(controller, didPickDocumentsAt: [first])
        })
        reentrantCancel?.documentPickerWasCancelled(controller)
        expect(selected.isEmpty, "reentrant selection followed cancellation")
        expect(cancellations == 1, "reentrant cancellation was repeated")
        reentrantCancel = nil
        scenarios.append("reentrant cancellation callback")

        let report: [String: Any] = [
            "result": "PASS", "scenarios": scenarios, "assertions": assertions,
            "nativeUI": "NOT_RUN", "hanlinSameCallIntegration": "NOT_RUN"
        ]
        let data = try JSONSerialization.data(withJSONObject: report, options: [.sortedKeys])
        print(String(decoding: data, as: UTF8.self))
    }
}
