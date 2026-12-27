import Testing
import UIKit
import PinkhaKit
import Services
@testable import Anytype

@Suite("Paragraph markers keep content direction independently of app chrome", .serialized)
@MainActor
struct PinkhaParagraphContentDirectionTests {
    @Test("Original list, quote and action markers use the block direction in an opposite-language UI",
          arguments: [false, true])
    func mountedContentMarkers(isRTL: Bool) throws {
        try withWindow(isRTL: !isRTL) { controller in
            let text = isRTL
                ? "טקסט עברי ברשימה עם שורה ארוכה ובחירת מילים"
                : "English list text with a long wrapped continuation and selection"
            let contents: [BlockText] = [
                .plain(text, contentType: .numbered).updated(number: 100),
                .plain(text, contentType: .bulleted),
                .plain(text, contentType: .quote),
                .plain(text, contentType: .checkbox),
                .plain(text, contentType: .toggle)
            ]
            let row = TextBlockContentView(frame: CGRect(x: 20, y: 80, width: 280, height: 160))
            controller.view.addSubview(row)
            for (index, content) in contents.enumerated() {
                var configuration = TextBlockContentConfiguration.empty
                configuration.blockId = "content-direction-\(index)"
                configuration.content = content
                configuration.attributedString = NSAttributedString(
                    string: text, attributes: [.font: UIFont.systemFont(ofSize: 17)])
                configuration.pinkhaWritingContext = automaticContext
                row.update(with: configuration)
                controller.view.layoutIfNeeded()
                row.layoutIfNeeded()

                let marker = try #require(descendant(TextBlockLeadingView.self, in: row))
                let group = try #require(descendant(PinkhaTextBlockContentContainer.self, in: row))
                let markerFrame = marker.convert(marker.bounds, to: row)
                let textFrame = row.textView.convert(row.textView.bounds, to: row)
                #expect(!marker.isHidden && markerFrame.width > 0 && markerFrame.height > 0)
                #expect(isRTL ? markerFrame.midX > textFrame.midX : markerFrame.midX < textFrame.midX)
                #expect(group.effectiveUserInterfaceLayoutDirection == (isRTL ? .rightToLeft : .leftToRight))
                #expect(PinkhaTextDirectionUIKitAdapter.effectiveInterfaceDirection(for: row.textView.textView)
                        == (isRTL ? .leftToRight : .rightToLeft))
                #expect(row.textView.textView.text == text)

                if content.contentType == .quote {
                    let icon = try #require(marker.quoteView)
                    let rule = try #require(icon.subviews.first(where: { $0.backgroundColor != nil }))
                    let ruleFrame = rule.convert(rule.bounds, to: icon)
                    #expect(abs(ruleFrame.width - 2) < 0.5)
                    #expect(ruleFrame.height > 0)
                    #expect(icon.bounds.intersection(ruleFrame).width >= 1.5,
                            "The original quote rule must remain inside its visible marker")
                }
            }
        }
    }

    @Test("Deleting content restores the app fallback and reused ordinary rows retain native behavior",
          arguments: [false, true])
    func emptyAndReusedContent(isRTL: Bool) throws {
        try withWindow(isRTL: isRTL) { controller in
            let row = TextBlockContentView(frame: CGRect(x: 20, y: 80, width: 280, height: 120))
            controller.view.addSubview(row)
            let text = isRTL ? "English paragraph" : "פסקה בעברית"
            var configuration = TextBlockContentConfiguration.empty
            configuration.blockId = "empty-content-direction"
            configuration.content = .plain(text, contentType: .numbered).updated(number: 20)
            configuration.attributedString = NSAttributedString(string: text)
            configuration.pinkhaWritingContext = automaticContext
            row.update(with: configuration)
            row.layoutIfNeeded()
            let group = try #require(descendant(PinkhaTextBlockContentContainer.self, in: row))
            #expect(group.effectiveUserInterfaceLayoutDirection == (isRTL ? .leftToRight : .rightToLeft))
            #expect(PinkhaTextDirectionUIKitAdapter.effectiveInterfaceDirection(for: row.textView.textView)
                    == (isRTL ? .rightToLeft : .leftToRight))

            // Exercise the original row delegate after UIKit changes its live storage.
            // This is component coverage; a real keyboard journey is a separate gate.
            row.textView.textView.text = ""
            row.textViewDidChangeText(row.textView.textView)
            row.layoutIfNeeded()
            #expect(group.effectiveUserInterfaceLayoutDirection == (isRTL ? .rightToLeft : .leftToRight))
            #expect(row.textView.textView.text.isEmpty)

            configuration.pinkhaWritingContext = nil
            row.update(with: configuration)
            row.layoutIfNeeded()
            #expect(group.semanticContentAttribute == .unspecified)
            #expect(row.textView.textView.text == text)
        }
    }

    @Test("Manual alignment and active native composition are not changed by marker layout")
    func explicitAlignmentAndComposition() throws {
        try withWindow(isRTL: true) { controller in
            let row = TextBlockContentView(frame: CGRect(x: 20, y: 80, width: 280, height: 120))
            controller.view.addSubview(row)
            var configuration = TextBlockContentConfiguration.empty
            configuration.blockId = "explicit-marker-direction"
            configuration.content = .plain("English paragraph", contentType: .numbered).updated(number: 20)
            configuration.attributedString = NSAttributedString(string: configuration.content.text)
            configuration.alignment = .right
            configuration.pinkhaWritingContext = PinkhaTextBlockWritingContext(
                origin: .existingParagraph, persistedAlignment: .right, alignmentWasExplicit: true)
            row.update(with: configuration)
            row.layoutIfNeeded()
            let input = row.textView.textView
            let group = try #require(descendant(PinkhaTextBlockContentContainer.self, in: row))
            #expect(input.textAlignment == .right)
            #expect(group.effectiveUserInterfaceLayoutDirection == .leftToRight)
            try #require(input.becomeFirstResponder())
            defer { input.unmarkText(); input.resignFirstResponder() }
            input.selectedRange = NSRange(location: 0, length: (input.text as NSString).length)
            input.setMarkedText("טקסט עברי", selectedRange: NSRange(location: 8, length: 0))
            try #require(input.markedTextRange != nil)
            let marked = input.text
            let selection = input.selectedRange
            row.refreshParagraphDirection()
            row.layoutIfNeeded()
            #expect(input.text == marked && input.selectedRange == selection)
            #expect(input.markedTextRange != nil)
            #expect(group.effectiveUserInterfaceLayoutDirection == .leftToRight)
            #expect(input.textAlignment == .right)

            input.unmarkText()
            row.refreshParagraphDirection()
            row.layoutIfNeeded()
            #expect(group.effectiveUserInterfaceLayoutDirection == .rightToLeft)
            #expect(input.textAlignment == .right)
        }
    }

    private var automaticContext: PinkhaTextBlockWritingContext {
        PinkhaTextBlockWritingContext(origin: .ambiguousLegacyParagraph,
                                      persistedAlignment: .left, alignmentWasExplicit: false)
    }

    private func descendant<T: UIView>(_ type: T.Type, in view: UIView) -> T? {
        if let match = view as? T { return match }
        return view.subviews.lazy.compactMap { descendant(type, in: $0) }.first
    }

    private func withWindow(isRTL: Bool, body: (UIViewController) throws -> Void) throws {
        let scene = try #require(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first)
        let previousKey = scene.windows.first(where: \.isKeyWindow)
        let window = UIWindow(windowScene: scene)
        let controller = UIViewController()
        controller.view.semanticContentAttribute = isRTL ? .forceRightToLeft : .forceLeftToRight
        window.rootViewController = controller
        window.makeKeyAndVisible()
        defer {
            controller.view.endEditing(true)
            window.isHidden = true
            window.rootViewController = nil
            previousKey?.makeKey()
        }
        try body(controller)
    }
}


