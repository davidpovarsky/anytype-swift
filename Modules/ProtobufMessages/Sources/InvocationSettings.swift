import Foundation

public struct InvocationSettings {
    // A response mask alone leaves native errors and later subscription events in diagnostics.
    @TaskLocal public static var privateRead = false
    public static let privateSubscriptionPrefix = "PrivateRead-"

    static func containsPrivateDetails(_ messages: [Anytype_Event.Message]) -> Bool {
        messages.contains { message in
            let ids: [String]
            switch message.value {
            case .objectDetailsSet(let value): ids = value.subIds
            case .objectDetailsAmend(let value): ids = value.subIds
            case .objectDetailsUnset(let value): ids = value.subIds
            default: return false
            }
            return ids.contains { $0.hasPrefix(privateSubscriptionPrefix) }
        }
    }

    nonisolated(unsafe) public static var handler: InvocationMesagesHandlerProtocol? = nil
}
