#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost

/// A read-only consumer of the existing saved migration selection. The original
/// owner still performs native admission; no imported context is installed into
/// the ordinary cached editor and no destination-derived field is rewritten.
enum PinkhaImportedPropertiesReader {
    static func read(
        destinationObjectID: String,
        networkID: String,
        selections: PinkhaMigrationSelectionStore,
        client: AnyHTTPClient,
        session: AnyApplicationSession
    ) async throws -> AnyNativeImportedSourceFactsSnapshot? {
        try Task.checkCancellation()
        guard let selected = try await selections.completedSelection(
            for: destinationObjectID, networkID: networkID, client: client, session: session
        ) else { return nil }
        try Task.checkCancellation()

        let opening = Task<AnyNativeImportedContextOwner, Error> {
            if let ordinary = selected.ordinaryReference {
                return try await AnyNativeImportedContextOwner.openContent(
                    client: client, session: session,
                    preservationReference: selected.preservationReference,
                    preservationJournalDirectory: selected.journalParent,
                    contentReference: selected.contentReference,
                    ordinaryPropertyReference: ordinary,
                    ordinaryPropertyJournalDirectory: selected.journalParent,
                    archiveSource: .retainedFile(selected.archiveURL))
            }
            return try await AnyNativeImportedContextOwner.openContent(
                client: client, session: session,
                preservationReference: selected.preservationReference,
                preservationJournalDirectory: selected.journalParent,
                contentReference: selected.contentReference,
                archiveSource: .retainedFile(selected.archiveURL))
        }

        do {
            let owner = try await withTaskCancellationHandler {
                try await opening.value
            } onCancel: {
                opening.cancel()
            }
            let facts = try await owner.withDocument(destinationObjectID: destinationObjectID) {
                entry, context, lease in
                guard Data(entry.objectID.utf8) == Data(destinationObjectID.utf8) else {
                    throw AnyHostError.wrongWorkspace
                }
                return try await AnyNativeImportedSourceFactsStore(client: client, workspace: lease.workspace)
                    .read(sourceObjectID: entry.sourceObjectID, directory: context.sourceFactsDirectory,
                          lease: lease)
            }
            await owner.closeAndDrain()
            try Task.checkCancellation()
            return facts
        } catch {
            opening.cancel()
            // A cancelled/retired caller can still receive a late open success.
            // Join it and drain that real owner before releasing this read.
            if case .success(let owner) = await opening.result {
                await owner.closeAndDrain()
            }
            throw error
        }
    }
}
#endif
