import Foundation
import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyIntegration
@testable import PinkhaAnyHost

/// Detached synthetic image-head controls. The generated JSON and path/field
/// relationships follow pinned native sources; payload and protobuf bytes are
/// explicit test identities, not genuine image captures or a native decoder.
/// Two explicitly synthetic controls exercise public bundle/archive admission.
/// No method exercises native file effects, image Type enforcement, thumbnail
/// presentation or current source/destination authority.
final class NativeCapturedImageProjectionTests: XCTestCase {
    func testOriginalPathWinsOverLargestRenditionAndHeadSummary() throws {
        let fixture = try ImagePlanFixture()
        let plan = try fixture.makePlan()
        let entry = try XCTUnwrap(plan.entries.first)
        let original = try XCTUnwrap(fixture.base.variants.first { $0.path == "/0/original/" })
        let largest = try XCTUnwrap(fixture.base.variants.first { $0.path == "/0/large/" })
        XCTAssertEqual(plan.entries.count, 1)
        XCTAssertGreaterThan(largest.payloadBytes, original.payloadBytes)
        XCTAssertEqual(fixture.base.heads[0].snapshot["details"]?["sizeInBytes"], .integer(128))
        XCTAssertEqual(entry.variantPath, "/0/original/")
        XCTAssertEqual(entry.size, 64)
        XCTAssertEqual(entry.name, "capture.jpg")
        XCTAssertEqual(entry.mimeType, "image/jpeg")
        XCTAssertEqual(entry.payloadSHA256, original.payloadSHA256)
        XCTAssertEqual(entry.sourceHeadID, ImagePlanFixture.headID)
        XCTAssertEqual(entry.sourcePayloadID, ImagePlanFixture.payloadID)
        XCTAssertEqual(entry.sourceOwnerID, "source-page")
        XCTAssertEqual(entry.item.operation, .file(owner: .mapped(sourceKey: entry.ownerSourceKey,
            slot: .objectID, encoding: .rawID), name: "capture.jpg", mime: "image/jpeg",
            size: 64, contentSHA256: original.payloadSHA256))
        XCTAssertTrue(plan.fileSchemaObjectIDs.contains("type-image"))
        XCTAssertTrue(plan.fileSchemaObjectIDs.contains("rel-iconImage"))
        XCTAssertFalse(plan.fileSchemaObjectIDs.contains(ImagePlanFixture.headID))
        XCTAssertFalse(plan.permitsDestinationWrites)
        XCTAssertFalse(plan.activatesFileType)
        XCTAssertEqual(try plan.value(snapshot: fixture.base.owners[0].decoded(), relationKey: "attachment",
            original: .string(ImagePlanFixture.headID)), .array([.reference(entry.reference)]))
    }

    func testHeadAndCaptureOrdersJoinByPathAndPropertyRepeatsRemainOrdered() throws {
        let original = try ImagePlanFixture()
        let expected = try XCTUnwrap(try original.makePlan().entries.first)
        var reordered = try ImagePlanFixture(headOrder: ["/0/small/", "/0/original/", "/0/exif/", "/0/large/"])
        reordered.base.variants.reverse()
        reordered.base.owners = [try FilePlanFixture.page(id: "source-page", scalarHead: nil,
            orderedHeads: [ImagePlanFixture.headID, ImagePlanFixture.headID])]
        let plan = try reordered.makePlan()
        let actual = try XCTUnwrap(plan.entries.first)
        XCTAssertEqual(actual.sourceKey, expected.sourceKey)
        XCTAssertEqual(actual.item, expected.item)
        XCTAssertEqual(actual.payloadSHA256, expected.payloadSHA256)
        XCTAssertNotEqual(actual.sourceHeadViewSHA256, expected.sourceHeadViewSHA256,
            "The reordered captured head is a distinct synthetic source observation")
        XCTAssertEqual(try plan.value(snapshot: reordered.base.owners[0].decoded(), relationKey: "attachmentList",
            original: .array([.string(ImagePlanFixture.headID), .string(ImagePlanFixture.headID)])),
            .array([.reference(actual.reference), .reference(actual.reference)]))
    }

    func testEqualResizePayloadContentAndEncryptionValuesAreAllowedAcrossDistinctPaths() throws {
        let fixture = try ImagePlanFixture(mime: "image/png", equalResizePayloads: true, sharedKeys: true)
        let resize = fixture.base.variants.filter { $0.path != "/0/exif/" }
        XCTAssertEqual(Set(resize.map(\.payloadSHA256)).count, 1)
        XCTAssertEqual(Set(resize.map(\.contentID)).count, 1)
        XCTAssertEqual(Set(resize.map(\.path)).count, 3)
        let encryption = try XCTUnwrap(fixture.base.heads[0].snapshot["fileInfo"]?["encryptionKeys"]?.array)
        XCTAssertEqual(Set(encryption.compactMap { $0["path"]?.string }).count, 4)
        XCTAssertEqual(Set(encryption.compactMap { $0["key"]?.string }).count, 1)
        let plan = try fixture.makePlan()
        let entry = try XCTUnwrap(plan.entries.first)
        XCTAssertEqual(plan.entries.count, 1)
        XCTAssertEqual(entry.variantPath, "/0/original/")
        XCTAssertEqual(entry.mimeType, "image/png")
        XCTAssertEqual(entry.name, "capture.png")
        XCTAssertEqual(entry.payloadSHA256, resize[0].payloadSHA256)
    }

    func testVariantCensusOriginalFlagAndSourceMetadataCannotBeInvented() throws {
        let original = try ImagePlanFixture()
        var missing = original; missing.base.variants.removeLast()
        expect(.invalidVariant(ImagePlanFixture.payloadID)) { _ = try missing.makePlan() }
        var duplicate = original; duplicate.base.variants[3] = duplicate.base.variants[0]
        expect(.invalidVariant(ImagePlanFixture.payloadID)) { _ = try duplicate.makePlan() }
        var thumbnail = original
        thumbnail.base.variants.append(try ImagePlanFixture.variant(path: "/0/thumbnail/"))
        expect(.invalidVariant(ImagePlanFixture.payloadID)) { _ = try thumbnail.makePlan() }
        var wrongOriginal = original
        wrongOriginal.base.variants[1] = try ImagePlanFixture.variant(path: "/0/large/", original: true)
        expect(.invalidVariant(ImagePlanFixture.payloadID)) { _ = try wrongOriginal.makePlan() }
        var changedSource = original
        changedSource.base.variants[2] = try ImagePlanFixture.variant(path: "/0/small/", sourceChecksum: "foreign-source")
        expect(.invalidVariant(ImagePlanFixture.payloadID)) { _ = try changedSource.makePlan() }
        var inventedExifMIME = original
        inventedExifMIME.base.variants[3] = try ImagePlanFixture.variant(path: "/0/exif/", mime: "application/json")
        expect(.invalidVariant(ImagePlanFixture.payloadID)) { _ = try inventedExifMIME.makePlan() }
    }

    func testParallelMetadataMillsWidthsAndPathKeysMustCorrespondExactly() throws {
        let original = try ImagePlanFixture()
        var changedID = original
        var ids = try XCTUnwrap(changedID.base.heads[0].snapshot["details"]?["fileVariantIds"]?.array)
        ids[1] = .string("foreign-content")
        try changedID.base.heads[0].setDetail("fileVariantIds", .array(ids))
        expect(.unsupportedHead(ImagePlanFixture.headID, "fileVariantIds")) { _ = try changedID.makePlan() }
        var changedMill = original
        var mills = try XCTUnwrap(changedMill.base.heads[0].snapshot["details"]?["fileVariantMills"]?.array)
        mills[3] = .string("/image/resize")
        try changedMill.base.heads[0].setDetail("fileVariantMills", .array(mills))
        expect(.unsupportedHead(ImagePlanFixture.headID, "fileVariantMills")) { _ = try changedMill.makePlan() }
        var changedKey = original
        var keys = try XCTUnwrap(changedKey.base.heads[0].snapshot["details"]?["fileVariantKeys"]?.array)
        keys[2] = .string("foreign-key")
        try changedKey.base.heads[0].setDetail("fileVariantKeys", .array(keys))
        expect(.unsupportedHead(ImagePlanFixture.headID, "fileVariantKeys")) { _ = try changedKey.makePlan() }
        var duplicatedPath = original
        var info = try XCTUnwrap(duplicatedPath.base.heads[0].snapshot["fileInfo"]?.object)
        var encryption = try XCTUnwrap(info["encryptionKeys"]?.array)
        encryption[3] = encryption[0]; info["encryptionKeys"] = .array(encryption)
        try duplicatedPath.base.heads[0].setSnapshot("fileInfo", .object(info))
        expect(.unsupportedHead(ImagePlanFixture.headID, "image encryption key")) { _ = try duplicatedPath.makePlan() }
        var exifWidth = original
        var widths = try XCTUnwrap(exifWidth.base.heads[0].snapshot["details"]?["fileVariantWidths"]?.array)
        widths[3] = .integer(100)
        try exifWidth.base.heads[0].setDetail("fileVariantWidths", .array(widths))
        expect(.unsupportedHead(ImagePlanFixture.headID, "fileVariantWidths")) { _ = try exifWidth.makePlan() }
    }

