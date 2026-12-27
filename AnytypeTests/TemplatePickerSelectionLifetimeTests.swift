import XCTest
import Foundation
import UIKit
import SwiftUI
@preconcurrency import Combine
import Services
import AnytypeCore
import ProtobufMessages
import SwiftProtobuf
@testable import Anytype

@MainActor
final class TemplatePickerSelectionLifetimeTests: XCTestCase {
    func testInitialDefaultUsesItsCanonicalIdentity() async {
        let h = TemplateFixtureHarness(defaultID: "b")
        await h.ready()
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        XCTAssertEqual(h.model.selectedTab, 1)
        XCTAssertEqual(h.service.starts.map { $0.0 }, ["type"])
        XCTAssertEqual(h.service.starts.map { $0.1 }, ["space"])
        await h.stopAndAssert()
    }

    func testInitialEmptyEmissionDoesNotConsumeTheOriginalDefault() async {
        let h = TemplateFixtureHarness(defaultID: "b", initial: [])
        await h.ready()
        XCTAssertTrue(h.model.items.isEmpty)
        XCTAssertNil(h.model.selectedItem())
        XCTAssertEqual(h.output.closes, 0)
        await h.emit([templateFixtureObject("a"), templateFixtureObject("b")])
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        await h.stopAndAssert()
    }

    func testReorderedOriginalCatalogPreservesSelectedIdentity() async {
        let h = TemplateFixtureHarness(defaultID: "b")
        await h.ready()
        await h.emit([templateFixtureObject("b"), templateFixtureObject("a")])
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        XCTAssertEqual(h.model.selectedTab, 0)
        await h.stopAndAssert()
    }

    func testRemovedSelectionDoesNotApplyItsPositionalReplacement() async {
        let h = TemplateFixtureHarness(object: true, defaultID: "b")
        await h.ready()
        await h.emit([templateFixtureObject("a"), templateFixtureObject("c")])
        XCTAssertTrue(h.model.selectionIsUnavailable)
        XCTAssertEqual(h.model.selectedTab, -1)
        XCTAssertNil(h.model.selectedItem())
        h.model.onApplyButton()
        XCTAssertTrue(h.actions.calls.isEmpty)
        XCTAssertFalse(h.model.canApply)
        await h.stopAndAssert()
    }

