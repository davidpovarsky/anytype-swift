import Foundation
import PinkhaKit
import Services
import SwiftProtobuf
import Testing
@testable import Anytype

/// A chapter must never leave its text behind, and must never take text that is not its own.
@MainActor
struct PinkhaNativeHeadingChapterTests {
    // א: text, sub ב (text), sub ג (text) · ד: text
    private let page = ["H1:א", "a", "H2:ב", "b", "H2:ג", "c", "H1:ד", "d"]

    @Test("A chapter moves up and down with its text and its sub-chapters")
    func upAndDown() throws {
        #expect(try after(.up, "ד", page) == ["H1:ד", "d", "H1:א", "a", "H2:ב", "b", "H2:ג", "c"])
        #expect(try after(.down, "א", page) == ["H1:ד", "d", "H1:א", "a", "H2:ב", "b", "H2:ג", "c"])
        #expect(try after(.down, "ב", page) == ["H1:א", "a", "H2:ג", "c", "H2:ב", "b", "H1:ד", "d"])
        #expect(try after(.up, "ג", page) == ["H1:א", "a", "H2:ג", "c", "H2:ב", "b", "H1:ד", "d"])
    }

    @Test("A sub-chapter does not leave its chapter by moving up or down")
    func staysInChapter() throws {
        #expect(try after(.up, "ב", page) == nil)
        #expect(try after(.down, "ג", page) == nil)
        #expect(try after(.up, "א", page) == nil)
        #expect(try after(.down, "ד", page) == nil)
    }

    @Test("Moving to a chosen chapter lands after its whole text")
    func destinations() throws {
        #expect(try after(.after("ד"), "ב", page) == ["H1:א", "a", "H2:ג", "c", "H1:ד", "d", "H2:ב", "b"])
        #expect(try after(.after("ג"), "ב", page) == ["H1:א", "a", "H2:ג", "c", "H2:ב", "b", "H1:ד", "d"])
        #expect(try after(.after("א"), "ב", page) == ["H1:א", "a", "H2:ג", "c", "H2:ב", "b", "H1:ד", "d"])
        #expect(try after(.before("א"), "ג", page) == ["H2:ג", "c", "H1:א", "a", "H2:ב", "b", "H1:ד", "d"])
        // A lower chapter after a higher one becomes its last part, and the panel must say so.
        let traversal = try traversal(page)
        #expect(try PinkhaNativeHeadingChapter.move(.after("ד"), of: "ב", in: traversal)?.endsInsideNeighbor == true)
        #expect(try PinkhaNativeHeadingChapter.move(.after("ג"), of: "ב", in: traversal)?.endsInsideNeighbor == false)
        // Already there.
        #expect(try after(.before("ג"), "ב", page) == nil)
        #expect(try after(.after("ב"), "ג", page) == nil)
        #expect(try after(.after("א"), "ג", page) == nil)
    }

    @Test("Only places that keep every other chapter whole are offered")
    func choices() throws {
        let traversal = try traversal(page)
        #expect(try PinkhaNativeHeadingChapter.choices(for: "ב", in: traversal).map(\.id) == ["א", "ג", "ד"])
        #expect(try PinkhaNativeHeadingChapter.choices(for: "א", in: traversal).map(\.id) == ["ד"])
        #expect(throws: PinkhaNativeHeadingChapter.Failure.self) {
            try PinkhaNativeHeadingChapter.move(.after("ב"), of: "ד", in: traversal)
        }
        #expect(throws: PinkhaNativeHeadingChapter.Failure.self) {
            try PinkhaNativeHeadingChapter.move(.after("ב"), of: "א", in: traversal)
        }
        #expect(try PinkhaNativeHeadingChapter.choices(for: "א", in: self.traversal(["H1:א", "a"])).isEmpty)
    }

    @Test("Note bodies at the end of the page stay there")
    func notes() throws {
        let noted = ["H1:א", "a", "H1:ב", "b", "note:n"]
        let swapped = ["H1:ב", "b", "H1:א", "a", "note:n"]
        #expect(try after(.up, "ב", noted) == swapped)
        #expect(try after(.down, "א", noted) == swapped)
        #expect(try after(.after("ב"), "א", noted) == swapped)
    }

    @Test("A long page that Heart split into groups still moves whole chapters")
    func splitPage() throws {
        for size in 1...page.count {
            #expect(try after(.up, "ד", page, split: size) == ["H1:ד", "d", "H1:א", "a", "H2:ב", "b", "H2:ג", "c"])
            #expect(try after(.after("ד"), "ב", page, split: size)
                    == ["H1:א", "a", "H2:ג", "c", "H1:ד", "d", "H2:ב", "b"])
        }
    }

    @Test("A toggle heading starts a chapter of its own")
    func toggle() throws {
        #expect(try after(.down, "א", ["H1:א", "a", "T1:ט", "t"]) == ["T1:ט", "t", "H1:א", "a"])
        #expect(try after(.up, "ב", ["H1:א", "a", "T1:ט", "t", "H1:ב", "b"]) == ["H1:א", "a", "H1:ב", "b", "T1:ט", "t"])
    }

    // MARK: - Fixtures

    private func id(_ row: String) -> String { String(row.split(separator: ":").last ?? "") }

    private func traversal(_ rows: [String], split: Int? = nil) throws -> PinkhaNativeBlockTraversal {
        var blocks = rows.map { row -> BlockInformation in
            let style: BlockText.Style = switch row.prefix(2) {
            case "H1": .header
            case "H2": .header2
            case "T1": .toggleHeader
            default: .text
            }
            let fields = row.hasPrefix("note:")
                ? [PinkhaFootnoteMetadata.key: Google_Protobuf_Value(stringValue: "marker")] : [:]
            return block(id(row), .text(.plain(id(row), contentType: style)), fields: fields)
        }
        var children = rows.map(id)
        if let split {
            let groups = stride(from: 0, to: children.count, by: split).map {
                Array(children[$0..<min($0 + split, children.count)])
            }
            blocks += groups.enumerated().map { block("div\($0.offset)", .layout(.init(style: .div)), children: $0.element) }
            children = groups.indices.map { "div\($0)" }
        }
        blocks.append(block("page", .text(.empty(contentType: .title)), children: children))
        return try PinkhaNativeBlockTraversal(rootID: "page", lookup: { id in blocks.first { $0.id == id } })
    }

    /// The page after the native move, or nil when that move is not offered.
    private func after(_ placement: PinkhaNativeHeadingChapter.Placement, _ heading: String,
                       _ rows: [String], split: Int? = nil) throws -> [String]? {
        guard let move = try PinkhaNativeHeadingChapter.move(placement, of: heading,
                                                             in: traversal(rows, split: split)) else { return nil }
        #expect(!move.blockIDs.contains(move.targetID))
        let moved = move.blockIDs.compactMap { id in rows.first { self.id($0) == id } }
        var rest = rows.filter { !moved.contains($0) }
        let index = try #require(rest.firstIndex { id($0) == move.targetID })
        rest.insert(contentsOf: moved, at: move.position == .top ? index : index + 1)
        return rest
    }

    private func block(_ id: String, _ content: BlockContent, children: [String] = [],
                       fields: [String: Google_Protobuf_Value] = [:]) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left, childrenIds: children,
              configurationData: .init(parentId: nil, backgroundColor: nil), fields: fields)
    }
}
