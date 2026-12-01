import UIKit

/// Presentation values only. Native attachment identity and authorization stay
/// with the prepared document's existing owner; no Heart object ID is invented.
struct EditorPreparedFilePresentation: Hashable, Sendable {
    let name: String
    let mime: String
    let sizeInBytes: Int64
}

/// Explicit unavailable state clears a reused original image view. It must not
/// fall back to the application's middleware image downloader.
enum EditorPreparedImagePresentation: Hashable {
    case unavailable
    case image(UIImage)
}
