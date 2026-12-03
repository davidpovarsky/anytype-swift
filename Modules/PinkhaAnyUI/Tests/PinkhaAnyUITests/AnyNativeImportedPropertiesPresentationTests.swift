#if canImport(SwiftUI)
import Foundation
import Testing
import PinkhaAnyEngine
import PinkhaAnyHost
@testable import PinkhaAnyUI

@MainActor
@Suite("Imported Properties publication ownership", .timeLimit(.minutes(1)))
struct AnyNativeImportedPropertiesPresentationTests {
    @Test("A retired import read cannot publish into a closed or reopened Properties sheet", arguments: [false, true])
    func retiredReadCannotPublish(reopen: Bool) async throws {
        let probe = ImportedPropertyReadProbe()
        defer { probe.cancelAll() }
        let model = AnyNativeImportedPropertiesPresentation()
        model.activate(probe.source())
        let old = Task { await model.load() }
        do { try await probe.waitUntilStarted(1) }
        catch { probe.cancelAll(); await old.value; throw error }
        model.deactivate()
        #expect(model.snapshot == nil && !model.failed && !model.isLoading)
        if reopen {
            model.activate(probe.source())
            let current = Task { await model.load() }
            do { try await probe.waitUntilStarted(2) }
            catch { probe.cancelAll(); await old.value; await current.value; throw error }
            probe.finish(1, value: snapshot("old"))
            await old.value
            #expect(model.snapshot == nil && model.isLoading && !model.failed)
            probe.finish(2, value: snapshot("current"))
            await current.value
            #expect(model.snapshot?.sourceObjectID == "current")
        } else {
            probe.finish(1, value: snapshot("old"))
            await old.value
            #expect(model.snapshot == nil && !model.isLoading && !model.failed)
        }
    }

    @Test("A superseded source-facts result or error cannot replace the latest read", arguments: [false, true])
    func supersededReadCannotReplaceLatest(fails: Bool) async throws {
        let probe = ImportedPropertyReadProbe()
        defer { probe.cancelAll() }
        let model = AnyNativeImportedPropertiesPresentation()
        model.activate(probe.source())
        let old = Task { await model.load() }
        do { try await probe.waitUntilStarted(1) }
        catch { probe.cancelAll(); await old.value; throw error }
        let current = Task { await model.load() }
        do { try await probe.waitUntilStarted(2) }
        catch { probe.cancelAll(); await old.value; await current.value; throw error }
        probe.finish(2, value: snapshot("current"))
        await current.value
        if fails { probe.fail(1) } else { probe.finish(1, value: snapshot("old")) }
        await old.value
        #expect(model.snapshot?.sourceObjectID == "current")
        #expect(!model.failed && !model.isLoading)
        #expect(probe.readCount == 2)
    }

    @Test("Revoked mount authority clears captured values and rejects a late read")
    func revokedReadCannotPublishCapturedValues() async throws {
        let probe = ImportedPropertyReadProbe()
        defer { probe.cancelAll() }
        let model = AnyNativeImportedPropertiesPresentation()
        model.activate(probe.source())
        let first = Task { await model.load() }
        do { try await probe.waitUntilStarted(1) }
        catch { probe.cancelAll(); await first.value; throw error }
        probe.finish(1, value: snapshot("first"))
        await first.value
        #expect(model.snapshot?.sourceObjectID == "first")
        let refresh = Task { await model.load() }
        do { try await probe.waitUntilStarted(2) }
        catch { probe.cancelAll(); await refresh.value; throw error }
        #expect(model.snapshot == nil)
        probe.permitsRead = false
        probe.finish(2, value: snapshot("revoked"))
        await refresh.value
        #expect(model.snapshot == nil && model.failed && !model.isLoading)
        #expect(probe.authorizationChecks == 4)
    }

    @Test("A closed source does not start another read")
    func closedSourceDoesNotRead() async {
        let probe = ImportedPropertyReadProbe()
        let model = AnyNativeImportedPropertiesPresentation()
        model.activate(probe.source())
        probe.permitsRead = false
        await model.load()
        #expect(probe.readCount == 0)
        #expect(model.snapshot == nil && model.failed && !model.isLoading)
    }

    @Test("Captured values preserve absent, null, false, zero, empty and Hebrew text separately")
    func preservesOriginalValueStates() {
        let values: [AnyJSON?] = [nil, .null, .bool(false), .integer(0), .string(""), .array([]), .string("שלום🙂")]
        let rows = values.map { AnyNativeImportedPropertyValue(role: .author, originalValue: $0) }
        #expect(rows.map { $0.originalValue } == values)
        let english = Locale(identifier: "en"), hebrew = Locale(identifier: "he")
        let absent = AnyNativeImportedPropertyDisplay.value(nil, locale: english)
        let null = AnyNativeImportedPropertyDisplay.value(.null, locale: english)
        let empty = AnyNativeImportedPropertyDisplay.value(.string(""), locale: english)
        #expect(Set([absent, null, empty]).count == 3)
        #expect(AnyNativeImportedPropertyDisplay.value(.bool(false), locale: english) == "false")
        #expect(AnyNativeImportedPropertyDisplay.value(.integer(0), locale: english) == "0")
        #expect(AnyNativeImportedPropertyDisplay.value(.array([]), locale: english).filter { !$0.isWhitespace } == "[]")
        #expect(AnyNativeImportedPropertyDisplay.value(.string("שלום🙂"), locale: hebrew) == "שלום🙂")
        #expect(AnyNativeImportedPropertyDisplay.title(.createdAt, locale: hebrew) == "תאריך יצירה")
        #expect(AnyNativeImportedPropertyDisplay.title(.modifiedBy, locale: english) == "Modified by")
    }

