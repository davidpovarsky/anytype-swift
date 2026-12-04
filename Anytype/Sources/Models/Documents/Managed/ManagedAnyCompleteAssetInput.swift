#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import UnifiedDocumentsSDK

/// A UI restriction, never native permission. The ordinary Store independently
/// checks its original runtime, account, ACL, journal and per-operation gates.
public enum AnyManagedOriginalAssetPolicy: Sendable, Equatable {
    case readOnly, originalNativeCapabilities
}

public enum AnyManagedOriginalAssetRecovery: Sendable {
    case status, resumePreparation, commit
}

/// Appending bytes and adding a document reference have distinct native IDs and
/// observations. Only a separately verified reference operation can be onSaved.
public struct AnyManagedOriginalAssetEvent: Sendable {
    public let reference: UnifiedDocumentReference
    public let operationID: String
    public let append: AnyStructuralManagedAssetAppendObservation?
    public let referenceOperation: AnyStructuralManagedAssetReferenceObservation?
    public let storedUnreferenced: AnyStructuralManagedAssetRecord?
}

public struct AnyManagedCompleteAssetDraft: Sendable {
    public let base: AnyTorahQuoteRead
    public let request: AnyJSON
    public let revision: UInt64
    public let contentSize: Int64?
    public let contentSHA256: String?
}

struct ManagedAnyCompleteAssetCapture: Sendable {
    enum Input: Sendable {
        case append(AnyStructuralManagedAssetAppendCapture, AnyManagedAssetSource)
        case reference(AnyStructuralManagedAssetReferenceCapture)
    }
    let base: ManagedAnyCompleteReadObservation
    let revision: UInt64
    let input: Input
    var request: AnyJSON {
        switch input { case .append(let capture, _): return capture.request
        case .reference(let capture): return capture.request }
    }
    var operationID: String {
        switch input { case .append(let capture, _): return capture.operationID
        case .reference(let capture): return capture.operationID }
    }
    var publicDraft: AnyManagedCompleteAssetDraft {
        let source: AnyManagedAssetSource?
        if case .append(_, let selected) = input { source = selected } else { source = nil }
        return .init(base: base.read, request: request, revision: revision,
                     contentSize: source?.size, contentSHA256: source?.sha256)
    }
}

enum ManagedAnyCompleteAssetWriteObservation: Sendable {
    case append(AnyStructuralManagedAssetAppendObservation, AnyStructuralManagedAssetRetainedInput)
    case reference(AnyStructuralManagedAssetReferenceObservation,
                   AnyStructuralManagedAssetRetainedInput, ManagedAnyCompleteReadObservation?)
    var retained: AnyStructuralManagedAssetRetainedInput {
        switch self { case .append(_, let value), .reference(_, let value, _): return value }
    }
}

/// Exact comparison DATA only. The actual original owner/Store must supply all
/// observations and postflight before the UI can deliver an event or save.
enum ManagedAnyCompleteAssetEvidence {
    static func requireScope(_ record: AnyStructuralManagedAssetRecord,
                             reference: UnifiedDocumentReference) throws {
        guard ManagedAnyCompleteEvidence.exact(record.accountID, reference.scope.accountID),
              ManagedAnyCompleteEvidence.exact(record.spaceID, reference.scope.spaceID),
              ManagedAnyCompleteEvidence.exact(record.objectID, reference.nativeObjectID),
              ManagedAnyCompleteEvidence.exact(record.asset.objectID, reference.nativeObjectID) else {
            throw AnyManagedCompleteEditorFailure.wrongDocument
        }
    }

