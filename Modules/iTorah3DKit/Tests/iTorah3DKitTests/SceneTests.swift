import XCTest
import iTorahBoardKit
import iTorah3DKit

final class SceneTests: XCTestCase {
    func sample() throws -> Scene3D {
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Fixtures/mavoy.json")
        return try Scene3D(document: .read(Data(contentsOf: url)))
    }

    func testGolden() throws {
        let scene = try sample()
        XCTAssertEqual(try JSONDecoder().decode(Scene3D.self, from: JSONEncoder().encode(scene)), scene)
        XCTAssertEqual(try scene.evaluated(at: 2).last?.position[2],0)
        XCTAssertEqual(try scene.evaluated(at: 2,variantID: "open")[4].visible,false)
        XCTAssertThrowsError(try scene.setting(parameterID: "height",value: 2))
        let draft = try scene.setting(parameterID: "height",value: 0.6)
        let op = try draft.operation(from: scene,operationID: UUID().uuidString)
        XCTAssertEqual(op.upsert.map(\.id),["scene","beam"])
        let next = try scene.applying(op)
        XCTAssertEqual(next.document.revision,1)
        XCTAssertThrowsError(try next.applying(op))
        XCTAssertThrowsError(try scene.document.applying(op,editableKinds: BoardDocument.portableKinds))
        XCTAssertEqual(next.nodes[4].size[1],0.6)
    }

    func testStructuralEdits() throws {
        let original = try sample()
        let n = SceneNode(id: "pillar",kind: "cylinder",position: [0,1,0],size: [1,2,1])
        let draft = try original.adding(n)
        let op = try draft.operation(from: original,operationID: UUID().uuidString)
        XCTAssertEqual(op.upsert.map(\.id),["pillar"])
        XCTAssertEqual(try draft.removing(nodeID: n.id),original)
        XCTAssertThrowsError(try draft.adding(n))
        XCTAssertThrowsError(try draft.removing(nodeID: "marker"))
        XCTAssertThrowsError(try draft.removing(nodeID: "beam"))
    }

    func testBounds() throws {
        let scene = try sample()
        var n = scene.nodes[1]
        n.parentID = n.id
        XCTAssertThrowsError(try scene.replacing(n))
        n.parentID = nil
        n.size = []
        XCTAssertThrowsError(try scene.replacing(n))
        n.size = [1,1,1]
        n.assetHash = "https://invalid"
        XCTAssertThrowsError(try scene.replacing(n))
    }

    func testLineage() throws {
        let sketch = BoardDocument(id: UUID().uuidString,accountID: "a",workspaceID: "w",ownerID: "u",
            elements: [.init(id: "line",kind: "rectangle",x: 0,y: 0,width: 1,height: 2)])
        let result = try Scene3D.converting(sketch: sketch,id: UUID().uuidString,selectedIDs: ["line"])
        XCTAssertEqual(result.metadata["boardID"], .string(sketch.id))
        XCTAssertEqual(result.nodes.first?.kind,"wall")
        XCTAssertEqual(sketch.revision,0)
        XCTAssertThrowsError(try Scene3D.converting(sketch: sketch,id: sketch.id,selectedIDs: ["line"]))
    }
}
