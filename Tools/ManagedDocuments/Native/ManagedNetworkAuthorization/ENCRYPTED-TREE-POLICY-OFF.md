# Original encrypted SDK → Tree regression with managed policy off

Status of this successor: **SOURCE_ONLY_NOT_COMPILED_NOT_RUN**. This packet
repairs only the cold setup of one opt-in Linux fixture. It does not start, stop, reconfigure, rebuild, or qualify any service.
The accepted managed ACL fixture and its actual R2 result remain unchanged.

## Exact scope and source

New selector:

`TestOriginalEncryptedPolicyOffSDKTreeMaterialization`

New source:

`any/internal/server/encrypted_tree_policy_off_live_test.go`

The original isolated source base is public
`d5ae3dae7ed2559712f88dfdd75bbf942e9a3e84`; this two-path cold-setup successor is
based on the frozen fixture `768dd0c044185a4ca7ed7d507cc95b41c8026026`. Its production composition is
`2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb`. The only new tracked files are this
guide and the fixture. No native production code, existing test, module file,
workspace, checksum lock, runtime record, or service binary changes.

The one remaining compatibility path is the original node
`c5611f06d1df51473a1bf578c286485a09c0065b`, based on upstream
`1a106249898493171fb704dc28f60a63036fee81`. Its
`nodespace/streamopener.go` calls `managedSubscriptionSpaces` before adding
subscription tags; lines 95–98 preserve the original space IDs when the actual
peer does not negotiate the managed policy. The file SHA-256 is
`0e6081ee84849c70b2014c9d5f21c41a32f3c799dfb84af822da62f2c1e0dabd`.

Previously accepted evidence already covers encrypted raw delivery through the
original secure transport, the old seven-input policy-off lifecycle, ordinary
encrypted store/reopen, local legacy CAS, and encrypted-source migration. Those
passes are reused. This selector adds the actual deployed node subscription /
original SDK materialization journey. It does not replay ACL removal, managed
creation, source-v1, assets, transport, CAS, or migration cohorts.

## Required original deployment

The fixture reuses the existing strict helpers from
`unified_managed_account_acl_peer_test.go` without editing that file
(SHA-256 `d8a2e933cb7b49a425eb330cc64644201b7cea13be70a8934c8f7624bea3d4e4`).

The original services must remain the separately admitted Tree-only deployment:
three original Tree nodes, original coordinator, original consensus and the
existing authenticated Mongo replica set. Original service pins are:

| Component | Source |
|---|---|
| Shared sync / native production | `2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb` |
| Tree node | `c5611f06d1df51473a1bf578c286485a09c0065b` |
| Coordinator | `7948962800b7662dcf4ba0e224bf38fcc5e83877` |
| Consensus | `9f3486a3e2ba0a50855db4b50c5ef71a3f362ba5` |

The four unchanged deployment inputs are:

- `PINKHA_MANAGED_ACL_CLIENT_CONFIG` — private original flattened client YAML.
- `PINKHA_MANAGED_ACL_CLIENT_CONFIG_SHA256` — exact input body hash.
- `PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT` — the strict, public v1 projection.
- `PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT_SHA256` — exact receipt body hash.

The strict producer-v1 projection from deployment-contract-r2 is required. The
larger original operational receipt was rejected before any SDK start by the
old live R1 strict decoder and must not be supplied instead. Do not modify,
relax, or recreate the existing schema to run this test.

The new, separate output input is:

- `PINKHA_ENCRYPTED_TREE_EVIDENCE_DIR` — an already existing absolute, clean,
  nonsymlink, current-user-owned directory with no group/world permissions.

This must be a new private fixture output directory, separate from the managed
ACL run. The test creates a private `native-encrypted-tree-*` child. It never
reads the operational process environment or daemon raw output, and never
changes the deployment. Preflight binds the exact original client and v1
receipt, all five service PID/starttick/executable hashes, loopback addresses
and the expected original roles. Actual authenticated coordinator RPC then
verifies the served configuration ID, network ID, epoch, node identities,
addresses and roles. This custody check is not a remote code attestation.

