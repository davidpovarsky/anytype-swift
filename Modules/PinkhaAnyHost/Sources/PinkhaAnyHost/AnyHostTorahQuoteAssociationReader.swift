import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Read-only access through the application's EXISTING native account/run
/// binding. It opens no engine, writer Store, journal or association index.
public struct AnyHostTorahQuoteAssociationReader: AnyTorahDocumentQuoteReading, Sendable {
    public let workspace: AnyTorahWorkspace
    private let client: AnyHTTPClient
    private let session: AnyApplicationSession
    private let binding: AnyNativeAccountRunBinding
    private let authorize: @Sendable () async throws -> Void

    public init(client: AnyHTTPClient, session: AnyApplicationSession,
                binding: AnyNativeAccountRunBinding,
                authorize: @escaping @Sendable () async throws -> Void) throws {
        guard client.hasManagedAuthorization,
              client.expectedAccountID.utf8.elementsEqual(session.workspace.accountID.utf8),
              binding.accountID.utf8.elementsEqual(session.workspace.accountID.utf8) else {
            throw AnyHostError.wrongWorkspace
        }
        self.workspace = session.workspace; self.client = client
        self.session = session; self.binding = binding; self.authorize = authorize
    }

    public func readQuoteAssociations(objectID: String) async throws -> AnyTorahDocumentQuoteObservation {
        _ = try AnyStructuralContract.id(objectID)
        let workspace = workspace, binding = binding, client = client, authorize = authorize
        return try await session.perform { lease in
            guard lease.workspace.accountID.utf8.elementsEqual(workspace.accountID.utf8),
                  lease.workspace.spaceID.utf8.elementsEqual(workspace.spaceID.utf8) else {
                throw AnyHostError.wrongWorkspace
            }
            let permission: @Sendable () async throws -> Void = {
                try await lease.validate(); try await authorize()
            }
            let base = ["v1", "pinkha", "bound", "spaces", workspace.spaceID, "managed-documents"]
            // The original bound classification derives from the stored native
            // root, including source-v1 signed bootstrap, and rechecks the
            // current reader before delivery. Errors never mean ordinary.
            let classification = try await client.requestManagedDocumentJSON(method: "GET",
                path: base + [objectID], binding: binding, authorize: permission)
            guard let fields = classification.object,
                  Set(fields.keys) == Set(["objectId", "spaceId", "managedPlaintext"]),
                  classification["objectId"]?.string?.utf8.elementsEqual(objectID.utf8) == true,
                  classification["spaceId"]?.string?.utf8.elementsEqual(workspace.spaceID.utf8) == true,
                  let managed = classification["managedPlaintext"]?.bool else {
                throw AnyTorahQuoteError.invalidNativeResponse
            }
            if !managed {
                try await client.requireNativeAccountRun(binding); try await permission()
                try Task.checkCancellation()
                return .canonicalOnly(native: classification)
            }
            let global = try await client.requestJSON(method: "GET", path: ["v1", "pinkha", "capabilities"],
                maximumResponseBytes: 65_536, authorize: permission)
            let bound = try await client.requestManagedDocumentJSON(method: "GET", path: base + ["capabilities"],
                binding: binding, authorize: permission)
            guard global["managedDocumentEditorMode"]?.integer == 1,
                  bound["contract"]?.string == "unified-documents-native-v1",
                  bound["managedDocumentEditorMode"]?.integer == 1 else {
                throw AnyTorahQuoteError.unavailable
            }
            let modeValue = try await client.requestManagedDocumentJSON(method: "GET",
                path: base + [objectID, "editor-mode"], binding: binding, authorize: permission)
            let mode = try AnyManagedDocumentEditorModeObservation.decode(modeValue,
                spaceID: workspace.spaceID, objectID: objectID)
            if mode.mode == .legacy {
                try await client.requireNativeAccountRun(binding); try await permission()
                try Task.checkCancellation()
                return .canonicalOnly(native: modeValue)
            }
            let structuralBase = ["v1", "pinkha", "bound", "spaces", workspace.spaceID,
                                  "objects", objectID, "structural"]
            let capabilities = try await client.requestStructuralJSON(method: "GET",
                path: structuralBase + ["capabilities"], binding: binding, authorize: permission)
            try AnyTorahQuoteServiceCapabilities.requireRead(capabilities)
            // Empty epoch requests verified read-only discovery in the native
            // quote service. It does not call original writer-only discovery.
            let response = try await client.requestStructuralJSON(method: "POST",
                path: structuralBase + ["torah-quote", "read"],
                body: .object(["Contract": .string(AnyTorahQuoteContract.contract),
                               "ObjectID": .string(objectID), "EpochCID": .string("")]),
                binding: binding, authorize: permission)
            let value = try AnyStructuralNativeEnvelope(response).requireResult()
            let joined = try AnyTorahQuoteRead(value, workspace: workspace, objectID: objectID)
            try await client.requireNativeAccountRun(binding); try await permission()
            try Task.checkCancellation()
            return .structural(try joined.snapshot(workspace: workspace, objectID: objectID))
        }
    }
}

