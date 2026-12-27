import Testing
@testable import PinkhaKit

@Suite("App-wide writing direction policy")
struct PinkhaWritingDirectionPolicyTests {
    @Test("Only a Hebrew first letter decides; digits, marks and emoji before it are skipped", arguments: [
        ("בדיקת RTL Stage 1", true),
        ("רש\"י on Bava Metzia 2a", true),
        ("שלום means peace", true),
        ("12. בדיקה Stage 1", true),
        ("👨‍👩‍👧 🇮🇱 - \"בדיקה\" Stage", true),
        ("\u{200F}בדיקה", true),
        ("\u{FB2A}לום", true),
        ("RTL Stage 1", false),
        ("iPad בדיקה", false),
        ("مرحبا", false),
        ("123 - !", false),
        ("🙂", false),
        ("", false)
    ])
    func hebrewFirstLetter(text: String, expected: Bool) {
        #expect(PinkhaWritingDirectionPolicy.beginsWithHebrewLetter(text) == expected)
    }

    @Test("Empty editing defaults follow the effective application direction", arguments: [
        (PinkhaLayoutDirection.leftToRight, PinkhaParagraphAlignment.left),
        (PinkhaLayoutDirection.rightToLeft, PinkhaParagraphAlignment.right)
    ])
    func emptyDefaultFollowsApplicationDirection(
        direction: PinkhaLayoutDirection,
        alignment: PinkhaParagraphAlignment
    ) {
        let decision = resolve(
            isEmpty: true,
            interfaceDirection: direction
        )

        #expect(decision.baseWritingDirection == direction)
        #expect(decision.alignment == alignment)
    }

    @Test("Recognized content owns automatic alignment across both interface directions")
    func contentDirectionDoesNotOwnDefaultAlignment() {
        // Keep the original selector while replacing its superseded policy expectation.
        for interface in [PinkhaLayoutDirection.leftToRight, .rightToLeft] {
            for content in [PinkhaLayoutDirection.leftToRight, .rightToLeft] {
                for stored in [PinkhaParagraphAlignment?.none, .left, .right, .natural] {
                    let decision = resolve(
                        isEmpty: false,
                        interfaceDirection: interface,
                        detectedTextDirection: content,
                        persistedAlignment: stored
                    )

                    #expect(decision.baseWritingDirection == content)
                    #expect(decision.alignment == (content == .rightToLeft ? .right : .left))
                }
            }
        }
    }

    @Test("Unresolved non-empty content falls back to the current interface", arguments: [
        PinkhaLayoutDirection.leftToRight, .rightToLeft
    ])
    func unresolvedContentUsesInterfaceDirection(direction: PinkhaLayoutDirection) {
        for stored in [PinkhaParagraphAlignment?.none, .left, .right, .natural] {
            let decision = resolve(
                isEmpty: false,
                interfaceDirection: direction,
                detectedTextDirection: nil,
                persistedAlignment: stored
            )

            #expect(decision.baseWritingDirection == direction)
            #expect(decision.alignment == (direction == .rightToLeft ? .right : .left))
        }
    }

    @Test("Cleared content cannot retain an earlier detected direction", arguments: [
        PinkhaLayoutDirection.leftToRight, .rightToLeft
    ])
    func emptyContentIgnoresEarlierDetection(direction: PinkhaLayoutDirection) {
        let previous: PinkhaLayoutDirection = direction == .rightToLeft ? .leftToRight : .rightToLeft
        let decision = resolve(
            isEmpty: true,
            interfaceDirection: direction,
            detectedTextDirection: previous,
            persistedAlignment: previous == .rightToLeft ? .right : .left
        )

        #expect(decision.baseWritingDirection == direction)
        #expect(decision.alignment == (direction == .rightToLeft ? .right : .left))
    }

