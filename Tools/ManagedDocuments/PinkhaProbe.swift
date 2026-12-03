import Foundation

/// Experimental second client of Notebook's exact SharedDocumentFolder source.
/// Not a native AnyEditorDocumentStore or app integration.
@main struct PinkhaProbe {
    static func main() {
        do {
            let args = CommandLine.arguments
            guard args.count >= 4 else { throw SharedDocumentFolder.Failure.invalidName }
            let folder = try SharedDocumentFolder(authorizedFolder: URL(fileURLWithPath: args[1], isDirectory: true))
            func bytes(_ s: String) throws -> Data {
                guard let d = Data(base64Encoded: s) else { throw SharedDocumentFolder.Failure.notUTF8 }
                return d
            }
            let name = args[3]
            let result: SharedDocumentFolder.Snapshot
            switch (args[2], args.count) {
            case ("read", 4): result = try folder.read(name)
            case ("create", 5): result = try folder.create(name, bytes: bytes(args[4]))
            case ("replace", 6):
                let original = try folder.read(name)
                guard original.bytes == (try bytes(args[4])) else { throw SharedDocumentFolder.Failure.staleRevision }
                result = try folder.replace(original, with: bytes(args[5]))
            default: throw SharedDocumentFolder.Failure.invalidName
            }
            print(result.bytes.base64EncodedString())
        } catch {
            FileHandle.standardError.write(Data("\(error)\n".utf8))
            exit(1)
        }
    }
}
