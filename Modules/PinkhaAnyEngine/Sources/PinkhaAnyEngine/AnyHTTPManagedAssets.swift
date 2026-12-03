import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
#if canImport(Darwin)
import Darwin
#elseif canImport(Glibc)
import Glibc
#endif

public struct AnyManagedAssetReference: Sendable, Codable, Equatable {
    public let fileID: String
    public let objectID: String
    public let name: String
    public let mime: String
    public let size: Int64
    public let sha256: String

    enum CodingKeys: String, CodingKey {
        case fileID = "fileId", objectID = "objectId"
        case name, mime, size, sha256
    }

    public init(fileID: String, objectID: String, name: String, mime: String,
                size: Int64, sha256: String) throws {
        self.fileID = fileID
        self.objectID = objectID
        self.name = name
        self.mime = mime
        self.size = size
        self.sha256 = sha256
        try validate(objectID: objectID)
    }

    func validate(objectID expectedID: String) throws {
        let path = ["v1", "pinkha", "bound", "spaces", "scope", "managed-documents",
                    objectID, "assets", fileID, "content"]
        guard AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: path),
              Self.isDigest(sha256), objectID.utf8.elementsEqual(expectedID.utf8),
              (0...Int64(AnyManagedAssetSource.maximumBytes)).contains(size),
              Self.validName(name), Self.validMIME(mime) else {
            throw AnyEngineError.malformedResponse("managed asset identity")
        }
    }

    static func isDigest(_ value: String) -> Bool {
        value.utf8.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }

    static func validName(_ value: String) -> Bool {
        !value.isEmpty && value != "." && value != ".." && value.utf8.count <= 255 &&
            !value.contains("/") && !value.contains("\\") &&
            value.unicodeScalars.allSatisfy { !CharacterSet.controlCharacters.contains($0) }
    }

    static func validMIME(_ value: String) -> Bool {
        value == value.lowercased() && (1...255).contains(value.utf8.count) &&
            AnyNativeFileUploadSpecification.validResolvedMIME(value)
    }
}

public struct AnyManagedAssetPage: Sendable, Decodable {
    public let assets: [AnyManagedAssetReference]
    public let nextAfterID: String?

    enum CodingKeys: String, CodingKey {
        case assets, nextAfterID = "nextAfterId"
    }
}

/// A complete, bounded file selection held in memory for this one dispatch.
/// The filename and URL never enter the account journal or the request path.
public struct AnyManagedAssetSource: Sendable {
    public static let maximumBytes = 4 * 1024 * 1024
    public let size: Int64
    public let sha256: String
    let bytes: Data

    /// Copy the already-owned selection for protected, durable intent retention.
    /// This never reopens its original URL. Data value semantics preserve the
    /// immutable selection if a caller changes its returned copy.
    public func copyContents() -> Data { bytes }

    public static func read(fileURL: URL) async throws -> Self {
        try Task.checkCancellation()
        guard fileURL.isFileURL else { throw AnyEngineError.invalidOperation("managed asset source") }
        let descriptor = open(fileURL.path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK)
        guard descriptor >= 0 else { throw AnyEngineError.invalidOperation("managed asset source") }
        let handle = FileHandle(fileDescriptor: descriptor, closeOnDealloc: true)
        defer { try? handle.close() }
        var attributes = stat()
        guard fstat(descriptor, &attributes) == 0,
              attributes.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG),
              (0...Int64(Self.maximumBytes)).contains(Int64(attributes.st_size)) else {
            throw AnyEngineError.readLimit
        }
        var bytes = Data()
        while let chunk = try handle.read(upToCount: min(16 * 1024, maximumBytes + 1 - bytes.count)),
              !chunk.isEmpty {
            try Task.checkCancellation()
            guard chunk.count <= maximumBytes - bytes.count else { throw AnyEngineError.readLimit }
            bytes.append(chunk)
        }
        guard Int64(bytes.count) == attributes.st_size else {
            throw AnyEngineError.invalidOperation("managed asset source changed")
        }
        return .init(size: Int64(bytes.count), sha256: AnyContentDigest.sha256(bytes), bytes: bytes)
    }
}

private struct ManagedAssetMetadata: Encodable {
    let mutationId: String
    let name: String
    let mime: String
    let size: Int64
    let sha256: String
    let ifVersion: String
    let ifStartedAt: String
    let consent: Bool
    let reconcileOnly: Bool
}

