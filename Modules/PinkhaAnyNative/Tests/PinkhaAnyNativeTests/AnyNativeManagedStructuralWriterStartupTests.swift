import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyRuntime
@testable import PinkhaAnyNative

/// These use the ordinary original application constructor and actual startup
/// entry points. They do not authenticate, invoke native code or grant consent.
@MainActor
final class AnyNativeManagedStructuralWriterStartupTests: XCTestCase {
    func testUnboundPublicAndPresentationStartsLeaveDirectoryAndOwnerAbsent() async throws {
        for presentation in [false, true] {
            let directory = FileManager.default.temporaryDirectory
                .appendingPathComponent("pro02-native-writer-unbound-" + UUID().uuidString, isDirectory: true)
            let application = try AnyNativeApplication(dataDirectory: directory,
                credentialService: "io.pinkha.writer.unbound." + UUID().uuidString)
            XCTAssertFalse(FileManager.default.fileExists(atPath: directory.path))
            do {
                if presentation {
                    try await application.startPresentationIfNeeded(network: .official,
                        managedReadPolicy: .disabled, managedStructuralWriterPolicy: .experimentalV1)
                } else {
                    try await application.start(network: .official,
                        managedReadPolicy: .disabled, managedStructuralWriterPolicy: .experimentalV1)
                }
                XCTFail("Unbound selection must refuse before Native creates its directory.")
            } catch let error as AnyManagedStructuralWriterSelectionError {
                XCTAssertEqual(error, .unboundProfile)
            }
            let running = await application.isRunning()
            let workspace = await application.currentWorkspace()
            let account = await application.currentAccount()
            let emergency = await application.emergencyStop()
            XCTAssertFalse(running)
            XCTAssertNil(workspace)
            XCTAssertNil(account)
            XCTAssertNil(emergency)
            XCTAssertFalse(FileManager.default.fileExists(atPath: directory.path))
            // The error recovery observation must not read account/vault state
            // under an unbound selected presentation after its failed start.
            do {
                _ = try await application.presentationObservation(managedReadPolicy: .disabled,
                    managedStructuralWriterPolicy: .experimentalV1)
                XCTFail("An unbound presentation must not receive owner observation.")
            } catch let error as AnyManagedStructuralWriterSelectionError {
                XCTAssertEqual(error, .unboundProfile)
            }
        }
    }
}