    func testUnavailableSelectionRequiresAnExplicitCurrentChoice() async {
        let h = TemplateFixtureHarness(defaultID: "b")
        await h.ready()
        await h.emit([templateFixtureObject("c")])
        XCTAssertNil(h.model.selectedItem())
        h.model.chooseTemplate(TemplatePickerViewModel.TemplateID(templateFixtureObject("c")),
                               from: h.model.selectionSnapshot)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "c")
        XCTAssertFalse(h.model.selectionIsUnavailable)
        await h.stopAndAssert()
    }

    func testRetainedPageCallbackCannotSelectFromANewerCatalog() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let old = h.model.selectionSnapshot
        let retained = { h.model.chooseTemplate(TemplatePickerViewModel.TemplateID(templateFixtureObject("b")), from: old) }
        await h.emit([templateFixtureObject("b"), templateFixtureObject("a")])
        retained()
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertNotEqual(old, h.model.selectionSnapshot)
        await h.stopAndAssert()
    }

    func testForeignSpaceCatalogRetainsPreviewsButDisablesMutation() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        await h.emit([templateFixtureObject("a", space: "other-space")])
        XCTAssertEqual(h.model.items.map(\.templateId), ["a", "b"])
        XCTAssertFalse(h.model.catalogIsCurrent)
        XCTAssertFalse(h.model.canApply)
        XCTAssertNotNil(h.model.catalogNotice)
        await h.stopAndAssert()
    }

    func testDuplicateCanonicalTemplateIdentityIsRejected() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        await h.emit([templateFixtureObject("a"), templateFixtureObject("a")])
        XCTAssertFalse(h.model.catalogIsCurrent)
        XCTAssertEqual(h.output.renders.count, 1)
        XCTAssertEqual(h.model.items.count, 2)
        await h.stopAndAssert()
    }

    func testWrongTargetTypeAndArchivedRowsAreNotAccepted() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        await h.emit([templateFixtureObject("a", target: "other-type")])
        XCTAssertFalse(h.model.catalogIsCurrent)
        await h.emit([templateFixtureObject("a", archived: true)])
        XCTAssertFalse(h.model.catalogIsCurrent)
        await h.emit([templateFixtureObject("a", deleted: true)])
        XCTAssertFalse(h.model.catalogIsCurrent)
        XCTAssertTrue(h.actions.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testOriginalRendererMustReturnTheSameOrderedSourceRecords() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        h.output.transform = { $0.reversed() }
        await h.emit([templateFixtureObject("b"), templateFixtureObject("a")])
        XCTAssertFalse(h.model.catalogIsCurrent)
        XCTAssertEqual(h.model.items.map(\.templateId), ["a", "b"])
        XCTAssertNotNil(h.model.catalogNotice)
        await h.stopAndAssert()
    }

    func testRawUnicodeIdentitiesRemainDistinctAndDefaultIsExact() async {
        let composed = "\u{00E9}"
        let decomposed = "e\u{0301}"
        let h = TemplateFixtureHarness(defaultID: decomposed,
            initial: [templateFixtureObject(composed), templateFixtureObject(decomposed)])
        await h.ready()
        XCTAssertEqual(h.model.items.count, 2)
        XCTAssertNotEqual(h.model.items[0].id, h.model.items[1].id)
        XCTAssertEqual(Array(h.model.selectedItem()!.templateId.utf8), Array(decomposed.utf8))
        await h.stopAndAssert()
    }

    func testLegacyIndexAdapterBoundsChecksWithoutChangingTheChoice() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        h.model.selectedTab = -1
        h.model.selectedTab = Int.max
        h.model.selectedTab = 2
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        h.model.selectedTab = 1
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        await h.stopAndAssert()
    }

    func testDataOnlyTypeRouteKeepsReadonlyInspectionWithoutDocumentAuthority() async {
        let h = TemplateFixtureHarness(object: false)
        await h.ready()
        XCTAssertNil(h.document)
        XCTAssertFalse(h.model.showApplyButton)
        XCTAssertTrue(h.model.canChooseTemplate)
        XCTAssertTrue(h.model.canShowSettings)
        XCTAssertFalse(h.model.canApply)
        h.model.onApplyButton()
        XCTAssertTrue(h.actions.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testDataOnlyObjectRouteCannotManufactureDocumentAuthority() async {
        let h = TemplateFixtureHarness(object: true, documentProvided: false)
        await h.mount()
        h.startReader()
        _ = await templateEventually { h.returnedReaders == 1 }
        XCTAssertFalse(h.model.readerKey.mayRead)
        XCTAssertNotNil(h.model.contextNotice)
        XCTAssertTrue(h.service.starts.isEmpty)
        h.model.onApplyButton()
        XCTAssertTrue(h.actions.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testMissingTypeOrSpaceDoesNotStartAnOriginalSubscription() async {
        for h in [TemplateFixtureHarness(type: nil), TemplateFixtureHarness(space: "")] {
            await h.mount()
            h.startReader()
            _ = await templateEventually { h.returnedReaders == 1 }
            XCTAssertTrue(h.service.starts.isEmpty)
            XCTAssertFalse(h.model.readerKey.mayRead)
            XCTAssertNotNil(h.model.contextNotice)
            await h.stopAndAssert()
        }
    }

    func testReloadPreservesTheExactChoiceUntilTheNewOriginalEmission() async {
        let h = TemplateFixtureHarness(defaultID: "b")
        await h.ready()
        let old = h.model.readerKey
        h.model.reloadTemplates()
        XCTAssertNotEqual(h.model.readerKey, old)
        XCTAssertFalse(h.model.catalogIsCurrent)
        h.startReader()
        _ = await templateEventually { h.service.starts.count == 2 && h.model.catalogIsCurrent }
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        XCTAssertEqual(h.service.maximumNative, 1)
        await h.stopAndAssert()
    }

    func testReplacementWaitsForTheActualOriginalStopReturn() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        h.service.stopGate.manual = true
        h.startReader()
        _ = await templateEventually { h.service.stopGate.active == 1 }
        XCTAssertEqual(h.service.starts.count, 1)
        XCTAssertEqual(h.service.activeNative, 1)
        XCTAssertEqual(h.service.counter.active, 0)
        h.service.stopGate.manual = false
        h.service.stopGate.release()
        _ = await templateEventually { h.service.starts.count == 2 && h.service.counter.active == 1 }
        XCTAssertEqual(h.service.maximumNative, 1)
        XCTAssertEqual(h.service.counter.maximum, 1)
        await h.stopAndAssert()
    }

    func testTwoOverlappingReplacementInvocationsInstallOnlyTheLatestReader() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        h.service.stopGate.manual = true
        let key = h.model.readerKey
        h.startReader(key)
        _ = await templateEventually { h.service.stopGate.active == 1 }
        h.startReader(key)
        _ = await templateEventually { h.startedReaders == 3 && h.service.stopGate.active == 1 }
        XCTAssertEqual(h.returnedReaders, 0)
        XCTAssertEqual(h.service.starts.count, 1)
        h.service.stopGate.manual = false
        h.service.stopGate.release()
        _ = await templateEventually {
            h.service.starts.count == 2 && h.returnedReaders == 2 && h.service.counter.active == 1
        }
        XCTAssertEqual(h.service.maximumNative, 1)
        XCTAssertEqual(h.service.counter.maximum, 1)
        await h.stopAndAssert()
    }

    func testCancelledAwaiterStillDrainsUncancelledNativeStartAndStop() async {
        let h = TemplateFixtureHarness()
        await h.mount()
        h.service.startGate.manual = true
        let reader = h.startReader()
        _ = await templateEventually { h.service.startGate.active == 1 }
        reader.cancel()
        h.model.presentationDidDisappear()
        h.service.startGate.manual = false
        h.service.startGate.release()
        _ = await templateEventually { h.returnedReaders == 1 && h.service.activeNative == 0 }
        XCTAssertEqual(h.service.cancellationAtStart, [false])
        XCTAssertEqual(h.service.cancellationAtStop, [false])
        XCTAssertEqual(h.service.counter.started, 0)
        await h.stopAndAssert()
    }

    func testNaturalPublisherEndReportsReloadWithoutClaimingCatalogAuthority() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        h.service.finish()
        _ = await templateEventually { h.returnedReaders == 1 && h.service.activeNative == 0 }
        XCTAssertFalse(h.model.catalogIsCurrent)
        XCTAssertNotNil(h.model.catalogNotice)
        XCTAssertTrue(h.model.canReload)
        XCTAssertEqual(h.output.closes, 0)
        await h.stopAndAssert()
    }
}

