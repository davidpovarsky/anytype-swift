import Foundation

public enum PinkhaLayoutDirection: Sendable, Equatable, Hashable {
    case leftToRight
    case rightToLeft
}

public enum PinkhaParagraphAlignment: Sendable, Equatable, Hashable {
    case left
    case center
    case right
    case justified
    case natural
}

public enum PinkhaParagraphOrigin: Sendable, Equatable, Hashable {
    case newParagraph
    case existingParagraph
    case ambiguousLegacyParagraph
}

public struct PinkhaWritingDirectionInput: Sendable, Equatable {
    public let isEmpty: Bool
    public let interfaceDirection: PinkhaLayoutDirection
    public let detectedTextDirection: PinkhaLayoutDirection?
    public let persistedAlignment: PinkhaParagraphAlignment?
    public let alignmentWasExplicit: Bool

    public init(
        isEmpty: Bool,
        interfaceDirection: PinkhaLayoutDirection,
        detectedTextDirection: PinkhaLayoutDirection?,
        persistedAlignment: PinkhaParagraphAlignment?,
        alignmentWasExplicit: Bool
    ) {
        self.isEmpty = isEmpty
        self.interfaceDirection = interfaceDirection
        self.detectedTextDirection = detectedTextDirection
        self.persistedAlignment = persistedAlignment
        self.alignmentWasExplicit = alignmentWasExplicit
    }
}

public struct PinkhaWritingDirectionDecision: Sendable, Equatable {
    public let baseWritingDirection: PinkhaLayoutDirection
    public let alignment: PinkhaParagraphAlignment

    public init(
        baseWritingDirection: PinkhaLayoutDirection,
        alignment: PinkhaParagraphAlignment
    ) {
        self.baseWritingDirection = baseWritingDirection
        self.alignment = alignment
    }
}

/// App-wide writing presentation rules.
///
/// Recognized non-empty content owns automatic alignment and its natural base writing direction.
/// Empty or unresolved content uses the effective application direction. Explicit user alignment
/// always wins. Historical marker-less left/right values are ambiguous, so they are treated as
/// old defaults and adapted for display only; center and justified values are unambiguous
/// formatting choices and remain unchanged. This policy never requests persistence.
public enum PinkhaWritingDirectionPolicy {
    /// Whether the first letter is Hebrew; digits, punctuation, points and emoji are skipped.
    /// Language detection guesses on short mixed text ("בדיקת RTL Stage 1" is reported as
    /// Danish), so callers ask this first and use detection only when it returns false.
    public static func beginsWithHebrewLetter(_ text: String) -> Bool {
        let firstLetter = text.unicodeScalars.first { scalar in
            switch scalar.properties.generalCategory {
            case .uppercaseLetter, .lowercaseLetter, .titlecaseLetter, .modifierLetter, .otherLetter: true
            default: false
            }
        }
        guard let value = firstLetter?.value else { return false }
        return (0x05D0...0x05F2).contains(value) || (0xFB1D...0xFB4F).contains(value)
    }

    public static func resolve(
        _ input: PinkhaWritingDirectionInput
    ) -> PinkhaWritingDirectionDecision {
        let contentDirection = if input.isEmpty {
            input.interfaceDirection
        } else {
            input.detectedTextDirection ?? input.interfaceDirection
        }
        let automaticAlignment: PinkhaParagraphAlignment =
            contentDirection == .rightToLeft ? .right : .left

        let alignment: PinkhaParagraphAlignment
        if input.alignmentWasExplicit, let persistedAlignment = input.persistedAlignment {
            alignment = persistedAlignment
        } else {
            switch input.persistedAlignment {
            case .center, .justified:
                alignment = input.persistedAlignment ?? automaticAlignment
            case .left, .right, .natural, nil:
                alignment = automaticAlignment
            }
        }

        return PinkhaWritingDirectionDecision(
            baseWritingDirection: contentDirection,
            alignment: alignment
        )
    }
}
