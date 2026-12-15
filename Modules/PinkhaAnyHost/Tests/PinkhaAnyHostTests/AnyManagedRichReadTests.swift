import Foundation
import XCTest
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
@testable import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

/// Original owner/client/decoder tests with controlled HTTP responses. These
/// exercise the public read entry; they do not claim native storage acceptance.
@MainActor
final class AnyManagedRichReadTests: XCTestCase {
    private func withFixture(_ body: (RichReadContext) async throws -> Void) async throws {
        let context = try await RichReadContext.make()
        do {
            try await body(context)
            await context.close()
        } catch {
            await context.close()
            throw error
        }
    }

    func testReadUsesOriginalOwnerWithoutWriteQualificationAndRetainsWholeWindow() async throws {
        try await withFixture { context in
            let before = context.http.snapshot()
            let read = try await context.service.readStructuralRichDocument(
                objectID: context.http.objectID, epochCID: context.http.epoch, authorize: {})
            XCTAssertTrue(context.service.documents.owner === context.owner)
            XCTAssertEqual(context.service.scope.generation, context.owner.generation)
            XCTAssertTrue(try AnyStructuralContract.same(read.original, context.http.original))
            XCTAssertFalse(read.styles[0].supported)
            XCTAssertFalse(read.window.editor.blocks[0].canonicalContent.isEmpty)
            XCTAssertTrue(read.window.editor.blocks[1].rawText.utf8.elementsEqual("כותרת **raw** 🌱".utf8))
            let after = context.http.snapshot()
            XCTAssertEqual(after.classifications - before.classifications, 2)
            XCTAssertEqual(after.reads.count, 1)
            XCTAssertTrue(try AnyStructuralContract.same(XCTUnwrap(after.reads.first), .object([
                "Contract": .string(AnyStructuralRichReadContract.contract),
                "ObjectID": .string(context.http.objectID), "EpochCID": .string(context.http.epoch)])))
            XCTAssertTrue(after.structuralRoutes.allSatisfy { ["capabilities", "complete-rich/read"].contains($0) })
            XCTAssertFalse(FileManager.default.fileExists(
                atPath: context.parent.appendingPathComponent("AnyStructuralEditingV1").path))
            for flag in RichReadHTTPFixture.writeFlags {
                XCTAssertEqual(context.http.capabilities[flag], .bool(false))
            }
        }
    }

    func testOmittedEpochReadsExistingWindowAndNeverActivatesEpoch() async throws {
        try await withFixture { context in
            let read = try await context.service.readStructuralRichDocument(
                objectID: context.http.objectID, authorize: {})
            XCTAssertEqual(read.window.editor.epochCID, context.http.epoch)
            XCTAssertEqual(context.http.snapshot().reads.first?["EpochCID"], .string(""))
            XCTAssertTrue(context.http.snapshot().structuralRoutes.allSatisfy {
                ["capabilities", "complete-rich/read"].contains($0)
            })
        }
    }

    func testUnavailableReadServiceIsRejectedBeforeReadEvenWithoutWriteAuthority() async throws {
        try await withFixture { context in
            context.http.configure(readAvailable: false)
            do {
                _ = try await context.service.readStructuralRichDocument(objectID: context.http.objectID, authorize: {})
                XCTFail("An unavailable read service reached the POST")
            } catch { XCTAssertEqual(error as? AnyStructuralEditorError, .unavailable) }
            XCTAssertTrue(context.http.snapshot().reads.isEmpty)
        }
    }

    func testExpectedEpochAndOriginalDecoderRejectMismatchedWindow() async throws {
        try await withFixture { context in
            do {
                _ = try await context.service.readStructuralRichDocument(
                    objectID: context.http.objectID, epochCID: "different-epoch", authorize: {})
                XCTFail("A different epoch was delivered")
            } catch {}
            XCTAssertEqual(context.http.snapshot().reads.count, 1)
        }
    }

    func testCurrentManagedReadPermissionIsRecheckedAfterResponse() async throws {
        try await withFixture { context in
            context.http.configure(revokeAfterRead: true)
            do {
                _ = try await context.service.readStructuralRichDocument(objectID: context.http.objectID, authorize: {})
                XCTFail("A window was delivered after managed read permission changed")
            } catch {
                XCTAssertEqual(error as? AnyNativeCreationError, .createdObjectIncomplete(context.http.objectID))
            }
            XCTAssertEqual(context.http.snapshot().reads.count, 1)
            XCTAssertEqual(context.http.snapshot().classifications, 2)
        }
    }

