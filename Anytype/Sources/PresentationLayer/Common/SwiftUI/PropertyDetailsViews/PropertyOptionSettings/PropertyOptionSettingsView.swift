import Foundation
import SwiftUI

struct PropertyOptionSettingsView: View {

    @State var model: PropertyOptionSettingsViewModel
    @Environment(\.dismiss) var dismiss

    init(
        configuration: PropertyOptionSettingsConfiguration,
        completion: @escaping (_ optionParams: PropertyOptionParameters) -> Void,
        workflow: SelectPropertyWorkflow? = nil,
        childID: UUID? = nil
    ) {
        _model = State(initialValue: PropertyOptionSettingsViewModel(
            configuration: configuration,
            completion: completion,
            workflow: workflow,
            childID: childID
        ))
    }
    
    var body: some View {
        VStack(spacing: 0) {
            DragIndicator()
            TitleView(title: model.configuration.mode.title)
            content
        }
        .background(Color.Background.secondary)
        .onAppear { model.onAppear() }
        .onDisappear { model.onDisappear() }
    }
    
    private var content: some View {
        VStack(spacing: 0) {
            textField
            
            colorBlock
            
            Spacer()
            
            if model.outcomeUnconfirmed {
                AnytypeText(SelectPropertyWorkflowCopy.unconfirmed, style: .caption1Regular)
                    .foregroundStyle(Color.Text.primary)
                    .padding(.vertical, 10)
                    .accessibilityIdentifier("property-option-write-unconfirmed")
            }
            if model.isSubmitting {
                PinkhaInlineProgress(text: SelectPropertyWorkflowCopy.updating)
                    .padding(.vertical, 10)
            }
            createButton
            
            Spacer.fixedHeight(10)
        }
        .padding(.horizontal, 20)
    }
    
    private var textField: some View {
        TextField(
            Loc.Relation.Create.Textfield.placeholder,
            text: $model.text
        )
        .foregroundStyle(Color(model.selectedColor))
        .font(AnytypeFontBuilder.font(anytypeFont: .uxBodyRegular))
        .focused(.constant(true))
        .frame(height: 48)
        .newDivider()
        .disabled(model.isSubmitting || model.outcomeUnconfirmed || model.returnedOption != nil)
    }
    
    private var colorBlock: some View {
        VStack(spacing: 0) {
            SectionHeaderView(title: Loc.color)
            Spacer.fixedHeight(12)
            LazyVGrid(
                columns: columns()
            ) {
                ForEach(model.colors, id: \.self) { color in
                    colorItem(with: color)
                }
            }
        }
    }
    
    private func colorItem(with color: Color) -> some View {
        Button {
            model.onColorSelected(color)
        } label: {
            Circle()
                .fill(color)
        }
        .buttonStyle(.plain)
        .disabled(model.isSubmitting || model.outcomeUnconfirmed || model.returnedOption != nil)
        .if(color == model.selectedColor, transform: {
            $0.overlay(alignment: .center) {
                Image(asset: .X24.tick)
                    .foregroundStyle(Color.Text.white)
            }
        })
    }
    
    private func columns() -> [GridItem] {
        Array(
            repeating: GridItem(.flexible(), spacing: 8, alignment: .topLeading),
            count: 5
        )
    }
    
    private var createButton: some View {
        StandardButton(
            model.configuration.mode.buttonTitle,
            style: .primaryLarge,
            action: {
                _ = model.onButtonTap()
            }
        )
        .disabled(!model.canSubmit)
    }
    
}

#Preview {
    PropertyOptionSettingsView(
        configuration: PropertyOptionSettingsConfiguration(
            option: PropertyOptionParameters(id: "", text: nil, color: nil),
            mode: .edit
        ),
        completion: { _ in }
    )
}
