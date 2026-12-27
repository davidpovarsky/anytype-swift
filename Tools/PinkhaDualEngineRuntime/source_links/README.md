# Sources stay linked to moved text

Two patches over the exact native source of the app's framework (manifest `49d16088…`).
What they change and what must not break: `docs/FORK_DECISIONS.md`, 2026-12-27.

- `heart-source-links.patch`: port of `engine/keep-sources.patch` from `davidpovarsky/anytype-linux` (PR 5).
- `any-source-links.patch`: the same rules for Return, Backspace, Undo and Redo in the new engine,
  and the read-only document class route the app asks before it reads or saves a source.

Download the four files listed in `native_source.py` from the draft release
`pinkha-current-native-49d16088-20261129-1`, then:

```sh
python3 native_source.py prepare --assets ASSETS --output OUT
python3 native_source.py build --output OUT --slice simulator --go GO_1.27.4/bin/go   # on the Mac
```

`prepare` prints the runtime identity. The app must pin the same value in
`PinkhaUnifiedRuntimeProfile` and `T5NativeRelatedLookupCapability`, in the same
commit that starts using the framework.

Tests, from `OUT/source` (on Linux the Tantivy library for `linux-amd64-musl` is needed for Heart):

```sh
(cd heart && go test ./core/block/editor/{sourcelink,stext,clipboard,basic})
(cd any && go test ./internal/pinkha/... && go test ./internal/server -run 'StructuralHTTP|BoundDocumentClass')
```
