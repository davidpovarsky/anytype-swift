import Foundation
import Testing
import PinkhaHanlinCore

@Suite("MiniApps return navigation identity")
@MainActor
struct PinkhaMiniAppsReturnQueueTests {
    private func target(_ id: UUID = UUID(), engine: String = "heart",
                        account: String = "account-a", space: String = "space-a",
                        document: String = "document-a", scene: String? = "scene-a")
        -> PinkhaMiniAppsReturnQueue.Target {
        .init(requestID: id, engineID: engine, accountID: account,
              spaceID: space, documentID: document, sceneID: scene)
    }

    @Test func coldReturnWaitsForSelectedAccountAndHomeReadiness() {
        let queue = PinkhaMiniAppsReturnQueue()
        let callback = target()
        #expect(queue.retain(callback))
        #expect(queue.nextNavigation(engineID: "heart", accountID: "", ready: true) == nil)
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: false) == nil)
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-b", ready: true) == nil)
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: true) == callback)
    }

    @Test func engineHoldKeepsCallbackUntilOriginalEngineResumes() {
        let queue = PinkhaMiniAppsReturnQueue()
        let callback = target()
        queue.retain(callback)
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", ready: true) == nil)
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: false) == nil)
        queue.suspendNavigation()
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: true) == callback)
    }

    @Test func duplicateCallbackCannotReplaceIdentityOrDispatchTwice() {
        let queue = PinkhaMiniAppsReturnQueue()
        let callback = target()
        #expect(queue.retain(callback))
        #expect(queue.retain(callback))
        #expect(!queue.retain(target(callback.requestID, account: "account-b")))
        #expect(!queue.retain(target(callback.requestID, space: "space-b")))
        #expect(!queue.retain(target(callback.requestID, document: "document-b")))
        #expect(!queue.retain(target(callback.requestID, engine: "any")))
        #expect(queue.beginNavigation(callback))
        #expect(!queue.beginNavigation(callback))
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: true) == nil)
        #expect(queue.pending(engineID: "heart", accountID: "account-a") == [callback])
    }

    @Test func accountChangeRevokesNavigationAndPreservesOriginalCallback() {
        let queue = PinkhaMiniAppsReturnQueue()
        let callback = target()
        queue.retain(callback)
        queue.beginNavigation(callback)
        queue.suspendNavigation()
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-b", ready: true) == nil)
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: true) == callback)
        #expect(queue.beginNavigation(callback))
    }

    @Test func onlyExactMountedDocumentCanFinishNavigation() {
        let queue = PinkhaMiniAppsReturnQueue()
        let callback = target()
        queue.retain(callback)
        #expect(!queue.didReachEditor(target(callback.requestID, account: "account-b")))
        #expect(!queue.didReachEditor(target(callback.requestID, space: "space-b")))
        #expect(!queue.didReachEditor(target(callback.requestID, document: "document-b")))
        #expect(!queue.didReachEditor(target(callback.requestID, scene: "scene-b")))
        #expect(queue.didReachEditor(callback))
        #expect(!queue.didReachEditor(callback))
        #expect(queue.pending(engineID: "heart", accountID: "account-a").isEmpty)
    }

    @Test func queuedCallbacksDoNotReplaceInFlightNavigation() {
        let queue = PinkhaMiniAppsReturnQueue()
        let first = target()
        let otherAccount = target(account: "account-b")
        let second = target(document: "document-b")
        queue.retain(first)
        queue.retain(otherAccount)
        queue.retain(second)
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: true) == first)
        queue.beginNavigation(first)
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: true) == nil)
        queue.didReachEditor(first)
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: true) == second)
        #expect(queue.pending(engineID: "heart", accountID: "account-b") == [otherAccount])
    }

    @Test func identityComparisonUsesOriginalBytesNotUnicodeNormalization() {
        let queue = PinkhaMiniAppsReturnQueue()
        let callback = target(account: "\u{e9}")
        let decomposed = "e\u{301}"
        #expect(callback.accountID == decomposed)
        queue.retain(callback)
        #expect(queue.nextNavigation(engineID: "heart", accountID: decomposed, ready: true) == nil)
        #expect(!queue.retain(target(callback.requestID, account: decomposed)))
        #expect(!callback.matches(engineID: "heart", accountID: decomposed,
                                 spaceID: "space-a", documentID: "document-a"))
    }

    @Test func resultAdmissionRequiresTheOriginalSceneAndExactScope() {
        let composed = "\u{e9}"
        let decomposed = "e\u{301}"
        let callback = target(account: composed, space: composed, document: composed, scene: composed)
        func accepts(_ value: PinkhaMiniAppsReturnQueue.Target, account: String, space: String,
                     document: String, scene: String?) -> Bool {
            value.matchesEditor(engineID: "heart", accountID: account, spaceID: space,
                                documentID: document, sceneID: scene)
        }
        #expect(accepts(callback, account: composed, space: composed, document: composed, scene: composed))
        #expect(!accepts(callback, account: decomposed, space: composed, document: composed, scene: composed))
        #expect(!accepts(callback, account: composed, space: decomposed, document: composed, scene: composed))
        #expect(!accepts(callback, account: composed, space: composed, document: decomposed, scene: composed))
        #expect(!accepts(callback, account: composed, space: composed, document: composed, scene: decomposed))
        #expect(!accepts(callback, account: composed, space: composed, document: composed, scene: nil))
        #expect(accepts(target(scene: nil), account: "account-a", space: "space-a",
                        document: "document-a", scene: "scene-b"))
    }

    @Test func anyResultStaysPendingWhenEditorMovesBetweenScenes() {
        let queue = PinkhaMiniAppsReturnQueue()
        let callback = target(engine: "any")
        #expect(queue.retain(callback))
        #expect(queue.beginNavigation(callback))
        func matches(_ scene: String?) -> Bool {
            callback.matchesEditor(engineID: "any", accountID: "account-a",
                                   spaceID: "space-a", documentID: "document-a", sceneID: scene)
        }
        #expect(matches("scene-a"))
        #expect(!matches("scene-b"))
        #expect(!matches(nil))
        #expect(queue.pending(engineID: "any", accountID: "account-a", spaceID: "space-a") == [callback])
        #expect(matches("scene-a"))
        #expect(queue.didReachEditor(callback))
        #expect(!queue.didReachEditor(callback))
    }

    @Test func malformedSceneCannotBlockFollowingReturns() {
        let queue = PinkhaMiniAppsReturnQueue()
        #expect(!queue.retain(target(scene: "")))
        #expect(!queue.retain(target(scene: "bad\u{0}scene")))
        let valid = target()
        #expect(queue.retain(valid))
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: true) == valid)
    }

    @Test func invalidOrUnretainedTargetsNeverNavigate() {
        let queue = PinkhaMiniAppsReturnQueue()
        #expect(!queue.retain(target(account: "")))
        #expect(!queue.retain(target(space: "bad\u{0}space")))
        #expect(!queue.retain(target(document: "")))
        #expect(!queue.beginNavigation(target()))
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: true) == nil)
    }

    @Test func anyReturnsRemainOrderedWithinTheirOriginalSpace() {
        let queue = PinkhaMiniAppsReturnQueue()
        let first = target(engine: "any")
        let otherSpace = target(engine: "any", space: "space-b")
        let otherAccount = target(engine: "any", account: "account-b")
        let second = target(engine: "any", document: "document-b")
        for value in [first, otherSpace, otherAccount, second] { #expect(queue.retain(value)) }
        #expect(queue.pending(engineID: "any", accountID: "account-a", spaceID: "space-a") == [first, second])
        #expect(queue.pending(engineID: "any", accountID: "account-a", spaceID: "space-b") == [otherSpace])
        #expect(queue.pending(engineID: "any", accountID: "account-b", spaceID: "space-a") == [otherAccount])
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "space-a", ready: false) == nil)
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "space-a", ready: true) == first)
    }

    @Test func navigationAloneDoesNotRemoveAResultWaitingForItsConsumer() {
        let queue = PinkhaMiniAppsReturnQueue()
        let first = target(engine: "any")
        let second = target(engine: "any", document: "document-b")
        let otherSpace = target(engine: "any", space: "space-b")
        for value in [first, second, otherSpace] { #expect(queue.retain(value)) }
        #expect(queue.beginNavigation(first))
        #expect(queue.pending(engineID: "any", accountID: "account-a", spaceID: "space-a") == [first, second])
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "space-a", ready: true) == nil)
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "space-b", ready: true) == otherSpace)
        #expect(queue.didReachEditor(first))
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "space-a", ready: true) == second)
    }

    @Test func suspendingOneWorkspacePreservesOtherNavigationOwners() {
        let queue = PinkhaMiniAppsReturnQueue()
        let active = target(engine: "any")
        let otherSpace = target(engine: "any", space: "space-b")
        let otherAccount = target(engine: "any", account: "account-b")
        let heart = target()
        for value in [active, otherSpace, otherAccount, heart] {
            #expect(queue.retain(value))
            #expect(queue.beginNavigation(value))
        }
        queue.suspendNavigation(engineID: "any", accountID: "account-a", spaceID: "space-a")
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "space-a", ready: true) == active)
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "space-b", ready: true) == nil)
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-b", spaceID: "space-a", ready: true) == nil)
        #expect(queue.nextNavigation(engineID: "heart", accountID: "account-a", ready: true) == nil)
        #expect(queue.pending(engineID: "any", accountID: "account-a") == [active, otherSpace])
        #expect(queue.pending(engineID: "heart", accountID: "account-a") == [heart])
    }

    @Test func revokedEditorCanSuspendOnlyItsExactRetainedTarget() {
        let queue = PinkhaMiniAppsReturnQueue()
        let callback = target(engine: "any")
        #expect(queue.retain(callback))
        #expect(queue.beginNavigation(callback))
        queue.suspendNavigation(target(callback.requestID, engine: "any", scene: "other-scene"))
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "space-a", ready: true) == nil)
        queue.suspendNavigation(callback)
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "space-a", ready: true) == callback)
        #expect(queue.beginNavigation(callback))
        #expect(queue.pending(engineID: "any", accountID: "account-a", spaceID: "space-a") == [callback])
    }

    @Test func workspaceRoutingAndSuspensionUseExactSpaceBytes() {
        let queue = PinkhaMiniAppsReturnQueue()
        let callback = target(engine: "any", space: "\u{e9}")
        let decomposed = "e\u{301}"
        #expect(callback.spaceID == decomposed)
        #expect(queue.retain(callback))
        #expect(queue.pending(engineID: "any", accountID: "account-a", spaceID: decomposed).isEmpty)
        #expect(queue.pending(engineID: "any", accountID: "account-a", spaceID: "").isEmpty)
        #expect(queue.beginNavigation(callback))
        queue.suspendNavigation(engineID: "any", accountID: "account-a", spaceID: decomposed)
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "\u{e9}", ready: true) == nil)
        queue.suspendNavigation(engineID: "any", accountID: "account-a", spaceID: "\u{e9}")
        #expect(queue.nextNavigation(engineID: "any", accountID: "account-a", spaceID: "\u{e9}", ready: true) == callback)
    }
}