enum TemplateFixtureError: Error { case rejected, unexpected }

@MainActor
func templateEventually(
    _ message: String = "Expected original consumer transition",
    file: StaticString = #filePath, line: UInt = #line,
    _ condition: @MainActor () -> Bool
) async -> Bool {
    for _ in 0..<500 {
        if condition() { return true }
        await Task.yield()
        try? await Task.sleep(nanoseconds: 2_000_000)
    }
    XCTFail(message, file: file, line: line)
    return false
}

func templateFixtureObject(
    _ id: String, space: String = "space", target: String = "type",
    archived: Bool = false, deleted: Bool = false
) -> ObjectDetails {
    ObjectDetails(id: id, values: [
        BundledPropertyKey.name.rawValue: Google_Protobuf_Value(stringValue: "תבנית " + id),
        BundledPropertyKey.spaceId.rawValue: Google_Protobuf_Value(stringValue: space),
        BundledPropertyKey.type.rawValue: Google_Protobuf_Value(stringValue: "template-type"),
        BundledPropertyKey.targetObjectType.rawValue: Google_Protobuf_Value(stringValue: target),
        BundledPropertyKey.isArchived.rawValue: Google_Protobuf_Value(boolValue: archived),
        BundledPropertyKey.isDeleted.rawValue: Google_Protobuf_Value(boolValue: deleted)
    ])
}

