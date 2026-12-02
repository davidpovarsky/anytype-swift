# Original live managed-account ACL acceptance

Status at this source checkpoint: **SOURCE ONLY — NOT COMPILED / NOT RUN**.
This document and the one new test do not start a network or qualify a binary.

## Owned surface and immutable inputs

The fixture is the new
`any/internal/server/unified_managed_account_acl_peer_test.go`, based on
`3bbfc6252bfbea125d2fea39409b27a23b984de5`. It does not edit the original
`unified_managed_peer_test.go` or `unified_managed_source_structural_peer_test.go`.
It reuses the former's unchanged, memory-only `unifiedPeerIdentity` provider.
It uses the actual SDK, original configured peer pool, original RPC and signed
ACL implementations. It installs no mock coordinator, account, permission,
capability, journal, renderer or content database.

The original deployment plan is independently owned under
`Tools/ManagedDocuments/LiveNetworkPlan/20261202` at
`35bd1daee0259aa7c08bac6bcde37a739e9ccf00` and successors explicitly approved by
the integration owner. Its initial source plan is not a deployment receipt.
The later aggregate source and binary inputs must be joined by the runner.

| Input | Required original source |
| --- | --- |
| SDK and shared any-sync | One reviewed aggregate containing the raw read fences, retained transport proof and explicit public `ManagedReadPolicyV1` selection; native and shared-sync receipt pins must match |
| Tree server | `c5611f06d1df51473a1bf578c286485a09c0065b` over original node `1a106249898493171fb704dc28f60a63036fee81`; build against the same reviewed shared-sync source, never stock `v0.13.6` |
| Coordinator | Original `7948962800b7662dcf4ba0e224bf38fcc5e83877` (`v0.13.2`) |
| Consensus | Original `9f3486a3e2ba0a50855db4b50c5ef71a3f362ba5` (`v0.13.3`) |
| Original configuration/bootstrap | Owned deployment plan and actual successful original `confapply`; no direct ACL database writes |

The prior transport 19, local raw ACL 1, local NodeConf 1 and same-account P2P
cohorts keep their own executed source pins. They do not establish live
coordinator/consensus propagation or this account-removal result, and they are
not selected by this gate.

## Topology

There are **four SDK roles over three accounts**: administrator A, managed
devices M1 and M2 sharing account M but using distinct original device keys and
databases, and unrelated account F. All four SDKs explicitly set
`P2P.Enabled=false`, `P2P.LocalDiscovery=false`, and `P2P.Global.Enabled=false`.
Original `p2pServer.Run` exits before listeners in this configuration; the
original configured-network pool, coordinator, consensus and Tree clients
remain active. The fixture checks the runtime listener state/port and direct
peer inventory. It does not inject discovery or bind any SDK listener.

The existing local deployment must contain exactly three Tree processes, one
coordinator and one consensus process. Every advertised TCP and QUIC address
must use a literal loopback IP and an explicit nonzero port. No DNS, wildcard,
staging or public address is admitted. The fixture neither creates a network
namespace nor alters a firewall, service, credential, account or system limit.

Only the three Tree endpoints must advertise the exact authenticated managed
read policy. The original coordinator and consensus serve their original
control protocols and need no managed-content policy claim. A source receipt
cannot substitute for a successful original transport handshake.

## Required environment and deployment receipt

The test is registered only with `mobile && pinkha_managed_live_acl_acceptance`.
Missing or invalid inputs are **fatal**, never a skipped or successful test.

| Environment | Meaning |
| --- | --- |
| `PINKHA_MANAGED_ACL_CLIENT_CONFIG` | Absolute path to the original flattened public `client.yml` |
| `PINKHA_MANAGED_ACL_CLIENT_CONFIG_SHA256` | Exact lower-case SHA-256 of that file |
| `PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT` | Absolute path to the actual public deployment receipt |
| `PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT_SHA256` | Exact lower-case SHA-256 of that receipt |
| `PINKHA_MANAGED_ACL_EVIDENCE_DIR` | Existing absolute directory for a new private synthetic run directory |

Configuration and receipt are limited to 128 KiB each. The public receipt's
exact JSON shape is:

