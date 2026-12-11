import Foundation

/// Local input feedback only. The owner still validates the projection, scope,
/// current permissions and native revision before dispatch.
public enum UnifiedTextEditInput {
    public static func accepts(_ text: String, operationID: UUID) -> Bool {
        text.utf8.count <= 65_536 && !text.utf8.contains(0) &&
            operationID != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0))
    }
}

public protocol UnifiedCatalogTextEdit: Sendable {
    associatedtype Snapshot: UnifiedCatalogSnapshot

    var operationID: UUID { get }
    var original: Snapshot { get }
    var blockID: String { get }
    var text: String { get }
}

public protocol UnifiedCatalogAcknowledgement: Sendable {
    associatedtype Reference: Sendable
    associatedtype Strength: RawRepresentable, Sendable where Strength.RawValue == String

    var operationID: UUID { get }
    var document: Reference { get }
    var strength: Strength { get }
    var nativeVersionID: String? { get }
    var observedEditorVersion: String? { get }
    var nativeResponse: Data { get }
}

public protocol UnifiedCatalogEditResult: Sendable {
    associatedtype Snapshot: UnifiedCatalogSnapshot
    associatedtype Acknowledgement: UnifiedCatalogAcknowledgement
        where Acknowledgement.Reference == Snapshot.Reference

    /// Historical acceptance can coexist with a later edit or unavailable readback.
    var acknowledgement: Acknowledgement { get }
    var currentSnapshot: Snapshot? { get }
}

/// Inject only for a caller allowed to request text edits. Keep the prepared
/// edit and its original operation ID if dispatch is uncertain.
public protocol UnifiedDocumentTextEditing: UnifiedDocumentReading {
    associatedtype TextEdit: UnifiedCatalogTextEdit where TextEdit.Snapshot == Snapshot
    associatedtype EditResult: UnifiedCatalogEditResult where EditResult.Snapshot == Snapshot

    func editorProjection(opaqueState: Data) throws -> Projection
    func prepareTextEdit(from projection: Projection, source: String, operationID: UUID) throws -> TextEdit
    func apply(_ edit: TextEdit) async throws -> EditResult

    /// Ask for the original receipt where supported. Never retries the write.
    func reconcileTextEdit(_ edit: TextEdit) async throws -> EditResult
}
