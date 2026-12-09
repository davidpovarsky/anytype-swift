import SwiftUI

struct ObjectTypeTemplatePickerView: View {
    @StateObject private var model: ObjectTypeTemplatePickerViewModel
    @Environment(\.locale) private var locale

    init(document: any BaseDocumentProtocol, output: any EditorSetModuleOutput) {
        _model = StateObject(
            wrappedValue: ObjectTypeTemplatePickerViewModel(document: document, output: output)
        )
    }

    private var hebrew: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ he: String, _ en: String) -> String { hebrew ? he : en }

    var body: some View {
        content
            .task {
                guard !Task.isCancelled else { return }
                model.onAppear()
                await model.setupSubscriptions()
            }
            .onAppear { model.onAppear() }
            .onDisappear { model.onDisappear() }
            .snackbar(toastBarData: $model.toastBarData)
    }

    private var content: some View {
        VStack {
            DragIndicator()
            templates
            Spacer.fixedHeight(22)
        }
        .background(Color.Background.secondary)
    }

    private var templates: some View {
        let presentationID = model.presentationID
        return VStack {
            ZStack {
                HStack(spacing: 8) {
                    Spacer()

                    AnytypeText(Loc.templates, style: .subheading)
                    AnytypeText("\(model.templatesCount)", style: .previewTitle1Regular)
                        .foregroundStyle(Color.Text.secondary)

                    Spacer()

                    if model.canEdit {
                        Button(action: {
                            model.onAddTemplateTap(presentationID: presentationID)
                        }, label: {
                            IconView(asset: .X24.plus).frame(width: 24, height: 24)
                        })
                        .disabled(model.isPerformingOperation)
                        .accessibilityLabel(tr("יצירת תבנית", "Create template"))
                        .accessibilityIdentifier("original-type-template-create")
                    }
                }

                HStack {
                    if model.canEdit {
                        Button {
                            model.onEditTap(presentationID: presentationID)
                        } label: {
                            AnytypeText(model.isEditing ? Loc.done : Loc.edit, style: .previewTitle1Regular)
                                .foregroundStyle(Color.Text.secondary)
                        }
                        .disabled(model.isPerformingOperation)
                    }
                    Spacer()
                }
            }.padding(10).padding(.horizontal, 10)

            if model.isPerformingOperation {
                ProgressView(tr("מבצע פעולה בתבניות…", "Updating templates…"))
                    .padding(.horizontal)
                    .accessibilityIdentifier("original-type-template-operation-progress")
            } else if model.isLoadingTemplates {
                ProgressView(tr("טוען תבניות…", "Loading templates…"))
                    .padding(.horizontal)
                    .accessibilityIdentifier("original-type-template-loading")
            }

            if let failure = model.operationFailure {
                operationFailure(failure, presentationID: presentationID)
            }
            templatesList
        }
    }

    private func operationFailure(
        _ failure: ObjectTypeTemplatePickerViewModel.OperationFailure,
        presentationID: UUID?
    ) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            AnytypeText(failureTitle(failure.kind), style: .bodyRegular)
            AnytypeText(failure.message, style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
            HStack {
                if model.canRetryOperation {
                    Button(tr("ניסיון נוסף", "Try again")) {
                        model.retryOperation(presentationID: presentationID)
                    }
                    .accessibilityIdentifier("original-type-template-retry")
                }
                Button(tr("סגירה", "Dismiss")) {
                    model.dismissOperationFailure(presentationID: presentationID)
                }
                .accessibilityIdentifier("original-type-template-dismiss-error")
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 16)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("original-type-template-operation-error")
    }

    private func failureTitle(_ kind: ObjectTypeTemplatePickerViewModel.OperationKind) -> String {
        switch kind {
        case .create:
            return tr("יצירת התבנית לא אושרה", "Template creation could not be confirmed")
        case .duplicate:
            return tr("שכפול התבנית לא אושר", "Template duplication could not be confirmed")
        case .remove:
            return tr("הסרת התבנית לא אושרה", "Template removal could not be confirmed")
        case .setDefault, .unsetDefault:
            return tr("עדכון תבנית ברירת המחדל לא אושר", "The default template update could not be confirmed")
        }
    }

    private var templatesList: some View {
        let presentationID = model.presentationID
        return ScrollView(.horizontal, showsIndicators: false) {
            LazyHStack {
                ForEach(model.templates) { template in
                    EditableView<TemplatePreview>(
                        content: TemplatePreview(viewModel: template),
                        onTap: {
                            model.onTemplateTap(model: template.model, presentationID: presentationID)
                        },
                        canBeEdited: model.canEdit && !model.isPerformingOperation && template.model.isEditable,
                        isEditing: $model.isEditing
                    )
                    .disabled(model.isPerformingOperation)
                }
            }
            .padding(.horizontal, 16)
            .frame(height: 232)
        }
    }
}
