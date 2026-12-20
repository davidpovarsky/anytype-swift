import Foundation
import PaperKit
import AppKit
import iTorahBoardKit
import iTorahBoardApple

/// Synthetic browser fixture only. No endpoint selection, persistent credentials or logs of session data.
private struct Input: Decodable { let roomID: String; let boardID: String; let sessionToken: String }
private struct Snapshot: Decodable { let document: BoardDocument; let canEdit: Bool }
private struct Ack: Decodable { let revision: Int; let operationID: String }
private final class NoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping @Sendable (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}

@main
struct Live {
    @MainActor static func main() async {
        do {
            guard #available(macOS 27, *) else { throw BoardFailure.unsupported }
            try await run()
        } catch {
            print("Board loopback exchange failed")
            exit(1)
        }
    }

    @available(macOS 27, *)
    @MainActor static func run() async throws {
        _ = NSApplication.shared
        guard let line = readLine(), line.utf8.count < 2048 else { throw BoardFailure.invalidScope }
        let input = try JSONDecoder().decode(Input.self, from: Data(line.utf8))
        guard input.roomID.range(of: "^[A-Za-z0-9_-]{1,128}$", options: .regularExpression) != nil,
              UUID(uuidString: input.boardID) != nil else { throw BoardFailure.invalidScope }
        let url = URL(string: "http://127.0.0.1:54318/v2/rooms/\(input.roomID)/boards/\(input.boardID)")!
        let session = URLSession(configuration: .ephemeral, delegate: NoRedirect(), delegateQueue: nil)
        defer { session.invalidateAndCancel() }
        func send(_ operation: BoardOperation? = nil) async throws -> Data {
            var request = URLRequest(url: operation == nil ? url : url.appendingPathComponent("operations"))
            request.setValue("Bearer " + input.sessionToken, forHTTPHeaderField: "Authorization")
            request.setValue("http://127.0.0.1:4317", forHTTPHeaderField: "Origin")
            if let operation {
                request.httpMethod = "POST"
                request.httpBody = try JSONEncoder().encode(operation)
                request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            }
            let (data,response) = try await session.data(for: request)
            guard (response as? HTTPURLResponse)?.statusCode == 200 else { throw BoardFailure.conflict }
            return data
        }
        let original = try JSONDecoder().decode(Snapshot.self, from: try await send())
        let board = original.document
        guard original.canEdit, board.id == input.boardID, board.workspaceID == input.roomID,
              board.elements.count == 1, let rect = board.elements.first, rect.kind == "rectangle"
        else { throw BoardFailure.invalidScope }
        let editor = try BoardPaperSession(document: board, editable: true)
        var paper = editor.markup
        guard var moved = paper.subelements.first else { throw BoardFailure.unsupported }
        moved.frame.origin.x += 16
        paper.subelements.updateOrAppend(moved)
        editor.update(paper)
        let draft = try await editor.draft()
        guard let changed = draft.document.elements.first, changed.id == rect.id,
              abs(changed.x - rect.x - 0.01) < 0.0001 else { throw BoardFailure.malformed }
        let operation = BoardOperation(operationID: UUID().uuidString, boardID: board.id,
                                       expectedRevision: board.revision, upsert: [changed])
        let expected = try board.applying(operation, editableKinds: ["rectangle"])
        let ack = try JSONDecoder().decode(Ack.self, from: try await send(operation))
        let reopened = try JSONDecoder().decode(Snapshot.self, from: try await send())
        guard ack.revision == expected.revision, ack.operationID == operation.operationID,
              reopened.document == expected else { throw BoardFailure.conflict }
        print("PaperKit rectangle moved +16pt; revision \(ack.revision) verified")
    }
}
