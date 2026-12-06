import Foundation

extension NSItemProvider {
    
    private enum LoadFileRepresentationError: Error {
        case undefined
    }
    
    func loadFileRepresentation(forTypeIdentifier typeIdentifier: String, directory: URL) async throws -> URL {
        try await withCheckedThrowingContinuation { continuation in
            loadFileRepresentation(forTypeIdentifier: typeIdentifier) { url, error in
                if let error = error {
                    continuation.resume(throwing: error)
                } else if let url = url {
                    let fileManager = FileManager.default
                    let importDirectory = directory.appendingPathComponent(UUID().uuidString, isDirectory: true)
                    var createdImportDirectory = false
                    do {
                        try fileManager.createDirectory(at: directory, withIntermediateDirectories: true)
                        // A new directory owns this import without replacing an
                        // earlier provider's same-name unpublished attachment.
                        try fileManager.createDirectory(at: importDirectory, withIntermediateDirectories: false)
                        createdImportDirectory = true
                        let destination = importDirectory.appendingPathComponent(url.lastPathComponent, isDirectory: false)
                        // Foundation removes its temporary URL when this callback
                        // returns, so complete the original copy inside it.
                        try fileManager.copyItem(at: url, to: destination)
                        continuation.resume(returning: destination)
                    } catch {
                        if createdImportDirectory {
                            try? fileManager.removeItem(at: importDirectory)
                        }
                        continuation.resume(throwing: error)
                    }
                } else {
                    continuation.resume(throwing: LoadFileRepresentationError.undefined)
                }
            }
        }
    }
}
