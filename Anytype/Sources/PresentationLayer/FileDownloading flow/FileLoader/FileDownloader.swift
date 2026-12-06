import Foundation

final class FileDownloader {
    let session = URLSession.shared

    func downloadData(url: URL) async throws -> Data {
        let (data, _) = try await session.data(from: url)

        return data
    }

    /// Retain each download in its own system-created temporary directory.
    /// The original document picker can still be copying an earlier handoff.
    static func moveDownloadedFile(at sourceURL: URL, suggestedFilename: String?) throws -> URL {
        guard sourceURL.isFileURL else {
            throw CocoaError(.fileReadUnsupportedScheme)
        }

        let filename: String
        if let suggestedFilename,
           !suggestedFilename.isEmpty,
           suggestedFilename != ".", suggestedFilename != "..",
           !suggestedFilename.contains("/"), !suggestedFilename.contains("\0") {
            filename = suggestedFilename
        } else {
            filename = "download"
        }

        // Foundation creates a new directory on the source volume. No existing
        // handoff or shared temporary-directory contents are removed.
        let directory = try FileManager.default.url(
            for: .itemReplacementDirectory, in: .userDomainMask,
            appropriateFor: sourceURL, create: true)
        do {
            let destination = directory.appendingPathComponent(filename, isDirectory: false)
            try FileManager.default.moveItem(at: sourceURL, to: destination)
            return destination
        } catch {
            // This directory was created by this call and never handed off.
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
    }
}
