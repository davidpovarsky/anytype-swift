#if canImport(UIKit)
import PinkhaHanlinCore
import AI_Hanlin
import Foundation
import Observation
import UIKit
import HanlinAgentCore
import HanlinChatCore
import HanlinHostContracts
import HanlinPersistenceAdapters
import HanlinAgentActivityCore
import HanlinPresentationKit

/// Application lifetime and UI state around ONE canonical Hanlin session/engine.
/// The SDK owns model execution; Anytype owns source authority, native prompts and write receipts.
@MainActor
@Observable
public final class PinkhaHanlinChatPresentation: PinkhaHanlinOwnedPresentation {
    public let session: HanlinHostSession
    public var draft = ""
    public private(set) var messages: [HanlinChatMessage] = []
    public private(set) var receiptMessages: [String] = []
    public private(set) var isStreaming = false
    public private(set) var isStopping = false
    public private(set) var isConfigured = false
    public private(set) var readAllowed = false
    public private(set) var isReturningToSource = false
    public private(set) var errorMessage: String?
    private(set) var activities: [UUID: PinkhaHanlinMessageActivity] = [:]

    @ObservationIgnored private let host: any PinkhaHanlinPresentationHost
    @ObservationIgnored private let conversationPersistence: PinkhaHanlinConversationPersistence?
    @ObservationIgnored public let appearance: PinkhaHanlinAppearance
    @ObservationIgnored private let hooks: PinkhaHanlinPresentationHooks
    @ObservationIgnored private weak var controller: PinkhaHanlinChatController?
    @ObservationIgnored private var embeddedMount: PinkhaHanlinEmbeddedMount?
    @ObservationIgnored private weak var sourceWindow: UIWindow?
    @ObservationIgnored private var validatingNativeMount = false
    @ObservationIgnored private weak var scene: UIWindowScene?
    @ObservationIgnored private var agent: HanlinAgentSession?
    @ObservationIgnored private var modelReference: HanlinModelReference?
    public private(set) var applicationCatalog: HanlinApplicationContext?
    public private(set) var selectedCatalogModel: HanlinApplicationModel?
    public private(set) var isPreparingModel = false
    @ObservationIgnored private var catalogSelectionGeneration = UUID()
    @ObservationIgnored private var catalogSelectionTask: Task<Void, Never>?
    @ObservationIgnored private var preparingRunModel = false
    @ObservationIgnored private var running: Task<Void, Never>?
    @ObservationIgnored private var stopping: Task<Void, Never>?
    @ObservationIgnored private var currentRunID: UUID?
    @ObservationIgnored private var currentSaveMessageID: UUID?
    private var messageSaveIntents: PinkhaHanlinMessageSaveIntents
    private var completedMessageOrigins: [UUID: HanlinHostInteractionOrigin] = [:]
    private var receiptState: PinkhaHanlinReceiptPresentationState
    private var requiresReconciliation: Bool { receiptState.requiresReconciliation }
    @ObservationIgnored private var closing: Task<Void, Never>?
    @ObservationIgnored private var closed = false
    #if DEBUG && targetEnvironment(simulator)
    @ObservationIgnored private var saveAcceptanceDriver: PinkhaHanlinSaveMessageAcceptanceDriver?
    @ObservationIgnored private var saveAcceptancePreparationPending = false
    @ObservationIgnored private var saveAcceptancePreparationTask: Task<Void, Never>?
    #endif
    private let speech = PinkhaHanlinMessageSpeech()
    @ObservationIgnored public private(set) var returnReceipt: PinkhaHanlinNavigationHandoff?

    private var canStartRun: Bool {
        isConfigured && !closed && !isStreaming && !isStopping && !isPreparingModel && receiptState.permitsNewRun
            && currentRunID == nil
    }
    public var canSend: Bool {
        canStartRun && !draft.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            && draft.utf8.count <= 32_768 && messages.count <= 254
    }
    public var canModifyTranscript: Bool {
        !closed && !isStreaming && !isStopping && currentRunID == nil
    }
    public var hasSource: Bool { session.context.objectReference != nil }

    /// Presentation of the original owned run, including its Stop/drain. Merely
    /// opening a chat or configuring a model never claims local activity.
    var hasActiveLocalRun: Bool {
        guard !closed, agent != nil, currentRunID != nil, isStreaming || isStopping else { return false }
        do {
            try validateInstallation(for: session)
            return true
        } catch { return false }
    }

    public convenience init(host: any PinkhaHanlinPresentationHost, presenter: UIViewController,
                appearance: PinkhaHanlinAppearance = .system,
                hooks: PinkhaHanlinPresentationHooks = .init()) throws {
        try self.init(host: host, presenter: presenter, appearance: appearance, hooks: hooks,
                      conversationPersistence: nil)
    }

