# Preserve unknown Research metadata at the original write boundary

## Result and scope

Normal basket grouping and question resolution could rewrite existing version-1 metadata after its unknown envelope or row fields had been discarded by typed decoding. The original store now refuses such writes **before metadata compare-and-set**. Existing read behavior remains compatible: the known projections are still readable.

This is a private guard in the existing `PinkhaResearchRepository.save` path. It checks the original envelope keys and the existing fields declared by `StoredSource` and `PinkhaOpenQuestion`. Known optional keys, including explicit JSON null, remain accepted. It throws the existing `malformedMetadata` error when it cannot safely rewrite the owned envelope or rows.

- Base: `e6f5bac5047e081357b81ee417fdba9f52c281e5`, tree `4d13a73f7a8ae6c9281a118c52ad9c6c70419472`.
- Branch: `codex/pinkha-completion-research-metadata-20261204`.
- Scoped task: [1221156971914380](https://app.asana.com/1/1219597879016953/project/1219604672449660/task/1221156971914380).
- Original parent: [IDEA01](https://app.asana.com/1/1219597879016953/task/1219881052325191); related [IDEA03](https://app.asana.com/1/1219597879016953/task/1219878944126260). Both retain their wider acceptance gates.
- Product: `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchRepository.swift`.
- Tests: `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchRepositoryTests.swift`.

## Real call path and demonstrated failure

The original `PinkhaResearchWorkspaceModel.setGroup` calls `repository.groupSource`; its question toggle/save paths call `updateQuestion` or `addQuestion` under the existing borrowed native owner. The repository reads metadata, decodes the existing version-1 envelope, changes the requested field, encodes typed values and calls the original adapter's CAS.

The bounded native baseline used actual serialized rows from the original repository and its existing metadata fixture. It added an unknown property either at the envelope or directly in one owned row, then performed a normal group or question-state mutation.

All four cases executed another CAS, changed the known group/state and replaced the original UTF-8 bytes. The original Codable envelope and row definitions encode only their declared properties, so unknown properties are omitted during that observed rewrite. The new guard prevents the destructive metadata write; it does not infer a new schema or copy unknown payloads into another store.

| Invocation | Actual native result | Scope |
| --- | --- | --- |
| Original product, job `8bbfbc6ef74e`, 06:10:03–06:10:11 UTC | Exit 1; one method, four cases, 16 failures | Group and question mutations, unknown envelope and row data |
| Fixed product, job `1e01cc34d390`, 06:12:25–06:12:31 UTC | Exit 0; two methods, six cases, zero failures | Four refusals and two compatible nullable mutations |

Sentinel's outer baseline wrapper exited successfully after recording the native test failure. The actual red `swift test` exit is 1; it is not a PASS.

## Preservation and compatibility checks

`testResearchMutationsRefuseUnknownMetadataWithoutCAS` covers basket/question payloads with an unknown root or row property. It verifies that reads still return the known projections, mutation throws the existing error, no additional CAS is attempted, all prior UTF-8 bytes remain identical, and known group/state values remain unchanged.

`testResearchKnownOptionalNullsRemainReadableAndMutable` covers the existing nullable basket `excerpt`/`sourceContext` and question `anchor`. Normal mutations perform one write and remain readable through a fresh repository.

The old 17 test methods, including the actual two-edition replay, are byte-identical. Only the two new methods and two fixture counter lines were added; removing those additions restores the entire original test file exactly. The two original provider JSON resources are unchanged. Previous 17-method CI79/component results were retained without selecting those methods again.

The entire original product is restored exactly by removing only the new private helper and its call at `save`. Public APIs, `decode`, original unknown-version errors, read paths, source identity/retention logic, codec representations and metadata adapter remain unchanged. The guard checks the envelope and rows owned by this repository; it does not reinterpret nested Core models or raw provider payload strings.

## Original package and native custody

The full original **PinkhaKit** package graph was used, with original manifest, target membership, resources and `Package.resolved`. All 165 source/resource files were hashed before and after each run. The existing private compiled graph was reused; no alternate package, module or dependency was substituted.

Mac2 host `b9c3396a-d75c-4700-870e-9cb7387c97ae`, macOS 27.0 arm64, Xcode 27.0 / Swift 6.4. Native source/evidence root: `/Users/m1/builds/pinkha-completion-engine-f3d749a0`; private existing scratch: `spm-build-bookmark`.

The original TorahInspectorKit dependency remains `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, tree `b077537bdf3514e1c3a89165688e0b9006715d95`, clean. All 417 tracked dependency files were verified unchanged against the already published a97e4c94 manifest. `dependency-reference.json` records its exact path and SHA-256; the manifest was referenced rather than copied.

The product write used a current modification time. Actual compilation appears at green log lines 54, 56 and 58. The native test binary changed from UUID `539C9ECE-27A6-31C4-AF01-657BDF0ACC46` to `8C5209BA-4B69-3054-8542-ADBFA15DFECE`. Exact binary hashes are recorded in the literal receipts.

## Hashes and raw evidence

| Artifact | SHA-256 |
| --- | --- |
| Original product | `f65d3040a5ce12199185b97bb780b128c923dc1befc4bc4a9fa4201a5f1aec59` |
| Fixed product | `2dcad8367b6452862d5b9894f9c914215267e22ca1fac81c40325eb8d27f037f` |
| Test file | `f9f17152eaa2e9a99c1ea78402036cb8833fa2e5a4c1decc9a91194a02fdbdcb` |
| Red raw log | `bcafef6b2ea59dd16a2061ef9f2de81fbd216c0098738e8201ea5a6e092b7b80` |
| Green raw log | `94b069170f1459a86f6b9f419bc681a1f3a7faf9b2fcfafa313b65bf013459e9` |
| Native archive, 29,424 bytes | `a547a41b13cf492f6f73f0aa9b092c02e6230d532f851cbfbc0d850ddfdf1b50` |

The archive is retained at `/mnt/development/projects/evidence/pinkha-completion-research-metadata-20261204/native-evidence.tar.gz`; its 17 literal files are published here. Logs preserve their original compiler formatting and bytes.

## Ownership and remaining gates

Fresh Asana, Heartbeat, real peer-source Git/path checks, actual processes and shared refs were checked before reservation. Export explicitly released the Research source/test scope after IDEA09 integration. Actual FINAL02 Mac and FINAL04 core targets were present and clean. The active unrelated Notebook archive was preserved; our own source/cache was idle and had sufficient capacity. Full receipts are in `ownership-receipts.json`.

The source provenance map has no Research repository row and remains unchanged. No UI, native writer/metadata adapter, canonical provider, Journal, SDK producer, recovery activation or workflow was edited.

This validates an original native **component** with the existing protocol fixture. Actual Object.Show/storage, writer/ACL lifetime, cold App reopen, cross-client atomicity, structural edit/Undo and physical UI acceptance remain with their original owners. The scoped result does not close IDEA01/03, full App, full candidate CI or TestFlight gates.

All existing workflow branch/path filters are checked against the complete staged scope before publication. The isolated `codex/` branch does not match the unchanged broad `pinkha/*` trigger. No manual broad run or PR is created for this narrow leaf.
