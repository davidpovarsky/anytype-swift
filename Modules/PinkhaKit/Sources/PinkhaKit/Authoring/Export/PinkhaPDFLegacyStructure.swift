#if canImport(CoreGraphics)
import Foundation
import CoreGraphics
import CryptoKit

/// Completes only the fresh, classic-xref dialect emitted by our legacy
/// CoreGraphics line tags. Drawing streams, fonts and ActualText stay untouched.
/// This is not an importer or a repair operation for arbitrary user PDFs.
enum PinkhaPDFLegacyStructure {
    static func complete(_ data: Data) throws -> Data {
        try Task.checkCancellation()
        if (try? PinkhaPDFExport.validateGeneratedStructure(data)) != nil { return data }
        var pdf = try ClassicPDF(data)
        return try pdf.complete()
    }


    /// Corrects the specific /AltText spelling emitted by the native macOS 27
    /// structure-element setter. Only our fresh, already complete generated
    /// tree is admitted; the original drawing/file bytes remain an exact prefix.
    static func canonicalizeFigureAlternatives(_ data: Data, expectedFigureCount: Int) throws -> Data {
        try Task.checkCancellation()
        guard expectedFigureCount > 0 else { throw PinkhaDocumentExportError.exportFailed }
        try PinkhaPDFExport.validateGeneratedStructure(data)
        var pdf = try ClassicPDF(data)
        return try pdf.canonicalizeFigureAlternatives(expectedCount: expectedFigureCount)
    }

    private struct Value {
        let range: Range<Int>
        let kind: Kind
        indirect enum Kind {
            case integer(Int), reference(Int), name(String), array([Value])
            case dictionary([Entry]), string, opaque
        }
        struct Entry { let key: String; let keyRange: Range<Int>; let value: Value }
        var integer: Int? { if case .integer(let n) = kind { return n }; return nil }
        var reference: Int? { if case .reference(let n) = kind { return n }; return nil }
        var name: String? { if case .name(let n) = kind { return n }; return nil }
        var array: [Value]? { if case .array(let a) = kind { return a }; return nil }
        var entries: [Entry]? { if case .dictionary(let e) = kind { return e }; return nil }
        var isString: Bool { if case .string = kind { return true }; return false }
        subscript(_ key: String) -> Value? { entries?.first { $0.key == key }?.value }
        func references(into result: inout Set<Int>) {
            switch kind {
            case .reference(let n): result.insert(n)
            case .array(let a): for value in a { value.references(into: &result) }
            case .dictionary(let e): for entry in e { entry.value.references(into: &result) }
            default: break
            }
        }
    }

