# Original encrypted SDK / Tree proof — R2

The root-qualified original encrypted policy-off scenario passed at source `84bbf2ea3418cedffb0201cbb2a2e167ffe2dc91`: **one method, 47.86 seconds, 0 failures and 0 skips**. The selected method was `TestOriginalEncryptedPolicyOffSDKTreeMaterialization`; the race-enabled native test binary was compiled for that exact source. R2 is an accepted execution already completed before this evidence-only package was made.

## What the accepted execution established

The original SDK used an explicit empty managed-read policy and configured Tree routing with direct peer discovery disabled. Before starting the fresh receiver, each of the three original Trees returned the frozen signed, encrypted account-index heads. The original derived index root was retained; no signature is invented for a derived root. The receiver began with no native directory and materialized the original encrypted document through the original account-index and configured-network paths.

The receiver then observed an update within a 25-second warm window while the sampled completed-sync-round counters and peer identity remained unchanged. The first matching event was observed at 73 milliseconds. This observation does not establish the absence of unexported in-flight work. The receiver's owner was subsequently closed and reopened in the same OS process, retaining the original native IDs and encrypted content.

The runner and root qualification record unchanged source, compiled binary, six original service processes, deployment inputs and all 17 private bootstrap inputs. These are the retained checks from that execution; packaging did not restart services or remeasure runtime behavior.

## Exact source, compile and execution custody

- Public bundle prerequisite: `d5ae3dae7ed2559712f88dfdd75bbf942e9a3e84`.
- Failed R1 fixture: `768dd0c044185a4ca7ed7d507cc95b41c8026026`; runtime job `job_7beffb6d9536`.
- Qualified R2 fixture: `84bbf2ea3418cedffb0201cbb2a2e167ffe2dc91`; direct parent `768dd0c044185a4ca7ed7d507cc95b41c8026026`.
- Native production base and shared sync: `2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb`; no product changes in the fixture lineage.
- R2 compile job: `job_9807ea3274eb`; Go 1.27.4, original seven-module graph, 775 selected modules, 16 original locks, `-race`, `-mod=readonly`.
- R2 binary: 103,713,625 bytes; SHA-256 `f88ace622e797a22b56093b4fd038f900e573bb58e2f9ca50a69101648d348fb`.
- R2 runtime job: `job_69823a6e3aa2`; method 47.86 seconds, runner 58.133817 seconds, outer job 71.57 seconds.
- R2 runner result SHA-256: `13f37651cca8decda21385513b90dcef329de6b0de07318b09e57308d914cddd`.
- Root qualification SHA-256: `6978682ca50bb849242541d758c80711e36b3a884d17a80561c50e5caf5adf3a`.

## R1 remains a failed attempt

R1 actually ran and failed during fresh authorized receiver materialization. The retained root diagnosis matched the original unavailable account-index admission path; it did not uniquely diagnose ACL or decryption and did not reach the encrypted receiver block read or warm window. Its separate earlier launcher failure occurred before a native start and remains identified in the original root review.

The reviewed fixture-only successor added original `WaitListSynced`, frozen account-index heads and signed ciphertext custody on all three Trees before closing the writer. A fresh receiver may then make a bounded original cold-convergence retry for `ErrSpaceUnknown` only. R2 observed two attempts, including one such retry. R1 was not relabeled as passing, and its binary and source hashes remain distinct from R2.

## Public packet and retained private evidence

The adjacent ZIP contains exact already-allowlisted runtime result/root qualification bodies for both attempts, bounded derived compile/source/job/input custody, chronology, this guide and the allowlisted test summaries. The index hashes every ZIP member. Compile and runtime input bodies and environment maps are not included; their exact source hashes are retained. Binary and original source inventory hashes are verified without executing those files.

Neither private raw test log nor the full private native `RESULT.json` is opened or included by this packager. Their retained paths, byte counts and hashes come only from the allowlisted result. No account/device/network private key, credential, database, client configuration, raw native envelope, daemon output or private runtime state is copied. The two source commits and this new evidence commit are carried by a separately verified Git bundle against the public prerequisite.

## Scope limits and publication

This proof covers one synthetic original encrypted configured-Tree scenario with policy off. It does not qualify actual OS-process restart, remote durability acknowledgement, Apple protected identity, the original editor UI, direct discovery or three-application acceptance. No production activation or qualification flag is changed.

This is an evidence-only child of the qualified fixture. Source and operational worktrees stay unchanged. No compiler, native fixture, service, Apple, Windows or GitHub action is invoked while sealing it. Publication remains pending the root owner's normal push and remote readback.
