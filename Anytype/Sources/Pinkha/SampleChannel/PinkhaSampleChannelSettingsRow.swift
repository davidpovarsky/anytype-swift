import PinkhaKit
import SwiftUI

struct PinkhaSampleChannelSettingsRow: View {
    @State private var installer = PinkhaSampleChannelInstaller.shared
    @State private var toast: ToastBarData?

    var body: some View {
        if let channel = PinkhaSampleChannel.bundled {
            SettingsSectionItemView(
                name: Self.text(installer.isAdding ? "Adding the sample channel…" : "Add a sample channel"),
                imageAsset: .system(name: "text.book.closed"),
                decoration: installer.isAdding ? nil : .arrow(),
                onTap: { add(channel) }
            )
            .disabled(installer.isAdding)
            .accessibilityIdentifier("pinkha.sampleChannel.add")
            .snackbar(toastBarData: $toast)
        }
    }

    private func add(_ channel: PinkhaSampleChannel) {
        Task {
            do {
                try await installer.add(channel)
                toast = ToastBarData(Self.text("The sample channel was added"))
            } catch {
                toast = ToastBarData(Self.text("The sample channel could not be added"), type: .failure)
            }
        }
    }

    private static func text(_ text: PinkhaText) -> String {
        text.string(hebrew: Locale.preferredLanguages.first?.hasPrefix("he") == true)
    }
}