final class TemplateFixtureCounter: @unchecked Sendable {
    private let lock = NSLock()
    private var ids: Set<UUID> = []
    private var total = 0
    private var peak = 0
    var active: Int { lock.lock(); defer { lock.unlock() }; return ids.count }
    var started: Int { lock.lock(); defer { lock.unlock() }; return total }
    var maximum: Int { lock.lock(); defer { lock.unlock() }; return peak }
    func begin(_ id: UUID) {
        lock.lock(); defer { lock.unlock() }
        if ids.insert(id).inserted { total += 1; peak = max(peak, ids.count) }
    }
    func end(_ id: UUID) { lock.lock(); defer { lock.unlock() }; ids.remove(id) }
}

@MainActor
final class TemplateFixtureGate {
    var manual = false
    var error: Error?
    private(set) var entered = 0
    private(set) var active = 0
    private var waits: [CheckedContinuation<Void, Error>] = []
    func wait() async throws {
        entered += 1
        active += 1
        defer { active -= 1 }
        if let error { self.error = nil; throw error }
        if manual { try await withCheckedThrowingContinuation { waits.append($0) } }
    }
    func release(_ result: Result<Void, Error> = .success(())) {
        guard !waits.isEmpty else { XCTFail("No actual suspended original service invocation"); return }
        waits.removeFirst().resume(with: result)
    }
    func emergencyRelease() {
        let pending = waits
        waits.removeAll()
        pending.forEach { $0.resume(throwing: CancellationError()) }
    }
}

@MainActor
final class TemplateFixtureSubscription: TemplatesSubscriptionServiceProtocol {
    let counter = TemplateFixtureCounter()
    let startGate = TemplateFixtureGate()
    let stopGate = TemplateFixtureGate()
    private let subject: CurrentValueSubject<[ObjectDetails], Never>
    private(set) var starts: [(String, String)] = []
    private(set) var stops = 0
    private(set) var activeNative = 0
    private(set) var maximumNative = 0
    private(set) var cancellationAtStart: [Bool] = []
    private(set) var cancellationAtStop: [Bool] = []
    init(_ initial: [ObjectDetails]) { subject = CurrentValueSubject(initial) }
    func startSubscription(
        objectType: String, spaceId: String,
        update: (@Sendable ([ObjectDetails]) async -> Void)?
    ) async -> AnyPublisher<[ObjectDetails], Never> {
        XCTAssertNil(update, "The original modern consumer does not install a second legacy reader")
        starts.append((objectType, spaceId))
        activeNative += 1
        maximumNative = max(maximumNative, activeNative)
        cancellationAtStart.append(Task.isCancelled)
        try? await startGate.wait()
        let counter = counter
        return Deferred { [subject] in
            let id = UUID()
            return subject.handleEvents(
                receiveSubscription: { _ in counter.begin(id) },
                receiveCompletion: { _ in counter.end(id) },
                receiveCancel: { counter.end(id) }
            )
        }.eraseToAnyPublisher()
    }
    func stopSubscription() async {
        stops += 1
        cancellationAtStop.append(Task.isCancelled)
        try? await stopGate.wait()
        activeNative -= 1
    }
    func emit(_ values: [ObjectDetails]) { subject.send(values) }
    func finish() { subject.send(completion: .finished) }
}