    private struct Syntax {
        let bytes: [UInt8]
        var cursor: Int
        let end: Int
        static func whitespace(_ b: UInt8) -> Bool { [0, 9, 10, 12, 13, 32].contains(b) }
        static func delimiter(_ b: UInt8) -> Bool { whitespace(b) || [40, 41, 60, 62, 91, 93, 123, 125, 47, 37].contains(b) }
        mutating func skip() {
            while cursor < end {
                if Self.whitespace(bytes[cursor]) { cursor += 1 }
                else if bytes[cursor] == 37 {
                    while cursor < end && bytes[cursor] != 10 && bytes[cursor] != 13 { cursor += 1 }
                } else { break }
            }
        }
        mutating func word() throws -> String {
            skip(); let start = cursor
            while cursor < end && !Self.delimiter(bytes[cursor]) { cursor += 1 }
            guard cursor > start else { throw PinkhaDocumentExportError.exportFailed }
            return String(decoding: bytes[start..<cursor], as: UTF8.self)
        }
        mutating func integer() throws -> Int {
            guard let value = Int(try word()) else { throw PinkhaDocumentExportError.exportFailed }
            return value
        }
        mutating func value(depth: Int = 0) throws -> Value {
            guard depth < 64 else { throw PinkhaDocumentExportError.exportFailed }
            skip(); let start = cursor
            guard cursor < end else { throw PinkhaDocumentExportError.exportFailed }
            let kind: Value.Kind
            switch bytes[cursor] {
            case 47:
                cursor += 1; let nameStart = cursor
                while cursor < end && !Self.delimiter(bytes[cursor]) { cursor += 1 }
                guard cursor > nameStart, bytes[nameStart..<cursor].allSatisfy({ $0 >= 33 && $0 <= 126 && $0 != 35 }) else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                kind = .name(String(decoding: bytes[nameStart..<cursor], as: UTF8.self))
            case 91:
                cursor += 1; var items: [Value] = []
                while true {
                    skip(); guard cursor < end else { throw PinkhaDocumentExportError.exportFailed }
                    if bytes[cursor] == 93 { cursor += 1; break }
                    items.append(try value(depth: depth + 1))
                }
                kind = .array(items)
            case 60 where cursor + 1 < end && bytes[cursor + 1] == 60:
                cursor += 2; var entries: [Value.Entry] = []; var keys = Set<String>()
                while true {
                    skip(); guard cursor + 1 < end else { throw PinkhaDocumentExportError.exportFailed }
                    if bytes[cursor] == 62 && bytes[cursor + 1] == 62 { cursor += 2; break }
                    let key = try value(depth: depth + 1)
                    guard let name = key.name, keys.insert(name).inserted else { throw PinkhaDocumentExportError.exportFailed }
                    entries.append(.init(key: name, keyRange: key.range, value: try value(depth: depth + 1)))
                }
                kind = .dictionary(entries)
            case 40:
                cursor += 1; var nesting = 1
                while nesting > 0 {
                    guard cursor < end else { throw PinkhaDocumentExportError.exportFailed }
                    let b = bytes[cursor]; cursor += 1
                    if b == 92 {
                        guard cursor < end else { throw PinkhaDocumentExportError.exportFailed }
                        let escaped = bytes[cursor]; cursor += 1
                        if escaped == 13 && cursor < end && bytes[cursor] == 10 { cursor += 1 }
                    } else if b == 40 {
                        nesting += 1; guard nesting < 64 else { throw PinkhaDocumentExportError.exportFailed }
                    } else if b == 41 { nesting -= 1 }
                }
                kind = .string
            case 60:
                cursor += 1
                while cursor < end && bytes[cursor] != 62 {
                    let b = bytes[cursor]
                    guard Self.whitespace(b) || (48...57).contains(b) || (65...70).contains(b) || (97...102).contains(b) else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    cursor += 1
                }
                guard cursor < end else { throw PinkhaDocumentExportError.exportFailed }
                cursor += 1; kind = .string
            default:
                let token = try word()
                if let number = Int(token) {
                    let afterNumber = cursor
                    if let generation = try? integer(), let marker = try? word(), marker == "R" {
                        guard number > 0, generation == 0 else { throw PinkhaDocumentExportError.exportFailed }
                        kind = .reference(number)
                    } else { cursor = afterNumber; kind = .integer(number) }
                } else {
                    guard token == "null" || token == "true" || token == "false" || Double(token) != nil else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    kind = .opaque
                }
            }
            return Value(range: start..<cursor, kind: kind)
        }
    }

    private final class ContentWitness {
        var ids = Set<Int>()
        var invalid = false
        var depth = 0
        var outerAllowsText = false
        let maximumID: Int
        let content: CGPDFContentStreamRef
        init(maximumID: Int, content: CGPDFContentStreamRef) { self.maximumID = maximumID; self.content = content }
    }

