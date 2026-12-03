# Original Hanlin copied-snapshot inventory correction

## Source-only status and preserved failure

This successor fixes the read-only R17 inventory collector's unsupported requirement
that the original Hanlin dependency have a clean Git root. The actual dependency is
an original copied application snapshot. It has no current Git HEAD. The original
supplier revision is provenance for the installation, not a claim about the current
filesystem.

The first collector remains frozen. Its actual root-owned attempt stopped with
original-git-root-required:current-local-hanlin after reading the original source
and 78 checkout pins. Its three receipts and the original 6c707 controller remain
unchanged. This packet does not qualify any current Mac snapshot, admit a build,
restore A2UI files, run a compiler/test, or claim a storage release.

## Exact original custody

The original copier prepare-hanlin-reuse-r2.py is retained at SHA256
f9df2768e1d80f310de19a1fdaa76ecab0dba133816b07a295bddbfbe6c3531d.
Its successful receipt is 2ec95b0051897a97b88b3626f39d4020cfa250ece7ae1f3a932b410739e29bad.
It copied from the original integration owner's Hanlin directory to the original
renderer. The supplier revision is 9e35545895e5da16fc7f8e961ee6d42cc75e2140.

The immutable original inventory has 27,194 rows. The copied expected inventory
has exactly 27,164 entries: 24,098 regular files, 3,063 directories and three
symlinks. Current authorized file bytes total exactly 938,029,588.

The copier replaces only the ExpoUI and ExpoAsset artifact subtrees using the
original same-Xcode receipts. Outside those two subtrees, expected-inventory.json
must equal the original installation inventory row for row. The source manifest,
19 original package manifests and application-products input remain bound to the
original application-source.json.

The expected inventory deliberately retains the two original unpatched source
rows. The shared verifier applies exactly the receipt-declared HostModel and
ScriptCanonicalAdapter replacements: 12,769 bytes and 12,250 bytes, both mode 0644,
with their independently observed and pinned patched SHA256 values. No other row
is changed. Their original hashes remain in the public proof. This is not
unchanged supplier source.

## One shared, fixed snapshot interface

verify_hanlin_snapshot.py is a standard-library-only, read-only verifier with no
CLI and no subprocess, Git, compiler, filesystem write, permission or cleanup
operation. Both the collector and the build controller load only its exact
hash-verified adjacent source bytes, plus the exact hanlin-snapshot-inputs.json
contract. Loading definitions does not execute a scan. No arbitrary import path
or current filesystem module is trusted; no pyc is written.

The collector keeps its original generic 2,048-file bound and 4 MiB receipt bound.
The build controller keeps its original 20,000-entry dependencyFiles bound.
Hanlin is represented separately by hanlinSnapshot under inventory schema /2,
not smuggled into or omitted from the ordinary dependency list.

Each full scan:

1. Verifies the nine exact original provenance inputs, their byte counts and hashes.
   Each input is bounded to 8 MiB and their total to 20 MiB. The two original large
   inventory files are read as DATA; neither the copier nor installer is executed.
2. Validates original/exact-copy/Expo/two-overlay lineage, exact counts and total
   bytes, generated package metadata and original manifest-input hashes.
3. Enumerates the actual snapshot without following directory symlinks. It opens
   regular files relative to verified directory descriptors with O_NOFOLLOW,
   streams every body, verifies UID501/type/mode/hash/size, and checks complete
   membership. Three original links retain their exact target text, length, mode
   and hash, and cannot escape the root.
4. Rechecks directory membership and device/inode/owner/mode/size/mtime/ctime
   identities, including provenance input identities, before returning. The
   collector repeats that stability check at the end of its existing locked
   source observation.

The original inventory exclusions are kept exact: root .git and .hanlin-sdk, and
directories named .build or .swiftpm at any depth. Excluded directory roots are
reported with their actual type/owner/mode but their descendants are not read or
qualified. A file or symlink using an excluded directory name is refused. Exclusions
are capped at 256; source may not be present in the manifest under an excluded
path. Any other extra member is a concrete refusal, even if a historical copier
left it behind. No automatic cleanup, adoption or invented exclusion exists.

The original copier began from a partially populated directory and did not check
all destination extras. Its successful copy receipt therefore does not itself
prove current complete membership. The new actual scan must establish that.

The proof retains only bounded summaries, exact hashes, overlay identities and
excluded-directory metadata. It does not dump 27,164 rows into the collector
receipt. The original inventories remain immutable inputs. The effective/observed
closure digest uses sorted exact relative paths and length-prefixed canonical
ASCII JSON rows; it does not normalize Unicode.

## Build-entry and final verification

The new build controller still operates only after a fresh root admission. Its
source verification invokes the shared full-body verifier both at entry and at
the final source check, while the original owner and workspace flocks remain held.
The inventory proof is an expected digest and custody reference, not a substitute
for current-body revalidation. The two full scans do not share an acceptance cache.

The collector's original 160-second collection / 175-second alarm / 180-second
outer limit is unchanged. Each shared full scan is capped at 160 seconds and by
the caller's remaining deadline. The build calls consume the existing root
deadline while reserving the original 125-second drain/receipt allowance; no
deadline is extended. If the actual fixed snapshot cannot be read inside those
bounds, the observation/build refuses, with no relaxation or retry.

OwnedBuildProcesses, direct original xcodebuild argv, process identity and drain,
both original flocks, original driver allowlist, resource measurements, single
D/S/P/evidence baseline, 6 GiB ceiling, 10 GiB plus peer margin, jobs1, 1,800-second
build timeout, original two A2UI exclusive restores and storage-pin behavior are
unchanged. All original product/source/package/lock bytes remain untouched.

## Future root-owned observation only

The source packet must first receive full independent review. Root may then stage
the collector, exact static input, shared verifier and snapshot contract in one
fresh private input directory, and run only the original read-only collector with
a fresh exclusive output name. The fixed original nine input paths must exist;
this source author has not copied or inspected current Mac bodies.

A successful inventory is still not a build allocation. Root must review current
holders, peer reservations, capacity, the complete snapshot proof and source
closure before separately admitting the original build-only controller. DATA8,
a Simulator and any UI/native journey remain separate allocations.

The R1 failure is preserved at:
 /Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/original-framework-r17-inventory-r1

Its inventory SHA256 is c90660809a0a10eb05388ec9e99bf71f93a6af78137856fef0de1f89f15d121b;
collector receipt SHA256 is 4afc5034a14f5a759a524a9d6fa811a9ef17741a2faa0938066b439177368a8e;
summary SHA256 is ea08bd47056a7441c9090d72ba2aa0301988ff7f6d6996db826d2b17a0cb2f5c.