    public init(host: any PinkhaHanlinPresentationHost, presenter: UIViewController,
                appearance: PinkhaHanlinAppearance = .system,
                hooks: PinkhaHanlinPresentationHooks = .init(),
                conversationPersistence: PinkhaHanlinConversationPersistence?) throws {
        do {
            try host.validateOriginalSource()
            try conversationPersistence?.validate(for: host.session)
            // The supplied factory/validator may synchronously retire the native
            // source. Never register a presentation under that stale authority.
            try host.validateOriginalSource()
        } catch {
            conversationPersistence?.revoke()
            throw error
        }
        self.conversationPersistence = conversationPersistence
        self.host = host
        self.session = host.session
        self.receiptState = .init(session: host.session)
        self.messageSaveIntents = .init(session: host.session)
        self.scene = presenter.viewIfLoaded?.window?.windowScene
        self.sourceWindow = presenter.viewIfLoaded?.window
        self.appearance = appearance
        self.hooks = hooks
        do { try PinkhaHanlinAccountOwner.shared.register(self) }
        catch { conversationPersistence?.revoke(); throw error }
        host.observeInvalidation { [weak self] in
            guard let self else { return }
            self.hooks.invalidated(self.session.id, "nativeAuthorityChanged")
            self.invalidate()
        }
    }

    public func didMount(_ controller: PinkhaHanlinChatController) {
        guard !closed else {
            if embeddedMount == nil { controller.dismiss(animated: false) }
            else { embeddedMount?.retire() }
            return
        }
        guard controller.presentation === self, self.controller == nil || self.controller === controller else {
            invalidate()
            return
        }
        self.controller = controller
        do {
            try host.install(self, controller: controller)
            hooks.didMount(self, controller)
        }
        catch { invalidate() }
    }

    /// One explicit containment mode, fixed before the first native mount.
    /// The canonical host/session and every native source guard remain in place.
    func prepareEmbeddedMount(controller: PinkhaHanlinChatController, parent: UIViewController,
                              scopeID: UUID, validateScope: @escaping @MainActor () throws -> Void,
                              requestClose: @escaping @MainActor () -> Void) throws {
        guard !closed, self.controller == nil, embeddedMount == nil,
              controller.presentation === self, scene != nil else { throw HanlinHostError.staleContext }
        let mount = try PinkhaHanlinEmbeddedMount(scopeID: scopeID, parent: parent, child: controller,
            validateScope: validateScope, requestClose: requestClose)
        embeddedMount = mount
        self.controller = controller
    }

    func validateNativeMount(_ controller: PinkhaHanlinChatController) throws {
        guard !closed, !validatingNativeMount, controller.presentation === self, self.controller === controller,
              let scene else { throw HanlinHostError.staleContext }
        validatingNativeMount = true
        defer { validatingNativeMount = false }
        if let embeddedMount {
            guard let sourceWindow else { throw HanlinHostError.staleContext }
            try embeddedMount.validate(child: controller, scene: scene, window: sourceWindow)
        } else {
            guard controller.presentingViewController != nil else { throw HanlinHostError.staleContext }
        }
    }

    func embeddedChildDidDetach(_ controller: PinkhaHanlinChatController) {
        guard self.controller === controller else { return }
        embeddedMount?.didDetach()
    }

    func embeddedSurfaceDidDismiss(_ controller: PinkhaHanlinChatController) {
        guard self.controller === controller else { return }
        embeddedMount?.containingSurfaceDidDismiss()
    }

    /// Validate the retained original source independently of UI containment.
    /// Used to compose a mount; all tool entry points still use their full
    /// original source, mount, consent, catalog and operation checks.
    public func validateOriginalSource() throws {
        guard !closed, PinkhaHanlinAccountOwner.shared.owns(self),
              PinkhaHanlinAccountOwner.shared.isAvailable(namespace: session.context.namespace) else {
            throw HanlinHostError.staleContext
        }
        try host.validateOriginalSource()
    }

    /// Attach to the original host catalog before its first mounted session.
    /// This does not grant read consent; the original router rechecks it on
    /// every contributor call and retains its existing call/receipt ledger.
    public func installReadOnlyTorah(_ installation: PinkhaHanlinTorahInstallation) throws {
        guard controller == nil, agent == nil else { throw HanlinHostError.staleContext }
        try validateOriginalSource()
        try host.installReadOnlyTorah(installation)
    }

    public func validateInstallation(for session: HanlinHostSession) throws {
        guard !closed, self.session == session,
              PinkhaHanlinAccountOwner.shared.owns(self),
              PinkhaHanlinAccountOwner.shared.isAvailable(namespace: session.context.namespace),
              let scene, let controller, controller.presentation === self,
              controller.hasValidNativeMount,
              controller.viewIfLoaded?.window?.windowScene === scene,
              scene.activationState == .foregroundActive,
              !controller.isBeingDismissed else { throw HanlinHostError.staleContext }
    }

    public var canSelectCatalogModel: Bool {
        !closed && !isStreaming && !isStopping && !isPreparingModel
            && currentRunID == nil && receiptState.permitsNewRun
    }

