#if os(macOS) || os(iOS)
import CryptoKit
import ImageIO
import PaperKit
import PencilKit
import SwiftUI
import iTorahBoardKit

#if os(iOS)
private typealias ColorType = UIColor
#else
private typealias ColorType = NSColor
#endif

private extension BoardValue {
    var string: String? { if case .string(let s) = self { return s }; return nil }
    var number: Double? { if case .number(let n) = self { return n }; return nil }
}

private func digest(_ data: Data) -> String {
    SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
}

private func color(_ value: BoardValue?) -> CGColor? {
    guard let s = value?.string, s.count == 7, s.first == "#",
          let n = Int(s.dropFirst(), radix: 16) else { return nil }
    return CGColor(red: CGFloat(n >> 16) / 255, green: CGFloat((n >> 8) & 255) / 255,
                   blue: CGFloat(n & 255) / 255, alpha: 1)
}

private func hex(_ color: CGColor?) -> BoardValue? {
    guard let color, color.alpha > 0, let space = CGColorSpace(name: CGColorSpace.sRGB),
          let c = color.converted(to: space, intent: .defaultIntent, options: nil)?.components,
          c.count >= 3 else { return nil }
    return .string("#" + c.prefix(3).map { String(format: "%02x", Int((min(1,max(0,$0))*255).rounded())) }.joined())
}

/// Per-open bridge. The host owns authorization, revision checks and durable commits.
/// Keep one session until save/ack or discard. Never replace a dirty session implicitly.
@available(iOS 27, macOS 27, *)
@MainActor
public final class BoardPaperSession: ObservableObject {
    public enum Failure: Error { case malformed, changedDuringExport, asset, unsupported }
    public let base: BoardDocument
    public let editable: Bool
    @Published public private(set) var changeCount = 0
    @Published public private(set) var selection: Set<String> = []

    func select(_ ids: Set<MarkupOrderedSet.ElementID>) {
        selection = Set(ids.map { id in
            let name = identities[id] ?? UUID().uuidString.lowercased()
            identities[id] = name
            return name
        })
    }
    public private(set) var readOnlyIDs: Set<String> = []
    public private(set) var markup: PaperMarkup
    private static let bounds = CGRect(x: 0, y: 0, width: 1600, height: 1000)
    private typealias ID = MarkupOrderedSet.ElementID
    private var originals: [ID: BoardElement] = [:]
    private var identities: [ID: String] = [:]
    private var links: [ID: (UUID,URL)] = [:]
    private var changedLinks: Set<ID> = []
    private let initial: PaperMarkup

    public init(document: BoardDocument, editable: Bool, assets: [String: Data] = [:]) throws {
        try document.validate()
        base = document
        self.editable = editable
        var paper = PaperMarkup(bounds: Self.bounds)
        var seen = Set<String>()
        for element in document.elements {
            guard seen.insert(element.id).inserted else { throw Failure.malformed }
            guard let item = try Self.item(element, assets: assets) else {
                readOnlyIDs.insert(element.id)
                continue
            }
            guard paper.subelements.append(item).inserted else { throw Failure.malformed }
            originals[item.elementID] = element
            identities[item.elementID] = element.id
            if let raw = element.properties["link"]?.string, let url = URL(string: raw),
               Self.isWebLink(url) { links[item.elementID] = (UUID(),url) }
        }
        initial = paper
        markup = paper
    }

    public func update(_ value: PaperMarkup) {
        guard editable, value != markup else { return }
        markup = value
        changeCount += 1
    }

    private static func isWebLink(_ url: URL) -> Bool {
        ["https","http"].contains(url.scheme?.lowercased()) && url.host != nil &&
            url.user == nil && url.password == nil
    }

    // ShapeMarkup strips AttributedString.link. Preserve links in the canonical
    // property and pin system adornments to the current frame, including after moves.
    public func setLink(_ url: URL?, for elementID: MarkupOrderedSet.ElementID) throws {
        guard editable, markup.subelements[elementID] != nil else { throw Failure.unsupported }
        if let url, !Self.isWebLink(url) { throw Failure.unsupported }
        guard links[elementID]?.1 != url else { return }
        links[elementID] = url.map { (UUID(), $0) }
        changedLinks.insert(elementID)
        changeCount += 1
    }

