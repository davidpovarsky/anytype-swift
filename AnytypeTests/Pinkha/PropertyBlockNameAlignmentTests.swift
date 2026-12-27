import UIKit
import SwiftUI
import Testing
@testable import Anytype

@MainActor
@Suite("Original property row name alignment")
struct PropertyBlockNameAlignmentTests {
    @Test("Original columns and rendered name follow the interface direction", arguments: [false, true])
    func originalColumnsAndNameLeading(isRTL: Bool) throws {
        let view = PropertyBlockView(frame: CGRect(x: 0, y: 0, width: 400, height: 120))
        let unmount = try mount(view)
        defer { unmount() }
        setDirection(isRTL, on: view)

        for width in [CGFloat(320), 400, 640] {
            view.frame.size.width = width
            for property in fixtures {
                view.update(with: .init(actionOnValue: nil, property: property))
                view.setNeedsLayout()
                view.layoutIfNeeded()
                let label = try nameLabel(in: view)
                #expect(label.text == property.name)
                try expectNameLeading(label, isRTL: isRTL)
                try expectOriginalColumns(in: view, isRTL: isRTL)
            }
        }
    }

    @Test("Reuse, deleted names and live direction changes retain name alignment")
    func reuseAndDirectionChangesKeepNameAligned() throws {
        let view = PropertyBlockView(frame: CGRect(x: 0, y: 0, width: 640, height: 120))
        let unmount = try mount(view)
        defer { unmount() }
        let states: [(Bool, PropertyItemModel)] = [
            (true, .text(text(name: "Source", value: "English"))),
            (true, .text(text(name: "מָקוֹר", value: "עברית 👩🏽‍💻"))),
            (false, .text(text(name: "Source", value: nil, isDeleted: true))),
            (true, .text(text(name: "Tag", value: ""))),
            (false, .text(text(name: "מָקוֹר", value: "Hebrew and English")))
        ]

        for (isRTL, property) in states {
            setDirection(isRTL, on: view)
            view.update(with: .init(actionOnValue: nil, property: property))
            // Updating attributed text must not leave a wrong-direction frame until a later layout.
            let label = try nameLabel(in: view)
            #expect(label.textAlignment == (isRTL ? .right : .left))
            #expect(label.text?.isEmpty == false)
            if !property.isDeleted {
                #expect(label.text == property.name)
            }
            view.setNeedsLayout()
            view.layoutIfNeeded()
            try expectNameLeading(label, isRTL: isRTL)
            try expectOriginalColumns(in: view, isRTL: isRTL)
        }

        // Change only the containing interface direction: no new configuration is delivered.
        setDirection(true, on: view)
        view.setNeedsLayout()
        view.layoutIfNeeded()
        try expectNameLeading(try nameLabel(in: view), isRTL: true)
        try expectOriginalColumns(in: view, isRTL: true)
    }

    private func mount(_ view: PropertyBlockView) throws -> @MainActor () -> Void {
        let scene = try #require(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first)
        let previousKey = scene.windows.first(where: \.isKeyWindow)
        let window = UIWindow(windowScene: scene)
        let controller = UIViewController()
        window.rootViewController = controller
        controller.view.addSubview(view)
        window.makeKeyAndVisible()
        return {
            window.isHidden = true
            window.rootViewController = nil
            previousKey?.makeKey()
        }
    }

    private func setDirection(_ isRTL: Bool, on view: PropertyBlockView) {
        view.traitOverrides.layoutDirection = isRTL ? .rightToLeft : .leftToRight
        view.semanticContentAttribute = isRTL ? .forceRightToLeft : .forceLeftToRight
        // The stack inherits its trait separately from the row's semantic attribute.
        view.updateTraitsIfNeeded()
        #expect(view.traitCollection.layoutDirection == (isRTL ? .rightToLeft : .leftToRight))
    }

    private var fixtures: [PropertyItemModel] {
        [
            .text(text(name: "Source", value: "English")),
            .text(text(name: "מָקוֹר", value: "עברית מנוקדת 👩🏽‍💻")),
            .text(text(name: "Empty", value: nil)),
            .text(text(name: "Read only", value: "ערך", isEditable: false)),
            .url(text(name: "Link", value: "https://example.org/מקור")),
            .tag(.init(
                id: "tags", key: "tags", name: "Tag", isFeatured: false,
                isEditable: true, canBeRemovedFromObject: true, isDeleted: false,
                selectedTags: [
                    .init(id: "he", text: "מקור", textColor: .blue, backgroundColor: .clear),
                    .init(id: "en", text: "Research", textColor: .purple, backgroundColor: .clear)
                ]
            ))
        ]
    }

