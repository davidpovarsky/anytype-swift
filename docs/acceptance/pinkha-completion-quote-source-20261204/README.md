# Preserve verified quote source identity in the original Session

This leaf repairs the original `TorahEditorSession.insert` metadata path. A verified quote previously retained its text, version title, license and raw provider payload but discarded its exact source context. The existing association-to-Inspector resolver therefore reopened it as an unversioned selection.

## Product change

Only `Modules/PinkhaTorahPresentation/Sources/PinkhaTorahPresentation/TorahEditorSession.swift` changes in production: blob `06f5ff492f043343afa5422687cb19560a72355d` → `7e2ba35bda53443272f567f3e84cdb6e16b3c381`.

After the original workspace verifier returns, the Session checks that a present source context has the same provider and actual quoted canonical address byte-for-byte. The existing `TorahNoteSourceIdentity` codec validates and encodes its original generation-independent stable association. This occurs before the insertion handler creates editable text. A containing section is rejected as an exact segment identity; no address is relabelled. Legacy transfers without source context keep the same five metadata fields and unversioned selection.

Original provider payload, Hebrew/niqqud, emoji, whitespace, snapshot text, version/license/direction, timestamp and canonical IDs are preserved. The original live source verifier and registry retain read authority. Stored metadata is provenance, not permission to read cached text. This uses the existing codec and existing Inspector resolver, with no new provider, renderer, store or identity format.

The 45,779-character prefix before insertion metadata and the 15,328-character suffix after it are byte-equivalent to the baseline source. Existing authorization, insertion lifetime and partial-write handling are unchanged. The original ten test methods are unchanged and were not selected.

## Original production flow

Read-only source checks establish that the original Heart factory at `Anytype/Sources/Pinkha/Torah/UI/TorahEditorSession.swift`, blob `e9b330fb6317b108abb6f77bf924a55617da6326`, supplies the original shared source workspace/registry. Its original `PinkhaSharedSourceVerifier.swift`, blob `4a59e7394b634d06cadefad4bb70a373ceb095c3`, rereads the selected canonical address through that registry before returning the actual document transfer. Neither producer was changed. These source reads are not new live-provider or native persistence execution.

## Actual native qualification

Base: `5402503c9806d27212597aca3fde628b77be2f5c`.
Branch: `codex/pinkha-completion-quote-source-20261204`.
Mac2 workspace: `/Users/m1/builds/pinkha-completion-quote-source-f3d749a0`.
Toolchain: Xcode 27.2 (27B52), Apple Swift 6.4.2; selected developer directory is retained in each raw receipt.

The private graph admits complete original Core14/UI20 files at SDK `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, current PinkhaKit78, Loc4, Presentation5, the existing quote test file, package admission and runner: 124 inputs. Each input has its repository path, commit, Git blob and SHA-256 in the native manifests. No existing owner's cache or source workspace was changed.

| Execution | Actual result | Qualification |
| --- | --- | --- |
| Initial admission, 07:04:27–07:05:10 UTC | Compile FAIL, no tests executed | A new `#require` expression needed the inner throwing call evaluated first. Exact failed test file, raw log and manifest retained. |
| Original Session baseline, 07:06:48–07:06:54 UTC | 3 methods / 8 cases; 32 assertion issues | Both exact-edition reopen cases failed; five invalid/nonmatching contexts incorrectly reached text/metadata creation. Legacy control passed. |
| Same tests after Session-only change, 07:09:12–07:09:18 UTC | 3 methods / 8 cases PASS, zero issues | Test bytes identical to the real baseline; only the Session product source changed. All 124 inputs remained unchanged during each run. |

The two positive cases exercise the original Session → controlled repository → Codable association → existing Inspector resolver and retain edition, stable book, profile, exact reference, section and line range while excluding the installation generation. Five negative cases reject a different provider/reference, a containing-section address, an invalid book identity and an invalid range before any fixture text or metadata mutation. One legacy case preserves the old unversioned contract. The offline fixture fails if a network read is attempted.

These are controller component tests with controlled verifier/repository seams. They do **not** establish actual Heart persistence, mounted UIKit, live provider behavior, native ACLs, system drag/Undo/focus, full T4/App, multi-client sync, physical-device or TestFlight acceptance. Existing accepted methods and the separate PDFKit failures were not replayed or changed.

| Raw log | SHA-256 |
| --- | --- |
| `native/baseline.log` | `1414138f4df6a48bbe4e5bde519f4d6e66671ccb46104219ad43b322704ac962` |
| `native/baseline-r1.log` | `933392984ec1c69d4f9585705599b5c3810549843ec123f5c53791b6b552a0fc` |
| `native/final.log` | `ac5a3d2d772f491ce86c483a538982641a9c8538fdcf3de9156acb806f799580` |

Final test blob: `edf44fca6f43ddd8022ac0b7648303a8db19a76a`.
Final source SHA-256: `a7e02770c654fcea631c7c29ed2620d9fe3b4d689d4d48b49366d4c896681933`.
Native idle readback at 07:13:46 UTC confirms no owned process and all final input hashes still match.

## Ownership, review and remaining integration

Scoped Asana child: 1221157536928638, under T4 1219604770637161; root journal 1221170360846664. Canonical Heartbeat and exact Git/Mac/process preflight are retained in `ownership.json`. The completed FINAL03 Session handoff was checked directly; its later active AnyDocumentPresentation/UI2 reservation concerns other files. Independent Torah sibling re-opened those ownership comments and independently reviewed the exact +20/-7 Session delta and existing codec/resolver. That source review found no concrete defect; it did not independently execute native tests.

This is a branch publication. The root retains the shared integration and `docs/any-engine-port/SOURCE_REFACTOR_MAP.json`. Before common intake, its existing `changes[42].sharedSources` Session fingerprint must be refreshed from `06f5...` to `7e2...`, with an honest scoped validation append while preserving every historical row field. That reserved map and the common ref were not changed here. The source branch is not a claim of a coherent merged release.

The root's system-interrupted operations were not resumed or bypassed. Native editor, Properties, SDK/Journal/CSQLite, AnyApplicationSession, AnyDocumentPresentation/UI2, provider/corpus engines, root PDF workspace and release ownership remained excluded.