```json
{
  "contract": "pinkha-managed-live-acl-deployment-v1",
  "state": "ready_for_acceptance",
  "clientConfigSHA256": "<64 lowercase hex>",
  "configurationID": "<actual original configuration ID>",
  "networkID": "<actual original network ID>",
  "epoch": 0,
  "nativeSourceCommit": "<40 lowercase hex aggregate source pin>",
  "sharedSyncSourceCommit": "<same aggregate source pin>",
  "sharedSyncTree": "<optional 40 lowercase hex tree>",
  "nodeSourceCommit": "c5611f06d1df51473a1bf578c286485a09c0065b",
  "coordinatorCommit": "7948962800b7662dcf4ba0e224bf38fcc5e83877",
  "consensusCommit": "9f3486a3e2ba0a50855db4b50c5ef71a3f362ba5",
  "nodes": [
    {
      "peerID": "<actual original node peer ID>",
      "role": "tree",
      "addresses": ["127.0.0.1:4430", "quic://127.0.0.1:5430"],
      "processID": 12345,
      "processStartTicks": 123456,
      "executableSHA256": "<64 lowercase hex actual executable digest>"
    }
  ],
  "mongoReadiness": {"<optional public custody evidence>": true}
}
```

The example is deliberately incomplete and cannot pass: `nodes` must contain
exactly five unique peers/processes with role counts 3/1/1, matching the exact
original configuration. Epoch zero is legitimate only when it is the actual
coordinator-served original value. No secret keys, invite tokens, passwords,
Mongo connection strings, command lines or authentication environment belong
in this receipt. The fixture checks only the five receipt-specified Linux
`/proc/<pid>/stat` start ticks and `/proc/<pid>/exe` hashes; it does not inventory
other processes or manage services. Source labels are joined custody evidence,
not executable remote attestation. The controller must separately verify the
source/dependency/build manifests and their relation to these executable hashes.

Each SDK calls original `NetworkConfiguration` through its own authenticated
configured coordinator connection and requires exact configuration ID,
network ID, epoch, peer IDs, roles and addresses. Tree content reads additionally
require the actual connection's `CtxManagedReadPolicy` and original parsed,
nonempty authenticated account key and transport peer identity. Unknown or
stock server behavior cannot silently become acceptance.

## One authentic scenario

1. A creates an original Space and a small source-v1 canary under A's own
   original source identity. This canary makes pre-grant denial an actual
   existing-content test. M never materializes that foreign-origin document
   through the importer; its authorized read is a raw native Tree read only.
2. A creates an original invite. M1 joins with the original encoded invite and
   must receive `ErrJoinPending`; ordinary `Spaces.Get` must refuse the pending
   Space. A observes the exact M join record through original `JoinRequests`.
   Every actual Tree must already hold the canary, show an actual signed ACL
   without M permission, and send zero content messages to M1 and F.
3. A calls original `AcceptRequest(recordID, PermissionWriter)` once. M1 gets
   the accepted Space; M2 discovers it through original `SyncSpaceList/Get`.
   Both report the same account and writer membership, distinct device IDs.
   The same Trees now permit M1 to read the exact existing canary.
4. M1 creates the principal source-v1 document. Its source account, root,
   logical ID, source key, projection and signed operation stay bound to M.
   M2 recovers the original signed source receipt and reads the current Hebrew
   text through the real SDK. Explicit pool requests to all three Tree IDs
   prove actual native root/record delivery; F receives native ACL denial.
5. M2 is fully closed. M1 appends one 65,537-byte random inline managed asset
   through the original asset/CAS service and commits a later source update
   with the genuine current source revision. M2 reopens its same native
   databases/device, receives both through the Tree fleet, reads the exact
   bytes/metadata, reconciles the original asset once without duplication,
   and recovers both original source receipts without replacing newer text.
6. A calls original `RemoveAccounts(M)` once, including original read-key
   rotation and live coordinator/consensus work. Each Tree must expose the
   actual removal frontier from that same serving owner's native ACL stream.
   Only after this does the fixture assert zero-message ACL denial on the
   retained M1 native Peer handles. An unrelated F remains denied. Separately,
   M1's original local `Members.Me` must converge to its removed tombstone with
   `PermissionNone`. The retained original Space then receives exactly one new
   `CommitManagedSource` call using the exact current reference captured before
   removal. It must return original `list.ErrInsufficientPermissions`, with no
   change ID, historical evidence ID, acknowledgement, replay flag or current
   reference. Closure, lookup, timeout and CAS errors do not satisfy this check.
   A's positive raw control runs after that attempt and proves the stored
   root/body/frontier remain available and unchanged on every Tree.
7. M2 closes and reopens again, retaining account/device/source identity but
   obtaining fresh native transport connections. Each actual Tree again proves
   its removal frontier and denies M2's raw content request. All four SDKs
   recheck the actual unchanged coordinator configuration and absence of direct
   discovery/listeners.

