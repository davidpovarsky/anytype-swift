import Services
import UIKit

struct CodeBlockContentConfiguration: BlockConfiguration {
    typealias View = CodeBlockView

    /// Captured original row identity and scoped input callbacks. No native
    /// identity is inferred from highlighted UIKit attributes.
    @MainActor
    struct PreparedLiteralText {
        let blockID: String
        let validateLiteral: (String) throws -> Void
        let validateUserInput: (String) throws -> Void
        let acceptInput: (String, Bool) throws -> Void
        let hasPendingInput: () -> Bool
        let reportError: (any Error) -> Void
    }

    struct Actions {
        let becomeFirstResponder: () -> ()
        let textDidChange: (UITextView) -> ()
        let showCodeSelection: @MainActor () -> ()
        let textBlockSetNeedsLayout: () -> Void
    }

    let content: BlockText
    let anytypeText: UIKitAnytypeText
    let backgroundColor: MiddlewareColor?
    let codeLanguage: CodeLanguage
    @EquatableNoop private(set) var actions: Actions
    @EquatableNoop var preparedLiteralText: PreparedLiteralText? = nil
}

extension CodeBlockContentConfiguration {
    var contentInsets: UIEdgeInsets {
        UIEdgeInsets(top: 6, left: 10, bottom: 6, right: 10)
    }
}
