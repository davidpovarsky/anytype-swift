import Foundation
import TorahInspectorCore

/// The original canonical relation remains source authority. Display/grouping never rewrites it.
public struct PinkhaCollectedSource: Codable, Sendable, Equatable, Identifiable {
    public let id: UUID
    public let association: TorahAssociationItem
    public let excerpt: TorahSourceTransfer?
    /// Original identity only; it never contains or authorizes retaining source text.
    public let sourceContext: TorahSourceReference?
    public var group: String
    public let collectedAt: Date

    public init(id: UUID = UUID(), association: TorahAssociationItem,
                excerpt: TorahSourceTransfer? = nil, permitsExcerptRetention: Bool = false,
                group: String = "", collectedAt: Date = Date(),
                sourceContext: TorahSourceReference? = nil) throws {
        guard association.kind == .ref, !association.providerID.isEmpty,
              !association.canonicalKey.isEmpty, !association.externalID.isEmpty else {
            throw PinkhaResearchError.invalidSource
        }
        if let excerpt {
            guard permitsExcerptRetention else { throw PinkhaResearchError.excerptRetentionNotAllowed }
            guard excerpt.providerID.utf8.elementsEqual(association.providerID.utf8),
                  excerpt.canonicalRef.utf8.elementsEqual(association.canonicalKey.utf8) else {
                throw PinkhaResearchError.invalidSource
            }
        }
        if let sourceContext, let excerptContext = excerpt?.sourceContext,
           sourceContext != excerptContext { throw PinkhaResearchError.invalidSource }
        let recorded = try TorahAssociationInspectorSelection.resolve(association)
        let context = sourceContext ?? excerpt?.sourceContext
            ?? recorded.expectedSource ?? recorded.sourceContext
        if let context {
            try context.validate()
            guard context.providerID.utf8.elementsEqual(association.providerID.utf8) else {
                throw PinkhaResearchError.invalidSource
            }
        }
        self.id = id
        self.association = association
        self.excerpt = excerpt
        self.sourceContext = context
        self.group = group
        self.collectedAt = collectedAt
    }

    /// Distinct excerpts or versions of one source remain distinct basket selections.
    public func representsSameCapture(as other: Self) -> Bool {
        func bytes(_ value: String?) -> Data? { value.map { Data($0.utf8) } }
        return bytes(association.providerID) == bytes(other.association.providerID)
            && bytes(association.canonicalKey) == bytes(other.association.canonicalKey)
            && bytes(excerpt?.versionTitle) == bytes(other.excerpt?.versionTitle)
            && bytes(excerpt?.text) == bytes(other.excerpt?.text)
            && bytes(excerpt?.license) == bytes(other.excerpt?.license)
            && bytes(excerpt?.sectionRef) == bytes(other.excerpt?.sectionRef)
            && recordedSourceContext == other.recordedSourceContext
    }

    private var recordedSourceContext: TorahSourceReference? {
        sourceContext ?? excerpt?.sourceContext
    }

    public func title(prefersHebrew: Bool) -> String {
        TorahAssociationDisplayFormatter.label(for: association,
            locale: Locale(identifier: prefersHebrew ? "he" : "en"))
    }

    public var selection: TorahInspectorSelection {
        get throws { try readingSelection() }
    }

