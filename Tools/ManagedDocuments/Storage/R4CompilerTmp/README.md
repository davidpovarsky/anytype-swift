# Exact R4 compiler temporary retirement and failure mapping

This is an unexecuted, source-only child of `8cf1cf907495b8c0efc79de41d24de01717f10e3`. It adds five control/document leaves. The original R5 producer controller, f466 producer, a82 ownership guard, native 884 source, dependency locks, prepared inputs, and product tests remain unchanged. Root owns all staging, current observations, separate phase admissions, actual terminals and later proof qualification.

## Closed scope

The only retirement root is:

`/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3/slices/simulator/tmp`

Its complete immediate membership must be precisely:

- `go-build2861654113`
- `gomobile-work-1628639125`

The control accepts only owned UID501/GID20, same-device, non-symlink directories and single-link regular files within those children. It records every node before action. The maximum is 4,096 nodes, depth 16, 1,024 encoded bytes per relative path and 2 GiB allocated temporary bytes. Historical observation counted 3,147 regular files and 1,285,173,248 allocated bytes; it did not count directories. The 4,096 total-node ceiling is unchanged and may refuse a larger actual inventory. A bound is a refusal ceiling, not a claim about a future inventory.

After a separately reviewed successful retirement, a separate `map` phase makes exactly one same-filesystem exclusive rename:

`.../slices/simulator` → `.../slices/simulator-r4-failed`

The rename uses descriptor-relative Darwin `renameatx_np` with `RENAME_EXCL=4`. It refuses an existing destination or unsupported API/filesystem. There is no copy, overwrite, fallback move, destination creation, or second rename. The API signature and flag are from Apple's [original XNU header](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/stdio.h). Current Mac capability remains an actual execution prerequisite, not a source-only observation.

No source, tool, dependency, workspace, cache, go-state, evidence, input/output receipt, Product or foreign path is eligible for deletion. The original failure slice remains inside the charged native ROOT after the rename. The control has no `rmtree`, glob deletion, shell deletion, chmod/chown, process signal, compiler, producer, network or archive command.

## Why these are reproducible compiler temporary files

The exact retained original `build_managed_network_apple.py` creates `phase/tmp` at line 303 and sets both `TMPDIR` and `GOTMPDIR` to it at line 306. The following lines set `GOCACHE` and `GOMODCACHE` to the separate original external caches. Its existing prepared branch retains and verifies tools, the absolute four-module workspace, dependency archive and source before continuing. The retained root witness is `r4_tmp_producer_source_witness.json`, 6,800 bytes, SHA256 `28931c2ecaffd43844b7930b9d402ae5eaca31018c5d9d75623a17e5c65e0026`.

This classification is specific to the two recorded compiler temporary children of the failed R4 phase. It is not a general cleanup rule and does not establish recoverability of any unique library, Product or evidence. No SDK/product test is repeated for this source procedure.

## Three independent one-use phases

| Phase | Required prior evidence | Permitted effect | Result is not root qualification |
|---|---|---|---|
| `observe` | Exact source reviews, original R4 failure/custody/source receipts | Read metadata, hash protected files, record current identities and handles | `OBSERVED_ONLY_REQUIRES_ROOT_REVIEW` |
| `retire` | Root's explicit admission of the exact successful observation, at most 300 seconds old | Finite descriptor-relative unlink/rmdir of that identical inventory, then the empty `tmp` directory | `RETIRED_ONLY_REQUIRES_ROOT_REVIEW` |
| `map` | Exact successful retirement result and a separate root-qualified retirement review | One exclusive failure-slice rename and protected-file postchecks | `MAPPED_ONLY_REQUIRES_ROOT_REVIEW` |

The program never advances to another phase. Existing output paths cause refusal; errors or unknown/partial effects require root observation and an explicit later decision, not replay. It never turns its own receipt into `ROOT_QUALIFIED_*` evidence or admits R5.

All three phases hold, in this order, the exact existing locks:

1. `/Users/m1/caches/.scaleway-cache-maintenance.lock` — shared.
2. `BASE/managed-complete-go-cache.lock` — exclusive.
3. `ROOT/producer-simulator.lock` — exclusive.

The locks are opened without creation and acquired nonblocking. Their retained device/inode and UID501 identity are checked after acquisition, before mutations and at the final observation. They remain held through final receipt persistence. Their original source/runtime semantics remain unchanged; no synthetic lease is produced.

The original signed-UID `process_snapshot`, `process_identity`, `bounded_timeout` and `require_time` bodies are copied byte-exact from the reviewed a82 guard. A new observation must find none of the 181 exact historical R4 PID/UID/start identities still present. A reused PID with a different start identity is not claimed as owned. No process is signalled. A separate exact-slice `lsof -nP -F pfn +D` must exit 1 with empty stdout and stderr. Errors, warnings, timeout or any handle cause refusal. This is a sampled named-scope no-handle result, not a global absence claim or a guarantee against future noncooperating writers.

## Preservation and partial-failure custody

Before and after every phase, the control hashes and checks all 41 original R4 files: 6 controller, 5 intake, and 30 producer-evidence members. It preserves exact content, mode, UID, GID and single-link status. Producer evidence may move only by the one enclosing rename; all other originals stay at their original paths. Evidence membership is closed at exactly 30 files. The 25 prepared inputs and exact tools/workspace membership are separately checked against immutable R5 source hashes, then returned as current seven-field pins.

The original R4 facts remain unchanged: `FAIL_RETAINED_NO_RETRY`, process exit -15, original observed groups drained, original `resourceHandbackEligible=false`, and original `sourceUnchanged=null`. The later exact e20 full-source observation remains a separate proof, not an R4 PASS. No Apple library is qualified by this procedure.