    func testSelfIconAndActualRawFileBlockIndexAreRequired() throws {
        var fixture = try ImagePlanFixture()
        let original = try fixture.base.heads[0].decoded()
        var blocks = try XCTUnwrap(fixture.base.heads[0].snapshot["blocks"]?.array)
        let oldIndex = try XCTUnwrap(blocks.firstIndex { $0["id"] == .string("file") })
        let file = blocks.remove(at: oldIndex); blocks.append(file)
        try fixture.base.heads[0].setSnapshot("blocks", .array(blocks))
        let current = try fixture.base.heads[0].decoded()
        let newIndex = try XCTUnwrap(current.blocks.firstIndex { $0.id == "file" })
        XCTAssertEqual(original.depthFirstIDs, current.depthFirstIDs)
        XCTAssertNotEqual(oldIndex, newIndex)
        let rows = try fixture.references()
        XCTAssertEqual(try fixture.makePlan(references: rows).entries.count, 1)
        let withoutIcon = rows.filter { $0["Field"] != .string("details.iconImage[0]") }
        expect(.incompleteReferences) { _ = try fixture.makePlan(references: withoutIcon) }
        let stale = try fixture.base.mapReferenceRows(rows, field: "blocks[\(newIndex)](file).file.targetObjectId") {
            var row = $0; row["Field"] = .string("blocks[\(oldIndex)](file).file.targetObjectId"); return row
        }
        expect(.incompleteReferences) { _ = try fixture.makePlan(references: stale) }
        let legacy = try fixture.base.mapReferenceRows(rows, field: "details.iconImage[0]") {
            var row = $0; row["LegacyFileID"] = .bool(true); return row
        }
        expect(.incompleteReferences) { _ = try fixture.makePlan(references: legacy) }
    }

    func testUnknownImageShapeFallbackAndSharedDocumentOwnershipStayRefused() throws {
        let original = try ImagePlanFixture()
        var unknown = original
        try unknown.base.heads[0].setDetail("unknownImageHistory", .string("not represented"))
        expect(.unsupportedHead(ImagePlanFixture.headID, "unrepresented image detail")) { _ = try unknown.makePlan() }
        var fallback = original
        try fallback.base.heads[0].setDetail("fileIndexingStatus", .integer(0))
        expect(.unsupportedHead(ImagePlanFixture.headID, "image identity or metadata")) { _ = try fallback.makePlan() }
        var alternateKind = original
        try alternateKind.base.heads[0].setDetail("imageKind", .integer(0))
        expect(.unsupportedHead(ImagePlanFixture.headID, "image identity or metadata")) { _ = try alternateKind.makePlan() }
        var sharedOwner = original
        sharedOwner.base.owners.append(try FilePlanFixture.page(id: "another-page",
            scalarHead: ImagePlanFixture.headID, orderedHeads: nil))
        expect(.ambiguousOwner(ImagePlanFixture.headID)) { _ = try sharedOwner.makePlan() }
        var webp = original
        webp.base.variants = try ImagePlanFixture.paths.map { try ImagePlanFixture.variant(path: $0, mime: "image/webp") }
        expect(.invalidVariant(ImagePlanFixture.payloadID)) { _ = try webp.makePlan() }
    }

    func testGenericIntentsStayUnchangedWhenImageRenditionsAreAdded() throws {
        let generic = try FilePlanFixture(headIDs: ["generic-head"], payloadIDs: ["generic-root"],
            scalarHead: nil, orderedHeads: ["generic-head"])
        let genericEntry = try XCTUnwrap(try generic.makePlan().entries.first)
        var mixed = try ImagePlanFixture()
        mixed.base.heads += generic.heads
        mixed.base.variants += generic.variants
        try mixed.base.owners[0].setDetail("attachmentList", .array([.string("generic-head")]))
        let plan = try mixed.makePlan()
        XCTAssertEqual(plan.entries.count, 2)
        let retainedGeneric = try XCTUnwrap(plan.entries.first { $0.sourceHeadID == "generic-head" })
        XCTAssertEqual(retainedGeneric.sourceKey, genericEntry.sourceKey)
        XCTAssertEqual(retainedGeneric.item, genericEntry.item)
        XCTAssertEqual(retainedGeneric.reference, genericEntry.reference)
        XCTAssertEqual(retainedGeneric.payloadSHA256, genericEntry.payloadSHA256)
        XCTAssertEqual(retainedGeneric.variantPath, "/0/")
    }

    func testImageTargetTypeRestrictionIsNotPromotedByOriginalPayloadSupport() throws {
        var fixture = try ImagePlanFixture()
        let index = try XCTUnwrap(fixture.base.definitions.firstIndex { $0.id == "rel-attachment" })
        try fixture.base.definitions[index].setDetail("relationFormatObjectTypes", .array([.string("type-image")]))
        let catalog = try fixture.base.catalog()
        let definitions = try AnyHeartNativeDefinitionPlan(catalog: catalog)
        XCTAssertTrue(definitions.issues.contains {
            $0.sourceObjectID == "rel-attachment" && $0.field == "relationFormatObjectTypes" &&
            $0.reason == "native-file-type-restriction-not-qualified"
        })
        // Pure attachment projection is evidence only. The unchanged definition
        // planner's target-Type issue still prevents admitted schema execution.
        XCTAssertEqual(try fixture.makePlan().entries.count, 1)
        XCTAssertFalse(try fixture.makePlan().permitsDestinationWrites)
    }

    func testOptionsAndPositiveWidthsAreBoundObservationsNotDecodedMetadata() throws {
        let fixture = try ImagePlanFixture()
        let initial = try fixture.makePlan()
        var changed = fixture
        var options = try XCTUnwrap(changed.base.heads[0].snapshot["details"]?["fileVariantOptions"]?.array)
        options[1] = .string("a-different-retained-opaque-option")
        try changed.base.heads[0].setDetail("fileVariantOptions", .array(options))
        var widths = try XCTUnwrap(changed.base.heads[0].snapshot["details"]?["fileVariantWidths"]?.array)
        widths[1] = .integer(1700)
        try changed.base.heads[0].setDetail("fileVariantWidths", .array(widths))
        let revised = try changed.makePlan()
        let oldEntry = try XCTUnwrap(initial.entries.first)
        let newEntry = try XCTUnwrap(revised.entries.first)
        XCTAssertEqual(oldEntry.item, newEntry.item)
        XCTAssertEqual(oldEntry.payloadSHA256, newEntry.payloadSHA256)
        XCTAssertNotEqual(oldEntry.sourceHeadViewSHA256, newEntry.sourceHeadViewSHA256)
        XCTAssertNotEqual(initial.contentSHA256, revised.contentSHA256)
        // This detached control holds its synthetic capture token fixed to
        // isolate the head/material binding. It does not assert that either
        // options/width tuple equals the opaque FileInfo protobuf metadata.
        // A genuine re-capture separately changes its full manifest binding.
    }

    func testCompleteSyntheticBundlePreservesAllRenditionsAndOneOriginalItem() throws {
        var raw = try ImagePlanFixture()
        try raw.useCurrentPageConstructor()
        let fixture = try CapturedImageBundleFixture(raw: raw)
        XCTAssertTrue(fixture.bundle.issues.isEmpty)
        XCTAssertEqual(fixture.bundle.fileVariants.count, 4)
        XCTAssertNotNil(fixture.bundle.nativeStoreContext?.headCensus)
        let preservation = try AnyHeartNativeSourcePreservation(capturedBundle: fixture.bundle, archive: fixture.archive)
        let images = try XCTUnwrap(preservation.currentContent.capturedFiles)
        let entry = try XCTUnwrap(images.entries.first)
        XCTAssertEqual(images.entries.count, 1)
        XCTAssertEqual(entry.variantPath, "/0/original/")
        XCTAssertEqual(preservation.retainedFileHeadIDs, [ImagePlanFixture.headID])
        XCTAssertTrue(preservation.retainedFileSchemaIDs.contains("type-image"))
        XCTAssertFalse(preservation.retainedFileSchemaIDs.contains("rel-name"),
            "The shared name descriptor stays active for the actual Page")
        XCTAssertEqual(preservation.records.first { $0.sourceHeadID == ImagePlanFixture.headID }?.role,
            "retained-file-attachment-head")
        XCTAssertEqual(preservation.records.first { $0.sourceHeadID == "type-image" }?.role,
            "retained-file-schema-type-definition")
        let plan = try fixture.plan(preservation)
        try plan.requireExecutable() // Pure contract admission only, no executor.
        let owner = try XCTUnwrap(plan.items.firstIndex { $0.sourceKey == entry.ownerSourceKey })
        let file = try XCTUnwrap(plan.items.firstIndex { $0.sourceKey == entry.sourceKey })
        let update = try XCTUnwrap(plan.items.firstIndex {
            guard case .propertyUpdate = $0.operation else { return false }
            return $0.sourceObjectID == entry.sourceOwnerID
        })
        XCTAssertLessThan(owner, file)
        XCTAssertLessThan(file, update)
        XCTAssertEqual(plan.items[file], entry.item)
        XCTAssertFalse(plan.items.contains {
            guard case .object = $0.operation else { return false }
            return $0.sourceObjectID == ImagePlanFixture.headID
        })
        XCTAssertEqual(Set(preservation.records.map(\.sourceHeadID)),
            Set(try XCTUnwrap(fixture.bundle.nativeStoreContext?.headCensus).sourceHeadIDs))
        XCTAssertFalse(preservation.allImportedTypesUsable)
        XCTAssertFalse(preservation.permitsWholeSourceAdmission)
    }

