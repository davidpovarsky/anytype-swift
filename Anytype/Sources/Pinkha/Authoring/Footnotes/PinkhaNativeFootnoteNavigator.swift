import Foundation
import Observation
import Combine
import UIKit
import PinkhaKit

/// Actual transient state used by the session below. It owns no native writer,
/// permission or navigation generation; the original controller owns those.
struct PinkhaFootnoteNavigatorPresentation: Sendable {
    struct Action: Sendable, Equatable {
        let sessionID: UUID
        let id: UUID
        let request: PinkhaFootnoteNavigator.Request
    }

    let id: UUID
    private(set) var readID: UUID?
    private(set) var snapshotID: UUID?
    private(set) var action: Action?
    private(set) var handoff: Action?
    private(set) var isFresh = false
    private(set) var isRetired = false

    init(id: UUID = UUID()) { self.id = id }

    mutating func beginRead(id: UUID = UUID()) -> UUID? {
        guard !isRetired else { return nil }
        readID = id
        isFresh = false
        action = nil
        handoff = nil
        return id
    }

    func acceptsRead(_ id: UUID) -> Bool { !isRetired && readID == id }

    @discardableResult
    mutating func finishRead(_ id: UUID, snapshotID: UUID) -> Bool {
        guard acceptsRead(id) else { return false }
        readID = nil
        self.snapshotID = snapshotID
        isFresh = true
        return true
    }

    @discardableResult
    mutating func failRead(_ id: UUID) -> Bool {
        guard acceptsRead(id) else { return false }
        readID = nil
        isFresh = false
        return true
    }

    /// A query/selection change cancels only navigation. A same-document read
    /// remains useful and will apply the latest query when it completes.
    mutating func selectionChanged() {
        guard !isRetired else { return }
        action = nil
        handoff = nil
    }

    mutating func sourceChanged() {
        guard !isRetired else { return }
        readID = nil
        action = nil
        handoff = nil
        isFresh = false
    }

    mutating func beginAction(_ request: PinkhaFootnoteNavigator.Request,
                              id: UUID = UUID()) -> Action? {
        guard !isRetired, isFresh, readID == nil, action == nil,
              snapshotID == request.snapshotID else { return nil }
        handoff = nil
        let action = Action(sessionID: self.id, id: id, request: request)
        self.action = action
        return action
    }

    func acceptsAction(_ value: Action) -> Bool {
        !isRetired && isFresh && readID == nil && value.sessionID == id
            && action == value && snapshotID == value.request.snapshotID
    }

    @discardableResult
    mutating func handOff(_ value: Action) -> Bool {
        guard acceptsAction(value) else { return false }
        action = nil
        handoff = value
        return true
    }

    /// Accepted native work may outlive its own sheet, but never an explicit
    /// Close, a replacement request or another session's dismissal callback.
    func acceptsHandoff(_ value: Action) -> Bool {
        value.sessionID == id && handoff == value
    }

    @discardableResult
    mutating func failAction(_ value: Action) -> Bool {
        guard value.sessionID == id, action == value || handoff == value else { return false }
        action = nil
        handoff = nil
        return true
    }

    @discardableResult
    mutating func disappear(sessionID: UUID) -> Bool {
        guard sessionID == id, !isRetired else { return false }
        readID = nil
        action = nil
        isRetired = true
        return true
    }

    mutating func close() {
        readID = nil
        action = nil
        handoff = nil
        isFresh = false
        isRetired = true
    }
}

@Observable
@MainActor
fileprivate final class PinkhaFootnoteNavigatorLifetime {
    var presentation: PinkhaFootnoteNavigatorPresentation
    init(id: UUID) { presentation = .init(id: id) }
}

/// Read-only original native consumer. The required body handoff closure is
/// supplied by the ORIGINAL authoring host once its owner wires the entry.
/// There is intentionally no default/no-op bridge or alternate presenter.
@Observable
@MainActor
final class PinkhaNativeFootnoteNavigator {
    typealias Core = PinkhaFootnoteNavigator
    typealias Action = PinkhaFootnoteNavigatorPresentation.Action

