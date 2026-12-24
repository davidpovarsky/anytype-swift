import Foundation

/// The content of a sample channel, independent of the engine that stores it. Heart and Any
/// write the same file, so an example is written once.
public struct PinkhaSampleChannel: Codable, Sendable, Equatable {
    public struct Source: Codable, Sendable, Equatable {
        public let key: String
        public let ref: String
        public let label: String
    }

    public enum Kind: String, Codable, Sendable { case page, chiddush, article, research }
    public enum Style: String, Codable, Sendable { case paragraph, heading, quote, bullet, checkbox }

    /// Links and notes name the words they sit on. Offsets would break on every edit of the text.
    public struct Link: Codable, Sendable, Equatable {
        public let text: String
        public let document: String
    }

    public struct Note: Codable, Sendable, Equatable {
        public let on: String
        public let body: String
    }

    public struct Question: Codable, Sendable, Equatable {
        public let text: String
        public let kind: PinkhaQuestionKind
        public let state: PinkhaQuestionState
        public let resolution: String
    }

    public struct Block: Codable, Sendable, Equatable {
        public let style: Style
        public let text: String
        public let source: String?
        public let links: [Link]?
        public let notes: [Note]?
        public let question: Question?
    }

    public struct BoardSource: Codable, Sendable, Equatable {
        public let source: String
        public let group: String
    }

    public struct Document: Codable, Sendable, Equatable {
        public let key: String
        public let kind: Kind
        public let title: String
        public let sources: [String]
        public let board: [BoardSource]
        public let blocks: [Block]
    }

    public enum Failure: Error, Equatable {
        case unsupportedVersion(Int)
        case duplicateKey(String)
        case unknownKey(String)
        case emptyText(document: String)
        case unclearPhrase(document: String, phrase: String)
        case overlappingPhrases(document: String, phrase: String)
    }

    public let version: Int
    public let title: String
    public let sources: [Source]
    public let documents: [Document]

    public static func decode(_ data: Data) throws -> Self {
        let value = try JSONDecoder().decode(Self.self, from: data)
        try value.validate()
        return value
    }

    public func source(_ key: String) throws -> Source {
        guard let source = sources.first(where: { $0.key == key }) else { throw Failure.unknownKey(key) }
        return source
    }

    /// Runs before anything is written, so a mistake in the text never leaves half a channel behind.
    public func validate() throws {
        guard version == 1 else { throw Failure.unsupportedVersion(version) }
        for keys in [sources.map(\.key), documents.map(\.key)] {
            var seen = Set<String>()
            for key in keys where !seen.insert(key).inserted { throw Failure.duplicateKey(key) }
        }
        let known = Set(documents.map(\.key))
        for document in documents {
            for key in document.sources + document.board.map(\.source) + document.blocks.compactMap(\.source) {
                _ = try source(key)
            }
            for block in document.blocks {
                guard !block.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                    throw Failure.emptyText(document: document.key)
                }
                for link in block.links ?? [] where !known.contains(link.document) {
                    throw Failure.unknownKey(link.document)
                }
                _ = try block.phrases(in: document.key)
            }
        }
    }
}

public extension PinkhaSampleChannel.Block {
    enum Target: Equatable, Sendable {
        case document(String)
        case note(index: Int)
    }

    struct Phrase: Equatable, Sendable {
        public let range: NSRange
        public let target: Target
    }

    /// UTF-16 ranges in text order. A phrase that is missing, repeated or shared is an error.
    func phrases(in document: String) throws -> [Phrase] {
        let whole = text as NSString
        let wanted = (links ?? []).map { ($0.text, Target.document($0.document)) }
            + (notes ?? []).enumerated().map { ($1.on, Target.note(index: $0)) }
        let phrases = try wanted.map { phrase, target -> Phrase in
            let first = whole.range(of: phrase, options: .literal)
            guard first.location != NSNotFound,
                  whole.range(of: phrase, options: [.literal, .backwards]) == first else {
                throw PinkhaSampleChannel.Failure.unclearPhrase(document: document, phrase: phrase)
            }
            return Phrase(range: first, target: target)
        }.sorted { $0.range.location < $1.range.location }
        for (left, right) in zip(phrases, phrases.dropFirst()) where NSMaxRange(left.range) > right.range.location {
            throw PinkhaSampleChannel.Failure.overlappingPhrases(
                document: document, phrase: whole.substring(with: right.range))
        }
        return phrases
    }
}