    func testColdArchiveReconstructsAllImageBytesAndStillRejectsMissingSelfIcon() throws {
        var raw = try ImagePlanFixture()
        try raw.useCurrentPageConstructor()
        let fixture = try CapturedImageBundleFixture(raw: raw)
        let first = try AnyHeartNativeSourcePreservation(capturedBundle: fixture.bundle, archive: fixture.archive)
        let originalPlan = try fixture.plan(first)
        let restored = try AnyHeartNativePreservationArchive.restore(fixture.archive.bytes, expected: fixture.archive.binding)
        let archive = try AnyHeartNativePreservationArchive(capturedBundle: restored.bundle,
            memberData: restored.capturedMemberData)
        XCTAssertEqual(archive.bytes, fixture.archive.bytes)
        XCTAssertEqual(restored.bundle.fileVariants.count, 4)
        for member in fixture.bundle.verifiedMembers {
            XCTAssertEqual(try restored.capturedMemberData(member), fixture.members[member.path])
        }
        let cold = try AnyHeartNativeSourcePreservation(capturedBundle: restored.bundle, archive: archive)
        XCTAssertEqual(try fixture.plan(cold).canonicalBytes, originalPlan.canonicalBytes)
        XCTAssertEqual(cold.currentContent.capturedFiles?.contentSHA256, first.currentContent.capturedFiles?.contentSHA256)
        let references = try raw.references().filter { $0["Field"] != .string("details.iconImage[0]") }
        let incomplete = try CapturedImageBundleFixture(raw: raw, references: references)
        XCTAssertTrue(incomplete.bundle.issues.isEmpty)
        XCTAssertThrowsError(try AnyHeartNativeSourcePreservation(capturedBundle: incomplete.bundle, archive: incomplete.archive)) {
            XCTAssertEqual($0 as? AnyHeartNativeCapturedFilePlanError, .incompleteReferences)
        }
        // This is synthetic archive reconstruction. No original private input,
        // saved checkpoint, live lease, destination receipt or native completion
        // is created or inferred by this control.
    }

    private func expect(_ error: AnyHeartNativeCapturedFilePlanError,
                        file: StaticString = #filePath, line: UInt = #line,
                        _ body: () throws -> Void) {
        XCTAssertThrowsError(try body(), file: file, line: line) {
            XCTAssertEqual($0 as? AnyHeartNativeCapturedFilePlanError, error, file: file, line: line)
        }
    }
}


private struct ImagePlanFixture {
    static let headID = "image-head-a"
    static let payloadID = "image-root-a"
    static let paths = ["/0/original/", "/0/large/", "/0/small/", "/0/exif/"]
    var base: FilePlanFixture
    var headOrder: [String]
    let equalResizePayloads: Bool
    let sharedKeys: Bool

    init(mime: String = "image/jpeg", equalResizePayloads: Bool = false,
         sharedKeys: Bool = false, headOrder: [String] = ImagePlanFixture.paths) throws {
        base = try FilePlanFixture(headIDs: [], payloadIDs: [],
            scalarHead: Self.headID, orderedHeads: nil)
        self.headOrder = headOrder
        self.equalResizePayloads = equalResizePayloads
        self.sharedKeys = sharedKeys
        base.variants = try Self.paths.map {
            try Self.variant(path: $0, mime: mime, equalResizePayloads: equalResizePayloads)
        }
        var definitions = base.definitions
        for key in ["iconImage", "widthInPixels", "heightInPixels", "camera", "exposure",
                    "focalRatio", "cameraIso", "mediaArtistName", "mediaArtistURL"] {
            definitions.append(.init(id: "rel-" + key, nativeType: 521, uniqueKey: "rel-" + key,
                snapshot: FilePlanFixture.envelope(details: [
                    "name": .string(key), "description": .string(""),
                    "relationKey": .string(key), "relationFormat": .integer(Self.format(key)),
                    "relationMaxCount": .integer(key == "iconImage" ? 1 : 0),
                    "relationReadonlyValue": .bool(false), "relationDefaultValue": .null,
                    "relationFormatObjectTypes": .array([]),
                ], objectTypes: [], blocks: [], relationLinks: [], fileInfo: .null)))
        }
        definitions.append(.init(id: "type-image", nativeType: 528, uniqueKey: "ot-image",
            snapshot: FilePlanFixture.envelope(details: [
                "name": .string("image"), "description": .string(""), "recommendedLayout": .integer(8),
            ], objectTypes: [], blocks: [], relationLinks: [], fileInfo: .null)))
        base.definitions = definitions
        try rebuildHead()
    }

    mutating func rebuildHead() throws {
        let byPath = Dictionary(uniqueKeysWithValues: base.variants.map { ($0.path, $0) })
        let ordered = try headOrder.map { try XCTUnwrap(byPath[$0]) }
        let original = try XCTUnwrap(byPath["/0/original/"])
        let aliasWidths = equalResizePayloads
        let useSharedKeys = sharedKeys
        let width: (String) -> Int64 = { path in
            if path == "/0/exif/" { return 0 }
            if aliasWidths { return 64 }
            switch path {
            case "/0/original/": return 1200
            case "/0/large/": return 1920
            default: return 320
            }
        }
        let key: (String) -> String = { useSharedKeys ? "shared-native-key" : "native-key:" + $0 }
        // JPEG's original can stay unrotated while native resized variants are
        // orientation-normalized. The detached fixture deliberately keeps the
        // head summary distinct from the original transfer metadata.
        let summarySize = equalResizePayloads ? Int64(64) : Int64(128)
        var details: [String: AnyJSON] = [
            "name": .string("Camera caption"), "fileExt": .string(original.mime == "image/png" ? "png" : "jpg"),
            "fileMimeType": .string(original.mime), "fileId": .string(Self.payloadID),
            "layout": .integer(8), "fileIndexingStatus": .integer(1),
            "sizeInBytes": .integer(summarySize), "addedDate": .integer(1_700_000_003),
            "lastModifiedDate": .integer(1_700_000_004), "isReadonly": .bool(false),
            "description": .string(""), "featuredRelations": .array([]),
            "widthInPixels": .integer(equalResizePayloads ? 64 : 1200),
            "heightInPixels": .integer(equalResizePayloads ? 32 : 1920),
            "iconImage": .string(Self.headID),
            "fileVariantIds": .array(ordered.map { .string($0.contentID) }),
            "fileVariantPaths": .array(headOrder.map(AnyJSON.string)),
            "fileVariantChecksums": .array(ordered.map { $0.raw["NativeChecksum"]! }),
            "fileVariantMills": .array(headOrder.map { .string($0 == "/0/exif/" ? "/image/exif" : "/image/resize") }),
            "fileVariantKeys": .array(headOrder.map { .string(key($0)) }),
            "fileVariantOptions": .array(headOrder.map { .string("synthetic-native-options:" + $0) }),
            "fileVariantWidths": .array(headOrder.map { .integer(width($0)) }),
            "fileSourceChecksum": original.raw["SourceChecksum"]!,
        ]
        if !equalResizePayloads {
            details["camera"] = .string("Synthetic Camera")
            details["exposure"] = .string("1/100")
            details["focalRatio"] = .number(2.8)
            details["cameraIso"] = .integer(200)
            details["mediaArtistName"] = .string("Synthetic Artist")
            details["mediaArtistURL"] = .string("https://example.invalid/artist")
        }
        let imageRelations = ["widthInPixels", "heightInPixels"] +
            (equalResizePayloads ? [] : ["camera", "mediaArtistName", "mediaArtistURL"])
        let relationKeys = ["description", "fileExt"] + imageRelations + ["sizeInBytes", "addedDate"]
        let rootChildren = ["header", "file", "info"] + relationKeys
        let block = FilePlanFixture.block
        var blocks: [AnyJSON] = [
            block(Self.headID, "smartblock", .object([:]), rootChildren, .null),
            block("header", "layout", .object(["style": .integer(3)]), ["title", "featuredRelations"], .null),
            block("title", "text", FilePlanFixture.text("", style: 7, marks: .null), [],
                .object(["_detailsKey": .array([.string("name"), .string("done")])])),
            block("featuredRelations", "featuredRelations", .object([:]), [], .null),
            block("file", "file", .object([
                "hash": .string(""), "name": .string("Camera caption"), "type": .integer(2),
                "mime": .string(original.mime), "size": .string(String(summarySize)),
                "addedAt": .string("1700000003"), "targetObjectId": .string(Self.headID),
                "state": .integer(2), "style": .integer(0),
            ]), [], .null),
            block("info", "text", FilePlanFixture.text("File Information", style: 0, marks: .object([
                "marks": .array([.object(["range": .object(["from": .integer(0), "to": .integer(16)]),
                    "type": .integer(3), "param": .string("")])]),
            ])), [], .null),
        ]
        blocks += relationKeys.map { block($0, "relation", .object(["key": .string($0)]), [], .null) }
        let links = details.keys.sorted().map { AnyJSON.object(["key": .string($0), "format": .integer(Self.format($0))]) }
        base.heads = [.init(id: Self.headID, nativeType: 533, uniqueKey: "",
            snapshot: FilePlanFixture.envelope(details: details, objectTypes: ["ot-image"], blocks: blocks,
                relationLinks: links, fileInfo: .object([
                    "fileId": .string(Self.payloadID),
                    "encryptionKeys": .array(Self.paths.map {
                        .object(["path": .string($0), "key": .string(key($0))])
                    }),
                ])))]
    }

    func references() throws -> [AnyJSON] {
        var rows = try base.nativeReferenceRows()
        rows.append(FilePlanFixture.reference(owner: Self.headID, field: "details.iconImage[0]",
            target: Self.headID, payload: Self.payloadID))
        return FilePlanFixture.sortedReferences(rows)
    }

    func makePlan(references: [AnyJSON]? = nil) throws -> AnyHeartNativeCapturedFilePlan {
        try base.makePlan(references: references ?? self.references())
    }

