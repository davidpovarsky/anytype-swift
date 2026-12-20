import Foundation

public extension BoardOperation {
    /// Each step consumes a contiguous ACKed operation, including edit/revert
    /// pairs which cannot safely be inferred from the final snapshot.
    func rebased(over remote: BoardOperation, in prior: BoardDocument) throws -> BoardOperation {
        guard boardID == prior.id, remote.boardID == boardID,
              expectedRevision == prior.revision, remote.expectedRevision == expectedRevision,
              remote.operationID != operationID, unknown.isEmpty, remote.unknown.isEmpty,
              expectedRevision < 9_007_199_254_740_991 else { throw BoardFailure.conflict }
        let mine = footprint(in: prior)
        guard mine.isDisjoint(with: remote.footprint(in: prior)) else { throw BoardFailure.conflict }
        var result = self
        result.expectedRevision += 1
        return result
    }

    private func footprint(in prior: BoardDocument) -> Set<String> {
        let ids = Set(remove + upsert.map(\.id))
        var touched = Set(ids.map { "id:" + $0 })
        for item in prior.elements.filter({ ids.contains($0.id) }) + upsert {
            for key in ["startID", "endID"] {
                if case .string(let id) = item.properties[key] { touched.insert("id:" + id) }
            }
            if case .string(let group) = item.properties["groupID"] { touched.insert("group:" + group) }
            guard case .object(let extra) = item.extensions["excalidraw"] else { continue }
            for key in ["containerId", "frameId"] {
                if case .string(let id) = extra[key] { touched.insert("id:" + id) }
            }
            if case .array(let groups) = extra["groupIds"] {
                for case .string(let group) in groups { touched.insert("group:" + group) }
            }
            if case .array(let links) = extra["boundElements"] {
                for case .object(let link) in links {
                    if case .string(let id) = link["id"] { touched.insert("id:" + id) }
                }
            }
        }
        return touched
    }
}