/// Only the existing BaseDocument protocol is supplied. These unused
/// requirements fail loudly if this consumer grows a new document dependency.
final class TemplateFixtureDocument: BaseDocumentProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var object = "document"
    private var space = "space"
    private var opened = true
    private var allowed = true
    private var value: ObjectDetails? = ObjectDetails(id: "document", values: [
        BundledPropertyKey.spaceId.rawValue: Google_Protobuf_Value(stringValue: "space"),
        BundledPropertyKey.type.rawValue: Google_Protobuf_Value(stringValue: "type")
    ])
    private let events = PassthroughSubject<[BaseDocumentUpdate], Never>()
    let detailsStorage = ObjectDetailsStorage()
    var objectId: String { lock.lock(); defer { lock.unlock() }; return object }
    var spaceId: String { lock.lock(); defer { lock.unlock() }; return space }
    var isOpened: Bool { lock.lock(); defer { lock.unlock() }; return opened }
    var details: ObjectDetails? { lock.lock(); defer { lock.unlock() }; return value }
    var permissions: ObjectPermissions {
        lock.lock(); defer { lock.unlock() }
        var result = ObjectPermissions()
        result.canApplyTemplates = allowed
        return result
    }
    var isLocked: Bool { false }
    var isEmpty: Bool { true }
    var mode: DocumentMode { .handling }
    var syncStatus: SpaceSyncStatus? { nil }
    var children: [BlockInformation] { [] }
    var infoContainer: any InfoContainerProtocol {
        fatalError("Template picker must not request editor information from this protocol probe")
    }
    var parsedProperties: ParsedProperties {
        fatalError("Template picker must not parse document properties")
    }
    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> { events.eraseToAnyPublisher() }
    func subscibeFor(update: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        syncPublisher
    }
    func setPermission(_ value: Bool, notify: Bool = true) {
        lock.lock(); allowed = value; lock.unlock()
        if notify { events.send([]) }
    }
    func setOpened(_ value: Bool, notify: Bool = true) {
        lock.lock(); opened = value; lock.unlock()
        if notify { events.send([]) }
    }
    func replace(object: String = "document", space: String = "space", type: String = "type") {
        lock.lock()
        self.object = object
        self.space = space
        value = ObjectDetails(id: object, values: [
            BundledPropertyKey.spaceId.rawValue: Google_Protobuf_Value(stringValue: space),
            BundledPropertyKey.type.rawValue: Google_Protobuf_Value(stringValue: type)
        ])
        lock.unlock()
        events.send([])
    }
    @MainActor func open() async throws { setOpened(true) }
    @MainActor func update() async throws { events.send([]) }
    @MainActor func close() async throws { setOpened(false) }
}

@MainActor
final class TemplateFixtureActions: ObjectActionsServiceProtocol {
    let gate = TemplateFixtureGate()
    private(set) var calls: [(object: String, template: String)] = []
    private(set) var cancellation: [Bool] = []
    func applyTemplate(objectId: String, templateId: String) async throws {
        calls.append((objectId, templateId))
        cancellation.append(Task.isCancelled)
        defer { cancellation.append(Task.isCancelled) }
        try await gate.wait()
    }
    private func unexpected() throws -> Never {
        XCTFail("Template consumer invoked an unrelated original service operation")
        throw TemplateFixtureError.unexpected
    }
    func createObject(name: String, typeUniqueKey: ObjectTypeUniqueKey,
        shouldDeleteEmptyObject: Bool, shouldSelectType: Bool, shouldSelectTemplate: Bool,
        spaceId: String, origin: ObjectOrigin, templateId: String?,
        createdInContext: String, createdInContextRef: String,
        additionalDetails: [BundledDetails]) async throws -> ObjectDetails { try unexpected() }
    func delete(objectIds: [String]) async throws { try unexpected() }
    func setArchive(objectIds: [String], _ isArchived: Bool) async throws { try unexpected() }
    func setPin(objectIds: [String], _ isPinned: Bool) async throws { try unexpected() }
    func setLocked(_ isLocked: Bool, objectId: String) async throws { try unexpected() }
    func updateLayout(contextID: String, value: Int) async throws { try unexpected() }
    func duplicate(objectId: String) async throws -> String { try unexpected() }
    func updateBundledDetails(contextID: String, details: [BundledDetails]) async throws { try unexpected() }
    func updateDetails(contextId: String, relationKey: String, value: DataviewGroupValue) async throws { try unexpected() }
    func setInternalFlags(contextId: String, internalFlags: [Int]) async throws { try unexpected() }
    func addObjectsToCollection(contextId: String, objectIds: [String]) async throws { try unexpected() }
    func setObjectType(objectId: String, typeUniqueKey: ObjectTypeUniqueKey) async throws { try unexpected() }
    func setObjectSetType(objectId: String) async throws { try unexpected() }
    func setObjectCollectionType(objectId: String) async throws { try unexpected() }
    func setSource(objectId: String, source: [String]) async throws { try unexpected() }
    func undo(objectId: String) async throws { try unexpected() }
    func redo(objectId: String) async throws { try unexpected() }
    func move(dashboadId: String, blockId: String, dropPositionblockId: String,
        position: Anytype_Model_Block.Position) async throws { try unexpected() }
    func createSet(name: String, iconEmoji: Emoji?, setOfObjectType: String,
        spaceId: String) async throws -> ObjectDetails { try unexpected() }
}

