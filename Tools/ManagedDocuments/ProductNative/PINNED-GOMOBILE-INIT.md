# Exact original gomobile init helper installation

The actual complete simulator producer R2 failed at gomobile init after the
original offline workspace installed its pinned gomobile and gobind successfully.
The observed 233-byte init log has SHA256
9aab268e30b184723fa0f55d6a24104da4b94ddbda299456da3f7ea48d8e0902.
The original upstream init.go (7536 bytes, SHA256
25acf5a956daa3db272f8c986b500bcecdb81b3972cb4c1e764f1dae20854596)
always runs go install golang.org/x/mobile/cmd/gobind@latest; the closed
GOPROXY=off policy correctly rejects its version lookup. Original R2 FAIL and
its verified source/dependency/tool command receipts remain retained.

The existing generated-module Go adapter now recognizes only that exact argument
vector while inside the original canonical source directory and original
four-module workspace. It joins the frozen MVS, workspace checksums, manifest
gomobileVersion and full original source, and requires offline/readonly/local
toolchain/checksum policy. It dispatches the real original Go executable with
the unversioned gobind package, which selects the already qualified workspace
version v0.0.0-20260508232728-bebd421c7fa8. It does not query latest, patch Go
module files, replace the native engine, skip gomobile init, synthesize command
success, or change checksum/proxy settings. Gomobile still creates its own
workspace and executes its unchanged environment initialization afterward.

The audit record is intent only; success still requires the original actual
gomobile-init process exit and later original combined bind/artifact/source
checks. The generated binding-module/MVS path is unchanged for every other
argument vector. The complete entrypoint changes only the exact adapter digest.
All native source modules, ten locks, profile, source manifest, original producer
body and single combined three-package Go runtime remain unchanged.

Two focused DATA methods select only the new pure admission function through
AST; they do not import the wrapper or invoke Go, a compiler, Mac or runtime.
Fresh root source review, immutable attempt paths and current capacity/ownership
admission remain required. No original failed attempt is overwritten.
