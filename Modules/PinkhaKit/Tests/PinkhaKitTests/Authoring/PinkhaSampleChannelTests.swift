import Foundation
import Testing
@testable import PinkhaKit

@Suite("Sample channel content")
struct PinkhaSampleChannelTests {
    private func full() throws -> PinkhaSampleChannel {
        let url = try #require(Bundle.module.url(forResource: "PinkhaSampleChannel", withExtension: "json"))
        return try .decode(Data(contentsOf: url))
    }

    private func channel(_ blocks: String) throws -> PinkhaSampleChannel {
        try .decode(Data("""
        {"version":1,"title":"t","sources":[],"documents":[{"key":"a","kind":"page","title":"a","sources":[],\
        "board":[],"blocks":[\(blocks)]}]}
        """.utf8))
    }

    @Test func everyDocumentIsLinkedAndHasOneThingToTry() throws {
        let channel = try full()
        let home = try #require(channel.home)
        for document in channel.documents {
            #expect(document.blocks.contains { !($0.links ?? []).isEmpty }, "\(document.key)")
            #expect(document.blocks.filter { $0.text.hasPrefix("נסה בעצמך") }.count == 1, "\(document.key)")
            #expect(document.key == home || channel.documents.contains { other in
                other.key != document.key
                    && other.blocks.contains { ($0.links ?? []).contains { $0.document == document.key } }
            })
        }
    }

    @Test func rangesAreUTF16AndInTextOrder() throws {
        let block = try channel(
            #"{"style":"paragraph","text":"😀 אבא ואמא","links":[{"text":"ואמא","document":"a"}],"notes":[{"on":"אבא","body":"x"}]}"#
        ).documents[0].blocks[0]
        #expect(try block.phrases(in: "a").map(\.range) == [NSRange(location: 3, length: 3), NSRange(location: 7, length: 4)])
    }

    @Test func refusesUnclearText() {
        #expect(throws: PinkhaSampleChannel.Failure.unclearPhrase(document: "a", phrase: "אב")) {
            try channel(#"{"style":"paragraph","text":"אב אב","notes":[{"on":"אב","body":"x"}]}"#)
        }
        #expect(throws: PinkhaSampleChannel.Failure.unknownKey("b")) {
            try channel(#"{"style":"paragraph","text":"אב","links":[{"text":"אב","document":"b"}]}"#)
        }
        #expect(throws: PinkhaSampleChannel.Failure.overlappingPhrases(document: "a", phrase: "ב ג")) {
            try channel(#"{"style":"paragraph","text":"א ב ג","links":[{"text":"א ב","document":"a"}],"notes":[{"on":"ב ג","body":"x"}]}"#)
        }
    }

    @Test func refusesABrokenTable() {
        #expect(throws: PinkhaSampleChannel.Failure.unevenTable(document: "a")) {
            try channel(#"{"style":"table","text":"","rows":[["א","ב"],["ג"]]}"#)
        }
    }

    @Test func markdownKeepsEveryNoteAndQuestion() throws {
        let channel = try full()
        for document in channel.documents {
            let text = try channel.markdown(for: document) { "any://\($0)" }
            for link in document.blocks.flatMap({ $0.links ?? [] }) { #expect(text.contains("](any://\(link.document))")) }
            for note in document.blocks.flatMap({ $0.notes ?? [] }) { #expect(text.contains(note.body)) }
            for question in document.blocks.compactMap(\.question) { #expect(text.contains(question.text)) }
        }
        for list in channel.lists ?? [] {
            let text = try channel.markdown(for: list) { "any://\($0)" }
            for document in channel.documents {
                #expect(text.contains("(any://\(document.key))") == (document.kind == list.kind))
            }
        }
        // Read by the check against the real Any server.
        if let folder = ProcessInfo.processInfo.environment["PINKHA_SAMPLE_MARKDOWN_OUT"] {
            for document in channel.documents {
                try channel.markdown(for: document) { "any://{{\($0)}}" }
                    .write(toFile: folder + "/\(document.key).md", atomically: true, encoding: .utf8)
            }
            for list in channel.lists ?? [] {
                try channel.markdown(for: list) { "any://{{\($0)}}" }
                    .write(toFile: folder + "/\(list.key).md", atomically: true, encoding: .utf8)
            }
        }
    }
}
