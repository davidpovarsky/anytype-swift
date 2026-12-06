import Foundation
import Combine

public final class AtomicPublishedStorage<T: Sendable>: @unchecked Sendable {
    
    // CurrentValueSubject invokes subscribers synchronously. Keep publication
    // serialized while allowing a subscriber to read or update this storage
    // again on the same thread before send returns.
    private let lock = NSRecursiveLock()
    private let subject: CurrentValueSubject<T, Never>
    
    public init(_ value: T) {
        subject = CurrentValueSubject(value)
    }
    
    public var value: T {
        get {
            lock.lock()
            defer { lock.unlock() }
            return subject.value
        }
        set {
            lock.lock()
            defer { lock.unlock() }
            subject.send(newValue)
        }
    }
    
    public var publisher: some Publisher<T, Never> {
        lock.lock()
        defer { lock.unlock() }
        return subject.eraseToAnyPublisher()
    }
}
