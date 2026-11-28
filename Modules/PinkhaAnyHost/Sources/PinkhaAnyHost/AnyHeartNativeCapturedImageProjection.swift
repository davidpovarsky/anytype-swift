import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// A finite projection of the original native ImageResizeSchema. The original
/// path is authoritative only inside the verified capture; this value supplies
/// neither live source authority nor a destination image schema capability.
enum AnyHeartNativeCapturedImageProjection {
    typealias Variant = AnyHeartNativeCapturedFilePlan.Variant
    static let contract = "pinkha-heart-captured-image-original-attachments-v1"
    static let paths = ["/0/original/", "/0/large/", "/0/small/", "/0/exif/"]
    private static let mimeTypes: Set<String> = ["image/jpeg", "image/png", "image/gif"]

    static func variants(_ rows: [Variant]) throws -> Variant {
        guard rows.count == paths.count, let original = rows.first(where: { same($0.path, paths[0]) }),
              original.original, mimeTypes.contains(original.mime),
              let sourceChecksum = original.raw["SourceChecksum"]?.string, !sourceChecksum.isEmpty else {
            throw AnyHeartNativeCapturedFilePlanError.invalidVariant(rows.first?.fileID ?? "")
        }
        var seen = Set<Data>()
        for row in rows {
            guard paths.contains(where: { same($0, row.path) }),
                  seen.insert(Data(row.path.utf8)).inserted,
                  same(row.fileID, original.fileID), same(row.name, original.name), same(row.mime, original.mime),
                  row.original == same(row.path, paths[0]),
                  row.raw["SourceChecksum"]?.string.map({ same($0, sourceChecksum) }) == true,
                  row.raw["NativeChecksum"]?.string?.isEmpty == false else {
                throw AnyHeartNativeCapturedFilePlanError.invalidVariant(row.fileID)
            }
            try AnyHeartNativeCapturedFilePlan.validateVariantMetadata(row,
                expectedPath: row.path, expectedOriginal: row.original)
        }
        guard seen == Set(paths.map { Data($0.utf8) }) else {
            throw AnyHeartNativeCapturedFilePlanError.invalidVariant(original.fileID)
        }
        return original
    }