    /// Catalog ownership is application-scoped. The actual native session remains
    /// account/engine/Space-scoped and is checked before opening a settings surface.
    public func prepareModelCatalog() {
        guard canSelectCatalogModel else { return }
        #if DEBUG && targetEnvironment(simulator)
        guard saveAcceptanceDriver == nil, !saveAcceptancePreparationPending else { return }
        #endif
        do {
            try validateInstallation(for: session)
            applicationCatalog = try PinkhaHanlinApplicationCatalog.shared.context()
            errorMessage = nil
        } catch {
            errorMessage = PinkhaHanlinStrings.configurationFailed
        }
    }

    public func selectCatalogModel(_ selected: HanlinApplicationModel) {
        guard canSelectCatalogModel, let catalog = applicationCatalog else { return }
        #if DEBUG && targetEnvironment(simulator)
        guard saveAcceptanceDriver == nil, !saveAcceptancePreparationPending else { return }
        #endif
        do { try validateInstallation(for: session) }
        catch { errorMessage = PinkhaHanlinStrings.configurationFailed; return }
        let generation = UUID()
        catalogSelectionGeneration = generation
        isPreparingModel = true
        catalogSelectionTask = Task { @MainActor [weak self] in
            guard let self else { return }
            defer {
                if self.catalogSelectionGeneration == generation {
                    self.isPreparingModel = false
                    self.catalogSelectionTask = nil
                }
            }
            do {
                let prepared = try await catalog.prepareModelForHost(selected.id) { [weak self] in
                    guard let self, self.catalogSelectionGeneration == generation,
                          !self.closed, !self.isStopping else { throw HanlinHostError.staleContext }
                    try self.validateInstallation(for: self.session)
                }
                try Task.checkCancellation()
                guard !self.closed, self.catalogSelectionGeneration == generation,
                      !self.isStreaming, !self.isStopping, self.currentRunID == nil else {
                    throw HanlinHostError.staleContext
                }
                if let agent = self.agent {
                    try agent.selectModelEngineForNextRun(prepared.engine)
                    self.modelReference = prepared.reference
                } else {
                    try self.install(engine: prepared.engine, modelReference: prepared.reference)
                }
                self.selectedCatalogModel = prepared.model
                self.errorMessage = nil
            } catch {
                if !self.closed, self.catalogSelectionGeneration == generation {
                    self.errorMessage = PinkhaHanlinStrings.configurationFailed
                }
            }
        }
    }

    /// Credentials are supplied explicitly by the user and live only inside this presentation's
    /// canonical engine. No Keychain/AppGroup discovery, request logging or cross-app credential read.
    public func configure(endpoint: String, model: String, credential: String) {
        guard !closed, !isConfigured, !isStreaming, !isPreparingModel else { return }
        #if DEBUG && targetEnvironment(simulator)
        guard saveAcceptanceDriver == nil, !saveAcceptancePreparationPending else { return }
        #endif
        do {
            try validateInstallation(for: session)
            let configuration = try PinkhaHanlinModelConfiguration.make(endpoint: endpoint, model: model, credential: credential)
            let engine = try HanlinAISDKAgentEngine(configuration: configuration,
                fetch: HanlinAISDKProviderFactory.makeFetch(sessionConfiguration: .ephemeral))
            try install(configuration: configuration, engine: engine)
        } catch {
            errorMessage = PinkhaHanlinStrings.configurationFailed
        }
    }

    private func install(configuration: HanlinChatModelConfiguration, engine: HanlinAISDKAgentEngine) throws {
        try install(engine: engine,
                    modelReference: .init(provider: HanlinAISDKProviderFactory.descriptor(for: configuration).kind.rawValue,
                                          modelID: configuration.baseModelID))
    }

    private func install(engine: HanlinAISDKAgentEngine, modelReference: HanlinModelReference) throws {
        guard !closed, !isConfigured, !isStreaming, !isStopping, agent == nil else { throw HanlinHostError.staleContext }
        try validateInstallation(for: session)
        let agent = HanlinAgentSession(identity: session, host: host.integration, engine: engine,
            store: conversationPersistence?.store ?? HanlinInMemoryConversationStore())
        agent.onHostResult = { [weak self] event in self?.receive(event) }
        agent.onSessionInvalidated = { [weak self] _ in self?.invalidate() }
        self.agent = agent
        self.modelReference = modelReference
        isConfigured = true
        errorMessage = nil
    }