    static func variant(path: String, mime: String = "image/jpeg", original: Bool? = nil,
                        equalResizePayloads: Bool = false, sourceChecksum: String = "SYNTHETIC-SOURCE",
                        extraPayloadByte: UInt8? = nil) throws -> AnyHeartNativeCapturedFilePlan.Variant {
        let isExif = path == "/0/exif/"
        let size = isExif ? 23 : equalResizePayloads ? 64 : path == "/0/large/" ? 128 : path == "/0/small/" ? 32 : 64
        let payload = Data(repeating: extraPayloadByte ?? (isExif ? 0x7b : equalResizePayloads ? 0x50 : UInt8(size)), count: size)
        let metadata = Data(("opaque-synthetic-fileinfo:" + path).utf8)
        let hash = AnyContentDigest.sha256(Data((payloadID + "\0" + path).utf8))
        let payloadPath = AnyContentDigest.sha256(Data(payloadID.utf8)) + "/" + hash + ".payload"
        let metadataPath = "metadata-" + hash + ".pb"
        let contentID = equalResizePayloads && !isExif ? "shared-native-resize-content" : "native-content:" + path
        let metadataID = "native-metadata:" + path
        let name = mime == "image/png" ? "capture.png" : "capture.jpg"
        let isOriginal = original ?? (path == "/0/original/")
        let nativeChecksum = equalResizePayloads && !isExif ? "SYNTHETIC-SHARED-NATIVE" : "SYNTHETIC-NATIVE:" + path
        let raw: AnyJSON = .object([
            "Path": .string(path), "ContentID": .string(contentID), "MetadataID": .string(metadataID),
            "Name": .string(name), "MIME": .string(mime), "NativeOriginalPath": .bool(isOriginal),
            "NativeChecksum": .string(nativeChecksum), "SourceChecksum": .string(sourceChecksum),
            "UploadChecksumMatches": .bool(false),
            "Payload": .object(["Path": .string(payloadPath), "SHA256": .string(AnyContentDigest.sha256(payload)),
                "Bytes": .integer(Int64(payload.count))]),
            "Metadata": .object(["Path": .string(metadataPath), "SHA256": .string(AnyContentDigest.sha256(metadata)),
                "Bytes": .integer(Int64(metadata.count))]),
        ])
        return .init(fileID: payloadID, path: path, contentID: contentID, metadataID: metadataID,
            name: name, mime: mime, original: isOriginal, payloadPath: payloadPath,
            payloadSHA256: AnyContentDigest.sha256(payload), payloadBytes: payload.count,
            metadataPath: metadataPath, metadataSHA256: AnyContentDigest.sha256(metadata),
            metadataBytes: metadata.count, raw: raw)
    }

    static func format(_ key: String) -> Int64 {
        if key == "iconImage" { return 5 }
        if ["widthInPixels", "heightInPixels", "focalRatio", "cameraIso"].contains(key) { return 2 }
        if key == "mediaArtistURL" { return 7 }
        return FilePlanFixture.format(key)
    }
}

private struct FilePlanFixture {
    static let accountID = "source-account"
    static let spaceID = "source-space"
    static let capture = String(repeating: "a", count: 64)
    static let witness = String(repeating: "b", count: 64)

    struct SourceRecord {
        let id: String
        var nativeType: Int64
        let uniqueKey: String
        var snapshot: AnyJSON

        func decoded() throws -> AnyHeartNativeSnapshotView {
            // These bytes are deliberately synthetic, not parsed protobuf.
            let canonical = try FilePlanFixture.encoded(snapshot)
            let opaque = Data(("synthetic-pb:" + id + ":" + AnyContentDigest.sha256(canonical)).utf8)
            let view: AnyJSON = .object([
                "Contract": .string("pinkha-native-snapshot-json-v1"),
                "SpaceID": .string(FilePlanFixture.spaceID), "ObjectID": .string(id),
                "NativeType": .integer(nativeType), "UniqueKey": .string(uniqueKey),
                "SnapshotSHA256": .string(AnyContentDigest.sha256(opaque)),
                "SnapshotBytes": .integer(Int64(opaque.count)), "Snapshot": snapshot,
            ])
            return try .init(jsonView: FilePlanFixture.encoded(view), snapshotBytes: opaque,
                sourceSpaceID: FilePlanFixture.spaceID, sourceObjectID: id)
        }

        mutating func setSnapshot(_ field: String, _ value: AnyJSON) throws {
            var fields = try XCTUnwrap(snapshot.object)
            fields[field] = value; snapshot = .object(fields)
        }

        mutating func setDetail(_ field: String, _ value: AnyJSON) throws {
            var details = try XCTUnwrap(snapshot["details"]?.object)
            details[field] = value
            try setSnapshot("details", .object(details))
        }
    }

    var definitions: [SourceRecord]
    var owners: [SourceRecord]
    var heads: [SourceRecord]
    var variants: [AnyHeartNativeCapturedFilePlan.Variant]

    init(headIDs: [String] = ["file-head-a"], payloadIDs: [String] = ["native-payload-a"],
         scalarHead: String? = "file-head-a", orderedHeads: [String]? = nil) throws {
        guard headIDs.count == payloadIDs.count else { throw FixtureError.invalid }
        var variants: [AnyHeartNativeCapturedFilePlan.Variant] = [], seen = Set<String>()
        for payload in payloadIDs where seen.insert(payload).inserted {
            variants.append(try Self.variant(payloadID: payload))
        }
        self.variants = variants
        heads = try zip(headIDs, payloadIDs).map { headID, payloadID in
            let variant = try XCTUnwrap(variants.first { $0.fileID == payloadID })
            return try Self.head(id: headID, variant: variant)
        }
        owners = [try Self.page(id: "source-page", scalarHead: scalarHead, orderedHeads: orderedHeads)]
        definitions = try Self.definitions()
    }

    func catalog() throws -> AnyHeartNativeDefinitionCatalog {
        try .init(sourceAccountID: Self.accountID, sourceSpaceID: Self.spaceID,
            captureManifestSHA256: Self.capture, sourceWitnessSHA256: Self.witness,
            snapshots: (definitions + owners + heads).map { try $0.decoded() })
    }

    func makePlan(references: [AnyJSON]? = nil, accountID: String = FilePlanFixture.accountID) throws
        -> AnyHeartNativeCapturedFilePlan {
        let catalog = try self.catalog()
        let snapshots = try (definitions + owners + heads).map { try $0.decoded() }
        let bindings = try owners.map { owner -> AnyHeartNativeCapturedFilePlan.Owner in
            .init(snapshot: try owner.decoded(), sourceKey: AnyHeartNativePageComposition.objectSourceKey(
                spaceID: Self.spaceID, objectID: owner.id))
        }
        return try .init(sourceAccountID: accountID, sourceSpaceID: Self.spaceID,
            captureManifestSHA256: Self.capture, sourceWitnessSHA256: Self.witness,
            snapshots: snapshots, variants: variants,
            references: try references ?? nativeReferenceRows(), owners: bindings, catalog: catalog)
    }

    /// Independent detached fixture transcription of native_file_references.go:
    /// self FileInfo, the actual raw array index, then each detail value index.
    /// It does not call the production planner or use a depth-first index.
    func nativeReferenceRows() throws -> [AnyJSON] {
        var rows: [AnyJSON] = []
        var payloadByHead: [Data: String] = [:]
        for head in heads {
            let payload = try XCTUnwrap(head.snapshot["fileInfo"]?["fileId"]?.string)
            payloadByHead[Data(head.id.utf8)] = payload
            rows.append(Self.reference(owner: head.id, field: "fileInfo.fileId", target: head.id, payload: payload))
            let blocks = try XCTUnwrap(head.snapshot["blocks"]?.array)
            let index = try XCTUnwrap(blocks.firstIndex { $0["id"] == .string("file") })
            rows.append(Self.reference(owner: head.id, field: "blocks[\(index)](file).file.targetObjectId",
                target: head.id, payload: payload))
        }
        for owner in owners {
            for key in ["attachment", "attachmentList"] {
                guard let value = owner.snapshot["details"]?[key] else { continue }
                let values = value.string.map { [AnyJSON.string($0)] } ?? value.array ?? []
                for (index, item) in values.enumerated() {
                    let id = try XCTUnwrap(item.string)
                    let payload = try XCTUnwrap(payloadByHead[Data(id.utf8)])
                    rows.append(Self.reference(owner: owner.id, field: "details.\(key)[\(index)]", target: id, payload: payload))
                }
            }
        }
        return Self.sortedReferences(rows)
    }

    func mapReferenceRows(_ rows: [AnyJSON], field: String,
        _ body: ([String: AnyJSON]) throws -> [String: AnyJSON]) throws -> [AnyJSON] {
        var found = 0
        let result = try rows.map { value -> AnyJSON in
            guard value["Field"] == .string(field) else { return value }
            found += 1; return .object(try body(XCTUnwrap(value.object)))
        }
        XCTAssertEqual(found, 1, "Fixture mutation must reach one exact native row")
        return Self.sortedReferences(result)
    }

    static func sortedReferences(_ rows: [AnyJSON]) -> [AnyJSON] {
        rows.sorted { lhs, rhs in
            for key in ["OwnerObjectID", "Field", "FileID"] {
                let a = lhs[key]?.string ?? "", b = rhs[key]?.string ?? ""
                if !a.utf8.elementsEqual(b.utf8) { return a.utf8.lexicographicallyPrecedes(b.utf8) }
            }
            return false
        }
    }

    static func reference(owner: String, field: String, target: String, payload: String) -> AnyJSON {
        .object(["OwnerObjectID": .string(owner), "Field": .string(field),
            "TargetObjectID": .string(target), "FileID": .string(payload), "LegacyFileID": .bool(false)])
    }

