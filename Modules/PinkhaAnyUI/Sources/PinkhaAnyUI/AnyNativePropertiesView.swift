#if canImport(UIKit) && canImport(SwiftUI)
import Foundation
import SwiftUI
import PinkhaKit
import PinkhaAnyEngine
import PinkhaAnyIntegration
import PinkhaAnyHost
import PinkhaTorahPresentation
import TorahInspectorCore
import TorahInspectorUI

private struct AnyNativeImportedPropertiesReadIdentity: Hashable {
    let sourceID: UUID?
    let mountedOwnerID: UUID
    let propertiesID: UUID?
}

private struct AnyPropertyValueSelection: Identifiable {
    var id: AnyNativePropertyKey { row.id }
    let snapshot: AnyNativePropertySnapshot
    let row: AnyNativePropertyRow
    let text: String
}

public struct AnyNativePropertiesView: View {
    @Bindable private var presentation: AnyDocumentPresentation
    @State private var model: AnyNativePropertyPresentation
    @State private var importedProperties = AnyNativeImportedPropertiesPresentation()
    @Environment(\.anyNativeImportedPropertiesSource) private var importedSource
    @Environment(\.anyNativeImportedPropertiesResolver) private var importedResolver
    @State private var editing: AnyPropertyValueSelection?
    @State private var showsCustomization = false
    @State private var propertyChildReservation = AnyNativePropertyChildReservation()
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    public init(presentation: AnyDocumentPresentation) {
        self.presentation = presentation
        _model = State(initialValue: AnyNativePropertyPresentation(document: presentation,
                                                                  store: presentation.propertyStore))
    }

