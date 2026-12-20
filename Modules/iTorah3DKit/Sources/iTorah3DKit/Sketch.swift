import Foundation
import iTorahBoardKit

public extension Scene3D {
    /// A separate, reviewable draft. Input coordinates are mapped onto XZ without
    /// inferring any physical or halachic conversion.
    static func converting(sketch: BoardDocument, id: String, selectedIDs: Set<String>) throws -> Self {
        try sketch.validate()
        let items = sketch.elements.filter { selectedIDs.contains($0.id) }
        guard !items.isEmpty, items.count == selectedIDs.count, items.count <= 512,
              UUID(uuidString: id) != UUID(uuidString: sketch.id) else { throw BoardFailure.invalidScope }
        var lineage: [String: BoardValue] = [:]
        let nodes = try items.enumerated().map { index, item -> SceneNode in
            let key = "sketch-\(index)"
            var properties: [String: BoardValue] = ["elementID": .string(item.id)]
            properties["studyAnchorV2"] = item.properties["studyAnchorV2"]
            lineage[key] = .object(properties)
            let w = max(item.width,0.01), d = max(item.height,0.01)
            var node = SceneNode(id: key, kind: "wall", position: [item.x+w/2,0.5,item.y+d/2],
                                 size: [w,1,d], rotation: [0,-sin(item.rotation/2),0,cos(item.rotation/2)])
            switch item.kind {
            case "rectangle": break
            case "ellipse": node.kind = "cylinder"
            case "diamond":
                node.kind = "extrusion"
                node.points = [[0,0,-d/2],[w/2,0,0],[0,0,d/2],[-w/2,0,0]]
            case "line","arrow":
                node.kind = item.kind == "line" ? "path" : "arrow"
                node.points = [[-w/2,0,-d/2],[w/2,0,d/2]]
            case "stroke":
                node.kind = "path"
                node.position = [0,0,0]
                let points: [[Double]] = try cast(item.properties["points"])
                node.points = points.map { [$0[0],0,$0[1]] }
            case "text":
                node.kind = "label"
                node.label = try cast(item.properties["text"])
            default: throw BoardFailure.unsupported
            }
            return node
        }
        return try make(id: id, accountID: sketch.accountID, workspaceID: sketch.workspaceID,
                        ownerID: sketch.ownerID, nodes: nodes, metadata: [
                            "boardID": .string(sketch.id), "boardRevision": .number(Double(sketch.revision)),
                            "lineage": .object(lineage),
                            "assumptions": .array([.string("גובה משוער של יחידה אחת. מידות הסקיצה אינן שיעור הלכתי.")])
                        ])
    }
}
