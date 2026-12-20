import Foundation
import iTorahBoardKit
import iTorah3DKit
import UnifiedBoardDocuments

public extension BoardDocumentSession {
    func scene(_ reference: Scene3DReference) async throws -> Scene3D {
        guard let version = try await read(revision: reference.revision),
              version.board.id == reference.id else { throw BoardFailure.invalidScope }
        let scene = try Scene3D(document: version.board)
        _ = try scene.evaluated(at: 0, variantID: reference.variantID)
        return scene
    }

    func saveScene(_ draft: Scene3D, against base: Revision, operationID: UUID,
                   serverReadableConsent: Bool) async throws -> Revision {
        let original = try Scene3D(document: base.board)
        let op = try draft.operation(from: original, operationID: operationID.uuidString)
        return try await apply(op, against: base, editableKinds: Scene3D.editableKinds,
                               serverReadableConsent: serverReadableConsent)
    }
}