    static func variant(payloadID: String, path: String = "/0/", original: Bool = true) throws
        -> AnyHeartNativeCapturedFilePlan.Variant {
        let payload = Data(repeating: 0x41, count: 8192), metadata = Data("synthetic-native-metadata".utf8)
        let variantHash = AnyContentDigest.sha256(Data((payloadID + "\0" + path).utf8))
        let payloadPath = AnyContentDigest.sha256(Data(payloadID.utf8)) + "/" + variantHash + ".payload"
        let metadataPath = "metadata-" + variantHash + ".pb"
        let payloadSHA = AnyContentDigest.sha256(payload), metadataSHA = AnyContentDigest.sha256(metadata)
        let raw: AnyJSON = .object([
            "Path": .string(path), "ContentID": .string("synthetic-content-" + payloadID),
            "MetadataID": .string("synthetic-meta-" + payloadID), "Name": .string("report.txt"),
            "MIME": .string("text/plain"), "NativeOriginalPath": .bool(original),
            "NativeChecksum": .string("SYNTHETIC-BASE32-NATIVE-CHECKSUM"), "SourceChecksum": .string(""),
            "UploadChecksumMatches": .bool(false),
            "Payload": .object(["Path": .string(payloadPath), "SHA256": .string(payloadSHA), "Bytes": .integer(8192)]),
            "Metadata": .object(["Path": .string(metadataPath), "SHA256": .string(metadataSHA), "Bytes": .integer(Int64(metadata.count))]),
        ])
        return .init(fileID: payloadID, path: path, contentID: "synthetic-content-" + payloadID,
            metadataID: "synthetic-meta-" + payloadID, name: "report.txt", mime: "text/plain", original: original,
            payloadPath: payloadPath, payloadSHA256: payloadSHA, payloadBytes: payload.count,
            metadataPath: metadataPath, metadataSHA256: metadataSHA, metadataBytes: metadata.count, raw: raw)
    }

    static func page(id: String, scalarHead: String?, orderedHeads: [String]?) throws -> SourceRecord {
        var details: [String: AnyJSON] = ["name": .string("Source page")]
        if let scalarHead { details["attachment"] = .string(scalarHead) }
        if let orderedHeads { details["attachmentList"] = .array(orderedHeads.map(AnyJSON.string)) }
        let root = block(id: id, kind: "smartblock", content: .object([:]), children: [])
        return .init(id: id, nativeType: 16, uniqueKey: "", snapshot: envelope(
            details: details, objectTypes: ["ot-page"], blocks: [root], relationLinks: [], fileInfo: .null))
    }

    static func head(id: String, variant: AnyHeartNativeCapturedFilePlan.Variant) throws -> SourceRecord {
        let details: [String: AnyJSON] = [
            "name": .string("report"), "fileExt": .string("txt"), "fileMimeType": .string("text/plain"),
            "fileId": .string(variant.fileID), "layout": .integer(6), "fileIndexingStatus": .integer(1),
            "sizeInBytes": .integer(Int64(variant.payloadBytes)), "addedDate": .integer(1_700_000_000),
            "lastModifiedDate": .integer(1_700_000_001), "isReadonly": .bool(false),
            "description": .string(""), "featuredRelations": .array([]),
            "fileVariantIds": .array([.string(variant.contentID)]),
            "fileVariantPaths": .array([.string(variant.path)]),
            "fileVariantChecksums": .array([variant.raw["NativeChecksum"]!]),
            "fileVariantMills": .array([.string("/blob")]), "fileVariantKeys": .array([.string("fixture-key")]),
            "fileVariantOptions": .array([.string("{}")]), "fileVariantWidths": .array([.integer(0)]),
            "fileSourceChecksum": variant.raw["SourceChecksum"]!,
        ]
        let rootChildren = ["header", "file", "info", "description", "fileExt", "sizeInBytes", "addedDate"]
        // Start with the generated tree order. The focused permutation test
        // moves the raw file row while retaining every native child-order edge,
        // making the captured array index differ from the depth-first index.
        let blocks: [AnyJSON] = [
            block(id: id, kind: "smartblock", content: .object([:]), children: rootChildren),
            block(id: "header", kind: "layout", content: .object(["style": .integer(3)]), children: ["title", "featuredRelations"]),
            block(id: "title", kind: "text", content: text("", style: 7, marks: .null), children: [],
                fields: .object(["_detailsKey": .array([.string("name"), .string("done")])])),
            block(id: "featuredRelations", kind: "featuredRelations", content: .object([:]), children: []),
            block(id: "file", kind: "file", content: .object([
                "hash": .string(""), "name": .string("report"), "type": .integer(1), "mime": .string("text/plain"),
                "size": .string(String(variant.payloadBytes)), "addedAt": .string("1700000000"),
                "targetObjectId": .string(id), "state": .integer(2), "style": .integer(0),
            ]), children: []),
            block(id: "info", kind: "text", content: text("File Information", style: 0, marks: .object([
                "marks": .array([.object(["range": .object(["from": .integer(0), "to": .integer(16)]),
                    "type": .integer(3), "param": .string("")])]),
            ])), children: []),
            block(id: "description", kind: "relation", content: .object(["key": .string("description")]), children: []),
            block(id: "fileExt", kind: "relation", content: .object(["key": .string("fileExt")]), children: []),
            block(id: "sizeInBytes", kind: "relation", content: .object(["key": .string("sizeInBytes")]), children: []),
            block(id: "addedDate", kind: "relation", content: .object(["key": .string("addedDate")]), children: []),
        ]
        let links = details.keys.sorted().map {
            AnyJSON.object(["key": .string($0), "format": .integer(format($0))])
        }
        return .init(id: id, nativeType: 533, uniqueKey: "", snapshot: envelope(
            details: details, objectTypes: ["ot-file"], blocks: blocks, relationLinks: links,
            fileInfo: .object(["fileId": .string(variant.fileID), "encryptionKeys": .array([
                .object(["path": .string(variant.path), "key": .string("fixture-key")]),
            ])])))
    }

    static func definitions() throws -> [SourceRecord] {
        // These are synthetic captured descriptors. No registry descriptor is
        // converted into a native head, and no actual native override is claimed.
        let keys = ["name", "attachment", "attachmentList", "fileExt", "fileMimeType", "fileId",
            "layout", "fileIndexingStatus", "sizeInBytes", "addedDate", "lastModifiedDate", "isReadonly",
            "description", "featuredRelations", "fileVariantIds", "fileVariantPaths", "fileVariantChecksums",
            "fileVariantMills", "fileVariantKeys", "fileVariantOptions", "fileVariantWidths", "fileSourceChecksum"]
        var rows = keys.map { key in
            SourceRecord(id: "rel-" + key, nativeType: 521, uniqueKey: "rel-" + key, snapshot: envelope(
                details: ["name": .string(key), "description": .string(""),
                    "relationKey": .string(key), "relationFormat": .integer(format(key)),
                    "relationMaxCount": .integer(key == "attachment" ? 1 : 0),
                    "relationReadonlyValue": .bool(false), "relationDefaultValue": .null,
                    "relationFormatObjectTypes": .array([])],
                objectTypes: [], blocks: [], relationLinks: [], fileInfo: .null))
        }
        for (id, key, layout) in [("type-page", "page", Int64(0)), ("type-file", "file", Int64(6))] {
            rows.append(.init(id: id, nativeType: 528, uniqueKey: "ot-" + key, snapshot: envelope(
                details: ["name": .string(key), "description": .string(""), "recommendedLayout": .integer(layout)],
                objectTypes: [], blocks: [], relationLinks: [], fileInfo: .null)))
        }
        return rows
    }

    static func format(_ key: String) -> Int64 {
        if key == "attachment" || key == "attachmentList" { return 5 }
        if key == "isReadonly" { return 6 }
        if ["layout", "fileIndexingStatus", "sizeInBytes", "fileVariantWidths"].contains(key) { return 2 }
        if ["addedDate", "lastModifiedDate"].contains(key) { return 4 }
        if key == "featuredRelations" { return 100 }
        return 0
    }

    static func envelope(details: [String: AnyJSON], objectTypes: [String], blocks: [AnyJSON],
                         relationLinks: [AnyJSON], fileInfo: AnyJSON) -> AnyJSON {
        .object(["blocks": .array(blocks), "details": .object(details), "fileKeys": .object([:]),
            "extraRelations": .array([]), "objectTypes": .array(objectTypes.map(AnyJSON.string)),
            "collections": .object([:]), "removedCollectionKeys": .array([]),
            "relationLinks": .array(relationLinks), "key": .string(""),
            "originalCreatedTimestamp": .string("1700000000"), "fileInfo": fileInfo])
    }

    static func block(id: String, kind: String, content: AnyJSON, children: [String],
                      fields: AnyJSON = .null) -> AnyJSON {
        .object(["id": .string(id), "fields": fields,
            "restrictions": .object(["read": .bool(false), "edit": .bool(true), "remove": .bool(true),
                "drag": .bool(true), "dropOn": .bool(true)]),
            "childrenIds": .array(children.map(AnyJSON.string)), "backgroundColor": .string(""),
            "align": .integer(0), "verticalAlign": .integer(0), kind: content])
    }

    static func text(_ value: String, style: Int64, marks: AnyJSON) -> AnyJSON {
        .object(["text": .string(value), "style": .integer(style), "marks": marks, "checked": .bool(false),
            "color": .string(""), "iconEmoji": .string(""), "iconImage": .string("")])
    }

    static func encoded(_ value: AnyJSON) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }
    enum FixtureError: Error { case invalid }
}

private struct CapturedImageBundleFixture {
    let bundle: AnyHeartNativeSpaceBundle
    let members: [String: Data]
    let archive: AnyHeartNativePreservationArchive

