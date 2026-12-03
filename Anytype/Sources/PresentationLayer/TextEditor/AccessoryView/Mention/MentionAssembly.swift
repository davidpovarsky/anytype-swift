@MainActor
final class MentionAssembly {
    func controller(document: some BaseDocumentProtocol, router: some EditorRouterProtocol,
                    serviceDependencies: EditorPageServiceDependencies? = nil) -> (MentionsViewController, MentionsViewModel) {
        let viewModel = MentionsViewModel(document: document, router: router, serviceDependencies: serviceDependencies)
        let controller = MentionsViewController(viewModel: viewModel)
        controller.view.translatesAutoresizingMaskIntoConstraints = false
                
        return (controller, viewModel)
    }
}
