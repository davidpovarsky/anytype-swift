import TorahInspectorCore

@MainActor
public enum TorahInspectorRepositoryFactory {
    public static func make(
        workspace: AnytypeTorahWorkspace,
        documentCapacity: Int = 30,
        relationshipCapacity: Int = 50,
        notesFetcher: @escaping TorahInspectorRepository.NotesFetcher = { selection in
            throw TorahProviderError.capabilityUnavailable(selection.providerID)
        },
        relatedDocumentsFetcher: @escaping TorahInspectorRepository.RelatedDocumentsFetcher = { _ in .unavailable },
        sourceRegistry: TorahInspectorCore.TorahProviderRegistry? = nil,
        allowNetwork: Bool = false
    ) -> TorahInspectorRepository {
        TorahInspectorRepository(
            documentCapacity: documentCapacity,
            relationshipCapacity: relationshipCapacity,
            textFetcher: { reference, providerID in
                try await workspace.fetchSectionText(
                    reference: reference,
                    providerID: providerID
                )
            },
            linksFetcher: { reference, providerID in
                try await workspace.links(for: reference, providerID: providerID)
            },
            topicsFetcher: { reference, providerID in
                try await workspace.topics(for: reference, providerID: providerID)
            },
            notesFetcher: notesFetcher,
            relatedDocumentsFetcher: relatedDocumentsFetcher,
            sourceRegistry: sourceRegistry,
            allowNetwork: allowNetwork
        )
    }
}
