import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

/// A frozen, explicitly selected excerpt. This is never a whole-document upload API.
public struct PinkhaReferenceSelection: Hashable, Sendable {
    public let spaceID: String
    public let objectID: String
    public let blockID: String
    public let revision: String
    public let text: String

    public init(spaceID: String, objectID: String, blockID: String, revision: String, text: String) {
        self.spaceID = spaceID; self.objectID = objectID; self.blockID = blockID
        self.revision = revision; self.text = text
    }

    // Swift String equality normalizes canonically equivalent Unicode. Consent
    // and cached native offsets must instead bind to the exact selected bytes:
    // NFC and NFD can have different UTF-16 lengths and citation locations.
    public static func == (lhs: Self, rhs: Self) -> Bool {
        lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
            && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
            && lhs.blockID.utf8.elementsEqual(rhs.blockID.utf8)
            && lhs.revision.utf8.elementsEqual(rhs.revision.utf8)
            && lhs.text.utf8.elementsEqual(rhs.text.utf8)
    }

    public func hash(into hasher: inout Hasher) {
        hasher.combine(Data(spaceID.utf8))
        hasher.combine(Data(objectID.utf8))
        hasher.combine(Data(blockID.utf8))
        hasher.combine(Data(revision.utf8))
        hasher.combine(Data(text.utf8))
    }

    public func validate() throws {
        guard !spaceID.isEmpty, !objectID.isEmpty, !blockID.isEmpty, !revision.isEmpty,
              !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw PinkhaRecognitionError.invalidSelection
        }
        guard text.utf16.count <= 2_048 else { throw PinkhaRecognitionError.excerptTooLong }
    }
}

/// Bound to exactly the text and revision shown in the consent sheet. Never persist this value.
public struct PinkhaReferenceConsent: Sendable {
    fileprivate let selection: PinkhaReferenceSelection
    fileprivate let approvedAt: Date

    private init(selection: PinkhaReferenceSelection, approvedAt: Date) {
        self.selection = selection; self.approvedAt = approvedAt
    }

    /// Call exclusively from the user's explicit “Send this excerpt to Sefaria” action.
    public static func userApproved(_ selection: PinkhaReferenceSelection) -> Self {
        Self(selection: selection, approvedAt: Date())
    }
}

public struct PinkhaReferenceCandidate: Identifiable, Hashable, Sendable {
    public let id: String
    public let citation: String
    public let canonicalReference: String
    public let hebrewReference: String?
    public let utf16Range: NSRange
    public let isAmbiguous: Bool

    public init(citation: String, canonicalReference: String, hebrewReference: String?,
                utf16Range: NSRange, isAmbiguous: Bool) {
        self.citation = citation; self.canonicalReference = canonicalReference
        self.hebrewReference = hebrewReference; self.utf16Range = utf16Range
        self.isAmbiguous = isAmbiguous
        // UI identity must not merge byte-distinct provider references through
        // Swift String's canonical equality. The provider reference stays exact.
        self.id = "\(utf16Range.location):\(utf16Range.length):"
            + Data(canonicalReference.utf8).base64EncodedString()
    }
}

public enum PinkhaRecognitionError: Error, Equatable, Sendable {
    case consentRequired, invalidSelection, excerptTooLong, staleSelection
    case timedOut, requestInProgress, malformedResponse, serviceFailure, http(Int)
}