@Suite("Pinkha numbered marker adapter", .serialized)
@MainActor
struct PinkhaTextBlockLeadingMarkerAdapterTests {
    @Test("Wide Pinkha RTL numbers use semantic alignment", arguments: [20, 99, 100])
    func widePinkhaRTLNumber(number: Int) throws {
        let leadingView = TextBlockLeadingView()
        leadingView.semanticContentAttribute = .forceRightToLeft
        leadingView.update(blockId: "pinkha", style: .numbered(number))

        PinkhaTextBlockLeadingMarkerAdapter.applyNumberAlignment(
            context: pinkhaContext,
            content: .empty(contentType: .numbered).updated(number: number),
            to: leadingView
        )

        #expect(try #require(numberLabel(in: leadingView)).textAlignment == .natural)
    }

    @Test("Pinkha LTR keeps the original wide-number alignment exactly", arguments: [20, 99, 100])
    func widePinkhaLTRNumber(number: Int) throws {
        let leadingView = TextBlockLeadingView()
        leadingView.semanticContentAttribute = .forceLeftToRight
        leadingView.update(blockId: "pinkha-ltr", style: .numbered(number))

        PinkhaTextBlockLeadingMarkerAdapter.applyNumberAlignment(
            context: pinkhaContext,
            content: .empty(contentType: .numbered).updated(number: number),
            to: leadingView
        )

        #expect(try #require(numberLabel(in: leadingView)).textAlignment == .left)
    }

    @Test("Ordinary Anytype wide numbers retain the original physical alignment")
    func ordinaryAnytypeWideNumber() throws {
        let leadingView = TextBlockLeadingView()
        leadingView.update(blockId: "anytype", style: .numbered(20))

        PinkhaTextBlockLeadingMarkerAdapter.applyNumberAlignment(
            context: nil,
            content: .empty(contentType: .numbered).updated(number: 20),
            to: leadingView
        )

        #expect(try #require(numberLabel(in: leadingView)).textAlignment == .left)
    }

