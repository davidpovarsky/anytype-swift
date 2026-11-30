#if canImport(UIKit)
import AI_Hanlin
import SwiftUI

/// Presentation of the original public catalog surfaces. All rows, provider
/// editors, model readiness and selection UI remain in HanlinApplication.
struct PinkhaHanlinCatalogControls: View {
    @Bindable var presentation: PinkhaHanlinChatPresentation
    @State private var route: Route?

    private enum Route: String, Identifiable {
        case picker, models, providers
        var id: String { rawValue }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Button {
                    open(.picker)
                } label: {
                    Label(presentation.selectedCatalogModel?.displayName ?? PinkhaHanlinStrings.chooseModel,
                          systemImage: "sparkles")
                }
                .accessibilityIdentifier("pinkha.hanlin.choose-model")
                .disabled(!presentation.canSelectCatalogModel || presentation.applicationCatalog == nil)
                Spacer()
                Menu {
                    Button(PinkhaHanlinStrings.manageModels) { open(.models) }
                    Button(PinkhaHanlinStrings.manageProviders) { open(.providers) }
                } label: {
                    Label(PinkhaHanlinStrings.catalogTitle, systemImage: "slider.horizontal.3")
                }
                .accessibilityIdentifier("pinkha.hanlin.catalog-settings")
                .disabled(!presentation.canSelectCatalogModel || presentation.applicationCatalog == nil)
            }
            if presentation.isPreparingModel {
                ProgressView(PinkhaHanlinStrings.preparingModel)
            } else if presentation.applicationCatalog == nil {
                Button(PinkhaHanlinStrings.retryCatalog, action: presentation.prepareModelCatalog)
                    .disabled(!presentation.canSelectCatalogModel)
            }
            Text(PinkhaHanlinStrings.catalogScope)
                .font(.caption)
                .foregroundStyle(.secondary)
        }
        .padding()
        .task { presentation.prepareModelCatalog() }
        .sheet(item: $route) { destination in
            if let catalog = presentation.applicationCatalog {
                Group {
                    if destination == .models {
                        // The original ModelsView already owns its NavigationStack.
                        // The host supplies dismissal without nesting another stack.
                        VStack(spacing: 0) {
                            HStack {
                                Spacer()
                                Button(PinkhaHanlinStrings.close) { route = nil }
                            }.padding()
                            HanlinApplicationPanelView(context: catalog, panel: .models)
                        }
                    } else {
                        NavigationStack {
                            Group {
                                if destination == .picker {
                                    HanlinModelPickerView(context: catalog,
                                        selection: Binding(get: { presentation.selectedCatalogModel?.id },
                                                           set: { _ in }),
                                        onSelect: { selected in
                                            presentation.selectCatalogModel(selected)
                                            route = nil
                                        })
                                } else {
                                    HanlinApplicationPanelView(context: catalog, panel: .providers)
                                }
                            }
                            .toolbar {
                                ToolbarItem(placement: .cancellationAction) {
                                    Button(PinkhaHanlinStrings.close) { route = nil }
                                }
                            }
                        }
                    }
                }
                .environment(\.locale, Locale(identifier: presentation.session.context.localeIdentifier))
            }
        }
    }

    private func open(_ destination: Route) {
        guard presentation.canSelectCatalogModel else { return }
        do { try presentation.validateInstallation(for: presentation.session) }
        catch { return }
        presentation.prepareModelCatalog()
        guard presentation.applicationCatalog != nil, presentation.canSelectCatalogModel else { return }
        route = destination
    }
}
#endif