    func testCallerAuthorizationAfterReadStillPreventsDelivery() async throws {
        try await withFixture { context in
            let http = context.http
            do {
                _ = try await context.service.readStructuralRichDocument(objectID: http.objectID, authorize: {
                    if !http.snapshot().reads.isEmpty { throw RichReadDenied.caller }
                })
                XCTFail("Caller revocation after the response was ignored")
            } catch { XCTAssertEqual(error as? RichReadDenied, .caller) }
            XCTAssertEqual(http.snapshot().reads.count, 1)
        }
    }

    func testDifferentNativeRunAndRevokedOriginalOwnerCannotRead() async throws {
        try await withFixture { context in
            context.http.configure(wrongRun: true)
            do {
                _ = try await context.service.readStructuralRichDocument(objectID: context.http.objectID, authorize: {})
                XCTFail("A different native run reached the read")
            } catch {}
            XCTAssertTrue(context.http.snapshot().reads.isEmpty)
            context.http.configure(wrongRun: false)
            await context.owner.revokeAndDrain()
            do {
                _ = try await context.service.readStructuralRichDocument(objectID: context.http.objectID, authorize: {})
                XCTFail("A retired application owner was replaced or reused")
            } catch { XCTAssertEqual(error as? AnyHostError, .sessionClosed) }
            XCTAssertTrue(context.http.snapshot().reads.isEmpty)
        }
    }

    func testInvalidObjectOrEpochIsRejectedBeforeAnyHTTP() async throws {
        try await withFixture { context in
            let before = context.http.snapshot()
            for (object, epoch) in [("", context.http.epoch), (context.http.objectID, ""),
                                    (context.http.objectID, "\0"), (String(repeating: "a", count: 1025), context.http.epoch)] {
                do {
                    _ = try await context.service.readStructuralRichDocument(
                        objectID: object, epochCID: epoch, authorize: {})
                    XCTFail("An invalid scope component reached HTTP")
                } catch {}
            }
            let after = context.http.snapshot()
            XCTAssertEqual(after.classifications, before.classifications)
            XCTAssertEqual(after.structuralRoutes, before.structuralRoutes)
            XCTAssertTrue(after.reads.isEmpty)
        }
    }
}

private enum RichReadDenied: Error, Equatable { case caller }

@MainActor
private final class RichReadContext {
    let http: RichReadHTTPFixture
    let session: URLSession
    let parent: URL
    let owner: AnyApplicationSession
    let service: AnyManagedWorkspaceService

    private init(http: RichReadHTTPFixture, session: URLSession, parent: URL,
                 owner: AnyApplicationSession, service: AnyManagedWorkspaceService) {
        self.http = http; self.session = session; self.parent = parent
        self.owner = owner; self.service = service
    }

    static func make() async throws -> RichReadContext {
        let url = try XCTUnwrap(Bundle.module.url(forResource: "native-rich-read", withExtension: "json"))
        let http = try RichReadHTTPFixture(original: JSONDecoder().decode(AnyJSON.self, from: Data(contentsOf: url)))
        let (client, session) = try http.client()
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent("managed-rich-read-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false,
                                                attributes: [.posixPermissions: 0o700])
        let workspace = try AnyTorahWorkspace(accountID: RichReadHTTPFixture.account, spaceID: http.spaceID)
        let owner: AnyApplicationSession
        do { owner = try await AnyApplicationSession.connect(client: client, workspace: workspace) }
        catch {
            session.invalidateAndCancel(); RichReadProtocol.remove(http.port)
            try? FileManager.default.removeItem(at: parent); throw error
        }
        do {
            // Original attach dependencies are retained, but never invoked to create.
            let journal = try AnyProtectedCreationJournal.openForTesting(workspace: workspace, parent: parent)
            let objects = try AnyNativeObjectCreator(client: client, workspace: workspace, journal: journal)
            let blocks = try AnyNativeBlockCreator(client: client, workspace: workspace, journal: journal, allowedTypeIDs: ["page"])
            let service = try await AnyManagedWorkspaceService.attach(client: client, session: owner,
                journal: journal, objects: objects, blocks: blocks, expectedNetworkID: "network")
            return RichReadContext(http: http, session: session, parent: parent, owner: owner, service: service)
        } catch {
            await owner.revokeAndDrain()
            session.invalidateAndCancel(); RichReadProtocol.remove(http.port)
            try? FileManager.default.removeItem(at: parent); throw error
        }
    }

