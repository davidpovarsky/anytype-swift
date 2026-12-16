#if canImport(UIKit)
import Foundation

/// Feature-local catalog; generated upstream localization files remain untouched.
public enum PinkhaHanlinStrings {
    public static func readDisclosure(locale: Locale, selection: Bool, external: Bool) -> String {
        if locale.language.languageCode?.identifier == "he" {
            let scope = selection ? "הטקסט שנבחר בלבד" : "הטקסט במסמך הזה"
            return external
                ? "לאפשר לחיבור החיצוני הזה לקרוא את \(scope)? החיבור אינו מורשה לערוך את המסמך."
                : "לשתף את \(scope) בצ׳אט הזה? אם בוחרים מודל חיצוני, הטקסט עשוי להישלח לספק שלו. יצירת דף דורשת אישור נפרד."
        }
        let scope = selection ? "only the selected text" : "the text of this document"
        return external
            ? "Allow this external connection to read \(scope)? It cannot edit the document."
            : "Share \(scope) in this chat? If you choose an external model, its provider may receive the text. Creating a page requires separate confirmation."
    }
    public static var saveMessageAsPage: String { String(localized: "pinkha.hanlin.saveMessageAsPage", table: "PinkhaHanlin", bundle: .module) }
    public static var catalogTitle: String { String(localized: "pinkha.hanlin.catalogTitle", table: "PinkhaHanlin", bundle: .module) }
    public static var chooseModel: String { String(localized: "pinkha.hanlin.chooseModel", table: "PinkhaHanlin", bundle: .module) }
    public static var manageModels: String { String(localized: "pinkha.hanlin.manageModels", table: "PinkhaHanlin", bundle: .module) }
    public static var manageProviders: String { String(localized: "pinkha.hanlin.manageProviders", table: "PinkhaHanlin", bundle: .module) }
    public static var preparingModel: String { String(localized: "pinkha.hanlin.preparingModel", table: "PinkhaHanlin", bundle: .module) }
    public static var retryCatalog: String { String(localized: "pinkha.hanlin.retryCatalog", table: "PinkhaHanlin", bundle: .module) }
    public static var catalogScope: String { String(localized: "pinkha.hanlin.catalogScope", table: "PinkhaHanlin", bundle: .module) }
    public static var title: String { String(localized: "pinkha.hanlin.title", table: "PinkhaHanlin", bundle: .module) }
    public static var close: String { String(localized: "pinkha.hanlin.close", table: "PinkhaHanlin", bundle: .module) }
    public static var stop: String { String(localized: "pinkha.hanlin.stop", table: "PinkhaHanlin", bundle: .module) }
    public static var stopping: String { String(localized: "pinkha.hanlin.stopping", table: "PinkhaHanlin", bundle: .module) }
    public static var returnToSource: String { String(localized: "pinkha.hanlin.returnToSource", table: "PinkhaHanlin", bundle: .module) }
    public static func followLatest(locale: Locale) -> String {
        String(localized: "pinkha.hanlin.followLatest", table: "PinkhaHanlin", bundle: .module, locale: locale)
    }
    public static var returnFailed: String { String(localized: "pinkha.hanlin.returnFailed", table: "PinkhaHanlin", bundle: .module) }
    public static var prompt: String { String(localized: "pinkha.hanlin.prompt", table: "PinkhaHanlin", bundle: .module) }
    public static var shareContext: String { String(localized: "pinkha.hanlin.shareContext", table: "PinkhaHanlin", bundle: .module) }
    public static var shareDocument: String { String(localized: "pinkha.hanlin.shareDocument", table: "PinkhaHanlin", bundle: .module) }
    public static var shareSelection: String { String(localized: "pinkha.hanlin.shareSelection", table: "PinkhaHanlin", bundle: .module) }
    public static var contextShared: String { String(localized: "pinkha.hanlin.contextShared", table: "PinkhaHanlin", bundle: .module) }
    public static var contextNotShared: String { String(localized: "pinkha.hanlin.contextNotShared", table: "PinkhaHanlin", bundle: .module) }
    public static var connectionDescription: String { String(localized: "pinkha.hanlin.connectionDescription", table: "PinkhaHanlin", bundle: .module) }
    public static var endpoint: String { String(localized: "pinkha.hanlin.endpoint", table: "PinkhaHanlin", bundle: .module) }
    public static var model: String { String(localized: "pinkha.hanlin.model", table: "PinkhaHanlin", bundle: .module) }
    public static var credential: String { String(localized: "pinkha.hanlin.credential", table: "PinkhaHanlin", bundle: .module) }
    public static var connect: String { String(localized: "pinkha.hanlin.connect", table: "PinkhaHanlin", bundle: .module) }
    public static var sessionPrivacy: String { String(localized: "pinkha.hanlin.sessionPrivacy", table: "PinkhaHanlin", bundle: .module) }
    public static var configurationFailed: String { String(localized: "pinkha.hanlin.configurationFailed", table: "PinkhaHanlin", bundle: .module) }
    public static var requestFailed: String { String(localized: "pinkha.hanlin.requestFailed", table: "PinkhaHanlin", bundle: .module) }
    public static var continuePrompt: String { String(localized: "pinkha.hanlin.continuePrompt", table: "PinkhaHanlin", bundle: .module) }
    public static var thinking: String { String(localized: "pinkha.hanlin.thinking", table: "PinkhaHanlin", bundle: .module) }
    public static var sources: String { String(localized: "pinkha.hanlin.sources", table: "PinkhaHanlin", bundle: .module) }
    public static var pageCreated: String { String(localized: "pinkha.hanlin.pageCreated", table: "PinkhaHanlin", bundle: .module) }
    public static var savedMessageTitle: String { String(localized: "pinkha.hanlin.savedMessageTitle", table: "PinkhaHanlin", bundle: .module) }
    public static var uncertain: String { String(localized: "pinkha.hanlin.uncertain", table: "PinkhaHanlin", bundle: .module) }
    public static var notDispatched: String { String(localized: "pinkha.hanlin.notDispatched", table: "PinkhaHanlin", bundle: .module) }
    public static var contextRead: String { String(localized: "pinkha.hanlin.contextRead", table: "PinkhaHanlin", bundle: .module) }
    public static var openFailed: String { String(localized: "pinkha.hanlin.openFailed", table: "PinkhaHanlin", bundle: .module) }
}

#endif