/// Shares the original structural block/canonical/style parser. No anyenc,
/// original Group, source locator or Annotation Exchange parser is duplicated.
public struct AnyTorahQuoteRead: Sendable {
    public let native: AnyTorahQuoteNativeRead
    public let editor: AnyStructuralRead

    init(_ value: AnyJSON, workspace: AnyTorahWorkspace, objectID: String,
         expectedEpoch: String? = nil) throws {
        native = try .init(native: value)
        editor = try .init(native.editor, workspace: workspace, objectID: objectID,
                           expectedEpoch: expectedEpoch, admittedGrammar: .torahQuoteV1)
        for effect in native.effects {
            guard let outcome = try editor.outcome(effect.changeID),
                  try AnyStructuralContract.same(outcome, effect.currentOutcome.original) else {
                throw AnyTorahQuoteError.incompleteClosure
            }
            let block = editor.block(effect.finalBlockID)
            if effect.currentTargetState == .active {
                guard effect.currentOutcome.status == .appliedProvisionally,
                      let block,
                      block.birthCID.utf8.elementsEqual(effect.changeID.utf8),
                      block.originID.utf8.elementsEqual(effect.finalBlockID.utf8) else {
                    throw AnyTorahQuoteError.incompleteClosure
                }
            } else if block != nil {
                throw AnyTorahQuoteError.incompleteClosure
            }
            if effect.currentTargetState == .notApplied,
               effect.currentOutcome.status == .appliedProvisionally {
                throw AnyTorahQuoteError.incompleteClosure
            }
            if effect.currentTargetState == .inactive,
               effect.currentOutcome.status != .appliedProvisionally {
                throw AnyTorahQuoteError.incompleteClosure
            }
            // A later legitimate edit can change the quoted block's current
            // content. Never compare it with historical QuoteUTF8 as a CAS or
            // substitute current equality for the original signed receipt.
        }
    }

    func snapshot(workspace: AnyTorahWorkspace, objectID: String) throws -> AnyTorahDocumentQuoteSnapshot {
        try .init(workspace: workspace, objectID: objectID, native: native,
                  reachableBlockIDs: editor.blocks.map(\.id))
    }
}

enum AnyTorahQuoteServiceCapabilities {
    static func requireRead(_ value: AnyJSON) throws {
        guard value["contract"]?.string == AnyStructuralContract.transport,
              value["serviceContract"]?.string == AnyStructuralContract.service,
              value["torahQuoteContract"]?.string == AnyTorahQuoteContract.contract,
              value["torahQuoteGrammar"]?.string == AnyTorahQuoteContract.contract,
              value["torahQuoteServiceAvailable"]?.bool == true,
              value["torahQuoteRuntimeQualified"]?.bool != nil,
              value["torahQuoteActivated"]?.bool != nil else { throw AnyTorahQuoteError.unavailable }
    }

    static func requireMutation(_ value: AnyJSON) throws {
        try requireRead(value)
        guard value["runtimeQualified"]?.bool == true,
              value["keyboardActivated"]?.bool == true,
              value["torahQuoteRuntimeQualified"]?.bool == true,
              value["torahQuoteActivated"]?.bool == true else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
    }
}

public enum AnyTorahQuotePlacement: Sendable, Equatable {
    case beforeTarget(String)
    case afterLastVisible
}