    func close() async {
        await owner.revokeAndDrain()
        session.invalidateAndCancel(); RichReadProtocol.remove(http.port)
        try? FileManager.default.removeItem(at: parent)
    }
}

private final class RichReadHTTPFixture: @unchecked Sendable {
    static let account = "managed-rich-read-account"
    static let run = String(repeating: "f", count: 64)
    static let writeFlags = ["runtimeQualified", "keyboardActivated", "torahQuoteRuntimeQualified",
                             "torahQuoteActivated", "completeRichRuntimeQualified", "completeRichActivated"]
    let original: AnyJSON
    let objectID: String, spaceID: String, epoch: String
    let port = RichReadProtocol.nextPort()
    private let lock = NSLock()
    private var readAvailable = true, managedRead = true, revokeAfterRead = false, wrongRun = false
    private var reads: [AnyJSON] = [], classifications = 0, structuralRoutes: [String] = []
    init(original: AnyJSON) throws {
        self.original = original
        let editor = try XCTUnwrap(original["Window"]?["Editor"])
        objectID = try editor.requireString("ObjectID"); spaceID = try editor.requireString("SpaceID")
        epoch = try editor.requireString("EpochCID")
    }
    var capabilities: [String: AnyJSON] {
        var fields: [String: AnyJSON] = [
            "contract": .string(AnyStructuralContract.transport), "serviceContract": .string(AnyStructuralContract.service),
            "torahQuoteContract": .string(AnyTorahQuoteContract.contract), "torahQuoteGrammar": .string(AnyTorahQuoteContract.contract),
            "torahQuoteServiceAvailable": .bool(true),
            "completeRichReadContract": .string(AnyStructuralRichReadContract.contract),
            "completeRichStyleContract": .string(AnyStructuralRichReadContract.styleContract),
            "completeRichReadServiceAvailable": .bool(true)
        ]
        for flag in Self.writeFlags { fields[flag] = .bool(false) }
        return fields
    }
    func configure(readAvailable: Bool? = nil, revokeAfterRead: Bool? = nil, wrongRun: Bool? = nil) {
        lock.lock(); defer { lock.unlock() }
        if let readAvailable { self.readAvailable = readAvailable }
        if let revokeAfterRead { self.revokeAfterRead = revokeAfterRead }
        if let wrongRun { self.wrongRun = wrongRun }
    }
    func snapshot() -> (reads: [AnyJSON], classifications: Int, structuralRoutes: [String]) {
        lock.lock(); defer { lock.unlock() }; return (reads, classifications, structuralRoutes)
    }
    func client() throws -> (AnyHTTPClient, URLSession) {
        RichReadProtocol.install(self)
        let configuration = URLSessionConfiguration.ephemeral; configuration.protocolClasses = [RichReadProtocol.self]
        let session = URLSession(configuration: configuration)
        let validated = try AnyHTTPClient(baseURL: URL(string: "http://127.0.0.1:\(port)")!,
            expectedAccountID: Self.account, authorization: .init(token: String(repeating: "c", count: 64)))
        return (AnyHTTPClient(testing: validated, session: session), session)
    }
    func respond(_ request: URLRequest) throws -> (Data, [String: String]) {
        lock.lock(); defer { lock.unlock() }
        let path = request.url!.path
        let root = "/v1/pinkha/bound/spaces/\(spaceID)/objects/\(objectID)/structural/"
        var headers = ["Content-Type": "application/json", "X-Any-Binding-Contract": AnyNativeAccountRunBinding.contract,
            "X-Any-Bound-Account-Id": Self.account, "X-Any-Bound-Run-Id": wrongRun ? String(repeating: "0", count: 64) : Self.run]
        let value: AnyJSON
        switch path {
        case "/v1/auth":
            value = .object(["authorized": .bool(true), "accountId": .string(Self.account)])
        case "/v1/health":
            value = .object(["status": .string("ok"), "account": .string(Self.account), "startedAt": .string("existing-rich-read-run")])
        case "/v1/pinkha/capabilities":
            value = .object(["managedPlaintextDocuments": .integer(1), "managedDocumentBoundHTTP": .integer(1),
                "managedDocumentWorkspace": .integer(1), "managedDocumentCreation": .integer(2),
                "managedDocumentCreationResume": .integer(1), "managedDocumentLogicalIdentity": .integer(1),
                "currentWriterObjectCreate": .integer(1), "currentWriterBlockCreate": .integer(1)])
        case "/v1/auth/engine-binding":
            value = .object(["contract": .string(AnyNativeAccountRunBinding.contract), "accountId": .string(Self.account),
                "networkId": .string("network"), "runId": .string(wrongRun ? String(repeating: "0", count: 64) : Self.run)])
        default:
            guard request.value(forHTTPHeaderField: "X-Any-Expected-Account-Id") == Self.account,
                  request.value(forHTTPHeaderField: "X-Any-Expected-Run-Id") == Self.run else { throw AnyEngineError.accountChanged }
            if path == "/v1/pinkha/bound/spaces/\(spaceID)/managed-documents/\(objectID)", request.httpMethod == "GET" {
                classifications += 1
                value = .object(["objectId": .string(objectID), "spaceId": .string(spaceID), "managedPlaintext": .bool(managedRead)])
            } else if path == root + "capabilities", request.httpMethod == "GET" {
                structuralRoutes.append("capabilities")
                var fields = capabilities; fields["completeRichReadServiceAvailable"] = .bool(readAvailable)
                value = .object(fields)
            } else if path == root + "complete-rich/read", request.httpMethod == "POST" {
                let body: Data
                if let direct = request.httpBody { body = direct }
                else if let stream = request.httpBodyStream {
                    stream.open(); defer { stream.close() }
                    var data = Data(), buffer = [UInt8](repeating: 0, count: 4096)
                    while true {
                        let count = stream.read(&buffer, maxLength: buffer.count)
                        guard count >= 0 else { throw AnyEngineError.writeUncertain }
                        if count == 0 { break }
                        data.append(contentsOf: buffer.prefix(count))
                        guard data.count <= 1 << 20 else { throw AnyEngineError.readLimit }
                    }
                    body = data
                } else { throw AnyEngineError.invalidOperation("missing read request") }
                reads.append(try JSONDecoder().decode(AnyJSON.self, from: body))
                structuralRoutes.append("complete-rich/read")
                if revokeAfterRead { managedRead = false }
                value = .object(["contract": .string(AnyStructuralContract.transport), "result": original, "error": .null])
            } else {
                throw AnyEngineError.invalidOperation("unexpected controlled rich-read route: " + path)
            }
        }
        let data = try JSONEncoder().encode(value); headers["Content-Length"] = String(data.count)
        return (data, headers)
    }
}