    let controller: PinkhaAuthoringController
    private(set) var navigator: Core?
    private(set) var visibleRows: [Core.Row] = []
    private(set) var selection = Core.Selection()
    private(set) var query = ""
    private(set) var status: Core.Status = .all
    private(set) var error: Error?
    private var locale = Locale.current
    private let lifetime: PinkhaFootnoteNavigatorLifetime
    @ObservationIgnored private let originalContext: PinkhaNativeBlockNavigation.Context
    @ObservationIgnored private let navigateBody: @MainActor (BodyNavigation) throws -> Void
    @ObservationIgnored private var presentationIsCurrent: (@MainActor () -> Bool)?
    @ObservationIgnored private weak var editor: EditorPageController?
    @ObservationIgnored private var source: PinkhaNativeFootnoteSourceFence?
    @ObservationIgnored private var subscription: AnyCancellable?
    @ObservationIgnored private var readTask: Task<Void, Never>?
    @ObservationIgnored private var actionTask: Task<Void, Never>?
    @ObservationIgnored private var didStart = false

    var id: UUID { lifetime.presentation.id }
    var isRetired: Bool { lifetime.presentation.isRetired }
    var isLoading: Bool { lifetime.presentation.readID != nil }
    var isPreparingNavigation: Bool { lifetime.presentation.action != nil }
    var isStale: Bool { navigator != nil && !lifetime.presentation.isFresh }
    var canFilter: Bool { !isRetired && navigator != nil }
    var canNavigate: Bool {
        !isRetired && lifetime.presentation.isFresh && !isLoading && !isPreparingNavigation
    }
    var selectedRow: Core.Row? {
        guard let anchor = selection.anchor else { return nil }
        return visibleRows.first { $0.anchor == anchor }
    }
    var position: Int? { selection.position(in: visibleRows) }

