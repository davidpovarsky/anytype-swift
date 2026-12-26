import Foundation

public extension PinkhaSampleChannel {
    /// The channel shipped with the app. While its text is not in the app, this is nil and
    /// neither the button nor the signup does anything.
    static let bundled: PinkhaSampleChannel? = Bundle.module
        .url(forResource: "PinkhaSampleChannel", withExtension: "json")
        .flatMap { try? decode(Data(contentsOf: $0)) }
}