The new fixture additionally requires the deployment's native/shared source
fields to equal the exact production pin above. A changed fleet or composition
requires review; it must not silently inherit this receipt.

## One synthetic encrypted journey

1. Generate one full 64-byte Ed25519 account private key and two distinct full
   device private keys in memory. Open writer A with the original SDK and its
   own native directory. Set `Network.ManagedReadPolicy: ""` explicitly, and
   set P2P Enabled, LocalDiscovery and Global Enabled to false. All listeners,
   direct/global peers and relay/account-discovery activity must remain absent.

2. Check all three actual original Tree peers through the original pool:
   authenticated peer/account identity, open connection, and **absent** managed
   policy context. The old helper's `managed=false` argument alone does not
   assert policy absence; the new fixture adds that assertion.

3. Create a regular original space and a plain page using
   `Space.Objects().Create(ManagedPlaintext:false)`. Create a paragraph with the
   original `editor.Create`. Require the native document classification to be
   encrypted, an actual signed native ChangeId, one original block ID, no
   rejected operation and exact authorized SDK plaintext.

4. Push the original document through original SDK synchronization. Read the
   original Tree response from every actual node. Require the create ChangeId,
   a nonempty ReadKeyId, original CID/signature verification and a ciphertext
   payload that does not contain the complete synthetic plaintext marker.
   Compare complete document raw-record hashes across all three nodes. Then
   complete the separate original account-index publication fence described
   below. Close and drain A only after every configured Tree contains all of
   the frozen signed account-index heads.

5. B's directory must not exist before its first original SDK Open. B uses the
   same account, a different device, the same policy-off/outbound-only config
   and no copied database. Recover the account's original space index through
   `WaitListSynced`, then bounded original `Spaces.Get` and `WaitIndexSynced`.
   Only `errors.Is(err, space.ErrSpaceUnknown)` may retry for at most 30 seconds,
   with a 250-millisecond interval and original cold `SyncSpaceList` calls. Any
   other Get or cold-sync error fails immediately. Read the same native block
   and plaintext. No injected row, fake ACL, private-store copy or
   `Track` membership shortcut is used.

6. Reopen A on its original directory and keys. Register B's original
   `QuerySubscription` for the already materialized paragraph. Require its
   initial row. After original stream setup, complete B's original
   `SyncHeads` baseline, capture the completed-round snapshots and cached peer
   instances, and begin a monotonic 25-second window. A performs one ordinary
   `editor.Patch` on the same original block.

7. During that window B only consumes the original subscription and reads
   local diagnostics / the existing peer cache. There is no receiver
   SyncHeads, index refresh, cold object read, explicit RPC or redial. Require
   exactly one matching original Updated event with a nonempty local apply
   VersionId. An observed completed round, peer close/replacement, policy
   change, subscription error, timeout or scheduling overrun fails the
   attribution. There is no retry-to-green inside the selector.

8. Read exact latest plaintext through the authorized original SDK, then
   observe both create/update ciphertext records on all three Trees. Compare
   the actual signed native heads and preserve the original block/navigation
   identity. Close the subscription and both owners. Reopen B on its original
   native directory and keys and read the same latest state/heads. This last
   step is a same-process owner/database reopen, not a separate OS process or
   proof of remote durability.

All writes use original ordinary encrypted APIs. Managed creation, metadata
adapters, source-v1, structural activation and production capability flags are
not involved.

## Cold-publication successor and retained first failure

The original fixture source `768dd0c044185a4ca7ed7d507cc95b41c8026026`
compiled successfully, then its first actual live test failed before any warm
subscription observation. The test reached
`fresh-authorized-receiver-materialization`: original `WaitListSynced`
returned, but the immediate `Spaces.Get` returned wrapped
`space.ErrSpaceUnknown`. The recorded error digest was reconstructed from the
original error format and the same public SpaceID. This proves unavailable
local account-index admission; `techspace.Get` also returns false for an index
load error, so it does not uniquely diagnose a missing row, decryption failure
or ACL failure.

