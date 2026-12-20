import XCTest
@testable import Anytype

final class PinkhaActionsTests: XCTestCase {
    @MainActor
    func testExplicitOptInExactSingleUse() async throws {
        let suite = UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let lane = PinkhaSelectionTransfer(defaults: defaults)
        let owner = ObjectIdentifier(self)
        XCTAssertThrowsError(try lane.issue(owner: owner, validate: {}) { "disabled" })
        defaults.set(true, forKey: PinkhaSelectionTransfer.key)
        let expected = "בְּדִיקָה ✓"
        let (id, url) = try lane.issue(owner: owner, validate: {}) { expected }
        let items = try XCTUnwrap(URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems)
        XCTAssertEqual(items.compactMap(\.value), ["iTorah Actions", "text", id.uuidString])
        do { _ = try await lane.claim(UUID().uuidString); XCTFail() } catch PinkhaSelectionTransfer.Refusal.invalid {}
        let value = try await lane.claim(id.uuidString)
        XCTAssertEqual(value, expected)
        do { _ = try await lane.claim(id.uuidString); XCTFail() } catch PinkhaSelectionTransfer.Refusal.invalid {}
    }

    @MainActor
    func testRevocationDuringRead() async throws {
        let suite = UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let lane = PinkhaSelectionTransfer(defaults: defaults)
        defaults.set(true, forKey: PinkhaSelectionTransfer.key)
        let owner = ObjectIdentifier(self)
        let (id, _) = try lane.issue(owner: owner, validate: {}) {
            await Task.yield()
            lane.cancel(owner: owner)
            return "revoked"
        }
        do { _ = try await lane.claim(id.uuidString); XCTFail() } catch PinkhaSelectionTransfer.Refusal.revoked {}
        let (second, _) = try lane.issue(owner: owner, validate: {}) {
            defaults.set(false, forKey: PinkhaSelectionTransfer.key)
            return "disabled"
        }
        do { _ = try await lane.claim(second.uuidString); XCTFail() } catch PinkhaSelectionTransfer.Refusal.disabled {}
    }

    @MainActor
    func testStaleOwnerAndExpiredRequest() async throws {
        let suite = UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let lane = PinkhaSelectionTransfer(defaults: defaults)
        defaults.set(true, forKey: PinkhaSelectionTransfer.key)
        let owner = ObjectIdentifier(self)
        let (id, _) = try lane.issue(owner: owner, now: .now - .seconds(91), validate: {}) {
            XCTFail(); return ""
        }
        do { _ = try await lane.claim(id.uuidString); XCTFail() } catch PinkhaSelectionTransfer.Refusal.expired {}
        var valid = true
        let (next, _) = try lane.issue(owner: owner, validate: {
            if !valid { throw PinkhaSelectionTransfer.Refusal.revoked }
        }) {
            valid = false
            return "stale"
        }
        do { _ = try await lane.claim(next.uuidString); XCTFail() } catch PinkhaSelectionTransfer.Refusal.revoked {}
    }
}
