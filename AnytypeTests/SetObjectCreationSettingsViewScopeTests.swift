import XCTest
import Foundation
@preconcurrency import Combine
import Services
import AnytypeCore
import ProtobufMessages
import SwiftProtobuf
@testable import Anytype

@MainActor
final class SetObjectCreationSettingsViewScopeTests: XCTestCase {
    func testInitialTemplateReaderUsesRequestedViewAfterActiveViewChanges() async throws {
        let document = try SetCreationViewScopeDocument(
            requestedType: "requested-type", activeType: "different-active-type"
        )
        await verifyInitialReader(document, expectedType: "requested-type")
    }

    func testRequestedViewWithoutOverrideUsesItsOriginalPageFallback() async throws {
        let document = try SetCreationViewScopeDocument(
            requestedType: nil, activeType: "different-active-type"
        )
        await verifyInitialReader(document, expectedType: "original-page-type")
    }

    func testUnchangedActiveViewKeepsTheOriginalInitialSelection() async throws {
        let document = try SetCreationViewScopeDocument(
            requestedType: "requested-type", activeType: "requested-type", requestedIsActive: true
        )
        await verifyInitialReader(document, expectedType: "requested-type")
    }

    func testTypeSetKeepsItsOriginalSetOfSelection() async throws {
        let document = try SetCreationViewScopeDocument(
            requestedType: "requested-type", activeType: "different-active-type",
            setOf: "type-set-query"
        )
        await verifyInitialReader(document, expectedType: "type-set-query")
    }

    private func verifyInitialReader(
        _ document: SetCreationViewScopeDocument, expectedType: String
    ) async {
        let subscriptions = SetCreationViewScopeTemplates()
        let provider = ObjectTypeSelectorControlledProvider(
            defaultType: document.type("original-page-type")
        )
        let types = ObjectTypeSelectorControlledTypes()
        let spaces = ObjectTypeSelectorControlledSpaces(spaceID: document.spaceId)
        Container.shared.manager.push()
        defer { Container.shared.manager.pop() }
        Container.shared.templatesSubscription.register { subscriptions }
        Container.shared.objectTypeProvider.register { provider }
        Container.shared.typesService.register { types }
        Container.shared.spaceViewsStorage.register { spaces }

        let interactor = SetObjectCreationSettingsInteractor(
            setDocument: document, viewId: document.requestedView.id
        )
        XCTAssertEqual(interactor.objectTypeId, expectedType)
        await fulfillment(of: [subscriptions.started], timeout: 1)
        XCTAssertEqual(subscriptions.requests.map(\.type), [expectedType])
        XCTAssertEqual(subscriptions.requests.map(\.space), [document.spaceId])
        XCTAssertEqual(interactor.objectTypeId, expectedType)
        withExtendedLifetime(interactor) {}
    }
}

/// A finite original-protocol reader. No native subscription or pending
/// continuation is created; the real interactor selects its actual input.
@MainActor
private final class SetCreationViewScopeTemplates: TemplatesSubscriptionServiceProtocol {
    struct Request {
        let type: String
        let space: String
    }
    let started = XCTestExpectation(description: "original template reader entered")
    private(set) var requests: [Request] = []
    private var update: (@Sendable ([ObjectDetails]) async -> Void)?

    func startSubscription(
        objectType: String, spaceId: String,
        update: (@Sendable ([ObjectDetails]) async -> Void)?
    ) async -> AnyPublisher<[ObjectDetails], Never> {
        XCTAssertNotNil(update, "The original Set consumer uses its existing legacy callback")
        self.update = update
        requests.append(Request(type: objectType, space: spaceId))
        started.fulfill()
        return Empty(completeImmediately: true).eraseToAnyPublisher()
    }

    func stopSubscription() async { update = nil }

    func emit(_ details: [ObjectDetails]) async {
        guard let update else {
            XCTFail("Original template callback has not been installed")
            return
        }
        await update(details)
    }
}