    private static func contentIDs(_ page: CGPDFPage, maximumID: Int) throws -> Set<Int> {
        guard let operators = CGPDFOperatorTableCreate() else { throw PinkhaDocumentExportError.exportFailed }
        defer { CGPDFOperatorTableRelease(operators) }
        let content = CGPDFContentStreamCreateWithPage(page)
        defer { CGPDFContentStreamRelease(content) }
        let witness = ContentWitness(maximumID: maximumID, content: content)
        CGPDFOperatorTableSetCallback(operators, "BDC") { scanner, info in
            guard let info else { return }
            let witness = Unmanaged<ContentWitness>.fromOpaque(info).takeUnretainedValue()
            var properties: CGPDFDictionaryRef?; var tag: UnsafePointer<CChar>?
            guard CGPDFScannerPopDictionary(scanner, &properties), let properties,
                  CGPDFScannerPopName(scanner, &tag), let tag else { witness.invalid = true; return }
            let name = String(cString: tag)
            if witness.depth == 0 {
                var identifier = CGPDFInteger(-1)
                guard ["P", "Span", "Figure"].contains(name),
                      CGPDFDictionaryGetInteger(properties, "MCID", &identifier),
                      identifier >= 0, identifier < witness.maximumID,
                      witness.ids.insert(Int(identifier)).inserted else { witness.invalid = true; return }
                witness.depth = 1
                witness.outerAllowsText = name != "Figure"
            } else {
                // CoreText emits one local replacement Span for composed
                // glyph clusters (for example e + combining acute). It belongs
                // to the enclosing real MCID, never to a second structure node.
                // Admit only that exact dictionary and one nested level.
                var actual: CGPDFStringRef?
                guard witness.depth == 1, witness.outerAllowsText, name == "Span",
                      CGPDFDictionaryGetCount(properties) == 1,
                      CGPDFDictionaryGetString(properties, "ActualText", &actual),
                      actual != nil else { witness.invalid = true; return }
                witness.depth = 2
            }
        }
        CGPDFOperatorTableSetCallback(operators, "EMC") { _, info in
            guard let info else { return }
            let witness = Unmanaged<ContentWitness>.fromOpaque(info).takeUnretainedValue()
            guard witness.depth > 0, witness.depth <= 2 else { witness.invalid = true; return }
            witness.depth -= 1
            if witness.depth == 0 { witness.outerAllowsText = false }
        }
        CGPDFOperatorTableSetCallback(operators, "BMC") { _, info in
            guard let info else { return }
            Unmanaged<ContentWitness>.fromOpaque(info).takeUnretainedValue().invalid = true
        }
        CGPDFOperatorTableSetCallback(operators, "Do") { scanner, info in
            guard let info else { return }
            let witness = Unmanaged<ContentWitness>.fromOpaque(info).takeUnretainedValue()
            var name: UnsafePointer<CChar>?
            guard witness.depth != 2, CGPDFScannerPopName(scanner, &name), let name,
                  let object = CGPDFContentStreamGetResource(witness.content, "XObject", name) else { witness.invalid = true; return }
            var stream: CGPDFStreamRef?
            guard CGPDFObjectGetValue(object, .stream, &stream), let stream else { witness.invalid = true; return }
            guard let dictionary = CGPDFStreamGetDictionary(stream) else { witness.invalid = true; return }
            var subtype: UnsafePointer<CChar>?; var ownership: CGPDFObjectRef?
            guard CGPDFDictionaryGetName(dictionary, "Subtype", &subtype), let subtype,
                  String(cString: subtype) == "Image",
                  !CGPDFDictionaryGetObject(dictionary, "StructParent", &ownership),
                  !CGPDFDictionaryGetObject(dictionary, "StructParents", &ownership) else { witness.invalid = true; return }
        }
        let scanner = CGPDFScannerCreate(content, operators, Unmanaged.passUnretained(witness).toOpaque())
        defer { CGPDFScannerRelease(scanner) }
        guard CGPDFScannerScan(scanner), !witness.invalid, witness.depth == 0 else { throw PinkhaDocumentExportError.exportFailed }
        return witness.ids
    }

    private struct ClassicPDF {
        let data: Data
        let bytes: [UInt8]
        let xref: Int
        let offsets: [Int]
        let trailer: Value
        var cache: [Int: Value] = [:]