    static func head(_ snapshot: AnyHeartNativeSnapshotView, variants rows: [Variant],
                     catalog: AnyHeartNativeDefinitionCatalog) throws -> [String] {
        let original = try variants(rows)
        let id = snapshot.sourceObjectID, details = snapshot.details
        func reject(_ field: String) -> AnyHeartNativeCapturedFilePlanError { .unsupportedHead(id, field) }
        guard snapshot.nativeType == 533, snapshot.uniqueKey.isEmpty, snapshot.issues.isEmpty,
              snapshot.objectTypes.count == 1, let type = catalog.type(url: snapshot.objectTypes[0]),
              same(type.typeKey, "image"), type.recommendedLayout == 8,
              details["layout"]?.integer == 8, details["fileIndexingStatus"]?.integer == 1,
              details["isReadonly"]?.bool == false, details["imageKind"] == nil,
              let name = details["name"]?.string, details["fileExt"]?.string != nil,
              let mime = details["fileMimeType"]?.string, same(mime, original.mime),
              let size = details["sizeInBytes"]?.integer, size > 0,
              let added = details["addedDate"]?.integer,
              details["lastModifiedDate"]?.integer != nil,
              (details["widthInPixels"]?.integer ?? 0) > 0,
              (details["heightInPixels"]?.integer ?? 0) > 0,
              details["iconImage"]?.string.map({ same($0, id) }) == true,
              catalog.relation(key: "iconImage")?.format == .file,
              details["fileId"]?.string.map({ same($0, original.fileID) }) == true else {
            throw reject("image identity or metadata")
        }
        // The native head may summarize the largest resize and EXIF overrides.
        // Its name, byte count and dimensions are never substituted for the
        // exact original variant's transfer metadata.
        let stringFields: Set<String> = ["name", "fileExt", "fileMimeType", "fileId", "fileSourceChecksum",
            "id", "spaceId", "uniqueKey", "apiObjectKey", "sourceObject",
            "camera", "exposure", "mediaArtistName", "mediaArtistURL", "iconImage"]
        let integerFields: Set<String> = ["layout", "fileIndexingStatus", "sizeInBytes", "addedDate", "createdDate",
            "lastModifiedDate", "origin", "importType", "revision", "syncStatus", "syncError", "fileBackupStatus",
            "widthInPixels", "heightInPixels", "cameraIso"]
        let participantFields: Set<String> = ["creator", "lastModifiedBy"]
        let falseFields: Set<String> = ["isReadonly", "isArchived", "isHidden", "isHiddenDiscovery", "done"]
        let emptyTextFields: Set<String> = ["description", "iconEmoji", "iconName"]
        let listFields: Set<String> = ["fileVariantIds", "fileVariantPaths", "fileVariantChecksums",
            "fileVariantMills", "fileVariantKeys", "fileVariantOptions"]
        let allowed = stringFields.union(integerFields).union(participantFields).union(falseFields)
            .union(emptyTextFields).union(listFields)
            .union(["type", "fileVariantWidths", "featuredRelations", "internalFlags",
                "layoutAlign", "iconOption", "focalRatio"])
        guard Set(details.keys).isSubset(of: allowed) else { throw reject("unrepresented image detail") }
        var dependencies = Set<Data>([Data(type.objectID.utf8)])
        for key in details.keys {
            guard let relation = catalog.relation(key: key) else { throw reject("missing descriptor:" + key) }
            dependencies.insert(Data(relation.objectID.utf8))
            let value = details[key]!
            if stringFields.contains(key) {
                guard let text = value.string, text.utf8.count <= 16_384, !text.utf8.contains(0) else {
                    throw reject(key)
                }
            } else if integerFields.contains(key) {
                guard value.integer != nil else { throw reject(key) }
            } else if participantFields.contains(key) {
                let ids = value.string.map { [$0] } ?? value.array?.compactMap(\.string)
                guard let ids, ids.count <= 1, value.array == nil || value.array?.count == ids.count,
                      ids.allSatisfy(identity) else { throw reject(key) }
            } else if falseFields.contains(key) {
                guard value.bool == false else { throw reject(key) }
            } else if emptyTextFields.contains(key) {
                guard value.string?.isEmpty == true else { throw reject(key) }
            } else if listFields.contains(key) {
                guard let values = value.array, values.count == paths.count,
                      values.allSatisfy({ value in
                        guard let text = value.string else { return false }
                        return text.utf8.count <= 16_384 && !text.utf8.contains(0)
                      }) else { throw reject(key) }
            } else if key == "type" {
                let ids = value.string.map { [$0] } ?? value.array?.compactMap(\.string)
                guard let ids, ids.count == 1, value.array == nil || value.array?.count == 1,
                      same(ids[0], snapshot.objectTypes[0]) else { throw reject(key) }
            } else if key == "fileVariantWidths" {
                guard let values = value.array, values.count == paths.count,
                      values.allSatisfy({ ($0.integer ?? -1) >= 0 }) else { throw reject(key) }
            } else if key == "focalRatio" {
                switch value {
                case .integer(_): break
                case .number(let number): guard number.isFinite else { throw reject(key) }
                default: throw reject(key)
                }
            } else if key == "layoutAlign" || key == "iconOption" {
                guard value.integer == 0 else { throw reject(key) }
            } else {
                guard value == .array([]) else { throw reject(key) }
            }
        }
        if let nativeID = details["id"]?.string, !same(nativeID, id) { throw reject("id") }
        if let space = details["spaceId"]?.string, !same(space, snapshot.sourceSpaceID) { throw reject("spaceId") }
        if let unique = details["uniqueKey"]?.string, !unique.isEmpty { throw reject("uniqueKey") }

        let raw = snapshot.rawSnapshot
        guard let fields = raw.object,
              Set(fields.keys) == ["blocks", "details", "fileKeys", "extraRelations", "objectTypes",
                "collections", "removedCollectionKeys", "relationLinks", "key", "originalCreatedTimestamp", "fileInfo"],
              emptyObject(raw["fileKeys"]), raw["extraRelations"] == .array([]),
              emptyObject(raw["collections"]), raw["removedCollectionKeys"] == .array([]),
              raw["key"] == .string(""), decimal(raw["originalCreatedTimestamp"]) != nil,
              let info = raw["fileInfo"]?.object, Set(info.keys) == ["fileId", "encryptionKeys"],
              info["fileId"]?.string.map({ same($0, original.fileID) }) == true,
              let encryption = info["encryptionKeys"]?.array, encryption.count == paths.count else {
            throw reject("image snapshot envelope")
        }
        var keyByPath: [Data: String] = [:]
        for value in encryption {
            guard let fields = value.object, Set(fields.keys) == ["path", "key"],
                  let path = value["path"]?.string, paths.contains(where: { same($0, path) }),
                  let key = value["key"]?.string, !key.isEmpty, key.utf8.count <= 16_384, !key.utf8.contains(0),
                  keyByPath.updateValue(key, forKey: Data(path.utf8)) == nil else { throw reject("image encryption key") }
        }
        guard let pathValues = details["fileVariantPaths"]?.array,
              pathValues.count == paths.count else { throw reject("image variant paths") }
        let orderedPaths = pathValues.compactMap(\.string)
        guard orderedPaths.count == paths.count,
              Set(orderedPaths.map { Data($0.utf8) }) == Set(paths.map { Data($0.utf8) }) else {
            throw reject("image variant paths")
        }
        let byPath = Dictionary(uniqueKeysWithValues: rows.map { (Data($0.path.utf8), $0) })
        let ordered = orderedPaths.map { byPath[Data($0.utf8)]! }
        let expectedArrays: [String: AnyJSON] = [
            "fileVariantIds": .array(ordered.map { .string($0.contentID) }),
            "fileVariantPaths": .array(orderedPaths.map { .string($0) }),
            "fileVariantChecksums": .array(ordered.map { $0.raw["NativeChecksum"]! }),
            "fileVariantKeys": .array(orderedPaths.map { .string(keyByPath[Data($0.utf8)]!) }),
            "fileVariantMills": .array(orderedPaths.map {
                .string(same($0, "/0/exif/") ? "/image/exif" : "/image/resize")
            }),
        ]
        for (key, expected) in expectedArrays {
            guard let actual = details[key], try bytes(actual) == bytes(expected) else { throw reject(key) }
        }
        // Options and widths are ordered, retained head observations. The
        // capture DTO carries opaque FileInfo bytes, so no decoded protobuf
        // equality is asserted for these fields; the whole head hash and
        // projection material bind every accepted value.
        guard let widths = details["fileVariantWidths"]?.array, widths.count == paths.count,
              let sourceChecksum = details["fileSourceChecksum"],
              try bytes(sourceChecksum) == bytes(original.raw["SourceChecksum"]!),
              details["fileVariantOptions"]?.array?.count == paths.count else {
            throw reject("image variant metadata")
        }
        for (index, path) in orderedPaths.enumerated() {
            guard let width = widths[index].integer,
                  (same(path, "/0/exif/") ? width == 0 : width > 0) else { throw reject("fileVariantWidths") }
        }

        var links = Set<Data>(), linkNames = Set<String>()
        for row in snapshot.relationLinks {
            guard let fields = row.object, Set(fields.keys) == ["key", "format"],
                  let key = row["key"]?.string, let format = row["format"]?.integer,
                  links.insert(Data(key.utf8)).inserted, linkNames.insert(key).inserted,
                  let relation = catalog.relation(key: key), relation.rawFormat == format else {
                throw reject("relation link")
            }
            dependencies.insert(Data(relation.objectID.utf8))
        }
        guard catalog.issues.allSatisfy({ !dependencies.contains(Data($0.sourceObjectID.utf8)) }) else {
            throw reject("descriptor issue")
        }

        let imageRelations = ["widthInPixels", "heightInPixels", "camera", "mediaArtistName", "mediaArtistURL"].filter {
            (details[$0]?.integer ?? 0) != 0 || !(details[$0]?.string ?? "").isEmpty
        }
        let optionalRelations = ["sizeInBytes", "origin", "importType", "addedDate"].filter {
            (details[$0]?.integer ?? 0) != 0
        }
        let rootChildren = ["header", "file", "info", "description", "fileExt"] + imageRelations + optionalRelations
        var expectedIDs = Set<Data>(([id, "header", "title", "featuredRelations"] +
            Array(rootChildren.dropFirst())).map { Data($0.utf8) })
        guard expectedIDs.count == rootChildren.count + 3, snapshot.blocks.count == expectedIDs.count else {
            throw reject("image block census")
        }
        let restrictions: AnyJSON = .object(["read": .bool(false), "edit": .bool(true),
            "remove": .bool(true), "drag": .bool(true), "dropOn": .bool(true)])
        for block in snapshot.blocks {
            guard expectedIDs.remove(Data(block.id.utf8)) != nil, let fields = block.raw.object,
                  let kind = block.contentKind,
                  Set(fields.keys) == Set(["id", "fields", "restrictions", "childrenIds", "backgroundColor",
                    "align", "verticalAlign", kind]),
                  block.raw["restrictions"] == restrictions,
                  block.raw["backgroundColor"] == .string(""),
                  block.raw["align"] == .integer(0), block.raw["verticalAlign"] == .integer(0) else {
                throw reject("image block metadata")
            }
            let expectedChildren: [String]
            let expectedKind: String
            let expectedContent: AnyJSON
            if same(block.id, id) {
                expectedChildren = rootChildren; expectedKind = "smartblock"; expectedContent = .object([:])
            } else if same(block.id, "header") {
                expectedChildren = ["title", "featuredRelations"]; expectedKind = "layout"
                expectedContent = .object(["style": .integer(3)])
            } else if same(block.id, "title") {
                expectedChildren = []; expectedKind = "text"
                expectedContent = textContent(text: "", style: 7, marks: block.content?["marks"] ?? .null)
                guard emptyMarks(block.content?["marks"]),
                      block.raw["fields"] == .object(["_detailsKey": .array([.string("name"), .string("done")])]) else {
                    throw reject("image title")
                }
            } else if same(block.id, "featuredRelations") {
                expectedChildren = []; expectedKind = "featuredRelations"; expectedContent = .object([:])
            } else if same(block.id, "file") {
                expectedChildren = []; expectedKind = "file"
                expectedContent = .object(["hash": .string(""), "name": .string(name), "type": .integer(2),
                    "mime": .string(mime), "size": .string(String(size)), "addedAt": .string(String(added)),
                    "targetObjectId": .string(id), "state": .integer(2), "style": .integer(0)])
            } else if same(block.id, "info") {
                expectedChildren = []; expectedKind = "text"
                expectedContent = textContent(text: "File Information", style: 0, marks: .object(["marks": .array([
                    .object(["range": .object(["from": .integer(0), "to": .integer(16)]),
                        "type": .integer(3), "param": .string("")]),
                ])]))
            } else {
                expectedChildren = []; expectedKind = "relation"; expectedContent = .object(["key": .string(block.id)])
            }
            guard same(kind, expectedKind),
                  block.childIDs.map({ Data($0.utf8) }) == expectedChildren.map({ Data($0.utf8) }),
                  let content = block.content, try bytes(content) == bytes(expectedContent),
                  same(block.id, "title") || emptyObject(block.raw["fields"]) else {
                throw reject("generated image block:" + block.id)
            }
        }
        guard expectedIDs.isEmpty else { throw reject("image block census") }
        return dependencies.map { String(decoding: $0, as: UTF8.self) }.sorted(by: less)
    }