`PoolInternal().Get(TreeID)` borrows the owner's real original connection.
The fixture constructs only original rootless `synctree.NewRequest` lookup
messages and original `syncacl.NewRequest` messages. It never bypasses a
client-side content guard to send a managed root to a foreign endpoint.

### Serving-frontier proof

Deprecated `AclGetRecords` is expressly excluded: the original Tree handler
proxies coordinator, so it would not prove the ACL used by that server's
content fence. Instead, original `ObjectSyncRequestStream` targets the actual
native ACL object. `syncacl.HandleStreamRequest` locks its live ACL while
building `FullSyncResponse`; the response includes its actual head and original
signed records. The fixture requires the expected frontier and validates those
unaltered bytes using original `list.NewInMemoryStorage`,
`BuildAclListWithIdentity` and `recordverifier.NewValidateFull`, and separately
using original `recordverifier.New(crypto.DecodeNetworkId(networkID))` for the
actual network acceptor. Both original validators must agree on the returned
head and membership; no new verifier or signature format is introduced.

This last step is an ephemeral, read-only verifier of returned evidence, never
installed into a running SDK/node and never used as permission authority.
The exact returned root is retained; an original first root record is handled
without re-signing, reordering or inventing records. Duplicate/invalid records,
wrong roots, unexpected stream shape or a missing removal head cannot count as
convergence. A caller's `Members.Me` or local runtime state alone cannot prove
server convergence.

The denial assertion requires zero received ObjectSync messages, zero payload
bytes and the original code-zero `managed read denied` error over a still-live
policy-qualified native Peer. Timeout, EOF, missing tree, unsupported policy,
transport close or an arbitrary nonzero error is not accepted as ACL denial.

### Separate native writer-refusal boundary

The added writer check is not implied by raw-read denial. It reaches the
original public `space.CommitManagedSource` on the still-loaded M1 Space,
without refreshing the captured source revision, installing ACL state or
retrying an operation. Its source identity/account/network/Space/key stay
unchanged; only a new operation ID and source content/hash are supplied.

The original route is `CommitManagedSource` → `ManagedSourceJournal` →
`CheckManagedSourceIdentity` → `CheckManagedCreationWriter`. The current
writer check precedes journal opening/reservation. For this prior Writer,
`aclmirror_watcher.mirrorWriteGate` deliberately leaves `PermissionNone`
unchanged; its separate `ErrReadOnlySpace` cache applies to Reader/Guest
roles. Original commonspace cache retention and the removed membership
tombstone allow the retained handle to reach the native ACL check. The
fixture requires its exact insufficient-permission error; if the actual
owner instead closes or another admission fails, this gate fails.

This assertion proves the local native writer refuses after its own original
ACL has learned removal. The separate signed serving-node frontier and
zero-message raw reads prove remote read enforcement. Neither observation
claims rollback of previously delivered bytes or a global write
acknowledgement. This successor remains source-only until the integration
owner runs the one selected live-network method.

## Dispatch and evidence boundaries

No dispatch is authorized by this guide. After the owner has reviewed the
source, real deployment receipt, capacity and original service readiness,
select only:

```text
go test -tags 'mobile,pinkha_managed_live_acl_acceptance' -race -p 2 -count=1 \
  -timeout 15m -run '^TestUnifiedManagedAccountACLRevocationAcrossPeers$' \
  -v ./internal/server
```

Use the approved original workspace/toolchain and read-only dependency policy;
the five required environment values must come from the reviewed owned
deployment, never from checked-in examples. A controller must capture exact
Git/tree, complete source/dependency hashes, toolchain, actual selection, all
stdout, terminal status and source/lock readback. Any selected test skip is a
gate failure. This fixture has no skip branch.

The fixture retains its own private synthetic native databases on **both**
success and failure. It awaits every original SDK close and then clears its
in-memory authentication buffers. `RESULT.json` records phase, public synthetic
locators, input/asset hashes, source receipt identities, serving frontier and
raw transfer hashes. It does not record content, native raw envelopes, private
credentials or invite tokens. Keeping the state is deliberate for this first
live gate; a receipt write failure must not erase original native diagnostics.
Only the evidence owner may archive and later clean these exact owned paths.
No deployed service data or process is changed by fixture cleanup.

This is a Tree-network account/grant/removal test. It is not direct P2P
acceptance, transport redesign, global exactly-once/remote durability ACK,
recall of already delivered data, Apple protected-identity recovery, actual OS
process restart, original-editor UI acceptance or three-application product
acceptance. The cold reopen stays in the same test process. Existing source
importer ownership is unchanged: M1/M2 are the same source-origin account,
while A controls the original Space ACL and F remains unrelated.
