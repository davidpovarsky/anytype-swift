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

    func startSubscription(
        objectType: String, spaceId: String,
        update: (@Sendable ([ObjectDetails]) async -> Void)?
    ) async -> AnyPublisher<[ObjectDetails], Never> {
        XCTAssertNotNil(update, "The original Set consumer uses its existing legacy callback")
        requests.append(Request(type: objectType, space: spaceId))
        started.fulfill()
        return Empty(completeImmediately: true).eraseToAnyPublisher()
    }

    func stopSubscription() async {}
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
        requestedIsActive: Bool = false, setOf: String? = nil
    ) throws {
        var requested = DataviewView.empty.asMiddleware
        requested.id = "requested-view"
        requested.defaultObjectTypeID = requestedType ?? ""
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