The exact first attempt remains retained, with no source, lock, fleet or
runtime-record rewrite:

| Retained input/result | SHA-256 |
|---|---|
| Original compiled race binary | `1eb422f6b263e96015c87745b438f72b9ba0ea2950ce2b6ca1f080c4065d49f8` |
| Compile result | `530ad840a18270904f7765ebef2b79fa673d764b5e2c2e248cf9139c6f1b32d5` |
| Actual live R1 result | `c33c5db86da6bc95de42d6b0085d21a32d632589325bb3b84be0d2510eec7af3` |
| Actual live R1 native receipt | `f1b0e24a40f670bd63aeb21329b8709f3637b55ed77aa8da4d916936686f9e56` |
| Private live R1 raw log, retained by hash only | `6c8f951f8a04371c015e185eee21a413a228f48eaec02029ff0d5581a4219346` |

Those files live under
`/mnt/development/projects/evidence/pro02-encrypted-tree-policy-off-20261202/`
in `compile-r1`, `live-r1` and `live-r1-private`. The actual test failed
in 10.50 seconds; the owned test process group drained with zero live members.
A separate earlier launcher-only private-input-base failure never entered this
runner or test. Neither failure is a successful encrypted regression or a
warm-subscription result.

The missing fixture prerequisite is a positive publication fence for the
**account's derived index tree**, separate from the already-proved encrypted
document tree. Original `SyncSpaceList` only runs `SyncHeads`.
The original diff loop can return nil after per-peer errors; the SDK's inline
tech-space path sends existing-tree full-sync requests asynchronously. A nil
round therefore does not acknowledge publication of the new space-index row.
The original e2e bundle path also waits for `Spaces.Get` after its
`WaitListSynced` gate, while keeping its writer alive. This fixture deliberately
requires the writer to be closed before the fresh receiver opens.

This successor changes only the fixture and guide:

- Before closing A, use original `WaitListSynced`, confirm the intended local
  row through original `Spaces.Get`, then obtain original `TechSpaceId`,
  `SpaceIndexObjectId` and `Debug().Object` heads. Freeze a copied, sorted,
  nonempty native frontier. This is a read observation, not a new index row.
- Within a 90-second publication budget, ask every original configured Tree
  for that exact index using the existing generated request/response decoder.
  Verify its original derived root CID; derived roots are intentionally
  unsigned. Every required non-root captured head must separately pass the
  original CID/signature verifier, have the original account signer, nonempty
  ReadKeyId and encrypted Data. No key or replacement decryption is supplied.
- Require all three Trees to hold the same captured signed changes and root.
  Later account metadata may advance a Tree's frontier; it cannot change the
  frozen comparison heads. The proof is record presence on each original
  Tree, not a newly invented global ACK or a claim of quiescent account history.
- Close/drain A and retain the absent-B-directory assertion. Only then perform
  B's cold bounded original Get convergence. No generic-error retry, injected
  row, `Track`, copied state or key workaround is allowed.
- Retain the existing warm subscription body byte-for-byte. No new refresh or
  retry enters its monotonic observation window.

The public receipt adds only allowlisted native IDs/heads, root/record/cipher
hashes, signature-validation booleans, ReadKeyIDs, completed-Tree count,
timestamps, durations and cold Get/retry/sync counts. Partial proof and timing
are retained on failure. No original index row content or private key appears.

Exact production witnesses at `2d52239` (unchanged in `768dd0c`):