private final class RichReadProtocol: URLProtocol, @unchecked Sendable {
    private final class Registry: @unchecked Sendable {
        let lock = NSLock(); var port = 41_000; var fixtures: [Int: RichReadHTTPFixture] = [:]
    }
    private static let registry = Registry()
    static func nextPort() -> Int { registry.lock.lock(); defer { registry.lock.unlock() }; registry.port += 1; return registry.port }
    static func install(_ fixture: RichReadHTTPFixture) { registry.lock.lock(); defer { registry.lock.unlock() }; registry.fixtures[fixture.port] = fixture }
    static func remove(_ port: Int) { registry.lock.lock(); defer { registry.lock.unlock() }; registry.fixtures[port] = nil }
    private static func fixture(_ port: Int) -> RichReadHTTPFixture? { registry.lock.lock(); defer { registry.lock.unlock() }; return registry.fixtures[port] }
    override class func canInit(with request: URLRequest) -> Bool {
        guard let port = request.url?.port else { return false }; return fixture(port) != nil
    }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func startLoading() {
        do {
            guard let url = request.url, let port = url.port, let fixture = Self.fixture(port) else { throw URLError(.badURL) }
            let (data, headers) = try fixture.respond(request)
            let response = HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: headers)!
            client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
            client?.urlProtocol(self, didLoad: data); client?.urlProtocolDidFinishLoading(self)
        } catch { client?.urlProtocol(self, didFailWithError: error) }
    }
    override func stopLoading() {}
}
