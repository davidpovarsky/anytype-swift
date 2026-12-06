import Foundation
import Testing
import Services
import AnytypeCore
import ProtobufMessages
@testable import Anytype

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
