import PinkhaAnyEngine
import PinkhaAnyIntegration

extension AnyManagedWorkspaceService {
    /// Display hint for a native file picker. The mutation itself always
    /// revalidates the writer against the signed root at its durable append.
    public func hasCurrentWriteAccess() async throws -> Bool {
        try await documents.owner.perform { lease in
            try await documents.client.requireNativeAccountRun(documents.binding)
            let member = try await documents.client.requestJSON(method: "GET",
                path: ["v1", "spaces", lease.workspace.spaceID, "members", "me"],
                authorize: { try await lease.validate() })
            try AnyHTTPTorahTargetAccess.validateMember(member, workspace: lease.workspace, intent: .read)
            try await documents.client.requireNativeAccountRun(documents.binding)
            try await lease.validate()
            return ["owner", "admin", "writer"].contains(member["permission"]?.string ?? "")
        }
    }
}
