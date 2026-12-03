import Foundation
import Observation
import Services
import OSLog

/// Serializes a picker selection until the native operation has settled.
/// A failure keeps the original picker available for an explicit retry.
@MainActor
@Observable
final class PinkhaPropertyPickerSelection {
    private(set) var isRunning = false
    private(set) var failed = false
    private var isActive = true
    private var presentationID = UUID()

    /// A suspended native write may finish after the picker closes. Retire only
    /// its UI owner; keep serialization until the original operation settles.
    func deactivate() {
        guard isActive else { return }
        isActive = false
        presentationID = UUID()
        failed = false
    }

    func activate() {
        isActive = true
    }

    private static let logger = Logger(subsystem: "com.anytype.pinkha", category: "PropertyPickerSelection")

    func clearFailure() {
        guard !isRunning else { return }
        failed = false
    }

    func perform(
        spaceID: String,
        objectID: String,
        propertyID: String,
        publishSuccess: @MainActor () -> Void = {},
        action: @MainActor () async throws -> Void
    ) async -> Bool {
        guard isActive, !isRunning, !Task.isCancelled else { return false }
        let owner = presentationID
        isRunning = true
        failed = false
        let correlationID = UUID().uuidString
        defer { isRunning = false }

        do {
            try await action()
            // Cancellation cannot undo a completed mutation, but its former
            // consumer must not publish selection or dismiss another screen.
            if isActive, presentationID == owner, !Task.isCancelled { publishSuccess() }
            return true
        } catch is CancellationError {
            return false
        } catch {
            guard isActive, presentationID == owner, !Task.isCancelled else { return false }
            failed = true
            let failure = error as NSError
            Self.logger.error("Property selection failed correlation=\(correlationID, privacy: .public) space=\(spaceID, privacy: .private(mask: .hash)) object=\(objectID, privacy: .private(mask: .hash)) property=\(propertyID, privacy: .private(mask: .hash)) domain=\(failure.domain, privacy: .public) code=\(failure.code)")
            return false
        }
    }
}

enum PinkhaPropertyPickerSelectionError: Error {
    case propertyUnavailable
}

/// The original native creation coordinator keeps a weak output. Retain one
/// relay for the owning request so a later callback cannot target a new sheet.
@MainActor
final class PinkhaPropertyPickerConfirmation: PropertyInfoCoordinatorViewOutput {
    private let confirm: (PropertyDetails) -> Void

    init(_ confirm: @escaping (PropertyDetails) -> Void) {
        self.confirm = confirm
    }

    func didPressConfirm(_ relation: PropertyDetails) {
        confirm(relation)
    }
}