    public var body: some View {
        NavigationStack {
            List {
                if model.isLoading && model.snapshot == nil { ProgressView() }
                if let snapshot = model.snapshot {
                    Section(AnyUIErrorText.text("סוג המסמך", "Document type")) {
                        Picker(AnyUIErrorText.text("סוג", "Type"),
                               selection: Binding(get: { snapshot.currentTypeID },
                                                  set: { id in Task { await model.setType(id) } })) {
                            if !snapshot.catalog.selectableDocumentTypes.contains(where: { $0.id == snapshot.currentTypeID }) {
                                Text(snapshot.catalog.types.first(where: { $0.id == snapshot.currentTypeID })?.name ??
                                     AnyUIErrorText.text("הסוג הנוכחי", "Current type"))
                                    .tag(snapshot.currentTypeID)
                            }
                            ForEach(snapshot.catalog.selectableDocumentTypes) { type in
                                Text(type.name).tag(type.id)
                            }
                        }
                        .disabled(!model.canWrite)
                        .accessibilityIdentifier("any-native-property-type")
                        .accessibilityValue(Text(snapshot.catalog.types.first(where: { $0.id == snapshot.currentTypeID })?.name ?? snapshot.currentTypeID))
                    }
                    if let source = snapshot.bookmarkSourceRow, let url = snapshot.bookmarkSourceURL {
                        Section(AnyUIErrorText.text("סימנייה", "Bookmark")) {
                            Link(destination: url) {
                                Label(AnyUIErrorText.text("פתיחת האתר", "Open website"),
                                      systemImage: "arrow.up.right.square")
                            }
                            .disabled(!presentation.isMounted || !canPresentPropertyChild || model.needsReview)
                            .accessibilityIdentifier("any-native-bookmark-open-source")
                            .accessibilityValue(Text(source.value?.string ?? ""))
                        }
                    }
                    if !model.visibleRows.isEmpty {
                        Section(AnyUIErrorText.text("מאפייני המסמך", "Document properties")) {
                            ForEach(model.visibleRows) { row in propertyRow(row, snapshot: snapshot) }
                        }
                    }
                }
                if model.derivedIsVisible(.sources) {
                    propertySection(.references, items: presentation.torah.documentPropertyProjection.sources)
                }
                if model.derivedIsVisible(.topics) {
                    propertySection(.topics, items: presentation.torah.documentPropertyProjection.topics)
                }
                if model.derivedIsVisible(.words) {
                    propertySection(.words, items: presentation.torah.documentPropertyProjection.words)
                }
                if let native = presentation.nativeProperties, !native.readiness.complete {
                    Section { Text(AnyUIErrorText.incompleteIndex).font(.footnote).foregroundStyle(.secondary) }
                }
                if model.needsReview {
                    Section {
                        Text(AnyUIErrorText.text("בדוק את הערכים הנוכחיים לפני שינוי נוסף.", "Review the current values before making another change."))
                        Button(AnyUIErrorText.text("טעינת הערכים הנוכחיים", "Review current values")) {
                            Task { await model.load(reviewCurrent: true) }
                        }.accessibilityIdentifier("any-native-property-review")
                    }
                }
                if importedProperties.isLoading || importedProperties.snapshot != nil || importedProperties.failed {
                    importedPropertySection
                }
                if model.isSaving { ProgressView(AnyUIErrorText.text("שומר…", "Saving…")) }
            }
            .navigationTitle(AnyUIErrorText.text("מאפיינים", "Properties"))
            .accessibilityIdentifier("any-native-properties-list")
            .refreshable {
                await model.load(reviewCurrent: true)
                await importedProperties.load()
            }
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Menu {
                        Button(AnyUIErrorText.text("בחירת המאפיינים המוצגים", "Choose visible properties"),
                               systemImage: "slider.horizontal.3") {
                            guard reservePropertyChild() != nil else { return }
                            showsCustomization = true
                        }
                            .disabled(!canPresentPropertyChild)
                            .accessibilityIdentifier("any-native-property-customize")
                        Button(AnyUIErrorText.text("ביטול שינוי במאפיינים", "Undo property change"),
                               systemImage: "arrow.uturn.backward") { Task { await model.undoLastChange() } }
                            .disabled(!model.canUndo)
                    } label: { Image(systemName: "ellipsis.circle") }
                        .accessibilityIdentifier("any-native-property-menu")
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(AnyUIErrorText.text("סיום", "Done")) { dismiss() }
                        .accessibilityIdentifier("any-native-property-close")
                }
            }
            .modifier(AnyTorahInspectorLayer(session: presentation.torah, host: .properties,
                onInspectorDismissed: { [ownerID = presentation.mountedOwnerID,
                                        propertiesID = presentation.propertiesPresentationID] in
                    releasePropertyChildIfAbsent(in: propertiesID)
                    presentation.ownedPresentationDidDismiss(.propertyInspector, ownerID: ownerID)
                }, onSearchDismissed: { [ownerID = presentation.mountedOwnerID,
                                        propertiesID = presentation.propertiesPresentationID] in
                    releasePropertyChildIfAbsent(in: propertiesID)
                    presentation.ownedPresentationDidDismiss(.propertySearch, ownerID: ownerID)
                }))
            .sheet(isPresented: Binding(get: { presentation.sourceDocumentsTitle != nil },
                set: { [propertiesID = presentation.propertiesPresentationID] shown in
                    guard propertiesID == presentation.propertiesPresentationID else { return }
                    if !shown { presentation.sourceDocumentsTitle = nil }
                }),
                onDismiss: { [ownerID = presentation.mountedOwnerID,
                              propertiesID = presentation.propertiesPresentationID] in
                    releasePropertyChildIfAbsent(in: propertiesID)
                    presentation.ownedPresentationDidDismiss(.sourceDocuments, ownerID: ownerID)
                }) {
                NavigationStack {
                    List(presentation.sourceDocuments) { item in
                        Button {
                            presentation.requestOpenObject(item.objectID, blockID: item.blockID)
                        } label: {
                            Label(item.title.isEmpty ? AnyUIErrorText.text("ללא כותרת", "Untitled") : item.title,
                                  systemImage: item.kind == .note ? "note.text" : "doc.text")
                        }
                        .accessibilityIdentifier("any-native-related-document-" + item.objectID)
                    }
                    .accessibilityIdentifier("any-native-related-documents-list")
                    .navigationTitle(presentation.sourceDocumentsTitle ?? "")
                    .toolbar { ToolbarItem(placement: .confirmationAction) {
                        Button(AnyUIErrorText.text("סיום", "Done")) { [propertiesID = presentation.propertiesPresentationID] in
                            guard propertiesID == presentation.propertiesPresentationID else { return }
                            presentation.sourceDocumentsTitle = nil
                        }
                    }}
                }
            }
            .sheet(item: $editing,
                   onDismiss: { [propertiesID = presentation.propertiesPresentationID] in
                       releasePropertyChildIfAbsent(in: propertiesID)
                   }) { selection in
                AnyNativePropertyValueEditor(model: model, selection: selection)
            }
            .sheet(isPresented: $showsCustomization,
                   onDismiss: { [propertiesID = presentation.propertiesPresentationID] in
                       releasePropertyChildIfAbsent(in: propertiesID)
                   }) { customization }
            .alert(AnyUIErrorText.text("מאפיינים", "Properties"),
                   isPresented: Binding(get: { model.message != nil }, set: { if !$0 { model.message = nil } })) {
                Button(AnyUIErrorText.text("אישור", "OK"), role: .cancel) { model.message = nil }
            } message: { Text(model.message ?? "") }
            .task { model.activate(); await model.load() }
            .task(id: importedReadIdentity) {
                importedProperties.deactivate()
                guard let source = importedReadSource else { return }
                importedProperties.activate(source)
                await importedProperties.load()
            }
            .onChange(of: presentation.isMounted) { _, mounted in
                if !mounted { importedProperties.deactivate() }
            }
            .onAppear { presentation.torah.activatePresentationHost(.properties) }
            .onChange(of: presentation.torah.isInspectorPending) { _, pending in
                if !pending {
                    releasePropertyChildIfAbsent(in: presentation.propertiesPresentationID)
                }
            }
            .onDisappear {
                // Owned child sheets keep this document policy alive.
                if !presentation.showsProperties {
                    propertyChildReservation.retire()
                    model.deactivate()
                    importedProperties.deactivate()
                    presentation.torah.dismissPropertiesPresentation()
                }
            }
        }
    }

    private var importedReadSource: AnyNativeImportedPropertiesSource? {
        importedSource ?? importedResolver?.source(for: presentation)
    }

    private var importedReadIdentity: AnyNativeImportedPropertiesReadIdentity {
        .init(sourceID: importedReadSource?.id, mountedOwnerID: presentation.mountedOwnerID,
              propertiesID: presentation.propertiesPresentationID)
    }

    private var importedPropertySection: some View {
        Section {
            if importedProperties.isLoading {
                ProgressView()
                    .accessibilityIdentifier("any-native-imported-properties-loading")
            } else if let snapshot = importedProperties.snapshot {
                ForEach(snapshot.values) { value in
                    LabeledContent(
                        AnyNativeImportedPropertyDisplay.title(value.role, locale: locale),
                        value: AnyNativeImportedPropertyDisplay.value(value.originalValue, locale: locale))
                        .accessibilityIdentifier("any-native-imported-property-" + value.id)
                }
            } else if importedProperties.failed {
                Text(AnyNativeImportedPropertyDisplay.text(
                    "לא ניתן לטעון את הערכים שנקלטו בייבוא.",
                    "The original imported values could not be loaded.", locale: locale))
                Button(AnyNativeImportedPropertyDisplay.text("ניסיון נוסף", "Retry", locale: locale)) {
                    Task { await importedProperties.load() }
                }.accessibilityIdentifier("any-native-imported-properties-retry")
            }
        } header: {
            Text(AnyNativeImportedPropertyDisplay.text(
                "ערכים שנקלטו בייבוא", "Original imported values", locale: locale))
        } footer: {
            Text(AnyNativeImportedPropertyDisplay.text(
                "הערכים שנקלטו מהמסמך המקורי, לקריאה בלבד.",
                "Values captured from the original document, read-only.", locale: locale))
        }
        .accessibilityIdentifier("any-native-imported-properties-section")
    }

    private var canPresentPropertyChild: Bool {
        guard let propertiesID = presentation.propertiesPresentationID else { return false }
        return AnyNativeDocumentNavigation.canBeginOwnedPresentation(
            isReserved: propertyChildReservation.isReserved(in: propertiesID),
            hasInspector: presentation.torah.selection != nil || presentation.torah.isInspectorPending,
            hasSearch: presentation.torah.isSearchPresented,
            hasNativeChild: presentation.sourceDocumentsTitle != nil || editing != nil || showsCustomization,
            isNavigating: presentation.isNavigating)
    }

    private func reservePropertyChild() -> UUID? {
        guard let propertiesID = presentation.propertiesPresentationID,
              canPresentPropertyChild else { return nil }
        return propertyChildReservation.reserve(in: propertiesID)
    }

    private func releasePropertyChildIfAbsent(in propertiesID: UUID?) {
        guard presentation.torah.selection == nil, !presentation.torah.isSearchPresented,
              !presentation.torah.isInspectorPending,
              presentation.sourceDocumentsTitle == nil, editing == nil, !showsCustomization else { return }
        propertyChildReservation.release(in: propertiesID, current: presentation.propertiesPresentationID)
    }

    @ViewBuilder private func propertyRow(_ row: AnyNativePropertyRow,
                                          snapshot: AnyNativePropertySnapshot) -> some View {
        if row.isReadOnly {
            LabeledContent(row.definition.name) {
                Text(display(row)).foregroundStyle(.secondary).lineLimit(3)
            }
        } else {
            Button {
                do {
                    let text = try AnyNativePropertyValueCodec.text(row.value, kind: row.definition.kind)
                    guard reservePropertyChild() != nil else { return }
                    editing = .init(snapshot: snapshot, row: row,
                        text: text)
                } catch { model.message = AnyUIErrorText.describe(error) }
            } label: {
                HStack(alignment: .top) {
                    Text(row.definition.name).foregroundStyle(.primary)
                    Spacer()
                    Text(display(row)).foregroundStyle(.secondary).lineLimit(3).multilineTextAlignment(.trailing)
                    Image(systemName: "chevron.forward").font(.caption).foregroundStyle(.tertiary)
                }
            }
            .disabled(!model.canWrite || !canPresentPropertyChild)
            .accessibilityIdentifier(row.id.ownerID == "any" && row.id.propertyID == "name"
                ? "any-native-property-name" : "any-native-property-" + row.id.visibilityKey)
            .accessibilityValue(Text(display(row)))
        }
    }

    private func display(_ row: AnyNativePropertyRow) -> String {
        guard let value = row.value else { return AnyUIErrorText.text("ללא ערך", "No value") }
        if let boolean = value.bool {
            return boolean ? AnyUIErrorText.text("כן", "Yes") : AnyUIErrorText.text("לא", "No")
        }
        return (try? AnyNativePropertyValueCodec.text(value, kind: row.definition.kind)) ??
            AnyUIErrorText.text("ערך שמור", "Stored value")
    }

    private var customization: some View {
        NavigationStack {
            List {
                Section(AnyUIErrorText.text("מקורות", "Sources")) {
                    derivedToggle(.sources, title: TorahEditorSession.SearchScope.references.title)
                    derivedToggle(.topics, title: TorahEditorSession.SearchScope.topics.title)
                    derivedToggle(.words, title: TorahEditorSession.SearchScope.words.title)
                }
                if let snapshot = model.snapshot {
                    Section(AnyUIErrorText.text("מאפיינים מוצגים", "Visible properties")) {
                        ForEach(snapshot.rows) { row in
                            Toggle(row.definition.name, isOn: Binding(get: { row.isVisible }, set: { visible in
                                Task { await model.setVisibility(.init(property: row.id), visible: visible) }
                            })).disabled(!model.canWrite)
                                .accessibilityIdentifier(row.id.ownerID == "any" && row.id.propertyID == "name"
                                    ? "any-native-property-visibility-name" : "any-native-property-visibility-" + row.id.visibilityKey)
                        }
                    }
                }
                if !model.attachableCollections.isEmpty {
                    Section(AnyUIErrorText.text("הוספת קבוצת מאפיינים", "Add property collection")) {
                        ForEach(model.attachableCollections) { collection in
                            Button(collection.name, systemImage: "plus.circle") {
                                Task { await model.setCollection(collection.id, attached: true) }
                            }.disabled(!model.canWrite)
                        }
                    }
                }
                if !model.removableCollections.isEmpty {
                    Section(AnyUIErrorText.text("קבוצות מאפיינים מחוברות", "Attached property collections")) {
                        ForEach(model.removableCollections) { collection in
                            HStack {
                                Text(collection.name)
                                Spacer()
                                Button(role: .destructive) {
                                    Task { await model.setCollection(collection.id, attached: false) }
                                } label: { Image(systemName: "minus.circle") }
                                    .accessibilityLabel(AnyUIErrorText.text("ניתוק", "Detach") + " " + collection.name)
                                    .disabled(!model.canWrite)
                            }
                        }
                    }
                }
                if model.isSaving { ProgressView() }
                if let message = model.message { Text(message).font(.footnote).foregroundStyle(.secondary) }
            }
            .accessibilityIdentifier("any-native-property-customization-list")
            .navigationTitle(AnyUIErrorText.text("בחירת מאפיינים", "Choose properties"))
            .toolbar { ToolbarItem(placement: .confirmationAction) {
                Button(AnyUIErrorText.text("סיום", "Done")) { showsCustomization = false }
                    .accessibilityIdentifier("any-native-property-customization-close")
            }}
        }
    }

    private func derivedToggle(_ field: AnyNativePropertyVisibilityKey.DerivedField, title: String) -> some View {
        Toggle(title, isOn: Binding(get: { model.derivedIsVisible(field) }, set: { visible in
            Task { await model.setVisibility(.init(derived: field), visible: visible) }
        })).disabled(!model.canWrite)
    }

    @ViewBuilder private func propertySection(_ scope: TorahEditorSession.SearchScope,
                                              items: [TorahAssociationItem]) -> some View {
        Section(scope.title) {
            ForEach(items) { item in
                HStack {
                    Text(TorahAssociationDisplayFormatter.label(for: item, locale: locale))
                    Spacer()
                    Menu {
                        if presentation.torah.canOpenAssociation(item) {
                            Button(AnyUIErrorText.text("פתיחת מקור", "Open source")) {
                                guard let propertiesID = reservePropertyChild() else { return }
                                presentation.torah.openDocumentAssociation(item)
                                releasePropertyChildIfAbsent(in: propertiesID)
                            }.disabled(!canPresentPropertyChild)
                        }
                        Button(AnyUIErrorText.text("מסמכים מקושרים", "Related documents")) {
                            guard let propertiesID = reservePropertyChild() else { return }
                            if case nil = presentation.requestSourceDocuments(with: item, onFinish: {
                                releasePropertyChildIfAbsent(in: propertiesID)
                            }) {
                                releasePropertyChildIfAbsent(in: propertiesID)
                            }
                        }.disabled(!canPresentPropertyChild)
                        Button(AnyUIErrorText.text("הסרת קישור", "Unlink"), role: .destructive) {
                            Task {
                                do {
                                    _ = try await presentation.torah.unlinkAssociation(
                                        item, from: presentation.torah.documentAssociationContext)
                                } catch {
                                    // Keep the shared session's localized failure
                                    // and supply visible feedback if it has none.
                                    if presentation.torah.message == nil {
                                        presentation.torah.message = AnyUIErrorText.describe(error)
                                    }
                                }
                            }
                        }.disabled(!presentation.canMutate)
                    } label: { Image(systemName: "ellipsis.circle") }
                        .accessibilityIdentifier("any-native-derived-actions-\(item.id)")
                        .accessibilityLabel(Text(verbatim: AnyUIErrorText.text("פעולות עבור ", "Actions for ")
                            + TorahAssociationDisplayFormatter.label(for: item, locale: locale)))
                }
            }
            Button {
                guard let propertiesID = reservePropertyChild() else { return }
                presentation.torah.presentSearch(scope: .document, initialCategory: scope, host: .properties)
                releasePropertyChildIfAbsent(in: propertiesID)
            } label: { Label(AnyUIErrorText.text("הוספה", "Add"), systemImage: "plus") }
                .disabled(!presentation.canMutate || !canPresentPropertyChild)
        }
    }
}