    var linkAdornments: [MarkupAdornment] {
        markup.subelements.compactMap { item in
            guard let (id,_) = links[item.elementID] else { return nil }
            return MarkupAdornment(id: id, anchor: .canvas(location: CGPoint(x:item.renderFrame.maxX, y:item.renderFrame.minY)),
                                   imageConfiguration: .systemImage("link.circle.fill"), dragRegion: .fixed)
        }
    }

    func link(for id: UUID) -> URL? { links.values.first { $0.0 == id }?.1 }

    private static func item(_ e: BoardElement, assets: [String: Data]) throws -> (any Markup)? {
        let f = CGRect(x: e.x * 1600, y: e.y * 1000, width: e.width * 1600, height: e.height * 1000)
        let p = e.properties
        guard [f.minX,f.minY,f.width,f.height,e.rotation].allSatisfy(\.isFinite) else { throw Failure.malformed }
        // A web edit invalidates the native projection, not the object's identity.
        // Rebuild its portable content and retain the original opaque bytes on the document.
        guard BoardDocument.portableKinds.contains(e.kind) else { return nil }
        if case .object(let ext) = e.extensions["apple"], let encoded = ext["paperV1"]?.string,
           ext["content"]?.string == (try fingerprint(e)) {
            guard let data = Data(base64Encoded: encoded), data.count <= 6*1024*1024 else { throw Failure.malformed }
            let paper = try PaperMarkup(dataRepresentation: data)
            guard paper.subelements.count == 1, var item = paper.subelements.first else { throw Failure.malformed }
            // A remote geometry change wins over the retained native representation.
            if item.frame != f { item.frame = f }
            if item.rotation != e.rotation { item.rotation = e.rotation }
            if var shape = item as? ShapeMarkup, let link = p["link"]?.string,
               let url = URL(string: link), ["http","https"].contains(url.scheme) {
                shape.attributedText.link = url
                return shape
            }
            return item
        }
        let ink = color(p["strokeColor"]) ?? CGColor(gray: 0, alpha: 1)
        let width = min(500, max(0.1, p["strokeWidth"]?.number ?? 2))
        let shape: ShapeMarkup.Shape
        switch e.kind {
        case "rectangle", "text": shape = .rectangle
        case "ellipse": shape = .ellipse
        case "diamond": shape = .regularPolygon(sides: 4)
        case "line", "arrow":
            let points = try coordinates(p["points"])
            guard points.count == 2 else { return nil }
            shape = .line(start: points[0].0, end: points[1].0)
        case "image":
            guard let hash = p["assetHash"]?.string, let data = assets[hash], digest(data) == hash,
                  data.count <= 8*1024*1024, let source = CGImageSourceCreateWithData(data as CFData, nil),
                  let info = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [CFString:Any],
                  let w = info[kCGImagePropertyPixelWidth] as? Int, let h = info[kCGImagePropertyPixelHeight] as? Int,
                  (1...8192).contains(w), (1...8192).contains(h), w*h <= 16_777_216,
                  let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else { throw Failure.asset }
            return ImageMarkup(image: image, frame: f, rotation: e.rotation)
        case "stroke":
            let points = try coordinates(p["points"])
            guard !points.isEmpty else { return nil }
            let samples = points.enumerated().map { index, pair in
                PKStrokePoint(location: CGPoint(x: f.minX + pair.0.x, y: f.minY + pair.0.y),
                              timeOffset: Double(index)/120, size: CGSize(width: width, height: width),
                              opacity: 1, force: pair.1, azimuth: 0, altitude: .pi/2)
            }
            #if os(iOS)
            let nativeColor = ColorType(cgColor: ink)
            #else
            let nativeColor = ColorType(cgColor: ink) ?? .black
            #endif
            let transform = CGAffineTransform(translationX: f.midX, y: f.midY).rotated(by: e.rotation)
                .translatedBy(x: -f.midX, y: -f.midY)
            return PKStroke(ink: PKInk(.pen, color: nativeColor),
                            path: PKStrokePath(controlPoints: samples, creationDate: Date()), transform: transform)
        default: return nil
        }
        var text = AttributedString(p["text"]?.string ?? "")
        if let link = p["link"]?.string, let url = URL(string: link), ["https","http"].contains(url.scheme) {
            text.link = url
        }
        if let size = p["fontSize"]?.number {
            text.font = .system(size: min(500,max(1,size)))
        }
        return ShapeMarkup(shape: shape, frame: f, rotation: e.rotation, fillColor: color(p["backgroundColor"]),
                           strokeColor: e.kind == "text" ? nil : ink, lineWidth: width,
                           endLineMarker: e.kind == "arrow" ? .arrow : .none, attributedText: text)
    }

