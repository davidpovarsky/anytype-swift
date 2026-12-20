#if canImport(RealityKit) && (os(iOS) || os(macOS))
import RealityKit
import SwiftUI
import iTorah3DKit
#if os(macOS)
typealias Tint = NSColor
#else
typealias Tint = UIColor
#endif

@_spi(Acceptance) @MainActor
public func validateRealityScene(_ scene: Scene3D) throws -> Int {
    let renderer = SceneRenderer()
    try renderer.render(scene.nodes, id: scene.document.id, selection: nil)
    return renderer.objects.count
}

@MainActor
final class SceneRenderer {
    let root = Entity()
    let world = Entity()
    let camera = PerspectiveCamera()
    private(set) var objects = [String: Entity]()
    private var previous = [String: SceneNode]()
    private var highlighted: String?
    private(set) var center = Vector.zero
    private(set) var radius: Float = 1
    private var documentID: String?
    private var primitives = [String: MeshResource]()

    init() {
        root.addChild(world)
        root.addChild(camera)
        camera.camera.fieldOfViewInDegrees = 50
        camera.camera.fieldOfViewOrientation = .vertical
        for (location, lux) in [(Vector(3,6,5), 3200), (Vector(-4,1,-2), 1250)] {
            let light = DirectionalLight()
            light.light.intensity = Float(lux)
            light.look(at: .zero, from: location, relativeTo: nil)
            root.addChild(light)
        }
    }

    func fit(_ state: inout SceneCamera, _ preset: SceneCamera.Preset, aspect: Float) {
        let halfAngle = atan(tan(Float.pi * 25 / 180) * min(1, max(0.05, aspect)))
        state.target = center.coordinates
        state.position = (center + preset.direction * (radius * 1.08 / sin(halfAngle))).coordinates
    }

    func point(_ state: SceneCamera) {
        let distance = simd_distance(state.position.vector, center)
        camera.camera.near = max(0.00001, radius / 10000)
        camera.camera.far = max(distance + 5 * radius, 10)
        camera.look(at: state.target.vector, from: state.position.vector, upVector: state.up, relativeTo: nil)
    }

    func render(_ nodes: [SceneNode], id: String, selection: String?) throws {
        let ids = Set(nodes.map(\.id))
        for (key, entity) in objects where !ids.contains(key) {
            entity.removeFromParent()
            objects.removeValue(forKey: key)
        }
        for node in nodes {
            let object = objects[node.id] ?? Entity()
            object.name = node.id
            objects[node.id] = object
        }
        for node in nodes {
            guard let object = objects[node.id] else { continue }
            let parent = node.parentID.flatMap { objects[$0] } ?? world
            if object.parent !== parent { object.setParent(parent) }
            let old = previous[node.id]
            if old == node && (highlighted == node.id) == (selection == node.id) { continue }
            object.position = node.position.vector
            object.scale = node.scale.vector
            let q = node.rotation
            object.orientation = simd_quatf(ix: Float(q[0]), iy: Float(q[1]), iz: Float(q[2]), r: Float(q[3])).normalized
            object.isEnabled = node.visible
            if old?.kind != node.kind || old?.points != node.points || old?.indices != node.indices ||
                old?.size != node.size || old?.label != node.label || old?.color != node.color ||
                old?.opacity != node.opacity || (highlighted == node.id) != (selection == node.id) {
                // Keep child nodes and their stable identities when a parent's shape changes.
                let shape = try geometry(node, selected: node.id == selection)
                object.children.first { $0.name.isEmpty }?.removeFromParent()
                object.addChild(shape)
            }
        }
        previous = Dictionary(uniqueKeysWithValues: nodes.map { ($0.id, $0) })
        highlighted = selection
        if documentID != id {
            documentID = id
            measure()
        }
    }

    func measure() {
        let bounds = world.visualBounds(relativeTo: nil)
        guard bounds.boundingRadius.isFinite, bounds.boundingRadius > 0 else {
            center = .zero
            radius = 1
            return
        }
        center = bounds.center
        radius = bounds.boundingRadius
    }

