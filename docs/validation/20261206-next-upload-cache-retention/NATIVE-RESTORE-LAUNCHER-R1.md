# One native restore launcher — source frozen, execution not run

This controller streams the already verified 4,226,498,560-byte archive from GCP to the root-owned Mac1 restore R5. It does not create another GCP archive, modify either source cache, compile an app, run a simulator, or perform encrypted cold custody.

## Frozen inputs

- Launcher: 36780 bytes; SHA-256 `5503e806b9ae95882973319f6a064c4bf4d18edcc5832bd7f80246359466c05a`.
- Original native restore spec: 2,914 bytes; SHA-256 `b304b6ab3b2c134f0ba606e620205f63ccde9f8515cb29703c1cdd53dfdc5e86`.
- Original native controller R5: SHA-256 `9077ecda36ebda8a82bdd054a43785383be24f355e6037220657b01f6a7913eb`, public source commit `b47c6cb763373ddcec11a87079a3810d8da362b1`.
- Archive: SHA-256 `4fd857535ca35ecedff06d909e4103c74746fc80da26955a7eadeb1c9b0e80d7`.
- Attempt: `r1-20261206-1700`. The name is an identifier, not evidence of execution at that time.

The launcher accepts the original flat spec directly. The same exact spec bytes are required at the declared Mac1 path; no rewritten runtime plan or metadata relaxation is introduced.

## Proposed root command

Only after root review and actual allocation:

```text
/usr/bin/python3 /mnt/development/projects/evidence/pinkha-next-255b921a/closed-cache-native-restore-launcher-r1.py --spec /mnt/development/projects/evidence/pinkha-next-255b921a/closed-cache-native-restore-r1-spec.json --spec-sha256 b304b6ab3b2c134f0ba606e620205f63ccde9f8515cb29703c1cdd53dfdc5e86 --expected-launcher-sha256 5503e806b9ae95882973319f6a064c4bf4d18edcc5832bd7f80246359466c05a
```

The proposed GCP footprint is 32 MiB of new metadata and 256 MiB RAM including owned SSH processes. The existing archive is streamed through a bounded buffer. Mac1 R5 independently enforces its reviewed 14 GiB/512 MiB phase plus separate root 32 MiB/256 MiB background and all current resource obligations.

## Closure and failure behavior

The archive is opened with no-follow semantics and checked by exact length, SHA-256 and inode metadata. Actual sent bytes are hashed independently; the original descriptor and path are checked after transport and again during final cleanup.

A per-attempt remote wrapper uses a dedicated process group, records its actual controller child, and waits for that child. The launcher then opens a separate strict SSH connection to read the original native receipt, lease, wrapper record and current numeric PID/PGID observations. Every returned record is pinned to the attempt, owner/conversation, controller, spec and original inventory/birthtime identities. Local SSH termination alone never establishes remote completion.

The outer exit is zero only after the genuine transfer, complete tar validation and native restoration gates plus actual local/remote closure. Nonzero inner outcomes remain failures. Unresolved closure returns 125 and retains a running, closure-pending lease. There is no automatic retry, retransfer, erasure, source-cache cleanup or ownership release.

Active work is bounded to 2,250 seconds with 150 seconds reserved for cleanup; archive input retains the original 900-second limit. The independent remote read is limited to 60 seconds with cleanup time reserved. Raw stdout/stderr, unsuccessful native artifacts and all partial evidence are retained.

## Validation boundary

Only Python AST parsing of the launcher and both embedded remote programs has run. No SSH transport or native restore was dispatched while authoring this source. The initial unexecuted source draft SHA `11d2c61a969233b21ecca21004ab698ff3f8e84c93923ae581a1edf8302c38fc` remains at its separate GCP source-draft path.

Native restoration does not satisfy the separate encrypted private PUT+GET gate and does not authorize retirement of either original source cache.
