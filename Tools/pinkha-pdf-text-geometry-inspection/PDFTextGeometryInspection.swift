import Foundation
import AppKit
import PDFKit
import CryptoKit

enum InspectionError: Error { case invalid(String) }

func hex(_ bytes: [UInt8]) -> String { bytes.map { String(format: "%02x", $0) }.joined() }
func digest(_ data: Data) -> String { hex(Array(SHA256.hash(data: data))) }
func number(_ value: CGFloat) -> Any {
    if value.isFinite { return Double(value) }
    if value.isNaN { return "NaN" }
    return value > 0 ? "+Infinity" : "-Infinity"
}
func rect(_ r: CGRect) -> [String: Any] {
    ["x": number(r.origin.x), "y": number(r.origin.y),
     "width": number(r.size.width), "height": number(r.size.height),
     "isNull": r.isNull, "isInfinite": r.isInfinite, "isEmpty": r.isEmpty]
}
func textRecord(_ value: String?) -> Any {
    guard let value else { return NSNull() }
    let ns = value as NSString
    var scalarOffset = 0
    let scalars: [[String: Any]] = value.unicodeScalars.enumerated().map { index, scalar in
        let count = scalar.value > 0xffff ? 2 : 1
        defer { scalarOffset += count }
        return ["scalarIndex": index, "value": scalar.value,
                "utf16Offset": scalarOffset, "utf16Length": count]
    }
    var clusterOffset = 0
    let clusters: [[String: Any]] = value.map { character in
        let fragment = String(character)
        let count = (fragment as NSString).length
        defer { clusterOffset += count }
        return ["utf16Offset": clusterOffset, "utf16Length": count,
                "scalarValues": fragment.unicodeScalars.map(\.value),
                "utf8Hex": hex(Array(fragment.utf8))]
    }
    return ["value": value, "utf8Hex": hex(Array(value.utf8)),
            "utf16Units": (0..<ns.length).map { Int(ns.character(at: $0)) },
            "utf16Length": ns.length, "scalarCount": value.unicodeScalars.count,
            "graphemeCount": value.count, "scalars": scalars, "clusters": clusters]
}
func selectionRecord(_ selection: PDFSelection?, page: PDFPage) -> Any {
    guard let selection else { return NSNull() }
    return ["text": textRecord(selection.string), "bounds": rect(selection.bounds(for: page)),
            "numberOfTextRangesOnPage": selection.numberOfTextRanges(on: page),
            "ranges": (0..<selection.numberOfTextRanges(on: page)).map {
                let range = selection.range(at: $0, on: page)
                return ["location": range.location, "length": range.length]
            }]
}
func matches(_ value: NSString, needle: String, literal: Bool) -> [NSRange] {
    var result: [NSRange] = []
    var start = 0
    while start < value.length {
        let range = value.range(of: needle, options: literal ? [.literal] : [],
                                range: NSRange(location: start, length: value.length - start))
        if range.location == NSNotFound { break }
        guard range.length > 0 else { break }
        result.append(range)
        start = NSMaxRange(range)
    }
    return result
}
func attributeRecord(_ attributes: [NSAttributedString.Key: Any]) -> [String: Any] {
    var result: [String: Any] = [:]
    for (key, value) in attributes {
        var item: [String: Any] = ["type": String(reflecting: type(of: value)),
                                  "description": String(describing: value)]
        if let font = value as? NSFont {
            item["fontName"] = font.fontName
            item["pointSize"] = Double(font.pointSize)
            item["ascender"] = Double(font.ascender)
            item["descender"] = Double(font.descender)
        }
        result[key.rawValue] = item
    }
    return result
}

guard CommandLine.arguments.count == 3 else { throw InspectionError.invalid("config and output required") }
let configURL = URL(fileURLWithPath: CommandLine.arguments[1])
let outputURL = URL(fileURLWithPath: CommandLine.arguments[2])
guard !FileManager.default.fileExists(atPath: outputURL.path),
      let config = try JSONSerialization.jsonObject(with: Data(contentsOf: configURL)) as? [String: Any],
      let inputs = config["inputs"] as? [[String: Any]], inputs.count == 4
