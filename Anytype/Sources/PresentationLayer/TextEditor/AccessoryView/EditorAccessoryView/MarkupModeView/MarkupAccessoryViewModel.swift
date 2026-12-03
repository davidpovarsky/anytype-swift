import Services
import SwiftUI
import Combine
import AnytypeCore

struct MarkupItem: Identifiable, Equatable {
    let id = UUID()
    let markupItem: MarkupAccessoryViewModel.MarkupKind

    static func == (lhs: MarkupItem, rhs: MarkupItem) -> Bool {
        lhs.id == rhs.id
    }

    static var allItems: [MarkupItem] {
        MarkupAccessoryViewModel.MarkupKind.allCases.map {
            MarkupItem(markupItem: $0)
        }
    }
}

@MainActor
final class MarkupAccessoryViewModel: ObservableObject {
    private let originalMarkupItems: [MarkupItem] = MarkupItem.allItems
    var markupItems: [MarkupItem] {
        guard richAccessory != nil else { return originalMarkupItems }
        return originalMarkupItems.filter { item in
            guard case .fontStyle(let font) = item.markupItem else { return false }
            switch font.markupType {
            case .bold, .italic, .strikethrough, .keyboard: return true
            default: return false
            }
        }
    }

    private(set) var restrictions: (any BlockRestrictions)?
    
    var onMarkupTap: RoutingAction<MarkupKind>?
    var onColorSelection: RoutingAction<ColorView.ColorItem>?
    
    private var configuration: TextViewAccessoryConfiguration?
    private var richAccessory: (any EditorCapturedRichAccessoryHandling)? {
        guard let route = configuration?.output as? any EditorCapturedRichAccessoryHandling,
              route.usesCapturedRichAccessory else { return nil }
        return route
    }

    @Published private(set) var range: NSRange = .zero
    @Published var showColorView: Bool = false

    var colorButtonFrame: CGRect?

    private var cancellables = [AnyCancellable]()

    init() {}

    func update(_ configuration: TextViewAccessoryConfiguration) {
        self.configuration = configuration
        restrictions = BlockRestrictionsBuilder.build(contentType: configuration.contentType)

        updateRange(range: range)
    }

    func updateRange(range: NSRange) {
        self.range = range
        
        objectWillChange.send()
    }

    func action(_ markup: MarkupKind) {
        if let route = richAccessory {
            guard case .fontStyle(let font) = markup,
                  route.permitsCapturedRichMarkup(font.markupType) else {
                route.refuseCapturedRichAccessory("markupUnavailable"); return
            }
        }
        onMarkupTap?(markup)
        objectWillChange.send()
    }

    func iconColor(for markup: MarkupKind) -> Color {
        let state = attributeState(for: markup)

        switch state {
        case .disabled:
            return .Control.tertiary
        case .applied:
            return .Control.primary
        case .notApplied:
            return .Control.secondary
        }
    }

    func handleSelectedColorItem(_ colorItem: ColorView.ColorItem) {
        onColorSelection?(colorItem)
    }
    
    func foregroundColorState() -> UIColor {
        guard let configuration else { return UIColor.Dark.default }
        return configuration.textView.attributedText.colorState(range: configuration.textView.selectedRange) ?? UIColor.Dark.default
    }
    
    func backgroundColorState() -> UIColor {
        guard let configuration else { return UIColor.Light.default }
        return configuration.textView.attributedText.backgroundColor(range: configuration.textView.selectedRange) ?? UIColor.Light.default
    }

    private func attributeState(for markup: MarkupKind) -> AttributeState {
        if let route = richAccessory {
            guard case .fontStyle(let font) = markup,
                  route.permitsCapturedRichMarkup(font.markupType) else { return .disabled }
        }
        guard let restrictions = restrictions else { return .disabled }

        switch markup {
        case .fontStyle(let fontStyle):
            guard restrictions.isMarkupAvailable(fontStyle.markupType) else { return .disabled }
        case .link, .color:
            guard restrictions.canApplyOtherMarkup else { return .disabled }
        }

        guard let configuration else { return .disabled }
        if markup.hasMarkup(for: configuration.textView.attributedText, range: range) {
            return .applied
        }
        return .notApplied
    }
}
