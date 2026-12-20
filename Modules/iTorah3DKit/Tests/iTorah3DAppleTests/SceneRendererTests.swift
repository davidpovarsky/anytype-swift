#if canImport(RealityKit) && (os(iOS) || os(macOS))
import XCTest
import RealityKit
import Metal
import CoreImage
import iTorah3DKit
@testable import iTorah3DApple

@MainActor
final class SceneRendererTests: XCTestCase {
    private func fixture() throws -> Scene3D {
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Fixtures/mavoy.json")
        return try JSONDecoder().decode(Scene3D.self, from: Data(contentsOf: url))
    }

    func testCamera() throws {
        var view = SceneCamera(sceneID: "one", position: [0,0,5], target: [0,0,0])
        XCTAssertFalse(view.valid(for: "two"))
        view.move(dx: 0.5)
        XCTAssertEqual(view.position[0], -5, accuracy: 0.001)
        view.move(dy: 0.1, pan: true)
        XCTAssertEqual(view.target[1], 0.5, accuracy: 0.001)
        view.move(zoom: 2)
        XCTAssertEqual(view.position[0], -2.5, accuracy: 0.001)
        XCTAssertEqual(try JSONDecoder().decode(SceneCamera.self, from: JSONEncoder().encode(view)), view)
        view.position = []
        XCTAssertFalse(view.valid(for: "one"))
    }

    func testStableIdentityAndChanges() throws {
        let scene = try fixture()
        let renderer = SceneRenderer()
        try renderer.render(scene.nodes, id: scene.document.id, selection: nil)
        let beam = try XCTUnwrap(renderer.objects["beam"])
        let before = beam.visualBounds(relativeTo: nil)
        let changed = try scene.setting(parameterID: "height", value: 0.75)
        try renderer.render(changed.nodes, id: scene.document.id, selection: "beam")
        XCTAssertTrue(renderer.objects["beam"] === beam)
        XCTAssertGreaterThan(beam.visualBounds(relativeTo: nil).extents.y, before.extents.y)
        try renderer.render([], id: "empty", selection: nil)
        XCTAssertTrue(renderer.objects.isEmpty)
        XCTAssertNil(beam.parent)
    }

    func testNativePixels() async throws {
        let scene = try fixture()
        try await checkPixels(scene, requireColor: true)
    }

    func testAuthorizedProposalPixels() async throws {
        guard let path = ProcessInfo.processInfo.environment["VIS_PROPOSAL_JSON"] else {
            throw XCTSkip("Requires a synthetic scene from the Hanlin tool dispatcher")
        }
        let bytes = try Data(contentsOf: URL(fileURLWithPath: path))
        let scene = try JSONDecoder().decode(Scene3D.self, from: bytes)
        try await checkPixels(scene, requireColor: false)
    }

    private func checkPixels(_ scene: Scene3D, requireColor: Bool) async throws {
        let renderer = SceneRenderer()
        let engine = try RealityRenderer()
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let format = MTLPixelFormat.bgra8Unorm_srgb
        let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: 720, height: 540, mipmapped: false)
        spec.usage = [.renderTarget, .shaderRead]
        spec.storageMode = .shared
        let texture = try XCTUnwrap(device.makeTexture(descriptor: spec))
        let output = try RealityRenderer.CameraOutput(.singleProjection(colorTexture: texture))
        engine.entities.append(renderer.root)
        engine.activeCamera = renderer.camera
        engine.cameraSettings.colorBackground = .color(CGColor(gray: 0.94, alpha: 1))
        var camera = SceneCamera(sceneID: scene.document.id, position: [1,1,1], target: [0,0,0])
        var first = [UInt8]()
        let start = Date()
        for frame in 0..<14 {
            let nodes = try scene.evaluated(at: Double(frame) / 10)
            try renderer.render(nodes, id: scene.document.id, selection: frame > 6 ? "beam" : nil)
            renderer.fit(&camera, frame > 6 ? .front : .isometric, aspect: 4 / 3)
            renderer.point(camera)
            let done = expectation(description: "GPU completion")
            try engine.updateAndRender(deltaTime: 1 / 60, cameraOutput: output, onComplete: { _ in done.fulfill() })
            await fulfillment(of: [done], timeout: 15)
            guard frame == 6 || frame == 13 else { continue }
            var pixels = [UInt8](repeating: 0, count: 720 * 540 * 4)
            texture.getBytes(&pixels, bytesPerRow: 720 * 4, from: MTLRegionMake2D(0,0,720,540), mipmapLevel: 0)
            let colored = stride(from: 0, to: pixels.count, by: 4).filter { abs(Int(pixels[$0]) - Int(pixels[$0 + 2])) > 8 }.count
            if requireColor { XCTAssertGreaterThan(colored, 1000) }
            let foreground = stride(from: 0, to: pixels.count, by: 4).filter { offset in
                (0...2).contains { abs(Int(pixels[offset + $0]) - Int(pixels[$0])) > 12 }
            }.count
            XCTAssertGreaterThan(foreground, 1000)
            print("REALITY foreground=\(foreground)")
            if frame == 6 { first = pixels } else { XCTAssertFalse(first == pixels) }
            print("REALITY frame=\(frame) colored=\(colored)")
            if let path = ProcessInfo.processInfo.environment["REALITY_EVIDENCE"] {
                let image = CIImage(bitmapData: Data(pixels), bytesPerRow: 720 * 4, size: CGSize(width: 720, height: 540),
                                    format: .BGRA8, colorSpace: CGColorSpaceCreateDeviceRGB())
                let prefix = requireColor ? "scene" : "proposal"
                let url = URL(fileURLWithPath: path).appendingPathComponent("\(prefix)-\(frame).png")
                try CIContext().writePNGRepresentation(of: image, to: url, format: .RGBA8, colorSpace: CGColorSpaceCreateDeviceRGB())
            }
        }
        print("REALITY 14 sequential offscreen frames incl. capture seconds=\(-start.timeIntervalSinceNow)")
    }
}
#endif