| Path under the embedded SDK unless prefixed `sync/` | Lines | SHA-256 |
|---|---|---|
| `internal/spaceimpl/service.go` | Get 901–908; SyncSpaceList 1042–1044; WaitListSynced 1057–1074 | `50d52ecb5c76a6411713cca1f84d920bb2925faf4b0ac0fbeb01a61672a2a6ec` |
| `internal/techspace/service.go` | derive/open 168–181; Add 241–268; Get 527–539 | `4f553a2754da56b7c200639a0eb6780100051bf6289e80246866dd3b88f1955f` |
| `internal/anysyncx/treesyncer.go` | SyncAll 208–229; existing-tree async exchange 340–358 | `f17c216c0adb8f544be27dd06e7c31658a2979b0b72923ad07736ebbe843ab5e` |
| `sync/commonspace/headsync/diffsyncer.go` | per-peer error/return 99–124 | `ccafa2a49330d9915efd2635dd0d16fc6425cce147b9eab6050f0542474e4df6` |
| `e2e/bundles_test.go` | original cold Get loop 100–119 | `d16d769d3185fc43900fe552b35f332b17159e895bba5a7ebfcda3d1c797fc76` |
| `e2e/cold_sync_test.go` | account-index convergence 133–178; Get loop 193–200 | `5dce2e3492d2034b2166d0efc8ed822a76b2f0e369613812c2c3f3933421cc25` |

## Exact observation semantics and limits

The original public `Space.Debug().Space().Peers` snapshot maps to
`internal/anysyncx/treeSyncerAdapter.record`. It records the latest **completed**
`SyncAll` call per peer: completion time, New and Changed counts, and LastErr.
It has no public round identifier or in-flight-round counter. This fixture
does not invent one, treat a local VersionId as a cross-peer revision, or
equate a completed-round timestamp with a server acknowledgement.

The original `headSync.DiffSync` awaits its sync call and invokes
`periodicSync.ResetTimer`; the configured interval is 30 seconds.
`encryptedTreeWarmWindow` is 25 seconds measured by Go's monotonic clock, and
the final check rejects elapsed time reaching 30 seconds. The original
stream-reopen recovery path can also schedule a head-sync. A changed completed
snapshot or cached peer instance therefore invalidates warm attribution.
`Pool.Pick` is the original no-dial lookup; the test does not reconnect a peer
to obtain a passing observation.

The positive label is deliberately
`observed_update_without_completed_round_or_peer_replacement`. It is an
observed live subscription/materialization result within this original public
diagnostic boundary, **not an assertion that every possible in-flight internal
recovery operation is externally observable**. The initial cold B read and the
separate Tree ciphertext proof remain distinct witnesses. An unsuccessful or
ambiguous warm window is an actual failed/unqualified attempt; retain it and
review its native diagnostics instead of weakening the predicate or silently
retrying.

Original source witnesses at the pinned production composition:

| Source | Relevant original contract | SHA-256 |
|---|---|---|
| `space/subscribe.go` in embedded SDK | QuerySubscription / Updated / local VersionId | `fde90c275bce97089ba38ad6818ed8b09a9adbc9da6608dd5c4e3a6dd69a5577` |
| `internal/spaceimpl/debug.go` in embedded SDK | Public completed-round projection | `ab3d41412f844df5884e91f3692b384bc4cd32d6ceaea582f6babc44444245c5` |
| `internal/anysyncx/treesyncer.go` in embedded SDK | SyncAll defer → record; completed timestamp | `f17c216c0adb8f544be27dd06e7c31658a2979b0b72923ad07736ebbe843ab5e` |
| `internal/anysyncx/spacesync.go` in embedded SDK | Original stream and recovery resync | `5036ea3f1c2626e4da93780f05fc6035b714a3d49f678d606bfd719f61a0f802` |
| `sync/commonspace/headsync/headsync.go` | Awaited DiffSync / periodic timer reset | `44a9a963cde82e4616f6d9337886cd695bc9e3740d0c70dbe41bf1f2c1b20fa9` |
| `sync/commonspace/object/tree/objecttree/changebuilder.go` | Original CID and public signature verifier | `b473107b7a6c514cae9034f4b9593698e312e9c1b553860304a3177f20d8a57b` |
| `any/internal/editor/api.go` | Original Create / Patch / Get | `e081c82f83e6e0cd5ead8a59113e19117bc07c2c468483ff433e6e566634b6ca` |

