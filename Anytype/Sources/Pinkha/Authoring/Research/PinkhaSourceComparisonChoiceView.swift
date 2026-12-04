import SwiftUI
import PinkhaKit

/// Selects an existing capture for one comparison pane. The original pane still
/// owns loading and exact-edition navigation after the UUID selection changes.
struct PinkhaSourceComparisonChoiceView: View {
    let sources: [PinkhaCollectedSource]
    @Binding var selection: UUID?
    let title: String
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var query = ""

    private var he: Bool { TorahAssociationDisplayFormatter.prefersHebrew(locale) }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }
    private var choices: [PinkhaSourceComparisonChoice] {
        PinkhaSourceComparisonChoice.matching(sources, query: query, locale: locale)
    }

    var body: some View {
        NavigationStack {
            List {
                if choices.isEmpty {
                    AnytypeText(sources.isEmpty
                        ? tr("אין מקורות שנאספו", "No collected sources")
                        : tr("לא נמצאו מקורות או מהדורות מתאימים", "No matching sources or editions"),
                                style: .bodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-comparison-choices-empty")
                }
                ForEach(choices) { choice in
                    Button {
                        selection = choice.id
                        dismiss()
                    } label: {
                        HStack(alignment: .top, spacing: 12) {
                            VStack(alignment: .leading, spacing: 5) {
                                AnytypeText(choice.referenceTitle, style: .bodyRegular)
                                AnytypeText(choice.versionTitle
                                    ?? tr("שם המהדורה אינו זמין", "Edition title unavailable"),
                                            style: .caption1Regular)
                                    .foregroundStyle(Color.Text.secondary)
                                AnytypeText("\(tr("ספק", "Provider")): \(choice.providerID)",
                                            style: .caption1Regular)
                                    .foregroundStyle(Color.Text.secondary)
                                if let license = choice.license {
                                    AnytypeText(license, style: .caption1Regular)
                                        .foregroundStyle(Color.Text.secondary)
                                }
                                if let group = choice.group {
                                    AnytypeText(group, style: .caption1Regular)
                                        .foregroundStyle(Color.Text.secondary)
                                }
                                if let excerpt = choice.excerpt {
                                    AnytypeText(excerpt, style: .caption1Regular)
                                        .foregroundStyle(Color.Text.secondary)
                                        .lineLimit(3)
                                        .accessibilityLabel(String(excerpt.prefix(180)))
                                }
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                            if selection == choice.id {
                                Image(systemName: "checkmark")
                                    .foregroundStyle(Color.Text.primary)
                                    .accessibilityHidden(true)
                            }
                        }
                        .foregroundStyle(Color.Text.primary)
                        .padding(.vertical, 4)
                    }
                    .accessibilityElement(children: .combine)
                    .accessibilityValue(selection == choice.id ? tr("נבחר", "Selected") : "")
                    .accessibilityIdentifier("pinkha-comparison-source-choice-\(choice.id.uuidString)")
                }
            }
            .listStyle(.insetGrouped)
            .searchable(text: $query, prompt: tr("חיפוש מקור או מהדורה", "Search source or edition"))
            .navigationTitle(title)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) { dismiss() }
                }
            }
            .background(Color.Background.primary)
            .accessibilityIdentifier("pinkha-comparison-source-choices")
        }
        .presentationDetents([.medium, .large])
    }
}