    private static func coordinates(_ value: BoardValue?) throws -> [(CGPoint, CGFloat)] {
        guard case .array(let list) = value, list.count <= 100_000 else { throw Failure.malformed }
        return try list.map {
            guard case .array(let a) = $0, a.count >= 2, let x = a[0].number, let y = a[1].number,
                  abs(x) <= 10, abs(y) <= 10 else { throw Failure.malformed }
            return (CGPoint(x:x*1600,y:y*1000), a.count > 2 ? min(1,max(0,a[2].number ?? 1)) : 1)
        }
    }

    private static func fingerprint(_ e: BoardElement) throws -> String {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return digest(try encoder.encode([BoardValue.string(e.kind), .object(e.properties)]))
    }

    /// Returns a draft at the original revision. The caller submits a canonical operation.
    public func draft() async throws -> (document: BoardDocument, assets: [String: Data]) {
        guard changeCount != 0 else { return (base, [:]) }
        let generation = changeCount
        var document = base
        var assets: [String: Data] = [:]
        var elements: [BoardElement] = []
        for item in markup.subelements {
            try Task.checkCancellation()
            let id = item.elementID
            let stableID = identities[id] ?? UUID().uuidString.lowercased()
            identities[id] = stableID
            if let old = originals[id], let before = initial.subelements[id], Self.same(before,item),
               !changedLinks.contains(id) {
                elements.append(old)
                continue
            }
            var element = originals[id] ?? BoardElement(id: stableID, kind: "apple", x: 0,y: 0,width: 0,height: 0)
            let f = item.frame
            element.x = f.minX/1600
            element.y = f.minY/1000
            element.width = f.width/1600
            element.height = f.height/1000
            element.rotation = item.rotation
            if changedLinks.contains(id) {
                element.properties["link"] = links[id].map { .string($0.1.absoluteString) }
            }
            if let shape = item as? ShapeMarkup {
                let text = String(shape.attributedText.characters)
                switch shape.shape {
                case .rectangle:
                    element.kind = originals[id]?.kind ?? (shape.strokeColor == nil && !text.isEmpty ? "text" : "rectangle")
                case .ellipse: element.kind = "ellipse"
                case .regularPolygon(let polygon) where polygon.sides == 4: element.kind = "diamond"
                case .line(let line):
                    element.kind = shape.endLineMarker == .arrow ? "arrow" : "line"
                    element.properties["points"] = .array([line.start,line.end].map {
                        .array([.number(Double($0.x)/1600), .number(Double($0.y)/1000), .number(1)])
                    })
                default:
                    // The editor also offers shapes the portable kinds have no name for, such as the rounded
                    // rectangle. A new one is a rectangle to other engines and keeps its own shape in the native
                    // payload below; as kind "apple" no commit would accept it and it would reopen as unavailable.
                    if originals[id] == nil { element.kind = "rectangle" }
                }
                if !text.isEmpty || element.properties["text"] != nil { element.properties["text"] = .string(text) }
                if let link = shape.attributedText.link, ["http", "https"].contains(link.scheme) {
                    element.properties["link"] = .string(link.absoluteString)
                }
                element.properties["strokeColor"] = hex(shape.strokeColor)
                element.properties["backgroundColor"] = hex(shape.fillColor)
                element.properties["strokeWidth"] = .number(shape.lineWidth)
            } else if let stroke = item as? PKStroke {
                element.kind = "stroke"
                element.rotation = 0
                element.properties["strokeColor"] = hex(stroke.ink.color.cgColor)
                element.properties["strokeWidth"] = .number(Double(stroke.path.first?.size.width ?? 1))
                element.properties["points"] = .array(stroke.path.map { sample in
                    let point = sample.location.applying(stroke.transform)
                    return .array([.number(Double(point.x-f.minX)/1600), .number(Double(point.y-f.minY)/1000),
                                   .number(Double(min(1,max(0,sample.force))))])
                })
            } else if let image = item as? ImageMarkup {
                guard let cg = await image.image else { throw Failure.asset }
                let bytes = NSMutableData()
                guard let dest = CGImageDestinationCreateWithData(bytes, "public.png" as CFString, 1, nil) else { throw Failure.asset }
                CGImageDestinationAddImage(dest, cg, nil)
                guard CGImageDestinationFinalize(dest) else { throw Failure.asset }
                let hash = digest(bytes as Data)
                assets[hash] = bytes as Data
                element.kind = "image"
                element.properties["assetHash"] = .string(hash)
            } else if let link = item as? LinkMarkup {
                guard ["http", "https"].contains(link.url.scheme) else { throw Failure.unsupported }
                element.kind = "text"
                element.properties["text"] = .string(link.url.absoluteString)
                element.properties["link"] = .string(link.url.absoluteString)
            }
            // PaperKit can reject insertion of a standalone LinkMarkup. Keep a portable
            // text link with its URL, which also restores as attributed text on Apple.
            if !(item is ImageMarkup || item is LinkMarkup) {
                var paper = PaperMarkup(bounds: Self.bounds)
                paper.subelements.append(item)
                var ext: [String:BoardValue] = [:]
                if case .object(let previous) = element.extensions["apple"] { ext = previous }
                else if element.extensions["apple"] != nil { throw Failure.unsupported }
                ext["paperV1"] = .string(try await paper.dataRepresentation().base64EncodedString())
                ext["content"] = .string(try Self.fingerprint(element))
                element.extensions["apple"] = .object(ext)
            }
            elements.append(element)
        }
        // PaperKit enumerates strokes separately from other markup. Preserve canonical layer order.
        let edited = Dictionary(uniqueKeysWithValues: elements.map { ($0.id,$0) })
        let originalIDs = Set(base.elements.map(\.id))
        let added = elements.filter { !originalIDs.contains($0.id) }
        elements = base.elements.compactMap { readOnlyIDs.contains($0.id) ? $0 : edited[$0.id] } + added
        guard generation == changeCount else { throw Failure.changedDuringExport }
        document.elements = elements
        try document.validate()
        guard try JSONEncoder().encode(document).count <= 8*1024*1024 else { throw Failure.malformed }
        return (document,assets)
    }

