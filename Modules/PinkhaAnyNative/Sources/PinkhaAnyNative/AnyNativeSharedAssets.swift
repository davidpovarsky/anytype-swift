#if canImport(UIKit)
import Foundation
import PinkhaAnyEngine
import PinkhaAnyUI
import SwiftUI
import UniformTypeIdentifiers

/// Presents only bytes verified by the mounted document owner's asset client.
@MainActor
struct AnyNativeSharedAssets: View {
    let workspace: AnyNativeManagedWorkspace
    let objectID: String
    let version: String

    private struct Selection {
        let url: URL
        let version: String
        let mutationID: UUID
    }

    private struct Download: FileDocument {
        static let readableContentTypes: [UTType] = [.data]
        let data: Data
        init(_ data: Data) { self.data = data }
        init(configuration: ReadConfiguration) throws {
            guard let data = configuration.file.regularFileContents else { throw CocoaError(.fileReadCorruptFile) }
            self.data = data
        }
        func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
            FileWrapper(regularFileWithContents: data)
        }
    }

    @Environment(\.dismiss) private var dismiss
    @State private var assets: [AnyManagedAssetReference] = []
    @State private var cursor: String?
    @State private var selection: Selection?
    @State private var canAttach = false
    @State private var picker = false
    @State private var consent = false
    @State private var export = false
    @State private var download: Download?
    @State private var downloadName = ""
    @State private var failure: String?
    @State private var task: Task<Void, Never>?
    @State private var epoch = UUID()

    var body: some View {
        NavigationStack {
            List {
                ForEach(assets, id: \.fileID) { asset in
                    Button(asset.name, systemImage: "square.and.arrow.down") {
                        perform {
                            let bytes = try await workspace.readManagedAsset(asset)
                            try Task.checkCancellation()
                            guard workspace.isCurrent else { return }
                            download = Download(bytes)
                            downloadName = asset.name
                            export = true
                        }
                    }
                }
                if let cursor {
                    Button(AnyUIErrorText.text("עוד קבצים", "More files")) {
                        perform { try await load(after: cursor) }
                    }
                }
                if canAttach {
                    if selection != nil {
                        Button(AnyUIErrorText.text("צירוף הקובץ שנבחר", "Attach selected file")) { consent = true }
                        Button(AnyUIErrorText.text("ביטול הבחירה", "Discard selection")) { selection = nil }
                    } else {
                        Button(AnyUIErrorText.text("בחירת קובץ", "Select a file"), systemImage: "plus") { picker = true }
                    }
                }
                if let failure { Text(failure) }
                if task != nil { ProgressView() }
            }
            .disabled(task != nil)
            .navigationTitle(AnyUIErrorText.text("קבצים מצורפים משותפים", "Shared attachments"))
            .toolbar {
                Button(AnyUIErrorText.text("סגירה", "Close")) { dismiss() }
            }
        }
        .task(id: objectID) {
            perform {
                canAttach = try await workspace.hasCurrentWriteAccess()
                try await load(after: nil)
            }
        }
        .onDisappear { epoch = UUID(); task?.cancel(); task = nil; download = nil }
        .fileImporter(isPresented: $picker, allowedContentTypes: [.data]) { result in
            do {
                let url = try result.get()
                selection = Selection(url: url, version: version, mutationID: UUID())
                consent = true
            } catch { failure = AnyUIErrorText.describe(error) }
        }
        .confirmationDialog(AnyUIErrorText.text("לצרף את הקובץ כך שהשרת יוכל לקרוא אותו?",
                                                "Attach this file so the server can read it?"),
                            isPresented: $consent, titleVisibility: .visible) {
            Button(AnyUIErrorText.text("צירוף", "Attach")) {
                guard let selection, canAttach else { return }
                perform {
                    let url = selection.url
                    let scoped = url.startAccessingSecurityScopedResource()
                    defer { if scoped { url.stopAccessingSecurityScopedResource() } }
                    let mime = UTType(filenameExtension: url.pathExtension)?.preferredMIMEType ?? "application/octet-stream"
                    _ = try await workspace.attachManagedAsset(objectID: objectID, ifVersion: selection.version,
                        mutationID: selection.mutationID, fileURL: url, name: url.lastPathComponent,
                        mime: mime.lowercased(), consent: true)
                    try Task.checkCancellation()
                    self.selection = nil
                    try await load(after: nil)
                }
            }
            Button(AnyUIErrorText.text("ביטול", "Cancel"), role: .cancel) { }
        } message: {
            Text(AnyUIErrorText.text("עד 4 מביבייט לקובץ.", "Up to 4 MiB per file."))
        }
        .fileExporter(isPresented: $export, document: download, contentType: .data,
                      defaultFilename: downloadName) { result in
            download = nil
            if case let .failure(error) = result { failure = AnyUIErrorText.describe(error) }
        }
    }

    private func load(after: String?) async throws {
        let page = try await workspace.listManagedAssets(objectID: objectID, after: after)
        try Task.checkCancellation()
        guard workspace.isCurrent else { return }
        assets = (after == nil ? [] : assets) + page.assets
        cursor = page.nextAfterID
    }

    private func perform(_ operation: @escaping @MainActor () async throws -> Void) {
        guard task == nil, workspace.isCurrent else { return }
        let token = UUID()
        epoch = token
        failure = nil
        task = Task { @MainActor in
            defer { if epoch == token { task = nil } }
            do { try await operation() }
            catch { if !Task.isCancelled, epoch == token { failure = AnyUIErrorText.describe(error) } }
        }
    }
}
#endif
