import Foundation
import PDFKit
import CryptoKit

enum ReaderError: Error { case invalid(String) }

func hex(_ bytes: [UInt8]) -> String {
    bytes.map { String(format: "%02x", $0) }.joined()
}
func digest(_ data: Data) -> String { hex(Array(SHA256.hash(data: data))) }

func rawText(_ value: String?) -> Any {
    guard let value else { return NSNull() }
    let ns = value as NSString
    guard ns.length <= 256 else {
        return ["rejected": "native text exceeds explicit 256 UTF16 limit",
                "utf16Length": ns.length]
    }
    var offset = 0
    let scalars: [[String: Any]] = value.unicodeScalars.enumerated().map { index, scalar in
        let length = scalar.value > 0xffff ? 2 : 1
        defer { offset += length }
        return ["scalarIndex": index, "value": scalar.value,
                "utf16Offset": offset, "utf16Length": length]
    }
    var clusterOffset = 0
    let clusters: [[String: Any]] = value.map { character in
        let text = String(character)
        let length = (text as NSString).length
        defer { clusterOffset += length }
        return ["utf16Offset": clusterOffset, "utf16Length": length,
                "scalarValues": text.unicodeScalars.map(\.value),
                "utf8Hex": hex(Array(text.utf8))]
    }
    return ["value": value, "utf8Hex": hex(Array(value.utf8)),
            "utf16Length": ns.length, "utf16Units": Array(value.utf16),
            "scalarValues": value.unicodeScalars.map(\.value),
            "scalars": scalars, "clusters": clusters]
}
func number(_ v: CGFloat) -> Any {
    v.isFinite ? Double(v) as Any : String(describing: v)
}
func rectangle(_ r: CGRect) -> [String: Any] {
    ["x": number(r.minX), "y": number(r.minY),
     "width": number(r.width), "height": number(r.height),
     "isNull": r.isNull, "isInfinite": r.isInfinite, "isEmpty": r.isEmpty]
}
func bytesEqual(_ a: String?, _ b: String?) -> Any {
    guard let a, let b else { return NSNull() }
    return Array(a.utf8) == Array(b.utf8)
}
func literalRanges(_ needle: String, in text: String) -> [[String: Int]] {
    let ns = text as NSString
    var start = 0
    var result: [[String: Int]] = []
    while start < ns.length {
        let range = ns.range(of: needle, options: .literal,
                             range: NSRange(location: start, length: ns.length - start))
        guard range.location != NSNotFound else { break }
        result.append(["location": range.location, "length": range.length])
        start = NSMaxRange(range)
    }
    return result
}
func selection(_ value: PDFSelection?, on page: PDFPage) -> Any {
    guard let value else { return NSNull() }
    return ["string": rawText(value.string), "bounds": rectangle(value.bounds(for: page)),
            "ranges": (0..<value.numberOfTextRanges(on: page)).map { index in
                let range = value.range(at: index, on: page)
                return ["location": range.location, "length": range.length]
            }]
}

let expectedSource = "BEFORE e\u{301} AFTER"
let nfdCluster = "e\u{301}"
// An independently named comparison target, never a normalized replacement.
let nfcComparison = "\u{e9}"
let fixedInputs: [String: (Int, String)] = [
    "before": (8087, "4bdf2cc0a6bd6c57437d658da0d5ad56406309b579fe161cbeb7ff2999ae1a06"),
    "after": (8611, "637bcbefb002c4110d68f919ab3e2ab6e6fe1f01eb2cd9cd47d80d5ca1516d7f")
]
guard CommandLine.arguments.count == 3 else { throw ReaderError.invalid("config/output arguments") }
let configData = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
guard let config = try JSONSerialization.jsonObject(with: configData) as? [String: Any],
      let inputs = config["inputs"] as? [[String: Any]],
      inputs.count == 2, Set(inputs.compactMap { $0["name"] as? String }) == Set(fixedInputs.keys)
else { throw ReaderError.invalid("exact original before/after inputs") }