/// Immutable requested and active views deliberately differ. The two original
/// default-type APIs resolve their own argument, including the page fallback.
private final class SetCreationViewScopeDocument: SetDocumentProtocol, @unchecked Sendable {
    let objectId = "set-creation-scope"
    let spaceId = "set-creation-scope-space"
    let blockId = "dataview-block"
    let requestedView: DataviewView
    let activeView: DataviewView
    let details: ObjectDetails?
    private let typeSet: Bool

    init(
        requestedType: String?, activeType: String,
        requestedIsActive: Bool = false, setOf: String? = nil,
        requestedTemplate: String? = nil
    ) throws {
        var requested = DataviewView.empty.asMiddleware
        requested.id = "requested-view"
        requested.defaultObjectTypeID = requestedType ?? ""
        requested.defaultTemplateID = requestedTemplate ?? ""
        requestedView = try XCTUnwrap(DataviewView(data: requested))
        var active = requested
        active.id = requestedIsActive ? requested.id : "later-active-view"
        active.defaultObjectTypeID = activeType
        activeView = try XCTUnwrap(DataviewView(data: active))
        typeSet = setOf != nil
        var values: [String: Google_Protobuf_Value] = [
            BundledPropertyKey.spaceId.rawValue: spaceId.protobufValue
        ]
        if let setOf {
            values[BundledPropertyKey.setOf.rawValue] = .with {
                $0.listValue.values = [setOf.protobufValue]
            }
        }
        details = ObjectDetails(id: objectId, values: values)
    }

    func type(_ id: String) -> ObjectType {
        ObjectType(details: ObjectDetails(id: id, values: [
            BundledPropertyKey.name.rawValue: id.protobufValue,
            BundledPropertyKey.spaceId.rawValue: spaceId.protobufValue
        ]))
    }

    func view(by id: String) -> DataviewView {
        XCTAssertEqual(id, requestedView.id)
        return requestedView
    }
    func defaultObjectTypeForActiveView() throws -> ObjectType {
        try defaultObjectTypeForView(activeView)
    }
    func defaultObjectTypeForView(_ view: DataviewView) throws -> ObjectType {
        type(view.defaultObjectTypeID.flatMap { $0.isEmpty ? nil : $0 } ?? "original-page-type")
    }
    func isTypeSet() -> Bool { typeSet }
    func isSetByRelation() -> Bool { false }
    func isBookmarksSet() -> Bool { false }
    func isChatSet() -> Bool { false }
    func isCollection() -> Bool { !typeSet }
    func isActiveHeader() -> Bool { true }

    var syncPublisher: AnyPublisher<Void, Never> { Empty().eraseToAnyPublisher() }
    var detailsPublisher: AnyPublisher<ObjectDetails, Never> { Empty().eraseToAnyPublisher() }
    var setUpdatePublisher: AnyPublisher<SetDocumentUpdate, Never> { Empty().eraseToAnyPublisher() }
    var dataviewPublisher: AnyPublisher<BlockDataview, Never> { Empty().eraseToAnyPublisher() }
    var activeViewPublisher: AnyPublisher<DataviewView, Never> { Empty().eraseToAnyPublisher() }
    var targetObjectId: String { objectId }
    var inlineParameters: EditorInlineSetObject? { nil }
    var dataView: BlockDataview { .empty }
    var blockDataview: BlockDataview? { nil }
    var dataViewRelationsDetails: [PropertyDetails] { [] }
    var featuredRelationsForEditor: [Property] { [] }
    var parsedProperties: ParsedProperties { .empty }
    var setPermissions: SetPermissions { SetPermissions() }
    var activeViewSorts: [SetSort] { [] }
    var activeViewFilters: [SetFilter] { [] }
    func sorts(for viewId: String) -> [SetSort] { [] }
    func filters(for viewId: String) -> [SetFilter] { [] }
    func sortedRelations(for viewId: String) -> [SetProperty] { [] }
    func canStartSubscription() -> Bool { false }
    func viewRelations(viewId: String, excludeRelations: [PropertyDetails]) -> [PropertyDetails] { [] }
    func objectOrderIds(for groupId: String) -> [String] { [] }