    #if DEBUG && targetEnvironment(simulator)
    func hasSaveMessageAcceptanceDriver(for fixture: PinkhaHanlinSaveMessageAcceptanceFixture) throws -> Bool {
        guard let saveAcceptanceDriver else { return false }
        guard saveAcceptanceDriver.matches(fixture: fixture, session: session) else { throw HanlinHostError.staleContext }
        return true
    }
    var saveMessageAcceptanceRequiresReconciliation: Bool { requiresReconciliation }
    /// A mounted Heart preparation may await an original native read before
    /// installing the controlled model transport. This grants no capability.
    public func holdSaveMessageAcceptancePreparation() throws {
        guard saveAcceptanceDriver == nil, !saveAcceptancePreparationPending,
              !closed, !isConfigured, !isStreaming, messages.isEmpty else { throw HanlinHostError.staleContext }
        try validateInstallation(for: session)
        saveAcceptancePreparationPending = true
    }
    public func ownSaveMessageAcceptancePreparation(_ task: Task<Void, Never>) throws {
        guard saveAcceptancePreparationPending, saveAcceptancePreparationTask == nil, !closed else {
            throw HanlinHostError.staleContext
        }
        saveAcceptancePreparationTask = task
    }
    func installSaveMessageAcceptanceDriver(_ driver: PinkhaHanlinSaveMessageAcceptanceDriver) throws {
        guard saveAcceptanceDriver == nil, !closed, !isConfigured, !isStreaming, messages.isEmpty else {
            throw HanlinHostError.staleContext
        }
        try validateInstallation(for: session)
        saveAcceptanceDriver = driver
        saveAcceptancePreparationPending = false
    }
    func installSaveMessageAcceptanceEngine(configuration: HanlinChatModelConfiguration,
                                           engine: HanlinAISDKAgentEngine) throws {
        guard saveAcceptanceDriver != nil else { throw HanlinHostError.denied }
        try install(configuration: configuration, engine: engine)
    }
    #endif

    public func requestContextReadConsent() {
        guard !closed, !isStreaming, !isStopping, hasSource else { return }
        Task { @MainActor [weak self] in
            guard let self else { return }
            do {
                try await self.host.requestContextReadConsent()
                try self.validateInstallation(for: self.session)
                self.readAllowed = true
                self.errorMessage = nil
            } catch {
                if !self.closed { self.errorMessage = PinkhaHanlinStrings.contextNotShared }
            }
        }
    }

    public func send() {
        guard canSend else { return }
        let prompt = draft
        draft = ""
        messages.append(.user(prompt))
        startRun()
    }

    /// A UI action is bound to an actual message in this mounted, account-owned
    /// presentation. An old menu/preview cannot act after account or source loss.
    public func canAccessMessage(_ id: UUID) -> Bool {
        !closed && messages.contains(where: { $0.id == id })
            && (try? validateInstallation(for: session)) != nil
    }

    @discardableResult
    public func copyMessage(_ id: UUID, selection: String? = nil) -> Bool {
        guard canAccessMessage(id), let message = messages.first(where: { $0.id == id }) else { return false }
        // Selection text is emitted by the original Markdown selection surface.
        // It remains local and is never treated as a command or tool permission.
        UIPasteboard.general.string = selection ?? message.content
        return true
    }

    public func isSpeaking(_ id: UUID) -> Bool { speech.messageID == id }

    public func speak(_ id: UUID) {
        guard canAccessMessage(id), let message = messages.first(where: { $0.id == id }) else { return }
        speech.toggle(messageID: id, text: message.content,
                      localeIdentifier: session.context.localeIdentifier)
    }

    public func deleteMessage(_ id: UUID) {
        guard canModifyTranscript, canAccessMessage(id) else { return }
        if speech.messageID == id { speech.stop() }
        messages.removeAll { $0.id == id }
        activities[id] = nil
        retireMessageOrigin(id)
        // Native effect receipts and the unresolved-write barrier are not
        // deleted with a transcript row and never imply native rollback.
    }

    public func canRepeatResponse(_ id: UUID) -> Bool {
        guard canStartRun, canAccessMessage(id), let last = messages.last,
              last.id == id, last.role == "assistant" else { return false }
        return messages.dropLast().last?.role == "user"
    }

    public func canContinueResponse(_ id: UUID) -> Bool {
        canRepeatResponse(id) && messages.count <= 254 && messages.last?.content.isEmpty == false
    }

    public func retryMessage(_ id: UUID) {
        guard canRepeatResponse(id) else { return }
        if speech.messageID == id { speech.stop() }
        messages.removeLast()
        activities[id] = nil
        retireMessageOrigin(id)
        // This explicit user action uses the same SDK and fresh native consent.
        // It never repeats an uncertain operation, and it preserves the draft.
        startRun()
    }

    public func continueResponse(_ id: UUID) {
        guard canContinueResponse(id) else { return }
        messages.append(.user(PinkhaHanlinStrings.continuePrompt))
        startRun()
    }

    func openSource(_ source: HanlinSourceReference, messageID: UUID) {
        guard canAccessMessage(messageID), let sourceURL = source.url,
              activities[messageID]?.sources.contains(source) == true else { return }
        UIApplication.shared.open(sourceURL)
    }

    public func hasMessageSaveAction(_ id: UUID) -> Bool {
        guard canAccessMessage(id), completedMessageOrigins[id] != nil,
              let message = messages.first(where: { $0.id == id }), message.role == "assistant",
              !message.content.isEmpty,
              message.content.utf8.count <= PinkhaHanlinSaveMessagePlan.maximumMarkdownUTF8Bytes else { return false }
        return messageSaveIntents.intent(for: id) != nil || messageSaveIntents.canReserve(messageID: id)
    }