    private func text(
        name: String, value: String?, isEditable: Bool = true, isDeleted: Bool = false
    ) -> Property.Text {
        .init(
            id: "property", key: "property", name: name, isFeatured: false,
            isEditable: isEditable, canBeRemovedFromObject: true,
            isDeleted: isDeleted, value: value
        )
    }

    private func nameLabel(in view: PropertyBlockView) throws -> UILabel {
        let name = try #require(descendants(of: AnytypeLabel.self, in: view).first)
        return try #require(descendants(of: UILabel.self, in: name).first)
    }

    private func expectOriginalColumns(in view: PropertyBlockView, isRTL: Bool) throws {
        let name = try #require(descendants(of: AnytypeLabel.self, in: view).first)
        let value = try #require(descendants(of: PropertyValueViewUIKit.self, in: view).first)
        let row = try #require(descendants(of: UIStackView.self, in: view).first { stack in
            stack.arrangedSubviews.count == 2
                && name.isDescendant(of: stack.arrangedSubviews[0])
                && value.isDescendant(of: stack.arrangedSubviews[1])
        })
        let nameColumn = row.arrangedSubviews[0].frame
        let valueColumn = row.arrangedSubviews[1].frame
        #expect(row.effectiveUserInterfaceLayoutDirection == (isRTL ? .rightToLeft : .leftToRight))
        #expect(row.axis == .horizontal)
        #expect(nameColumn.width == view.bounds.width * 0.4)
        #expect(row.spacing == 12)
        if isRTL {
            #expect(nameColumn.maxX == row.bounds.maxX)
            #expect(valueColumn.minX == row.bounds.minX)
            #expect(nameColumn.minX - valueColumn.maxX == 12)
        } else {
            #expect(nameColumn.minX == row.bounds.minX)
            #expect(valueColumn.maxX == row.bounds.maxX)
            #expect(valueColumn.minX - nameColumn.maxX == 12)
        }
    }

    private func expectNameLeading(_ label: UILabel, isRTL: Bool) throws {
        let alignment: NSTextAlignment = isRTL ? .right : .left
        #expect(label.textAlignment == alignment)
        let text = try #require(label.attributedText)
        let paragraph = try #require(text.attribute(
            .paragraphStyle, at: 0, effectiveRange: nil
        ) as? NSParagraphStyle)
        #expect(paragraph.alignment == alignment)

        // Draw the actual production UILabel, including its real font and paragraph attributes.
        // Outer column geometry alone would miss UI01's left-aligned glyphs inside an RTL column.
        let margins = try renderedInkMargins(in: label)
        if isRTL {
            #expect(margins.right < margins.left)
        } else {
            #expect(margins.left < margins.right)
        }
    }

    private func renderedInkMargins(in label: UILabel) throws -> (left: Int, right: Int) {
        #expect(label.bounds.width > 0)
        #expect(label.bounds.height > 0)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = false
        let image = UIGraphicsImageRenderer(size: label.bounds.size, format: format).image { _ in
            label.drawText(in: label.bounds)
        }
        let cgImage = try #require(image.cgImage)
        let width = cgImage.width
        let height = cgImage.height
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        return try pixels.withUnsafeMutableBytes { bytes in
            let context = try #require(CGContext(
                data: bytes.baseAddress, width: width, height: height,
                bitsPerComponent: 8, bytesPerRow: width * 4,
                space: CGColorSpaceCreateDeviceRGB(),
                bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue
            ))
            context.draw(cgImage, in: CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height)))
            let rgba = bytes.bindMemory(to: UInt8.self)
            var left = width
            var right = -1
            for y in 0..<height {
                for x in 0..<width where rgba[(y * width + x) * 4 + 3] > 0 {
                    left = min(left, x)
                    right = max(right, x)
                }
            }
            #expect(right >= left, "The real label must render visible text")
            return (left, width - 1 - right)
        }
    }

    private func descendants<T: UIView>(of type: T.Type, in view: UIView) -> [T] {
        view.subviews.flatMap { child in
            (child as? T).map { [$0] } ?? []
        } + view.subviews.flatMap { descendants(of: type, in: $0) }
    }
}
