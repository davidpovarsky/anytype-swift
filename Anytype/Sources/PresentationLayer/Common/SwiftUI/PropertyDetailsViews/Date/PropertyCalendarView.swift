import SwiftUI
import Services

struct PropertyCalendarView: View {
    @State var viewModel: PropertyCalendarViewModel
    @Environment(\.dismiss) var dismiss

    @State private var clearButtonWidth: CGFloat = .zero
    private let inputContext: PropertyCalendarPresentation.Context

    init(
        date: Date?,
        configuration: PropertyModuleConfiguration,
        output: (any PropertyCalendarOutput)?,
        presentation: PropertyCalendarPresentation? = nil
    ) {
        inputContext = .init(configuration)
        _viewModel = State(initialValue: PropertyCalendarViewModel(
            date: date,
            configuration: configuration,
            output: output,
            presentation: presentation
        ))
    }

    var body: some View {
        VStack(spacing: 0) {
            DragIndicator()
            navigationBar
            calendarView
            operationStatus
            openCurrentDateView
        }
        .background(Color.Background.secondary)
        .interactiveDismissDisabled(viewModel.isPending)
        .onAppear { viewModel.onAppear(context: inputContext) }
        .onDisappear { viewModel.onDisappear() }
        .onChange(of: inputContext) {
            viewModel.inputContextChanged(inputContext)
        }
        .onChange(of: viewModel.dismiss) {
            if viewModel.shouldDismiss(context: inputContext) { dismiss() }
        }
    }

    private var calendarView: some View {
        let calendarID = viewModel.calendarID
        return CalendarView(
            data: CalendarData(
                date: viewModel.date,
                onDateChanged: { newDate in
                    viewModel.dateChanged(newDate, context: inputContext, calendarID: calendarID)
                }
            )
        )
        .id(calendarID)
        .disabled(!viewModel.matches(inputContext) || !viewModel.canMutate)
        .newDivider(leadingPadding: 16)
    }

    @ViewBuilder
    private var operationStatus: some View {
        if viewModel.isPending {
            HStack(spacing: 8) {
                ProgressView()
                Text(viewModel.pendingMessage)
            }
            .font(.footnote)
            .accessibilityElement(children: .combine)
            .padding(.horizontal, 16)
            .padding(.vertical, 8)
        }
        if let message = viewModel.contextMessage ?? viewModel.error {
            Text(message)
                .font(.footnote)
                .foregroundStyle(Color.Text.primary)
                .frame(maxWidth: .infinity, alignment: .leading)
                .accessibilityAddTraits(.isStaticText)
                .padding(.horizontal, 16)
                .padding(.vertical, 8)
        }
    }

    private var openCurrentDateView: some View {
        Button {
            viewModel.onOpenCurrentDateSelected(context: inputContext)
        } label: {
            HStack(spacing: 0) {
                AnytypeText(Loc.Date.Open.Action.title, style: .bodyRegular)
                    .foregroundStyle(Color.Text.primary)
                Spacer()
                Image(asset: .RightAttribute.disclosure)
            }
        }
        .disabled(!viewModel.matches(inputContext) || !viewModel.canOpenDate)
        .frame(height: 44)
        .frame(maxWidth: .infinity, alignment: .leading)
        .fixTappableArea()
        .padding(.horizontal, 16)
        .newDivider(leadingPadding: 16)
    }

    private var navigationBar: some View {
        HStack(spacing: 6) {
            clearButton
            AnytypeText(viewModel.config.title, style: .uxTitle1Semibold)
                .foregroundStyle(Color.Text.primary)
                .lineLimit(1)
                .frame(maxWidth: .infinity)
            Spacer.fixedWidth(clearButtonWidth)
        }
        .frame(height: 48)
        .padding(.horizontal, 16)
    }

    private var clearButton: some View {
        Button {
            viewModel.clear(context: inputContext)
        } label: {
            AnytypeText(Loc.clear, style: .uxBodyRegular)
                .foregroundStyle(Color.Control.secondary)
        }
        .disabled(!viewModel.matches(inputContext) || !viewModel.canMutate)
        .readSize { size in
            clearButtonWidth = size.width
        }
    }
}

#Preview {
    PropertyCalendarView(
        date: nil,
        configuration: PropertyModuleConfiguration.default,
        output: nil
    )
}