    public func canSaveMessage(_ id: UUID) -> Bool {
        canStartRun && hasMessageSaveAction(id) && messageSaveIntents.canReserve(messageID: id)
    }

    public func isMessageSaved(_ id: UUID) -> Bool {
        messageSaveIntents.intent(for: id)?.status == .committed
    }

    public func isRespondingToMessage(_ id: UUID) -> Bool {
        currentSaveMessageID == nil && (isStreaming || isStopping) && messages.last?.id == id
    }

    /// The original shared Hanlin message action enters the SAME SDK session.
    /// Its completed message provenance does not bypass the original catalog,
    /// native confirmation, one-use approval, protected journal or worker drain.
    public func saveMessage(_ id: UUID) {
        guard canSaveMessage(id), let origin = completedMessageOrigins[id], let agent,
              let message = messages.first(where: { $0.id == id }) else { return }
        do {
            try validateInstallation(for: session)
            let title = PinkhaHanlinStrings.savedMessageTitle
            let intent = try messageSaveIntents.reserve(origin: origin, title: title, markdown: message.content)
            let request = try intent.request(title: title, markdown: message.content)
            let arguments = String(decoding: try request.arguments.canonicalJSONData(), as: UTF8.self)
            let runID = UUID()
            currentRunID = runID
            currentSaveMessageID = id
            isStreaming = true
            errorMessage = nil
            running = Task { @MainActor [weak self] in
                guard let self, !self.closed, self.currentRunID == runID else { return }
                defer {
                    self.messageSaveIntents.finishWithoutReceipt(messageID: id, requestID: intent.requestID)
                    if self.currentRunID == runID {
                        self.isStreaming = false
                        self.running = nil
                        if !self.isStopping {
                            self.currentRunID = nil
                            self.currentSaveMessageID = nil
                        }
                    }
                    #if DEBUG && targetEnvironment(simulator)
                    if let finished = self.messageSaveIntents.intent(for: id), finished.requestID == intent.requestID {
                        self.saveAcceptanceDriver?.consumerFinished(finished)
                    }
                    #endif
                }
                do {
                    try Task.checkCancellation()
                    try self.validateInstallation(for: self.session)
                    guard self.completedMessageOrigins[id] == origin,
                          self.messages.first(where: { $0.id == id })?.content.utf8.elementsEqual(message.content.utf8) == true else {
                        throw HanlinHostError.staleContext
                    }
                    let output = try await agent.executePresentationTool(request,
                        alias: PinkhaHanlinSaveMessagePlan.alias, argumentsJSON: arguments,
                        presentationReference: "anytype.hanlin.save-message@1",
                        onStarted: { [weak self] event in
                            guard let self, !self.closed, !self.isStopping,
                                  self.currentRunID == runID, event.session == self.session,
                                  event.interactionOrigin == origin else { throw HanlinHostError.cancelled }
                            try Task.checkCancellation()
                            try self.validateInstallation(for: self.session)
                            try self.messageSaveIntents.bindExecution(messageID: id,
                                requestID: intent.requestID, runID: event.runID)
                            #if DEBUG && targetEnvironment(simulator)
                            if let started = self.messageSaveIntents.intent(for: id) {
                                self.saveAcceptanceDriver?.started(started)
                            }
                            #endif
                        })
                    guard !self.closed, !self.isStopping, self.currentRunID == runID else { return }
                    try self.validateInstallation(for: self.session)
                    // Provider/model text is not displayed as a save receipt.
                    if output.isError || !self.isMessageSaved(id) {
                        self.errorMessage = self.requiresReconciliation
                            ? PinkhaHanlinStrings.uncertain : PinkhaHanlinStrings.requestFailed
                    }
                } catch {
                    guard !self.closed, !self.isStopping, self.currentRunID == runID else { return }
                    if (error as? HanlinHostError) == .unresolvedWrite { self.receiptState.requireReconciliation() }
                    do {
                        let result = try await agent.cancelCurrentRun()
                        if result?.requiresReconciliation == true { self.receiptState.requireReconciliation() }
                    } catch { self.receiptState.requireReconciliation() }
                    guard !self.closed, !self.isStopping, self.currentRunID == runID else { return }
                    self.errorMessage = self.requiresReconciliation
                        ? PinkhaHanlinStrings.uncertain : PinkhaHanlinStrings.requestFailed
                }
            }
        } catch { errorMessage = PinkhaHanlinStrings.requestFailed }
    }

    private func retireMessageOrigin(_ id: UUID) {
        if let origin = completedMessageOrigins.removeValue(forKey: id) { agent?.revokeInteraction(origin) }
        // The bounded attempted-ID ledger deliberately survives row deletion.
    }