    init(id: UUID = UUID(), controller: PinkhaAuthoringController, editor: EditorPageController,
         presentationIsCurrent: @escaping @MainActor () -> Bool,
         navigateBody: @escaping @MainActor (BodyNavigation) throws -> Void) throws {
        try controller.authorizeRead()
        guard let owner = controller.nativeOwner,
              editor.viewModel?.pinkhaOriginalWriteOwner === owner else {
            throw PinkhaNativeBlockNavigationError.staleContext
        }
        try owner.validateDocument(controller.document)
        let context = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .documentOnly)
        guard context.document === controller.document else {
            throw PinkhaNativeBlockNavigationError.staleContext
        }
        originalContext = context
        lifetime = PinkhaFootnoteNavigatorLifetime(id: id)
        self.controller = controller
        self.editor = editor
        self.navigateBody = navigateBody
        self.presentationIsCurrent = presentationIsCurrent
        subscription = controller.document.syncPublisher.sink { [weak self] _ in
            Task { @MainActor [weak self] in self?.originalSourceDidPublish() }
        }
    }

    deinit {
        readTask?.cancel()
        actionTask?.cancel()
        subscription?.cancel()
    }

    func start(locale: Locale) {
        guard !didStart, !isRetired else { return }
        didStart = true
        self.locale = locale
        refresh()
    }

    func localeDidChange(_ locale: Locale) {
        guard !isRetired, !self.locale.identifier.utf8.elementsEqual(locale.identifier.utf8) else { return }
        self.locale = locale
        applyFilters()
        refresh()
    }

    func setQuery(_ value: String) {
        guard canFilter, !query.utf8.elementsEqual(value.utf8) else { return }
        cancelOwnNavigation()
        query = value
        lifetime.presentation.selectionChanged()
        applyFilters()
    }

    func setStatus(_ value: Core.Status) {
        guard canFilter, status != value else { return }
        cancelOwnNavigation()
        status = value
        lifetime.presentation.selectionChanged()
        applyFilters()
    }

    func select(_ anchor: PinkhaSemanticTextAnchor?) {
        guard canFilter, selection.anchor != anchor else { return }
        guard selection.select(anchor, in: visibleRows) else { return }
        cancelOwnNavigation()
        lifetime.presentation.selectionChanged()
    }

    func move(_ direction: Core.Direction) {
        guard canFilter, selection.canMove(direction, in: visibleRows) else { return }
        cancelOwnNavigation()
        lifetime.presentation.selectionChanged()
        _ = selection.move(direction, in: visibleRows)
    }

    func refresh() {
        guard !isRetired else { return }
        cancelOwnNavigation()
        readTask?.cancel()
        guard let readID = lifetime.presentation.beginRead() else { return }
        error = nil
        readTask = Task { @MainActor [weak self] in
            guard let self else { return }
            do {
                // Loading the list moves nothing in the editor, and it starts while this sheet is
                // still animating in. Only navigation needs a settled presentation.
                let prepared = try await readOriginal(presentation: .documentOnly)
                guard lifetime.presentation.acceptsRead(readID) else { return }
                try validate()
                guard lifetime.presentation.finishRead(readID, snapshotID: prepared.navigator.id) else { return }
                navigator = prepared.navigator
                source = prepared.source
                readTask = nil
                // Keep the latest query even if it changed while the read ran.
                applyFilters()
            } catch {
                guard lifetime.presentation.failRead(readID) else { return }
                readTask = nil
                if !Task.isCancelled { recordFailure(error) }
                // Old rows stay visible with isStale=true unless the actual
                // document/account/owner/presentation has retired.
            }
        }
    }

    func openBody(_ blockID: String? = nil) { open(.body, bodyBlockID: blockID) }
    func openReference() { open(.reference) }

    func close() {
        guard !isRetired else { return }
        controller.cancelPendingNavigation()
        lifetime.presentation.close()
        stopPreparation()
    }

    func presentationDidDisappear(sessionID: UUID) {
        guard lifetime.presentation.disappear(sessionID: sessionID) else { return }
        stopPreparation()
        // Preserve the original controller's intentional-dismissal exception.
        // Merely hiding a sheet does not make a prepared action acceptable.
        controller.presentationDidDisappear()
    }

    private func applyFilters() {
        visibleRows = navigator?.filteredRows(query: query, status: status, locale: locale) ?? []
        selection.reconcile(in: visibleRows)
    }

    private func validate() throws {
        try Task.checkCancellation()
        guard !isRetired, presentationIsCurrent?() == true, let editor, try originalContext.validate() === editor,
              originalContext.document === controller.document,
              let owner = controller.nativeOwner,
              editor.viewModel?.pinkhaOriginalWriteOwner === owner else {
            throw PinkhaNativeBlockNavigationError.staleContext
        }
        try owner.validateDocument(controller.document)
        try controller.authorizeRead()
    }

    private func originalSourceDidPublish() {
        guard !isRetired, navigator != nil, let source else { return }
        do {
            try validate()
            try source.validate(in: controller.document)
        } catch {
            cancelOwnNavigation()
            readTask?.cancel()
            readTask = nil
            recordFailure(error)
        }
    }

    /// Only an actual original-context check may retain an old display. A
    /// different document/account/owner must not keep its text on this route.
    private func recordFailure(_ error: Error) {
        if presentationIsCurrent?() != true || (try? originalContext.validate()) == nil {
            lifetime.presentation.close()
            stopPreparation()
            navigator = nil
            source = nil
            visibleRows = []
            selection = .init()
            controller.presentationDidDisappear()
        } else {
            lifetime.presentation.sourceChanged()
        }
        self.error = error
    }

    func originalNavigationReportedFailure() {
        guard !isRetired, lifetime.presentation.handoff != nil, controller.message != nil else { return }
        cancelOwnNavigation()
        lifetime.presentation.sourceChanged()
    }

    private func cancelOwnNavigation() {
        actionTask?.cancel()
        actionTask = nil
        if lifetime.presentation.handoff != nil { controller.cancelPendingNavigation() }
        lifetime.presentation.selectionChanged()
    }

    private func stopPreparation() {
        readTask?.cancel(); readTask = nil
        actionTask?.cancel(); actionTask = nil
        subscription?.cancel(); subscription = nil
        // Release the original host predicate on retirement; a SwiftUI Binding
        // captured by that predicate must not retain this dismissed session.
        presentationIsCurrent = nil
    }

    private struct Prepared {
        let navigator: Core
        let source: PinkhaNativeFootnoteSourceFence
        let context: PinkhaNativeBlockNavigation.Context
    }

    private func readOriginal(
        presentation: PinkhaNativeBlockNavigation.Context.PresentationRequirement
    ) async throws -> Prepared {
        try validate()
        guard let editor else { throw PinkhaNativeBlockNavigationError.staleContext }
        let context = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: presentation)
        let source = try PinkhaNativeFootnoteSourceFence(document: controller.document)
        let snapshot = try await controller.snapshot(locale: locale, forNavigation: true)
        try validate()
        try context.validate()
        try source.validate(in: controller.document)
        try PinkhaNativeFootnoteSourceFence.validateProjection(snapshot, in: controller.document)
        // One original projection per read. No second resolver or UI-thread
        // traversal is substituted for its canonical semantics.
        let work = Task.detached(priority: .userInitiated) {
            try Task.checkCancellation()
            let value = try Core(snapshot: snapshot)
            try Task.checkCancellation()
            return value
        }
        let navigator = try await withTaskCancellationHandler {
            try await work.value
        } onCancel: {
            work.cancel()
        }
        try validate()
        try context.validate()
        try source.validate(in: controller.document)
        return .init(navigator: navigator, source: source, context: context)
    }

    private func open(_ destination: Core.Destination, bodyBlockID: String? = nil) {
        guard canNavigate, let navigator, let row = selectedRow else { return }
        cancelOwnNavigation()
        do {
            try validate()
            let request = try navigator.request(anchor: row.anchor, destination: destination,
                bodyBlockID: bodyBlockID, query: query, status: status, locale: locale)
            guard let action = lifetime.presentation.beginAction(request) else { return }
            error = nil
            actionTask = Task { @MainActor [weak self] in
                guard let self else { return }
                do {
                    let prepared = try await readOriginal(presentation: .unchanged)
                    guard lifetime.presentation.acceptsAction(action),
                          selection.anchor == request.anchor,
                          visibleRows.contains(where: { $0.anchor == request.anchor }) else { return }
                    let freshRow = try prepared.navigator.validate(request)
                    try validate()
                    try prepared.context.validate()
                    try prepared.source.validate(in: controller.document)
                    _ = try PinkhaNativeFootnoteSourceFence.validateBody(anchor: request.anchor,
                        bodyBlockID: request.bodyBlockID, in: controller.document)
                    switch request.destination {
                    case .reference:
                        guard freshRow.issue == nil, !freshRow.fragments.isEmpty,
                              lifetime.presentation.handOff(action) else { return }
                        actionTask = nil
                        // The ORIGINAL controller resolves again and owns its
                        // cancellation, real dismissal and native range reveal.
                        controller.navigateReference(request.anchor, bodyBlockID: request.bodyBlockID)
                    case .body:
                        guard let editor else { throw PinkhaNativeBlockNavigationError.staleContext }
                        let retained = try PinkhaNativeBlockNavigation.Context(editor: editor,
                            presentation: .documentOnly)
                        let witness = try prepared.source.witness(for: [request.bodyBlockID],
                            in: controller.document)
                        let handoff = BodyNavigation(action: action, lifetime: lifetime,
                            controller: controller, accepted: prepared.context, retained: retained,
                            completeSource: prepared.source, witness: witness)
                        guard lifetime.presentation.handOff(action) else { return }
                        try handoff.validateBeforeDismissal()
                        try navigateBody(handoff)
                        actionTask = nil
                    }
                } catch {
                    let hadHandoff = lifetime.presentation.acceptsHandoff(action)
                    guard lifetime.presentation.failAction(action), !isRetired else { return }
                    actionTask = nil
                    if hadHandoff { controller.cancelPendingNavigation() }
                    if !Task.isCancelled { recordFailure(error) }
                }
            }
        } catch {
            recordFailure(error)
        }
    }

    /// Fully prepared original-body work, retained by the original controller's
    /// navigationTask after its REAL dismissal completion. A caller must supply
    /// its existing generation check. There is no alternate navigation task,
    /// presenter, timed "dismissal" assumption or successful default closure.
    @MainActor
    final class BodyNavigation {
        let action: Action
        private let lifetime: PinkhaFootnoteNavigatorLifetime
        private let controller: PinkhaAuthoringController
        private let accepted: PinkhaNativeBlockNavigation.Context
        private let retained: PinkhaNativeBlockNavigation.Context
        private let completeSource: PinkhaNativeFootnoteSourceFence
        private let witness: PinkhaNativeFootnoteSourceFence
        private var didBeginReveal = false

        fileprivate init(action: Action, lifetime: PinkhaFootnoteNavigatorLifetime,
                         controller: PinkhaAuthoringController,
                         accepted: PinkhaNativeBlockNavigation.Context,
                         retained: PinkhaNativeBlockNavigation.Context,
                         completeSource: PinkhaNativeFootnoteSourceFence,
                         witness: PinkhaNativeFootnoteSourceFence) {
            self.action = action; self.lifetime = lifetime; self.controller = controller
            self.accepted = accepted; self.retained = retained
            self.completeSource = completeSource; self.witness = witness
        }

        func validateBeforeDismissal() throws {
            try requireHandoff()
            try accepted.validate()
            try retained.validate()
            try controller.authorizeRead()
            try completeSource.validate(in: controller.document)
            _ = try PinkhaNativeFootnoteSourceFence.validateBody(anchor: action.request.anchor,
                bodyBlockID: action.request.bodyBlockID, in: controller.document)
        }

        func revealAfterActualDismissal(
            validateOriginalGeneration: @escaping @MainActor () throws -> Void
        ) async throws {
            guard !didBeginReveal else { throw CancellationError() }
            didBeginReveal = true
            try requireHandoff()
            try validateOriginalGeneration()
            let editor = try retained.validate()
            // documentOnly retained identity never admits the reveal. The real
            // UIKit chain must now independently prove that the editor is free.
            let context = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
            try controller.authorizeRead()
            try completeSource.validate(in: controller.document)
            try await PinkhaNativeBlockNavigation.reveal(blockID: action.request.bodyBlockID, from: editor) {
                try self.requireHandoff()
                try validateOriginalGeneration()
                try context.validate()
                try self.retained.validate()
                try self.controller.authorizeRead()
                try self.witness.validate(in: self.controller.document)
                _ = try PinkhaNativeFootnoteSourceFence.validateBody(anchor: self.action.request.anchor,
                    bodyBlockID: self.action.request.bodyBlockID, in: self.controller.document)
            }
            try requireHandoff()
            try validateOriginalGeneration()
            try context.validate()
            try completeSource.validate(in: controller.document)
            _ = try PinkhaNativeFootnoteSourceFence.validateBody(anchor: action.request.anchor,
                bodyBlockID: action.request.bodyBlockID, in: controller.document)
        }

        private func requireHandoff() throws {
            try Task.checkCancellation()
            guard lifetime.presentation.acceptsHandoff(action) else { throw CancellationError() }
        }
    }
}
