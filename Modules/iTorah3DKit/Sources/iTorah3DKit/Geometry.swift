import Foundation
import iTorahBoardKit

extension SceneNode {
    func read(_ field: String) throws -> Double {
        switch field {
        case "x": position[0]
        case "y": position[1]
        case "z": position[2]
        case "width": size[0]
        case "height": size[1]
        case "depth": size[2]
        case "opacity": opacity
        case "visible": visible ? 1 : 0
        default: throw BoardFailure.unsupported
        }
    }

    mutating func set(_ field: String, _ value: Double) throws {
        guard abs(value) <= 1000 else { throw BoardFailure.malformed }
        switch field {
        case "x": position[0] = value
        case "y": position[1] = value
        case "z": position[2] = value
        case "width" where value > 0: size[0] = value
        case "height" where value > 0: size[1] = value
        case "depth" where value > 0: size[2] = value
        case "opacity" where (0...1).contains(value): opacity = value
        case "visible" where value == 0 || value == 1: visible = value == 1
        default: throw BoardFailure.malformed
        }
    }
}

extension Scene3D {
    func validateScene() throws {
        func check(_ ok: Bool) throws { if !ok { throw BoardFailure.malformed } }
        func vector(_ v: [Double]) -> Bool { v.count == 3 && v.allSatisfy { abs($0) <= 1000 } }
        let map = Dictionary(uniqueKeysWithValues: nodes.map { ($0.id, $0) })
        try check(!nodes.isEmpty && parameters.count <= 256 && variants.count <= 32 &&
                  timeline.count + variants.reduce(0) { $0 + $1.changes.count } <= 4096)
        try check(nodes.reduce(0) { $0 + $1.points.count } <= 20000)
        try check(nodes.reduce(0) { $0 + $1.indices.count } <= 120000)
        try check(document.elements.allSatisfy { $0.x == 0 && $0.y == 0 && $0.width == 0 && $0.height == 0 && $0.rotation == 0 })
        for n in nodes {
            try check(["box","wall","opening","cylinder","plane","path","arrow","measurement","mesh",
                       "label","group","extrusion"].contains(n.kind))
            try check(vector(n.position) && vector(n.size) && vector(n.scale) &&
                      (n.size + n.scale).allSatisfy { $0 > 0 } && n.scale.allSatisfy { $0 <= 10 })
            try check(n.rotation.count == 4 && abs(n.rotation.reduce(0) { $0 + $1*$1 } - 1) < 0.0001)
            try check((0...1).contains(n.opacity) && n.color.utf8.count == 7 && n.color.range(of: "^#[0-9a-fA-F]{6}$", options: .regularExpression) != nil)
            try check((n.label?.utf8.count ?? 0) <= 2048 && n.points.allSatisfy(vector))
            if let hash = n.assetHash { try check(hash.utf8.count == 64 && hash.allSatisfy { $0.isHexDigit && !$0.isUppercase }) }
            try check(n.indices.count <= 60000 && n.indices.count % 3 == 0 && n.indices.allSatisfy(n.points.indices.contains))
            if n.kind == "mesh" { try check(!n.indices.isEmpty) }
            if n.kind == "extrusion" { try check((3...256).contains(n.points.count) && n.points.allSatisfy { $0[1] == 0 }) }
            if ["path","arrow","measurement"].contains(n.kind) { try check(n.points.count >= 2) }
            var parent = n.parentID
            var seen = Set([n.id])
            while let id = parent {
                guard let next = map[id], seen.insert(id).inserted, seen.count <= 12 else { throw BoardFailure.malformed }
                parent = next.parentID
            }
        }
        for ids in [parameters.map(\.id), variants.map(\.id)] {
            try check(ids.allSatisfy { (1...128).contains($0.utf8.count) } && ids.count == Set(ids).count)
        }
        var bindings = Set<[String]>()
        for p in parameters {
            guard var n = map[p.nodeID], (1...128).contains(p.unit.utf8.count), p.min <= p.value, p.value <= p.max,
                  bindings.insert([p.nodeID,p.field]).inserted, try n.read(p.field) == p.value
            else { throw BoardFailure.malformed }
            try n.set(p.field,p.min)
            try n.set(p.field,p.max)
        }
        try check(variants.allSatisfy { (1...2048).contains($0.title.utf8.count) })
        for frames in [timeline] + variants.map(\.changes) {
            var keys = Set<[String]>()
            var ids = Set<String>()
            for f in frames {
                guard var n = map[f.nodeID], (0...86400).contains(f.time), (1...128).contains(f.id.utf8.count), ids.insert(f.id).inserted,
                      keys.insert([f.nodeID,f.field,String(f.time + 0)]).inserted else { throw BoardFailure.malformed }
                try n.set(f.field,f.value)
            }
        }
    }

    public func evaluated(at time: Double, variantID: String? = nil) throws -> [SceneNode] {
        guard time.isFinite, time >= 0 else { throw BoardFailure.malformed }
        var result = nodes
        let indices = Dictionary(uniqueKeysWithValues: nodes.enumerated().map { ($1.id, $0) })
        for frames in Dictionary(grouping: timeline, by: { [$0.nodeID,$0.field] }).values {
            let sorted = frames.sorted { $0.time < $1.time }
            guard let a = sorted.last(where: { $0.time <= time }), let i = indices[a.nodeID] else { continue }
            var value = a.value
            if a.field != "visible", let b = sorted.first(where: { $0.time > time }) {
                value += (b.value-a.value) * ((time-a.time)/(b.time-a.time))
            }
            try result[i].set(a.field,value)
        }
        if let variantID {
            guard let variant = variants.first(where: { $0.id == variantID }) else { throw BoardFailure.unsupported }
            for f in variant.changes {
                if let i = indices[f.nodeID] { try result[i].set(f.field,f.value) }
            }
        }
        return result
    }
}