        init(_ data: Data) throws {
            guard data.count > 20, data.starts(with: Data("%PDF-1.".utf8)),
                  let marker = data.range(of: Data("startxref".utf8), options: .backwards) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            self.data = data; bytes = Array(data)
            let markerStart = marker.lowerBound - data.startIndex
            let markerEnd = marker.upperBound - data.startIndex
            var tail = Syntax(bytes: bytes, cursor: markerEnd, end: bytes.count)
            let start = try tail.integer()
            guard start > 0, start < markerStart else { throw PinkhaDocumentExportError.exportFailed }
            while tail.cursor < bytes.count && Syntax.whitespace(bytes[tail.cursor]) { tail.cursor += 1 }
            guard tail.cursor + 5 <= bytes.count,
                  bytes[tail.cursor..<(tail.cursor + 5)].elementsEqual("%%EOF".utf8) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            tail.cursor += 5
            while tail.cursor < bytes.count && Syntax.whitespace(bytes[tail.cursor]) { tail.cursor += 1 }
            guard tail.cursor == bytes.count else { throw PinkhaDocumentExportError.exportFailed }
            var syntax = Syntax(bytes: bytes, cursor: start, end: markerStart)
            guard try syntax.word() == "xref", try syntax.integer() == 0 else { throw PinkhaDocumentExportError.exportFailed }
            let count = try syntax.integer()
            guard count > 1, count < data.count / 10 else { throw PinkhaDocumentExportError.exportFailed }
            var entries: [Int] = []; entries.reserveCapacity(count)
            for number in 0..<count {
                if number % 256 == 0 { try Task.checkCancellation() }
                let offset = try syntax.integer(), generation = try syntax.integer(), status = try syntax.word()
                if number == 0 {
                    guard offset == 0, generation == 65535, status == "f" else { throw PinkhaDocumentExportError.exportFailed }
                } else {
                    guard generation == 0, status == "n", offset >= 0, offset < start else { throw PinkhaDocumentExportError.exportFailed }
                }
                entries.append(offset)
            }
            guard try syntax.word() == "trailer" else { throw PinkhaDocumentExportError.exportFailed }
            let trailer = try syntax.value()
            guard trailer.entries != nil, trailer["Size"]?.integer == count, trailer["Root"]?.reference != nil,
                  trailer["Prev"] == nil, trailer["XRefStm"] == nil, trailer["Encrypt"] == nil else {
                throw PinkhaDocumentExportError.exportFailed
            }
            syntax.skip(); guard syntax.cursor == markerStart else { throw PinkhaDocumentExportError.exportFailed }
            self.xref = start; offsets = entries; self.trailer = trailer
        }

        mutating func object(_ number: Int) throws -> Value {
            if let value = cache[number] { return value }
            guard number > 0, number < offsets.count, offsets[number] > 0 else { throw PinkhaDocumentExportError.exportFailed }
            var syntax = Syntax(bytes: bytes, cursor: offsets[number], end: xref)
            guard try syntax.integer() == number, try syntax.integer() == 0, try syntax.word() == "obj" else {
                throw PinkhaDocumentExportError.exportFailed
            }
            let value = try syntax.value()
            let end = try syntax.word()
            guard end == "endobj" || (end == "stream" && value.entries != nil) else { throw PinkhaDocumentExportError.exportFailed }
            cache[number] = value; return value
        }

        func editedDictionary(_ value: Value, removing: Set<String> = [], adding: [String], rawEntries: [Data] = []) throws -> Data {
            guard let entries = value.entries else { throw PinkhaDocumentExportError.exportFailed }
            var result = Data("<<".utf8)
            for entry in entries where !removing.contains(entry.key) {
                result.append(32); result.append(contentsOf: bytes[entry.keyRange.lowerBound..<entry.value.range.upperBound])
            }
            for entry in adding { result.append(contentsOf: (" " + entry).utf8) }
            for entry in rawEntries { result.append(32); result.append(entry) }
            result.append(contentsOf: " >>".utf8); return result
        }