    @Test("Numbers below the host wide-number threshold remain centered", arguments: [1, 9, 10, 19])
    func narrowPinkhaNumber(number: Int) throws {
        let leadingView = TextBlockLeadingView()
        leadingView.semanticContentAttribute = .forceRightToLeft
        leadingView.update(blockId: "pinkha-narrow", style: .numbered(number))

        PinkhaTextBlockLeadingMarkerAdapter.applyNumberAlignment(
            context: pinkhaContext,
            content: .empty(contentType: .numbered).updated(number: number),
            to: leadingView
        )

        #expect(try #require(numberLabel(in: leadingView)).textAlignment == .center)
    }

    @Test("A Hebrew text row keeps its content marker on the right across app-language changes")
    func physicalMarkerSide() throws {
        let scene = try #require(UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first)
        let previousKey = scene.windows.first(where: \.isKeyWindow)
        let window = UIWindow(windowScene: scene)
        let controller = UIViewController()
        window.rootViewController = controller
        window.makeKeyAndVisible()
        defer {
            window.isHidden = true
            window.rootViewController = nil
            previousKey?.makeKey()
        }

        let nestedContainer = UIView(frame: CGRect(x: 0, y: 0, width: 320, height: 52))
        let view = TextBlockContentView()
        view.frame = CGRect(x: 40, y: 0, width: 240, height: 52)
        controller.view.addSubview(nestedContainer)
        nestedContainer.addSubview(view)

        var configuration = TextBlockContentConfiguration.empty
        configuration.blockId = "nested-number-row"
        configuration.content = .plain("טקסט ברשימה מקוננת", contentType: .numbered).updated(number: 100)
        configuration.attributedString = NSAttributedString(string: configuration.content.text)
        configuration.pinkhaWritingContext = pinkhaContext

        controller.traitOverrides.layoutDirection = .rightToLeft
        controller.view.semanticContentAttribute = .forceRightToLeft
        controller.updateTraitsIfNeeded()
        #expect(nestedContainer.effectiveUserInterfaceLayoutDirection == .rightToLeft)
        view.update(with: configuration)
        view.layoutIfNeeded()

        let leadingView = try #require(firstDescendant(of: TextBlockLeadingView.self, in: view))
        // Force the app container, retaining the content grouping's own per-block policy.
        // A fixture that force-mirrors every descendant would overwrite that policy itself.
        view.update(with: configuration)
        view.layoutIfNeeded()

        var markerFrame = leadingView.convert(leadingView.bounds, to: nestedContainer)
        var textFrame = view.textView.convert(view.textView.bounds, to: nestedContainer)
        #expect(markerFrame.midX > textFrame.midX)
        #expect(try #require(numberLabel(in: leadingView)).textAlignment == .natural)

        // Reuse the same host row while the effective app language changes at runtime.
        controller.traitOverrides.layoutDirection = .leftToRight
        controller.view.semanticContentAttribute = .forceLeftToRight
        controller.updateTraitsIfNeeded()
        #expect(nestedContainer.effectiveUserInterfaceLayoutDirection == .leftToRight)
        view.update(with: configuration)
        view.layoutIfNeeded()

        markerFrame = leadingView.convert(leadingView.bounds, to: nestedContainer)
        textFrame = view.textView.convert(view.textView.bounds, to: nestedContainer)
        #expect(markerFrame.midX > textFrame.midX)
        #expect(try #require(numberLabel(in: leadingView)).textAlignment == .natural)

        // Reuse it again for an ordinary Anytype row; the original host value remains exact.
        configuration.blockId = "ordinary-reused-number-row"
        configuration.pinkhaWritingContext = nil
        view.update(with: configuration)
        controller.updateTraitsIfNeeded()
        view.layoutIfNeeded()
        let reusedLeadingView = try #require(firstDescendant(of: TextBlockLeadingView.self, in: view))
        #expect(reusedLeadingView === leadingView)
        let group = try #require(reusedLeadingView.superview as? PinkhaTextBlockContentContainer)
        #expect(group.resolvedContentDirection == nil)
        #expect(group.semanticContentAttribute == .unspecified)
        markerFrame = reusedLeadingView.convert(reusedLeadingView.bounds, to: nestedContainer)
        textFrame = view.textView.convert(view.textView.bounds, to: nestedContainer)
        #expect(reusedLeadingView.effectiveUserInterfaceLayoutDirection == .leftToRight)
        #expect(markerFrame.midX < textFrame.midX)
        #expect(try #require(numberLabel(in: reusedLeadingView)).textAlignment == .left)
    }

    private var pinkhaContext: PinkhaTextBlockWritingContext {
        PinkhaTextBlockWritingContext(
            origin: .newParagraph,
            persistedAlignment: nil,
            alignmentWasExplicit: false
        )
    }

    private func numberLabel(in view: UIView) -> UILabel? {
        if let label = view as? UILabel { return label }
        return view.subviews.lazy.compactMap { numberLabel(in: $0) }.first
    }

    private func firstDescendant<T: UIView>(of type: T.Type, in view: UIView) -> T? {
        if let match = view as? T { return match }
        return view.subviews.lazy.compactMap { firstDescendant(of: type, in: $0) }.first
    }

}
