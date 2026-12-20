#if canImport(RealityKit) && (os(iOS) || os(macOS))
import Foundation
import simd

typealias Vector = SIMD3<Float>

extension Array where Element == Double {
    var vector: Vector { Vector(Float(self[0]), Float(self[1]), Float(self[2])) }
}

extension SIMD3 where Scalar == Float {
    var coordinates: [Double] { [Double(x), Double(y), Double(z)] }
}

/// A scene-local presentation state. Never applied to a different document.
public struct SceneCamera: Codable, Equatable, Sendable {
    public var sceneID: String
    public var position: [Double]
    public var target: [Double]
    public var time: Double
    public var selection: String?
    public var variant: String?

    public init(sceneID: String, position: [Double], target: [Double], time: Double = 0,
                selection: String? = nil, variant: String? = nil) {
        self.sceneID = sceneID
        self.position = position
        self.target = target
        self.time = time
        self.selection = selection
        self.variant = variant
    }

    func valid(for id: String) -> Bool {
        sceneID == id && time.isFinite && time >= 0 && [position, target].allSatisfy {
            $0.count == 3 && $0.allSatisfy { $0.isFinite && abs($0) <= 1e9 }
        } && distance(position.vector, target.vector) > 0.0001
    }

    enum Preset: String, CaseIterable {
        case front = "חזית", side = "צד", top = "על", isometric = "איזומטרי"
        var direction: Vector {
            switch self {
            case .front: [0,0,1]
            case .side: [1,0,0]
            case .top: [0,1,0]
            case .isometric: normalize(Vector(1,1,1))
            }
        }
    }

    var up: Vector {
        abs(normalize(position.vector - target.vector).y) > 0.99999 ? [0,0,-1] : [0,1,0]
    }

    mutating func move(dx: Float = 0, dy: Float = 0, pan: Bool = false, zoom: Float = 1) {
        let delta = position.vector - target.vector
        let radius = simd_length(delta)
        if pan {
            let right = normalize(cross(up, delta))
            let shift = (right * -dx + normalize(cross(delta, right)) * dy) * radius
            position = (position.vector + shift).coordinates
            target = (target.vector + shift).coordinates
        } else {
            let yaw = atan2(delta.x, delta.z) - dx * .pi
            let pitch = min(Float.pi / 2, max(-Float.pi / 2, asin(delta.y / radius) + dy * .pi))
            let direction = Vector(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
            position = (target.vector + direction * max(0.001, min(1e8, radius / zoom))).coordinates
        }
    }
}
#endif
