# Managed raw sync authorization — source candidate

This successor is **source only, not compiled or accepted**. It begins at native
`5807ad5d23e7c842bb4c92e58dbee44f4823f2d7`. The previous source audit is retained at
`/mnt/development/projects/evidence/pro02-managed-network-authorization-20261202/source-audit-r1/`.
The unchanged native `5807` and earlier binaries do not contain these fences.

The implementation consumes the separately owned original SecureService seam:
`Config.AdvertiseManagedReadPolicy` (default false),
`secureservice.ManagedReadPolicyV1`, and `secureservice.CtxManagedReadPolicy`.
An account signature alone on a transport with a caller-claimed peer ID is
insufficient. The capability getter must prove the original authenticated remote
peer and encrypted payload transport as well as the account credential. In
particular, unproven WebTransport peer IDs and a TLS handshake followed by raw
TCP payload cannot authorize managed delivery. No SDK/node policy is
advertised in this checkpoint, and no server/network acceptance is claimed.

## Original authority and data

The original built native root supplies the actual Space, root CID and class.
The exact managed classes are `itorah-managed-document-v1` and
`itorah-managed-source-document-v1`. Creation-v2 names a payload contract, not a
third root class. Malformed/inconsistent roots and unknown reserved
`itorah-managed-` classes are refused. Other well-formed original root classes
retain their original transport behavior; that is not a new proof that all of
them are encrypted. Class routing does not assert a complete source bootstrap,
logical document identity, editor validity or an operation acknowledgement.

Every managed delivery requires the explicit verified managed policy and a
nonempty, parsed original account identity. The original current Space ACL must
admit that account, or the independently authenticated transport peer must be a
currently configured responsible TREE replication peer. A role, TLS connection,
account membership, client version or subscription tag alone is insufficient.
The selected network configuration is the original coordinator-authenticated
configuration; it is not mislabeled as a separately signed JSON document.

The native owning tree captures the original ACL head and configuration identity.
Every response/batch and actual queued delivery rechecks them. Removal followed
by regrant does not revive a permit captured at the earlier ACL head. Closing or
deleting the original owning tree retires its outstanding permits. The check is
the admission point immediately before network handoff; locks are released for
I/O. Already admitted/in-flight bytes cannot be recalled. No instantaneous global
revocation or fresh-consensus claim is made for an offline/stale ACL replica.

## Covered original delivery seams

- Full-sync responses, including root-only probes and empty responses.
- Outgoing full-sync requests, which themselves carry the original root.
- Head-update broadcasts after original queue dequeue, preserving their native
  owner across copies, coalescing and peer-specific marshalling.
- Outgoing streams use the actual native `Peer.Context()` for identity/policy,
  while retaining the real DRPC stream's cancellation and deadlines. Caller
  context values cannot supply another peer's account.
- Managed-capable SDK subscriptions use the actual native Space ACL. Tags remain
  routing state, and stale subscriptions cannot bypass the final tree fence.
- Managed inline assets use these same signed tree/change surfaces. This does
  not add a new file broker or claim an ordinary encrypted file-service gate.

There is no new content store, account database, signature algorithm or ACL
format. The native tree/root/change codecs remain unchanged. Received raw tree
envelopes cannot be rebroadcast without a native owner. A legacy stream may keep
its original encrypted routing semantics but cannot receive managed data.

## Required next evidence

The exact new focused gates will cover genuine secure peer contexts and original
signed ACL grant/remove, denied foreign/legacy/unproven peers, configured-node
admission, per-batch and queued revocation, removal/regrant, source/v2 roots,
inline asset bytes, outgoing root refusal and original nonmanaged compatibility.
The upstream original node subscription/configuration patch remains a separate
explicit dependency. No services, public ports, real user accounts or production
migrations have been started by this source checkpoint.

## Native ownership checks during source review

The original `sync/commonspace/objecttreebuilder/treebuilder.go` obtains
`a.MustComponent(nodeconf.CName).(nodeconf.NodeConf)` and passes that same component
into both `BuildDeps.Configuration` constructors. The SDK's original
`internal/anysyncx/app.go` and original node's `cmd/any-sync-node.go` both register
`nodeconf.New()`, the live Service. They do not pass `Configuration()` or an
immutable `*nodeConf` snapshot into the native tree builder. The live Service
locks and delegates each `Configuration`, `NodeIds` and `NodeTypes` observation.

Only the original native tree and ACL factories construct outgoing
`objectmessages.Request` values in the pinned SDK/shared source. Both now declare
their original send boundary. Raw received `ByteRequest` and unknown owners are
refused before `Proto()` as well as before RPC handoff; a typed native lookup
request with no root remains available. ACL protocol requests retain their
original signed/encrypted-key payload and do not acquire document authority.

The pinned node's ordinary raw-sync `streamOpener` dispatches received Tree
messages to the original `Space.HandleMessage` / native tree. A changed native
tree creates a fresh owning HeadUpdate via `synctree` before `peermanager` sends
or broadcasts it. It does not forward a received ownerless Tree envelope.
The separate original `nodespace/pubsubrelay` uses the original encrypted pubsub
engine and its own message type, not `objectmessages.HeadUpdate`; its existing
ACL observer is unchanged. Native nonmanaged HeadUpdates retain their original
bytes and are checked by their original owning tree. Unknown raw Tree forwarding
is deliberately refused instead of guessing a class from caller metadata.

For outgoing streams, the native handler consumes authenticated peer metadata.
`streampool.streamCtx` adds the actual stream ID after the peer context is joined,
and the original logging wrapper then adds its fields. Those original routing
keys remain present; the DRPC stream still supplies cancellation/deadlines.
Caller-carried identity/policy values are intentionally not inherited.
