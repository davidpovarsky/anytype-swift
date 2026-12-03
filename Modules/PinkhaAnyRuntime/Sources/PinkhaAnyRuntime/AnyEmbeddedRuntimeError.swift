public enum AnyEmbeddedRuntimeError: Error, Equatable, Sendable {
    case invalidConfiguration
    case unsupportedManagedReadPolicy
    case alreadyRunning
    case allocationFailed
    case randomGenerationFailed(Int32)
    case startFailed(code: Int32, message: String)
    case invalidBoundAddress
    case invalidBoundNetwork
    case unexpectedVersion
    case notRunning
    case controlBusy
    case controlHTTPStatus(Int)
    case sessionChanged
}
