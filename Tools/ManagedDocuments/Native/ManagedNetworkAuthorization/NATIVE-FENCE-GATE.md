# Native managed raw-delivery fence gate

Status: **SOURCE_ONLY_NOT_COMPILED**. The sole new selector is
`TestManagedTreeNativeTransportACLDeliveryFences` in the original shared
`sync/commonspace/sync/objectsync` package. No managed policy is enabled in the
SDK or original node configuration by this source.

## Original components and authority

The fixture creates a synthetic Space with `StoragePayloadForSpaceCreate`,
validates its original signed payload, opens original `spacestorage` on anystore,
and builds the ACL with `BuildAclListWithIdentity` and
`recordverifier.NewValidateFull`. Grants and removals are signed by the actual
synthetic owner through the original ACL builder; removal rotates the original
metadata and read keys. No permission map or identity context is manufactured.

Native document and source root classes are created by the original root
builders and admitted through `BuildObjectTree` and `BuildSyncTreeOrGetRemote`.
These root-class fixtures exercise restrictive raw routing. Their synthetic
root payload does not claim the SDK's complete document/source bootstrap
contract. Existing complete native bootstrap/asset proofs remain separate.

Every fixture peer uses a real account and device key, the original secure
service's `StreamSecureService`, and the **returned** connection. Bilateral
explicit policy retains original libp2p TLS for payload. Original yamux, Peer,
DRPC server and stream pool carry the messages. The node-configuration fixture
returns no node roles; it is not used to grant account membership. No listener,
coordinator, consensus node, file broker or publicly reachable port is started.

## Exact new assertions

The same test cohort covers both existing managed root classes. A foreign
authenticated peer receives no root or body; a root-only probe also refuses
before membership. A genuine signed grant allows exact original root and
signed inline binary bodies to cross multiple native response batches. A
signed removal after the first actual send rejects the next batch and later
requests. Already admitted bytes are not claimed to be recallable.

The original outgoing full-sync sender is exercised with an actual acquired
Peer and a conflicting valid caller context. The foreign endpoint sees no
request, while an allowed peer receives the exact native root. Received opaque
requests and unknown owners are rejected before marshalling or network send.

A test-only barrier holds one original encrypted HeadUpdate at the actual
DRPC send boundary. An already-queued managed update is then subjected to signed
remove/re-add and is refused at dequeue. A later original encrypted marker is
received, proving queue advancement. A freshly captured managed update succeeds;
retiring its original SyncTree then prevents queued reuse. Received/unknown-owner
Tree envelopes do not bypass the same queue guard.

Policy-disabled original encrypted traffic retains its exact signed ciphertext
bytes. Genuine signed and derived legacy roots with absent Space metadata retain
the original validator's admission. Malformed CID, inconsistent managed Space,
unknown reserved managed class, and managed roots without the native owner fail
closed.

## Evidence boundary

This is a local original native transport/ACL/queue acceptance gate, not a live
coordinator/consensus revocation-propagation gate, full two-SDK source-bootstrap
gate, three-application acceptance, or proof of current global ACL state.
The inline random binary records exercise exact raw byte preservation in the
same native DAG path; the original managed-asset metadata/API codec acceptance
is reused separately and is not relabeled as newly executed here.

Transport prerequisite: original corrected source
`297b926fd94e38c9c23d6c139157387aa5397682`, separately qualified by its owner.
Those 19 unchanged transport methods must not be replayed by this gate. Use the
original tracked workspace and locked Go toolchain, exact source/dependency
manifest, one selected method, and retain every preparation or runtime failure.
