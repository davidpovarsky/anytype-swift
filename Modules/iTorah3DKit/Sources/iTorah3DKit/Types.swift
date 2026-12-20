import Foundation
import iTorahBoardKit

public struct SceneNode: Codable, Equatable, Sendable {
    public var id: String
    public var kind: String
    public var position: [Double]
    public var size: [Double]
    public var rotation: [Double]
    public var scale: [Double]
    public var color: String
    public var opacity: Double
    public var visible: Bool
    public var parentID: String?
    public var label: String?
    public var points: [[Double]]
    public var indices: [Int]
    public var assetHash: String?

    public init(
        id: String,
        kind: String,
        position: [Double],
        size: [Double],
        rotation: [Double] = [0,0,0,1],
        scale: [Double] = [1,1,1],
        color: String = "#808080",
        opacity: Double = 1,
        visible: Bool = true,
        parentID: String? = nil,
        label: String? = nil,
        points: [[Double]] = [],
        indices: [Int] = [],
        assetHash: String? = nil
    ) {
        self.id = id
        self.kind = kind
        self.position = position
        self.size = size
        self.rotation = rotation
        self.scale = scale
        self.color = color
        self.opacity = opacity
        self.visible = visible
        self.parentID = parentID
        self.label = label
        self.points = points
        self.indices = indices
        self.assetHash = assetHash
    }
}

public struct SceneParameter: Codable, Equatable, Sendable {
    public var id: String
    public var nodeID: String
    public var field: String
    public var min: Double
    public var max: Double
    public var value: Double
    public var unit: String

    public init(
        id: String,
        nodeID: String,
        field: String,
        min: Double,
        max: Double,
        value: Double,
        unit: String
    ) {
        self.id = id
        self.nodeID = nodeID
        self.field = field
        self.min = min
        self.max = max
        self.value = value
        self.unit = unit
    }
}

public struct SceneKeyframe: Codable, Equatable, Sendable {
    public var id: String
    public var nodeID: String
    public var time: Double
    public var field: String
    public var value: Double

    public init(
        id: String,
        nodeID: String,
        time: Double,
        field: String,
        value: Double
    ) {
        self.id = id
        self.nodeID = nodeID
        self.time = time
        self.field = field
        self.value = value
    }
}

public struct SceneVariant: Codable, Equatable, Sendable {
    public var id: String
    public var title: String
    public var changes: [SceneKeyframe]

    public init(
        id: String,
        title: String,
        changes: [SceneKeyframe]
    ) {
        self.id = id
        self.title = title
        self.changes = changes
    }
}

public struct Scene3DReference: Codable, Equatable, Sendable {
    public var id: String
    public var revision: Int
    public var variantID: String?

    public init(
        id: String,
        revision: Int,
        variantID: String? = nil
    ) {
        self.id = id
        self.revision = revision
        self.variantID = variantID
    }
}
public typealias VisualizationReference = Scene3DReference