        mutating func canonicalizeFigureAlternatives(expectedCount: Int) throws -> Data {
            // A fresh modern CoreGraphics file has no unresolved references or
            // incremental history. It can reserve unused zero-offset slots. ClassicPDF already rejects encryption and
            // object/xref streams, and validates every classic xref entry.
            for number in 1..<offsets.count where offsets[number] > 0 {
                try Task.checkCancellation()
                _ = try object(number)
            }
            var referenced = Set<Int>()
            trailer.references(into: &referenced)
            for value in cache.values { value.references(into: &referenced) }
            guard referenced.allSatisfy({ $0 < offsets.count && offsets[$0] > 0 }),
                  let rootID = trailer["Root"]?.reference else { throw PinkhaDocumentExportError.exportFailed }
            let catalog = try object(rootID)
            guard catalog["Type"]?.name == "Catalog",
                  let structureID = catalog["StructTreeRoot"]?.reference,
                  let pagesID = catalog["Pages"]?.reference else { throw PinkhaDocumentExportError.exportFailed }
            let structure = try object(structureID)
            guard structure["Type"]?.name == "StructTreeRoot",
                  let documentID = structure["K"]?.reference,
                  let parentID = structure["ParentTree"]?.reference,
                  (try object(parentID)).entries != nil else { throw PinkhaDocumentExportError.exportFailed }
            var pageIDs: [Int] = []; var visitedPages = Set<Int>()
            try collectPages(pagesID, parent: nil, into: &pageIDs, visited: &visitedPages, depth: 0)
            var visited = Set<Int>(), counts: [Int: Set<Int>] = [:], figures = 0
            var updates: [Int: Data] = [:]
            try collectFigureAlternatives(documentID, parent: structureID, pageIDs: Set(pageIDs),
                visited: &visited, counts: &counts, figures: &figures, updates: &updates, depth: 0)
            guard figures == expectedCount else { throw PinkhaDocumentExportError.exportFailed }
            guard !updates.isEmpty else { return data }
            let freed = (1..<offsets.count).filter { offsets[$0] == 0 }
            return try appendingFigureUpdates(updates, freed: freed)
        }

        mutating func collectFigureAlternatives(_ number: Int, parent: Int, pageIDs: Set<Int>,
            visited: inout Set<Int>, counts: inout [Int: Set<Int>], figures: inout Int,
            updates: inout [Int: Data], depth: Int) throws {
            try Task.checkCancellation()
            guard depth < 64, visited.insert(number).inserted else { throw PinkhaDocumentExportError.exportFailed }
            let value = try object(number)
            guard value.entries != nil, value["P"]?.reference == parent,
                  value["Type"] == nil || value["Type"]?.name == "StructElem",
                  let tag = value["S"]?.name else { throw PinkhaDocumentExportError.exportFailed }
            if tag == "Figure" || tag == "Span" {
                guard let page = value["Pg"]?.reference, pageIDs.contains(page),
                      let mcid = value["K"]?.integer, mcid >= 0, mcid < offsets.count,
                      counts[page, default: []].insert(mcid).inserted else { throw PinkhaDocumentExportError.exportFailed }
                if tag == "Span" {
                    guard value["ActualText"]?.isString == true else { throw PinkhaDocumentExportError.exportFailed }
                    return
                }
                figures += 1
                guard value["ActualText"] == nil else { throw PinkhaDocumentExportError.exportFailed }
                if let alternative = value["AltText"] {
                    guard alternative.isString, value["Alt"] == nil else { throw PinkhaDocumentExportError.exportFailed }
                    var entry = Data("/Alt ".utf8)
                    entry.append(contentsOf: bytes[alternative.range])
                    updates[number] = try editedDictionary(value, removing: ["AltText"], adding: [], rawEntries: [entry])
                } else {
                    guard value["Alt"]?.isString == true else { throw PinkhaDocumentExportError.exportFailed }
                }
                return
            }
            guard (depth == 0 && tag == "Document") ||
                  (depth > 0 && ["Table", "TR", "TH", "TD"].contains(tag)) else { throw PinkhaDocumentExportError.exportFailed }
            guard let children = value["K"] else {
                guard tag == "TH" || tag == "TD" else { throw PinkhaDocumentExportError.exportFailed }
                return
            }
            for child in children.array ?? [children] {
                guard let childID = child.reference else { throw PinkhaDocumentExportError.exportFailed }
                try collectFigureAlternatives(childID, parent: number, pageIDs: pageIDs,
                    visited: &visited, counts: &counts, figures: &figures, updates: &updates, depth: depth + 1)
            }
        }