var records: [[String: Any]] = []
var pageStrings: [String: String] = [:]
var documentStrings: [String: String] = [:]
for input in inputs {
    guard let name = input["name"] as? String, let fixed = fixedInputs[name],
          let path = input["path"] as? String,
          input["sha256"] as? String == fixed.1
    else { throw ReaderError.invalid("original input identity") }
    let url = URL(fileURLWithPath: path)
    let original = try Data(contentsOf: url)
    guard original.count == fixed.0, digest(original) == fixed.1,
          let document = PDFDocument(data: original), !document.isEncrypted,
          document.pageCount == 1, let page = document.page(at: 0)
    else { throw ReaderError.invalid("original one-page native PDF") }
    let documentString = document.string
    let pageString = page.string
    let attributed = page.attributedString?.string
    for value in [documentString, pageString, attributed].compactMap({ $0 }) {
        guard (value as NSString).length <= 256 else {
            throw ReaderError.invalid("native text exceeds explicit 256 UTF16 limit")
        }
    }
    guard page.numberOfCharacters <= 256, page.numberOfCharacters >= 0 else {
        throw ReaderError.invalid("native character count")
    }
    var unitSelections: [[String: Any]] = []
    if let pageString {
        let ns = pageString as NSString
        pageStrings[name] = pageString
        for index in 0..<ns.length {
            let range = NSRange(location: index, length: 1)
            unitSelections.append([
                "logicalUTF16Offset": index,
                "requestedRange": ["location": index, "length": 1],
                "nativeCharacterCount": page.numberOfCharacters,
                "withinNativeCharacterCount": NSMaxRange(range) <= page.numberOfCharacters,
                "selection": selection(page.selection(for: range), on: page)
            ])
        }
    }
    if let documentString { documentStrings[name] = documentString }
    var fullSelection: PDFSelection?
    if let pageString {
        fullSelection = page.selection(for: NSRange(location: 0, length: (pageString as NSString).length))
    }
    let perPage: [String: Any] = [
        "documentString": rawText(documentString),
        "pageString": rawText(pageString),
        "attributedString": rawText(attributed),
        "fullLogicalSelection": selection(fullSelection, on: page),
        "documentStringExactSourceUTF8": bytesEqual(documentString, expectedSource),
        "pageStringExactSourceUTF8": bytesEqual(pageString, expectedSource),
        "fullSelectionExactSourceUTF8": bytesEqual(fullSelection?.string, expectedSource),
        "pageAndAttributedUTF8Equal": bytesEqual(pageString, attributed),
        "sourceLiteralRanges": pageString.map { literalRanges(expectedSource, in: $0) } ?? [],
        "NFDClusterLiteralRanges": pageString.map { literalRanges(nfdCluster, in: $0) } ?? [],
        "NFCComparisonLiteralRanges": pageString.map { literalRanges(nfcComparison, in: $0) } ?? [],
        "numberOfCharacters": page.numberOfCharacters,
        "unitSelections": unitSelections
    ]
    let reread = try Data(contentsOf: url)
    guard reread == original else { throw ReaderError.invalid("original PDF bytes changed") }
    records.append(["name": name, "path": path, "bytes": original.count, "sha256": fixed.1,
                    "pageCount": document.pageCount, "page": perPage,
                    "originalBytesUnchanged": true])
}
let output: [String: Any] = [
    "schema": "pinkha-native-replacement-reader-v1",
    "expectedSource": rawText(expectedSource),
    "expectedCluster": rawText(nfdCluster),
    "NFCComparisonTarget": rawText(nfcComparison),
    "inputs": records,
    "beforeAfterDocumentStringUTF8Equal": bytesEqual(documentStrings["before"], documentStrings["after"]),
    "beforeAfterPageStringUTF8Equal": bytesEqual(pageStrings["before"], pageStrings["after"]),
    "originalPDFBytesUnchanged": true,
    "PDFGeneration": false, "strictTestReplay": false,
    "normalizationPerformed": false, "productAcceptance": "NOT_ASSERTED"
]
let bytes = try JSONSerialization.data(withJSONObject: output, options: [.sortedKeys, .prettyPrinted])
try bytes.write(to: URL(fileURLWithPath: CommandLine.arguments[2]), options: .atomic)
let summary: [String: Any] = [
    "schema": "pinkha-native-replacement-reader-summary-v1",
    "outputSHA256": digest(bytes), "outputBytes": bytes.count, "originalPDFBytesUnchanged": true,
    "inputCount": records.count, "PDFGeneration": false, "productAcceptance": "NOT_ASSERTED"
]
print(String(decoding: try JSONSerialization.data(withJSONObject: summary, options: .sortedKeys), as: UTF8.self))
