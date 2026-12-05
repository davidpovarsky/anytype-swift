import Foundation

enum SharedContentManagerError: Error {
    case common
    case importInProgress
    case handoffChanged
    case acknowledgementRequired
    case publicationUncertain
}
