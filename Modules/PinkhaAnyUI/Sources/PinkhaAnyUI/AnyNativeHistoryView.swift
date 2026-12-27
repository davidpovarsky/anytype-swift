#if canImport(UIKit) && canImport(SwiftUI)
import Foundation
import SwiftUI
import DesignKit
import Assets
import PinkhaAnyHost

/// A document-owned read-only browser. The live editor is never replaced by a
/// historical snapshot and this screen has no restore or history-write action.
struct AnyNativeHistoryView: View {
    @Bindable var presentation: AnyNativeHistoryPresentation
    @State private var path: [String] = []
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var scenePhase

    var body: some View {
        NavigationStack(path: $path) {
            AnyNativePlainList {
                if presentation.isLoading && presentation.changes.isEmpty {
                    AnyNativeLoading(AnyNativeDocumentCopy.text("Loading versions"))
                }
                if let problem = presentation.problem {
                    historyProblem(problem)
                        .accessibilityIdentifier("any-native-history-problem")
                }
                if !presentation.isLoading && presentation.changes.isEmpty && presentation.problem == nil {
                    AnyNativeEmptyState(AnyNativeDocumentCopy.text("No saved versions"))
                }
                ForEach(presentation.changes) { change in
                    Button { path.append(change.version) } label: {
                        // Row of VersionHistoryView.swift.
                        VStack(alignment: .leading, spacing: 0) {
                            AnytypeText(historyDate(change.timestamp), style: .uxTitle2Medium)
                                .foregroundStyle(Color.Text.primary)
                            AnytypeText(AnyNativeDocumentCopy.text("Author: \(AnyNativeDisplayName.member(change.author, accountID: presentation.accountID))"), style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                                .lineLimit(1)
                            if change.truncated {
                                AnytypeText(AnyNativeDocumentCopy.text("Earlier content is unavailable on this device"),
                                            style: .caption1Regular)
                                    .foregroundStyle(Color.Text.secondary)
                            }
                        }
                        .multilineTextAlignment(.leading)
                        .padding(.vertical, 9)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .anyNativeDivider()
                        .padding(.horizontal, 16)
                        .fixTappableArea()
                    }.buttonStyle(.plain).accessibilityIdentifier("any-native-history-version-" + change.version)
                }
                if presentation.hasMore {
                    StandardButton(AnyNativeDocumentCopy.text("Load more versions"), style: .secondarySmall) {
                        Task { await presentation.loadMore() }
                    }.padding(16).frame(maxWidth: .infinity).disabled(presentation.isLoading)
                        .accessibilityIdentifier("any-native-history-load-more")
                }
            }
            .accessibilityIdentifier("any-native-history-list")
            .anyNativeScreenTitle(AnyNativeDocumentCopy.text("Version history"))
            .navigationDestination(for: String.self) { version in
                AnyNativeHistoryVersionView(presentation: presentation, version: version, closeHistory: closeHistory)
            }
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button(action: closeHistory) { AnyNativeBarIcon(.X24.close) }
                        .accessibilityLabel(AnyNativeDocumentCopy.text("Close"))
                        .accessibilityIdentifier("any-native-history-close")
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button {
                        path = []
                        Task { await presentation.refresh() }
                    } label: { AnyNativeBarIcon(.X24.replace) }
                        .accessibilityLabel(AnyNativeDocumentCopy.text("Refresh"))
                        .disabled(!presentation.isActive || presentation.isLoading)
                }
            }
        }
        .presentationDragIndicator(.visible)
        .task { await presentation.refresh() }
        .onChange(of: scenePhase) { _, phase in
            if phase != .active { presentation.revoke() }
        }
        .onChange(of: presentation.isActive) { _, active in
            if !active { path = [] }
        }
        .onDisappear {
            presentation.revoke()
            Task { await presentation.drain() }
        }
    }

    private func closeHistory() {
        presentation.revoke()
        dismiss()
    }
}

private struct AnyNativeHistoryVersionView: View {
    @Bindable var presentation: AnyNativeHistoryPresentation
    let version: String
    let closeHistory: @MainActor () -> Void