    /// The original stored identity and actual provider read supply edition context.
    /// Display titles are never promoted to edition IDs or replacement source ranges.
    public func readingSelection(document: TorahTextDocument? = nil,
                                 preferredSegmentRef: String? = nil) throws -> TorahInspectorSelection {
        let stored = try TorahAssociationInspectorSelection.resolve(association)
        if let document {
            guard document.providerID.utf8.elementsEqual(association.providerID.utf8) else {
                throw PinkhaResearchError.invalidSource
            }
            if excerpt != nil, let captured = recordedSourceContext,
               document.resolvedSource != captured {
                throw PinkhaResearchError.invalidSource
            }
            if let preferredSegmentRef,
               !document.segments.contains(where: {
                   $0.canonicalRef.utf8.elementsEqual(preferredSegmentRef.utf8)
               }) {
                throw PinkhaResearchError.invalidSource
            }
        }
        let context = (excerpt != nil ? recordedSourceContext : nil) ?? document?.resolvedSource
            ?? recordedSourceContext ?? stored.expectedSource ?? stored.sourceContext
        if let context {
            try context.validate()
            guard context.providerID.utf8.elementsEqual(association.providerID.utf8) else {
                throw PinkhaResearchError.invalidSource
            }
        } else if excerpt != nil {
            // Older retained quotes remain visible, but their version title cannot
            // authorize a fresh read of that edition through the default provider.
            throw PinkhaResearchError.sourceEditionUnavailable
        }
        let reference = document?.canonicalRef
            ?? (context != nil ? excerpt?.canonicalRef ?? association.canonicalKey : nil) ?? stored.canonicalRef
        let segment = preferredSegmentRef ?? excerpt?.canonicalRef
            ?? (document == nil ? (context != nil ? association.canonicalKey : stored.preferredSegmentRef) : nil)
        return TorahInspectorSelection(providerID: association.providerID,
            canonicalRef: reference, preferredSegmentRef: segment,
            displayMetadata: stored.displayMetadata,
            expectedSource: context.flatMap {
                $0.canonicalRef.utf8.elementsEqual(reference.utf8) ? $0 : nil
            },
            sourceContext: context)
    }

    /// Quote insertion retains the same original transfer fields and real source
    /// context. An unqualified legacy title cannot authorize a replacement read.
    public func transferForInsertion() throws -> TorahSourceTransfer {
        guard let excerpt else { throw PinkhaResearchError.missingItem }
        let selection = try readingSelection()
        return TorahSourceTransfer(providerID: excerpt.providerID, canonicalRef: excerpt.canonicalRef,
            hebrewRef: excerpt.hebrewRef, sectionRef: excerpt.sectionRef, text: excerpt.text,
            versionTitle: excerpt.versionTitle, license: excerpt.license, direction: excerpt.direction,
            rawProviderPayload: excerpt.rawProviderPayload, retrievedAt: excerpt.retrievedAt,
            sourceContext: selection.sourceContext ?? selection.expectedSource)
    }

    /// A captured version is displayed from its actual licensed excerpt. Refetching the
    /// default provider version here would silently compare the wrong edition.
    public var capturedDocument: TorahTextDocument? {
        guard let excerpt else { return nil }
        return TorahTextDocument(providerID: excerpt.providerID, requestedRef: excerpt.canonicalRef,
            canonicalRef: excerpt.canonicalRef, hebrewRef: excerpt.hebrewRef,
            sectionRef: excerpt.sectionRef ?? excerpt.canonicalRef,
            segments: [.init(canonicalRef: excerpt.canonicalRef, hebrewRef: excerpt.hebrewRef,
                             text: excerpt.text, ordinal: 0)],
            version: .init(language: "", versionTitle: excerpt.versionTitle ?? "",
                           license: excerpt.license, direction: excerpt.direction),
            rawProviderPayload: excerpt.rawProviderPayload, resolvedSource: recordedSourceContext)
    }
}

public enum PinkhaQuestionKind: String, Codable, Sendable, CaseIterable {
    case question, proofToCheck, unfinishedAnswer, needsStudy
}

public enum PinkhaQuestionState: String, Codable, Sendable, CaseIterable {
    case open, resolved
}

/// Stored on its real native block. There are no persisted UTF-16 offsets.
public struct PinkhaOpenQuestion: Codable, Sendable, Equatable, Identifiable {
    public let id: UUID
    public let spaceID: String
    public let objectID: String
    public var blockID: String
    public let anchor: PinkhaSemanticTextAnchor?
    public var text: String
    public var kind: PinkhaQuestionKind
    public var state: PinkhaQuestionState
    public var resolution: String
    public let createdAt: Date
    public var updatedAt: Date

    public init(id: UUID = UUID(), spaceID: String, objectID: String, blockID: String,
                anchor: PinkhaSemanticTextAnchor? = nil, text: String,
                kind: PinkhaQuestionKind = .needsStudy, state: PinkhaQuestionState = .open,
                resolution: String = "", createdAt: Date = Date(), updatedAt: Date? = nil) throws {
        guard !spaceID.isEmpty, !objectID.isEmpty, !blockID.isEmpty,
              !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw PinkhaResearchError.invalidScope
        }
        guard anchor == nil || anchor!.belongsTo(spaceID: spaceID, objectID: objectID) else {
            throw PinkhaResearchError.invalidScope
        }
        self.id = id
        self.spaceID = spaceID
        self.objectID = objectID
        self.blockID = blockID
        self.anchor = anchor
        self.text = text
        self.kind = kind
        self.state = state
        self.resolution = resolution
        self.createdAt = createdAt
        self.updatedAt = updatedAt ?? createdAt
    }
}

