import Foundation

/// Transient form state, never a native save receipt or a document store.
/// The caller acknowledges a submission only after its original native operation succeeds.
public struct PinkhaFootnoteDraft: Sendable {
    public struct Submission: Sendable {
        fileprivate let id: UUID
        fileprivate let body: String?
    }

    public var text: String
    public var isSubmitting: Bool { activeID != nil }
    private var activeID: UUID?
    private var lastSubmittedBody: String?

    public init(text: String = "") { self.text = text }

    /// Called synchronously by Save, before the async native operation is scheduled.
    public mutating func beginSave() -> Submission? {
        guard activeID == nil else { return nil }
        lastSubmittedBody = text
        return begin(body: text)
    }

    /// A readback confirms the earlier submission, not text typed while it was pending.
    /// If this form never submitted that write, no draft text can be cleared.
    public mutating func beginConfirmation() -> Submission? {
        guard activeID == nil else { return nil }
        return begin(body: lastSubmittedBody)
    }

    /// Returns false for a late or duplicate response from an older operation.
    @discardableResult
    public mutating func finish(_ submission: Submission, acknowledged: Bool) -> Bool {
        guard activeID == submission.id else { return false }
        activeID = nil
        if acknowledged {
            if let body = submission.body, text.utf8.elementsEqual(body.utf8) { text = "" }
            lastSubmittedBody = nil
        }
        return true
    }

    private mutating func begin(body: String?) -> Submission {
        let submission = Submission(id: UUID(), body: body)
        activeID = submission.id
        return submission
    }
}
