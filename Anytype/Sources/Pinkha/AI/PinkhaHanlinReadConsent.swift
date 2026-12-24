import PinkhaHanlinCore
import PinkhaKit
import Foundation
import UIKit
import HanlinHostContracts

/// A real native user decision for this presentation only. Starts denied; never issued by a model.
@MainActor
final class PinkhaHanlinReadConsent {
    private var decision = PinkhaHanlinReadConsentDecision()
    var authorized: Bool { decision.authorized }
    private var alert: PinkhaHanlinConsentController?

    func request(from presenter: UIViewController, locale: Locale, selection: Bool = false, externalRead: Bool = false,
                 validate: @escaping @MainActor () throws -> Void) async throws {
        try validate()
        try Task.checkCancellation()
        if authorized { return }
        guard !decision.revoked, !decision.isPending, presenter.presentedViewController == nil else { throw HanlinHostError.denied }
        let current = PinkhaHanlinReadConsentDecision()
        decision = current
        let hebrew = locale.language.languageCode?.identifier == "he"
        let explanation = PinkhaHanlinStrings.readDisclosure(locale: locale, selection: selection, external: externalRead)
        let allowTitle: String
        if externalRead {
            allowTitle = PinkhaText.string("Allow for this connection", hebrew: hebrew)
        } else {
            allowTitle = PinkhaText.string("Allow for this presentation", hebrew: hebrew)
        }
        let allowed: Bool = await withTaskCancellationHandler {
          await withCheckedContinuation { continuation in
            guard !Task.isCancelled, decision === current, current.begin({ [weak self, weak current] allowed in
                if let self, let current, self.decision === current { self.alert = nil }
                continuation.resume(returning: allowed)
            }) else { continuation.resume(returning: false); return }
            let alert = PinkhaHanlinConsentController(purpose: .readContext,
                title: PinkhaText.string("Allow document text access?", hebrew: hebrew),
                explanation: explanation,
                allowTitle: allowTitle,
                cancelTitle: PinkhaText.string("Cancel", hebrew: hebrew), decision: current, validate: validate)
            self.alert = alert
            presenter.present(alert, animated: true) { [weak current, weak alert] in
                if alert?.viewIfLoaded?.window == nil { current?.resolve(false) }
            }
          }
        } onCancel: { [weak self] in
            Task { @MainActor in self?.revoke() }
        }
        try validate()
        try Task.checkCancellation()
        guard allowed, decision === current, current.authorized else { throw HanlinHostError.denied }
    }

    func revoke() {
        let ownedAlert = alert
        decision.revoke()
        ownedAlert?.dismiss(animated: false)
    }
}
