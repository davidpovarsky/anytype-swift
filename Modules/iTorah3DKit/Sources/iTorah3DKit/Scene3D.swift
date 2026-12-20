import Foundation
import iTorahBoardKit

func cast<T: Encodable, U: Decodable>(_ input: T) throws -> U {
    try JSONDecoder().decode(U.self, from: JSONEncoder().encode(input))
}

public struct Scene3D: Codable, Equatable, Sendable {
    public let document: BoardDocument
    public let nodes: [SceneNode]
    public let parameters: [SceneParameter]
    public let timeline: [SceneKeyframe]
    public let variants: [SceneVariant]
    public let metadata: [String: BoardValue]
    public static let editableKinds: Set<String> = ["scene3D", "node3D"]

    public init(from decoder: Decoder) throws { try self.init(document: BoardDocument(from: decoder)) }
    public func encode(to encoder: Encoder) throws { try document.encode(to: encoder) }

    public init(document: BoardDocument) throws {
        try document.validate()
        guard let root = document.elements.first, root.kind == "scene3D", root.id == "scene",
              root.properties["version"] == .number(1), root.properties["axes"] == .string("RH_Y_UP"),
              root.properties["unit"] == .string("conceptual"), document.elements.count <= 513
        else { throw BoardFailure.unsupported }
        self.document = document
        parameters = try cast(root.properties["parameters"])
        timeline = try cast(root.properties["timeline"])
        variants = try cast(root.properties["variants"])
        metadata = try cast(root.properties["metadata"])
        nodes = try document.elements.dropFirst().map { element in
            let node: SceneNode = try cast(element.properties["node"])
            guard element.kind == "node3D", node.id == element.id else { throw BoardFailure.malformed }
            return node
        }
        try validateScene()
    }

    public static func make(id: String, accountID: String, workspaceID: String, ownerID: String,
                            nodes: [SceneNode], parameters: [SceneParameter] = [],
                            timeline: [SceneKeyframe] = [], variants: [SceneVariant] = [],
                            metadata: [String: BoardValue] = [:]) throws -> Self {
        let root = BoardElement(id: "scene", kind: "scene3D", x: 0, y: 0, width: 0, height: 0, properties: [
            "version": .number(1), "axes": .string("RH_Y_UP"), "unit": .string("conceptual"),
            "parameters": try cast(parameters), "timeline": try cast(timeline),
            "variants": try cast(variants), "metadata": .object(metadata)
        ])
        let items = try nodes.map {
            BoardElement(id: $0.id, kind: "node3D", x: 0, y: 0, width: 0, height: 0,
                         properties: ["node": try cast($0)])
        }
        return try Self(document: BoardDocument(id: id, accountID: accountID, workspaceID: workspaceID,
                                                ownerID: ownerID, elements: [root] + items))
    }

    public func adding(_ node: SceneNode) throws -> Self {
        var draft = document
        draft.elements.append(BoardElement(id: node.id, kind: "node3D", x: 0, y: 0, width: 0, height: 0,
                                           properties: ["node": try cast(node)]))
        return try Self(document: draft)
    }

    /// Refuse to orphan children, parameter bindings, tracks or variants.
    public func removing(nodeID: String) throws -> Self {
        guard nodes.contains(where: { $0.id == nodeID }) else { throw BoardFailure.malformed }
        var draft = document
        draft.elements.removeAll { $0.id == nodeID }
        return try Self(document: draft)
    }

    public func replacing(_ node: SceneNode) throws -> Self {
        guard let i = nodes.firstIndex(where: { $0.id == node.id }),
              case .object(var fields) = document.elements[i+1].properties["node"]
        else { throw BoardFailure.malformed }
        var draft = document
        let old: [String: BoardValue] = try cast(nodes[i])
        for key in old.keys { fields.removeValue(forKey: key) }
        let values: [String: BoardValue] = try cast(node)
        fields.merge(values) { _, new in new }
        draft.elements[i+1].properties["node"] = .object(fields)
        if case .array(var entries) = draft.elements[0].properties["parameters"] {
            for (j, p) in parameters.enumerated() where p.nodeID == node.id {
                guard case .object(var entry) = entries[j] else { throw BoardFailure.malformed }
                entry["value"] = .number(try node.read(p.field))
                entries[j] = .object(entry)
            }
            draft.elements[0].properties["parameters"] = .array(entries)
        }
        return try Self(document: draft)
    }

    public func setting(parameterID: String, value: Double) throws -> Self {
        guard let p = parameters.first(where: { $0.id == parameterID }), value >= p.min, value <= p.max,
              var node = nodes.first(where: { $0.id == p.nodeID }) else { throw BoardFailure.malformed }
        try node.set(p.field, value)
        return try replacing(node)
    }

    public func operation(from original: Self, operationID: String) throws -> BoardOperation {
        let before = original.document
        guard document.id == before.id, document.ownerID == before.ownerID,
              document.accountID == before.accountID, document.workspaceID == before.workspaceID,
              document.revision == before.revision else { throw BoardFailure.invalidScope }
        let old = Dictionary(uniqueKeysWithValues: before.elements.map { ($0.id, $0) })
        let ids = Set(document.elements.map(\.id))
        let op = BoardOperation(operationID: operationID, boardID: before.id, expectedRevision: before.revision,
                                upsert: document.elements.filter { old[$0.id] != $0 },
                                remove: before.elements.map(\.id).filter { !ids.contains($0) })
        var expected = document
        expected.revision += 1
        guard try original.applying(op).document == expected else { throw BoardFailure.unsupported }
        return op
    }

    public func applying(_ op: BoardOperation) throws -> Self {
        try Self(document: document.applying(op, editableKinds: Self.editableKinds))
    }
}