    @Test("Explicit user alignment survives every application direction", arguments: [
        (PinkhaParagraphAlignment.left, PinkhaLayoutDirection.rightToLeft),
        (PinkhaParagraphAlignment.right, PinkhaLayoutDirection.leftToRight),
        (PinkhaParagraphAlignment.center, PinkhaLayoutDirection.rightToLeft),
        (PinkhaParagraphAlignment.justified, PinkhaLayoutDirection.leftToRight)
    ])
    func explicitAlignmentWins(
        alignment: PinkhaParagraphAlignment,
        direction: PinkhaLayoutDirection
    ) {
        let decision = resolve(
            isEmpty: false,
            interfaceDirection: direction,
            detectedTextDirection: direction,
            persistedAlignment: alignment,
            alignmentWasExplicit: true
        )

        #expect(decision.alignment == alignment)
    }

    @Test("Ambiguous old left and right values follow recognized content for display", arguments: [
        (PinkhaParagraphAlignment.left, PinkhaLayoutDirection.rightToLeft, PinkhaParagraphAlignment.right),
        (PinkhaParagraphAlignment.right, PinkhaLayoutDirection.leftToRight, PinkhaParagraphAlignment.left)
    ])
    func ambiguousLegacyAlignmentIsDisplayOnly(
        stored: PinkhaParagraphAlignment,
        direction: PinkhaLayoutDirection,
        expected: PinkhaParagraphAlignment
    ) {
        let decision = resolve(
            isEmpty: false,
            interfaceDirection: direction,
            detectedTextDirection: direction,
            persistedAlignment: stored
        )

        #expect(decision.alignment == expected)
    }

    @Test("Unmarked center and justified formatting remain visually unchanged")
    func unmarkedNonDefaultAlignmentIsPreserved() {
        for alignment in [PinkhaParagraphAlignment.center, .justified] {
            let decision = resolve(
                isEmpty: false,
                interfaceDirection: .rightToLeft,
                detectedTextDirection: .rightToLeft,
                persistedAlignment: alignment
            )
            #expect(decision.alignment == alignment)
        }
    }

    @Test("Sequential multi-block resolution preserves explicit alignment while adapting automatic")
    func multiBlockPrecedenceSequence() {
        // Block 1: automatic Hebrew block in RTL interface -> right
        let b1 = resolve(
            isEmpty: false,
            interfaceDirection: .rightToLeft,
            detectedTextDirection: .rightToLeft,
            persistedAlignment: nil,
            alignmentWasExplicit: false
        )
        #expect(b1.alignment == .right)
        #expect(b1.baseWritingDirection == .rightToLeft)

        // Block 2: user-explicit left alignment in RTL interface -> left
        let b2 = resolve(
            isEmpty: false,
            interfaceDirection: .rightToLeft,
            detectedTextDirection: .rightToLeft,
            persistedAlignment: .left,
            alignmentWasExplicit: true
        )
        #expect(b2.alignment == .left)

        // Block 3: newly created empty block after Enter -> right
        let b3 = resolve(
            isEmpty: true,
            interfaceDirection: .rightToLeft,
            detectedTextDirection: nil,
            persistedAlignment: nil,
            alignmentWasExplicit: false
        )
        #expect(b3.alignment == .right)
        #expect(b3.baseWritingDirection == .rightToLeft)

        // Block 4: legacy ambiguous paragraph with stored .left in RTL interface -> right display
        let b4 = resolve(
            isEmpty: false,
            interfaceDirection: .rightToLeft,
            detectedTextDirection: .rightToLeft,
            persistedAlignment: .left,
            alignmentWasExplicit: false
        )
        #expect(b4.alignment == .right)
    }

    private func resolve(
        isEmpty: Bool,
        interfaceDirection: PinkhaLayoutDirection,
        detectedTextDirection: PinkhaLayoutDirection? = nil,
        persistedAlignment: PinkhaParagraphAlignment? = nil,
        alignmentWasExplicit: Bool = false
    ) -> PinkhaWritingDirectionDecision {
        PinkhaWritingDirectionPolicy.resolve(
            PinkhaWritingDirectionInput(
                isEmpty: isEmpty,
                interfaceDirection: interfaceDirection,
                detectedTextDirection: detectedTextDirection,
                persistedAlignment: persistedAlignment,
                alignmentWasExplicit: alignmentWasExplicit
            )
        )
    }
}