    static func requireRetained(_ retained: AnyStructuralManagedAssetRetainedInput,
                                request: AnyJSON) throws {
        guard request["OperationID"]?.string == retained.operationID,
              [AnyStructuralManagedAssetContract.append, AnyStructuralManagedAssetContract.reference]
                .contains(request["Contract"]?.string ?? ""),
              try ManagedAnyCompleteEvidence.same(retained.capture, request) else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
        if let proposal = retained.proposal {
            guard proposal["Contract"] == request["Contract"],
                  let echoed = proposal["Request"], try ManagedAnyCompleteEvidence.same(echoed, request),
                  proposal["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
                  proposal["CurrentWriterLeaseGranted"]?.bool == false,
                  let input = proposal["Input"], input["Contract"] == request["Contract"] else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
            let native = request["Contract"]?.string == AnyStructuralManagedAssetContract.append
                ? input : input["Input"]
            guard native?["Binding"]?["OperationID"]?.string == retained.operationID,
                  native?["EpochCID"] == request["EpochCID"],
                  native?["ExpectedProjectionSHA256"] == request["ExpectedProjectionSHA256"] else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
        }
    }

    static func storedAppend(_ observed: AnyStructuralManagedAssetAppendObservation,
                             retained: AnyStructuralManagedAssetRetainedInput, request: AnyJSON,
                             reference: UnifiedDocumentReference) throws -> AnyStructuralManagedAssetRecord? {
        try requireRetained(retained, request: request)
        guard observed.operationID == retained.operationID else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
        // A prepared candidate or a later unavailable observation is not a new
        // UI completion. The journal preserves any earlier positive native ACK.
        guard observed.nativeFailure == nil, observed.nativeRecordObserved,
              observed.assetContentReadbackVerified else { return nil }
        guard let witness = observed.record, let receipt = observed.receipt,
              receipt["Contract"]?.string == AnyStructuralManagedAssetContract.append,
              receipt["NativeRecordObserved"]?.bool == true,
              receipt["AssetContentReadbackVerified"]?.bool == true,
              receipt["EditorReferenceCreated"]?.bool == false,
              receipt["ProjectionQualified"]?.bool == false,
              receipt["GlobalConflictAcceptanceFinal"]?.bool == false,
              let record = receipt["Record"], let actualWitness = record["AssetRecord"],
              try ManagedAnyCompleteEvidence.same(actualWitness, witness.original),
              let input = retained.proposal?["Input"],
              let binding = record["Binding"], let expected = input["Binding"],
              try ManagedAnyCompleteEvidence.same(binding, expected),
              binding["OperationID"]?.string == retained.operationID,
              let upload = request["Upload"], witness.asset.size == upload["Size"]?.integer,
              witness.asset.sha256 == upload["SHA256"]?.string,
              upload["Name"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, witness.asset.name) }) == true,
              upload["Mime"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, witness.asset.mime) }) == true,
              retained.contentSize == witness.asset.size,
              retained.contentSHA256 == witness.asset.sha256 else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        try requireScope(witness, reference: reference)
        return witness
    }

    static func requireSaved(_ observed: AnyStructuralManagedAssetReferenceObservation,
                             retained: AnyStructuralManagedAssetRetainedInput,
                             current: ManagedAnyCompleteReadObservation,
                             capture: ManagedAnyCompleteAssetCapture,
                             reference: UnifiedDocumentReference,
                             selectedWriterPolicy: AnyManagedStructuralWriterPolicy? = nil) throws -> (String, AnyJSON, AnyTorahQuoteRead) {
        guard case .reference(let input) = capture.input,
              let before = capture.base.assetRead, let after = current.assetRead,
              current.reference == reference,
              (selectedWriterPolicy != nil || current.assetReferenceCapabilities?.mutationQualified == true),
              observed.phase == .verifiedProvisional, observed.nativeFailure == nil,
              observed.currentReadError == nil, observed.operationID == input.operationID,
              let nativeCurrent = observed.current, let receipt = observed.receipt,
              let proposal = retained.proposal else { throw AnyManagedCompleteEditorFailure.invalidSavedEvidence }
        try ManagedAnyCompleteSelectedWriterEvidence.requireRoute(
            observed: capture.base.selectedWriterPolicy, selected: selectedWriterPolicy)
        try ManagedAnyCompleteSelectedWriterEvidence.requireRoute(
            observed: current.selectedWriterPolicy, selected: selectedWriterPolicy)
        if let selectedWriterPolicy {
            try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(current,
                family: .assetReference, selected: selectedWriterPolicy)
        }
        try requireRetained(retained, request: input.request)
        try after.requireSameWindow(nativeCurrent); try after.requireSameWindow(current.read)
        guard receipt["Contract"]?.string == AnyStructuralManagedAssetContract.reference,
              let record = receipt["Record"], record["Contract"]?.string == AnyStructuralContract.service,
              record["NativeRecordObserved"]?.bool == true,
              let binding = record["Binding"], let originalBinding = proposal["Input"]?["Input"]?["Binding"],
              try ManagedAnyCompleteEvidence.same(binding, originalBinding),
              binding["OperationID"]?.string == input.operationID,
              binding["AccountID"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, reference.scope.accountID) }) == true,
              binding["SpaceID"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, reference.scope.spaceID) }) == true,
              binding["ObjectID"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, reference.nativeObjectID) }) == true,
              record["EpochCID"] == input.request["EpochCID"],
              record["SeedActivationCID"]?.string == after.window.editor.seedCID,
              record["SeedSHA256"]?.string == after.window.editor.seedSHA256,
              let changeID = record["ChangeID"]?.string, !changeID.isEmpty,
              observed.historicalChangeID == changeID,
              let outcome = try after.window.editor.outcome(changeID),
              outcome["Status"]?.string == "applied-provisionally",
              let actualOutcome = observed.outcome, try ManagedAnyCompleteEvidence.same(outcome, actualOutcome) else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        try requireReadback(input.operation, before: before, after: after,
            record: record, proposal: proposal, changeID: changeID, focusID: observed.focusID)
        return (changeID, receipt, current.read)
    }

    static func requireReadback(_ operation: AnyStructuralManagedAssetReferenceOperation,
                               before: AnyStructuralManagedAssetReferenceRead,
                               after: AnyStructuralManagedAssetReferenceRead,
                               record: AnyJSON, proposal: AnyJSON,
                               changeID: String, focusID: String?) throws {
        let old = before.window.editor, new = after.window.editor
        let oldIDs = old.blocks.map { Data($0.id.utf8) }, newIDs = new.blocks.map { Data($0.id.utf8) }
        let key: String
        switch operation.kind { case .insert: key = "Insert"; case .move: key = "Move"; case .remove: key = "Remove" }
        guard let payload = operation.original[key] else { throw AnyManagedCompleteEditorFailure.invalidSavedEvidence }
        let touched: String
        switch operation.kind {
        case .insert:
            guard let id = focusID, let block = new.block(id), old.block(id) == nil,
                  let ids = record["NativeRecordIDs"]?.array, ids.count == 2,
                  ids[1].string.map({ ManagedAnyCompleteEvidence.exact($0, id) }) == true,
                  proposal["FocusBirth"]?.integer == 0, proposal["FocusID"]?.string == "",
                  newIDs.count == oldIDs.count + 1, newIDs.filter({ $0 != Data(id.utf8) }) == oldIDs,
                  block.type == "managed_asset", ManagedAnyCompleteEvidence.exact(block.originID, id),
                  ManagedAnyCompleteEvidence.exact(block.birthCID, changeID),
                  ManagedAnyCompleteEvidence.exact(block.stateWriter, changeID),
                  let value = after.reference(for: id)?.reference,
                  let asset = payload["AssetRecord"], try ManagedAnyCompleteEvidence.same(value.assetRecord.original, asset),
                  value.presentation.rawValue == payload["Presentation"]?.string else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
            touched = id; try requirePlacement(block, payload: payload, read: new)
        case .move:
            guard let id = payload["BlockID"]?.string, let a = old.block(id), let b = new.block(id),
                  oldIDs.count == newIDs.count, Set(oldIDs) == Set(newIDs),
                  focusID.map({ ManagedAnyCompleteEvidence.exact($0, id) }) == true,
                  a.canonicalContent == b.canonicalContent,
                  ManagedAnyCompleteEvidence.exact(a.originID, b.originID),
                  ManagedAnyCompleteEvidence.exact(a.birthCID, b.birthCID),
                  ManagedAnyCompleteEvidence.exact(a.stateWriter, b.stateWriter),
                  let original = before.reference(for: id), let current = after.reference(for: id),
                  original.supported, current.supported,
                  try ManagedAnyCompleteEvidence.same(original.original, current.original) else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
            touched = id; try requirePlacement(b, payload: payload, read: new)
        case .remove:
            guard let id = payload["BlockID"]?.string, old.block(id) != nil, new.block(id) == nil,
                  before.reference(for: id)?.supported == true, focusID == nil,
                  newIDs == oldIDs.filter({ $0 != Data(id.utf8) }) else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
            touched = id
        }
        for a in old.blocks where !ManagedAnyCompleteEvidence.exact(a.id, touched) {
            guard let b = new.block(a.id), a.canonicalContent == b.canonicalContent,
                  ManagedAnyCompleteEvidence.exact(a.parentID, b.parentID), a.position == b.position,
                  ManagedAnyCompleteEvidence.exact(a.originID, b.originID),
                  ManagedAnyCompleteEvidence.exact(a.birthCID, b.birthCID),
                  ManagedAnyCompleteEvidence.exact(a.stateWriter, b.stateWriter),
                  let original = before.reference(for: a.id), let current = after.reference(for: a.id),
                  try ManagedAnyCompleteEvidence.same(original.original, current.original) else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
        }
    }

    private static func requirePlacement(_ block: AnyStructuralBlock, payload: AnyJSON,
                                         read: AnyStructuralRead) throws {
        guard let targetID = payload["TargetID"]?.string, let target = read.block(targetID),
              let raw = payload["Placement"]?.string, let placement = AnyStructuralRichPlacement(rawValue: raw) else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        let parent = (placement == .firstChild || placement == .lastChild) ? target.id : target.parentID
        let siblings = read.blocks.filter { ManagedAnyCompleteEvidence.exact($0.parentID, parent) }
        guard ManagedAnyCompleteEvidence.exact(block.parentID, parent),
              let index = siblings.firstIndex(where: { ManagedAnyCompleteEvidence.exact($0.id, block.id) }) else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        let matches: Bool
        switch placement {
        case .firstChild: matches = index == 0
        case .lastChild: matches = index == siblings.count - 1
        case .before: matches = siblings.indices.contains(index + 1) && ManagedAnyCompleteEvidence.exact(siblings[index + 1].id, target.id)
        case .after: matches = index > 0 && ManagedAnyCompleteEvidence.exact(siblings[index - 1].id, target.id)
        }
        guard matches else { throw AnyManagedCompleteEditorFailure.invalidSavedEvidence }
    }
}
#endif