@MainActor
final class TemplateFixtureOutput: TemplatePickerViewModuleOutput {
    var transform: (([ObjectDetails]) -> [ObjectDetails])?
    var reenter: (() -> Void)?
    var onCloseAction: (() -> Void)?
    var onDefault: ((String) -> Void)?
    private(set) var renders: [[ObjectDetails]] = []
    private(set) var closes = 0
    private(set) var defaults: [String] = []
    func onTemplatesChanged(_ templates: [ObjectDetails], completion: ([TemplatePickerData]) -> Void) {
        renders.append(templates)
        reenter?()
        completion((transform?(templates) ?? templates).map {
            TemplatePickerData(template: $0, editorView: AnyView(EmptyView()))
        })
    }
    func selectionOptionsView(_ provider: some OptionsItemProvider) -> AnyView { AnyView(EmptyView()) }
    func onClose() { closes += 1; onCloseAction?() }
    func closeEditor() {}
    func showEditorScreen(data: ScreenData) {}
    func didCreateLinkToItself(selfName: String, data: ScreenData) {}
    func didCreateTemplate(templateId: String) {}
    func didTapUseTemplateAsDefault(templateId: String) {
        defaults.append(templateId)
        onDefault?(templateId)
    }
    func didUndoRedo() {}
    func versionRestored(_ text: String) {}
}

@MainActor
final class TemplateFixtureHarness {
    let data: TemplatePickerViewModelData
    let lifetime: TemplatePickerPresentation
    let service: TemplateFixtureSubscription
    let actions = TemplateFixtureActions()
    let output = TemplateFixtureOutput()
    var document: TemplateFixtureDocument?
    let model: TemplatePickerViewModel
    let window = UIWindow(frame: CGRect(x: 0, y: 0, width: 768, height: 1024))
    let presenter = UIViewController()
    let host = UIViewController()
    private(set) var dismissals = 0
    private(set) var readerTasks: [Task<Void, Never>] = []
    private(set) var returnedReaders = 0
    private(set) var startedReaders = 0

    init(
        object: Bool = false, documentProvided: Bool = true,
        type: String? = "type", space: String = "space",
        defaultID: String? = nil, initial: [ObjectDetails] = [templateFixtureObject("a"), templateFixtureObject("b")],
        logSelection: ((ObjectDetails) -> Void)? = nil
    ) {
        data = TemplatePickerViewModelData(
            mode: object ? .objectTemplate(objectId: "document") : .typeTemplate,
            typeId: type, spaceId: space, defaultTemplateId: defaultID
        )
        lifetime = TemplatePickerPresentation(data: data)
        service = TemplateFixtureSubscription(initial)
        document = object && documentProvided ? TemplateFixtureDocument() : nil
        model = TemplatePickerViewModel(
            data: data, output: output, document: document, presentation: lifetime,
            templatesService: service, objectService: actions, logSelection: logSelection ?? { _ in }
        )
        output.onCloseAction = { [weak self] in
            guard let self else { return }
            self.lifetime.close()
        }
        lifetime.attach(host)
        lifetime.installDismiss(AnytypeDismiss { [weak self] in
            guard let self else { return }
            self.dismissals += 1
            self.presenter.dismiss(animated: false)
        }, for: host)
    }