    init(raw: ImagePlanFixture, references supplied: [AnyJSON]? = nil) throws {
        let records = raw.base.definitions + raw.base.owners + raw.base.heads
        let snapshots = try records.map { try $0.decoded() }
        let acl = "fixture-native-acl"
        let headIDs = (records.map(\.id) + [acl]).sorted { $0.utf8.lexicographicallyPrecedes($1.utf8) }
        let nonce = Data(repeating: 0x52, count: 32)
        func u64(_ value: UInt64) -> Data {
            Data(stride(from: 56, through: 0, by: -8).map { UInt8((value >> UInt64($0)) & 255) })
        }
        func field(_ data: Data) -> Data { u64(UInt64(data.count)) + data }
        func number(_ value: Int) -> Data { field(u64(UInt64(value))) }
        let collections: [(String, [(Data, Data)])] = [
            ("fixture-native-acl", [(Data([3]) + Data("fixture-row".utf8) + Data([0]), Data([7, 0]))]),
            ("heads", headIDs.map { (Data([3]) + Data($0.utf8) + Data([0]), Data([7, 0])) })
        ]
        var witness = field(Data("pinkha-localstore-witness-v1".utf8)) +
            field(Data("anyenc-v1.0.3-decoded-value-roundtrip-v1".utf8)) +
            field(Data("heart-owned-local-store-v1".utf8)) + field(nonce) +
            field(Data(FilePlanFixture.spaceID.utf8)) + number(1) + number(collections.count)
        var coverage: [AnyJSON] = [], rowCount = 0, valueBytes = 0
        for (name, rows) in collections {
            witness.append(field(Data(name.utf8))); witness.append(number(rows.count))
            var count = 0
            for (key, value) in rows {
                witness.append(field(key)); witness.append(field(value)); count += value.count
            }
            coverage.append(.object(["NameSHA256": .string(AnyContentDigest.sha256(Data(name.utf8))),
                "Rows": .integer(Int64(rows.count)), "EncodedValueBytes": .integer(Int64(count)),
                "UnresolvedCollection": .bool(false)]))
            rowCount += rows.count; valueBytes += count
        }
        var members: [String: Data] = ["native-source-rows.witness": witness]
        func member(_ path: String, _ bytes: Data) -> AnyJSON {
            .object(["Path": .string(path), "SHA256": .string(AnyContentDigest.sha256(bytes)),
                     "Bytes": .integer(Int64(bytes.count))])
        }
        var objects: [AnyJSON] = [], trees: [AnyJSON] = [], objectReceipts: [AnyJSON] = []
        var snapshotBytes = 0
        for snapshot in snapshots {
            let digest = AnyContentDigest.sha256(Data(snapshot.sourceObjectID.utf8))
            let stem = "snapshot-" + digest
            members[stem + ".pb"] = snapshot.protobufBytes
            members[stem + ".json"] = snapshot.jsonViewBytes
            objects.append(.object(["ObjectID": .string(snapshot.sourceObjectID), "NativeType": .integer(snapshot.nativeType),
                "UniqueKey": .string(snapshot.uniqueKey), "Snapshot": member(stem + ".pb", snapshot.protobufBytes),
                "NativeJSONView": member(stem + ".json", snapshot.jsonViewBytes)]))
            trees.append(.object(["ObjectID": .string(snapshot.sourceObjectID), "NativeType": .integer(snapshot.nativeType),
                                  "Status": .string("captured-current-snapshot")]))
            objectReceipts.append(.object(["ObjectSHA256": .string(digest),
                "Version": .string("native-raw-object-snapshot-v1"), "SmartBlockType": .integer(snapshot.nativeType),
                "SnapshotSHA256": .string(snapshot.snapshotSHA256), "SnapshotBytes": .integer(Int64(snapshot.protobufBytes.count)),
                "NativeIdentityBoundUnderTreeLock": .bool(true)]))
            snapshotBytes += snapshot.protobufBytes.count
        }
        var files: [AnyJSON] = [], payloadBytes = 0, metadataBytes = 0
        let grouped = Dictionary(grouping: raw.base.variants, by: \.fileID)
        for fileID in grouped.keys.sorted() {
            let variants = try XCTUnwrap(grouped[fileID]).sorted { $0.path < $1.path }
            for variant in variants {
                let byte: UInt8 = variant.path == "/0/exif/" ? 0x7b :
                    raw.equalResizePayloads ? 0x50 : UInt8(variant.payloadBytes)
                let payload = Data(repeating: byte, count: variant.payloadBytes)
                let metadata = Data(("opaque-synthetic-fileinfo:" + variant.path).utf8)
                guard AnyContentDigest.sha256(payload) == variant.payloadSHA256,
                      AnyContentDigest.sha256(metadata) == variant.metadataSHA256 else {
                    throw FilePlanFixture.FixtureError.invalid
                }
                members[variant.payloadPath] = payload; members[variant.metadataPath] = metadata
                payloadBytes += payload.count; metadataBytes += metadata.count
            }
            files.append(.object(["FileID": .string(fileID), "Variants": .array(variants.map(\.raw))]))
        }
        let references = try supplied ?? raw.references()
        let witnessSHA = AnyContentDigest.sha256(witness)
        let accountSHA = AnyContentDigest.sha256(Data(FilePlanFixture.accountID.utf8))
        let spaceSHA = AnyContentDigest.sha256(Data(FilePlanFixture.spaceID.utf8))
        let aclHeadSHA = AnyContentDigest.sha256(Data("synthetic-acl-head".utf8))
        let native: AnyJSON = .object([
            "Version": .string("native-localstore-witness-v1"),
            "Encoding": .string("anyenc-v1.0.3-decoded-value-roundtrip-v1"),
            "Authority": .string("heart-owned-local-store-v1"), "OwnerSHA256": .string(AnyContentDigest.sha256(nonce)),
            "SpaceSHA256": .string(spaceSHA), "WitnessSHA256": .string(witnessSHA), "Generation": .integer(1),
            "Collections": .integer(Int64(collections.count)), "CollectionCoverage": .array(coverage),
            "Rows": .integer(Int64(rowCount)), "EncodedValueBytes": .integer(Int64(valueBytes)),
            "LocalDecodedRowsComplete": .bool(true)
        ])
        let inventory: AnyJSON = .object([
            "Version": .string("native-tree-identity-inventory-v2"), "SpaceSHA256": .string(spaceSHA),
            "SourceWitnessSHA256": .string(witnessSHA), "ACLHeadSHA256": .string(aclHeadSHA),
            "Generation": .integer(1), "Trees": .integer(Int64(trees.count)), "AllHeadRowsAccounted": .bool(true),
            "OtherCollections": .integer(0), "OtherCollectionRows": .integer(0),
            "KeyValueStores": .integer(0), "KeyValueRows": .integer(0)
        ])
        let source: AnyJSON = .object([
            "version": .string("loaded-account-native-witness-v1"),
            "accountAuthority": .string("held-application-account-directory-lease-v1"),
            "sessionAuthority": .string("validated-native-full-unassociated-session-v1"),
            "accountSHA256": .string(accountSHA),
            "accountDirectorySHA256": .string(AnyContentDigest.sha256(Data("synthetic-private-directory".utf8))),
            "accountSessionAuthorizedAtCapture": .bool(true), "nativeIdentityCensusRequired": .bool(true),
            "source": .object(["version": .string("loaded-native-acl-witness-v1"),
                "accountSHA256": .string(accountSHA), "spaceSHA256": .string(spaceSHA),
                "alreadyLoaded": .bool(true), "aclReadAuthorizedAtCapture": .bool(true),
                "aclIdSHA256": .string(AnyContentDigest.sha256(Data(acl.utf8))),
                "aclHeadSHA256": .string(aclHeadSHA), "native": native])
        ])
        let receipt: AnyJSON = .object([
            "Version": .string("loaded-account-native-space-source-v1"), "Source": source, "Inventory": inventory,
            "AccountSessionAuthorizedAtFinalCapture": .bool(true), "AllNativeHeadRowsAccounted": .bool(true),
            "CapturedSnapshotsBoundToUnchangedCheckpoint": .bool(true), "OriginalNativeHistoryRowsRetained": .bool(true),
            "IndexResolverSnapshotBound": .bool(true), "Objects": .array(objectReceipts),
            "NativeTrees": .integer(Int64(trees.count)), "CapturedObjects": .integer(Int64(objects.count)),
            "CapturedFiles": .integer(Int64(files.count)), "FileReferences": .integer(Int64(references.count)),
            "UnresolvedEntries": .integer(0), "ClosedResolverUnmapped": .integer(0),
            "SnapshotBytes": .integer(Int64(snapshotBytes)), "MetadataBytes": .integer(Int64(metadataBytes)),
            "PlaintextBytes": .integer(Int64(payloadBytes)), "Tombstones": .integer(0), "SettingsTrees": .integer(0),
            "UnsupportedTrees": .integer(0), "AllCurrentObjectsCaptured": .bool(true),
            "CurrentFilePayloadCompleteness": .bool(true), "PermitsDestinationWrites": .bool(false)
        ])
        let manifest = try FilePlanFixture.encoded(.object([
            "Contract": .string("pinkha-native-whole-source-bundle-v1"), "Receipt": receipt,
            "SourceRows": member("native-source-rows.witness", witness),
            "Trees": .array(trees), "Objects": .array(objects), "Files": .array(files),
            "FileReferences": .array(references), "Gaps": .array([]), "ResolverUnmapped": .array([]),
            "BundledDefinitionsUsed": .array([]), "BundledDefinitions": .array([]), "RetainedOtherCollections": .array([])
        ]))
        let bundle = try AnyHeartNativeSpaceBundle(manifest: manifest,
            sourceAccountID: FilePlanFixture.accountID, sourceSpaceID: FilePlanFixture.spaceID) {
                try XCTUnwrap(members[$0.path])
            }
        self.bundle = bundle; self.members = members
        archive = try AnyHeartNativePreservationArchive(capturedBundle: bundle) {
            try XCTUnwrap(members[$0.path])
        }
    }

    func plan(_ preservation: AnyHeartNativeSourcePreservation) throws -> AnyDestinationMigrationPlan {
        try preservation.preservationPlan(workspace: .init(accountID: "destination-account", spaceID: "destination-space"),
            storeID: "synthetic-store", planID: String(repeating: "7", count: 64))
    }
}

