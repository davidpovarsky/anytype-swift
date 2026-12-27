#if canImport(UIKit) && canImport(SwiftUI)
import Foundation
import SwiftUI
import DesignKit
import Assets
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
            AnyNativePlainList {
                if model.isLoading && model.snapshot == nil { AnyNativeLoading() }
                if let snapshot = model.snapshot {
                    AnyNativeSection {
                        // The picker keeps its menu; only its row follows the original property row.
                        Picker(selection: Binding(get: { snapshot.currentTypeID },
                                                  set: { id in Task { await model.setType(id) } })) {
                            if !snapshot.catalog.selectableDocumentTypes.contains(where: { $0.id == snapshot.currentTypeID }) {
                                Text(snapshot.catalog.types.first(where: { $0.id == snapshot.currentTypeID }).map(AnyNativeDisplayName.type) ??
                                     AnyNativeDocumentCopy.text("Current type"))
                                    .tag(snapshot.currentTypeID)
                            }
                            ForEach(snapshot.catalog.selectableDocumentTypes) { type in
                                Text(AnyNativeDisplayName.type(type)).tag(type.id)
                            }
                        } label: {
                            AnytypeText(AnyNativeDocumentCopy.text("Document type"), style: .relation1Regular)
                                .foregroundStyle(Color.Text.secondary)
                        }
                        .pickerStyle(.menu)
                        .tint(Color.Text.primary)
                        .frame(minHeight: 48)
                        .anyNativeDivider()
                        .padding(.horizontal, 16)
                        .disabled(!model.canWrite)
                        .accessibilityIdentifier("any-native-property-type")
                        .accessibilityValue(Text(AnyNativeDisplayName.type(snapshot.catalog.types.first(where: { $0.id == snapshot.currentTypeID }))))
                    }
                    if let source = snapshot.bookmarkSourceRow, let url = snapshot.bookmarkSourceURL {
                        AnyNativeSection(AnyNativeDocumentCopy.text("Bookmark")) {
                            Link(destination: url) {
                                AnyNativeRow(AnyNativeDocumentCopy.text("Open website"), icon: .X24.web)
                            }
                            .buttonStyle(.plain)
                            .disabled(!presentation.isMounted || !canPresentPropertyChild || model.needsReview)
                            .accessibilityIdentifier("any-native-bookmark-open-source")
                            .accessibilityValue(Text(source.value?.string ?? ""))
                        }
                    }
                    if !model.visibleRows.isEmpty {
                        AnyNativeSection(AnyNativeDocumentCopy.text("Document properties")) {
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
                    AnyNativeNote(AnyUIErrorText.incompleteIndex)
                }
                if model.needsReview {
                    AnyNativeSection {
                        AnyNativeNote(AnyNativeDocumentCopy.text("Current values need review"), color: .Text.primary)
                        StandardButton(AnyNativeDocumentCopy.text("Review current values"), style: .secondarySmall) {
                            Task { await model.load(reviewCurrent: true) }
                        }.padding(.horizontal, 16).accessibilityIdentifier("any-native-property-review")
                    }
                }
                if importedProperties.isLoading || importedProperties.snapshot != nil || importedProperties.failed {
                    importedPropertySection
                }
                if model.isSaving { AnyNativeLoading(AnyNativeDocumentCopy.text("Saving…")) }
            }
            .anyNativeScreenTitle(AnyNativeDocumentCopy.text("Properties"))
            .accessibilityIdentifier("any-native-properties-list")
            .refreshable {
                await model.load(reviewCurrent: true)
                await importedProperties.load()
            }
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Menu {
                        Button(AnyNativeDocumentCopy.text("Choose visible properties"),
                               systemImage: "slider.horizontal.3") {
                            guard reservePropertyChild() != nil else { return }
                            showsCustomization = true
                        }
                            .disabled(!canPresentPropertyChild)
                            .accessibilityIdentifier("any-native-property-customize")
                        Button(AnyNativeDocumentCopy.text("Undo property change"),
                               systemImage: "arrow.uturn.backward") { Task { await model.undoLastChange() } }
                            .disabled(!model.canUndo)
                    } label: { AnyNativeBarIcon(.X24.more) }
                        .accessibilityLabel(AnyNativeDocumentCopy.text("Document actions"))
                        .accessibilityIdentifier("any-native-property-menu")
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button { dismiss() } label: { AnyNativeBarText(AnyNativeDocumentCopy.text("Done")) }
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
                    AnyNativePlainList {
                        ForEach(presentation.sourceDocuments) { item in
                            Button {
                                presentation.requestOpenObject(item.objectID, blockID: item.blockID)
                            } label: {
                                AnyNativeObjectRow(item.title.isEmpty ? AnyNativeDocumentCopy.text("Untitled") : item.title,
                                                   icon: .CustomIcons.document)
                            }
                            .buttonStyle(.plain)
                            .accessibilityIdentifier("any-native-related-document-" + item.objectID)
                        }
                    }
                    .accessibilityIdentifier("any-native-related-documents-list")
                    .anyNativeScreenTitle(presentation.sourceDocumentsTitle ?? "")
                    .toolbar { ToolbarItem(placement: .topBarTrailing) {
                        Button { [propertiesID = presentation.propertiesPresentationID] in
                            guard propertiesID == presentation.propertiesPresentationID else { return }
                            presentation.sourceDocumentsTitle = nil
                        } label: { AnyNativeBarText(AnyNativeDocumentCopy.text("Done")) }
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
            .alert(AnyNativeDocumentCopy.text("Properties"),
                   isPresented: Binding(get: { model.message != nil }, set: { if !$0 { model.message = nil } })) {
                Button(AnyNativeDocumentCopy.text("OK"), role: .cancel) { model.message = nil }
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
        AnyNativeSection(AnyNativeImportedPropertyDisplay.text("Original imported values · Read only", locale: locale)) {
            if importedProperties.isLoading {
                AnyNativeLoading()
                    .accessibilityIdentifier("any-native-imported-properties-loading")
            } else if let snapshot = importedProperties.snapshot {
                ForEach(snapshot.values) { value in
                    AnyNativeValueRow(
                        AnyNativeImportedPropertyDisplay.title(value.role, locale: locale),
                        value: AnyNativeImportedPropertyDisplay.value(value, locale: locale))
                        .accessibilityElement(children: .combine)
                        .accessibilityIdentifier("any-native-imported-property-" + value.id)
                }
            } else if importedProperties.failed {
                AnyNativeNote(AnyNativeImportedPropertyDisplay.text("The original imported values could not be loaded.", locale: locale))
                StandardButton(AnyNativeImportedPropertyDisplay.text("Retry", locale: locale), style: .secondarySmall) {
                    Task { await importedProperties.load() }
                }.padding(.horizontal, 16).accessibilityIdentifier("any-native-imported-properties-retry")
            }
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
            AnyNativeValueRow(AnyNativeDisplayName.title(row.definition), value: display(row, in: snapshot), isPlaceholder: row.value == nil)
        } else {
            Button {
                do {
                    let text = try AnyNativePropertyValueCodec.text(row.value, kind: row.definition.kind)
                    guard reservePropertyChild() != nil else { return }
                    editing = .init(snapshot: snapshot, row: row,
                        text: text)
                } catch { model.message = AnyUIErrorText.describe(error) }
            } label: {
                AnyNativeValueRow(AnyNativeDisplayName.title(row.definition), value: display(row, in: snapshot), isPlaceholder: row.value == nil)
            }
            .buttonStyle(.plain)
            .disabled(!model.canWrite || !canPresentPropertyChild)
            .accessibilityIdentifier(row.id.ownerID == "any" && row.id.propertyID == "name"
                ? "any-native-property-name" : "any-native-property-" + row.id.visibilityKey)
            .accessibilityValue(Text(display(row, in: snapshot)))
        }
    }

    private func display(_ row: AnyNativePropertyRow, in snapshot: AnyNativePropertySnapshot) -> String {
        guard let value = row.value else { return AnyNativeDocumentCopy.text("No value") }
        if let boolean = value.bool {
            return boolean ? AnyNativeDocumentCopy.text("Yes") : AnyNativeDocumentCopy.text("No")
        }
        if let named = AnyNativeDisplayName.value(value, of: row.definition, accountID: snapshot.workspace.accountID) {
            return named
        }
        return (try? AnyNativePropertyValueCodec.text(value, kind: row.definition.kind)) ??
            AnyNativeDocumentCopy.text("Stored value")
    }

    private var customization: some View {
        NavigationStack {
            AnyNativePlainList {
                AnyNativeSection(AnyNativeDocumentCopy.text("Sources")) {
                    derivedToggle(.sources, title: TorahEditorSession.SearchScope.references.title)
                    derivedToggle(.topics, title: TorahEditorSession.SearchScope.topics.title)
                    derivedToggle(.words, title: TorahEditorSession.SearchScope.words.title)
                }
                if let snapshot = model.snapshot {
                    AnyNativeSection(AnyNativeDocumentCopy.text("Visible properties")) {
                        ForEach(snapshot.rows) { row in
                            AnyNativeToggle(AnyNativeDisplayName.title(row.definition), isOn: Binding(get: { row.isVisible }, set: { visible in
                                Task { await model.setVisibility(.init(property: row.id), visible: visible) }
                            })).disabled(!model.canWrite)
                                .accessibilityIdentifier(row.id.ownerID == "any" && row.id.propertyID == "name"
                                    ? "any-native-property-visibility-name" : "any-native-property-visibility-" + row.id.visibilityKey)
                        }
                    }
                }
                if !model.attachableCollections.isEmpty {
                    AnyNativeSection(AnyNativeDocumentCopy.text("Add property collection")) {
                        ForEach(model.attachableCollections) { collection in
                            Button {
                                Task { await model.setCollection(collection.id, attached: true) }
                            } label: { AnyNativeRow(AnyNativeDisplayName.collection(collection), icon: .X24.plus) }
                                .buttonStyle(.plain).disabled(!model.canWrite)
                        }
                    }
                }
                if !model.removableCollections.isEmpty {
                    AnyNativeSection(AnyNativeDocumentCopy.text("Attached property collections")) {
                        ForEach(model.removableCollections) { collection in
                            AnyNativeRow(AnyNativeDisplayName.collection(collection)) {
                                Button(role: .destructive) {
                                    Task { await model.setCollection(collection.id, attached: false) }
                                } label: {
                                    Image(asset: .X24.close)
                                        .renderingMode(.template)
                                        .foregroundStyle(Color.Control.secondary)
                                        .frame(width: 44, height: 44)
                                        .fixTappableArea()
                                }
                                    .buttonStyle(.plain)
                                    .accessibilityLabel(AnyNativeDocumentCopy.text("Detach \(AnyNativeDisplayName.collection(collection))"))
                                    .disabled(!model.canWrite)
                            }
                        }
                    }
                }
                if model.isSaving { AnyNativeLoading() }
                if let message = model.message { AnyNativeNote(message) }
            }
            .accessibilityIdentifier("any-native-property-customization-list")
            .anyNativeScreenTitle(AnyNativeDocumentCopy.text("Choose properties"))
            .toolbar { ToolbarItem(placement: .topBarTrailing) {
                Button { showsCustomization = false } label: {
                    AnyNativeBarText(AnyNativeDocumentCopy.text("Done"))
                }
                    .accessibilityIdentifier("any-native-property-customization-close")
            }}
        }
    }

    private func derivedToggle(_ field: AnyNativePropertyVisibilityKey.DerivedField, title: String) -> some View {
        AnyNativeToggle(title, isOn: Binding(get: { model.derivedIsVisible(field) }, set: { visible in
            Task { await model.setVisibility(.init(derived: field), visible: visible) }
        })).disabled(!model.canWrite)
    }

    @ViewBuilder private func propertySection(_ scope: TorahEditorSession.SearchScope,
                                              items: [TorahAssociationItem]) -> some View {
        AnyNativeSection(scope.title) {
            ForEach(items) { item in
                AnyNativeRow(TorahAssociationDisplayFormatter.screenLabel(for: item, among: items, locale: locale)) {
                    Menu {
                        if presentation.torah.canOpenAssociation(item) {
                            Button(AnyNativeDocumentCopy.text("Open source")) {
                                guard let propertiesID = reservePropertyChild() else { return }
                                presentation.torah.openDocumentAssociation(item)
                                releasePropertyChildIfAbsent(in: propertiesID)
                            }.disabled(!canPresentPropertyChild)
                        }
                        Button(AnyNativeDocumentCopy.text("Related documents")) {
                            guard let propertiesID = reservePropertyChild() else { return }
                            if case nil = presentation.requestSourceDocuments(with: item, onFinish: {
                                releasePropertyChildIfAbsent(in: propertiesID)
                            }) {
                                releasePropertyChildIfAbsent(in: propertiesID)
                            }
                        }.disabled(!canPresentPropertyChild)
                        Button(AnyNativeDocumentCopy.text("Unlink"), role: .destructive) {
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
                    } label: { AnyNativeMoreIcon() }
                        .accessibilityIdentifier("any-native-derived-actions-\(item.id)")
                        .accessibilityLabel(Text(verbatim: AnyNativeDocumentCopy.text(
                            "Actions for \(TorahAssociationDisplayFormatter.screenLabel(for: item, among: items, locale: locale))")))
                }
            }
            Button {
                guard let propertiesID = reservePropertyChild() else { return }
                presentation.torah.presentSearch(scope: .document, initialCategory: scope, host: .properties)
                releasePropertyChildIfAbsent(in: propertiesID)
            } label: { AnyNativeRow(AnyNativeDocumentCopy.text("Add"), icon: .X24.plus, titleColor: .Text.secondary) }
                .buttonStyle(.plain)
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
            ScrollView {
                VStack(spacing: 0) {
                    switch selection.row.definition.kind {
                    case .boolean:
                        AnyNativeToggle(AnyNativeDisplayName.title(selection.row.definition),
                               isOn: Binding(get: { text == "true" }, set: { text = $0 ? "true" : "false" }))
                    case .array, .object:
                        TextEditor(text: $text)
                            .font(AnytypeFontBuilder.font(anytypeFont: .codeBlock))
                            .foregroundStyle(Color.Text.primary)
                            .scrollContentBackground(.hidden)
                            .frame(minHeight: 220).focused($focused)
                            .padding(.horizontal, 16)
                            .accessibilityIdentifier("any-native-property-value-input")
                        AnyNativeNote(AnyNativeDocumentCopy.text("Structured data in JSON format"))
                    default:
                        AnyNativeTextFieldRow(AnyNativeDisplayName.title(selection.row.definition), text: $text, axis: .vertical)
                            .focused($focused)
                            .textInputAutocapitalization(.never)
                            .autocorrectionDisabled(selection.row.definition.kind != .string)
                            .accessibilityIdentifier("any-native-property-value-input")
                    }
                    if selection.row.definition.kind == .datetime {
                        AnyNativeNote(AnyNativeDocumentCopy.text("Use an ISO 8601 date and time, including its time zone."))
                        Button {
                            text = ISO8601DateFormatter().string(from: Date())
                        } label: { AnyNativeRow(AnyNativeDocumentCopy.text("Use current date and time"), icon: .X24.date) }
                            .buttonStyle(.plain)
                    }
                    if let message = model.message { AnyNativeNote(message) }
                    if model.needsReview {
                        Button {
                            Task { await model.load(reviewCurrent: true); dismiss() }
                        } label: { AnyNativeRow(AnyNativeDocumentCopy.text("Review current values"), icon: .X24.replace) }
                            .buttonStyle(.plain)
                    }
                    if selection.row.value != nil {
                        Button(role: .destructive) {
                            Task {
                                if await model.clearValue(snapshot: selection.snapshot, row: selection.row) { dismiss() }
                            }
                        } label: { AnyNativeRow(AnyNativeDocumentCopy.text("Clear value"), titleColor: .Pure.red) }
                            .buttonStyle(.plain)
                            .disabled(!model.canWrite)
                    }
                }
            }
            .background(Color.Background.secondary)
            .anyNativeScreenTitle(AnyNativeDisplayName.title(selection.row.definition))
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button { dismiss() } label: { AnyNativeBarText(AnyNativeDocumentCopy.text("Cancel")) }
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button {
                        Task {
                            if await model.setValue(snapshot: selection.snapshot, row: selection.row, text: text) { dismiss() }
                        }
                    } label: { AnyNativeBarText(AnyNativeDocumentCopy.text("Save")) }.disabled(!model.canWrite || text.utf8.count > 131_072)
                        .accessibilityIdentifier("any-native-property-save")
                }
            }
            .task { focused = true }
        }
        .presentationDragIndicator(.visible)
    }
}
#endif
