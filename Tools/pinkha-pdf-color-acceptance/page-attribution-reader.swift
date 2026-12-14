import Foundation
import AppKit
import PDFKit
import CryptoKit

func sha(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
func rect(_ r: CGRect) -> [String: Any] {
    ["x": r.origin.x.isFinite ? r.origin.x as Any : NSNull(),
     "y": r.origin.y.isFinite ? r.origin.y as Any : NSNull(),
     "width": r.width.isFinite ? r.width as Any : NSNull(),
     "height": r.height.isFinite ? r.height as Any : NSNull(),
     "isNull": r.isNull, "isEmpty": r.isEmpty]
}
func color(_ value: Any?) -> Any {
    guard let c = (value as? NSColor)?.usingColorSpace(.sRGB) else { return NSNull() }
    return [c.redComponent, c.greenComponent, c.blueComponent, c.alphaComponent].map(Double.init)
}
func font(_ value: Any?) -> Any {
    guard let f = value as? NSFont else { return NSNull() }
    return ["name": f.fontName, "size": Double(f.pointSize)] as [String: Any]
}
func attributed(_ a: NSAttributedString?) -> Any {
    guard let a else { return NSNull() }
    var runs: [[String: Any]] = []
    if a.length > 0 {
        a.enumerateAttributes(in: NSRange(location: 0, length: a.length)) { attrs, range, _ in
            runs.append(["location": range.location, "length": range.length,
                         "text": (a.string as NSString).substring(with: range),
                         "utf16": Array(a.attributedSubstring(from: range).string.utf16),
                         "rgba": color(attrs[.foregroundColor]),
                         "font": font(attrs[.font]),
                         "attributeKeys": attrs.keys.map(\.rawValue).sorted()])
        }
    }
    var units: [[String: Any]] = []
    let utf16 = Array(a.string.utf16)
    for i in 0..<a.length {
        units.append(["index": i, "utf16": utf16[i],
                      "rgba": color(a.attribute(.foregroundColor, at: i, effectiveRange: nil)),
                      "font": font(a.attribute(.font, at: i, effectiveRange: nil))])
    }
    return ["string": a.string, "utf16": utf16, "length": a.length, "runs": runs, "units": units]
}
func selection(_ s: PDFSelection, in page: PDFPage, label: String) -> [String: Any] {
    var ranges: [[String: Any]] = []
    let pageText = page.string ?? ""
    let textLength = (pageText as NSString).length
    let pageAttributed = page.attributedString
    for i in 0..<s.numberOfTextRanges(on: page) {
        let range = s.range(at: i, on: page)
        var row: [String: Any] = ["location": range.location, "length": range.length]
        if range.location != NSNotFound && range.location <= textLength && range.length <= textLength - range.location {
            row["pageStringAtRange"] = (pageText as NSString).substring(with: range)
        }
        if let a = pageAttributed, range.location != NSNotFound && range.location <= a.length && range.length <= a.length - range.location {
            row["pageAttributedAtRange"] = attributed(a.attributedSubstring(from: range))
        }
        ranges.append(row)
    }
    return ["label": label, "string": s.string as Any? ?? NSNull(),
            "attributed": attributed(s.attributedString), "bounds": rect(s.bounds(for: page)),
            "rangeCount": s.numberOfTextRanges(on: page), "pageRanges": ranges]
}
let url = URL(fileURLWithPath: CommandLine.arguments[1])
let data = try Data(contentsOf: url)
guard let document = PDFDocument(data: data) else { fatalError("PDF document rejected") }
var pages: [[String: Any]] = []
let tokens = ["FIRSTFRAGMENT", "English", "CELLLINK", "תּוֹרָה", "NOTEONE", "NOTETWO", "TARGET", "TRAIL"]
for i in 0..<document.pageCount {
    guard let page = document.page(at: i) else { fatalError("Missing page") }
    var bounds: [[String: Any]] = []
    for j in 0..<page.numberOfCharacters {
        bounds.append(["index": j, "bounds": rect(page.characterBounds(at: j))])
    }
    var selections: [[String: Any]] = []
    for token in tokens {
        for (match, found) in document.findString(token, withOptions: []).enumerated() where found.pages.contains(where: { $0 === page }) {
            selections.append(selection(found, in: page, label: "token:\(token):\(match)"))
        }
    }
    var annotations: [[String: Any]] = []
    for (index, annotation) in page.annotations.enumerated() {
        var row: [String: Any] = ["index": index, "bounds": rect(annotation.bounds),
                                 "type": annotation.type as Any? ?? NSNull(),
                                 "url": annotation.url?.absoluteString as Any? ?? NSNull()]
        if let d = annotation.destination {
            row["destinationPoint"] = ["x": Double(d.point.x), "y": Double(d.point.y)]
            row["destinationPageIndex"] = d.page.map { document.index(for: $0) } as Any? ?? NSNull()
        }
        if let s = page.selection(for: annotation.bounds) {
            row["selection"] = selection(s, in: page, label: "annotation:\(index)")
        }
        annotations.append(row)
    }
    pages.append(["index": i, "string": page.string as Any? ?? NSNull(),
                  "stringUTF16": Array((page.string ?? "").utf16),
                  "numberOfCharacters": page.numberOfCharacters,
                  "attributed": attributed(page.attributedString),
                  "characterBounds": bounds, "selections": selections, "annotations": annotations])
}
let result: [String: Any] = [
    "kind": "read-only-original-pdf-page-versus-selection-attribution",
    "pdfSHA256": sha(data), "pdfBytes": data.count,
    "os": ProcessInfo.processInfo.operatingSystemVersionString,
    "pages": pages]
try JSONSerialization.data(withJSONObject: result, options: [.prettyPrinted, .sortedKeys])
    .write(to: URL(fileURLWithPath: CommandLine.arguments[2]), options: .atomic)
print("PDF_READER_COMPLETED pages=\(pages.count) sha256=\(sha(data))")
