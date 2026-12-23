#if canImport(UIKit) && canImport(SwiftUI)
import Foundation
import SwiftUI
import UIKit
import PinkhaHanlinCore
import PinkhaTorahPresentation
import TorahInspectorCore
import TorahInspectorUI

/// Passive UIKit witnesses for the ORIGINAL Kit panel. This adapter owns no
/// source catalog, loader, navigation stack or application transaction. Its
/// callers must retain their existing native admission and transaction deadline.
@MainActor
public final class AnyNativeTorahInspectorNavigation {
    private weak var document: AnyDocumentPresentation?
    private var views: [ObjectIdentifier: WeakProbe] = [:]

    init(document: AnyDocumentPresentation) { self.document = document }

    var documentWitness: some View { Probe(owner: self, kind: .document) }

    func hooks(for host: TorahEditorSession.PresentationHost) -> TorahInspectorNavigationHooks {
        .init(panel: { [weak self] panel in
            AnyView(Probe(owner: self, kind: .panel(panel, host)))
        }, witness: { [weak self] ownerID, anchor in
            AnyView(Probe(owner: self, kind: .row(ownerID, anchor)))
        })
    }

    /// The mandatory validator belongs to the original application transaction,
    /// including its native lease and covering-presentation checks. Neither a
    /// retained catalog nor a visible rectangle supplies write/route permission.
    public func captureCatalog(deadline: ContinuousClock.Instant,
        validateTransaction: @escaping @MainActor () throws -> Void
    ) throws -> Catalog {
        try validateTransaction()
        guard ContinuousClock.now < deadline, let document else {
            throw TorahInspectorNavigationError.unavailable
        }
        let original = try document.currentScope()
        guard let snapshot = original.document, let surface = document.surface,
              let selection = document.torah.selection else {
            throw TorahInspectorNavigationError.unavailable
        }
        let roots = probes { if case .document = $0.kind { true } else { false } }
            .filter { $0.window != nil && $0.hasLaidOut && $0.layoutRevision != nil && $0.attachmentRevision != nil }
        guard roots.count == 1, let root = roots.first, let window = root.window,
              window.windowScene?.activationState == .foregroundActive else {
            throw TorahInspectorNavigationError.unavailable
        }
        let candidates = probes { probe in
            guard case .panel(let panel, let host) = probe.kind,
                  host == document.torah.presentationHost,
                  panel.repository === document.torah.repository,
                  probe.window === window, probe.hasLaidOut, probe.layoutRevision != nil,
                  probe.attachmentRevision != nil,
                  Self.visibleFrame(of: probe, in: window) != nil else { return false }
            return (try? panel.currentState()) != nil
        }
        guard candidates.count == 1, let probe = candidates.first,
              case .panel(let panel, let host) = probe.kind else {
            throw TorahInspectorNavigationError.ambiguousTarget
        }
        let catalog = try panel.retainCatalog()
        let originalRange = document.selectedTextRange
        let originalFocus = document.focusedBlockID
        let originalRevision = document.contentRevision
        let rootAttachment = root.attachmentRevision
        let panelAttachment = probe.attachmentRevision
        let sourceFence = PinkhaHanlinRevocationFence()
        var published = false
        defer {
            if !published { sourceFence.revoke(); catalog.retire() }
        }
        try document.installSourceInvalidator { [weak sourceFence] in sourceFence?.revoke() }
        let validate: @MainActor () throws -> Void = {
            [weak self, weak document, weak surface, weak root, weak probe, weak window] in
            try Task.checkCancellation()
            try validateTransaction()
            guard ContinuousClock.now < deadline, !sourceFence.isRevoked,
                  let self, let document, self.document === document,
                  let surface, document.surface === surface,
                  let root, let probe, let window,
                  root.attachmentRevision == rootAttachment,
                  probe.attachmentRevision == panelAttachment,
                  root.window === window, probe.window === window,
                  window.windowScene?.activationState == .foregroundActive,
                  document.torah.presentationHost == host,
                  let currentSelection = document.torah.selection,
                  currentSelection == selection,
                  Self.exact(currentSelection.providerID, selection.providerID),
                  Self.exact(currentSelection.canonicalRef, selection.canonicalRef),
                  Self.sameOptional(currentSelection.preferredSegmentRef, selection.preferredSegmentRef),
                  document.selectedTextRange == originalRange,
                  document.focusedBlockID == originalFocus,
                  document.contentRevision == originalRevision,
                  case .panel(let currentPanel, let currentHost) = probe.kind,
                  currentHost == host, currentPanel.ownerID == panel.ownerID,
                  currentPanel.repository === panel.repository else {
                throw TorahInspectorNavigationError.staleSource
            }
            let live = try document.currentScope()
            guard live.sceneID == original.sceneID, live.ownerID == original.ownerID,
                  Self.exact(live.accountID, original.accountID),
                  Self.exact(live.spaceID, original.spaceID),
                  let current = live.document,
                  Self.exact(current.objectID, snapshot.objectID),
                  Self.exact(current.spaceID, snapshot.spaceID),
                  Self.exact(current.revision, snapshot.revision),
                  live.selection.count == original.selection.count,
                  zip(live.selection, original.selection).allSatisfy({ Self.exact($0.0, $0.1) }) else {
                throw TorahInspectorNavigationError.staleSource
            }
            guard !sourceFence.isRevoked, ContinuousClock.now < deadline,
                  root.window === window, probe.window === window,
                  root.attachmentRevision == rootAttachment,
                  probe.attachmentRevision == panelAttachment else {
                throw TorahInspectorNavigationError.staleSource
            }
        }
        try validate()
        try catalog.validate()
        let result = Catalog(owner: self, panel: panel, probe: probe, window: window,
            original: catalog, fence: sourceFence, validate: validate)
        published = true
        return result
    }

