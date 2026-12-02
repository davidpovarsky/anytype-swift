#if canImport(SwiftUI)
import Foundation
import Loc
import PinkhaKit
import SwiftUI
import TorahInspectorCore
import TorahInspectorUI

/// A view-level join of the original editor and Inspector contexts. It grants
/// nothing: the canonical Hanlin host must still execute through its original
/// tool registry, consent and native revision checks.
@MainActor
public struct TorahEditorAIContext {
    public let inspector: TorahInspectorAIContext
    public let spaceID: String
    public let objectID: String
    public let documentRevision: String
    public let associationContext: TorahAssociationContext
    /// Existing native UI actions, not durable tool receipts.
    public let originalActions: TorahInspectorHostActions
    private let validateOriginalHost: () throws -> Void

    fileprivate init(inspector: TorahInspectorAIContext, session: TorahEditorSession,
                     documentRevision: String, validateOriginalHost: @escaping () throws -> Void) {
        self.inspector = inspector
        spaceID = session.spaceId
        objectID = session.objectId
        self.documentRevision = documentRevision
        associationContext = session.associationContext
        originalActions = session.hostActions
        self.validateOriginalHost = validateOriginalHost
    }

    public func validate() throws {
        try inspector.validate()
        try validateOriginalHost()
        try inspector.validate()
    }
}

/// Injects a canonical chat factory into the original TorahEditorSession's
/// Inspector. No Anytype engine, Hanlin presentation, document or history is made.
/// Keep this owner alongside the existing editor for one captured native revision.
@MainActor
public final class TorahEditorAIHost {
    public typealias ValidateOriginalHost = @MainActor (_ originalRevision: String) throws -> Void
    private weak var session: TorahEditorSession?
    private let revision: String
    private let validateHost: ValidateOriginalHost
    private let retired: (UUID) -> Void
    private var contexts: [UUID: TorahEditorAIContext] = [:]
    private var retiredContexts = Set<UUID>()
    private var isRetired = false

    /// documentRevision is the ORIGINAL native editor's captured version, never
    /// an arbitrary UUID or a freshly-read CAS substituted for an old intention.
    /// validateHost checks current account, Space, native session, scene and this
    /// revision through the host's existing authority. Missing authority refuses.
    public init(session: TorahEditorSession, documentRevision: String,
                validateHost: @escaping ValidateOriginalHost,
                onContextRetired: @escaping (UUID) -> Void) {
        self.session = session
        revision = documentRevision
        self.validateHost = validateHost
        retired = onContextRetired
    }

    public func capability<Content: View>(id: String,
        @ViewBuilder canonicalContent: @escaping (TorahEditorAIContext) -> Content
    ) -> TorahInspectorAICapability {
        TorahInspectorAICapability(id: id,
            onContextRetired: { [weak self] id in self?.retire(id) }
        ) { [weak self] inspector in
            if let self, let context = try? self.context(for: inspector) {
                canonicalContent(context)
            } else {
                ContentUnavailableView(Loc.Pinkha.Torah.Error.staleDocument,
                                       systemImage: "doc.badge.ellipsis")
            }
        }
    }

    /// The application calls this before account/Space/editor retirement. The
    /// original chat owner cancels synchronously in retired and owns async drain.
    public func invalidate() {
        guard !isRetired else { return }
        isRetired = true
        let ids = Array(contexts.keys)
        contexts.removeAll()
        for id in ids { retired(id) }
    }

    private func retire(_ id: UUID) {
        retiredContexts.insert(id)
        guard contexts.removeValue(forKey: id) != nil else { return }
        retired(id)
    }

    /// Allows an original native owner to prepare its canonical presentation
    /// lazily at the actual AI mount, then join the SAME Kit context. A failed
    /// capture remains retired; recomposition cannot refresh its old intention.
    public func context(for inspector: TorahInspectorAIContext) throws -> TorahEditorAIContext {
        do {
            try inspector.validate()
            guard !isRetired, !retiredContexts.contains(inspector.id),
                  !revision.isEmpty, let session, let selection = session.selection else {
                throw TorahEditorSession.SessionError.staleDocument
            }
            let space = session.spaceId
            let object = session.objectId
            let association = session.associationContext
            let presentation = session.presentationHost
            let revision = self.revision
            let validateCaptured: (Bool) throws -> Void = { [weak self, weak session] requiresRegistered in
                guard let self, !self.isRetired, !self.retiredContexts.contains(inspector.id),
                      let session, self.session === session,
                      !requiresRegistered || self.contexts[inspector.id] != nil,
                      Self.exact(session.spaceId, space), Self.exact(session.objectId, object),
                      session.associationContext == association,
                      Self.exact(session.associationContext.id, association.id),
                      session.presentationHost == presentation,
                      let current = session.selection, Self.sameSelection(current, selection) else {
                    throw TorahEditorSession.SessionError.staleDocument
                }
                try inspector.validate()
            }
            try validateHost(revision)
            // A host callback may synchronously retire or replace its editor.
            // It cannot make a previously captured intention current again.
            try validateCaptured(false)
            if let existing = contexts[inspector.id] {
                try existing.validate()
                return existing // Recomposition cannot silently recapture a new revision.
            }
            let context = TorahEditorAIContext(inspector: inspector, session: session,
                documentRevision: revision) { [weak self] in
                    try validateCaptured(true)
                    guard let self else { throw TorahEditorSession.SessionError.staleDocument }
                    try self.validateHost(revision)
                    try validateCaptured(true)
                }
            // Retirement callbacks may also reenter this owner, so validate
            // again before publishing the new context.
            let prior = Array(contexts.keys)
            for id in prior { retire(id) }
            try validateCaptured(false)
            contexts[inspector.id] = context
            try context.validate()
            return context
        } catch {
            retire(inspector.id)
            throw error
        }
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }
    private static func sameSelection(_ lhs: TorahInspectorSelection, _ rhs: TorahInspectorSelection) -> Bool {
        guard exact(lhs.providerID, rhs.providerID), exact(lhs.canonicalRef, rhs.canonicalRef),
              lhs.scope == rhs.scope else { return false }
        switch (lhs.preferredSegmentRef, rhs.preferredSegmentRef) {
        case (nil, nil): return true
        case let (lhs?, rhs?): return exact(lhs, rhs)
        default: return false
        }
    }
}
#endif
