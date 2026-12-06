import Foundation
import Combine

public actor HandlerStorage<Handler> {
    
    private var cancellableHandlers = [CancellableHandler<Handler>]()
    
    public init() {}
    
    public func addHandler(handler: Handler) -> AnyCancellable {
        let storedHandler = CancellableHandler(handler: handler)
        cancellableHandlers.removeAll(where: \.handler.isNil)
        cancellableHandlers.append(storedHandler)
        return AnyCancellable(storedHandler)
    }
    
    public func handlers() -> [Handler] {
        cancellableHandlers.compactMap { $0.handler }
    }
}

private class CancellableHandler<Handler>: Cancellable {
    
    private let lock = NSLock()
    private var storedHandler: Handler?
    
    var handler: Handler? {
        lock.lock()
        defer { lock.unlock() }
        return storedHandler
    }
    
    init(handler: Handler) {
        self.storedHandler = handler
    }
    
    func cancel() {
        lock.lock()
        let releasedHandler = storedHandler
        storedHandler = nil
        lock.unlock()
        // Captured user state can re-enter the original storage on destruction.
        withExtendedLifetime(releasedHandler) {}
    }
}