    @MainActor
    public final class Catalog {
        private weak var owner: AnyNativeTorahInspectorNavigation?
        private weak var probe: ProbeView?
        private weak var window: UIWindow?
        private let panel: TorahInspectorOriginalPanel
        private let original: TorahInspectorNavigationCatalog
        private let fence: PinkhaHanlinRevocationFence
        private let validateSource: @MainActor () throws -> Void

        fileprivate init(owner: AnyNativeTorahInspectorNavigation,
            panel: TorahInspectorOriginalPanel, probe: ProbeView, window: UIWindow,
            original: TorahInspectorNavigationCatalog, fence: PinkhaHanlinRevocationFence,
            validate: @escaping @MainActor () throws -> Void) {
            self.owner = owner; self.panel = panel; self.probe = probe; self.window = window
            self.original = original; self.fence = fence; validateSource = validate
        }

        public func targets() throws -> [TorahInspectorNavigationTarget] {
            try validateSource()
            try original.validate()
            return original.targets
        }

        public func retain(_ target: TorahInspectorNavigationTarget) throws -> Reveal {
            try validateSource()
            try original.validate()
            guard let owner, let probe, let window else {
                throw TorahInspectorNavigationError.unavailable
            }
            let retention = try panel.retain(target)
            return Reveal(owner: owner, probe: probe, window: window,
                original: retention, validate: validateSource)
        }

        public func retire() {
            fence.revoke()
            original.retire()
        }
    }

    @MainActor
    public final class Reveal {
        private weak var owner: AnyNativeTorahInspectorNavigation?
        private weak var probe: ProbeView?
        private weak var window: UIWindow?
        private let original: TorahInspectorNavigationRetention
        private let validateSource: @MainActor () throws -> Void

        fileprivate init(owner: AnyNativeTorahInspectorNavigation, probe: ProbeView,
            window: UIWindow, original: TorahInspectorNavigationRetention,
            validate: @escaping @MainActor () throws -> Void) {
            self.owner = owner; self.probe = probe; self.window = window
            self.original = original; validateSource = validate
        }

        /// No timer, setter, model publication or forced layout increments this
        /// revision. Only the original panel's UIKit layout callback does.
        public func advance() throws -> TorahInspectorNavigationProgress {
            do {
                try validateSource()
                guard let probe, let revision = probe.layoutRevision else {
                    throw TorahInspectorNavigationError.unavailable
                }
                return try original.reveal(layoutRevision: revision,
                                           validateExternal: validateSource)
            } catch { original.retire(); throw error }
        }

        /// A live geometry observation, NOT an application navigation receipt.
        /// The original transaction decides completion after its own validation.
        public func originalVisibleFrame() throws -> CGRect? {
            do {
                try validateSource()
                guard try original.isReadyForOriginalWitness(),
                      let owner, let window else { return nil }
                let matching = owner.probes {
                    guard case .row(let id, let anchor) = $0.kind else { return false }
                    return id == original.ownerID && anchor == original.target.anchor
                        && $0.window === window
                }
                guard matching.count == 1, let view = matching.first else { return nil }
                let frame = AnyNativeTorahInspectorNavigation.visibleFrame(of: view, in: window)
                try original.validate()
                try validateSource()
                return frame
            } catch { original.retire(); throw error }
        }

        public func retire() { original.retire() }
    }

    private func probes(_ include: (ProbeView) -> Bool) -> [ProbeView] {
        views = views.filter { $0.value.value != nil }
        return views.values.compactMap(\.value).filter(include)
    }

    fileprivate func register(_ view: ProbeView) {
        views[ObjectIdentifier(view)] = WeakProbe(view)
    }

    fileprivate func unregister(_ view: ProbeView) {
        views.removeValue(forKey: ObjectIdentifier(view))
    }

