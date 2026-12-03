import Foundation
import PinkhaKit
import PinkhaAnyEngine

/// Optional original-owner read seam. Implementations must return a complete
/// current document closure or throw. A missing route/capability, unreadable
/// epoch, partial history or unsupported carrier is never an empty success.
public protocol AnyTorahDocumentQuoteReading: Sendable {
    var workspace: AnyTorahWorkspace { get }
    func readQuoteAssociations(objectID: String) async throws -> AnyTorahDocumentQuoteObservation
}

/// These values retain observation DATA, not authority. The concrete Host
/// reader obtains them through the existing captured native owner and original
/// structural decoder. Constructing a value cannot authorize an append.
public enum AnyTorahDocumentQuoteObservation: Sendable {
    /// Only a successful original class/mode observation may select this case.
    /// `native` retains that observation; it is not a new canonical revision.
    case canonicalOnly(native: AnyJSON)
    case structural(AnyTorahDocumentQuoteSnapshot)
}

public struct AnyTorahDocumentQuoteSnapshot: Sendable {
    public let workspace: AnyTorahWorkspace
    public let objectID: String
    public let native: AnyTorahQuoteNativeRead
    public let reachableBlockIDs: [String]

    public init(workspace: AnyTorahWorkspace, objectID: String,
                native: AnyTorahQuoteNativeRead, reachableBlockIDs: [String]) throws {
        guard native.editor["SpaceID"]?.string?.utf8.elementsEqual(workspace.spaceID.utf8) == true,
              native.editor["ObjectID"]?.string?.utf8.elementsEqual(objectID.utf8) == true,
              !objectID.isEmpty, reachableBlockIDs.count <= 2048,
              reachableBlockIDs.allSatisfy({ !$0.isEmpty && $0.utf8.count <= 1024 && !$0.utf8.contains(0) }),
              Set(reachableBlockIDs.map { Data($0.utf8) }).count == reachableBlockIDs.count else {
            throw AnyTorahQuoteError.wrongScope
        }
        self.workspace = workspace; self.objectID = objectID
        self.native = native; self.reachableBlockIDs = reachableBlockIDs
    }

    public func contains(blockID: String) -> Bool {
        reachableBlockIDs.contains { $0.utf8.elementsEqual(blockID.utf8) }
    }
}

public enum AnyTorahQuoteSourceDisplay: Sendable {
    /// Decoded only by the ORIGINAL Pinkha source-quote codec. The captured
    /// bytes and native proof remain on the enclosing tagged entry.
    case pinkha(TorahSourceQuotePayload)
    /// No provider parser or alias/corpus authority is invented. All original
    /// source/envelope bytes remain available in the enclosing native effect.
    case unsupported
}

public struct AnyTorahStructuralQuoteAssociation: Sendable {
    public let effect: AnyTorahQuoteEffect
    public let display: AnyTorahQuoteSourceDisplay

    init(effect: AnyTorahQuoteEffect) {
        self.effect = effect
        if effect.source.knownEncoding == .pinkhaSourceQuotePayload,
           let payload = try? TorahAssociationPayloadCodec().decodeSourceQuote(effect.source.originalCarrier),
           payload.providerID.utf8.elementsEqual(effect.source.providerID.utf8) {
            display = .pinkha(payload)
        } else {
            display = .unsupported
        }
    }

    /// Current provisional reachability only. The signed historical operation
    /// remains present when a later fold makes its target inactive/conflicted.
    public var isCurrentlyReachable: Bool {
        effect.currentOutcome.status == .appliedProvisionally && effect.currentTargetState == .active
    }
}

public enum AnyTorahAssociationListingEntry: Sendable {
    case canonicalBundleV1(TorahStoredAssociationRecord)
    case documentStructuralQuoteV1(AnyTorahStructuralQuoteAssociation)
}

/// The two original observations have DIFFERENT authority/frontier domains.
/// Complete quote capture is bracketed by equal original object-readiness
/// stamps; this is a bounded combined listing, not a cross-tree transaction.
/// Canonical export/import never receives a compound as an untagged record.
public struct AnyTorahAssociationListing: Sendable {
    public let workspace: AnyTorahWorkspace
    public let objectID: String
    public let entries: [AnyTorahAssociationListingEntry]
    public let canonicalConflicts: [AnyTorahAssociationConflict]
    public let canonicalProjection: AnyTorahProjection
    public let canonicalReadinessGeneration: String?
    public let compoundObservation: AnyTorahDocumentQuoteObservation

    init(workspace: AnyTorahWorkspace, objectID: String,
         records: [TorahStoredAssociationRecord], conflicts: [AnyTorahAssociationConflict],
         canonicalProjection: AnyTorahProjection, canonicalReadinessGeneration: String?,
         compoundObservation: AnyTorahDocumentQuoteObservation) {
        self.workspace = workspace; self.objectID = objectID
        self.canonicalProjection = canonicalProjection
        self.canonicalReadinessGeneration = canonicalReadinessGeneration
        self.canonicalConflicts = conflicts; self.compoundObservation = compoundObservation
        var entries = records.map(AnyTorahAssociationListingEntry.canonicalBundleV1)
        if case .structural(let document) = compoundObservation {
            entries += document.native.effects.map {
                .documentStructuralQuoteV1(.init(effect: $0))
            }
        }
        self.entries = entries
    }

    /// Explicit compatibility boundary. It cannot filter out an unknown,
    /// historical, losing or currently inactive compound and imply a complete
    /// canonical-only document. Consumers of compounds use `entries` instead.
    public func canonicalRecordsForLegacyConsumer() throws -> [TorahStoredAssociationRecord] {
        guard canonicalConflicts.isEmpty else {
            throw TorahAssociationRepositoryError.writeConflict("Canonical source identities conflict")
        }
        var records: [TorahStoredAssociationRecord] = []
        for entry in entries {
            switch entry {
            case .canonicalBundleV1(let record): records.append(record)
            case .documentStructuralQuoteV1: throw AnyTorahQuoteError.unsupportedSourceProjection
            }
        }
        return records
    }
}

/// A complete recapture caused by the ORIGINAL target+bundle subscription.
/// `generation` is the caller's stream lifetime; `initial` refers to the first
/// SSE snapshot. Neither is a canonical revision, native frontier or ACK. The
/// recapture can be newer than its trigger and may coalesce native changes.
public struct AnyTorahAssociationListingObservation: Sendable {
    public let generation: UUID
    public let initial: Bool
    public let listing: AnyTorahAssociationListing

    init(generation: UUID, initial: Bool, listing: AnyTorahAssociationListing) {
        self.generation = generation; self.initial = initial; self.listing = listing
    }
}