    @Test("No completed import is distinct from a denied or failed source read")
    func absentImportIsNotAReadFailure() async throws {
        let probe = ImportedPropertyReadProbe()
        defer { probe.cancelAll() }
        let model = AnyNativeImportedPropertiesPresentation()
        model.activate(probe.source())
        for ordinal in 1...3 {
            let work = Task { await model.load() }
            do { try await probe.waitUntilStarted(ordinal) }
            catch { probe.cancelAll(); await work.value; throw error }
            if ordinal == 1 { probe.finish(ordinal, value: snapshot("captured")) }
            else if ordinal == 2 { probe.finish(ordinal, value: nil) }
            else { probe.fail(ordinal) }
            await work.value
            if ordinal == 1 { #expect(model.snapshot?.sourceObjectID == "captured") }
            else { #expect(model.snapshot == nil) }
            #expect(model.failed == (ordinal == 3))
            #expect(!model.isLoading)
        }
    }

    @Test("Retiring Properties cancels and joins its actual source read")
    func retirementCancelsTheOwnedRead() async throws {
        let probe = ImportedPropertyReadProbe()
        probe.honorsCancellation = true
        defer { probe.cancelAll() }
        let model = AnyNativeImportedPropertiesPresentation()
        model.activate(probe.source())
        let work = Task { await model.load() }
        do { try await probe.waitUntilStarted(1) }
        catch { probe.cancelAll(); await work.value; throw error }
        // A broken cancellation hook fails within the normal probe deadline,
        // rather than leaving an unresumed native-shaped read indefinitely.
        let deadline = Task { @MainActor in
            do { try await Task.sleep(for: .seconds(10)) } catch { return }
            probe.cancelAll()
        }
        defer { deadline.cancel() }
        model.deactivate()
        await work.value
        #expect(probe.cancellationCount == 1)
        #expect(model.snapshot == nil && !model.failed && !model.isLoading)
    }

    private func snapshot(_ source: String) -> AnyNativeImportedPropertiesSnapshot {
        .init(sourceObjectID: source, values: [.init(role: .author, originalValue: .string(source))])
    }
}

private struct ImportedPropertyReadDeadline: Error {}

@MainActor
private final class ImportedPropertyReadProbe {
    var permitsRead = true
    var honorsCancellation = false
    private(set) var cancellationCount = 0
    private(set) var authorizationChecks = 0
    private(set) var readCount = 0
    private var pending: [Int: CheckedContinuation<AnyNativeImportedPropertiesSnapshot?, any Error>] = [:]
    private var observers: [Int: CheckedContinuation<Void, any Error>] = [:]

    func source() -> AnyNativeImportedPropertiesSource {
        .init(id: UUID(), requireCurrent: { [weak self] in
            guard let self else { throw AnyHostError.sessionClosed }
            self.authorizationChecks += 1
            guard self.permitsRead else { throw AnyHostError.sessionClosed }
        }, read: { [weak self] in
            guard let self else { throw AnyHostError.sessionClosed }
            return try await self.read()
        })
    }

    private func read() async throws -> AnyNativeImportedPropertiesSnapshot? {
        readCount += 1
        let ordinal = readCount
        return try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { continuation in
                pending[ordinal] = continuation
                observers.removeValue(forKey: ordinal)?.resume()
            }
        } onCancel: {
            Task { @MainActor [weak self] in
                guard let self else { return }
                self.cancellationCount += 1
                if self.honorsCancellation {
                    self.pending.removeValue(forKey: ordinal)?.resume(throwing: CancellationError())
                }
            }
        }
    }

    func waitUntilStarted(_ ordinal: Int) async throws {
        guard pending[ordinal] == nil else { return }
        let deadline = Task { @MainActor [weak self] in
            do { try await Task.sleep(for: .seconds(10)) } catch { return }
            self?.observers.removeValue(forKey: ordinal)?.resume(throwing: ImportedPropertyReadDeadline())
        }
        defer { deadline.cancel() }
        try await withCheckedThrowingContinuation { observers[ordinal] = $0 }
    }

    func finish(_ ordinal: Int, value: AnyNativeImportedPropertiesSnapshot?) {
        guard let continuation = pending.removeValue(forKey: ordinal) else {
            Issue.record("Expected captured-value read was not pending")
            return
        }
        continuation.resume(returning: value)
    }

    func fail(_ ordinal: Int) {
        pending.removeValue(forKey: ordinal)?.resume(throwing: AnyHostError.sessionClosed)
    }

    func cancelAll() {
        let calls = Array(pending.values), waiters = Array(observers.values)
        pending.removeAll(); observers.removeAll()
        for call in calls { call.resume(throwing: CancellationError()) }
        for waiter in waiters { waiter.resume(throwing: CancellationError()) }
    }
}
#endif