        func appendingFigureUpdates(_ updates: [Int: Data], freed: [Int]) throws -> Data {
            // Replace only proven Figure dictionaries through a regular
            // incremental update. Content streams, fonts, pixels, annotations,
            // page ownership and the existing parent tree are never rewritten.
            var result = data
            result.append(10)
            var changed: [Int: (Int, Int, String)] = [:]
            for (number, value) in updates.sorted(by: { $0.key < $1.key }) {
                try Task.checkCancellation()
                changed[number] = (result.count, 0, "n")
                result.append(contentsOf: "\(number) 0 obj\n".utf8)
                result.append(value)
                result.append(contentsOf: "\nendobj\n".utf8)
                guard result.count - data.count <= data.count else { throw PinkhaDocumentExportError.exportFailed }
            }
            if !freed.isEmpty {
                // Every reference was checked before these unreferenced
                // CoreGraphics allocation holes become ordinary free entries.
                changed[0] = (freed[0], 65535, "f")
                for (index, number) in freed.enumerated() {
                    changed[number] = (index + 1 < freed.count ? freed[index + 1] : 0, 1, "f")
                }
            }
            let nextXref = result.count
            result.append(contentsOf: "xref\n".utf8)
            for (number, entry) in changed.sorted(by: { $0.key < $1.key }) {
                guard entry.0 <= 9_999_999_999 else { throw PinkhaDocumentExportError.exportFailed }
                result.append(contentsOf: "\(number) 1\n".utf8)
                result.append(contentsOf: String(format: "%010lld %05d %@ \n", Int64(entry.0), entry.1, entry.2).utf8)
            }
            var removed = Set<String>()
            var rawEntries: [Data] = []
            if let identifiers = trailer["ID"] {
                guard let pair = identifiers.array, pair.count == 2, pair.allSatisfy(\.isString) else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                let updated = SHA256.hash(data: result).prefix(16).map { String(format: "%02x", $0) }.joined()
                var entry = Data("/ID [".utf8)
                entry.append(contentsOf: bytes[pair[0].range])
                entry.append(contentsOf: " <\(updated)>]".utf8)
                rawEntries.append(entry); removed.insert("ID")
            }
            result.append(contentsOf: "trailer\n".utf8)
            result.append(try editedDictionary(trailer, removing: removed, adding: ["/Prev \(xref)"], rawEntries: rawEntries))
            result.append(contentsOf: "\nstartxref\n\(nextXref)\n%%EOF\n".utf8)
            try PinkhaPDFExport.validateGeneratedStructure(result)
            return result
        }

