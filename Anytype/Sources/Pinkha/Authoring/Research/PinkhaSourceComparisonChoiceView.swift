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
            VStack(spacing: 0) {
                SearchBar(text: $query, focused: false, placeholder: tr("חיפוש מקור או מהדורה", "Search source or edition"))
                PinkhaStudyList {
                    if choices.isEmpty {
                        PinkhaStudyMessage(sources.isEmpty
                            ? tr("אין מקורות שנאספו", "No collected sources")
                            : tr("לא נמצאו מקורות או מהדורות מתאימים", "No matching sources or editions"))
                            .accessibilityIdentifier("pinkha-comparison-choices-empty")
                    }
                    ForEach(choices) { choice in
                        Button {
                            selection = choice.id
                            dismiss()
                        } label: {
                            HStack(spacing: 12) {
                                PinkhaStudyRowText(choice.referenceTitle, details: [
                                    choice.versionTitle ?? tr("שם המהדורה אינו זמין", "Edition title unavailable"),
                                    choice.providerID, choice.license, choice.group
                                ], snippet: choice.excerpt)
                                if selection == choice.id { PinkhaStudyCheckmark() }
                            }
                            .pinkhaStudyCell()
                        }
                        .buttonStyle(.plain)
                        .accessibilityElement(children: .combine)
                        .accessibilityValue(selection == choice.id ? tr("נבחר", "Selected") : "")
                        .accessibilityIdentifier("pinkha-comparison-source-choice-\(choice.id.uuidString)")
                    }
                }
            }
            .pinkhaStudyHeader(title) {
                PinkhaStudyHeaderButton(tr("סגירה", "Close")) { dismiss() }
            }
            .accessibilityIdentifier("pinkha-comparison-source-choices")
        }
        .presentationDetents([.medium, .large])
    }
}
