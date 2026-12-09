import Foundation
import PinkhaKit
import ZIPFoundation

/// The host obtains a fresh, ACL-checked native snapshot before invoking this
/// adapter. Temporary exports never become another document persistence path.
enum PinkhaNativeDocumentExporter {
    enum Format: Sendable { case docx, pdf }

    nonisolated static func export(_ snapshot: PinkhaDocumentExportSnapshot, format: Format) throws -> URL {
        try Task.checkCancellation()
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("pinkha-export-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        do {
            switch format {
            case .docx:
                let package = directory.appendingPathComponent("package", isDirectory: true)
                try FileManager.default.createDirectory(at: package, withIntermediateDirectories: true)
                for (path, data) in try PinkhaDOCXExport.parts(for: snapshot) {
                    try Task.checkCancellation()
                    let file = package.appendingPathComponent(path)
                    try FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
                    try data.write(to: file, options: .atomic)
                }
                let output = directory.appendingPathComponent(PinkhaDocumentExportFileName.name(for: snapshot.title, format: .docx))
                try FileManager.default.zipItem(at: package, to: output, shouldKeepParent: false)
                try FileManager.default.removeItem(at: package)
                return output
            case .pdf:
                let output = directory.appendingPathComponent(PinkhaDocumentExportFileName.name(for: snapshot.title, format: .pdf))
                try PinkhaPDFExport.data(for: snapshot).write(to: output, options: .atomic)
                return output
            }
        } catch {
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
    }
}