    var document: any BaseDocumentProtocol { fatalError("Unexpected document dependency") }
    var dataBuilder: any SetContentViewDataBuilderProtocol { fatalError("Unexpected renderer dependency") }
    var analyticsType: AnalyticsObjectType { fatalError("Unexpected analytics dependency") }
    func updateActiveViewIdAndReload(_ id: String) { XCTFail("Unexpected active-view mutation") }
    func open() async throws { XCTFail("Unexpected native document open") }
    func update() async throws { XCTFail("Unexpected native document update") }
    func close() async throws { XCTFail("Unexpected native document close") }
}

@MainActor
final class SetObjectCreationSettingsCatalogDefaultTests: XCTestCase {
    func testTypeDefaultRefreshesWhenCatalogReturnsAfterTemplates() async throws {
        try await withCatalogFixture { fixture in
            await fixture.emitTemplates()
            XCTAssertTrue(fixture.defaultIDs.isEmpty)
            try await fixture.returnTypeCatalog(defaultTemplate: "template-b")
            XCTAssertEqual(fixture.defaultIDs, ["template-b"])
        }
    }

    func testTypeDefaultStillAppearsWhenTemplatesReturnAfterCatalog() async throws {
        try await withCatalogFixture { fixture in
            try await fixture.returnTypeCatalog(defaultTemplate: "template-b")
            XCTAssertTrue(fixture.defaultIDs.isEmpty)
            await fixture.emitTemplates()
            XCTAssertEqual(fixture.defaultIDs, ["template-b"])
        }
    }

    func testExplicitViewDefaultKeepsPrecedenceOverLaterTypeDefault() async throws {
        try await withCatalogFixture(viewDefault: "template-a") { fixture in
            await fixture.emitTemplates()
            XCTAssertEqual(fixture.defaultIDs, ["template-a"])
            try await fixture.returnTypeCatalog(defaultTemplate: "template-b")
            XCTAssertEqual(fixture.defaultIDs, ["template-a"])
        }
    }

    func testLaterTypeDefaultChangeRefreshesExistingTemplateRows() async throws {
        try await withCatalogFixture { fixture in
            await fixture.emitTemplates()
            try await fixture.returnTypeCatalog(defaultTemplate: "template-b")
            XCTAssertEqual(fixture.defaultIDs, ["template-b"])
            try await fixture.returnTypeCatalog(defaultTemplate: "template-a")
            XCTAssertEqual(fixture.defaultIDs, ["template-a"])
        }
    }

    private func withCatalogFixture(
        viewDefault: String? = nil,
        _ body: (SetCreationCatalogFixture) async throws -> Void
    ) async throws {
        let fixture = try SetCreationCatalogFixture(viewDefault: viewDefault)
        do {
            try await fixture.waitForReader()
            try await body(fixture)
            await fixture.close()
        } catch {
            await fixture.close()
            throw error
        }
    }
}

@MainActor
private final class SetCreationCatalogFixture {
    let document: SetCreationViewScopeDocument
    let templates: SetCreationViewScopeTemplates
    let types: ObjectTypeSelectorControlledTypes
    let provider: SetCreationCatalogProvider
    let interactor: SetObjectCreationSettingsInteractor
    private var rows: [TemplatePreviewModel] = []
    private var catalogEmissions = 0
    private var observers: [AnyCancellable] = []

    init(viewDefault: String?) throws {
        let document = try SetCreationViewScopeDocument(
            requestedType: "requested-type", activeType: "requested-type",
            requestedIsActive: true, requestedTemplate: viewDefault
        )
        let provider = SetCreationCatalogProvider(defaultType: document.type("requested-type"))
        let templates = SetCreationViewScopeTemplates()
        let types = ObjectTypeSelectorControlledTypes()
        self.document = document
        self.provider = provider
        self.templates = templates
        self.types = types
        let spaces = ObjectTypeSelectorControlledSpaces(spaceID: document.spaceId)
        Container.shared.manager.push()
        Container.shared.templatesSubscription.register { templates }
        Container.shared.objectTypeProvider.register { provider }
        Container.shared.typesService.register { types }
        Container.shared.spaceViewsStorage.register { spaces }
        interactor = SetObjectCreationSettingsInteractor(
            setDocument: document, viewId: document.requestedView.id
        )
        interactor.userTemplates.sink { [weak self] in self?.rows = $0 }
            .store(in: &observers)
        interactor.objectTypesConfigPublisher.sink { [weak self] _ in
            self?.catalogEmissions += 1
        }.store(in: &observers)
    }