    /// The background belongs to the exact original Kit row/control. Require
    /// its complete rectangle inside the real window and every clipping ancestor.
    static func visibleFrame(of view: UIView, in window: UIWindow) -> CGRect? {
        guard view.window === window, !window.isHidden, window.alpha > 0.99,
              view.bounds.width > 0, view.bounds.height > 0 else { return nil }
        let frame = view.convert(view.bounds, to: window)
        guard frame.origin.x.isFinite, frame.origin.y.isFinite,
              frame.width.isFinite, frame.height.isFinite,
              window.bounds.contains(frame) else { return nil }
        var ancestor: UIView? = view
        while let current = ancestor {
            guard !current.isHidden, current.alpha > 0.99 else { return nil }
            if current.clipsToBounds {
                let clip = current.convert(current.bounds, to: window)
                guard clip.contains(frame) else { return nil }
            }
            ancestor = current.superview
        }
        // SwiftUI can add clipping/opacity layers between UIKit ancestors.
        // Observe that actual layer chain as well; model state is not visibility.
        var layer: CALayer? = view.layer
        while let current = layer {
            guard !current.isHidden, current.opacity > 0.99,
                  current.animationKeys()?.isEmpty != false,
                  current.mask == nil else { return nil }
            if current.masksToBounds {
                let clip = current.convert(current.bounds, to: window.layer)
                guard clip.contains(frame) else { return nil }
                if current.cornerRadius > 0 {
                    let rounded = UIBezierPath(roundedRect: current.bounds,
                                               cornerRadius: current.cornerRadius)
                    let local = view.layer.convert(view.layer.bounds, to: current)
                    let corners = [CGPoint(x: local.minX, y: local.minY),
                        CGPoint(x: local.maxX, y: local.minY),
                        CGPoint(x: local.minX, y: local.maxY),
                        CGPoint(x: local.maxX, y: local.maxY)]
                    guard corners.allSatisfy(rounded.contains) else { return nil }
                }
            }
            if current === window.layer { return frame }
            layer = current.superlayer
        }
        return nil
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }

    private static func sameOptional(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (nil, nil): return true
        case let (lhs?, rhs?): return exact(lhs, rhs)
        default: return false
        }
    }

    fileprivate enum Kind {
        case document
        case panel(TorahInspectorOriginalPanel, TorahEditorSession.PresentationHost)
        case row(UUID, TorahInspectorNavigationAnchor)
    }

    fileprivate final class WeakProbe {
        weak var value: ProbeView?
        init(_ value: ProbeView) { self.value = value }
    }

    fileprivate final class ProbeView: UIView {
        weak var owner: AnyNativeTorahInspectorNavigation?
        var kind: Kind
        private(set) var hasLaidOut = false
        private(set) var layoutRevision: UInt64? = 0
        private(set) var attachmentRevision: UInt64? = 0

        init(owner: AnyNativeTorahInspectorNavigation?, kind: Kind) {
            self.owner = owner; self.kind = kind
            super.init(frame: .zero)
            isUserInteractionEnabled = false
            isAccessibilityElement = false
            backgroundColor = .clear
            owner?.register(self)
        }

        required init?(coder: NSCoder) { nil }

        override func layoutSubviews() {
            super.layoutSubviews()
            hasLaidOut = true
            if let revision = layoutRevision {
                layoutRevision = revision == .max ? nil : revision + 1
            }
        }

        override func didMoveToWindow() {
            super.didMoveToWindow()
            advanceAttachment()
        }

        override func didMoveToSuperview() {
            super.didMoveToSuperview()
            advanceAttachment()
        }

        private func advanceAttachment() {
            if let revision = attachmentRevision {
                attachmentRevision = revision == .max ? nil : revision + 1
            }
        }
    }

    private struct Probe: UIViewRepresentable {
        weak var owner: AnyNativeTorahInspectorNavigation?
        let kind: Kind

        func makeUIView(context: Context) -> ProbeView { ProbeView(owner: owner, kind: kind) }

        func updateUIView(_ view: ProbeView, context: Context) {
            if view.owner !== owner {
                view.owner?.unregister(view)
                view.owner = owner
                owner?.register(view)
            }
            view.kind = kind
        }

        static func dismantleUIView(_ view: ProbeView, coordinator: Void) {
            view.owner?.unregister(view)
            view.owner = nil
        }
    }
}

private struct PinkhaTorahInspectorThemeKey: EnvironmentKey {
    static var defaultValue: TorahInspectorTheme? { nil }
}

extension EnvironmentValues {
    /// The host app's own components. They live in the app target, which this package cannot
    /// import, so the host passes them down instead of the package keeping a second copy.
    public var pinkhaTorahInspectorTheme: TorahInspectorTheme? {
        get { self[PinkhaTorahInspectorThemeKey.self] }
        set { self[PinkhaTorahInspectorThemeKey.self] = newValue }
    }
}

private struct AnyNativeTorahInspectorNavigationKey: EnvironmentKey {
    static let defaultValue: AnyNativeTorahInspectorNavigation? = nil
}

extension EnvironmentValues {
    var anyNativeTorahInspectorNavigation: AnyNativeTorahInspectorNavigation? {
        get { self[AnyNativeTorahInspectorNavigationKey.self] }
        set { self[AnyNativeTorahInspectorNavigationKey.self] = newValue }
    }
}
#endif