extension AnyHTTPClient {
    public func listManagedAssets(spaceID: String, objectID: String, after: String?,
        binding: AnyNativeAccountRunBinding,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyManagedAssetPage {
        if let after, !AnyManagedAssetReference.isDigest(after) {
            throw AnyEngineError.invalidOperation("managed asset cursor")
        }
        let path = Self.managedAssetPath(spaceID: spaceID, objectID: objectID)
        let data = try await managedAssetRequest(method: "GET", path: path, binding: binding,
            query: after.map { ["afterId": $0] } ?? [:], authorize: authorize).0
        let page = try JSONDecoder().decode(AnyManagedAssetPage.self, from: data)
        guard page.assets.count <= 40 else { throw AnyEngineError.readLimit }
        var last = after ?? ""
        for asset in page.assets {
            try asset.validate(objectID: objectID)
            guard asset.fileID > last else { throw AnyEngineError.malformedResponse("managed asset ordering") }
            last = asset.fileID
        }
        guard page.nextAfterID == nil || (page.assets.count == 40 && page.nextAfterID == last) else {
            throw AnyEngineError.malformedResponse("managed asset cursor")
        }
        return page
    }

    public func attachManagedAsset(spaceID: String, objectID: String, ifVersion: String, ifStartedAt: String,
        mutationID: UUID, source: AnyManagedAssetSource, name: String, mime: String,
        consent: Bool, reconcileOnly: Bool, binding: AnyNativeAccountRunBinding,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyManagedAssetReference {
        guard consent, Self.validManagedAssetUpload(name: name, mime: mime, ifVersion: ifVersion),
              (1...128).contains(ifStartedAt.utf8.count),
              mutationID.uuidString != "00000000-0000-0000-0000-000000000000" else {
            throw AnyEngineError.invalidOperation("managed asset selection")
        }
        let metadata = ManagedAssetMetadata(mutationId: mutationID.uuidString.lowercased(),
            name: name, mime: mime, size: source.size, sha256: source.sha256,
            ifVersion: ifVersion, ifStartedAt: ifStartedAt, consent: consent, reconcileOnly: reconcileOnly)
        let path = Self.managedAssetPath(spaceID: spaceID, objectID: objectID)
        let header = try JSONEncoder().encode(metadata).base64EncodedString()
        guard header.utf8.count <= 4096 else { throw AnyEngineError.readLimit }
        let data = try await managedAssetRequest(method: "POST", path: path, binding: binding,
            source: source.bytes, metadata: header, authorize: authorize).0
        let asset = try JSONDecoder().decode(AnyManagedAssetReference.self, from: data)
        try asset.validate(objectID: objectID)
        let identity = ["pinkha-managed-asset-v1", binding.accountID, spaceID, objectID, metadata.mutationId]
            .joined(separator: "\u{0}")
        guard asset.fileID == AnyContentDigest.sha256(Data(identity.utf8)),
              asset.name.utf8.elementsEqual(name.utf8), asset.mime == mime,
              asset.size == source.size, asset.sha256 == source.sha256 else {
            throw AnyEngineError.writeUncertain
        }
        return asset
    }

    public func readManagedAsset(spaceID: String, asset: AnyManagedAssetReference,
        binding: AnyNativeAccountRunBinding, authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> Data {
        try asset.validate(objectID: asset.objectID)
        let path = Self.managedAssetPath(spaceID: spaceID, objectID: asset.objectID) + [asset.fileID, "content"]
        let (bytes, response) = try await managedAssetRequest(method: "GET", path: path, binding: binding,
            accept: asset.mime, authorize: authorize)
        guard Int64(bytes.count) == asset.size, response.value(forHTTPHeaderField: "Content-Type") == asset.mime,
              response.value(forHTTPHeaderField: "X-Pinkha-Asset-SHA256") == asset.sha256,
              AnyContentDigest.sha256(bytes) == asset.sha256 else {
            throw AnyEngineError.malformedResponse("managed asset readback")
        }
        return bytes
    }

    public static func validManagedAssetUpload(name: String, mime: String, ifVersion: String) -> Bool {
        AnyManagedAssetReference.validName(name) && AnyManagedAssetReference.validMIME(mime) &&
            (1...1024).contains(ifVersion.utf8.count) && ifVersion.utf8.allSatisfy { (0x21...0x7e).contains($0) }
    }

    private static func managedAssetPath(spaceID: String, objectID: String) -> [String] {
        ["v1", "pinkha", "bound", "spaces", spaceID, "managed-documents", objectID, "assets"]
    }

    private func managedAssetRequest(method: String, path: [String], binding: AnyNativeAccountRunBinding,
        query: [String: String] = [:], source: Data? = nil, metadata: String? = nil,
        accept: String = "application/json", authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> (Data, HTTPURLResponse) {
        guard hasManagedAuthorization, AnyNativeAccountRunBinding.isManagedDocumentRoute(method: method, path: path),
              binding.accountID.utf8.elementsEqual(expectedAccountID.utf8) else {
            throw AnyEngineError.invalidOperation("managed asset route or authorization")
        }
        var request = try makeRequest(method: method, path: path, body: nil, query: query)
        binding.apply(to: &request)
        request.setValue(accept, forHTTPHeaderField: "Accept")
        request.setValue("identity", forHTTPHeaderField: "Accept-Encoding")
        if let source {
            request.httpBody = source
            request.setValue("application/octet-stream", forHTTPHeaderField: "Content-Type")
            request.setValue(String(source.count), forHTTPHeaderField: "Content-Length")
            request.setValue(metadata, forHTTPHeaderField: "X-Pinkha-Managed-Asset")
        }
        try await requireNativeAccountRun(binding)
        try await authorize()
        try Task.checkCancellation()
        let limit = path.last == "content" ? AnyManagedAssetSource.maximumBytes : 64 * 1024
        let transport = ManagedAssetResponse(maximumBytes: limit)
        let bytes: Data
        let response: URLResponse
        do {
            (bytes, response) = try await transport.read(request)
        } catch {
            if method == "POST" { throw AnyEngineError.writeUncertain }
            throw error
        }
        guard let http = response as? HTTPURLResponse, http.url == request.url,
              http.value(forHTTPHeaderField: "Content-Encoding").map({ $0 == "identity" }) ?? true else {
            throw AnyEngineError.malformedResponse("managed asset HTTP response")
        }
        if http.statusCode != 200 {
            _ = try Self.decodeResponse(status: http.statusCode, data: bytes)
            throw AnyEngineError.malformedResponse("managed asset HTTP status")
        }
        try binding.requireResponse(http)
        if method == "GET" {
            try await requireNativeAccountRun(binding)
            try await authorize()
            try Task.checkCancellation()
        }
        return (bytes, http)
    }
}

/// The delegate has a serial callback queue. The lock only coordinates the
/// task's installation and cancellation with its async owner.
private final class ManagedAssetResponse: NSObject, URLSessionDataDelegate, @unchecked Sendable {
    private let maximumBytes: Int
    private var bytes = Data()
    private let lock = NSLock()
    private var task: URLSessionDataTask?
    private var canceled = false

    init(maximumBytes: Int) {
        self.maximumBytes = maximumBytes
    }

    func read(_ request: URLRequest) async throws -> (Data, URLResponse) {
        let config = URLSessionConfiguration.ephemeral
        config.httpShouldSetCookies = false
        config.urlCache = nil
        config.requestCachePolicy = .reloadIgnoringLocalCacheData
        let session = URLSession(configuration: config, delegate: self, delegateQueue: nil)
        defer { session.finishTasksAndInvalidate() }
        return try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { continuation in
                // Use delegate-driven collection, since completion-handler data
                // tasks suppress the data callbacks.
                lock.withLock {
                    self.continuation = continuation
                    let task = session.dataTask(with: request)
                    self.task = task
                    if canceled { task.cancel() }
                    task.resume()
                }
            }
        } onCancel: {
            self.lock.withLock {
                self.canceled = true
                self.task?.cancel()
            }
        }
    }

    private var continuation: CheckedContinuation<(Data, URLResponse), any Error>?
    private var exceeded = false

    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection
        response: HTTPURLResponse, newRequest request: URLRequest,
        completionHandler: @escaping @Sendable (URLRequest?) -> Void
    ) {
        completionHandler(nil)
    }

    func urlSession(_ session: URLSession, dataTask: URLSessionDataTask, didReceive data: Data) {
        guard data.count <= maximumBytes - bytes.count else {
            exceeded = true
            dataTask.cancel()
            return
        }
        bytes.append(data)
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: (any Error)?) {
        let continu = lock.withLock {
            let value = continuation
            continuation = nil
            self.task = nil
            return value
        }
        if exceeded { continu?.resume(throwing: AnyEngineError.readLimit) }
        else if let error { continu?.resume(throwing: error) }
        else if let response = task.response { continu?.resume(returning: (bytes, response)) }
        else { continu?.resume(throwing: AnyEngineError.malformedResponse("managed asset response")) }
    }
}