    private func geometry(_ node: SceneNode, selected: Bool) throws -> Entity {
        let shape = Entity()
        let rgb = UInt32(node.color.dropFirst(), radix: 16) ?? 0x808080
        let tint = Tint(red: CGFloat((rgb >> 16) & 255) / 255, green: CGFloat((rgb >> 8) & 255) / 255,
                        blue: CGFloat(rgb & 255) / 255, alpha: CGFloat(node.opacity))
        var material = SimpleMaterial(color: selected ? .systemOrange : tint, roughness: 0.8, isMetallic: false)
        material.faceCulling = .none
        let size = node.size.vector
        func primitive(_ key: String, _ make: @autoclosure () -> MeshResource) -> MeshResource {
            if let mesh = primitives[key] { return mesh }
            let mesh = make()
            primitives[key] = mesh
            return mesh
        }
        @discardableResult
        func add(_ mesh: MeshResource, scale: Vector = .one, at position: Vector = .zero) -> ModelEntity {
            let model = ModelEntity(mesh: mesh, materials: [material])
            model.name = node.id
            model.scale = scale
            model.position = position
            model.components.set(InputTargetComponent())
            let bounds = mesh.bounds
            let collision = ShapeResource.generateBox(size: simd_max(bounds.extents, Vector(repeating: 0.01)))
            model.components.set(CollisionComponent(shapes: [collision.offsetBy(translation: bounds.center)]))
            shape.addChild(model)
            return model
        }

        switch node.kind {
        case "group": break
        case "plane":
            add(primitive("plane", .generatePlane(width: 1, depth: 1)), scale: [size.x, 1, size.z])
        case "cylinder":
            add(primitive("cylinder", .generateCylinder(height: 1, radius: 0.5)), scale: size)
        case "label":
            let text = MeshResource.generateText(node.label ?? node.id, extrusionDepth: 0.01,
                                                 font: .systemFont(ofSize: 1))
            let factor = min(size.x / max(0.001, text.bounds.extents.x), size.y / max(0.001, text.bounds.extents.y))
            add(text, scale: Vector(repeating: factor), at: -text.bounds.center * factor)
        case "opening":
            let width = min(size.x, size.y) * 0.06
            let box = primitive("box", .generateBox(size: 1))
            for sign: Float in [-1, 1] {
                add(box, scale: [width, size.y, size.z], at: [sign * (size.x - width) / 2, 0, 0])
            }
            add(box, scale: [size.x, width, size.z], at: [0,(size.y - width) / 2,0])
        case "mesh", "extrusion":
            var descriptor = MeshDescriptor()
            var vertices = node.points.map(\.vector)
            var triangles = node.indices.map { UInt32($0) }
            if node.kind == "extrusion" {
                let count = UInt32(vertices.count)
                let offset = Vector(0, size.y / 2, 0)
                vertices = vertices.map { $0 - offset } + vertices.map { $0 + offset }
                triangles = []
                for i in 1..<(count - 1) {
                    triangles += [0, i, i + 1, count, count + i + 1, count + i]
                }
                for i in 0..<count {
                    let j = (i + 1) % count
                    triangles += [i, j, i + count, j, j + count, i + count]
                }
            }
            descriptor.positions = MeshBuffers.Positions(vertices)
            descriptor.primitives = .triangles(triangles)
            add(try MeshResource.generate(from: [descriptor]))
        case "path", "arrow", "measurement":
            let points = node.points.map(\.vector)
            let thickness = max(0.002, min(size.x, size.y, size.z) * 0.05)
            for (a, b) in zip(points, points.dropFirst()) {
                let length = simd_distance(a, b)
                guard length > 0 else { continue }
                let beam = add(primitive("cylinder", .generateCylinder(height: 1, radius: 0.5)),
                               scale: [thickness, length, thickness], at: (a+b)/2)
                beam.orientation = simd_quatf(from: [0,1,0], to: normalize(b-a))
                if node.kind == "arrow", b == points.last {
                    let height = min(thickness * 5, length / 3)
                    let tip = add(primitive("cone", .generateCone(height: 1, radius: 0.5)),
                                  scale: [3 * thickness, height, 3 * thickness], at: b - normalize(b-a) * height / 2)
                    tip.orientation = beam.orientation
                }
            }
            if node.kind == "measurement" {
                for endpoint in [points.first, points.last].compactMap({ $0 }) {
                    add(primitive("dot", .generateSphere(radius: 1)), scale: Vector(repeating: thickness), at: endpoint)
                }
            }
        default:
            add(primitive("box", .generateBox(size: 1)), scale: size)
        }
        return shape
    }
}
#endif
