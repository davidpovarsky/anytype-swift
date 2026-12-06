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



    /// Ephemeral headings captured from the original Writer. The native point is
    /// supplied to addDestination while its first original shaped line is drawn.
    /// Names are caller identities, not a claim that CoreGraphics serializes a
    /// name tree. Completion binds only an existing native XYZ object.
    struct OutlineWitness {
        struct Source {
            let name: String
            let sourceID: String?
            let sourceIndex: Int?
            let title: String
            let level: Int
        }
        struct Line {
            let source: Source
            let page: Int
            let ordinal: Int
            let actual: String
            let bounds: CGRect
            let point: CGPoint
        }
        var sources: [Source]
        var lines: [Line]
        var rawDigest: Data
        func sealed(for data: Data) -> Self {
            var copy = self; copy.rawDigest = Data(SHA256.hash(data: data)); return copy
        }
    }

    static func complete(_ data: Data, outlines: OutlineWitness,
                         tables: TableWitness?, modernFigureCount: Int?) throws -> Data {
        try Task.checkCancellation()
        guard outlines.rawDigest == Data(SHA256.hash(data: data)),
              !outlines.sources.isEmpty, outlines.lines.count == outlines.sources.count else {
            throw PinkhaDocumentExportError.exportFailed
        }
        var pdf = try ClassicPDF(data)
        let updates = try pdf.outlineUpdates(outlines, modern: modernFigureCount != nil)
        if let count = modernFigureCount {
            guard count >= 0, tables == nil else { throw PinkhaDocumentExportError.exportFailed }
            try PinkhaPDFExport.validateGeneratedStructure(data)
            return try pdf.canonicalizeFigureAlternatives(expectedCount: count, additionalUpdates: updates)
        }
        if let tables {
            guard tables.rawDigest == outlines.rawDigest, !tables.fragments.isEmpty else {
                throw PinkhaDocumentExportError.exportFailed
            }
            try validate(tables)
            return try pdf.completeTables(tables, additionalUpdates: updates)
        }
        return try pdf.complete(additionalUpdates: updates)
    }

    private struct OutlineSpan {
        let id: Int
        let mcid: Int
        let actual: String
    }
    private final class OutlineProof {
        let witness: OutlineWitness
        let pages: [Int]
        let children: [[Int]]
        let spans: [Int: [OutlineSpan]]
        let destinations: [Int: [Int: (Double, Double)]]
        var visited = Set<Int>()
        var destinationsUsed = Set<Int>()
        var updates: [Int: Data] = [:]
        init(witness: OutlineWitness, pages: [Int], children: [[Int]],
             spans: [Int: [OutlineSpan]], destinations: [Int: [Int: (Double, Double)]]) {
            self.witness = witness; self.pages = pages; self.children = children
            self.spans = spans; self.destinations = destinations
        }
    }

    private static func sameOutlineSource(_ left: OutlineWitness.Source,
                                          _ right: OutlineWitness.Source) -> Bool {
        sameUTF8(left.name, right.name) && sameUTF8(left.sourceID, right.sourceID) &&
        left.sourceIndex == right.sourceIndex && sameUTF8(left.title, right.title) &&
        left.level == right.level
    }

    /// Ephemeral proof produced while this Writer emits its own legacy tags.
    /// It is never decoded from a document and never persists source identities.
    struct TableWitness {
        struct Original { let id: String; let table: PinkhaAuthoringTable }
        struct CellSlice {
            let sourceID: String?
            let original: String?
            let range: Range<Int>
        }
        struct Fragment {
            let page: Int
            let tableID: String
            let rowID: String
            let header: Bool
            let columnIDs: [String]
            let cells: [CellSlice]
        }
        enum Item {
            case row(Int)
            case span(page: Int, actual: String, fragment: Int?, column: Int?)
            case figure(page: Int, alternative: String)
        }
        var originals: [Original]
        var fragments: [Fragment] = []
        var items: [Item] = []
        var rawDigest = Data()
    }

    final class TableCapture {
        var page = 0
        var witness: TableWitness
        init(originals: [TableWitness.Original]) { witness = TableWitness(originals: originals) }

        func row(tableID: String, rowID: String, header: Bool,
                 texts: [String?], ranges: [Range<Int>]) throws -> Int {
            guard page > 0, let table = witness.originals.first(where: { PinkhaPDFLegacyStructure.sameUTF8($0.id, tableID) })?.table,
                  let row = table.rows.first(where: { PinkhaPDFLegacyStructure.sameUTF8($0.id, rowID) }),
                  row.isHeader == header, texts.count == table.columnIDs.count,
                  ranges.count == texts.count, row.cellBlockIDs.count == texts.count else {
                throw PinkhaDocumentExportError.exportFailed
            }
            let index = witness.fragments.count
            let cells = zip(zip(row.cellBlockIDs, texts), ranges).map {
                TableWitness.CellSlice(sourceID: $0.0.0, original: $0.0.1, range: $0.1)
            }
            witness.fragments.append(.init(page: page, tableID: tableID, rowID: rowID,
                header: header, columnIDs: table.columnIDs, cells: cells))
            witness.items.append(.row(index))
            return index
        }

        func span(_ actual: String, fragment: Int? = nil, column: Int? = nil) {
            witness.items.append(.span(page: page, actual: actual, fragment: fragment, column: column))
        }
        func figure(_ alternative: String) {
            witness.items.append(.figure(page: page, alternative: alternative))
        }
        func sealed(for data: Data) -> TableWitness {
            var result = witness
            result.rawDigest = Data(SHA256.hash(data: data))
            return result
        }
    }

    /// The flat path above is deliberately unchanged. Only a matching Writer
    /// witness can admit balanced, proven-empty native table scaffolds.
    static func complete(_ data: Data, tables witness: TableWitness) throws -> Data {
        try Task.checkCancellation()
        guard witness.rawDigest == Data(SHA256.hash(data: data)), !witness.fragments.isEmpty else {
            throw PinkhaDocumentExportError.exportFailed
        }
        try validate(witness)
        var pdf = try ClassicPDF(data)
        return try pdf.completeTables(witness)
    }

    /// Provenance compares the original code units, never Unicode canonical
    /// equivalence. Different combining orders and normalized identity aliases
    /// cannot substitute for the exact native Writer capture.
    private static func sameUTF8(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }
    private static func sameUTF8(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (.none, .none): true
        case (.some(let left), .some(let right)): sameUTF8(left, right)
        default: false
        }
    }
    private static func sameUTF8(_ lhs: [String], _ rhs: [String]) -> Bool {
        lhs.count == rhs.count && zip(lhs, rhs).allSatisfy { sameUTF8($0.0, $0.1) }
    }
    private static func sameUTF8(_ lhs: [String?], _ rhs: [String?]) -> Bool {
        lhs.count == rhs.count && zip(lhs, rhs).allSatisfy { sameUTF8($0.0, $0.1) }
    }

    private static func validate(_ witness: TableWitness) throws {
        guard !witness.originals.isEmpty,
              Set(witness.originals.map(\.id)).count == witness.originals.count else {
            throw PinkhaDocumentExportError.exportFailed
        }
        for original in witness.originals {
            guard !original.id.isEmpty, !original.table.columnIDs.isEmpty, !original.table.rows.isEmpty,
                  Set(original.table.columnIDs).count == original.table.columnIDs.count,
                  original.table.columnIDs.allSatisfy({ !$0.isEmpty }),
                  Set(original.table.rows.map(\.id)).count == original.table.rows.count,
                  original.table.rows.allSatisfy({ !$0.id.isEmpty && $0.cellBlockIDs.count == original.table.columnIDs.count }) else {
                throw PinkhaDocumentExportError.exportFailed
            }
        }
        var nextRows: [String: Int] = [:]
        var activeRows: [String: String] = [:]
        var starts: [String: [String: [Int]]] = [:]
        var originalText: [String: [String: [String?]]] = [:]
        for fragment in witness.fragments {
            try Task.checkCancellation()
            guard fragment.page > 0,
                  let table = witness.originals.first(where: { sameUTF8($0.id, fragment.tableID) })?.table,
                  sameUTF8(fragment.columnIDs, table.columnIDs), fragment.cells.count == table.columnIDs.count,
                  let rowIndex = table.rows.firstIndex(where: { sameUTF8($0.id, fragment.rowID) }) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            let row = table.rows[rowIndex]
            guard row.isHeader == fragment.header,
                  sameUTF8(row.cellBlockIDs, fragment.cells.map(\.sourceID)) else { throw PinkhaDocumentExportError.exportFailed }
            let previous = starts[fragment.tableID]?[fragment.rowID]
            if previous == nil {
                guard rowIndex == nextRows[fragment.tableID, default: 0] else { throw PinkhaDocumentExportError.exportFailed }
                if let active = activeRows[fragment.tableID],
                   let lengths = originalText[fragment.tableID]?[active],
                   let offsets = starts[fragment.tableID]?[active] {
                    guard offsets == lengths.map({ $0?.utf16.count ?? 0 }) else { throw PinkhaDocumentExportError.exportFailed }
                }
                nextRows[fragment.tableID] = rowIndex + 1
                activeRows[fragment.tableID] = fragment.rowID
                originalText[fragment.tableID, default: [:]][fragment.rowID] = fragment.cells.map(\.original)
            } else {
                guard sameUTF8(activeRows[fragment.tableID], fragment.rowID),
                      let previousText = originalText[fragment.tableID]?[fragment.rowID],
                      sameUTF8(previousText, fragment.cells.map(\.original)),
                      previous != fragment.cells.map({ $0.original?.utf16.count ?? 0 }) else {
                    throw PinkhaDocumentExportError.exportFailed
                }
            }
            let offsets = previous ?? Array(repeating: 0, count: fragment.cells.count)
            var advanced = false
            for (column, cell) in fragment.cells.enumerated() {
                let length = cell.original?.utf16.count ?? 0
                guard (cell.sourceID == nil) == (cell.original == nil),
                      cell.range.lowerBound == offsets[column], cell.range.upperBound >= cell.range.lowerBound,
                      cell.range.upperBound <= length else { throw PinkhaDocumentExportError.exportFailed }
                advanced = advanced || !cell.range.isEmpty
            }
            guard advanced || (previous == nil && fragment.cells.allSatisfy({ $0.original == nil })) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            starts[fragment.tableID, default: [:]][fragment.rowID] = fragment.cells.map { $0.range.upperBound }
        }
        for original in witness.originals {
            guard nextRows[original.id] == original.table.rows.count else { throw PinkhaDocumentExportError.exportFailed }
            for row in original.table.rows {
                guard let text = originalText[original.id]?[row.id],
                      starts[original.id]?[row.id] == text.map({ $0?.utf16.count ?? 0 }) else {
                    throw PinkhaDocumentExportError.exportFailed
                }
            }
        }
        var rendered = witness.fragments.map { Array(repeating: "", count: $0.cells.count) }
        var nextFragment = 0, active: Int?, lastColumn = -1, lastPage = 0
        for item in witness.items {
            try Task.checkCancellation()
            switch item {
            case .row(let index):
                guard index == nextFragment, index < witness.fragments.count else { throw PinkhaDocumentExportError.exportFailed }
                let page = witness.fragments[index].page
                guard page >= lastPage else { throw PinkhaDocumentExportError.exportFailed }
                lastPage = page; nextFragment += 1; active = index; lastColumn = -1
            case .span(let page, let actual, let fragment, let column):
                guard page >= lastPage else { throw PinkhaDocumentExportError.exportFailed }
                lastPage = page
                if let fragment, let column {
                    guard fragment == active, witness.fragments.indices.contains(fragment),
                          page == witness.fragments[fragment].page,
                          witness.fragments[fragment].cells.indices.contains(column), column >= lastColumn else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    rendered[fragment][column] += actual; lastColumn = column
                } else {
                    guard fragment == nil, column == nil else { throw PinkhaDocumentExportError.exportFailed }
                    active = nil
                }
            case .figure(let page, _):
                guard page >= lastPage else { throw PinkhaDocumentExportError.exportFailed }
                lastPage = page; active = nil
            }
        }
        guard nextFragment == witness.fragments.count else { throw PinkhaDocumentExportError.exportFailed }
        for (index, fragment) in witness.fragments.enumerated() {
            for (column, cell) in fragment.cells.enumerated() {
                let expected = (cell.original as NSString?)?.substring(with:
                    NSRange(location: cell.range.lowerBound, length: cell.range.count)) ?? ""
                guard sameUTF8(rendered[index][column], expected) else { throw PinkhaDocumentExportError.exportFailed }
            }
        }
    }

    private enum TableStreamStep {
        case beginEmpty(Int?)
        case endEmpty
        case beginLeaf(Int, String)
        case endLeaf
    }
    private final class TableStreamWitness {
        let steps: [TableStreamStep]
        let maximumID: Int
        let content: CGPDFContentStreamRef
        var cursor = 0
        var emptyDepth = 0
        var leafRole: String?
        var localActualText = false
        var ids = Set<Int>()
        var emptyIDs = Set<Int>()
        var invalid = false
        init(steps: [TableStreamStep], maximumID: Int, content: CGPDFContentStreamRef) {
            self.steps = steps; self.maximumID = maximumID; self.content = content
        }
    }

    private static func tableContentIDs(_ page: CGPDFPage, maximumID: Int,
                                        steps: [TableStreamStep]) throws -> (all: Set<Int>, empty: Set<Int>) {
        guard let operators = CGPDFOperatorTableCreate() else { throw PinkhaDocumentExportError.exportFailed }
        defer { CGPDFOperatorTableRelease(operators) }
        let content = CGPDFContentStreamCreateWithPage(page)
        defer { CGPDFContentStreamRelease(content) }
        let state = TableStreamWitness(steps: steps, maximumID: maximumID, content: content)
        CGPDFOperatorTableSetCallback(operators, "BDC") { scanner, info in
            guard let info else { return }
            let state = Unmanaged<TableStreamWitness>.fromOpaque(info).takeUnretainedValue()
            var properties: CGPDFDictionaryRef?, tag: UnsafePointer<CChar>?
            guard CGPDFScannerPopDictionary(scanner, &properties), let properties,
                  CGPDFScannerPopName(scanner, &tag), let tag else { state.invalid = true; return }
            let name = String(cString: tag)
            if state.leafRole != nil {
                var actual: CGPDFStringRef?
                guard state.leafRole == "Span", !state.localActualText, name == "Span",
                      CGPDFDictionaryGetCount(properties) == 1,
                      CGPDFDictionaryGetString(properties, "ActualText", &actual), actual != nil else {
                    state.invalid = true; return
                }
                state.localActualText = true
                return
            }
            var identifier = CGPDFInteger(-1)
            guard state.cursor < state.steps.count, CGPDFDictionaryGetCount(properties) == 1,
                  CGPDFDictionaryGetInteger(properties, "MCID", &identifier),
                  identifier >= 0, identifier < state.maximumID,
                  state.ids.insert(Int(identifier)).inserted else { state.invalid = true; return }
            switch state.steps[state.cursor] {
            case .beginEmpty(let expected):
                guard name == "P", state.emptyDepth < 3, expected == nil || expected == Int(identifier) else {
                    state.invalid = true; return
                }
                state.emptyDepth += 1; state.emptyIDs.insert(Int(identifier))
            case .beginLeaf(let expected, let role):
                guard state.emptyDepth == 0, expected == Int(identifier),
                      ["P", role].contains(name) else { state.invalid = true; return }
                state.leafRole = role
            default: state.invalid = true; return
            }
            state.cursor += 1
        }
        CGPDFOperatorTableSetCallback(operators, "EMC") { _, info in
            guard let info else { return }
            let state = Unmanaged<TableStreamWitness>.fromOpaque(info).takeUnretainedValue()
            if state.localActualText { state.localActualText = false; return }
            guard state.cursor < state.steps.count else { state.invalid = true; return }
            switch state.steps[state.cursor] {
            case .endEmpty:
                guard state.emptyDepth > 0, state.leafRole == nil else { state.invalid = true; return }
                state.emptyDepth -= 1
            case .endLeaf:
                guard state.emptyDepth == 0, state.leafRole != nil else { state.invalid = true; return }
                state.leafRole = nil
            default: state.invalid = true; return
            }
            state.cursor += 1
        }
        // Empty scaffolds may contain only their exact balanced BDC/EMC graph.
        // Reject even nonpainting state changes there; nothing can leak into
        // later original glyph drawing. Every standard painting operator is covered.
        for op in ["b", "B", "b*", "B*", "BT", "c", "cm", "CS", "cs", "d", "d0", "d1", "ET",
                   "f", "F", "f*", "G", "g", "gs", "h", "i", "j", "J", "K", "k", "l", "m", "M",
                   "n", "q", "Q", "re", "RG", "rg", "ri", "s", "S", "SC", "sc", "SCN", "scn",
                   "sh", "T*", "Tc", "Td", "TD", "Tf", "Tj", "TJ", "TL", "Tm", "Tr", "Ts", "Tw",
                   "Tz", "v", "w", "W", "W*", "y", "'", "\""] {
            CGPDFOperatorTableSetCallback(operators, op) { _, info in
                guard let info else { return }
                let state = Unmanaged<TableStreamWitness>.fromOpaque(info).takeUnretainedValue()
                if state.emptyDepth > 0 { state.invalid = true }
            }
        }
        for op in ["BMC", "MP", "DP", "BX", "EX", "BI", "ID", "EI"] {
            CGPDFOperatorTableSetCallback(operators, op) { _, info in
                guard let info else { return }
                Unmanaged<TableStreamWitness>.fromOpaque(info).takeUnretainedValue().invalid = true
            }
        }
        CGPDFOperatorTableSetCallback(operators, "Do") { scanner, info in
            guard let info else { return }
            let state = Unmanaged<TableStreamWitness>.fromOpaque(info).takeUnretainedValue()
            var name: UnsafePointer<CChar>?
            guard state.emptyDepth == 0, !state.localActualText, state.leafRole == "Figure",
                  CGPDFScannerPopName(scanner, &name), let name,
                  let object = CGPDFContentStreamGetResource(state.content, "XObject", name) else { state.invalid = true; return }
            var stream: CGPDFStreamRef?
            guard CGPDFObjectGetValue(object, .stream, &stream), let stream,
                  let dictionary = CGPDFStreamGetDictionary(stream) else { state.invalid = true; return }
            var subtype: UnsafePointer<CChar>?, ownership: CGPDFObjectRef?
            guard CGPDFDictionaryGetName(dictionary, "Subtype", &subtype), let subtype,
                  String(cString: subtype) == "Image",
                  !CGPDFDictionaryGetObject(dictionary, "StructParent", &ownership),
                  !CGPDFDictionaryGetObject(dictionary, "StructParents", &ownership) else { state.invalid = true; return }
        }
        let scanner = CGPDFScannerCreate(content, operators, Unmanaged.passUnretained(state).toOpaque())
        defer { CGPDFScannerRelease(scanner) }
        guard CGPDFScannerScan(scanner), !state.invalid, state.cursor == state.steps.count,
              state.emptyDepth == 0, state.leafRole == nil, !state.localActualText else {
            throw PinkhaDocumentExportError.exportFailed
        }
        return (state.ids, state.emptyIDs)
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



        /// This is the observed fresh CoreGraphics metadata representation:
        /// seven significant decimal digits. Half a serialization unit admits
        /// native rounding only; a second target within two units is ambiguous.
        /// The original XYZ bytes are referenced, never recomputed or rewritten.
        func nativeCoordinateUnit(_ expected: Double) -> Double {
            if expected == 0 { return 0 }
            return pow(10, floor(log10(abs(expected))) - 6)
        }

        func scalar(_ value: Value) throws -> Double {
            guard value.reference == nil, value.name == nil, value.array == nil,
                  value.entries == nil, !value.isString,
                  let result = Double(String(decoding: bytes[value.range], as: UTF8.self)),
                  result.isFinite else { throw PinkhaDocumentExportError.exportFailed }
            return result
        }

        func nativeCoordinate(_ value: Double, matches expected: Double) -> Bool {
            guard value.isFinite, expected.isFinite else { return false }
            if expected == 0 { return value == 0 }
            return abs(value - expected) <= nativeCoordinateUnit(expected) * 0.500001
        }

        mutating func outlineUpdates(_ witness: OutlineWitness, modern: Bool) throws -> [Int: Data] {
            guard Set(witness.sources.map(\.name)).count == witness.sources.count,
                  Set(witness.sources.compactMap(\.sourceID)).count ==
                    witness.sources.compactMap(\.sourceID).count,
                  witness.sources.filter({ $0.sourceID == nil }).count <= 1 else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var roots: [Int] = [], children = Array(repeating: [Int](), count: witness.sources.count)
            var ancestors: [Int] = [], previousPage = 0, previousOrdinal = -1
            for (index, source) in witness.sources.enumerated() {
                let line = witness.lines[index]
                guard sameOutlineSource(source, line.source), source.level >= 0,
                      !source.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
                      line.page > 0, line.page >= previousPage, line.ordinal >= 0,
                      line.page != previousPage || line.ordinal > previousOrdinal,
                      !line.actual.isEmpty, line.bounds.width > 0, line.bounds.height > 0,
                      [line.bounds.minX, line.bounds.minY, line.bounds.maxX, line.bounds.maxY,
                       line.point.x, line.point.y].allSatisfy(\.isFinite),
                      line.point.x == line.bounds.minX, line.point.y == line.bounds.maxY else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                if let sourceID = source.sourceID, let sourceIndex = source.sourceIndex {
                    guard !sourceID.isEmpty, sourceIndex >= 0,
                          sameUTF8(source.name, "pinkha-outline-block-\(sourceIndex)") else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                } else {
                    guard source.sourceID == nil, source.sourceIndex == nil, source.level == 0,
                          index == 0, sameUTF8(source.name, "pinkha-outline-document-title") else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                }
                previousPage = line.page; previousOrdinal = line.ordinal
                while let previous = ancestors.last, witness.sources[previous].level >= source.level {
                    ancestors.removeLast()
                }
                if let parent = ancestors.last { children[parent].append(index) }
                else { roots.append(index) }
                ancestors.append(index)
            }
            for number in 1..<offsets.count where offsets[number] > 0 {
                try Task.checkCancellation(); _ = try object(number)
            }
            guard let catalogID = trailer["Root"]?.reference else { throw PinkhaDocumentExportError.exportFailed }
            let catalog = try object(catalogID)
            guard catalog["Type"]?.name == "Catalog",
                  let outlineID = catalog["Outlines"]?.reference,
                  let pagesID = catalog["Pages"]?.reference,
                  let structureID = catalog["StructTreeRoot"]?.reference else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var pages: [Int] = [], visitedPages = Set<Int>()
            try collectPages(pagesID, parent: nil, into: &pages, visited: &visitedPages, depth: 0)
            guard witness.lines.allSatisfy({ $0.page <= pages.count }),
                  let provider = CGDataProvider(data: data as CFData), let native = CGPDFDocument(provider),
                  native.numberOfPages == pages.count, let nativeCatalog = native.catalog else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var nativeOutline: CGPDFDictionaryRef?, nativeStructure: CGPDFDictionaryRef?, nativeDocument: CGPDFDictionaryRef?
            guard CGPDFDictionaryGetDictionary(nativeCatalog, "Outlines", &nativeOutline), let nativeOutline,
                  CGPDFDictionaryGetDictionary(nativeCatalog, "StructTreeRoot", &nativeStructure), let nativeStructure,
                  CGPDFDictionaryGetDictionary(nativeStructure, "K", &nativeDocument), let nativeDocument,
                  let documentID = (try object(structureID))["K"]?.reference else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var nativeElements: [Int: CGPDFDictionaryRef] = [:]
            try collectNativeElements(documentID, dictionary: nativeDocument, into: &nativeElements,
                                      implicitModernType: modern)
            let pageSet = Set(pages)
            var spans: [Int: [OutlineSpan]] = [:]
            var nativeSpanIDs = Set<Int>()
            for (id, dictionary) in nativeElements {
                let value = try object(id)
                if value["S"]?.name != "Span" { continue }
                var text: CGPDFStringRef?
                guard let page = value["Pg"]?.reference, pageSet.contains(page),
                      let mcid = value["K"]?.integer, mcid >= 0,
                      CGPDFDictionaryGetString(dictionary, "ActualText", &text), let text,
                      let actual = CGPDFStringCopyTextString(text) else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                spans[page, default: []].append(.init(id: id, mcid: mcid, actual: actual as String))
                nativeSpanIDs.insert(id)
            }
            guard Set(cache.filter({ $0.value["S"]?.name == "Span" }).keys) == nativeSpanIDs else {
                throw PinkhaDocumentExportError.exportFailed
            }
            for page in pages {
                let list = (spans[page] ?? []).sorted { $0.mcid < $1.mcid }
                guard Set(list.map(\.mcid)).count == list.count else { throw PinkhaDocumentExportError.exportFailed }
                spans[page] = list
            }
            var destinations: [Int: [Int: (Double, Double)]] = [:]
            for (id, value) in cache {
                guard let array = value.array, array.count > 1, array[1].name == "XYZ" else { continue }
                guard array.count == 5, let page = array[0].reference, pageSet.contains(page),
                      try scalar(array[4]) == 0 else { throw PinkhaDocumentExportError.exportFailed }
                destinations[page, default: [:]][id] = (try scalar(array[2]), try scalar(array[3]))
            }
            let root = try object(outlineID)
            guard Set(root.entries?.map(\.key) ?? []).isSubset(of: ["First", "Last", "Count"]),
                  root["Count"]?.integer == -roots.count else { throw PinkhaDocumentExportError.exportFailed }
            let proof = OutlineProof(witness: witness, pages: pages, children: children,
                                     spans: spans, destinations: destinations)
            try proveOutlineChildren(parent: outlineID, value: root, native: nativeOutline,
                                     expected: roots, proof: proof, depth: 0)
            let originalNodes = Set(cache.filter {
                $0.value["Title"] != nil && ($0.value["Dest"] != nil || $0.value["A"] != nil ||
                                            $0.value["First"] != nil || $0.value["Last"] != nil)
            }.keys)
            guard proof.visited.count == witness.sources.count, proof.visited == originalNodes,
                  proof.destinationsUsed.count == witness.sources.count else {
                throw PinkhaDocumentExportError.exportFailed
            }
            return proof.updates
        }

        mutating func proveOutlineChildren(parent: Int, value: Value, native: CGPDFDictionaryRef,
                                           expected: [Int], proof: OutlineProof, depth: Int) throws {
            guard depth < 64 else { throw PinkhaDocumentExportError.exportFailed }
            if expected.isEmpty {
                guard value["First"] == nil, value["Last"] == nil, value["Count"] == nil else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                return
            }
            guard let first = value["First"]?.reference, let last = value["Last"]?.reference else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var next: Int? = first, previous: Int?
            var dictionary: CGPDFDictionaryRef?
            guard CGPDFDictionaryGetDictionary(native, "First", &dictionary) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            for (position, index) in expected.enumerated() {
                try Task.checkCancellation()
                guard let id = next, let nodeNative = dictionary, proof.visited.insert(id).inserted else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                let node = try object(id), source = proof.witness.sources[index], line = proof.witness.lines[index]
                let page = proof.pages[line.page - 1]
                let childIndices = proof.children[index]
                var title: CGPDFStringRef?
                guard Set(node.entries?.map(\.key) ?? []).isSubset(of:
                        ["Title", "Dest", "Count", "First", "Last", "Prev", "Next"]),
                      (previous == nil ? node["Prev"] == nil : node["Prev"]?.reference == previous),
                      node["Count"]?.integer == (childIndices.isEmpty ? nil : childIndices.count),
                      CGPDFDictionaryGetString(nodeNative, "Title", &title), let title,
                      let decoded = CGPDFStringCopyTextString(title), sameUTF8(decoded as String, source.title),
                      let fit = node["Dest"]?.array, fit.count == 6, fit[0].reference == page,
                      fit[1].name == "FitR",
                      let rect = CGRect(dictionaryRepresentation: line.bounds.dictionaryRepresentation) else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                // Retained native outline output serializes rectangle edges through
                // single precision before its seven-significant-digit PDF form.
                // The original caller point and XYZ matching remain Double.
                // Keep the same half-unit bound; do not enlarge a tolerance to
                // hide the observed native representation conversion.
                let nativeEdges = [rect.minX, rect.minY, rect.maxX, rect.maxY].map { Double(Float($0)) }
                for (number, expectedCoordinate) in zip(fit.dropFirst(2), nativeEdges) {
                    guard nativeCoordinate(try scalar(number), matches: expectedCoordinate) else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                }
                guard let spans = proof.spans[page], spans.indices.contains(line.ordinal),
                      sameUTF8(spans[line.ordinal].actual, line.actual) else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                let x = Double(line.point.x), y = Double(line.point.y)
                let near = (proof.destinations[page] ?? [:]).filter {
                    abs($0.value.0 - x) <= nativeCoordinateUnit(x) * 2 &&
                    abs($0.value.1 - y) <= nativeCoordinateUnit(y) * 2
                }
                guard near.count == 1, let destination = near.first,
                      nativeCoordinate(destination.value.0, matches: x),
                      nativeCoordinate(destination.value.1, matches: y),
                      proof.destinationsUsed.insert(destination.key).inserted else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                proof.updates[id] = try editedDictionary(node, removing: ["Dest"],
                    adding: ["/Dest \(destination.key) 0 R", "/Parent \(parent) 0 R"])
                try proveOutlineChildren(parent: id, value: node, native: nodeNative,
                                         expected: childIndices, proof: proof, depth: depth + 1)
                previous = id; next = node["Next"]?.reference
                if position == expected.count - 1 {
                    guard id == last, node["Next"] == nil else { throw PinkhaDocumentExportError.exportFailed }
                } else {
                    guard next != nil else { throw PinkhaDocumentExportError.exportFailed }
                    dictionary = nil
                    guard CGPDFDictionaryGetDictionary(nodeNative, "Next", &dictionary) else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                }
            }
        }

        func mergingOutlineUpdates(_ extra: [Int: Data], into updates: inout [Int: Data]) throws {
            guard Set(updates.keys).isDisjoint(with: extra.keys) else { throw PinkhaDocumentExportError.exportFailed }
            for (id, value) in extra { updates[id] = value }
        }

        mutating func canonicalizeFigureAlternatives(expectedCount: Int, additionalUpdates: [Int: Data] = [:]) throws -> Data {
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
            try mergingOutlineUpdates(additionalUpdates, into: &updates)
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
            // Append only caller-proven dictionary updates. Original content
            // streams, fonts, pixels and annotation dictionaries stay untouched.
            // The Figure caller preserves the existing parent tree; the narrowly
            // witnessed legacy-table caller constructs its exact missing tree.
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
                // Every surviving reference was checked before proven unused
                // native allocation slots become ordinary free entries.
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

        mutating func complete(additionalUpdates: [Int: Data] = [:]) throws -> Data {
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
            try mergingOutlineUpdates(additionalUpdates, into: &updates)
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


        mutating func collectNativeElements(_ number: Int, dictionary: CGPDFDictionaryRef,
            into native: inout [Int: CGPDFDictionaryRef], depth: Int = 0,
            implicitModernType: Bool = false) throws {
            guard depth < 64, native[number] == nil else { throw PinkhaDocumentExportError.exportFailed }
            let value = try object(number)
            // Only the separately validated modern CoreGraphics tree may omit
            // optional /Type; the original legacy default remains explicit.
            guard value["Type"]?.name == "StructElem" || (implicitModernType && value["Type"] == nil) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            native[number] = dictionary
            guard let content = value["K"] else { return }
            if content.integer != nil { return }
            let children = content.array ?? [content]
            let ids = try children.map { child -> Int in
                guard let id = child.reference else { throw PinkhaDocumentExportError.exportFailed }
                return id
            }
            if content.array != nil {
                var array: CGPDFArrayRef?
                guard CGPDFDictionaryGetArray(dictionary, "K", &array), let array,
                      CGPDFArrayGetCount(array) == ids.count else { throw PinkhaDocumentExportError.exportFailed }
                for (index, id) in ids.enumerated() {
                    var child: CGPDFDictionaryRef?
                    guard CGPDFArrayGetDictionary(array, index, &child), let child else { throw PinkhaDocumentExportError.exportFailed }
                    try collectNativeElements(id, dictionary: child, into: &native, depth: depth + 1,
                                              implicitModernType: implicitModernType)
                }
            } else {
                var child: CGPDFDictionaryRef?
                guard ids.count == 1, CGPDFDictionaryGetDictionary(dictionary, "K", &child), let child else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                try collectNativeElements(ids[0], dictionary: child, into: &native, depth: depth + 1,
                                          implicitModernType: implicitModernType)
            }
        }

        mutating func tableElement(_ number: Int, parent: Int, role: String, page: Int) throws -> Value {
            let value = try object(number)
            guard value["Type"]?.name == "StructElem", value["S"]?.name == role,
                  value["P"]?.reference == parent,
                  Set((value.entries ?? []).map(\.key)).isSubset(of: ["Type", "S", "P", "K", "Pg"]),
                  value["Pg"] == nil || value["Pg"]?.reference == page else {
                throw PinkhaDocumentExportError.exportFailed
            }
            return value
        }

        mutating func completeTables(_ witness: TableWitness, additionalUpdates: [Int: Data] = [:]) throws -> Data {
            for number in 1..<offsets.count where offsets[number] > 0 {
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
                  offsets[parentID] == 0, offsets[identityID] == 0, structure["ParentTreeNextKey"] == nil else {
                throw PinkhaDocumentExportError.exportFailed
            }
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
            var pageIDs: [Int] = [], visitedPages = Set<Int>()
            try collectPages(pagesID, parent: nil, into: &pageIDs, visited: &visitedPages, depth: 0)
            guard let provider = CGDataProvider(data: data as CFData), let native = CGPDFDocument(provider),
                  native.numberOfPages == pageIDs.count, let nativeCatalog = native.catalog else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var nativeRoot: CGPDFDictionaryRef?, nativeDocument: CGPDFDictionaryRef?
            guard CGPDFDictionaryGetDictionary(nativeCatalog, "StructTreeRoot", &nativeRoot), let nativeRoot,
                  CGPDFDictionaryGetDictionary(nativeRoot, "K", &nativeDocument), let nativeDocument else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var nativeElements: [Int: CGPDFDictionaryRef] = [:]
            try collectNativeElements(documentID, dictionary: nativeDocument, into: &nativeElements)
            var mappings: [Int: [Int: Int]] = [:], streamSteps: [Int: [TableStreamStep]] = [:]
            var seen: Set<Int> = [documentID], retired = Set<Int>()
            var tables: [String: Int] = [:], rows: [String: [String: Int]] = [:]
            var cells: [String: [String: [Int]]] = [:], fragmentCells: [Int: [Int]] = [:]
            var newChildren: [Int: [Int]] = [documentID: []], newParents: [Int: Int] = [:]
            var cursor = 0
            for item in witness.items {
                try Task.checkCancellation()
                guard cursor < children.count, let number = children[cursor].reference,
                      seen.insert(number).inserted else { throw PinkhaDocumentExportError.exportFailed }
                cursor += 1
                switch item {
                case .row(let index):
                    let fragment = witness.fragments[index]
                    guard fragment.page <= pageIDs.count else { throw PinkhaDocumentExportError.exportFailed }
                    let page = pageIDs[fragment.page - 1]
                    let tableValue = try tableElement(number, parent: documentID, role: "Table", page: page)
                    guard let rowChildren = tableValue["K"]?.array, rowChildren.count == 1,
                          let rowID = rowChildren[0].reference, seen.insert(rowID).inserted else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    let rowValue = try tableElement(rowID, parent: number, role: "TR", page: page)
                    guard let cellChildren = rowValue["K"]?.array, cellChildren.count == fragment.cells.count else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    streamSteps[page, default: []] += [.beginEmpty(nil), .beginEmpty(nil)]
                    var cellIDs: [Int] = []
                    for child in cellChildren {
                        guard let cellID = child.reference, seen.insert(cellID).inserted else { throw PinkhaDocumentExportError.exportFailed }
                        let cell = try tableElement(cellID, parent: rowID, role: fragment.header ? "TH" : "TD", page: page)
                        guard cell["K"] == nil || cell["K"]?.integer != nil else { throw PinkhaDocumentExportError.exportFailed }
                        if let mcid = cell["K"]?.integer {
                            guard mcid >= 0, mcid < offsets.count, cell["Pg"]?.reference == page else {
                                throw PinkhaDocumentExportError.exportFailed
                            }
                        }
                        cellIDs.append(cellID)
                        streamSteps[page, default: []] += [.beginEmpty(cell["K"]?.integer), .endEmpty]
                    }
                    streamSteps[page, default: []] += [.endEmpty, .endEmpty]
                    let canonicalTable: Int
                    if let existing = tables[fragment.tableID] {
                        canonicalTable = existing; retired.insert(number)
                    } else {
                        canonicalTable = number; tables[fragment.tableID] = number
                        newChildren[documentID, default: []].append(number)
                        newChildren[number] = []; newParents[number] = documentID
                    }
                    if let existingCells = cells[fragment.tableID]?[fragment.rowID] {
                        guard existingCells.count == cellIDs.count else { throw PinkhaDocumentExportError.exportFailed }
                        retired.insert(rowID); retired.formUnion(cellIDs); fragmentCells[index] = existingCells
                    } else {
                        rows[fragment.tableID, default: [:]][fragment.rowID] = rowID
                        cells[fragment.tableID, default: [:]][fragment.rowID] = cellIDs
                        fragmentCells[index] = cellIDs
                        newChildren[canonicalTable, default: []].append(rowID)
                        newChildren[rowID] = cellIDs; newParents[rowID] = canonicalTable
                        for cellID in cellIDs { newChildren[cellID] = []; newParents[cellID] = rowID }
                    }
                case .span(let pageNumber, let actual, let fragment, let column):
                    guard pageNumber > 0, pageNumber <= pageIDs.count, let nativeElement = nativeElements[number] else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    let page = pageIDs[pageNumber - 1], element = try object(number)
                    var text: CGPDFStringRef?
                    guard element["Type"]?.name == "StructElem", element["S"]?.name == "Span",
                          element["P"]?.reference == documentID, element["Pg"]?.reference == page,
                          Set((element.entries ?? []).map(\.key)).isSubset(of: ["Type", "S", "P", "K", "Pg", "ActualText"]),
                          element["ActualText"]?.isString == true,
                          CGPDFDictionaryGetString(nativeElement, "ActualText", &text), let text,
                          sameUTF8(CGPDFStringCopyTextString(text) as String?, actual),
                          let mcid = element["K"]?.integer, mcid >= 0, mcid < offsets.count,
                          mappings[page]?[mcid] == nil else { throw PinkhaDocumentExportError.exportFailed }
                    mappings[page, default: [:]][mcid] = number
                    streamSteps[page, default: []] += [.beginLeaf(mcid, "Span"), .endLeaf]
                    if let fragment, let column {
                        guard let destinations = fragmentCells[fragment], destinations.indices.contains(column) else {
                            throw PinkhaDocumentExportError.exportFailed
                        }
                        newChildren[destinations[column], default: []].append(number)
                        newParents[number] = destinations[column]
                    } else { newChildren[documentID, default: []].append(number) }
                case .figure(let pageNumber, let alternative):
                    guard pageNumber > 0, pageNumber <= pageIDs.count, let nativeElement = nativeElements[number] else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    let page = pageIDs[pageNumber - 1], element = try object(number)
                    var text: CGPDFStringRef?
                    guard element["Type"]?.name == "StructElem", element["S"]?.name == "Figure",
                          element["P"]?.reference == documentID, element["Pg"]?.reference == page,
                          Set((element.entries ?? []).map(\.key)).isSubset(of: ["Type", "S", "P", "K", "Pg", "Alt"]),
                          element["Alt"]?.isString == true,
                          CGPDFDictionaryGetString(nativeElement, "Alt", &text), let text,
                          sameUTF8(CGPDFStringCopyTextString(text) as String?, alternative),
                          let mcid = element["K"]?.integer, mcid >= 0, mcid < offsets.count,
                          mappings[page]?[mcid] == nil else { throw PinkhaDocumentExportError.exportFailed }
                    mappings[page, default: [:]][mcid] = number
                    streamSteps[page, default: []] += [.beginLeaf(mcid, "Figure"), .endLeaf]
                    newChildren[documentID, default: []].append(number)
                }
            }
            guard cursor == children.count, seen == Set(nativeElements.keys),
                  seen == Set(cache.filter { $0.value["Type"]?.name == "StructElem" }.keys) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            // Every raw native parent pointer must agree with its native tree.
            for (id, dictionary) in nativeElements {
                let expectedID = (try object(id))["P"]?.reference
                let expected = expectedID == structureID ? nativeRoot : expectedID.flatMap { nativeElements[$0] }
                var parent: CGPDFDictionaryRef?
                guard let expected, CGPDFDictionaryGetDictionary(dictionary, "P", &parent), parent == expected else {
                    throw PinkhaDocumentExportError.exportFailed
                }
            }
            var updates: [Int: Data] = [:]
            for (id, content) in newChildren {
                let value = try object(id)
                let parent = newParents[id].map { ["/P \($0) 0 R"] } ?? []
                updates[id] = try editedDictionary(value, removing: parent.isEmpty ? ["K"] : ["K", "P"],
                    adding: (content.isEmpty ? [] : ["/K [" + content.map { "\($0) 0 R" }.joined(separator: " ") + "]"]) + parent)
            }
            for (id, parent) in newParents where newChildren[id] == nil {
                updates[id] = try editedDictionary(try object(id), removing: ["P"], adding: ["/P \(parent) 0 R"])
            }
            var parentTree = Data("<< /Nums [".utf8)
            for (key, pageID) in pageIDs.enumerated() {
                try Task.checkCancellation()
                guard let page = native.page(at: key + 1) else { throw PinkhaDocumentExportError.exportFailed }
                let map = mappings[pageID] ?? [:]
                let scanned = try tableContentIDs(page, maximumID: offsets.count, steps: streamSteps[pageID] ?? [])
                guard Set(map.keys).isDisjoint(with: scanned.empty),
                      scanned.all == Set(map.keys).union(scanned.empty) else { throw PinkhaDocumentExportError.exportFailed }
                let value = try object(pageID)
                guard value["StructParents"] == nil, value["StructParent"] == nil else { throw PinkhaDocumentExportError.exportFailed }
                updates[pageID] = try editedDictionary(value, adding: ["/StructParents \(key)"])
                parentTree.append(contentsOf: " \(key) [".utf8)
                // Explicit null slots cover only the scanner-proven empty
                // original container MCIDs; every real leaf stays mapped once.
                if let maximum = scanned.all.max() {
                    for identifier in 0...maximum {
                        if identifier % 256 == 0 { try Task.checkCancellation() }
                        parentTree.append(contentsOf: (map[identifier].map { " \($0) 0 R" } ?? " null").utf8)
                        guard parentTree.count <= data.count else { throw PinkhaDocumentExportError.exportFailed }
                    }
                }
                parentTree.append(contentsOf: " ]".utf8)
            }
            parentTree.append(contentsOf: " ] >>".utf8); updates[parentID] = parentTree
            updates[structureID] = try editedDictionary(structure, removing: ["IDTree"],
                adding: ["/ParentTreeNextKey \(pageIDs.count)"])
            try mergingOutlineUpdates(additionalUpdates, into: &updates)
            var freed = Set((1..<offsets.count).filter { offsets[$0] == 0 && $0 != parentID })
            freed.formUnion(retired)
            guard freed.contains(identityID), freed.isDisjoint(with: updates.keys) else { throw PinkhaDocumentExportError.exportFailed }
            // Continuation scaffold objects have no ink and are now redundant.
            // Retire their xref entries only after proving no surviving object
            // references them. This also rejects orphan or aliased structures.
            for number in 1..<offsets.count where !freed.contains(number) {
                let value: Value
                if let update = updates[number] {
                    var syntax = Syntax(bytes: Array(update), cursor: 0, end: update.count)
                    value = try syntax.value(); syntax.skip()
                    guard syntax.cursor == update.count else { throw PinkhaDocumentExportError.exportFailed }
                } else {
                    guard offsets[number] > 0 else { throw PinkhaDocumentExportError.exportFailed }
                    value = try object(number)
                }
                var references = Set<Int>(); value.references(into: &references)
                guard references.allSatisfy({ $0 < offsets.count && !freed.contains($0) &&
                    (offsets[$0] > 0 || updates[$0] != nil) }) else { throw PinkhaDocumentExportError.exportFailed }
            }
            var trailerReferences = Set<Int>(); trailer.references(into: &trailerReferences)
            guard trailerReferences.isDisjoint(with: freed) else { throw PinkhaDocumentExportError.exportFailed }
            let result = try appendingFigureUpdates(updates, freed: freed.sorted())
            guard result.starts(with: data) else { throw PinkhaDocumentExportError.exportFailed }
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