extension FilePlanFixture {
    static func currentDocument(sizes: [Int] = [8192]) throws -> Self {
        guard sizes.count == 1 || sizes.count == 2, sizes.allSatisfy({ $0 > 0 && $0 <= 8192 }) else {
            throw FixtureError.invalid
        }
        let heads = sizes.count == 1 ? ["file-head-a"] : ["file-head-a", "file-head-b"]
        let payloads = sizes.count == 1 ? ["native-payload-a"] : ["native-payload-a", "native-payload-b"]
        var raw = try Self(headIDs: heads, payloadIDs: payloads, scalarHead: "file-head-a",
                           orderedHeads: sizes.count == 1 ? nil : ["file-head-b", "file-head-a", "file-head-b"])
        raw.variants = try zip(payloads, sizes).map { try variant(payloadID: $0.0, byteCount: $0.1) }
        raw.heads = try zip(heads, raw.variants).map { try head(id: $0.0, variant: $0.1) }
        for (key, format, name, description) in [
            ("name", Int64(1), "Name", "Name of the object"), ("description", Int64(0), "Description", "")
        ] {
            let index = try XCTUnwrap(raw.definitions.firstIndex { $0.id == "rel-" + key })
            for (field, value) in [("name", AnyJSON.string(name)), ("description", .string(description)),
                                   ("relationFormat", .integer(format)), ("relationMaxCount", .integer(1)),
                                   ("relationFormatIncludeTime", .bool(false))] {
                try raw.definitions[index].setDetail(field, value)
            }
        }
        // The shared name descriptor is now the actual canonical shorttext
        // shape, so its captured file-head relation link must match that format.
        for index in raw.heads.indices {
            let links = try XCTUnwrap(raw.heads[index].snapshot["relationLinks"]?.array).map { value -> AnyJSON in
                guard value["key"] == .string("name") else { return value }
                return .object(["key": .string("name"), "format": .integer(1)])
            }
            try raw.heads[index].setSnapshot("relationLinks", .array(links))
        }
        func block(_ id: String, kind: String, content: AnyJSON, children: [String],
                   restrictions: [String: Bool], fields: AnyJSON = .null) throws -> AnyJSON {
            var row = try XCTUnwrap(Self.block(id: id, kind: kind, content: content,
                                              children: children, fields: fields).object)
            row["restrictions"] = .object(restrictions.mapValues(AnyJSON.bool))
            return .object(row)
        }
        let rootRestrictions = ["read": false, "edit": false, "remove": false, "drag": false, "dropOn": false]
        let headerRestrictions = ["read": false, "edit": true, "remove": true, "drag": true, "dropOn": true]
        let boundRestrictions = ["read": false, "edit": false, "remove": true, "drag": true, "dropOn": true]
        let blocks = try [
            block("source-page", kind: "smartblock", content: .object([:]), children: ["header"],
                  restrictions: rootRestrictions),
            block("header", kind: "layout", content: .object(["style": .integer(3)]), children: ["title", "featuredRelations"],
                  restrictions: headerRestrictions),
            block("title", kind: "text", content: text("", style: 7, marks: .null), children: [],
                  restrictions: boundRestrictions, fields: .object(["_detailsKey": .array([.string("name"), .string("done")])])),
            block("featuredRelations", kind: "featuredRelations", content: .object([:]), children: [],
                  restrictions: boundRestrictions)
        ]
        try raw.owners[0].setSnapshot("blocks", .array(blocks))
        try raw.owners[0].setSnapshot("originalCreatedTimestamp", .string("0"))
        return raw
    }

    static func variant(payloadID: String, byteCount: Int) throws -> AnyHeartNativeCapturedFilePlan.Variant {
        let original = try variant(payloadID: payloadID)
        let payload = Data(repeating: 0x41, count: byteCount), digest = AnyContentDigest.sha256(payload)
        var fields = try XCTUnwrap(original.raw.object)
        fields["Payload"] = .object(["Path": .string(original.payloadPath),
            "SHA256": .string(digest), "Bytes": .integer(Int64(byteCount))])
        return .init(fileID: original.fileID, path: original.path, contentID: original.contentID,
            metadataID: original.metadataID, name: original.name, mime: original.mime, original: original.original,
            payloadPath: original.payloadPath, payloadSHA256: digest, payloadBytes: byteCount,
            metadataPath: original.metadataPath, metadataSHA256: original.metadataSHA256,
            metadataBytes: original.metadataBytes, raw: .object(fields))
    }
}


private extension ImagePlanFixture {
    mutating func useCurrentPageConstructor() throws {
        let page = try FilePlanFixture.currentDocument()
        base.owners = page.owners
        try base.owners[0].setDetail("attachment", .string(Self.headID))
        let before = Dictionary(uniqueKeysWithValues: page.definitions.map { ($0.id, $0) })
        base.definitions = base.definitions.map { before[$0.id] ?? $0 }
        for index in base.heads.indices {
            let links = try XCTUnwrap(base.heads[index].snapshot["relationLinks"]?.array).map { value -> AnyJSON in
                guard value["key"] == .string("name") else { return value }
                return .object(["key": .string("name"), "format": .integer(1)])
            }
            try base.heads[index].setSnapshot("relationLinks", .array(links))
        }
    }
}


/// New opt-in rendition controls. The preceding twelve image-original methods
/// and their fixture bodies are retained as compile-only dependencies for this
/// selection. Every bundle here is explicitly synthetic; no method creates a
/// native account/lease, saved native completion, Image Type or thumbnail UI.
final class NativeCapturedRenditionPlanTests: XCTestCase {
    func testVerifiedCaptureBindsThreeExplicitPathsToOneOriginalAndOwner() throws {
        var raw = try ImagePlanFixture()
        try raw.useCurrentPageConstructor()
        let fixture = try CapturedImageBundleFixture(raw: raw)
        let current = try AnyHeartNativeContentComposition(bundle: fixture.bundle, includeCapturedRenditions: true)
        let files = try XCTUnwrap(current.capturedFiles)
        let rendition = try XCTUnwrap(current.capturedRenditions)
        let original = try XCTUnwrap(files.entries.first)
        XCTAssertEqual(files.entries.count, 1)
        XCTAssertEqual(rendition.entries.map { $0.role.rawValue }, ["large", "small", "exif"])
        XCTAssertEqual(Set(rendition.entries.map(\.sourceKey)).count, 3)
        XCTAssertEqual(rendition.originalFilePlanSHA256, files.contentSHA256)
        XCTAssertFalse(rendition.grantsNativeAuthority)
        XCTAssertFalse(rendition.providesImageType)
        for entry in rendition.entries {
            let source = try XCTUnwrap(fixture.bundle.fileVariants.first {
                $0.variantPath == entry.role.sourcePath
            })
            XCTAssertEqual(entry.originalSourceKey, original.sourceKey)
            XCTAssertEqual(entry.ownerSourceKey, original.ownerSourceKey)
            XCTAssertEqual(entry.sourceOwnerID, original.sourceOwnerID)
            XCTAssertEqual(entry.sourceHeadID, ImagePlanFixture.headID)
            XCTAssertEqual(entry.sourcePayloadID, ImagePlanFixture.payloadID)
            XCTAssertEqual(entry.payloadPath, source.payload.path)
            XCTAssertEqual(entry.payloadSHA256, source.payload.sha256)
            XCTAssertEqual(entry.metadataPath, source.metadata.path)
            XCTAssertEqual(entry.metadataSHA256, source.metadata.sha256)
            XCTAssertEqual(entry.capturedMetadata, source.raw)
            XCTAssertEqual(entry.size, Int64(source.payload.byteCount))
            XCTAssertEqual(AnyContentDigest.sha256(try XCTUnwrap(fixture.members[entry.payloadPath])),
                           entry.payloadSHA256)
            guard case .rendition(let owner, let originalKey, let tag, let name, let mime, let size, let digest)
                    = entry.item.operation else { return XCTFail("Expected typed rendition operation") }
            XCTAssertEqual(owner, .mapped(sourceKey: original.ownerSourceKey, slot: .objectID, encoding: .rawID))
            XCTAssertEqual(originalKey, original.sourceKey)
            XCTAssertEqual(tag, entry.role.nativeTag)
            XCTAssertEqual(name, source.name); XCTAssertEqual(mime, source.mimeType)
            XCTAssertEqual(size, entry.size); XCTAssertEqual(digest, entry.payloadSHA256)
        }

        var otherRaw = try ImagePlanFixture(equalResizePayloads: true)
        try otherRaw.useCurrentPageConstructor()
        let other = try CapturedImageBundleFixture(raw: otherRaw)
        let otherContent = try AnyHeartNativeContentComposition(bundle: other.bundle)
        let catalog = try AnyHeartNativeDefinitionCatalog(bundle: fixture.bundle)
        let selection = try AnyHeartNativeContentSelection(bundle: fixture.bundle, catalog: catalog)
        XCTAssertThrowsError(try AnyHeartNativeCapturedRenditionPlan(bundle: fixture.bundle, catalog: catalog,
            selection: selection, originalFiles: XCTUnwrap(otherContent.capturedFiles))) {
            XCTAssertEqual($0 as? AnyHeartNativeCapturedFilePlanError, .sourceBinding)
        }
    }