/// Captured original read and visible destination selection. It requests a NEW
/// quote birth; no block ID, annotation UUID or canonical claim is fabricated.
public struct AnyTorahQuoteInsertionCapture: Sendable {
    public let operationID: String
    public let request: AnyJSON

    public init(read: AnyStructuralRead, objectID: String, selectedBlockID: String,
                selection: NSRange, placement: AnyTorahQuotePlacement,
                quoteUTF8: Data, direction: AnyWritingDirection, source: AnyTorahQuoteSourceCapture,
                operationID: String) throws {
        _ = try AnyStructuralContract.digest(operationID)
        guard let selected = read.block(selectedBlockID),
              read.original["ObjectID"]?.string?.utf8.elementsEqual(objectID.utf8) == true,
              source.knownEncoding != nil, !quoteUTF8.isEmpty,
              quoteUTF8.count <= AnyTorahQuoteContract.maximumQuoteBytes,
              !quoteUTF8.contains(0), let quote = String(data: quoteUTF8, encoding: .utf8),
              selection.location >= 0, selection.length >= 0,
              selection.location <= selected.displayText.utf16.count,
              selection.length <= selected.displayText.utf16.count - selection.location,
              Range(selection, in: selected.displayText) != nil,
              (try? AnyInlineMarkdown(literal: selected.displayText).sourceRange(for: selection)) != nil else {
            throw AnyTorahQuoteError.staleInput
        }
        // Use the ORIGINAL host escape function. Native checks its original
        // inline parser against exact visible bytes and no formatting marks.
        // Escaped storage bytes keep the original 64 KiB raw-text bound.
        let inline = Data(AnyInlineMarkdown.escapeLiteral(quote).utf8)
        guard inline.count <= 65_536 else { throw AnyTorahQuoteError.sourceLimit }
        let placementText: String, targetID: String
        switch placement {
        case .beforeTarget(let id):
            guard read.block(id) != nil else { throw AnyTorahQuoteError.staleInput }
            placementText = "before-target"; targetID = id
        case .afterLastVisible:
            guard !read.blocks.isEmpty else { throw AnyTorahQuoteError.staleInput }
            placementText = "after-last-visible"; targetID = ""
        }
        self.operationID = operationID
        request = .object([
            "Contract": .string(AnyTorahQuoteContract.contract), "ObjectID": .string(objectID),
            "EpochCID": .string(read.epochCID), "OperationID": .string(operationID),
            "ExpectedSeedActivationCID": .string(read.seedCID), "ExpectedSeedSHA256": .string(read.seedSHA256),
            "ExpectedProjectionSHA256": .string(read.projectionSHA256),
            "ExpectedNativeParents": .array(read.frontier.map(AnyJSON.string)),
            "Selection": .object(["BlockID": .string(selected.id), "StateWriter": .string(selected.stateWriter),
                "ContentSHA256": .string(selected.contentSHA256), "StartUTF16": .integer(Int64(selection.location)),
                "LengthUTF16": .integer(Int64(selection.length))]),
            "Placement": .string(placementText), "TargetBlockID": .string(targetID),
            "QuoteUTF8": .string(quoteUTF8.base64EncodedString()),
            "QuoteInlineUTF8": .string(inline.base64EncodedString()),
            "QuoteDirection": .string(direction.rawValue), "Source": source.nativeJSON
        ])
    }
}

/// Exact protected caller input. The original structural journal owns its
/// persistence and immutable operation identity, not this returned DATA value.
public struct AnyTorahQuoteRetainedInput: Sendable {
    public let operationID: String
    public let request: AnyJSON
    public let input: AnyJSON?
    public let state: String
    public let nativeObservations: [AnyJSON]
}

/// The original small record receipt survives independently of current fold
/// availability. Neither `historicalChangeID` nor `current` is a remote ACK.
public struct AnyTorahQuoteInsertionObservation: Sendable {
    public let operationID: String
    public let receipt: AnyJSON?
    public let historicalChangeID: String?
    public let currentState: String
    public let current: AnyJSON?
    public let nativeFailure: AnyJSON?
    public let original: AnyJSON
}