The raw observer uses the existing generated
`ObjectSyncRequestStream`, original `synctree.NewRequest` and original response
decoder. It calls `objecttree.NewChangeBuilder(...).Unmarshall(raw,true)` for
the CID and public signature checks. It supplies no symmetric key and does
not decrypt `Change.Data`. ReadKeyId and ciphertext hashes come from that
original decoded encrypted record; actual plaintext materialization remains
the original SDK's responsibility. No RPC server/adapter, fake coordinator,
custom crypto or second document store is introduced.

## Separate targeted successor compile plan — not executed

The source-only worktree may be sparse. Do not compile against missing original
modules or copy replacement files into it. A future admitted compile must
materialize the reviewed exact source into the new owned successor checkout and
create a **new external workspace** with all seven original modules:

1. native `sync`;
2. native `heart`;
3. native `any`;
4. native `any/.runtime-artifacts/sdk-source`;
5. the unchanged original node source;
6. the unchanged original coordinator source;
7. the unchanged original consensus source.

Use the exact existing Go 1.27.4 executable:

`/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go`

SHA-256: `de0ae3e082ce7599eae4fb69fa2ef1e43b8f31ffd3fce62cdf81930aa9005050`.

Retain source/input/body hashes, the actual selected 775-module / seven-main
graph, all sixteen original module/workspace lock bodies before and after,
and the existing original sums. Use GOTOOLCHAIN=local, GOSUMDB enabled,
GOPROXY=off first, GOMAXPROCS=2, GOMEMLIMIT=2GiB, readonly modules and p2.
Any missing dependency or compile error is a retained terminal attempt,
not permission to change manifests, versions, locks or the production fixture.
The previously reviewed exact-GoModSum metadata completion may be reused only
against the retained immutable original sum and unchanged selections.

From the original `any` module, the future compile-only command is:

```sh
go test -mod=readonly -p=2 -race \
  -tags='mobile,pinkha_managed_live_acl_acceptance,pinkha_encrypted_tree_acceptance' \
  -c ./internal/server -o "$OWNED_OUTPUT/server-encrypted-tree.test"
```

The Linux/mobile/both-opt-in build expression deliberately requires the old
unchanged live helper file. Its old test is compiled as a dependency, **not
selected or rerun**. Preserve version-m, ELF/ldd, binary hash/size and exact
pre/post source state. No helper or service starts during this compile.

## Separate one-selector successor live plan — not executed

Only root / the assigned fleet owner may admit the live execution. Require
fresh exact PID/starttick/binary/config custody and resource fit. Supply the
four unchanged private/public deployment inputs plus the separate private
encrypted evidence directory. Do not start/restart the fleet or regenerate
configuration merely to satisfy this fixture.

Run the newly compiled race binary exactly once with:

```sh
"$OWNED_OUTPUT/server-encrypted-tree.test" \
  -test.run='^TestOriginalEncryptedPolicyOffSDKTreeMaterialization$' \
  -test.count=1 -test.parallel=1 -test.timeout=12m -test.v
```

Use a bounded original runner and record its exact hash/argv/env-name allowlist.
Do not execute the accepted managed ACL selector, old transport/CAS/migration
cohorts, or any Apple job.

The private native directories are retained on success or failure. The public
`RESULT.json` records only allowlisted source/config/deployment hashes,
account/device/space/object/block/change/read-key IDs, ciphertext and plaintext
hashes, native heads, completed-round data, durations and booleans. It never
contains credential bytes, plaintext content, ciphertext bodies, raw signed
envelopes or private client configuration. The original runtime's unscreened
stdout/stderr remains private; publish only an audited allowlisted summary and
hash. This fixture's public receipt is evidence, not an ACL authority or a
remote durability acknowledgement.
