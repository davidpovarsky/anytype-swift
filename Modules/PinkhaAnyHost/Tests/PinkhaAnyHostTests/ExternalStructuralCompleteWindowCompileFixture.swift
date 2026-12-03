import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration
import PinkhaAnyHost

// Ordinary-import compile witnesses only. These private functions are unused;
// compiling them creates no owner, journal, native grant or operation.
private func externalCompleteCapabilities(
    workspace: AnyManagedWorkspaceService, objectID: String,
    authorize: @escaping @Sendable () async throws -> Void
) async throws -> AnyStructuralCompleteWindowCapabilities {
    try await workspace.structuralCompleteWindowCapabilities(objectID: objectID, authorize: authorize)
}

private func externalCompleteInput(
    read: AnyTorahQuoteRead, objectID: String, blockID: String,
    action: AnyStructuralKeyboardAction, draft: String, selection: NSRange,
    previousDraft: String?, revision: UInt64, isComposing: Bool
) throws -> AnyStructuralCompleteKeyboardInput {
    try .init(read: read, objectID: objectID, blockID: blockID, action: action,
        draft: draft, selection: selection, previousDraft: previousDraft,
        revision: revision, isComposing: isComposing)
}

private func externalCompletePrepare(
    store: AnyStructuralDocumentStore, input: AnyStructuralCompleteKeyboardInput
) async throws -> AnyStructuralCompleteOperationObservation {
    try await store.prepareCompleteKeyboard(input)
}

private func externalCompleteColdPrepare(
    store: AnyStructuralDocumentStore, operationID: String
) async throws -> AnyStructuralCompleteOperationObservation {
    try await store.prepareCompleteKeyboard(operationID: operationID)
}

private func externalCompleteCommit(
    store: AnyStructuralDocumentStore, operationID: String
) async throws -> AnyStructuralCompleteOperationObservation {
    try await store.commitCompleteKeyboard(operationID: operationID)
}

private func externalCompleteStatus(
    store: AnyStructuralDocumentStore, operationID: String
) async throws -> AnyStructuralCompleteOperationObservation {
    try await store.completeKeyboardStatus(operationID: operationID)
}

private func externalCompleteRetained(
    store: AnyStructuralDocumentStore, operationID: String
) async throws -> AnyStructuralCompleteRetainedInput {
    try await store.retainedCompleteKeyboardInput(operationID: operationID)
}

private func externalCompletePublicFields(
    capability: AnyStructuralCompleteWindowCapabilities,
    retained: AnyStructuralCompleteRetainedInput,
    observation: AnyStructuralCompleteOperationObservation,
    input: AnyStructuralCompleteKeyboardInput
) {
    let _: Bool = capability.serviceAvailable
    let _: Bool = capability.runtimeQualified
    let _: Bool = capability.activated
    let _: Bool = capability.originalRuntimeQualified
    let _: Bool = capability.keyboardActivated
    let _: Bool = capability.quoteReadServiceAvailable
    let _: AnyJSON = capability.original
    let _: String = retained.operationID
    let _: AnyJSON = retained.request
    let _: AnyJSON? = retained.proposal
    let _: String = retained.state
    let _: [AnyJSON] = retained.nativeObservations
    let _: String = observation.operationID
    let _: AnyJSON? = observation.receipt
    let _: String? = observation.historicalChangeID
    let _: AnyStructuralCompleteOperationPhase = observation.phase
    let _: AnyTorahQuoteRead? = observation.current
    let _: AnyJSON? = observation.outcome
    let _: String? = observation.focusID
    let _: Int? = observation.focusUTF16
    let _: AnyJSON? = observation.nativeFailure
    let _: (any Error)? = observation.currentReadError
    let _: AnyStructuralKeyboardInput = input.original
    let _: AnyJSON = input.request
    let _: String = input.operationID
}
