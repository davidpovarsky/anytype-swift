# OTZ-FINAL-04 — Original SharedTorah closure

## Source delivered

The missing `PinkhaSharedTorah` product is restored from the original PRO-02 implementation. `corpusAvailability()` already existed in public source `773305353b9c523c1d30afd32aa39823c0a3d772`; this change does not invent a second runtime, reader, registry store, note database or editor. The original fixture-only correction `0f8c8b6fd350af32fbf11ff6877bc1604f91b453` supplies the test bodies.

The code commit is local `4cfeb1941dbe84778e04e46b2b13fe1a901f9688`, published as `e835feb792f7ab87f4847772fe704e22d08c7878`, with identical tree `26e7b130467e9e3f6f9ad22f6a9b394474b36b7c`. Its parent is the coherent original provider `f4d965fba25acbe86bcbb14e74d32975fdde1ca9`. The separate native-declaration successor `a1bcf353eca410cf40958ac0065a0e897a1f0dc6` does not change these six provider modules or the optional SharedTorah product. None of these statements labels a source commit as a published native SDK artifact.

The intake preserves 16 exact original production/test files: seven prerequisite PinkhaKit Torah files, four SharedTorah source files and five original tests. `Modules/PinkhaSharedTorah` distributes the same module and API through six relative source/test links to the original physical files. The existing PinkhaKit manifest is unchanged and acquires no Maktabah dependency. Thus metadata/annotation SDK consumers do not acquire a package cycle. No symbolic link was added inside the six existing verified SDK modules.

Consumers select product `PinkhaSharedTorah` from package `PinkhaSharedTorah`; Swift imports are unchanged. Notebook's bounded optional-integration manifest change is published at `7f6ccbf478b7fef145953cdb0d1226956f2366aa`, with the original core source retained. Its owner merged the manifest through PR 2 at `022276248f25c4041483f8219d73e379e2ec737a`.

## Actual verification

| Gate | Result | Exact scope |
|---|---|---|
| Original intake and physical source/link verification | PASS | 16 original files and six links; five provider module trees unchanged; PinkhaKit tree is `a20001f22127fce9c90a29f231473581f06d3fbf`. |
| Supported local-source graph | PASS | Actual Swift 6.4.3 Linux `resolve` and `describe`; local original Maktabah `a7ec5db73ae0af1233f6e02b38218c74d5ff3bf9`. |
| Initial default remote attempt | TIMED OUT; retained | Full Maktabah fetch completed, then recursive application submodule checkout exceeded the bounded run and consumed disk. This attempt is not reported as PASS. |
| Default remote graph using the completed authentic cache | PASS | Actual `resolve` and `show-dependencies`; no package-path override; remote Maktabah `a2a44d34d312fa2eb229a6b4e003ed88b068faad`, Kit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, zstd 1.5.7 `f8745da6ff1ad1e7bab384bd1f9d742439278e99`. |
| Default corpus physical-source equivalence | PASS | All 26 selected compiler inputs, including Package.swift, are byte-identical to the earlier original strict-no-fill native gate. SharedCorpus, SharedZayit and original Zayit Swift subtrees also match exactly. |
| Optional product Apple API/runtime and full application acceptance | OPEN | Resolution is not compilation, actual installed corpus, original iOS Zayit artifact, signed App Group, device or three-host acceptance. The main native component producer is separately owned. |

The successful cached default run used the toolchain's documented `--skip-update` option and process-local Git configuration `submodule.<name>.update=none` for exactly `Vendor/SefariaMobile/Upstream`, `Vendor/HanlinSDK` and `Vendor/NotebookEditorSDK`. None is an input to the selected corpus products. This avoided recursively fetching unrelated applications. No committed manifest, `.gitmodules`, global Git configuration or compiler input changed. A subsequent ordinary Git-config probe found no persistent update override. The exact command and limits are in the attached receipt; `--skip-update` produced its real deprecation warning, which is retained in the log.

## Evidence and bounded cleanup

Canonical raw evidence is on Google at `/mnt/development/projects/evidence/otz-final04-shared-torah-20261203/`. It includes both attempts, real generated lockfiles, source/link identities, publication mapping, dependency descriptions, source equality and cleanup receipts. The source-resolution archive `shared-torah-source-resolution-evidence.tar.gz` is 10,328 bytes, SHA-256 `ddf6fedb0e31431391a045421d1ec040cbfd9ad88f3180d45b968d864575008b`; subsequent cleanup/cache-preflight receipts remain alongside it.

The initial timeout left an owned SwiftPM child. Its exact PID and descendants were stopped; no open handles or unique working changes remained. Only this lane's reproducible Maktabah checkout was retired. The failed-attempt cleanup measured 1,528,606,720 bytes recovered. After successful default verification, the completed checkout was likewise retired, recovering 825,004,032 bytes in that measured interval. These are separate removal events, not a claim of distinct cumulative fleet recovery. Original worktrees, evidence, peer caches and the 24-hour reader were preserved.

The completed Maktabah Git cache is retained conservatively: its 612 remote-derived refs pass connectivity validation with no unreachable objects, but one cached synthetic PR merge is no longer advertised and six remote refs advanced. Its full preflight is retained; this lane does not claim that an unverified cache deletion occurred. The final recorded checkout-retirement free space was 1,842,520,064 bytes. Exact current capacity remains a live observation.

The portable receipts below are copies of literal successful executions and source checks, not reconstructed test results. The earlier original strict-no-fill native test remains one passing component method at `a7ec5db...` plus Kit fc4; no repeated native run or three-app acceptance is implied by this packaging closure.
