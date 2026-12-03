# Exact old-native Darwin rolling restore

This is source-only preparation for one finite restore observation. It does not
admit a Mac action or release any original artifact for retirement. The original
eight paths, 80 current nodes, failed collector invocation, and blocked retirement
source remain retained. The later `37256abe` retirement source corrects only its
release-expiry bound; this restore is an additional, independent prerequisite.

## Closed inputs and actual evidence

The four native ZIPs already have original encrypted PUT, decrypted readback,
GET, and complete Google expansion verification. The exact qualification is
17,486 bytes, SHA256
`8dfc77cc479435d813cec6e9becc1d67ed64399ff240fad2c439bee5aa6ccd52`.
The original Google restore result is 18,808 bytes, SHA256
`5acd16889c96278efc25fad48c64e8e56d026d48bf5d49c019032acaa47b3a89`.
These prove 50 archived file/link members. They do not preserve the current Mac
directory metadata, extended attributes, or ACLs.

Root's actual R2 collector completed on 2026-12-03 at 05:44:55 UTC with exit 0.
Its raw inventory is 133,265 bytes, SHA256
`36d995729cc3805a847e125341d511a5f54ba9231f6170598fd111e668233f60`.
It reports exactly 44 regular files, 26 directories, and ten symlinks. All 80
nodes have UID 501, GID 20, zero flags, empty extended attributes and no ACL
entries; all ten actual links have mode 0755. The archive's 0777 serialized link
modes remain separate provenance and are not substituted for actual metadata.

The new metadata companion is `pro02-eight-current-darwin-metadata.zip`, 44,674
bytes, SHA256
`85e5f871a89dced4b0ad7c9554504cccd9c5497e3fa4da9e06b4e2c6dd307b13`.
It has 16 members, 240,928 expanded bytes, and contains the byte-exact inventory
at `originals/r2-inventory.json`. Its content proof is explicitly
`CLOSED_CURRENT_METADATA_COMPANION_NOT_ENCRYPTED_OR_RESTORED`. The control requires
the actual original helper PUT and GET receipts for this exact companion before
performing any restore. A content proof alone cannot satisfy that gate.

All nanosecond values are read from the original inventory bytes by Python as
integers. No JavaScript numeric roundtrip or floating-point timestamp conversion
is used.

## Scope and one-role resource accounting

| Role | ZIP bytes | Expanded file/link bytes | Maximum logical simultaneous payload |
| --- | ---: | ---: | ---: |
| source061-simulator | 101,451,237 | 361,032,068 | 462,483,305 |
| source061-macos | 104,349,284 | 371,202,347 | 475,551,631 |
| structural5807-simulator | 101,557,282 | 361,447,444 | 463,004,726 |
| structural5807-macos | 104,464,633 | 371,650,491 | 476,115,124 |

Only one role can exist under the fresh rolling directory at a time. The finite
payload cap is 512 MiB, and the separate evidence cap is 16 MiB. Actual allocated
blocks, including fresh role directories, are sampled during writes and at each
boundary. Logical sizes are not asserted to be physical allocation or reclaim.

The free-space predicate is:

```
4 GiB system reserve
+ actual remaining peer growth from the new root admission
+ max(0, 512 MiB - current rolling allocation)
+ max(0, 16 MiB - current evidence allocation)
```

Input staging has already consumed its space when this predicate is evaluated;
it is not added a second time. With a separately justified 2 GiB peer forecast,
the initial minimum is 6,996,099,072 bytes. The historical 7,135,096,832-byte
collector observation is not a current fit or execution grant.

There is one 180-second cooperative window, clipped to the root admission's
actual expiry, with 20 seconds reserved for final failure/result metadata. Each
role is further bounded by 40 seconds and the same shared work deadline. Every
stream loop and metadata command uses the remaining budget. The original
metadata commands retain their maximum eight-second subprocess bounds. This is
not a claim that arbitrary filesystem syscalls can be preempted in the kernel;
root must provide and reconcile a finite outer process deadline. There is no
automatic retry, continuation, upload, or fallback copy mode.

## Original APIs and restore sequence

The unchanged read-only collector is loaded only after verifying its exact
18,711-byte body and SHA256
`2ec1467444473607d1a49dfa6ab5123a1fd6b14ccfb294201e5472c9dfef8883`.
Its `node`, `members`, `identity`, `command`, `read_xattrs`, and `birthtime_ns`
implementations remain original. The source specification stays exact
`f19c06c0c034ac2edaee24743df5b6b9d7b95bd0a545434150c302e594758c17`.
No collector main or retirement function is called.

The normal m1 process must be Darwin arm64, Python 3.12.16, UID/EUID 501 and
GID/EGID 20, without optimized assertions. Root's actual pinned-interpreter probe
confirmed the needed no-follow `utime`, `lchmod`, and native attribute APIs. The
fresh output is private and exclusive. The existing maintenance lock is taken
nonblocking in shared mode and retained through initial and final original-input
verification. A busy lock refuses the one invocation; it is never waited out or
removed.

For each role, the control performs the following finite sequence:

1. Recheck the original archive and framework bodies, membership, metadata,
   actual empty ACL output, and absence of observed handles under the existing
   lock. Original atimes may change through read-only verification; all other
   original identity fields remain exact.
