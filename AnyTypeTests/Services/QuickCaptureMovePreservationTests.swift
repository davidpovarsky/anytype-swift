import Foundation
import Testing
import Services
import AnytypeCore
import ProtobufMessages
import SwiftProtobuf
#if canImport(OriginalQuickCaptureMoveValidation)
@testable import OriginalQuickCaptureMoveValidation
#else
@testable import Anytype
#endif

struct QuickCaptureMovePreservationTests {
    @Test func copiedTextRetainsInlineMarks() {
        var original = BlockText.plain("קושיה", contentType: .text)
        original.marks.marks = [.with {
            $0.type = .bold
            $0.range.from = 0
            $0.range.to = 5
        }]
        #expect(!content([text("copy", "קושיה")]).contains(
            content([.empty(id: "source", content: .text(original))])
        ))
    }

    @Test func copiedTextRetainsWholeBlockColor() {
        var original = BlockText.plain("מקור", contentType: .text)
        original.color = .red
        #expect(!content([text("copy", "מקור")]).contains(
            content([.empty(id: "source", content: .text(original))])
        ))
    }

    @Test func copiedCheckboxRetainsCheckedState() {
        var original = BlockText.plain("נבדק", contentType: .checkbox)
        original.checked = true
        #expect(!content([.empty(id: "copy", content: .text(.plain("נבדק", contentType: .checkbox)))]).contains(
            content([.empty(id: "source", content: .text(original))])
        ))
    }

    @Test func copiedFileRetainsItsActualTarget() {
        #expect(!content([file("copy", target: "another-asset")]).contains(
            content([file("source", target: "original-asset")])
        ))
    }

    @Test func copiedLinkRetainsItsActualTarget() {
        #expect(!content([.empty(id: "copy", content: .link(.empty(targetBlockID: "wrong-document")))]).contains(
            content([.empty(id: "source", content: .link(.empty(targetBlockID: "linked-document")))])
        ))
    }

    @Test func copiedFieldsRetainAllValues() {
        let original = text("source", "let value = 1").addFields([
            "lang": "swift".protobufValue,
            "futureMetadata": "preserve-me".protobufValue
        ])
        #expect(!content([text("copy", "let value = 1")]).contains(content([original])))
    }

    @Test func copiedBlockRetainsColorAndAlignment() {
        let original = text("source", "טקסט מיושר").updated(
            backgroundColor: .yellow, horizontalAlignment: .right
        )
        #expect(!content([text("copy", "טקסט מיושר")]).contains(content([original])))
    }

    @Test func copiedHierarchyRetainsChildRelationships() {
        let parent = BlockInformation.empty(
            id: "source-parent", content: .text(.plain("כותרת", contentType: .toggle))
        ).updated(childrenIds: ["source-child"])
        let detachedParent = BlockInformation.empty(
            id: "copy-parent", content: .text(.plain("כותרת", contentType: .toggle))
        )
        #expect(!content([detachedParent, text("copy-child", "תוכן מקופל")]).contains(
            content([parent, text("source-child", "תוכן מקופל")])
        ))
    }

    @Test func copiedBlockOrderCannotBeReversed() {
        #expect(!content([text("copy-b", "שני"), text("copy-a", "ראשון")]).contains(
            content([text("source-a", "ראשון"), text("source-b", "שני")])
        ))
    }

    @Test func copiedTextRetainsExactUnicodeBytes() {
        #expect(!content([text("copy", "e\u{301}")]).contains(content([text("source", "\u{E9}")])))
    }

    @Test func emptyRichBlockIsNotDiscardable() {
        let original = BlockInformation.empty(
            id: "empty-code", content: .text(.plain("", contentType: .code))
        ).addFields(["lang": "swift".protobufValue])
        #expect(!content([]).contains(content([original])))
    }

    @Test func tableColumnStructureCannotDisappear() {
        let originalTable = BlockInformation.empty(id: "source-table", content: .table)
            .updated(childrenIds: ["source-column"])
        let originalColumn = BlockInformation.empty(id: "source-column", content: .tableColumn)
            .updated(childrenIds: ["source-cell"])
        let flattenedTable = BlockInformation.empty(id: "copy-table", content: .table)
            .updated(childrenIds: ["copy-cell"])
        #expect(!content([flattenedTable, text("copy-cell", "תא")]).contains(
            content([originalTable, originalColumn, text("source-cell", "תא")])
        ))
    }

    @Test func copiedMetadataRetainsExactUnicodeBytes() {
        let original = details().updated(by: ["name": "\u{E9}".protobufValue])
        let changed = details().updated(by: ["name": "e\u{301}".protobufValue])
        #expect(!QuickCaptureDraftContent(details: changed, blocks: []).contains(
            QuickCaptureDraftContent(details: original, blocks: [])
        ))
    }

    @Test func unchangedPlainTextAcceptsNewNativeBlockIDs() {
        #expect(content([text("copy", "שלום")]).contains(content([text("source", "שלום")])))
    }

    @Test func unchangedRichContentAcceptsNewNativeBlockIDs() {
        var body = BlockText.plain("עיון", contentType: .checkbox)
        body.checked = true
        body.color = .red
        body.marks.marks = [.with {
            $0.type = .bold
            $0.range.from = 0
            $0.range.to = 4
        }]
        let original = BlockInformation.empty(id: "source", content: .text(body))
            .updated(backgroundColor: .yellow, horizontalAlignment: .right)
            .addFields(["annotation": "exact".protobufValue])
        let copied = BlockInformation.empty(id: "copy", content: .text(body))
            .updated(backgroundColor: .yellow, horizontalAlignment: .right)
            .addFields(["annotation": "exact".protobufValue])
        #expect(content([copied]).contains(content([original])))
    }


    @Test func completeNativeClonePreservesHeaderAndBodyWithNewIDs() throws {
        var body = nativeText("source-body", "שלום")
        body.text.marks.marks = [.with { $0.type = .bold; $0.range.from = 0; $0.range.to = 4 }]
        body.backgroundColor = "yellow"
        body.align = .right
        body.verticalAlign = .bottom
        body.restrictions.edit = true
        body.fields.fields["lang"] = "he".protobufValue
        var copied = body
        copied.id = "copy-body"
        let original = try nativeContent("source-root", [nativeRoot("source-root", ["source-body"]), body])
        let target = try nativeContent("copy-root", [copied, nativeRoot("copy-root", ["copy-body"])])
        #expect(target.contains(original))
    }

    @Test func nativeVerticalAlignmentAndRestrictionsAreNotProjectedAway() throws {
        var original = nativeText("source-body", "תוכן")
        original.verticalAlign = .bottom
        original.restrictions.remove = true
        var changed = original
        changed.id = "copy-body"
        changed.verticalAlign = .top
        changed.clearRestrictions()
        #expect(try !nativeContent("copy-root", [nativeRoot("copy-root", ["copy-body"]), changed]).contains(
            nativeContent("source-root", [nativeRoot("source-root", ["source-body"]), original])
        ))
    }

    @Test func nativeFileHashMetadataAndCompletionMustSurvive() throws {
        let original = nativeFile("source-file", target: "same-asset")
        var renamed = original
        renamed.id = "copy-file"
        let source = try nativeContent("source-root", [nativeRoot("source-root", ["source-file"]), original])
        #expect(try nativeContent("copy-root", [nativeRoot("copy-root", ["copy-file"]), renamed]).contains(source))
        var variants = [Anytype_Model_Block]()
        var changed = renamed
        changed.file.hash = "different-immutable-hash"
        variants.append(changed)
        changed = renamed
        changed.file.name = "different-name.png"
        variants.append(changed)
        changed = renamed
        changed.file.mime = "image/jpeg"
        variants.append(changed)
        changed = renamed
        changed.file.size += 1
        variants.append(changed)
        changed = renamed
        changed.file.state = .uploading
        variants.append(changed)
        changed = renamed
        changed.file.hash = ""
        variants.append(changed)
        for changed in variants {
            #expect(try !nativeContent("copy-root", [nativeRoot("copy-root", ["copy-file"]), changed]).contains(source))
        }
    }

    @Test func remappedAssetIDAloneDoesNotProveACompleteClone() throws {
        let source = nativeFile("source-file", target: "original-asset")
        var copied = source
        copied.id = "copy-file"
        copied.file.targetObjectID = "unqualified-remapped-asset"
        #expect(try !nativeContent("copy-root", [nativeRoot("copy-root", ["copy-file"]), copied]).contains(
            nativeContent("source-root", [nativeRoot("source-root", ["source-file"]), source])
        ))
    }

    @Test func unknownNativeFieldsCannotDisappearOrAuthorizeAnUnprovenRebind() throws {
        let body = nativeText("source-body", "תוכן")
        var bytes = try body.serializedData()
        bytes.append(contentsOf: [0xFA, 0x07, 0x03, 0x66, 0x6F, 0x6F]) // Unknown field127.
        let original = try Anytype_Model_Block(serializedBytes: bytes)
        var copied = original
        copied.id = "copy-body"
        let source = try nativeContent("source-root", [nativeRoot("source-root", ["source-body"]), original])
        #expect(try !nativeContent("copy-root", [nativeRoot("copy-root", ["copy-body"]), copied]).contains(source))
        copied.unknownFields = .init()
        #expect(try !nativeContent("copy-root", [nativeRoot("copy-root", ["copy-body"]), copied]).contains(source))
    }

    @Test func nativeSharedTableCellsKeepTheirExactGraph() throws {
        func graph(_ prefix: String) -> [Anytype_Model_Block] {
            [
                nativeRoot(prefix + "-root", [prefix + "-table"]),
                .with { $0.id = prefix + "-table"; $0.table = .init(); $0.childrenIds = [prefix + "-column", prefix + "-row"] },
                .with { $0.id = prefix + "-column"; $0.tableColumn = .init(); $0.childrenIds = [prefix + "-cell"] },
                .with { $0.id = prefix + "-row"; $0.tableRow = .init(); $0.childrenIds = [prefix + "-cell"] },
                nativeText(prefix + "-cell", "תא")
            ]
        }
        let source = try nativeContent("source-root", graph("source"))
        var target = graph("copy")
        #expect(try nativeContent("copy-root", Array(target.reversed())).contains(source))
        target[3].childrenIds = []
        #expect(try !nativeContent("copy-root", target).contains(source))
    }

    @Test func internalLinksMustRebindToTheActualCopiedNode() throws {
        let source = try nativeContent("source-root", [
            nativeRoot("source-root", ["source-link"]),
            .with { $0.id = "source-link"; $0.link.targetBlockID = "source-root" }
        ])
        var link = Anytype_Model_Block.with { $0.id = "copy-link"; $0.link.targetBlockID = "source-root" }
        #expect(try !nativeContent("copy-root", [nativeRoot("copy-root", ["copy-link"]), link]).contains(source))
        link.link.targetBlockID = "copy-root"
        #expect(try nativeContent("copy-root", [nativeRoot("copy-root", ["copy-link"]), link]).contains(source))
    }

    @Test func metadataCannotKeepReferencesToRetiredSourceNodes() throws {
        var body = nativeText("source-body", "תוכן")
        body.fields.fields["opaqueAnchor"] = #"{"blockId":"source-body"}"#.protobufValue
        var copy = body
        copy.id = "copy-body"
        #expect(try !nativeContent("copy-root", [nativeRoot("copy-root", ["copy-body"]), copy]).contains(
            nativeContent("source-root", [nativeRoot("source-root", ["source-body"]), body])
        ))
    }

    @Test func allOriginalUserPropertiesMustBePreserved() throws {
        let source = try nativeContent("source-root", [nativeRoot("source-root", [])], values: [
            "custom-property": "רעיון חשוב".protobufValue
        ])
        #expect(try !nativeContent("copy-root", [nativeRoot("copy-root", [])]).contains(source))
        #expect(try nativeContent("copy-root", [nativeRoot("copy-root", [])], values: [
            "custom-property": "רעיון חשוב".protobufValue
        ]).contains(source))
    }

    @Test func userPropertiesCannotRetainADeletedSourceReference() throws {
        let values = ["custom-reference": "source-root".protobufValue]
        let source = try nativeContent("source-root", [nativeRoot("source-root", [])], values: values)
        #expect(try !nativeContent("copy-root", [nativeRoot("copy-root", [])], values: values).contains(source))
    }

    @Test func onlyTheIdentifiedCompletelyEmptyPastePlaceholderCanBeIgnored() throws {
        let original = try nativeContent("source-root", [
            nativeRoot("source-root", ["source-body"]), nativeText("source-body", "תוכן")
        ])
        var placeholder = nativeText("paste-focus", "")
        var target = [
            nativeRoot("copy-root", ["copy-body", "paste-focus"]),
            nativeText("copy-body", "תוכן"), placeholder
        ]
        let copied = try nativeContent("copy-root", target)
        #expect(!copied.contains(original))
        #expect(copied.contains(original, ignoringEmptyPlaceholder: "paste-focus"))
        #expect(!copied.contains(original, ignoringEmptyPlaceholder: "different-id"))
        placeholder.text.color = "red"
        target[2] = placeholder
        #expect(try !nativeContent("copy-root", target).contains(original, ignoringEmptyPlaceholder: "paste-focus"))
    }

    @Test func malformedNativeGraphsNeverAuthorizeDeletion() throws {
        let original = try nativeContent("source-root", [
            nativeRoot("source-root", ["source-body"]), nativeText("source-body", "תוכן")
        ])
        let root = nativeRoot("copy-root", ["copy-body"])
        let body = nativeText("copy-body", "תוכן")
        var cyclic = body
        cyclic.childrenIds = ["copy-body"]
        let variants = [
            [root, body, body],
            [root],
            [root, cyclic],
            [root, body, nativeText("unreachable", "must survive")],
            [nativeRoot("copy-root", ["copy-body", "missing"]), body]
        ]
        for variant in variants {
            #expect(try !nativeContent("copy-root", variant).contains(original))
        }
    }

    @Test func exactSourceRecheckIncludesNativeFieldsLostByTheProjection() throws {
        let root = nativeRoot("source-root", ["source-body"])
        let body = nativeText("source-body", "תוכן")
        var changed = body
        changed.verticalAlign = .bottom
        #expect(try nativeContent("source-root", [root, body])
            != nativeContent("source-root", [root, changed]))
        #expect(try nativeContent("source-root", [root, body])
            == nativeContent("source-root", [body, root]))
    }

    @Test func exactSourceRecheckRejectsCanonicallyEquivalentReplacementIDs() throws {
        let source = try nativeContent("source-root", [
            nativeRoot("source-root", ["\u{E9}"]), nativeText("\u{E9}", "תוכן")
        ])
        let changed = try nativeContent("source-root", [
            nativeRoot("source-root", ["e\u{301}"]), nativeText("e\u{301}", "תוכן")
        ])
        #expect(source != changed)
    }

    @Test func longNativeHierarchyUsesTheCompleteIterativeGraph() throws {
        func graph(_ prefix: String) -> [Anytype_Model_Block] {
            var blocks = [nativeRoot(prefix + "-root", [prefix + "-0"])]
            for index in 0..<2_048 {
                var block = nativeText(prefix + "-\(index)", "קטע \(index)")
                if index < 2_047 { block.childrenIds = [prefix + "-\(index + 1)"] }
                blocks.append(block)
            }
            return blocks
        }
        let original = try nativeContent("source-root", graph("source"))
        var copied = graph("copy")
        #expect(try nativeContent("copy-root", copied).contains(original))
        copied[2_048].text.text = "changed at the deepest level"
        #expect(try !nativeContent("copy-root", copied).contains(original))
    }

    private func nativeRoot(_ id: String, _ children: [String]) -> Anytype_Model_Block {
        .with { $0.id = id; $0.smartblock = .init(); $0.childrenIds = children }
    }

    private func nativeText(_ id: String, _ value: String) -> Anytype_Model_Block {
        .with { $0.id = id; $0.text.text = value }
    }

    private func nativeFile(_ id: String, target: String) -> Anytype_Model_Block {
        .with {
            $0.id = id
            $0.file.targetObjectID = target
            $0.file.hash = "immutable-original-file-hash"
            $0.file.name = "מקור.png"
            $0.file.mime = "image/png"
            $0.file.size = 128
            $0.file.type = .image
            $0.file.state = .done
        }
    }

    private func nativeContent(
        _ root: String, _ blocks: [Anytype_Model_Block],
        values: [String: Google_Protobuf_Value] = [:]
    ) throws -> QuickCaptureDraftContent {
        let details = ObjectDetails(id: root, values: [
            "spaceId": "space".protobufValue, "isHidden": true.protobufValue,
            "isDraft": true.protobufValue
        ].merging(values) { _, new in new })
        let projected = try blocks.map { try #require(BlockInformationConverter.convert(block: $0)) }
        return QuickCaptureDraftContent(details: details, blocks: projected, nativeBlocks: blocks)
    }

    private func details() -> ObjectDetails {
        ObjectDetails(id: "draft", values: [
            BundledPropertyKey.isHidden.rawValue: true.protobufValue,
            BundledPropertyKey.spaceId.rawValue: "space-a".protobufValue
        ])
    }

    private func content(_ blocks: [BlockInformation]) -> QuickCaptureDraftContent {
        QuickCaptureDraftContent(details: details(), blocks: blocks)
    }

    private func text(_ id: String, _ value: String) -> BlockInformation {
        .empty(id: id, content: .text(.plain(value, contentType: .text)))
    }

    private func file(_ id: String, target: String) -> BlockInformation {
        .empty(id: id, content: .file(.init(
            metadata: .init(targetObjectId: target), contentType: .image, state: .done
        )))
    }
}