    var defaultIDs: [String] {
        rows.compactMap {
            guard case .installed(let model) = $0.mode, model.isDefault else { return nil }
            return model.id
        }
    }

    func waitForReader() async throws {
        try await waitUntil { !self.templates.requests.isEmpty }
    }

    func emitTemplates() async {
        await templates.emit(["template-a", "template-b"].map {
            templateFixtureObject($0, space: document.spaceId, target: "requested-type")
        })
    }

    func returnTypeCatalog(defaultTemplate: String) async throws {
        let index = await types.requestCount
        let priorEmissions = catalogEmissions
        provider.emit()
        try await waitUntil { await self.types.requestCount == index + 1 }
        let request = await types.request(index)
        XCTAssertEqual(request?.phase, .objects)
        XCTAssertEqual(request?.spaceID, document.spaceId)
        try await types.complete(index, with: [ObjectDetails(id: "requested-type", values: [
            BundledPropertyKey.name.rawValue: "Requested type".protobufValue,
            BundledPropertyKey.spaceId.rawValue: document.spaceId.protobufValue,
            BundledPropertyKey.defaultTemplateId.rawValue: defaultTemplate.protobufValue
        ])])
        // Observe completion of the actual consumer assignment, not the expected
        // default value. Missing refresh therefore fails the caller's assertion.
        try await waitUntil { self.catalogEmissions > priorEmissions }
    }

    func close() async {
        await types.retire()
        await templates.stopSubscription()
        observers.removeAll()
        Container.shared.manager.pop()
    }

    private func waitUntil(_ condition: () async -> Bool) async throws {
        let deadline = Date().addingTimeInterval(1)
        while !(await condition()) {
            if Date() >= deadline { throw CatalogFixtureError.timeout }
            try await Task.sleep(nanoseconds: 1_000_000)
        }
    }

    private enum CatalogFixtureError: Error { case timeout }
}

/// Only the original read notification is controllable; every other provider
/// method delegates to the existing strict original selector test double.
private final class SetCreationCatalogProvider: ObjectTypeProviderProtocol, @unchecked Sendable {
    private let base: ObjectTypeSelectorControlledProvider
    private let updates = PassthroughSubject<Void, Never>()

    init(defaultType: ObjectType) { base = ObjectTypeSelectorControlledProvider(defaultType: defaultType) }
    var syncPublisher: AnyPublisher<Void, Never> { updates.eraseToAnyPublisher() }
    @MainActor func emit() { updates.send(()) }

    func setDefaultObjectType(type: ObjectType, spaceId: String, route: AnalyticsDefaultObjectTypeChangeRoute) {
        base.setDefaultObjectType(type: type, spaceId: spaceId, route: route)
    }
    func defaultObjectType(spaceId: String) throws -> ObjectType { try base.defaultObjectType(spaceId: spaceId) }
    func defaultObjectTypePublisher(spaceId: String) -> AnyPublisher<ObjectType, Never> {
        base.defaultObjectTypePublisher(spaceId: spaceId)
    }
    func objectType(id: String) throws -> ObjectType { try base.objectType(id: id) }
    func objectType(recommendedLayout: DetailsLayout, spaceId: String) throws -> ObjectType {
        try base.objectType(recommendedLayout: recommendedLayout, spaceId: spaceId)
    }
    func objectType(uniqueKey: ObjectTypeUniqueKey, spaceId: String) throws -> ObjectType {
        try base.objectType(uniqueKey: uniqueKey, spaceId: spaceId)
    }
    func objectTypes(spaceId: String) -> [ObjectType] { base.objectTypes(spaceId: spaceId) }
    func deletedObjectType(id: String) -> ObjectType { base.deletedObjectType(id: id) }
    func startSubscription(spaceId: String) async { await base.startSubscription(spaceId: spaceId) }
    func stopSubscription() async { await base.stopSubscription() }
    func prepareData(spaceId: String) async { await base.prepareData(spaceId: spaceId) }
}