    func testOptInChangesFreshPlanWithoutChangingExistingOriginalItems() throws {
        var raw = try ImagePlanFixture()
        try raw.useCurrentPageConstructor()
        let fixture = try CapturedImageBundleFixture(raw: raw)
        let defaults = try AnyHeartNativeSourcePreservation(capturedBundle: fixture.bundle, archive: fixture.archive)
        let explicitOriginalOnly = try AnyHeartNativeSourcePreservation(capturedBundle: fixture.bundle,
            archive: fixture.archive, includeCapturedRenditions: false)
        let opted = try AnyHeartNativeSourcePreservation(capturedBundle: fixture.bundle,
            archive: fixture.archive, includeCapturedRenditions: true)
        let oldPlan = try fixture.plan(defaults), explicitPlan = try fixture.plan(explicitOriginalOnly)
        let newPlan = try fixture.plan(opted)
        try oldPlan.requireExecutable(); try newPlan.requireExecutable()
        XCTAssertEqual(oldPlan.canonicalBytes, explicitPlan.canonicalBytes)
        XCTAssertNil(defaults.currentContent.capturedRenditions)
        XCTAssertEqual(newPlan.items.count, oldPlan.items.count + 3)
        XCTAssertEqual(newPlan.items.filter { $0.operation.kind != AnyPreparedRenditionIntent.kind }, oldPlan.items)
        XCTAssertEqual(newPlan.source.sourceObjectIDs, oldPlan.source.sourceObjectIDs)
        XCTAssertNotEqual(newPlan.canonicalBytes, oldPlan.canonicalBytes)
        XCTAssertNotEqual(newPlan.binding.planSHA256, oldPlan.binding.planSHA256)
        XCTAssertEqual(opted.archive.bytes, defaults.archive.bytes)
        XCTAssertEqual(opted.retainedFileHeadIDs, defaults.retainedFileHeadIDs)
        XCTAssertEqual(opted.retainedFileSchemaIDs, defaults.retainedFileSchemaIDs)
        XCTAssertFalse(opted.allImportedTypesUsable)
        let rendition = try XCTUnwrap(opted.currentContent.capturedRenditions)
        for entry in rendition.entries {
            let originalIndex = try XCTUnwrap(newPlan.items.firstIndex { $0.sourceKey == entry.originalSourceKey })
            let renditionIndex = try XCTUnwrap(newPlan.items.firstIndex { $0.sourceKey == entry.sourceKey })
            XCTAssertLessThan(originalIndex, renditionIndex)
            guard case .file = newPlan.items[originalIndex].operation else {
                return XCTFail("Rendition ancestry must remain an original file operation")
            }
        }
        // The test deliberately holds the same planID to demonstrate the
        // immutable plan hash changes. Product use must supply a fresh planID;
        // no existing journal or native intent is adopted by this assertion.
    }

    func testGenericAndZeroFileOptInPreservePlanBytesWithoutNewRenditionContract() throws {
        let generic = try Self.genericBundle()
        var noFiles = try ImagePlanFixture()
        try noFiles.useCurrentPageConstructor()
        noFiles.base.heads = []; noFiles.base.variants = []
        try noFiles.base.owners[0].setDetail("attachment", .array([]))
        let empty = try CapturedImageBundleFixture(raw: noFiles, references: [])
        for fixture in [generic, empty] {
            let original = try AnyHeartNativeSourcePreservation(capturedBundle: fixture.bundle, archive: fixture.archive)
            let optIn = try AnyHeartNativeSourcePreservation(capturedBundle: fixture.bundle,
                archive: fixture.archive, includeCapturedRenditions: true)
            XCTAssertNil(original.currentContent.capturedRenditions)
            XCTAssertNil(optIn.currentContent.capturedRenditions)
            XCTAssertEqual(optIn.currentContent.contentSHA256, original.currentContent.contentSHA256)
            XCTAssertEqual(optIn.contentSHA256, original.contentSHA256)
            XCTAssertEqual(try fixture.plan(optIn).canonicalBytes, try fixture.plan(original).canonicalBytes)
            XCTAssertFalse(optIn.items.contains { $0.operation.kind == AnyPreparedRenditionIntent.kind })
            XCTAssertEqual(optIn.archive.bytes, original.archive.bytes)
        }
        XCTAssertEqual(generic.bundle.fileVariants.count, 1)
        XCTAssertTrue(empty.bundle.fileVariants.isEmpty)
        XCTAssertTrue(empty.bundle.fileReferences.isEmpty)
        // This is a current synthetic no-op byte invariant. It is not a rerun
        // or a reserialization claim about the retained original v1 archive.
    }

    func testEqualPayloadAssociationsStayDistinctAndExifRemainsOpaque() throws {
        var raw = try ImagePlanFixture(equalResizePayloads: true, sharedKeys: true)
        try raw.useCurrentPageConstructor()
        let fixture = try CapturedImageBundleFixture(raw: raw)
        let current = try AnyHeartNativeContentComposition(bundle: fixture.bundle, includeCapturedRenditions: true)
        let rendition = try XCTUnwrap(current.capturedRenditions)
        let large = try XCTUnwrap(rendition.entries.first { $0.role == .large })
        let small = try XCTUnwrap(rendition.entries.first { $0.role == .small })
        let exif = try XCTUnwrap(rendition.entries.first { $0.role == .exif })
        XCTAssertEqual(large.payloadSHA256, small.payloadSHA256)
        XCTAssertEqual(large.capturedMetadata["ContentID"], small.capturedMetadata["ContentID"])
        XCTAssertNotEqual(large.sourceKey, small.sourceKey)
        XCTAssertNotEqual(large.payloadPath, small.payloadPath)
        XCTAssertNotEqual(large.role.nativeTag, small.role.nativeTag)
        XCTAssertEqual(rendition.entries.count, 3)
        XCTAssertEqual(exif.role.sourcePath, "/0/exif/")
        XCTAssertEqual(exif.mime, "image/jpeg")
        XCTAssertEqual(try XCTUnwrap(fixture.members[exif.payloadPath]), Data(repeating: 0x7b, count: 23))
        XCTAssertEqual(exif.capturedMetadata["MIME"], .string("image/jpeg"))
        XCTAssertFalse(rendition.providesImageType,
            "The native source MIME label does not decode EXIF or prove thumbnail rendering")
    }

    func testColdArchiveReconstructsOptInGraphAndRetainsOriginalClosureRefusals() throws {
        var raw = try ImagePlanFixture()
        try raw.useCurrentPageConstructor()
        let fixture = try CapturedImageBundleFixture(raw: raw)
        let initial = try AnyHeartNativeSourcePreservation(capturedBundle: fixture.bundle,
            archive: fixture.archive, includeCapturedRenditions: true)
        let initialPlan = try fixture.plan(initial)
        let restored = try AnyHeartNativePreservationArchive.restore(fixture.archive.bytes, expected: fixture.archive.binding)
        let archive = try AnyHeartNativePreservationArchive(capturedBundle: restored.bundle,
            memberData: restored.capturedMemberData)
        let cold = try AnyHeartNativeSourcePreservation(bundle: restored.bundle, definitionEvidence: restored.definitionEvidence,
            archive: archive, includeCapturedRenditions: true)
        let oldMode = try AnyHeartNativeSourcePreservation(capturedBundle: restored.bundle, archive: archive)
        XCTAssertEqual(archive.bytes, fixture.archive.bytes)
        XCTAssertEqual(try fixture.plan(cold).canonicalBytes, initialPlan.canonicalBytes)
        XCTAssertNotEqual(try fixture.plan(oldMode).canonicalBytes, initialPlan.canonicalBytes)
        XCTAssertEqual(cold.currentContent.capturedRenditions?.contentSHA256,
                       initial.currentContent.capturedRenditions?.contentSHA256)
        let rendition = try XCTUnwrap(cold.currentContent.capturedRenditions)
        for entry in rendition.entries {
            let descriptor = try XCTUnwrap(restored.bundle.verifiedMembers.first { $0.path == entry.payloadPath })
            XCTAssertEqual(try restored.capturedMemberData(descriptor), fixture.members[entry.payloadPath])
        }
        let missingSelf = try raw.references().filter { $0["Field"] != .string("details.iconImage[0]") }
        let incomplete = try CapturedImageBundleFixture(raw: raw, references: missingSelf)
        XCTAssertTrue(incomplete.bundle.issues.isEmpty)
        XCTAssertThrowsError(try AnyHeartNativeSourcePreservation(capturedBundle: incomplete.bundle,
            archive: incomplete.archive, includeCapturedRenditions: true)) {
            XCTAssertEqual($0 as? AnyHeartNativeCapturedFilePlanError, .incompleteReferences)
        }
        // This is archive + plan reconstruction from synthetic capture bytes.
        // The separate v3 codec and disposable-journal tests cover their own
        // seams; no real native-completed cold context is invented here.
    }

    private static func genericBundle() throws -> CapturedImageBundleFixture {
        // The unchanged image-bundle test writer emits byteCount repeated
        // byteCount times. 65 therefore matches the generic fixture's 0x41
        // payload without changing that retained writer. Its opaque metadata
        // declaration is adapted explicitly and hash-checked by both readers.
        var generic = try FilePlanFixture.currentDocument(sizes: [65])
        let original = try XCTUnwrap(generic.variants.first)
        let metadata = Data(("opaque-synthetic-fileinfo:" + original.path).utf8)
        var row = try XCTUnwrap(original.raw.object)
        row["Metadata"] = .object(["Path": .string(original.metadataPath),
            "SHA256": .string(AnyContentDigest.sha256(metadata)), "Bytes": .integer(Int64(metadata.count))])
        generic.variants = [.init(fileID: original.fileID, path: original.path, contentID: original.contentID,
            metadataID: original.metadataID, name: original.name, mime: original.mime, original: original.original,
            payloadPath: original.payloadPath, payloadSHA256: original.payloadSHA256, payloadBytes: original.payloadBytes,
            metadataPath: original.metadataPath, metadataSHA256: AnyContentDigest.sha256(metadata),
            metadataBytes: metadata.count, raw: .object(row))]
        var wrapper = try ImagePlanFixture()
        wrapper.base = generic
        return try CapturedImageBundleFixture(raw: wrapper, references: generic.nativeReferenceRows())
    }
}