/// A view over the same original objects, not a research document store.
public struct PinkhaResearchBoardProjection: Sendable {
    /// Topic choices are independent of text search, so searching a linked
    /// document's title does not discard the source that supplied its backlinks.
    public let topicSources: [PinkhaCollectedSource]
    public let sources: [PinkhaCollectedSource]
    public let questions: [PinkhaOpenQuestion]
    public let documents: [TorahRelatedDocument]
    public let coverage: TorahRelatedDocumentsCoverage?
    public let limitations: [TorahRelatedDocumentsLimitation]

    public init(spaceID: String, sources: [PinkhaCollectedSource],
                questions: [PinkhaOpenQuestion], related: TorahRelatedDocumentsSnapshot?,
                query: String = "", group: String = "", includesResolved: Bool = true) {
        self.init(spaceID: spaceID, sources: sources, questions: questions, related: related,
                  query: query, group: group, includesResolved: includesResolved, questionKind: nil)
    }

    /// Kind is a transient view filter. The original initializer retains its
    /// existing signature and defaults; stored question metadata is untouched.
    public init(spaceID: String, sources: [PinkhaCollectedSource],
                questions: [PinkhaOpenQuestion], related: TorahRelatedDocumentsSnapshot?,
                query: String = "", group: String = "", includesResolved: Bool = true,
                questionKind: PinkhaQuestionKind?) {
        let terms = query.split(whereSeparator: { $0.isWhitespace }).map(String.init)
        topicSources = Self.sources(inTopic: group, from: sources)
        // Keep the basket's original native order, including distinct captures.
        self.sources = topicSources.filter {
            // Empty searches retain native order without parsing display metadata.
            guard !terms.isEmpty else { return true }
            return Self.matches([$0.title(prefersHebrew: true), $0.title(prefersHebrew: false),
                                 $0.association.labelHe, $0.association.labelEn ?? "",
                                 $0.association.canonicalKey, $0.association.providerID,
                                 $0.excerpt?.versionTitle ?? "", $0.excerpt?.license ?? "",
                                 $0.group, $0.excerpt?.text ?? ""], terms: terms)
        }
        self.questions = questions.filter {
            $0.spaceID == spaceID && (includesResolved || $0.state == .open)
                && (questionKind == nil || $0.kind == questionKind)
                && Self.matches([$0.text, $0.resolution], terms: terms)
        }
        var seen = Set<String>()
        self.documents = (related?.documents ?? []).filter {
            $0.spaceID == spaceID && seen.insert($0.id).inserted
                && Self.matches([$0.title, $0.snippet ?? "", $0.sourceReference], terms: terms)
        }.sorted {
            let order = $0.title.compare($1.title, options: [.caseInsensitive, .diacriticInsensitive, .numeric])
            if order != .orderedSame { return order == .orderedAscending }
            return $0.id.utf8.lexicographicallyPrecedes($1.id.utf8)
        }
        // Filtering is a presentation operation; it never upgrades coverage.
        self.coverage = related?.coverage
        self.limitations = related?.limitations ?? []
    }

    public static func sources(inTopic group: String, from sources: [PinkhaCollectedSource]) -> [PinkhaCollectedSource] {
        sources.filter { group.isEmpty || $0.group == group }
    }

    public static func activeSource(preferredID: UUID?, inTopic group: String,
                                    from sources: [PinkhaCollectedSource]) -> PinkhaCollectedSource? {
        let choices = Self.sources(inTopic: group, from: sources)
        return choices.first { $0.id == preferredID } ?? choices.first
    }

    private static func matches(_ fields: [String], terms: [String]) -> Bool {
        terms.allSatisfy { term in
            fields.contains {
                $0.range(of: term, options: [.caseInsensitive, .diacriticInsensitive]) != nil
            }
        }
    }
}
