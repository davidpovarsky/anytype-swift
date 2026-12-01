# Managed structural native source freeze v1

This packet closes the source and evidence custody of native `088f1f67c064cd0218b6490150ad098628f802ce`. It is an immutable source candidate. It does not select or replace an installed native runtime, activate an editor, or claim full product acceptance.

## Source authority

| Item | Exact value |
| --- | --- |
| Native source commit | `088f1f67c064cd0218b6490150ad098628f802ce` |
| Native source tree | `c9d5b60b9c607e3287102b5236a04b549ef96eb7` |
| Last executed HTTP input | `691b85bb5590e8b87ab4f821de73494df6db7f86` |
| Original source baseline | `061dde6aa875bd275e1f45ce0763bee6de0d59b1` |
| Baseline full manifest SHA-256 | `bb18b8efe025eb47360d02f53ab2446fd5f708c1f63930452d6fcc46c876035a` |
| Freezer implementation | `956d077ded9a3b8b4f1155e1d5660da832033d46` |
| Freezer source SHA-256 | `49973ac1a5202af982396362676058666aa6ea3abead4a6bb28f23241e5bf213` |
| Full source closure | 5,281 regular files; 93,991,017 bytes |
| Delta from original baseline | 99 added or modified files; no deletions |
| Full manifest SHA-256 | `7043d32a599bae52730f91e0fbc7a2492a841036606b709bda0ab4dd395e6350` |
| Qualification SHA-256 | `f16b1c015c2af74ef6132571c45949a2cf12177db238d89712eae4d549e54083` |
| Evidence-only candidate descriptor SHA-256 | `465d3c7524a39f7155592d1b939a0edd5f2c68db4ae689f6411a509a13cf84a3` |
| Overlay SHA-256 | `0a98d2d254e85ee7d0abd6fead7aba548b7868bef87fe112f28b607a27ea2dd6` |
| Overlay size | 452,168 bytes |

The five files between executed input 691b and source 088 are evidence and documentation only. The qualification records each cohort's actual source or original precommit file-hash witness. It does not pretend that all earlier tests ran at 088.

The freezer verified every original 061 Git body and mode against the existing full closure, derived the exact aggregate Git delta, retained original file modes (including 0664 baseline files), checked the overlay with the original strict archive reader, and read back every changed body's exact bytes and SHA-256. The execution receipt records no native or Apple build dispatch. Existing 061/d527 artifacts, controller/profile files and runtime selections remain unchanged.

## Retained qualification cohorts

Counts below describe separate, sometimes overlapping cohorts; they are not a deduplicated acceptance total. The copied input/result/log files and qualification JSON are the evidence authority.

| Cohort | Actual result and scope |
| --- | --- |
| managed-foundation-r1 | 11 selected methods passed; original precommit source/file-hash witness retained. |
| managed-mode-r2 | 7 selected methods passed; original precommit source/file-hash witness retained. |
| creation-store-r1 | Two new real Store methods and one directly affected encrypted control passed at 5a2. |
| source-typed-proof-r1 | Four new signed source control/linkage methods passed at 2e37. |
| source-generic-fence-r1 | One new source generic equal-text/no-op fence method passed at c17. |
| source-codec-proof-r2 | Two new pair/pre-binding methods, three original codec methods and four affected source proof methods passed at b45. |
| source-prepared-guard-r1 | Four new source prepared guard methods and two affected durability controls passed at da61. |
| source-prepared-capacity-r2 | Overall command exit 1 retained. The new native prospective-bound method passed; Object packages failed to compile because Status referenced an unavailable request variable. Only the unchanged passed guard method is reused. |
| source-prepared-capacity-r3 | The 179 correction restored the binding-only Status default limits. The two directly affected Object capacity/group methods passed; the unchanged R2 guard input was not replayed. |
| source-store-r1 | One new authentic source Store seed/epoch/keyboard/group/close/reopen method passed at 0c538. Reopen is within the test process, not OS-process recovery. |
| mode-http-r1 | One new actual mode transition and two affected existing HTTP methods passed at 75e3. |
| mode-query-r2 | One new request-shape method covering seven malformed-query cases passed at b937. |
| source-structural-http-r1 | One authentic source structural HTTP lifecycle method passed at 691b, 1.78 seconds test time; the fixture was unchanged. |

The original baseline qualification is copied byte-exact. Its earlier results and failures remain reuse-only. No unchanged baseline or source peer cohort was rerun by the freezer.

## Capability and handoff boundaries

`runtimeQualified`, `keyboardActivated`, Apple runtime acceptance, genuine renderer product acceptance and `structuralPeerMergeAccepted` remain false or pending exactly as recorded. Native signed local commit evidence is not remote acknowledgement. Host-local sequence numbers and opaque snapshots are not canonical cross-peer proof.

After this freeze, PRO-02 assigned one new real two-peer structural offline/reconnect case on a separate test successor of 088. That bounded gate must finish before the Apple owner dispatches the structural candidate producer. Its future result must be a separate receipt; this v1 packet is not rewritten to imply that it already passed.

The sole Apple owner will create a distinct materializer/controller/profile and later qualify actual original consumers. This documentary directory is not an installed runtime profile and is not a release merge.

## Files and custody

`source-manifest.json`, `delta-manifest.json`, `qualified-native-structural-source-v1.json`, `structural-source-candidate-profile.json`, `structural-native-freeze-receipt.json`, the copied baseline qualification, all 13 cohort receipts/logs, and `execution/` are byte-exact copies of the frozen Google evidence.

The immutable overlay and complete Git patch remain in:

`/mnt/development/projects/evidence/pro02-native-editor-20261201/managed-structural-native-freeze/`

- `native-088f1f67-structural-overlay.tar.gz`
- `native-061-to-088f-structural.patch` (SHA-256 `c27318c9295f77503de719a47f0143d9d0e70693efe1fd985f3ff45815fc0402`)

The source itself is retained in the native Git checkpoint `checkpoint/pro02-managed-structural-native-20261201-088f1f6`, whose normal atomic publication and remote pin were verified by the root owner. Binary archive bodies are not duplicated in this documentary Git leaf. `custody-manifest.json` hashes every file retained here; `archive-custody.json` separately records archive limitations.

Encrypted Development Archive upload is pending. The existing helper's read-only READY status at 2026-12-01T23:18:27Z does not prove Drive query-quota recovery. The published 01834 native061 receipt still records prior quota403 failures, and the root owner supplied a later matching PRO-03 report. No upload was retried, no alternate account or archive namespace was used, and no local source or artifact was retired.

## Reproduction

Use the committed `Tools/ManagedDocuments/ProductNative/freeze_managed_structural.py` at the freezer pin with the original qualified 061 input and exact native 088 checkout. Its recorded invocation is in `execution/input.json`. Existing immutable output directories are intentionally refused. A new reproduction requires its own output location and receipt; it must preserve all original qualification distinctions.

This packet introduces no source or product behavior change. Its commit closes documentary custody only.
