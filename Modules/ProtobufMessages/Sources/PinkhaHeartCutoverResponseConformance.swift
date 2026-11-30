// The custom cutover schema is outside Protocol/Commands, and its response
// names are not the "Response" nodes selected by invocation-adoption.stencil.
// Keep these module conformances separate from the generated wire and RPC files.

extension Anytype_PinkhaTorahCutover.SourceReadResponse: ResultWithError {}
extension Anytype_PinkhaTorahCutover.ReadResponse: ResultWithError {}
extension Anytype_PinkhaTorahCutover.AppendResponse: ResultWithError {}
extension Anytype_PinkhaTorahCutover.OperationResponse: ResultWithError {}

extension Anytype_PinkhaTorahCutover.Error: ResponseError {
    public var isNull: Bool {
        code == .null && description_p.isEmpty && issues.isEmpty
    }
}