Temporary inventory is metadata-only; it does not claim full byte hashes for regenerable temporary files. Before each unlink the exact current file metadata must match the admitted inventory. Parent directory descriptors are opened with `O_NOFOLLOW` and checked against the recorded identity. Directories are removed deepest first using `rmdir`; unknown/new members therefore stop removal instead of expanding the scope. Directory mtime/ctime/size/nlink may change from this control's already-recorded child removals, while directory device/inode/owner/mode/type remain fixed. Root and slice anchors are checked repeatedly. Advisory locks and immediate identity checks do not promise protection from a hostile same-UID concurrent filesystem writer.

Each action has an `intent` and `completed` line in a fresh private journal. A failed or interrupted action preserves that journal and the partial counts. No rollback, cleanup retry or attempt to complete a partially failed deletion is automatic. The final JSON stays failed if cancellation or the absolute deadline is observed. A signal or host failure after a committed snapshot remains subject to the genuine outer terminal; receipt text alone never grants success.

## Time and storage bounds

A root-created phase admission has an aware UTC expiry, must be at most 60 seconds old, and allows 30–120 seconds total. The controller maps that one expiry to a monotonic deadline and keeps 15 seconds for the final receipt. Metadata subprocess timeouts and all traversal/hash/action loops consume the same remaining work deadline; there is no per-descendant or per-phase reset inside an invocation. The process observation remains bounded to 5 seconds and each `lsof` to at most 10 seconds, both clipped to that deadline.

Filesystem calls and final filesystem persistence are cooperative OS operations. Root must use an explicit finite outer invocation (proposed 150 seconds), retain its actual terminal, and treat a hung/expired/unknown result as failed with unresolved action state. This source does not claim a hard kernel-I/O deadline or resource handback. No child producer/build session is started.

Each phase writes only two fresh files: `actions.jsonl` (at most 4 MiB) and `result.json` (at most 8 MiB). The proposed total evidence allocation per phase is 16 MiB. Admission/source/proof staging is separate explicit metadata copying and must be accounted by root. No large archive, duplicate source tree or binary is created.

### Capacity accounting

The historical scan at 05:02:25 UTC recorded ROOT 1,772,736,512 allocated bytes, temporary subtree 1,285,173,248 bytes, and ROOT excluding that subtree 487,563,264 bytes. The external Go build cache was 1,454,125,056 bytes and is protected. These are historical allocated-byte observations. APFS physical reclaim has not been measured. A rename frees zero bytes. The program reports sampled free-space delta separately and never attributes that entire delta to this action while peers may be writing.

R5's original full-cap admission is:

`F >= OS + peers + (cap - G0)`

where `G0` is the fully charged existing ROOT and input/output usage. Removing `q` allocated bytes inside ROOT reduces `G0` by `q`, increasing required free space by `q`. Actual free space increases only by measured physical reclaim `r`. The launch deficit therefore changes by **`q - r`**, at best unchanged. Temporary retirement improves available working room under the owned cap; it does not independently close the full-cap free-space deficit. It must never be counted as both newly free space and still-charged existing ROOT. The retained slice, all surviving prepared files and all remaining ROOT bytes are charged again by the unchanged R5 guard. Fresh resource and peer-growth admission remains root-owned.

## Exact future staging and command plan

`BASE` is `/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor`.

Root may separately stage the exact controller and source spec in fresh `BASE/r4-compiler-tmp-control-v1`, plus exact source reviews at `proofs/root-source-review.json` and `proofs/independent-source-review.json`. No staging is authorized by these templates. Preserve the existing 41 originals. Stage the exact three R5 reuse proof copies named in `source-spec.json` in `managed-complete-884-producer-input-r5/reuse-proofs`; these are proof copies, not rewrites of original receipts.

For each phase, root fills only that fresh `BASE/r4-compiler-tmp-input-v1/{phase}.admission.json`, with the exact controller/spec/review pins, genuine current timestamps and the relevant exact prior-result pin. Future reviews, admissions and observations are null in the source templates. Use the already pinned normal-m1 Python interpreter, cwd `BASE` outside the slice, and the sole command:

```text
<original pinned Python> BASE/r4-compiler-tmp-control-v1/retire_and_map_r4_tmp.py --admission BASE/r4-compiler-tmp-input-v1/{phase}.admission.json
```

Fresh output is exactly `BASE/r4-tmp-{phase}-v1`. Root verifies both output files and the actual terminal before deciding the next separate phase. No automatic command sequence is supplied.

After an actual successful retirement, root may write the separate retirement qualification at the exact R5 `reuse-proofs/r4-temporary-retirement-root-review.json`. After an actual successful rename/postcheck, root may qualify the returned mapping candidate and the current 25-file inventory. `root-proof-templates.json` preserves the exact required R5 schemas and target paths with null authority/actual fields. The root-qualified mapping is written and hashed before its digest is put in the prepared inventory. The inventory's `observedUTC` retains the genuine observation time and must be no more than 900 seconds old when original R5 reads it; no timestamp refresh is allowed.

This source preparation has no actual Mac observation, retirement, rename, recovery release, producer rerun, Apple artifact, UIKit or application acceptance.

## Exact-integer source correction

The retained 16df source is blocked because its JavaScript metadata projection rounded 40 of the 41 nanosecond timestamps. This child copies all 41 dictionaries directly from the exact 37,022-byte d39e custody JSON using Python integer parsing and serialization. The full strict dictionary equality, every function body, all original inputs and the node ceiling remain unchanged. No controller was executed and no original receipt was rewritten.
