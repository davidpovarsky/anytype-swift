import UIKit
import Testing
@testable import Anytype

/// Runs only in the original App test target. Its real layout manager, markup
/// extensions, colors and module dependencies must all be present.
@MainActor
@Suite("Original footnote drawing callback", .serialized)
struct PinkhaFootnoteOriginalLayoutTests {
    @Test(arguments: [false, true])
    func callbackPreservesOriginalUnderlinesAndNativeState(_ rightToLeft: Bool) throws {
        let words = rightToLeft ? ["מָקוֹר", "נוֹשֵׂא", "מִלָּה"] : ["alpha", "beta", "gamma"]
        let text = words.joined(separator: " ")
        let ranges = words.map { (text as NSString).range(of: $0) }
        let keys: [NSAttributedString.Key] = [.anytypeUnderline, .anytypeLink, .link]
        let mounted = try mount(text: text, rightToLeft: rightToLeft)
        defer { mounted.close() }
        let input = mounted.input
        let layout = mounted.layout
        let marked = NSMutableAttributedString(attributedString: input.textStorage)
        marked.addAttribute(keys[0], value: true, range: ranges[0])
        marked.addAttribute(keys[1], value: true, range: ranges[1])
        marked.addAttribute(keys[2], value: try #require(URL(string: "https://example.invalid/reference")), range: ranges[2])
        input.attributedText = marked
        prepare(input)
        let original = try render(input, layout: layout)

        // Each oracle uses this SAME original manager with only that fixture
        // underline removed. No replacement underline renderer is used.
        var underlinePixels: [[Int]] = []
        for index in keys.indices {
            let control = NSMutableAttributedString(attributedString: marked)
            control.removeAttribute(keys[index], range: ranges[index])
            input.attributedText = control
            prepare(input)
            let withoutUnderline = try render(input, layout: layout)
            let pixels = try differences(original, withoutUnderline)
            #expect(!pixels.isEmpty)
            underlinePixels.append(pixels)
        }
        input.attributedText = marked
        input.selectedRange = ranges[1]
        prepare(input)
        let restored = try render(input, layout: layout)
        #expect(try differences(original, restored).isEmpty)

        let storageBefore = NSAttributedString(attributedString: input.textStorage)
        let selectedBefore = input.selectedRange
        let responderBefore = input.isFirstResponder
        let glyphsBefore = layout.glyphRange(for: input.textContainer)
        let glyphCountBefore = layout.numberOfGlyphs
        let containerBefore = input.textContainer
        let storageIdentity = input.textStorage
        let observations = DrawObservations()
        layout.pinkhaDrawFootnoteOrdinals = { glyphs, origin in
            guard Thread.isMainThread else {
                Issue.record("The original native drawing fixture left the main thread")
                return
            }
            MainActor.assumeIsolated {
                observations.count += 1
                observations.depth += 1
                observations.maximumDepth = max(observations.maximumDepth, observations.depth)
                defer { observations.depth -= 1 }
                // Record recursion as a failure while preventing an unbounded
                // test callback. This does not hide or replace the original draw.
                guard observations.depth == 1 else {
                    observations.reentered = true
                    return
                }
                let placement = PinkhaFootnoteGlyphPlacement.placement(number: 3,
                    referenceRange: ranges[2], in: input, glyphsToShow: glyphs,
                    origin: origin, color: .black)
                observations.placement = placement
                placement?.draw()
            }
        }
        let adorned = try render(input, layout: layout)
        #expect(observations.count == 1)
        #expect(observations.maximumDepth == 1)
        #expect(!observations.reentered)
        let placement = try #require(observations.placement)
        #expect(placement.isRightToLeft == rightToLeft)
        #expect(!(try differences(original, adorned)).isEmpty)
        for pixels in underlinePixels {
            let changed = pixels.filter { !original.samePixel(as: adorned, at: $0) }.count
            #expect(changed == 0)
        }
        #expect(input.layoutManager === layout)
        #expect(input.textContainer === containerBefore)
        #expect(input.textStorage === storageIdentity)
        #expect(input.textStorage.isEqual(to: storageBefore))
        #expect(input.selectedRange == selectedBefore)
        #expect(input.isFirstResponder == responderBefore)
        #expect(layout.numberOfGlyphs == glyphCountBefore)
        #expect(layout.glyphRange(for: input.textContainer) == glyphsBefore)

        // Removing the hook must restore the complete original raster. This
        // exercises the real callback property, not the separate feed lifetime.
        layout.pinkhaDrawFootnoteOrdinals = nil
        let removed = try render(input, layout: layout)
        #expect(try differences(original, removed).isEmpty)
        #expect(input.textStorage.isEqual(to: storageBefore))
        #expect(input.selectedRange == selectedBefore)
        print("FOOTNOTE_ORIGINAL_CALLBACK rtl=\(rightToLeft) calls=\(observations.count) depth=\(observations.maximumDepth) underlinePixels=\(underlinePixels.map(\.count))")
    }

    @MainActor
    private final class DrawObservations {
        var count = 0
        var depth = 0
        var maximumDepth = 0
        var reentered = false
        var placement: PinkhaFootnoteGlyphPlacement.Placement?
    }

    @MainActor
    private struct Mounted {
        let window: UIWindow
        let input: UITextView
        let layout: TextBlockLayoutManager
        let previousKey: UIWindow?

        func close() {
            layout.pinkhaDrawFootnoteOrdinals = nil
            input.resignFirstResponder()
            window.isHidden = true
            window.rootViewController = nil
            previousKey?.makeKey()
        }
    }

    private func mount(text: String, rightToLeft: Bool) throws -> Mounted {
        let foregroundScenes = UIApplication.shared.connectedScenes
            .compactMap { $0 as? UIWindowScene }
            .filter { $0.activationState == .foregroundActive }
        let scene = try #require(foregroundScenes.first(where: { $0.keyWindow != nil }) ?? foregroundScenes.first)
        let previous = scene.keyWindow
        let window = UIWindow(windowScene: scene)
        window.overrideUserInterfaceStyle = .light
        let controller = UIViewController()
        window.rootViewController = controller
        let storage = NSTextStorage()
        let layout = TextBlockLayoutManager()
        storage.addLayoutManager(layout)
        let container = NSTextContainer(size: CGSize(width: 360, height: 240))
        container.lineFragmentPadding = 0
        layout.addTextContainer(container)
        let input = UITextView(frame: CGRect(x: 12, y: 80, width: 360, height: 240), textContainer: container)
        input.isScrollEnabled = false
        input.textContainerInset = UIEdgeInsets(top: 8, left: 12, bottom: 8, right: 12)
        input.linkTextAttributes = [:]
        let paragraph = NSMutableParagraphStyle()
        paragraph.baseWritingDirection = rightToLeft ? .rightToLeft : .leftToRight
        paragraph.alignment = rightToLeft ? .right : .left
        input.attributedText = NSAttributedString(string: text, attributes: [
            .font: UIFont.systemFont(ofSize: 24), .paragraphStyle: paragraph,
            .foregroundColor: UIColor.black
        ])
        controller.view.addSubview(input)
        window.makeKeyAndVisible()
        controller.view.layoutIfNeeded()
        prepare(input)
        return Mounted(window: window, input: input, layout: layout, previousKey: previous)
    }

    private func prepare(_ input: UITextView) {
        input.layoutIfNeeded()
        // Preparation occurs BEFORE the draw. The callback calls neither this
        // helper nor ensureLayout; it reads the already laid-out original input.
        input.layoutManager.ensureLayout(for: input.textContainer)
    }

    private struct Raster {
        let width: Int
        let height: Int
        let bytesPerRow: Int
        let bytes: [UInt8]

        func samePixel(as other: Raster, at index: Int) -> Bool {
            bytes[index..<(index + 4)].elementsEqual(other.bytes[index..<(index + 4)])
        }
    }

    private func render(_ input: UITextView, layout: TextBlockLayoutManager) throws -> Raster {
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = false
        format.preferredRange = .standard
        let image = UIGraphicsImageRenderer(bounds: input.bounds, format: format).image { _ in
            layout.drawGlyphs(forGlyphRange: layout.glyphRange(for: input.textContainer),
                at: CGPoint(x: input.textContainerInset.left, y: input.textContainerInset.top))
        }
        let cgImage = try #require(image.cgImage)
        try #require(cgImage.bitsPerPixel == 32 && cgImage.bitsPerComponent == 8)
        let data = try #require(cgImage.dataProvider?.data)
        try #require(cgImage.bytesPerRow >= cgImage.width * 4 &&
            CFDataGetLength(data) >= cgImage.bytesPerRow * cgImage.height)
        let bytes = try #require(CFDataGetBytePtr(data))
        return Raster(width: cgImage.width, height: cgImage.height, bytesPerRow: cgImage.bytesPerRow,
            bytes: Array(UnsafeBufferPointer(start: bytes, count: CFDataGetLength(data))))
    }

    private func differences(_ first: Raster, _ second: Raster) throws -> [Int] {
        try #require(first.width == second.width && first.height == second.height &&
            first.bytesPerRow == second.bytesPerRow && first.bytes.count == second.bytes.count)
        var changed: [Int] = []
        for y in 0..<first.height {
            for x in 0..<first.width {
                let index = y * first.bytesPerRow + x * 4
                if !first.samePixel(as: second, at: index) { changed.append(index) }
            }
        }
        return changed
    }
}
