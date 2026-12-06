import Foundation
import AppKit
import CoreGraphics
import CoreText
import PDFKit

// Finite native API diagnostic. No project renderer or imported PDF is modified.
let output = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
let data = NSMutableData()
let consumer = CGDataConsumer(data: data)!
var media = CGRect(x: 0, y: 0, width: 595.28, height: 841.89)
let context = CGContext(consumer: consumer, mediaBox: &media, nil)!
let destinationName = "pinkha-outline-native-point"
let heading = "Original heading"
let font = CTFontCreateWithName("Helvetica" as CFString, 20, nil)
func draw(_ text: String, at origin: CGPoint) -> CTLine {
    let value = NSAttributedString(string: text, attributes: [
        NSAttributedString.Key(kCTFontAttributeName as String): font,
        NSAttributedString.Key(kCTForegroundColorAttributeName as String): CGColor(gray: 0, alpha: 1)
    ])
    let line = CTLineCreateWithAttributedString(value)
    context.textMatrix = .identity
    context.textPosition = origin
    CTLineDraw(line, context)
    return line
}
context.beginPDFPage(nil)
_ = draw("Original internal link", at: CGPoint(x: 54, y: 700))
context.setDestination(destinationName as CFString, for: CGRect(x: 54, y: 696, width: 220, height: 30))
context.endPDFPage()
context.beginPDFPage(nil)
let origin = CGPoint(x: 54, y: 700)
let line = draw(heading, at: origin)
var ascent: CGFloat = 0
var descent: CGFloat = 0
let width = CTLineGetTypographicBounds(line, &ascent, &descent, nil)
let target = CGPoint(x: origin.x, y: origin.y + ascent)
context.addDestination(destinationName as CFString, at: target)
context.endPDFPage()
let fragmentURL = URL(string: "#" + destinationName)!
CGPDFContextSetOutline(context, [
    kCGPDFOutlineChildren: [[
        kCGPDFOutlineTitle: heading,
        kCGPDFOutlineDestination: fragmentURL as CFURL
    ]]
] as CFDictionary)
context.closePDF()
let bytes = data as Data
try bytes.write(to: output.appendingPathComponent("native-fragment-url-outline.pdf"))
let document = PDFDocument(data: bytes)!
let item = document.outlineRoot?.child(at: 0)
let link = document.page(at: 0)!.annotations.first!
let linkDestination = (link.action as? PDFActionGoTo)?.destination ?? link.destination
let view = PDFView(frame: CGRect(x: 0, y: 0, width: 700, height: 900))
view.displayMode = .singlePage
view.document = document
view.autoScales = true
func describe(_ destination: PDFDestination?) -> [String: Any] {
    guard let destination, let page = destination.page else { return ["exists": false] }
    view.go(to: destination)
    view.layoutSubtreeIfNeeded()
    let selected = page.selectionForLine(at: CGPoint(x: destination.point.x + 1, y: destination.point.y - 3))?.string ?? ""
    return ["exists": true, "page": document.index(for: page), "x": destination.point.x,
            "y": destination.point.y, "zoom": destination.zoom, "selected": selected,
            "PDFViewPageMatches": view.currentPage === page]
}
let result: [String: Any] = [
    "source": heading, "destinationName": destinationName,
    "CFURL": fragmentURL.absoluteString, "pages": document.pageCount,
    "shapedTarget": ["x": target.x, "y": target.y, "width": width],
    "outlineLabel": item?.label ?? "",
    "outlineAction": item?.action.map { String(describing: type(of: $0)) } ?? "nil",
    "outlineURL": (item?.action as? PDFActionURL)?.url?.absoluteString ?? "",
    "outlineDestination": describe(item?.destination),
    "originalNativeInternalLink": describe(linkDestination)
]
let json = try JSONSerialization.data(withJSONObject: result, options: [.prettyPrinted, .sortedKeys])
try json.write(to: output.appendingPathComponent("result.json"))
print(String(decoding: json, as: UTF8.self))
