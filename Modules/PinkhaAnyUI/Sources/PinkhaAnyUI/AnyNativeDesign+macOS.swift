#if canImport(SwiftUI) && !canImport(UIKit)
import SwiftUI

// DesignKit and Assets are linked on iOS only. These plain stand-ins keep the
// one view that also builds for macOS free of platform checks.
struct AnyNativePlainList<Content: View>: View {
    @ViewBuilder let content: Content
    var body: some View { List { content } }
}

struct AnyNativeSection<Content: View>: View {
    private let title: String
    private let content: Content
    init(_ title: String = "", @ViewBuilder content: () -> Content) {
        self.title = title; self.content = content()
    }
    var body: some View { Section(title) { content } }
}

struct AnyNativeSectionHeader: View {
    private let title: String
    init(_ title: String) { self.title = title }
    var body: some View { Text(title).font(.headline) }
}

struct AnyNativeValueRow: View {
    private let title: String, value: String
    init(_ title: String, value: String) { self.title = title; self.value = value }
    var body: some View { LabeledContent(title, value: value) }
}

struct AnyNativeStackedRow: View {
    private let title: String, value: String
    init(_ title: String, value: String) { self.title = title; self.value = value }
    var body: some View {
        VStack(alignment: .leading) { Text(title); Text(value).textSelection(.enabled) }
    }
}

struct AnyNativeNote: View {
    private let text: String
    init(_ text: String) { self.text = text }
    var body: some View { Text(text).textSelection(.enabled) }
}

struct AnyNativeDisclosure<Content: View>: View {
    private let title: String, subtitle: String?, identifier: String
    private let content: Content
    init(_ title: String, subtitle: String? = nil, identifier: String = "",
         @ViewBuilder content: () -> Content) {
        self.title = title; self.subtitle = subtitle; self.identifier = identifier
        self.content = content()
    }
    var body: some View {
        DisclosureGroup { content } label: {
            VStack(alignment: .leading) {
                Text(title)
                if let subtitle { Text(subtitle) }
            }.accessibilityIdentifier(identifier)
        }
    }
}

extension View {
    func anyNativeScreenTitle(_ title: String) -> some View { navigationTitle(title) }
}
#endif