/// Discovery only. Canonical resolution and saving stay in the existing Torah editor session.
/// See https://developers.sefaria.org/docs/linker-api and /docs/async-task-api.
public actor PinkhaReferenceRecognitionService {
    private struct CacheEntry: Sendable {
        let candidates: [PinkhaReferenceCandidate]
        let expires: Date
    }
    private let transport: any TorahHTTPTransport
    private let requestTimeout: TimeInterval
    private let totalTimeout: Duration
    private let pollDelay: Duration
    private var cache: [PinkhaReferenceSelection: CacheEntry] = [:]
    private var inFlight = Set<PinkhaReferenceSelection>()

    public init(transport: any TorahHTTPTransport = URLSessionTorahTransport(timeout: 6),
                requestTimeout: TimeInterval = 6, totalTimeout: Duration = .seconds(20),
                pollDelay: Duration = .milliseconds(750)) {
        self.transport = transport
        self.requestTimeout = max(1, min(requestTimeout, 10))
        self.totalTimeout = max(.seconds(1), min(totalTimeout, .seconds(30)))
        self.pollDelay = max(.milliseconds(50), min(pollDelay, .seconds(2)))
    }

    public func recognize(_ selection: PinkhaReferenceSelection,
                          consent: PinkhaReferenceConsent? = nil) async throws -> [PinkhaReferenceCandidate] {
        try selection.validate()
        try Task.checkCancellation()
        let now = Date()
        guard let consent, consent.selection == selection,
              now.timeIntervalSince(consent.approvedAt) >= 0,
              now.timeIntervalSince(consent.approvedAt) <= 120 else {
            throw PinkhaRecognitionError.consentRequired
        }
        cache = cache.filter { $0.value.expires > now }
        if let cached = cache[selection] { return cached.candidates }
        guard inFlight.insert(selection).inserted else { throw PinkhaRecognitionError.requestInProgress }
        defer { inFlight.remove(selection) }

        let transport = self.transport
        let timeout = requestTimeout
        let deadline = totalTimeout
        let delay = pollDelay
        let result = try await withThrowingTaskGroup(of: [PinkhaReferenceCandidate].self) { group in
            group.addTask {
                try await Self.request(selection: selection, transport: transport,
                                       requestTimeout: timeout, pollDelay: delay)
            }
            group.addTask {
                try await Task.sleep(for: deadline)
                throw PinkhaRecognitionError.timedOut
            }
            defer { group.cancelAll() }
            guard let result = try await group.next() else { throw CancellationError() }
            return result
        }
        try Task.checkCancellation()
        if cache.count >= 24, let oldest = cache.min(by: { $0.value.expires < $1.value.expires })?.key {
            cache.removeValue(forKey: oldest)
        }
        cache[selection] = CacheEntry(candidates: result, expires: Date().addingTimeInterval(300))
        return result
    }

    public func clearEphemeralCache() { cache.removeAll() }

    private static func request(selection: PinkhaReferenceSelection, transport: any TorahHTTPTransport,
                                requestTimeout: TimeInterval, pollDelay: Duration) async throws -> [PinkhaReferenceCandidate] {
        let hebrew = selection.text.unicodeScalars.filter { (0x0590...0x05FF).contains($0.value) }.count
        let latin = selection.text.unicodeScalars.filter { (0x0041...0x007A).contains($0.value) }.count
        // Fixed HTTPS origin; no caller-supplied redirect/URL or document title/context is sent.
        var request = URLRequest(url: URL(string: "https://www.sefaria.org/api/find-refs?with_text=0&debug=0")!)
        request.httpMethod = "POST"
        request.timeoutInterval = requestTimeout
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("application/json", forHTTPHeaderField: "Accept")
        request.httpBody = try JSONSerialization.data(withJSONObject: [
            "text": ["title": "", "body": selection.text], "lang": hebrew >= latin ? "he" : "en"
        ])
        try Task.checkCancellation()
        let (data, response) = try await transport.data(for: request)
        try Task.checkCancellation()
        guard response.statusCode == 202 || response.statusCode == 200 else {
            throw PinkhaRecognitionError.http(response.statusCode)
        }
        let initial = try object(data)
        if response.statusCode == 200, initial["body"] != nil {
            return try decode(initial, selectedText: selection.text)
        }
        guard let taskID = initial["task_id"] as? String, !taskID.isEmpty,
              taskID.count <= 128,
              taskID.unicodeScalars.allSatisfy({ CharacterSet.alphanumerics.contains($0) || $0 == "-" || $0 == "_" }) else {
            throw PinkhaRecognitionError.malformedResponse
        }
        let pollURL = try SefariaClient().makeURL(pathSegments: ["api", "async", taskID])
        // The POST is never retried: a timeout may have queued a real remote task.
        for _ in 0..<24 {
            try await Task.sleep(for: pollDelay)
            try Task.checkCancellation()
            var poll = URLRequest(url: pollURL)
            poll.httpMethod = "GET"; poll.timeoutInterval = requestTimeout
            poll.setValue("application/json", forHTTPHeaderField: "Accept")
            let (body, status) = try await transport.data(for: poll)
            try Task.checkCancellation()
            guard status.statusCode == 200 || status.statusCode == 202 else {
                throw PinkhaRecognitionError.http(status.statusCode)
            }
            let envelope = try object(body)
            if let returnedTask = envelope["task_id"] as? String, returnedTask != taskID {
                throw PinkhaRecognitionError.malformedResponse
            }
            let state = envelope["state"] as? String
            if state == "FAILURE" || envelope["error"] != nil { throw PinkhaRecognitionError.serviceFailure }
            if state == "SUCCESS", envelope["ready"] as? Bool == true,
               let result = envelope["result"] as? [String: Any] {
                return try decode(result, selectedText: selection.text)
            }
            if envelope["ready"] as? Bool == true { throw PinkhaRecognitionError.malformedResponse }
            guard ["PENDING", "RECEIVED", "STARTED", "RETRY"].contains(state ?? "") else {
                throw PinkhaRecognitionError.malformedResponse
            }
        }
        throw PinkhaRecognitionError.timedOut
    }

    private static func object(_ data: Data) throws -> [String: Any] {
        guard data.count <= 1_048_576,
              let value = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            throw PinkhaRecognitionError.malformedResponse
        }
        return value
    }

    static func decode(_ result: [String: Any], selectedText: String) throws -> [PinkhaReferenceCandidate] {
        guard let body = result["body"] as? [String: Any],
              let matches = body["results"] as? [[String: Any]], matches.count <= 256 else {
            throw PinkhaRecognitionError.malformedResponse
        }
        // Keep the original Foundation keys until they are keyed by bytes:
        // a Swift String-keyed bridge can collapse distinct provider metadata.
        var hebrewReferences: [Data: String] = [:]
        if let refData = body["refData"] as? NSDictionary {
            for (key, value) in refData {
                guard let reference = key as? String,
                      let metadata = value as? [String: Any],
                      let hebrew = metadata["heRef"] as? String else { continue }
                hebrewReferences[Data(reference.utf8)] = hebrew
            }
        }
        var candidates: [PinkhaReferenceCandidate] = []
        var seen = Set<String>()
        for match in matches {
            guard match["linkFailed"] as? Bool != true else { continue }
            guard let start = match["startChar"] as? Int, let end = match["endChar"] as? Int,
                  let citation = match["text"] as? String, !citation.isEmpty,
                  let refs = match["refs"] as? [String], refs.count <= 32,
                  let range = exactRange(text: selectedText, citation: citation, start: start, end: end) else {
                throw PinkhaRecognitionError.malformedResponse
            }
            var referenceBytes = Set<Data>()
            let uniqueRefs = refs.filter {
                !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                    && referenceBytes.insert(Data($0.utf8)).inserted
            }.sorted(by: referencePrecedes)
            for ref in uniqueRefs {
                let candidate = PinkhaReferenceCandidate(citation: citation, canonicalReference: ref,
                    hebrewReference: hebrewReferences[Data(ref.utf8)],
                    utf16Range: range, isAmbiguous: uniqueRefs.count > 1)
                if seen.insert(candidate.id).inserted { candidates.append(candidate) }
            }
        }
        return candidates.sorted {
            if $0.utf16Range.location != $1.utf16Range.location { return $0.utf16Range.location < $1.utf16Range.location }
            return referencePrecedes($0.canonicalReference, $1.canonicalReference)
        }
    }

    /// Preserve the existing display order, with a byte-exact tie break for
    /// canonically equal provider references so response order cannot pick one.
    private static func referencePrecedes(_ lhs: String, _ rhs: String) -> Bool {
        if lhs == rhs { return lhs.utf8.lexicographicallyPrecedes(rhs.utf8) }
        return lhs < rhs
    }

    /// Server offsets originate in Python Unicode; verify the exact returned citation.
    /// UTF-16 fallback supports older Linker payloads, never guessing via substring search.
    static func exactRange(text: String, citation: String, start: Int, end: Int) -> NSRange? {
        guard start >= 0, end >= start else { return nil }
        let scalars = text.unicodeScalars
        if end <= scalars.count {
            let lower = scalars.index(scalars.startIndex, offsetBy: start)
            let upper = scalars.index(scalars.startIndex, offsetBy: end)
            if String(scalars[lower..<upper]).utf8.elementsEqual(citation.utf8),
               let lowerIndex = lower.samePosition(in: text), let upperIndex = upper.samePosition(in: text) {
                return NSRange(lowerIndex..<upperIndex, in: text)
            }
        }
        guard end <= text.utf16.count else { return nil }
        let range = NSRange(location: start, length: end - start)
        guard let swiftRange = Range(range, in: text), text[swiftRange].utf8.elementsEqual(citation.utf8) else { return nil }
        return range
    }
}
