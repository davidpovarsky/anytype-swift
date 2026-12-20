import Foundation

public enum BoardValue: Codable, Sendable, Equatable {
    case string(String), number(Double), bool(Bool), object([String: BoardValue]), array([BoardValue]), null

    public init(from decoder: Decoder) throws {
        let c = try decoder.singleValueContainer()
        if c.decodeNil() { self = .null }
        else if let b = try? c.decode(Bool.self) { self = .bool(b) }
        else if let s = try? c.decode(String.self) { self = .string(s) }
        else if let n = try? c.decode(Double.self) { self = .number(n) }
        else if let a = try? c.decode([BoardValue].self) { self = .array(a) }
        else { self = .object(try c.decode([String: BoardValue].self)) }
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.singleValueContainer()
        switch self {
        case .null: try c.encodeNil()
        case let .bool(b): try c.encode(b)
        case let .string(s): try c.encode(s)
        case let .number(n): try c.encode(n)
        case let .array(a): try c.encode(a)
        case let .object(o): try c.encode(o)
        }
    }
}

private struct Field: CodingKey {
    let stringValue: String
    var intValue: Int? { nil }
    init(_ key: String) { stringValue = key }
    init(stringValue: String) { self.init(stringValue) }
    init?(intValue: Int) { nil }
}

public struct BoardDocument: Codable, Sendable, Equatable {
    public var schemaVersion: Int
    public var id: String
    public var accountID: String
    public var workspaceID: String
    public var ownerID: String
    public var revision: Int
    public var elements: [BoardElement]
    public var extensions: [String: BoardValue]
    public private(set) var unknown: [String: BoardValue] = [:]

    public init(
        schemaVersion: Int = 1,
        id: String,
        accountID: String,
        workspaceID: String,
        ownerID: String,
        revision: Int = 0,
        elements: [BoardElement] = [],
        extensions: [String: BoardValue] = [:]
    ) {
        self.schemaVersion = schemaVersion
        self.id = id
        self.accountID = accountID
        self.workspaceID = workspaceID
        self.ownerID = ownerID
        self.revision = revision
        self.elements = elements
        self.extensions = extensions
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: Field.self)
        schemaVersion = try c.decode(Int.self, forKey: Field("schemaVersion"))
        id = try c.decode(String.self, forKey: Field("id"))
        accountID = try c.decode(String.self, forKey: Field("accountID"))
        workspaceID = try c.decode(String.self, forKey: Field("workspaceID"))
        ownerID = try c.decode(String.self, forKey: Field("ownerID"))
        revision = try c.decode(Int.self, forKey: Field("revision"))
        elements = try c.decode([BoardElement].self, forKey: Field("elements"))
        extensions = try c.decode([String: BoardValue].self, forKey: Field("extensions"))
        let known = Set(["schemaVersion", "id", "accountID", "workspaceID", "ownerID", "revision", "elements", "extensions"])
        for key in c.allKeys where !known.contains(key.stringValue) {
            unknown[key.stringValue] = try c.decode(BoardValue.self, forKey: key)
        }
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: Field.self)
        try c.encode(schemaVersion, forKey: Field("schemaVersion"))
        try c.encode(id, forKey: Field("id"))
        try c.encode(accountID, forKey: Field("accountID"))
        try c.encode(workspaceID, forKey: Field("workspaceID"))
        try c.encode(ownerID, forKey: Field("ownerID"))
        try c.encode(revision, forKey: Field("revision"))
        try c.encode(elements, forKey: Field("elements"))
        try c.encode(extensions, forKey: Field("extensions"))
        for (key, value) in unknown { try c.encode(value, forKey: Field(key)) }
    }
}

public struct BoardElement: Codable, Sendable, Equatable {
    public var id: String
    public var kind: String
    public var x: Double
    public var y: Double
    public var width: Double
    public var height: Double
    public var rotation: Double
    public var properties: [String: BoardValue]
    public var extensions: [String: BoardValue]
    public private(set) var unknown: [String: BoardValue] = [:]

    public init(
        id: String,
        kind: String,
        x: Double,
        y: Double,
        width: Double,
        height: Double,
        rotation: Double = 0,
        properties: [String: BoardValue] = [:],
        extensions: [String: BoardValue] = [:]
    ) {
        self.id = id
        self.kind = kind
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.rotation = rotation
        self.properties = properties
        self.extensions = extensions
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: Field.self)
        id = try c.decode(String.self, forKey: Field("id"))
        kind = try c.decode(String.self, forKey: Field("kind"))
        x = try c.decode(Double.self, forKey: Field("x"))
        y = try c.decode(Double.self, forKey: Field("y"))
        width = try c.decode(Double.self, forKey: Field("width"))
        height = try c.decode(Double.self, forKey: Field("height"))
        rotation = try c.decode(Double.self, forKey: Field("rotation"))
        properties = try c.decode([String: BoardValue].self, forKey: Field("properties"))
        extensions = try c.decode([String: BoardValue].self, forKey: Field("extensions"))
        let known = Set(["id", "kind", "x", "y", "width", "height", "rotation", "properties", "extensions"])
        for key in c.allKeys where !known.contains(key.stringValue) {
            unknown[key.stringValue] = try c.decode(BoardValue.self, forKey: key)
        }
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: Field.self)
        try c.encode(id, forKey: Field("id"))
        try c.encode(kind, forKey: Field("kind"))
        try c.encode(x, forKey: Field("x"))
        try c.encode(y, forKey: Field("y"))
        try c.encode(width, forKey: Field("width"))
        try c.encode(height, forKey: Field("height"))
        try c.encode(rotation, forKey: Field("rotation"))
        try c.encode(properties, forKey: Field("properties"))
        try c.encode(extensions, forKey: Field("extensions"))
        for (key, value) in unknown { try c.encode(value, forKey: Field(key)) }
    }
}

public struct BoardOperation: Codable, Sendable, Equatable {
    public var operationID: String
    public var boardID: String
    public var expectedRevision: Int
    public var upsert: [BoardElement]
    public var remove: [String]
    public private(set) var unknown: [String: BoardValue] = [:]

    public init(
        operationID: String,
        boardID: String,
        expectedRevision: Int,
        upsert: [BoardElement] = [],
        remove: [String] = []
    ) {
        self.operationID = operationID
        self.boardID = boardID
        self.expectedRevision = expectedRevision
        self.upsert = upsert
        self.remove = remove
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: Field.self)
        operationID = try c.decode(String.self, forKey: Field("operationID"))
        boardID = try c.decode(String.self, forKey: Field("boardID"))
        expectedRevision = try c.decode(Int.self, forKey: Field("expectedRevision"))
        upsert = try c.decode([BoardElement].self, forKey: Field("upsert"))
        remove = try c.decode([String].self, forKey: Field("remove"))
        let known = Set(["operationID", "boardID", "expectedRevision", "upsert", "remove"])
        for key in c.allKeys where !known.contains(key.stringValue) {
            unknown[key.stringValue] = try c.decode(BoardValue.self, forKey: key)
        }
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: Field.self)
        try c.encode(operationID, forKey: Field("operationID"))
        try c.encode(boardID, forKey: Field("boardID"))
        try c.encode(expectedRevision, forKey: Field("expectedRevision"))
        try c.encode(upsert, forKey: Field("upsert"))
        try c.encode(remove, forKey: Field("remove"))
        for (key, value) in unknown { try c.encode(value, forKey: Field(key)) }
    }
}

