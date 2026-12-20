#if os(macOS)
import AppKit
import SwiftUI
import XCTest
import iTorah3DKit
import iTorah3DApple

@MainActor
final class HostedEditorTests: XCTestCase {
    func testEditorCameraAndRTLLayout() async throws {
        _ = NSApplication.shared
        let fixture = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Fixtures/mavoy.json")
        let scene = try JSONDecoder().decode(Scene3D.self, from: Data(contentsOf: fixture))
        var published: SceneCamera?
        let binding = Binding<SceneCamera?>(get: { published }, set: { published = $0 })
        let editor = Torah3DEditor(scene: .constant(scene), camera: binding)
            .environment(\.layoutDirection, .rightToLeft)
            .environment(\.locale, Locale(identifier: "he_IL"))
            .padding()
            .frame(width: 680, height: 640)
        let host = NSHostingView(rootView: editor)
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 680, height: 640),
                              styleMask: .borderless, backing: .buffered, defer: false)
        window.contentView = host
        window.orderBack(nil)
        defer { window.orderOut(nil); window.contentView = nil }
        for _ in 0..<60 {
            if published != nil { break }
            try await Task.sleep(for: .milliseconds(50))
        }
        XCTAssertEqual(published?.sceneID, scene.document.id)
        XCTAssertEqual(host.bounds.width, 680, accuracy: 1)
        if let path = ProcessInfo.processInfo.environment["REALITY_EVIDENCE"] {
            try await Task.sleep(for: .milliseconds(500))
            let rep = try XCTUnwrap(host.bitmapImageRepForCachingDisplay(in: host.bounds))
            host.cacheDisplay(in: host.bounds, to: rep)
            let pixels = try XCTUnwrap(rep.representation(using: .png, properties: [:]))
            try pixels.write(to: URL(fileURLWithPath: path).appendingPathComponent("editor-chrome.png"))
        }
    }
}
#endif