private struct AnyNativePropertyValueEditor: View {
    @Bindable var model: AnyNativePropertyPresentation
    let selection: AnyPropertyValueSelection
    @State private var text: String
    @Environment(\.dismiss) private var dismiss
    @FocusState private var focused: Bool

    init(model: AnyNativePropertyPresentation, selection: AnyPropertyValueSelection) {
        self.model = model; self.selection = selection
        _text = State(initialValue: selection.text)
    }

    var body: some View {
        NavigationStack {
            Form {
                Section(selection.row.definition.name) {
                    switch selection.row.definition.kind {
                    case .boolean:
                        Toggle(selection.row.definition.name,
                               isOn: Binding(get: { text == "true" }, set: { text = $0 ? "true" : "false" }))
                    case .array, .object:
                        TextEditor(text: $text).font(.system(.body, design: .monospaced))
                            .frame(minHeight: 220).focused($focused)
                            .accessibilityIdentifier("any-native-property-value-input")
                        Text(AnyUIErrorText.text("נתונים מובנים בפורמט JSON", "Structured data in JSON format"))
                            .font(.caption).foregroundStyle(.secondary)
                    default:
                        TextField(selection.row.definition.name, text: $text, axis: .vertical)
                            .focused($focused)
                            .textInputAutocapitalization(.never)
                            .autocorrectionDisabled(selection.row.definition.kind != .string)
                            .accessibilityIdentifier("any-native-property-value-input")
                    }
                }
                if selection.row.definition.kind == .datetime {
                    Section {
                        Text(AnyUIErrorText.text("תאריך ושעה בפורמט ISO 8601, כולל אזור זמן.",
                                                "Use an ISO 8601 date and time, including its time zone."))
                            .font(.footnote).foregroundStyle(.secondary)
                        Button(AnyUIErrorText.text("התאריך והשעה הנוכחיים", "Use current date and time")) {
                            text = ISO8601DateFormatter().string(from: Date())
                        }
                    }
                }
                if let message = model.message {
                    Text(message).font(.footnote).foregroundStyle(.secondary)
                }
                if model.needsReview {
                    Button(AnyUIErrorText.text("בדיקת הערכים הנוכחיים", "Review current values")) {
                        Task { await model.load(reviewCurrent: true); dismiss() }
                    }
                }
                if selection.row.value != nil {
                    Button(AnyUIErrorText.text("ניקוי הערך", "Clear value"), role: .destructive) {
                        Task {
                            if await model.clearValue(snapshot: selection.snapshot, row: selection.row) { dismiss() }
                        }
                    }.disabled(!model.canWrite)
                }
            }
            .navigationTitle(selection.row.definition.name)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(AnyUIErrorText.text("ביטול", "Cancel")) { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(AnyUIErrorText.text("שמירה", "Save")) {
                        Task {
                            if await model.setValue(snapshot: selection.snapshot, row: selection.row, text: text) { dismiss() }
                        }
                    }.disabled(!model.canWrite || text.utf8.count > 131_072)
                        .accessibilityIdentifier("any-native-property-save")
                }
            }
            .task { focused = true }
        }
    }
}
#endif
