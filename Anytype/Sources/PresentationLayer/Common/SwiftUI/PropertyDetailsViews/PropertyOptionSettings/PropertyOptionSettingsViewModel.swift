import Foundation
import SwiftUI
import Services

@MainActor
@Observable
final class PropertyOptionSettingsViewModel {
    var text: String
    var selectedColor: Color

    let colors: [Color]
    let configuration: PropertyOptionSettingsConfiguration
    private(set) var isSubmitting = false
    private(set) var outcomeUnconfirmed = false
    private(set) var returnedOption: PropertyOptionParameters?
    private(set) var presentationID: UUID?
    private(set) var isVisible = false

    @ObservationIgnored
    private let propertiesService: any PropertiesServiceProtocol
    @ObservationIgnored
    private let completion: (PropertyOptionParameters) -> Void
    @ObservationIgnored
    private let workflow: SelectPropertyWorkflow?
    @ObservationIgnored
    private let childID: UUID?
    @ObservationIgnored
    private var mutationTask: Task<Void, Never>?

    convenience init(
        configuration: PropertyOptionSettingsConfiguration,
        completion: @escaping (PropertyOptionParameters) -> Void,
        workflow: SelectPropertyWorkflow? = nil,
        childID: UUID? = nil
    ) {
        @Injected(\.propertiesService) var service: any PropertiesServiceProtocol
        self.init(
            configuration: configuration,
            propertiesService: service,
            completion: completion,
            workflow: workflow,
            childID: childID
        )
    }

    init(
        configuration: PropertyOptionSettingsConfiguration,
        propertiesService: any PropertiesServiceProtocol,
        completion: @escaping (PropertyOptionParameters) -> Void,
        workflow: SelectPropertyWorkflow? = nil,
        childID: UUID? = nil
    ) {
        text = configuration.option.text
        selectedColor = configuration.option.color
        self.configuration = configuration
        self.propertiesService = propertiesService
        self.completion = completion
        self.workflow = workflow
        self.childID = childID
        colors = MiddlewareColor.allCasesWithoutDefault.map { Color.Dark.color(from: $0) }
    }

    var canSubmit: Bool {
        isVisible && presentationID != nil && !text.isEmpty && !isSubmitting
            && !outcomeUnconfirmed && returnedOption == nil && childCanWrite
    }

    private var childCanWrite: Bool {
        guard let workflow else { return childID == nil && configurationHasNativeIdentity }
        guard let childID else { return false }
        return workflow.canMutateChild(childID) && configurationMatchesWorkflow
    }

    private var configurationHasNativeIdentity: Bool {
        switch configuration.mode {
        case .create(let data): return !data.spaceId.isEmpty && !data.relationKey.isEmpty
        case .edit: return !configuration.option.id.isEmpty
        }
    }

    private var configurationMatchesWorkflow: Bool {
        guard configurationHasNativeIdentity else { return false }
        guard let workflow else { return childID == nil }
        guard let childID else { return false }
        return workflow.matchesChildConfiguration(configuration, id: childID)
    }

    func onAppear() {
        guard !isVisible else { return }
        if let workflow {
            guard let childID, configurationMatchesWorkflow,
                  workflow.childDidAppear(id: childID) else { return }
        } else if childID != nil {
            return
        }
        presentationID = UUID()
        isVisible = true
    }

    func onDisappear() {
        isVisible = false
        presentationID = nil
        if let childID { workflow?.childDidDisappear(id: childID) }
        // Never cancel an admitted native mutation. A hidden child cannot deliver
        // success into a replacement presentation, but its real call must return.
    }

    func onColorSelected(_ color: Color) {
        guard !isSubmitting, !outcomeUnconfirmed, returnedOption == nil else { return }
        selectedColor = color
    }

    @discardableResult
    func onButtonTap() -> Bool {
        guard canSubmit, let presentationID else { return false }
        let capturedText = text
        let capturedColor = selectedColor
        let nativeColor = capturedColor.middlewareString()
        let capturedConfiguration = configuration
        let admission: SelectPropertyWorkflow.Operation?
        if let workflow {
            guard let childID, let value = workflow.reserveChild(childID) else { return false }
            admission = value
        } else {
            admission = nil
        }
        isSubmitting = true
        mutationTask = Task { @MainActor [self] in
            defer {
                mutationTask = nil
                isSubmitting = false
                if let admission { workflow?.finish(admission) }
            }
            guard isCurrent(presentationID), configurationMatchesWorkflow,
                  !outcomeUnconfirmed, admissionIsCurrent(admission) else { return }
            do {
                let nativeID: String
                switch capturedConfiguration.mode {
                case .create(let data):
                    let result = try await propertiesService.addPropertyOption(
                        spaceId: data.spaceId,
                        propertyKey: data.relationKey,
                        optionText: capturedText,
                        color: nativeColor
                    )
                    // The original service suppresses some native failures into
                    // nil. Missing/empty IDs are not proof that nothing was made.
                    guard let result, !result.isEmpty else {
                        recordUnconfirmedOutcome()
                        return
                    }
                    nativeID = result
                case .edit:
                    guard !capturedConfiguration.option.id.isEmpty else { return }
                    nativeID = capturedConfiguration.option.id
                    try await propertiesService.updatePropertyOption(
                        id: nativeID,
                        text: capturedText,
                        color: nativeColor
                    )
                }
                let returned = PropertyOptionParameters(
                    id: nativeID,
                    text: capturedText,
                    color: capturedColor
                )
                // Retain the exact returned ID even when this presentation has
                // retired. Reopening this same consumer must not create it twice.
                returnedOption = returned
                guard isCurrent(presentationID), admissionIsCurrent(admission),
                      !outcomeUnconfirmed, workflow?.outcomeUnconfirmed != true else { return }
                completion(returned)
            } catch {
                // Keep the user's draft and disable unsafe repetition. A throw,
                // including CancellationError, is not native physical closure.
                recordUnconfirmedOutcome()
            }
        }
        return true
    }

    private func isCurrent(_ id: UUID) -> Bool {
        guard isVisible, presentationID == id else { return false }
        if let workflow {
            guard let childID else { return false }
            return workflow.isCurrentChild(childID)
        }
        return childID == nil
    }

    private func admissionIsCurrent(_ admission: SelectPropertyWorkflow.Operation?) -> Bool {
        guard let workflow else { return admission == nil }
        guard let admission else { return false }
        return workflow.owns(admission)
    }

    private func recordUnconfirmedOutcome() {
        outcomeUnconfirmed = true
        workflow?.recordUnconfirmedOutcome()
    }
}