    func mount() async {
        window.rootViewController = presenter
        window.makeKeyAndVisible()
        presenter.loadViewIfNeeded()
        host.modalPresentationStyle = .fullScreen
        await withCheckedContinuation { (done: CheckedContinuation<Void, Never>) in
            presenter.present(host, animated: false) { done.resume() }
        }
        XCTAssertTrue(host.presentingViewController === presenter)
        XCTAssertTrue(presenter.presentedViewController === host)
        XCTAssertTrue(host.view.window === window)
        // This explicit bridge invokes the same production callbacks used by
        // TemplatePickerHostingController, against genuine UIKit edges.
        lifetime.hostDidAppear(host)
        model.presentationDidAppear(expectedModel: model.identity)
    }

    @discardableResult
    func startReader(_ key: TemplatePickerViewModel.ReaderKey? = nil) -> Task<Void, Never> {
        let key = key ?? model.readerKey
        let task = Task { @MainActor [self] in
            startedReaders += 1
            await model.startTemplateSubscription(key)
            returnedReaders += 1
        }
        readerTasks.append(task)
        return task
    }

    func ready() async {
        await mount()
        XCTAssertTrue(model.readerKey.mayRead)
        startReader()
        _ = await templateEventually { self.model.hasCatalogEmission && self.service.counter.active == 1 }
        XCTAssertTrue(model.catalogIsCurrent)
    }

    func emit(_ templates: [ObjectDetails]) async {
        let old = model.selectionSnapshot.catalog
        service.emit(templates)
        _ = await templateEventually { self.model.selectionSnapshot.catalog > old }
    }

    func cover(fullScreen: Bool = false) async -> UIViewController {
        let cover = UIViewController()
        cover.modalPresentationStyle = fullScreen ? .fullScreen : .overFullScreen
        if fullScreen {
            lifetime.hostWillDisappear(host)
            model.presentationDidDisappear()
        }
        await withCheckedContinuation { (done: CheckedContinuation<Void, Never>) in
            host.present(cover, animated: false) { done.resume() }
        }
        XCTAssertTrue(host.presentedViewController === cover)
        XCTAssertFalse(lifetime.mayAct)
        return cover
    }

    func uncover(_ cover: UIViewController, fullScreen: Bool = false) async {
        await withCheckedContinuation { (done: CheckedContinuation<Void, Never>) in
            cover.dismiss(animated: false) { done.resume() }
        }
        XCTAssertNil(host.presentedViewController)
        lifetime.hostDidAppear(host)
        if fullScreen { model.presentationDidAppear(expectedModel: model.identity) }
    }

    func stopAndAssert(file: StaticString = #filePath, line: UInt = #line) async {
        model.presentationDidDisappear()
        _ = await templateEventually("Original reader owner did not drain", file: file, line: line) {
            self.returnedReaders == self.readerTasks.count
                && self.service.activeNative == 0 && self.service.counter.active == 0
        }
        XCTAssertEqual(returnedReaders, readerTasks.count, file: file, line: line)
        XCTAssertEqual(service.activeNative, 0, file: file, line: line)
        XCTAssertEqual(service.counter.active, 0, file: file, line: line)
        XCTAssertFalse(model.isApplying, file: file, line: line)
        // Emergency cleanup follows the real quiescence assertions; it cannot
        // make a leaked reader or unresolved admitted write look successful.
        service.startGate.emergencyRelease()
        service.stopGate.emergencyRelease()
        actions.gate.emergencyRelease()
        readerTasks.forEach { $0.cancel() }
        output.reenter = nil
        output.onDefault = nil
        presenter.dismiss(animated: false)
        window.isHidden = true
        window.rootViewController = nil
    }
}
