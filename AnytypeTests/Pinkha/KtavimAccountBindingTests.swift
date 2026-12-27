@testable import Anytype
import Foundation
import Testing

@Suite("Ktavim connector follows only the current linked account")
struct KtavimAccountBindingTests {
    private func snapshot(_ active: String, subjects: [String]) throws -> Data {
        let sessions: [[String: Any]] = subjects.map { subject in
            ["account": ["subject": subject, "username": subject, "display_name": "", "kind": "customer"],
             "sessionToken": "fixture-" + subject, "pushLinked": false, "updatedAt": 0]
        }
        return try JSONSerialization.data(withJSONObject: ["activeSubject": active, "sessions": sessions])
    }

    @Test func selectionAndRevocation() throws {
        let both = try snapshot("a", subjects: ["b", "a"])
        guard case .candidate(let a) = ITorahHostBinding.resolve(both, selection: "") else {
            Issue.record("Missing fixture account")
            return
        }
        #expect(ITorahHostBinding.linkedToken(both, selection: "") == nil)
        #expect(ITorahHostBinding.linkedToken(both, selection: a.fingerprint) == "fixture-a")
        let partialSession = Data(#"{"activeSubject":"a","sessions":[{"account":{"subject":"a","username":"a","display_name":""},"sessionToken":"fixture-a"}]}"#.utf8)
        #expect(ITorahHostBinding.linkedToken(partialSession, selection: a.fingerprint) == nil)
        for changed in [try snapshot("", subjects: ["a"]),
                        try snapshot("b", subjects: ["a", "b"]),
                        try snapshot("a", subjects: ["b"]),
                        try snapshot("a", subjects: ["a", "a"]), Data()] {
            #expect(ITorahHostBinding.linkedToken(changed, selection: a.fingerprint) == nil)
        }
    }
}
