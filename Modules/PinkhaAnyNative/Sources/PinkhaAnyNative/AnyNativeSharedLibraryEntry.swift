#if canImport(UIKit)
import Foundation
import SwiftUI
import PinkhaAnyHost
import PinkhaAnyUI

/// An experimental entry in the existing library. The current Pinkha Any-native
/// view owns editing, history, lifetime and writer CAS; it is distinct from
/// the historical Anytype EditorPage renderer.
@MainActor
struct AnyNativeSharedLibraryEntry: View {
    let workspace: AnyNativeManagedWorkspace
    let library: AnyLibraryPresentation
    @State private var visible = false
    @State private var editorMount: AnyNativeManagedDocumentMount?

    var body: some View {
        Button {
            visible = true
        } label: {
            Label(AnyUIErrorText.text("מסמכים משותפים", "Shared documents"), systemImage: "doc.on.doc")
        }
        .disabled(!library.isReady)
        .accessibilityIdentifier("any-managed-library")
        .sheet(isPresented: $visible, onDismiss: {
            editorMount?.requestClose()
            editorMount = nil
        }) {
            SharedDocuments(workspace: workspace, library: library, editorMount: $editorMount)
        }
    }
}

@MainActor
private struct SharedDocuments: View {
    struct Creation {
        let id = UUID()
        let title: String
        let paragraph: String
    }
    let workspace: AnyNativeManagedWorkspace
    let library: AnyLibraryPresentation
    @Environment(\.dismiss) private var dismiss
    @State private var documents: [AnyManagedWorkspaceDocument] = []
    @State private var cursor: String?
    @State private var title = ""
    @State private var paragraph = ""
    @State private var confirmsStorage = false
    @State private var pending: Creation?
    @Binding var editorMount: AnyNativeManagedDocumentMount?
    @State private var showingEditor = false
    @State private var busy = false
    @State private var failure: String?

    var body: some View {
        NavigationStack {
            List {
                Section {
                    ForEach(documents) { document in
                        Button(document.title.isEmpty ? AnyUIErrorText.text("ללא כותרת", "Untitled") : document.title) {
                            Task { await open(document.id) }
                        }
                        .accessibilityIdentifier("any-managed-document-row")
                    }
                    if cursor != nil {
                        Button(AnyUIErrorText.text("עוד מסמכים", "More documents")) {
                            Task { await load(next: true) }
                        }
                    }
                }
                Section(AnyUIErrorText.text("יצירת מסמך משותף", "Create a shared document")) {
                    TextField(AnyUIErrorText.text("כותרת", "Title"), text: $title)
                        .disabled(pending != nil).accessibilityIdentifier("any-managed-title")
                    TextField(AnyUIErrorText.text("פסקה ראשונה", "First paragraph"), text: $paragraph, axis: .vertical)
                        .disabled(pending != nil).accessibilityIdentifier("any-managed-paragraph")
                    Toggle(AnyUIErrorText.text("אני מסכים לכך שהשרת יוכל לקרוא את תוכן המסמך",
                                               "I agree that the server can read this document"), isOn: $confirmsStorage)
                        .accessibilityIdentifier("any-managed-plaintext-consent")
                    Button(pending == nil ? AnyUIErrorText.text("יצירה", "Create") : AnyUIErrorText.text("ניסיון חוזר", "Retry")) {
                        Task { await create() }
                    }
                    .disabled(!confirmsStorage || title.isEmpty || title.utf8.count > 512 || paragraph.utf8.count > 65_536)
                    .accessibilityIdentifier("any-managed-create")
                }
                if let failure { Text(failure).accessibilityIdentifier("any-managed-error") }
            }
            .disabled(busy)
            .navigationTitle(AnyUIErrorText.text("מסמכים משותפים", "Shared documents"))
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(AnyUIErrorText.text("סגירה", "Close")) { dismiss() }.disabled(busy)
                }
                ToolbarItem(placement: .primaryAction) {
                    Button(AnyUIErrorText.text("רענון", "Refresh"), systemImage: "arrow.clockwise") {
                        Task { await load(next: false) }
                    }.disabled(busy)
                }
            }
            .navigationDestination(isPresented: $showingEditor) {
                if let editorMount, workspace.isCurrent {
                    AnyNativeManagedDocumentView(mount: editorMount)
                }
            }
            .task { await load(next: false) }
            .onChange(of: showingEditor) { _, presented in
                if !presented {
                    editorMount?.requestClose()
                    editorMount = nil
                }
            }
        }
        .interactiveDismissDisabled(busy)
    }

    func load(next: Bool) async {
        guard !busy else { return }
        busy = true
        defer { busy = false }
        do {
            let page = try await workspace.list(after: next ? cursor : nil)
            documents = next ? documents + page.documents : page.documents
            cursor = page.nextCursor
            failure = nil
        } catch { failure = AnyUIErrorText.describe(error) }
    }

    func open(_ id: String) async {
        guard !busy else { return }
        busy = true
        defer { busy = false }
        do {
            try await workspace.validate()
            await editorMount?.closeAndDrain()
            editorMount = try await AnyNativeManagedDocumentMount.open(
                workspace: workspace, library: library, objectID: id)
            showingEditor = true
            failure = nil
        } catch { failure = AnyUIErrorText.describe(error) }
    }

    func create() async {
        guard !busy, confirmsStorage else { return }
        busy = true
        let intent = pending ?? Creation(title: title, paragraph: paragraph)
        pending = intent
        defer { busy = false }
        do {
            let result = try await workspace.create(creationID: intent.id, title: intent.title, initialParagraph: intent.paragraph)
            pending = nil
            confirmsStorage = false
            title = ""
            paragraph = ""
            let page = try await workspace.list()
            documents = page.documents
            cursor = page.nextCursor
            await editorMount?.closeAndDrain()
            editorMount = try await AnyNativeManagedDocumentMount.open(
                workspace: workspace, library: library, objectID: result.objectID,
                expectedLogicalID: result.creationID)
            showingEditor = true
            failure = nil
        } catch { failure = AnyUIErrorText.describe(error) }
    }
}
#endif