else { throw InspectionError.invalid("new output and exactly four original inputs required") }
let sourceWord = "בְּרָכָה"
var documents: [[String: Any]] = []
for input in inputs {
    guard let path = input["path"] as? String, let expected = input["sha256"] as? String,
          let name = input["name"] as? String else { throw InspectionError.invalid("input") }
    let data = try Data(contentsOf: URL(fileURLWithPath: path))
    guard digest(data) == expected else { throw InspectionError.invalid("input digest \(name)") }
    guard let document = PDFDocument(data: data), !document.isLocked,
          document.pageCount > 0, document.pageCount <= 3 else {
        throw InspectionError.invalid("original PDF count/locked \(name)")
    }
    var pages: [[String: Any]] = []
    for pageNumber in 0..<document.pageCount {
        guard let page = document.page(at: pageNumber) else { throw InspectionError.invalid("page") }
        let value = page.string
        let ns = (value ?? "") as NSString
        let count = page.numberOfCharacters
        guard count >= 0, count <= 30_000, ns.length <= 30_000 else {
            throw InspectionError.invalid("finite character limit")
        }
        var characters: [[String: Any]] = []
        // These are native PDFKit character indices. Equality to NSString
        // UTF16 offsets is observed, never assumed by the inspection.
        for index in 0..<count {
            let box = page.characterBounds(at: index)
            var item: [String: Any] = ["nativeCharacterIndex": index, "bounds": rect(box)]
            if index < ns.length { item["stringUTF16UnitAtSameNumericOffset"] = Int(ns.character(at: index)) }
            if !box.isNull && !box.isInfinite && box.midX.isFinite && box.midY.isFinite {
                let center = CGPoint(x: box.midX, y: box.midY)
                item["center"] = [number(center.x), number(center.y)]
                item["nativeCharacterIndexAtCenter"] = page.characterIndex(at: center)
            } else { item["centerInspection"] = "NONFINITE_NATIVE_BOUNDS_PRESERVED" }
            characters.append(item)
        }
        var attributedRuns: [[String: Any]] = []
        let attributed = page.attributedString
        if let attributed, attributed.length > 30_000 {
            throw InspectionError.invalid("finite attributed-character limit")
        }
        let textEquality: Any
        if let value, let attributedValue = attributed?.string {
            textEquality = Array(value.utf8) == Array(attributedValue.utf8)
        } else {
            textEquality = NSNull()
        }
        attributed?.enumerateAttributes(in: NSRange(location: 0, length: attributed?.length ?? 0)) { attributes, range, _ in
            attributedRuns.append(["range": ["location": range.location, "length": range.length],
                                   "text": textRecord(attributed?.attributedSubstring(from: range).string),
                                   "attributes": attributeRecord(attributes)])
        }
        var words: [[String: Any]] = []
        let found = matches(ns, needle: sourceWord, literal: false)
        guard found.count <= 200 else { throw InspectionError.invalid("pointed word cap") }
        for (ordinal, range) in found.enumerated() {
            // The installed PDFPage.h explicitly documents range clamping
            // and nil for an empty result. Preserve this genuine API response
            // even if the NSString range exceeds numberOfCharacters.
            let selected = page.selection(for: range)
            let selectionBox = selected?.bounds(for: page)
            var units: [[String: Any]] = []
            for index in range.location..<NSMaxRange(range) {
                var unit: [String: Any] = [
                    "stringUTF16Offset": index, "wordRelativeUTF16Offset": index - range.location,
                    "stringUTF16Unit": Int(ns.character(at: index)),
                    "requestedSelectionRange": ["location": index, "length": 1],
                    "requestedRangeWithinReportedNativeCharacterCount": index < count,
                    "singleUnitRangeSelection": selectionRecord(page.selection(for: NSRange(location: index, length: 1)), page: page)
                ]
                if index < count {
                    let box = page.characterBounds(at: index)
                    unit["sameNumericNativeCharacterBounds"] = rect(box)
                    if let selectionBox {
                        unit["sameNumericBoundsRelativeToWordSelection"] = rect(box.offsetBy(dx: -selectionBox.minX, dy: -selectionBox.minY))
                    }
                    if !box.isNull && !box.isInfinite && box.midX.isFinite && box.midY.isFinite {
                        unit["nativeCharacterIndexAtBoundsCenter"] = page.characterIndex(at: CGPoint(x: box.midX, y: box.midY))
                        unit["boundsRectangleSelection"] = selectionRecord(page.selection(for: box), page: page)
                    }
                } else { unit["nativeIndexDomain"] = "OUTSIDE_NUMBER_OF_CHARACTERS" }
                units.append(unit)
            }
            words.append(["ordinalOnPage": ordinal,
                          "canonicalSearchRange": ["location": range.location, "length": range.length],
                          "requestedSelectionRange": ["location": range.location, "length": range.length],
                          "requestedRangeWithinReportedNativeCharacterCount": NSMaxRange(range) <= count,
                          "exactSubstring": textRecord(ns.substring(with: range)),
                          "wordRangeSelection": selectionRecord(selected, page: page),
                          "units": units])
        }
        pages.append([
            "pageIndex": pageNumber, "mediaBox": rect(page.bounds(for: .mediaBox)),
            "cropBox": rect(page.bounds(for: .cropBox)), "rotation": page.rotation,
            "numberOfCharacters": count, "string": textRecord(value),
            "attributedString": textRecord(attributed?.string),
            "stringAvailable": value != nil, "attributedStringAvailable": attributed != nil,
            "stringAndAttributedStringUTF8Equal": textEquality,
            "attributedRuns": attributedRuns, "characters": characters,
            "canonicalSearchMatches": found.count,
            "literalSearchMatches": matches(ns, needle: sourceWord, literal: true).map { ["location": $0.location, "length": $0.length] },
            "pointedWords": words
        ])
    }
    // PDFDocument is read-only: no write(), dataRepresentation(), drawing,
    // text substitution, renderer mutation or source normalization is used.
    guard digest(try Data(contentsOf: URL(fileURLWithPath: path))) == expected else {
        throw InspectionError.invalid("input changed \(name)")
    }
    documents.append(["name": name, "path": path, "sha256": expected,
                      "bytes": data.count, "pageCount": document.pageCount, "pages": pages])
}
let output: [String: Any] = [
    "schema": "pinkha-original-pdfkit-index-inspection-v1",
    "sourceWord": textRecord(sourceWord),
    "observationsOnly": true, "originalPDFBytesUnchanged": true,
    "indexDomainEqualityAssumed": false, "unicodeNormalizationApplied": false,
    "productAcceptance": "NOT_ASSERTED", "documents": documents
]
let encoded = try JSONSerialization.data(withJSONObject: output, options: [.sortedKeys])
try encoded.write(to: outputURL, options: [.withoutOverwriting])
print(String(data: try JSONSerialization.data(withJSONObject: [
    "schema": "pinkha-original-pdfkit-index-inspection-summary-v1",
    "documents": documents.map { document in [
        "name": document["name"]!, "pageCount": document["pageCount"]!,
        "pages": (document["pages"] as! [[String: Any]]).map { page in [
            "pageIndex": page["pageIndex"]!, "numberOfCharacters": page["numberOfCharacters"]!,
            "canonicalSearchMatches": page["canonicalSearchMatches"]!,
            "literalSearchMatchCount": (page["literalSearchMatches"] as! [[String: Int]]).count
        ] }
    ] },
    "outputBytes": encoded.count, "outputSHA256": digest(encoded),
    "originalPDFBytesUnchanged": true, "productAcceptance": "NOT_ASSERTED"
], options: [.sortedKeys]), encoding: .utf8)!)