2. Copy the existing Mac ZIP into a fresh owned role path, requiring its exact
   size/hash to equal the already recovered encrypted archive. This is a
   byte-equality reuse of the verified payload, not a new Mac archive. Root need
   not stage four additional 100 MB copies from Google.
3. Extract only the exact closed member set. Directories are inferred from the
   original specification; paths are exclusive and bounded. Relative symlink
   payloads and serialized modes are verified before creation. Regular entries
   are streamed to EOF, checking CRC, size, and hash. No generic `extractall` or
   unreviewed path is used.
4. Apply actual file/directory modes through an owned file descriptor and actual
   0755 link mode through `lchmod`. Creation must already yield UID 501/GID 20,
   flags zero, no hardlinks and no inherited xattrs/ACLs. Unexpected security
   metadata refuses; it is not silently cleared or discarded.
5. Read back every restored body or link target with the original collector.
   Parse the actual raw `ls -ldne` row for every restored node and require zero
   ACL continuation entries and exact mode/owner/group/link count/size. Verify
   the no-follow xattr result is empty and recheck the whole membership. Perform
   the scoped no-handle observation before applying final timestamps.
6. Restore `atimeBeforeReadNS` and `mtimeNS` with integer `os.utime(..., ns=...,
   follow_symlinks=False)`. Restore creation time using the original qualified
   COW-r3 native `setattrlist(ATTR_CMN_CRTIME)` 16-byte timespec and exact
   `getattrlist` readback. Only its two old COW path guards are adapted to the
   exact fresh-node ownership map; the native packing, options and readback are
   unchanged. No original path is an allowed setter target.
7. Read back all timestamps, modes, UID/GID, flags, link counts and empty xattrs
   without rereading contents or link targets. This avoids making the final
   atime assertion after a content read that may change it. Body proof remains
   bound to the same created inode; only the declared metadata setters occur
   between body verification and final metadata observation.
8. Persist a complete role proof before deleting anything. Only then remove the
   exact freshly created role nodes with identity checks, deepest paths first.
   An incomplete or failed role is retained with the receipt. Begin the next
   role only after the preceding verified temporary root is gone.

The restored inode, ctime, allocated size, and filesystem directory-size value
are newly observed values, not copied source identity. Exact file/link bytes,
targets and the specified current metadata must match. The original source's
device/inode/ctime remain unchanged and are checked again after all four roles.
The temporary role's membership read used immediately before removal can affect
its directory atime after its verified metadata snapshot; the proof records the
completed snapshot before that cleanup. No persistent restored product is
claimed after temporary cleanup.

## Concrete future invocation and staged inputs

The fixed new input directory is:

```
/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/old-native-eight-rolling-restore-input-r1
```

Stage the exact source controller, unchanged collector, raw R2 inventory,
44,674-byte recovered metadata companion, original Google restore result, actual
metadata PUT/GET receipts, and fresh root owner/capacity review there. The input
directory must be private mode 0700. `admission.template.json` is deliberately
not admitted; its future dates, actual receipt hashes, peer forecast, and root
decision must be filled from real evidence by root. No template itself grants
execution.

After root review and actual admission, the only proposed command is:

```
/opt/homebrew/opt/python@3.12/bin/python3.12 -B <input>/restore_current_metadata.py --restore-exact-eight --admission-sha256 <actual-admission-sha256>
```

Root must supply the finite outer deadline, retain the actual command/exit,
and reconcile any failure. No native build, test, SDK, service, compiler, source
write, signing, or simulator operation is in this invocation.

## Actual result versus root terminal qualification

`result.json` is the raw controller receipt with schema
`pro02-exact-eight-darwin-rolling-restore-controller-result-v1`. It can report
completed role observations, but `actualProcessExitCode` is always null. A
controller cannot certify its own later external process terminal.

Only after joining the actual terminal, unchanged input pins, all four durable
role proofs, full 80-node result, drained temporary roots, signal/deadline status,
and resource maxima may root fill `qualification.template.json`. The resulting
actual qualification must use schema
`pro02-exact-eight-darwin-rolling-restore-result-v1`, state
`PASS_ALL_FOUR_ROLES_AND_CURRENT_METADATA_RESTORED`, and actual exit code zero.
It carries the required original fields for the independently reviewed exact
eight retirement controller: inventory hash, four roles, all 80 mappings,
original inputs unchanged, owned temporary roots drained, and measured positive
payload allocation no larger than 512 MiB. It must also retain references to the
raw controller result and actual process terminal. The template starts with all
future observations null/false.

The separate root metadata-recovery qualification can then join the genuine
companion PUT/GET and this Darwin qualification. Neither proof grants retirement
by itself. Original owner release, current no-handle/source-reference/retention
checks, actual action-expiry bounds, and root's separate exact-eight admission
remain necessary. The optional five intermediates, parent dependency archives,
current 884 and 6843 material, all Products, all caches and foreign paths remain
outside this restore and its cleanup scope.

## Source verification

This packet is checked by AST and exact immutable source/receipt joins only.
No controller is imported or executed, no test is run, and no Mac or Windows
action occurs while preparing it. The known native creation-time setter and
read-only metadata getter are preserved and their precise adaptation is recorded
in the source seal. Runtime metadata behavior and capacity remain explicit
future qualifications.
