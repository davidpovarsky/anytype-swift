import Foundation
import PDFKit
import CoreGraphics

enum ProbeError: Error { case invalid(String) }
func require<T>(_ value: T?, _ name: String) throws -> T {
    guard let value else { throw ProbeError.invalid(name) }; return value
}
let arguments = CommandLine.arguments
guard arguments.count == 4 else { throw ProbeError.invalid("precision JSON, R6 artifact directory, output JSON required") }
let precisionURL = URL(fileURLWithPath: arguments[1])
let artifacts = URL(fileURLWithPath: arguments[2])
let output = URL(fileURLWithPath: arguments[3])
guard !FileManager.default.fileExists(atPath: output.path) else { throw ProbeError.invalid("output exists") }
let observed = try require(JSONSerialization.jsonObject(with: Data(contentsOf: precisionURL)) as? [[String: Any]], "precision")
var records: [[String: Any]] = []
for original in observed {
    let name = try require(original["case"] as? String, "case")
    let legacy = try require(original["legacy"] as? Bool, "legacy")
    let headings = try require(original["headings"] as? [[String: Any]], "headings")
    let file: String
    switch name {
    case "original": file = "heading-outline-\(legacy ? "legacy" : "modern").pdf"
    case "witness": file = "outline-proof-\(legacy)-completed.pdf"
    case "interaction": file = "outline-interaction-\(legacy)-completed.pdf"
    default: throw ProbeError.invalid("unknown case")
    }
    let document = try require(PDFDocument(url: artifacts.appendingPathComponent(file)), "PDF")
    let root = try require(document.outlineRoot, "outline")
    var items: [PDFOutline] = []
    func walk(_ parent: PDFOutline, depth: Int) throws {
        guard depth < 32, items.count < 64 else { throw ProbeError.invalid("outline bounds") }
        for index in 0..<parent.numberOfChildren {
            let child = try require(parent.child(at: index), "child")
            items.append(child); try walk(child, depth: depth + 1)
        }
    }
    try walk(root, depth: 0)
    guard items.count == headings.count else { throw ProbeError.invalid("heading count") }
    for (item, witness) in zip(items, headings) {
        let destination = try require(item.destination, "destination")
        let page = try require(destination.page, "page")
        let title = item.label ?? ""
        let titleBytes = try require(Data(base64Encoded: require(witness["titleUTF8"] as? String, "title bytes")), "title64")
        guard title.utf8.elementsEqual(titleBytes) else { throw ProbeError.invalid("title identity") }
        let number = try require(witness["page"] as? Int, "page number")
        guard document.index(for: page) + 1 == number else { throw ProbeError.invalid("page identity") }
        let originalPoint = try require(witness["point"] as? [Double], "caller point")
        guard originalPoint.count == 2,
              abs(destination.point.x - originalPoint[0]) <= 0.0001,
              abs(destination.point.y - originalPoint[1]) <= 0.0001 else {
            throw ProbeError.invalid("original native point binding")
        }
        let edges = try require(witness["boundsEdges"] as? [Double], "bounds")
        guard edges.count == 4 else { throw ProbeError.invalid("edge count") }
        let originalBounds = CGRect(x: edges[0], y: edges[1], width: edges[2] - edges[0], height: edges[3] - edges[1])
        let testPoint = CGPoint(x: destination.point.x + 1, y: destination.point.y - 3)
        let selected = page.selectionForLine(at: testPoint)
        let text = (page.string ?? "") as NSString
        var characters: [[String: Any]] = [], lines: [[String: Any]] = []
        var knownLines = Set<String>()
        for index in 0..<page.numberOfCharacters {
            let box = page.characterBounds(at: index)
            guard box.minX.isFinite, box.minY.isFinite, box.width.isFinite, box.height.isFinite,
                  !box.isNull, !box.isEmpty,
                  box.intersects(originalBounds.insetBy(dx: -2, dy: -2)) else { continue }
            let fragment = index < text.length ? text.substring(with: text.rangeOfComposedCharacterSequence(at: index)) : ""
            characters.append(["index": index, "text": fragment,
                "bounds": [box.minX, box.minY, box.maxX, box.maxY].map(Double.init)])
            if let line = page.selectionForLine(at: CGPoint(x: box.midX, y: box.midY)) {
                let lineBox = line.bounds(for: page)
                let key = "\(line.string ?? "")|\(lineBox)"
                if knownLines.insert(key).inserted {
                    lines.append(["text": line.string ?? "",
                        "bounds": [lineBox.minX, lineBox.minY, lineBox.maxX, lineBox.maxY].map(Double.init)])
                }
            }
        }
        records.append(["case": name, "legacy": legacy, "file": file, "title": title,
            "sourceName": witness["sourceName"] ?? "", "page": number,
            "callerPoint": originalPoint, "nativePoint": [destination.point.x, destination.point.y].map(Double.init),
            "capturedTypographicBounds": edges, "exactExistingTestPoint": [testPoint.x, testPoint.y].map(Double.init),
            "selectedAtExistingTestPoint": selected?.string ?? "",
            "nearbyOriginalCharacters": characters, "nativeLineSelectionsAtOriginalCharacterCenters": lines])
    }
}
guard records.count == 24 else { throw ProbeError.invalid("24 original heading identities required") }
try JSONSerialization.data(withJSONObject: records, options: [.prettyPrinted, .sortedKeys]).write(to: output)
print("RETAINED_PDF_GEOMETRY headings=\(records.count) emptyExistingHit=\(records.filter { ($0["selectedAtExistingTestPoint"] as? String ?? "").isEmpty }.count)")
