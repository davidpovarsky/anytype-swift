import Foundation

public enum BoardFailure: Error, Equatable {
    case malformed, conflict, unsupported, invalidScope, tooLarge
}

public extension BoardDocument {
    static let portableKinds: Set<String> = [
        "rectangle", "ellipse", "diamond", "text", "image", "line", "arrow", "stroke"
    ]

    static func read(_ data: Data) throws -> Self {
        guard data.count <= 8_388_608 else { throw BoardFailure.tooLarge }
        let board = try JSONDecoder().decode(Self.self, from: data)
        try board.validate()
        return board
    }

    func validate() throws {
        guard schemaVersion == 1, let uuid = UUID(uuidString: id),
              uuid.uuidString != "00000000-0000-0000-0000-000000000000",
              !accountID.isEmpty, !workspaceID.isEmpty, !ownerID.isEmpty,
              (0...9_007_199_254_740_991).contains(revision),
              elements.count <= 10000, Set(elements.map(\.id)).count == elements.count
        else { throw BoardFailure.malformed }
        for e in elements {
            guard !e.id.isEmpty, e.id.utf8.count <= 128, !e.kind.isEmpty,
                  [e.x,e.y,e.width,e.height,e.rotation].allSatisfy({ $0.isFinite && abs($0) <= 1000 }),
                  e.width >= 0, e.height >= 0 else { throw BoardFailure.malformed }
            if e.kind == "image" {
                guard case .string(let hash) = e.properties["assetHash"], hash.utf8.count == 64,
                      hash.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) })
                else { throw BoardFailure.malformed }
            }
            if e.kind == "text", case .string = e.properties["text"] {} else if e.kind == "text" {
                throw BoardFailure.malformed
            }
            if e.kind == "stroke" {
                guard case .array(let points) = e.properties["points"], !points.isEmpty else { throw BoardFailure.malformed }
                for point in points {
                    guard case .array(let tuple) = point, tuple.count == 3,
                          case .number(let x) = tuple[0], case .number(let y) = tuple[1],
                          case .number(let p) = tuple[2], abs(x) <= 1000, abs(y) <= 1000,
                          (0...1).contains(p) else { throw BoardFailure.malformed }
                }
            }
        }
        guard try JSONEncoder().encode(self).count <= 8_388_608 else { throw BoardFailure.tooLarge }
    }

    /// Pure preview. The authenticated host commits against the original native version and records the ACK.
    func applying(_ operation: BoardOperation, editableKinds: Set<String>) throws -> Self {
        try validate()
        guard operation.boardID == id, operation.expectedRevision == revision else { throw BoardFailure.conflict }
        let ids = operation.upsert.map(\.id) + operation.remove
        guard UUID(uuidString: operation.operationID) != nil, operation.unknown.isEmpty,
              !ids.isEmpty, ids.count <= 1024, Set(ids).count == ids.count else { throw BoardFailure.malformed }
        let scene = elements.first?.kind == "scene3D"
        let editable = editableKinds.intersection(scene ? ["scene3D", "node3D"] : Self.portableKinds)
        if scene && operation.remove.contains("scene") { throw BoardFailure.unsupported }
        var next = self
        var positions = Dictionary(uniqueKeysWithValues: elements.enumerated().map { ($1.id, $0) })
        for id in operation.remove {
            guard let index = positions[id], editable.contains(elements[index].kind) else { throw BoardFailure.unsupported }
        }
        for e in operation.upsert {
            guard editable.contains(e.kind) else { throw BoardFailure.unsupported }
            if let index = positions[e.id] {
                let old = elements[index]
                guard old.kind == e.kind, old.unknown == e.unknown,
                      old.extensions.keys.allSatisfy({ e.extensions[$0] != nil }) else { throw BoardFailure.unsupported }
                next.elements[index] = e
            } else {
                positions[e.id] = next.elements.count
                next.elements.append(e)
            }
        }
        let removed = Set(operation.remove)
        next.elements.removeAll { removed.contains($0.id) }
        next.revision += 1
        try next.validate()
        return next
    }
}