        mutating func complete() throws -> Data {
            for number in 1..<offsets.count where offsets[number] != 0 {
                try Task.checkCancellation(); _ = try object(number)
            }
            guard let rootID = trailer["Root"]?.reference else { throw PinkhaDocumentExportError.exportFailed }
            let catalog = try object(rootID)
            guard catalog["Type"]?.name == "Catalog", let structureID = catalog["StructTreeRoot"]?.reference,
                  let pagesID = catalog["Pages"]?.reference else { throw PinkhaDocumentExportError.exportFailed }
            let structure = try object(structureID)
            guard structure["Type"]?.name == "StructTreeRoot", let documentID = structure["K"]?.reference,
                  let parentID = structure["ParentTree"]?.reference, let identityID = structure["IDTree"]?.reference,
                  parentID != identityID, parentID < offsets.count, identityID < offsets.count,
                  offsets[parentID] == 0, offsets[identityID] == 0,
                  structure["ParentTreeNextKey"] == nil else { throw PinkhaDocumentExportError.exportFailed }
            // Only these two direct structure-root entries may be unresolved.
            // In particular, an Info/resource reference must not alias an ID
            // that completion will define or place on the free-object list.
            var referenced = Set<Int>()
            trailer.references(into: &referenced)
            for (number, value) in cache {
                if number == structureID {
                    for entry in value.entries ?? [] where entry.key != "ParentTree" && entry.key != "IDTree" {
                        entry.value.references(into: &referenced)
                    }
                } else { value.references(into: &referenced) }
            }
            guard referenced.allSatisfy({ $0 < offsets.count && offsets[$0] > 0 }) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            let document = try object(documentID)
            guard document["Type"]?.name == "StructElem", document["S"]?.name == "Document",
                  document["P"]?.reference == structureID, document["ID"] == nil,
                  let children = document["K"]?.array, !children.isEmpty else { throw PinkhaDocumentExportError.exportFailed }
            var pageIDs: [Int] = []; var visitedPages = Set<Int>()
            try collectPages(pagesID, parent: nil, into: &pageIDs, visited: &visitedPages, depth: 0)
            guard let provider = CGDataProvider(data: data as CFData), let native = CGPDFDocument(provider),
                  native.numberOfPages == pageIDs.count else { throw PinkhaDocumentExportError.exportFailed }
            var mappings: [Int: [Int: Int]] = [:]; var elements = Set<Int>()
            let pageSet = Set(pageIDs)
            for child in children {
                try Task.checkCancellation()
                guard let number = child.reference, elements.insert(number).inserted else { throw PinkhaDocumentExportError.exportFailed }
                let element = try object(number)
                guard element["Type"]?.name == "StructElem",
                      ["Span", "Figure"].contains(element["S"]?.name ?? ""),
                      element["P"]?.reference == documentID, element["ID"] == nil,
                      (element["S"]?.name == "Span" ? element["ActualText"]?.isString == true :
                        element["Alt"]?.isString == true && element["ActualText"] == nil),
                      let page = element["Pg"]?.reference, pageSet.contains(page),
                      let mcid = element["K"]?.integer, mcid >= 0, mcid < offsets.count,
                      mappings[page]?[mcid] == nil else { throw PinkhaDocumentExportError.exportFailed }
                mappings[page, default: [:]][mcid] = number
            }
            var updates: [Int: Data] = [:]; var parentTree = Data("<< /Nums [".utf8)
            for (key, pageID) in pageIDs.enumerated() {
                try Task.checkCancellation()
                guard let page = native.page(at: key + 1) else { throw PinkhaDocumentExportError.exportFailed }
                let map = mappings[pageID] ?? [:]
                guard try contentIDs(page, maximumID: offsets.count) == Set(map.keys) else { throw PinkhaDocumentExportError.exportFailed }
                let original = try object(pageID)
                guard original["StructParents"] == nil, original["StructParent"] == nil else { throw PinkhaDocumentExportError.exportFailed }
                updates[pageID] = try editedDictionary(original, adding: ["/StructParents \(key)"])
                parentTree.append(contentsOf: " \(key) [".utf8)
                if let maximum = map.keys.max() {
                    for identifier in 0...maximum {
                        if identifier % 256 == 0 { try Task.checkCancellation() }
                        parentTree.append(contentsOf: (map[identifier].map { " \($0) 0 R" } ?? " null").utf8)
                        guard parentTree.count <= data.count else { throw PinkhaDocumentExportError.exportFailed }
                    }
                }
                parentTree.append(contentsOf: " ]".utf8)
            }
            parentTree.append(contentsOf: " ] >>".utf8); updates[parentID] = parentTree
            updates[structureID] = try editedDictionary(structure, removing: ["IDTree"], adding: ["/ParentTreeNextKey \(pageIDs.count)"])
            let freed = (1..<offsets.count).filter { offsets[$0] == 0 && $0 != parentID }
            guard freed.contains(identityID) else { throw PinkhaDocumentExportError.exportFailed }
            var result = data; result.append(10); var changed: [Int: (Int, Int, String)] = [:]
            for (number, value) in updates.sorted(by: { $0.key < $1.key }) {
                changed[number] = (result.count, 0, "n")
                result.append(contentsOf: "\(number) 0 obj\n".utf8); result.append(value); result.append(contentsOf: "\nendobj\n".utf8)
                guard result.count - data.count <= data.count else { throw PinkhaDocumentExportError.exportFailed }
            }
            changed[0] = (freed.first ?? 0, 65535, "f")
            for (index, number) in freed.enumerated() { changed[number] = (index + 1 < freed.count ? freed[index + 1] : 0, 1, "f") }
            let nextXref = result.count; result.append(contentsOf: "xref\n".utf8)
            for (number, entry) in changed.sorted(by: { $0.key < $1.key }) {
                guard entry.0 <= 9_999_999_999 else { throw PinkhaDocumentExportError.exportFailed }
                result.append(contentsOf: "\(number) 1\n".utf8)
                result.append(contentsOf: String(format: "%010lld %05d %@ \n", Int64(entry.0), entry.1, entry.2).utf8)
            }
            // An incremental update keeps the permanent first file ID, while
            // the second identifies these updated bytes (ISO 32000-1, 14.4).
            let additions = ["/Prev \(xref)"]
            var rawEntries: [Data] = []
            var removed = Set<String>()
            if let identifiers = trailer["ID"] {
                guard let pair = identifiers.array, pair.count == 2,
                      pair.allSatisfy(\.isString) else { throw PinkhaDocumentExportError.exportFailed }
                let updated = SHA256.hash(data: result).prefix(16).map { String(format: "%02x", $0) }.joined()
                var updatedIDs = Data("/ID [".utf8)
                updatedIDs.append(contentsOf: bytes[pair[0].range])
                updatedIDs.append(contentsOf: " <\(updated)>]".utf8)
                rawEntries.append(updatedIDs)
                removed.insert("ID")
            }
            result.append(contentsOf: "trailer\n".utf8)
            result.append(try editedDictionary(trailer, removing: removed, adding: additions, rawEntries: rawEntries))
            result.append(contentsOf: "\nstartxref\n\(nextXref)\n%%EOF\n".utf8)
            try PinkhaPDFExport.validateGeneratedStructure(result)
            return result
        }

        mutating func collectPages(_ number: Int, parent: Int?, into pages: inout [Int], visited: inout Set<Int>, depth: Int) throws {
            guard depth < 64, visited.insert(number).inserted else { throw PinkhaDocumentExportError.exportFailed }
            let value = try object(number)
            if let parent { guard value["Parent"]?.reference == parent else { throw PinkhaDocumentExportError.exportFailed } }
            if value["Type"]?.name == "Page" { pages.append(number); return }
            guard value["Type"]?.name == "Pages", let children = value["Kids"]?.array else { throw PinkhaDocumentExportError.exportFailed }
            let before = pages.count
            for child in children {
                try Task.checkCancellation()
                guard let childID = child.reference else { throw PinkhaDocumentExportError.exportFailed }
                try collectPages(childID, parent: number, into: &pages, visited: &visited, depth: depth + 1)
            }
            guard value["Count"]?.integer == pages.count - before else { throw PinkhaDocumentExportError.exportFailed }
        }
    }
}
#endif
