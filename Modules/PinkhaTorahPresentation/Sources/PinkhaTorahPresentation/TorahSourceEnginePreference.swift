import Foundation
import Observation

@MainActor
@Observable
public final class TorahSourceEnginePreference {
    public enum Provider: String, CaseIterable, Identifiable {
        case sefaria, otzaria

        public var id: String { rawValue }
    }

    public static let shared = TorahSourceEnginePreference()

    private static let key = "pinkha.sources.engine.v1"
    private let defaults: UserDefaults
    public private(set) var selected: Provider?
    public private(set) var revision = UUID()

    public init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        selected = defaults.string(forKey: Self.key).flatMap(Provider.init(rawValue:))
    }

    public func select(_ provider: Provider) {
        guard provider != selected else { return }
        defaults.set(provider.rawValue, forKey: Self.key)
        selected = provider
        revision = UUID()
    }
}
