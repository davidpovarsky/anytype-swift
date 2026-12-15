import Foundation

public protocol ResultWithError {
    
    associatedtype Error: ResponseError
    
    var error: Error { get }
    
    var event: Anytype_ResponseEvent { get }
    var hasEvent: Bool { get }
}

extension ResultWithError {
    public var event: Anytype_ResponseEvent { Anytype_ResponseEvent() }
    public var hasEvent: Bool { false }

    /// Matches the concrete error declared by this response through its protocol witness.
    public static func castRPCError(_ value: any Swift.Error) -> Error? {
        value as? Error
    }
}

public protocol ResponseError: Swift.Error {
    
    associatedtype ErrorCode: RawRepresentable where ErrorCode.RawValue == Int
    
    var isNull: Bool { get }
    
    var code: ErrorCode { get }
    var description_p: String { get }
}
