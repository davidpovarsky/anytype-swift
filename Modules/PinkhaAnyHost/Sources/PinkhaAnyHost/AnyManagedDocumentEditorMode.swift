import Foundation
import PinkhaAnyEngine

/// Routing information from the original signed native history, never a lease.
public enum AnyManagedDocumentEditorMode: String, Equatable, Sendable {
    case legacy
    case structuralRequired = "structural-required"
}

public struct AnyManagedDocumentEditorModeObservation: Equatable, Sendable {
    public static let contract = "unified-managed-document-editor-mode-v1"
    public let spaceID: String
    public let objectID: String
    public let mode: AnyManagedDocumentEditorMode
    public let nativeFrontier: [String]
    public let hasStructuralControls: Bool
    public let currentReaderCheckedAtObservation: Bool

    static func decode(_ value: AnyJSON, spaceID: String, objectID: String) throws -> Self {
        guard value["spaceId"]?.string?.utf8.elementsEqual(spaceID.utf8) == true,
              value["objectId"]?.string?.utf8.elementsEqual(objectID.utf8) == true else {
            throw AnyHostError.wrongWorkspace
        }
        guard let fields = value.object,
              Set(fields.keys) == Set(["contract", "spaceId", "objectId", "mode", "nativeFrontier",
                                       "hasStructuralControls", "currentReaderCheckedAtObservation"]),
              value["contract"]?.string == Self.contract,
              let modeText = value["mode"]?.string,
              let mode = AnyManagedDocumentEditorMode(rawValue: modeText),
              let controls = value["hasStructuralControls"]?.bool,
              controls == (mode == .structuralRequired),
              value["currentReaderCheckedAtObservation"]?.bool == true,
              let heads = value["nativeFrontier"]?.array,
              !heads.isEmpty, heads.count <= 65_536 else {
            throw AnyEngineError.incompatibleSchema("verified managed document editor mode v1")
        }
        let frontier = try heads.map { item -> String in
            guard let id = item.string, AnyManagedDocumentTransport.validComponent(id) else {
                throw AnyEngineError.incompatibleSchema("native editor mode frontier")
            }
            return id
        }
        guard Set(frontier).count == frontier.count else {
            throw AnyEngineError.incompatibleSchema("unique native editor mode frontier")
        }
        return .init(spaceID: spaceID, objectID: objectID, mode: mode, nativeFrontier: frontier,
                     hasStructuralControls: controls, currentReaderCheckedAtObservation: true)
    }
}

extension AnyManagedWorkspaceService {
    /// Borrows the existing captured account/run owner. Absence of the exact
    /// native capability is unavailable, never evidence of a legacy document.
    /// Identity admission remains the separate original identity contract.
    public func observeManagedDocumentEditorMode(objectID: String) async throws -> AnyManagedDocumentEditorModeObservation {
        guard AnyManagedDocumentTransport.validComponent(objectID) else {
            throw AnyEngineError.invalidEndpoint
        }
        return try await documents.owner.perform { lease in
            try await documents.client.requireNativeAccountRun(documents.binding)
            let global = try await documents.client.requestJSON(method: "GET",
                path: ["v1", "pinkha", "capabilities"], maximumResponseBytes: 65_536,
                authorize: { try await lease.validate() })
            guard global["managedDocumentEditorMode"]?.integer == 1 else {
                throw AnyEngineError.incompatibleSchema("native managed document editor mode")
            }
            let bound = try await documents.boundRequest(method: "GET", suffix: ["capabilities"],
                authorize: { try await lease.validate() })
            guard bound["contract"]?.string == "unified-documents-native-v1",
                  bound["managedDocumentEditorMode"]?.integer == 1 else {
                throw AnyEngineError.incompatibleSchema("bound managed document editor mode")
            }
            let value = try await documents.boundRequest(method: "GET", suffix: [objectID, "editor-mode"],
                authorize: { try await lease.validate() })
            return try AnyManagedDocumentEditorModeObservation.decode(value, spaceID: scope.spaceID, objectID: objectID)
        }
    }
}
