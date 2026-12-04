/// Navigation within the current visible sidebar snapshot. A missing identity
/// has no successor, so stale focus cannot select a different document's row.
public enum PinkhaSidebarItemNavigation {
    public enum Direction: Sendable {
        case previous
        case next
    }

    public static func target(from currentID: String, direction: Direction,
                              orderedIDs: [String]) -> String? {
        guard let index = orderedIDs.firstIndex(of: currentID) else { return nil }
        let target = direction == .previous ? index - 1 : index + 1
        guard orderedIDs.indices.contains(target) else { return nil }
        return orderedIDs[target]
    }
}

public struct PinkhaSidebarNavigationItem: Identifiable, Equatable, Sendable {
    public let id: String
    public let label: String

    public init(id: String, label: String) {
        self.id = id
        self.label = label
    }
}

#if canImport(SwiftUI)
import SwiftUI

public extension View {
    /// Arrow handling belongs to a focused sidebar row. Activation, Tab,
    /// modified arrows and editor keyboard input retain their native handling.
    func pinkhaSidebarKeyboardRow(id: String, orderedIDs: [String],
                                  focus: FocusState<String?>.Binding,
                                  reveal: @escaping (String) -> Void) -> some View {
        modifier(PinkhaSidebarKeyboardRow(id: id, orderedIDs: orderedIDs,
            focus: focus, reveal: reveal))
    }

    /// A rotor targets the existing row control, including lazy offscreen rows.
    /// Preparing a rotor entry scrolls the sidebar; it does not activate a block.
    func pinkhaSidebarRotor(_ label: String, items: [PinkhaSidebarNavigationItem],
                            namespace: Namespace.ID,
                            reveal: @escaping (String) -> Void) -> some View {
        accessibilityElement(children: .contain)
            .accessibilityRotor(Text(label)) {
                ForEach(items) { item in
                    AccessibilityRotorEntry(Text(item.label), id: item.id, in: namespace) {
                        reveal(item.id)
                    }
                }
            }
    }
}

private struct PinkhaSidebarKeyboardRow: ViewModifier {
    let id: String
    let orderedIDs: [String]
    let focus: FocusState<String?>.Binding
    let reveal: (String) -> Void

    func body(content: Content) -> some View {
        content
            .focusable()
            .focused(focus, equals: id)
            .onKeyPress(keys: [.upArrow, .downArrow], phases: [.down, .repeat]) { press in
                guard press.modifiers.isEmpty, focus.wrappedValue == id else { return .ignored }
                let direction: PinkhaSidebarItemNavigation.Direction =
                    press.key == .upArrow ? .previous : .next
                guard let target = PinkhaSidebarItemNavigation.target(
                    from: id, direction: direction, orderedIDs: orderedIDs) else {
                    return .ignored
                }
                reveal(target)
                focus.wrappedValue = target
                return .handled
            }
    }
}
#endif