    var body: some View {
        AnyNativePlainList {
            if presentation.isLoadingVersion && presentation.selectedVersion == version {
                AnyNativeLoading(AnyNativeDocumentCopy.text("Loading version"))
            } else if let problem = presentation.versionProblem {
                historyProblem(problem).accessibilityIdentifier("any-native-history-version-problem")
            } else if let saved = presentation.selected, saved.version == version {
                if let editor = saved.editor {
                    let byID = Dictionary(uniqueKeysWithValues: editor.blocks.map { ($0.id, $0) })
                    AnyNativeSection {
                        if editor.blocks.isEmpty {
                            AnyNativeEmptyState(AnyNativeDocumentCopy.text("This version had no content blocks"))
                        }
                        ForEach(editor.depthFirstIDs, id: \.self) { id in
                            if let block = byID[id] { historyBlock(block) }
                        }
                    }
                    if !editor.unreachableIDs.isEmpty {
                        AnyNativeSection(AnyNativeDocumentCopy.text("Other saved blocks")) {
                            AnyNativeNote(AnyNativeDocumentCopy.text("These blocks have no reachable position in this version’s document structure."))
                            ForEach(editor.unreachableIDs, id: \.self) { id in
                                if let block = byID[id] { historyBlock(block) }
                            }
                        }
                    }
                } else {
                    AnyNativeEmptyState(AnyNativeDocumentCopy.text("This version contains no document editor content"))
                }
                let other = saved.datasets.filter { $0.name != "editor_blocks" }
                if !other.isEmpty {
                    AnyNativeNote(AnyNativeDocumentCopy.text("This version also contains saved data that is not displayed as document content."))
                }
            }
        }
        .accessibilityIdentifier("any-native-history-preview")
        .anyNativeScreenTitle(AnyNativeDocumentCopy.text("Saved version"))
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                Button(action: closeHistory) { AnyNativeBarIcon(.X24.close) }
                    .accessibilityLabel(AnyNativeDocumentCopy.text("Close"))
                    .accessibilityIdentifier("any-native-history-close")
            }
        }
        .task(id: version) { await presentation.showVersion(version) }
        .onDisappear { presentation.closeVersion(version) }
    }
}

@ViewBuilder
private func historyBlock(_ block: AnyEditorBlock) -> some View {
    let textTypes: Set<String> = ["paragraph", "heading", "quote", "code", "list_item", "check_list_item"]
    VStack(alignment: .leading, spacing: 4) {
        if !textTypes.contains(block.type) {
            AnytypeText(AnyNativeDocumentCopy.text("Block without a preview: \(block.type)"), style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
        }
        if !block.text.isEmpty {
            AnytypeText(block.text, style: historyStyle(block))
                .foregroundStyle(Color.Text.primary)
                .textSelection(.enabled)
        } else if textTypes.contains(block.type) {
            AnytypeText(AnyNativeDocumentCopy.text("Empty text block"), style: .bodyRegular)
                .foregroundStyle(Color.Text.tertiary)
        }
    }
    .frame(maxWidth: .infinity, alignment: .leading)
    .padding(.horizontal, 20)
    .padding(.vertical, 4)
    .accessibilityIdentifier("any-native-history-block-" + block.id)
}

/// The same faces as the live editor in AnyNativeTextTypography.
private func historyStyle(_ block: AnyEditorBlock) -> AnytypeFont {
    switch block.type {
    case "heading": .heading
    case "code": .codeBlock
    default: .bodyRegular
    }
}

private func historyDate(_ timestamp: Int64) -> String {
    // Untrusted author clocks never control native order or data admission.
    guard (0...253_402_300_799).contains(timestamp) else {
        return AnyNativeDocumentCopy.text("Author date unavailable")
    }
    return Date(timeIntervalSince1970: TimeInterval(timestamp)).formatted(date: .abbreviated, time: .shortened)
}

private func historyProblem(_ problem: AnyNativeHistoryProblem) -> some View {
    let text: String
    switch problem {
    case .unavailable:
        text = AnyNativeDocumentCopy.text("Version history is unavailable in the active engine")
    case .versionNotFound:
        text = AnyNativeDocumentCopy.text("This version is unavailable on this device")
    case .truncated:
        text = AnyNativeDocumentCopy.text("Earlier changes needed for this version are unavailable on this device")
    case .viewTooLarge:
        text = AnyNativeDocumentCopy.text("This version is too large to preview")
    case .paginationLimit:
        text = AnyNativeDocumentCopy.text("This view reached its version limit. More versions may exist.")
    case .paginationChanged:
        text = AnyNativeDocumentCopy.text("The version list changed while loading. Refresh to try again.")
    case .accessChanged:
        text = AnyNativeDocumentCopy.text("History is no longer active. Close and reopen it to check current access.")
    case .malformed:
        text = AnyNativeDocumentCopy.text("The returned version data cannot be displayed")
    case .failed:
        text = AnyNativeDocumentCopy.text("Version history could not be loaded")
    }
    return AnyNativeEmptyState(text, isError: true)
}
#endif