    private func admitCompletedMessageSave(_ id: UUID, consumerRunID: UUID, agent: HanlinAgentSession) async {
        guard !closed, !isStopping, currentRunID == consumerRunID,
              completedMessageOrigins.count < 256,
              let message = messages.first(where: { $0.id == id }), message.role == "assistant",
              !message.content.isEmpty,
              message.content.utf8.count <= PinkhaHanlinSaveMessagePlan.maximumMarkdownUTF8Bytes,
              let originalRun = activities[id]?.run?.id else { return }
        do {
            guard await PinkhaHanlinOriginalMarkdownSavePlanner.supportsCompletedMessage(
                title: PinkhaHanlinStrings.savedMessageTitle, markdown: message.content) else { return }
            try Task.checkCancellation()
            try validateInstallation(for: session)
            guard !isStopping, currentRunID == consumerRunID,
                  messages.first(where: { $0.id == id })?.content.utf8.elementsEqual(message.content.utf8) == true,
                  activities[id]?.run?.id == originalRun else { return }
            let catalog = try await host.integration.catalog(for: session.context)
            try Task.checkCancellation()
            try validateInstallation(for: session)
            guard !isStopping, currentRunID == consumerRunID, catalog.context == session.context else { return }
            try catalog.validate()
            let expected = try PinkhaHanlinSaveMessageTool.make()
            guard catalog.tools.contains(where: {
                $0.route.alias == expected.route.alias &&
                $0.route.logicalToolID == expected.route.logicalToolID &&
                $0.route.descriptorRevision == expected.route.descriptorRevision &&
                $0.writeGuarantee == expected.writeGuarantee
            }) else { return }
            let origin = HanlinHostInteractionOrigin(session: session, runID: originalRun,
                messageID: id, partID: UUID())
            try agent.admitInlinePresentation(origin)
            completedMessageOrigins[id] = origin
            #if DEBUG && targetEnvironment(simulator)
            saveAcceptanceDriver?.admitted(origin: origin, markdown: message.content)
            #endif
        } catch {
            // A missing/unavailable save capability does not convert an already
            // completed model answer into a failed answer or confer authority.
        }
    }

    private func startRun() {
        guard canStartRun, messages.count < 256, let agent, let modelReference else { return }
        let history = messages.map { HanlinAISDKMessage(role: $0.role == "user" ? .user : .assistant, text: $0.content) }
        let answerID = UUID()
        let runID = UUID()
        currentRunID = runID
        messages.append(.init(id: answerID, role: "assistant", content: ""))
        activities[answerID] = .init(session: session, messageID: answerID)
        errorMessage = nil
        running = Task { @MainActor [weak self] in
            guard let self, !self.closed, self.currentRunID == runID else { return }
            self.isStreaming = true
            defer {
                if self.currentRunID == runID {
                    self.isStreaming = false
                    self.running = nil
                    if !self.isStopping { self.currentRunID = nil }
                }
            }
            do {
                try self.validateInstallation(for: self.session)
                var currentModelReference = modelReference
                var currentSystemPrompt: String?
                if let catalog = self.applicationCatalog, let selected = self.selectedCatalogModel {
                    self.preparingRunModel = true
                    defer { self.preparingRunModel = false }
                    let generation = self.catalogSelectionGeneration
                    let prepared = try await catalog.prepareModelForHost(selected.id) { [weak self] in
                        guard let self, !self.closed, !self.isStopping,
                              self.catalogSelectionGeneration == generation,
                              self.currentRunID == runID else { throw HanlinHostError.staleContext }
                        try self.validateInstallation(for: self.session)
                    }
                    try Task.checkCancellation()
                    guard !self.closed, !self.isStopping, self.currentRunID == runID,
                          self.catalogSelectionGeneration == generation else { throw HanlinHostError.staleContext }
                    try agent.selectModelEngineForNextRun(prepared.engine)
                    self.selectedCatalogModel = prepared.model
                    self.modelReference = prepared.reference
                    currentModelReference = prepared.reference
                    currentSystemPrompt = prepared.systemPrompt
                }
                let stream = try await agent.stream(messages: history, systemPrompt: currentSystemPrompt,
                    modelReference: currentModelReference,
                    maxSteps: 8, presentationReference: "anytype.hanlin@1")
                for try await event in stream {
                    try Task.checkCancellation()
                    try self.validateInstallation(for: event.session)
                    if !self.isStopping, self.currentRunID == runID {
                        guard var activity = self.activities[answerID] else { throw HanlinHostError.staleContext }
                        try activity.consume(event.event, session: event.session,
                                             runID: event.runID, sequence: event.sequence)
                        self.activities[answerID] = activity
                        if case .textDelta(let delta) = event.event,
                           let index = self.messages.firstIndex(where: { $0.id == answerID }) {
                            guard self.messages[index].content.utf8.count + delta.utf8.count <= 262_144 else {
                                throw HanlinHostError.outputLimitExceeded
                            }
                            self.messages[index].content += delta
                        }
                    }
                }
                if !self.closed, !self.isStopping, self.currentRunID == runID {
                    self.activities[answerID]?.finish(status: .completed)
                    await self.admitCompletedMessageSave(answerID, consumerRunID: runID, agent: agent)
                }
            } catch {
                // Provider errors may contain request details. Never log or expose them verbatim.
                if !self.closed, !self.isStopping, self.currentRunID == runID {
                    // A local projection/output limit can end the consumer before
                    // producer EOF. Retain the run fence until the original SDK
                    // and native workers have drained, just as the Stop path does.
                    if (error as? HanlinHostError) == .unresolvedWrite { self.receiptState.requireReconciliation() }
                    do {
                        let result = try await agent.cancelCurrentRun()
                        if result?.requiresReconciliation == true { self.receiptState.requireReconciliation() }
                    } catch {
                        self.receiptState.requireReconciliation()
                    }
                    guard !self.closed, !self.isStopping, self.currentRunID == runID else { return }
                    self.activities[answerID]?.finish(status: .failed)
                    self.errorMessage = self.requiresReconciliation
                        ? PinkhaHanlinStrings.uncertain : PinkhaHanlinStrings.requestFailed
                }
            }
        }
    }

