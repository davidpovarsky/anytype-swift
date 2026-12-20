import Foundation
import iTorahBoardKit
import iTorah3DKit
@_spi(Acceptance) import iTorah3DApple

/// Synthetic loopback acceptance only. Credentials arrive exclusively through stdin.
@main struct Exchange {
    struct Input: Decodable { let roomID, sessionToken, sceneID: String }
    struct Read: Decodable { let document: Scene3D; let canEdit: Bool }
    struct Ack: Decodable { let revision: Int; let operationID: String }

    @MainActor static func main() async throws {
        let input = try JSONDecoder().decode(Input.self, from: FileHandle.standardInput.readDataToEndOfFile())
        guard UUID(uuidString: input.sceneID) != nil, !input.roomID.contains("/") else { throw BoardFailure.invalidScope }
        let url = URL(string: "http://127.0.0.1:54319/v2/rooms/")!
            .appendingPathComponent(input.roomID).appendingPathComponent("boards").appendingPathComponent(input.sceneID)
        let session = URLSession(configuration: .ephemeral)
        defer { session.invalidateAndCancel() }
        func request<T: Decodable>(_ path: URL, body: Data? = nil) async throws -> T {
            var req = URLRequest(url: path, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 10)
            req.setValue("Bearer " + input.sessionToken, forHTTPHeaderField: "Authorization")
            if let body {
                req.setValue("application/json", forHTTPHeaderField: "Content-Type")
                req.httpMethod = "POST"
                req.httpBody = body
            }
            let (data,response) = try await session.data(for: req)
            guard (response as? HTTPURLResponse)?.statusCode == 200 else { throw BoardFailure.conflict }
            return try JSONDecoder().decode(T.self, from: data)
        }
        let snapshot: Read = try await request(url)
        let scene = snapshot.document
        guard snapshot.canEdit, scene.document.workspaceID == input.roomID, scene.document.id == input.sceneID,
              try validateRealityScene(scene) == scene.nodes.count,
              var marker = scene.nodes.first(where: { $0.id == "marker" }) else { throw BoardFailure.invalidScope }
        marker.color = "#BB2255"
        let draft = try scene.replacing(marker)
        let op = try draft.operation(from: scene, operationID: UUID().uuidString.lowercased())
        let ack: Ack = try await request(url.appendingPathComponent("operations"),body: JSONEncoder().encode(op))
        let reopened: Read = try await request(url)
        guard ack.operationID == op.operationID, ack.revision == scene.document.revision+1,
              try reopened.document == scene.applying(op),
              try validateRealityScene(reopened.document) == scene.nodes.count else { throw BoardFailure.conflict }
        print("SceneExchange OK revision \(ack.revision) entities \(scene.nodes.count)")
    }
}