    private static func same(_ lhs: any Markup, _ rhs: any Markup) -> Bool {
        guard lhs.frame == rhs.frame, lhs.rotation == rhs.rotation,
              lhs.allowedInteractions == rhs.allowedInteractions else { return false }
        switch (lhs, rhs) {
        case (let a as LinkMarkup, let b as LinkMarkup):
            return a.url == b.url
        case (let a as ShapeMarkup, let b as ShapeMarkup):
            return a.shape == b.shape && a.attributedText == b.attributedText &&
                a.opacity == b.opacity && a.fillColor == b.fillColor && a.strokeColor == b.strokeColor &&
                a.lineWidth == b.lineWidth && a.startLineMarker == b.startLineMarker && a.endLineMarker == b.endLineMarker
        case (let a as ImageMarkup, let b as ImageMarkup):
            return a.opacity == b.opacity && a.orientation == b.orientation &&
                a.contentsBounds == b.contentsBounds && a.accessibilityDescription == b.accessibilityDescription
        case (let a as PKStroke, let b as PKStroke):
            // A PKStroke surfaced by PaperKit may not carry a PencilKit drawing UUID.
            // Wrapping such strokes in PKDrawing traps inside initWithStrokes on macOS 27.
            guard a.transform == b.transform, a.ink.inkType == b.ink.inkType, a.ink.color == b.ink.color,
                  a.path.count == b.path.count,
                  a.mask == b.mask, a.randomSeed == b.randomSeed else { return false }
            return zip(a.path,b.path).allSatisfy { x,y in
                x.location == y.location && x.size == y.size && x.timeOffset == y.timeOffset &&
                x.opacity == y.opacity && x.force == y.force && x.azimuth == y.azimuth && x.altitude == y.altitude
            }
        default: return false
        }
    }
}
#endif