    public func stop() {
        guard !closed, isStreaming, !isStopping, let agent, let runID = currentRunID else { return }
        isStopping = true
        errorMessage = nil
        let consumer = running
        let answerID = currentSaveMessageID == nil ? messages.last?.id : nil
        // executePresentationTool may still be awaiting original context before
        // reserving an SDK run. Cancel THAT caller too, then join it below; the
        // canonical dispatcher still owns every already-dispatched native write.
        if currentSaveMessageID != nil || preparingRunModel { consumer?.cancel() }
        stopping = Task { @MainActor [weak self] in
            guard let self else { return }
            do {
                let result = try await agent.cancelCurrentRun()
                await consumer?.value
                guard !self.closed, self.currentRunID == runID else { return }
                try self.validateInstallation(for: self.session)
                if result?.requiresReconciliation == true { self.receiptState.requireReconciliation() }
                if self.requiresReconciliation { self.errorMessage = PinkhaHanlinStrings.uncertain }
                #if DEBUG && targetEnvironment(simulator)
                self.saveAcceptanceDriver?.stopJoined(messageID: self.currentSaveMessageID, cancellation: result)
                #endif
            } catch {
                await consumer?.value
                guard !self.closed, self.currentRunID == runID else { return }
                // A failed metadata save or uncertain host outcome cannot silently
                // restore permission to retry the operation in this conversation.
                self.receiptState.requireReconciliation()
                self.errorMessage = PinkhaHanlinStrings.uncertain
                #if DEBUG && targetEnvironment(simulator)
                self.saveAcceptanceDriver?.stopFailed()
                #endif
            }
            guard !self.closed, self.currentRunID == runID else { return }
            if let answerID { self.activities[answerID]?.finish(status: .cancelled) }
            self.isStopping = false
            self.isStreaming = false
            self.running = nil
            self.stopping = nil
            self.currentRunID = nil
            self.currentSaveMessageID = nil
        }
        #if DEBUG && targetEnvironment(simulator)
        // Observe only after the real Stop task is retained, so an acceptance
        // failure can synchronously close and still join this same task.
        saveAcceptanceDriver?.stopRequested(messageID: currentSaveMessageID)
        #endif
    }

    private func receive(_ event: HanlinHostResultEvent) {
        guard !closed else { return }
        let appendDisplayLabel = receiptState.observe(event)
        let savedMessageID = messageSaveIntents.observe(event)
        #if DEBUG && targetEnvironment(simulator)
        if let savedMessageID { saveAcceptanceDriver?.observed(event, messageID: savedMessageID) }
        #else
        _ = savedMessageID
        #endif
        if requiresReconciliation { errorMessage = PinkhaHanlinStrings.uncertain }
        guard appendDisplayLabel else { return }
        // The presentation owns only safe outcome labels; payloads never enter a receipt log.
        switch event.result.effectState {
        case .confirmedCommitted: receiptMessages.append(PinkhaHanlinStrings.pageCreated)
        case .uncertain:
            receiptMessages.append(PinkhaHanlinStrings.uncertain)
        case .notDispatched: receiptMessages.append(PinkhaHanlinStrings.notDispatched)
        case .confirmedNoEffect:
            if case .completed = event.result.result.outcome { receiptMessages.append(PinkhaHanlinStrings.contextRead) }
            else { receiptMessages.append(PinkhaHanlinStrings.requestFailed) }
        }
    }

    /// The native Return action completes its queued request before closing the SDK session.
    /// The later UI receipt is never delivered as a response to that invalidated SDK session.
    public func returnToSource() {
        guard !closed, !isReturningToSource, let object = session.context.objectReference else { return }
        isReturningToSource = true
        Task { @MainActor [weak self] in
            guard let self else { return }
            do {
                try validateInstallation(for: session)
                let selection = session.context.selectionReferences
                let destination = HanlinHostDestination(context: session.context, objectReference: object,
                    blockReference: selection.count == 1 ? selection.first : nil)
                let queued = try await host.integration.open(destination)
                guard case .queued = queued else { throw HanlinHostError.resultMismatch }
                try validateInstallation(for: session)
                guard let controller else { throw HanlinHostError.staleContext }
                let handoff = try host.makeReturnHandoff(destination, controller: controller)
                returnReceipt = handoff
                close { _ = try? handoff.acknowledgeMounted() }
            } catch {
                guard !closed else { return }
                isReturningToSource = false
                errorMessage = PinkhaHanlinStrings.returnFailed
            }
        }
    }

