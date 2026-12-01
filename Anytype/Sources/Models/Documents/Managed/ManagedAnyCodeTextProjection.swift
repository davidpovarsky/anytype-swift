#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyHost
import ProtobufMessages
import Services

/// The original code row displays syntax-highlighted attributed text, while
/// the original Any code record stores a literal body. Highlight fonts/colors
/// are presentation only. This boundary accepts an explicit literal String;
/// it never strips or rewrites marks received from another editor or caller.
enum ManagedAnyCodeTextProjection {
    /// The original CodeBlockViewModel must call this and the document's
    /// synchronous draft receiver before creating its asynchronous write task.
    /// Its captured-value route must then bypass AttributedTextConverter.
    static func capture(literalText: String) throws -> MiddlewareString {
        guard literalText.utf8.count <= 65_536, !literalText.utf8.contains(0) else {
            throw ManagedAnyEditorError.limit
        }
        return .init(text: literalText)
    }

    /// Projects only the original renderer's language display field. The full
    /// native style object remains in the retained snapshot; a body edit never
    /// serializes these fields back into it. An unknown language uses the
    /// original CodeLanguage display fallback while retaining its exact value.
    /// Language changes require a separate qualified native mutation.
    static func fields(for block: AnyEditorBlock) throws -> BlockFields {
        guard block.type == "code" else {
            throw ManagedAnyEditorError.unsupportedOperation("literalCodeBlock")
        }
        guard let nativeLanguage = block.native["style"]?["lang"] else { return [:] }
        guard let language = nativeLanguage.string,
              language.utf8.count <= 64, !language.utf8.contains(0) else {
            throw ManagedAnyEditorError.unsupportedOperation("codeLanguage")
        }
        return [CodeBlockFields.FieldName.codeLanguage:
                    Google_Protobuf_Value(stringValue: language)]
    }
}
#endif