    private static func textContent(text: String, style: Int64, marks: AnyJSON) -> AnyJSON {
        .object(["text": .string(text), "style": .integer(style), "marks": marks, "checked": .bool(false),
            "color": .string(""), "iconEmoji": .string(""), "iconImage": .string("")])
    }
    private static func emptyMarks(_ value: AnyJSON?) -> Bool {
        value == .null || value == .object(["marks": .array([])])
    }
    private static func emptyObject(_ value: AnyJSON?) -> Bool { value == .null || value == .object([:]) }
    private static func decimal(_ value: AnyJSON?) -> Int64? {
        guard let text = value?.string, let integer = Int64(text), same(String(integer), text) else { return nil }
        return integer
    }
    private static func bytes(_ value: AnyJSON) throws -> Data { try AnyDestinationDefinitionChecks.bytes(value) }
    private static func same(_ lhs: String, _ rhs: String) -> Bool { lhs.utf8.elementsEqual(rhs.utf8) }
    private static func less(_ lhs: String, _ rhs: String) -> Bool { lhs.utf8.lexicographicallyPrecedes(rhs.utf8) }
    private static func identity(_ value: String) -> Bool {
        !value.isEmpty && value.utf8.count <= 4096 &&
        value.unicodeScalars.allSatisfy { !CharacterSet.controlCharacters.contains($0) }
    }
}