    public func invalidate() {
        close(completion: nil)
    }

    /// UI owners await SDK/host cancellation before draining the native session.
    /// Already dispatched native writes remain owned by that session until their
    /// original-scope receipts settle; cancellation never claims rollback.
    public func revokeAndDrain() async {
        close(completion: nil)
        await closing?.value
    }

    /// A successor requires both the original native receipt barrier and the
    /// canonical SDK persistence barrier. Ordinary dismissal still uses the
    /// existing nonthrowing API; it never serves as a handoff receipt.
    public func revokeAndDrainForHandoff() async throws {
        close(completion: nil)
        guard let closing else { throw HanlinHostError.unresolvedWrite }
        await closing.value
        try await host.invalidateAndDrainForHandoff()
        guard !receiptState.requiresReconciliation else { throw HanlinHostError.unresolvedWrite }
    }

    /// UIKit/its coordinator has already started dismissing this owned host.
    /// Revoke synchronously before any queued Allow action without another dismiss.
    public func observedInvalidation(_ cause: String) {
        hooks.invalidated(session.id, cause)
    }

    public func ownerWillDisappear() {
        close(completion: nil, dismissController: false)
    }

    private func close(completion: (@MainActor @Sendable () -> Void)?, dismissController: Bool = true) {
        guard !closed else { return }
        hooks.invalidated(session.id, "explicitCloseOrOwner")
        closed = true
        conversationPersistence?.revoke()
        catalogSelectionGeneration = UUID()
        let modelPreparation = catalogSelectionTask
        modelPreparation?.cancel()
        catalogSelectionTask = nil
        isPreparingModel = false
        selectedCatalogModel = nil
        applicationCatalog = nil
        preparingRunModel = false
        #if DEBUG && targetEnvironment(simulator)
        let saveAcceptance = saveAcceptanceDriver
        let savePreparation = saveAcceptancePreparationTask
        saveAcceptance?.invalidate()
        savePreparation?.cancel()
        saveAcceptanceDriver = nil
        saveAcceptancePreparationTask = nil
        #endif
        host.revokePresentation()
        let consumer = running
        let stop = stopping
        consumer?.cancel()
        currentRunID = nil
        isStreaming = false
        isStopping = false
        let agent = agent
        self.agent = nil
        speech.stop()
        modelReference = nil
        draft = ""
        messages.removeAll()
        activities.removeAll()
        completedMessageOrigins.removeAll()
        messageSaveIntents = .init(session: session)
        currentSaveMessageID = nil
        receiptMessages.removeAll()
        isConfigured = false
        if let embeddedMount {
            embeddedMount.retire()
            if dismissController { embeddedMount.close(completion: completion) }
        } else if dismissController {
            controller?.dismiss(animated: true, completion: completion)
        }
        closing = Task { [host] in
            // Account/engine closure must still find and join this retiring owner.
            defer {
                let owner = PinkhaHanlinAccountOwner.shared
                if owner.owns(self) { owner.unregister(self.session.id) }
            }
            await agent?.invalidate()
            await host.invalidate()
            // A close during Stop joins the same original stream/persistence
            // boundary before the account owner may release this presentation.
            await stop?.value
            await consumer?.value
            await modelPreparation?.value
            #if DEBUG && targetEnvironment(simulator)
            await savePreparation?.value
            await saveAcceptance?.drain()
            #endif
            // Consumer EOF is not the SDK producer's final persistence barrier.
            do { try await agent?.invalidateAndDrain() }
            catch {
                // A failed canonical write never restores permission to retry.
                self.receiptState.requireReconciliation()
                self.errorMessage = PinkhaHanlinStrings.uncertain
            }
        }
    }
}

public enum PinkhaHanlinModelConfiguration {
    public static func make(endpoint: String, model: String, credential: String) throws -> HanlinChatModelConfiguration {
        let model = model.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let url = URL(string: endpoint.trimmingCharacters(in: .whitespacesAndNewlines)),
              url.scheme == "https", let hostname = url.host, !hostname.isEmpty,
              url.user == nil, url.password == nil, url.query == nil, url.fragment == nil,
              !model.isEmpty, model.utf8.count <= 128, !credential.isEmpty, credential.utf8.count <= 4_096 else {
            throw HanlinHostError.invalidArguments
        }
        return .init(modelID: model, company: "OPENAI", apiType: "OpenAI", endpoint: url,
                     apiKey: credential, supportsToolUse: true)
    }
}

#endif
