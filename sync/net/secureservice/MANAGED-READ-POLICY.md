# Managed read policy handshake, version 1

This is an additive extension of the original any-sync TLS and SignedPeerIds
handshake. It creates no document storage, transport, account identity, or ACL
system. The encrypted Anytype protocol retains its original peer signatures,
TLS and strict node/Iroh account-check paths.

## Wire and compatibility

PayloadSignedPeerIds has optional protobuf field 3, managedReadPolicy. Version 1
uses the exact UTF-8 string `pinkha-managed-read-acl-v1`.
The original account signature remains Sign(localPeerId + remotePeerId). A
generic handshake can be called with supplied peer identifiers, so the
signature result alone is insufficient. The managed getter requires the
concrete encrypted connection proof described below. The optional field is
protected by that connection, not added to the signed byte string. It is a
peer capability claim, not remote code attestation.

Ordinary client/LAN connections now send SignedPeerIds and verify any received
SignedPeerIds with the original verifier. An old SkipVerify peer remains
compatible for the original encrypted protocol but yields no account principal
and no managed-read policy. An invalid signature, malformed signed payload or
unknown credential type never falls back to SkipVerify. Strict account-check
paths still reject SkipVerify.

The original protocol-version compatibility window and bad-version exclusion
are unchanged. Unknown optional protobuf fields remain backward compatible.

## Explicit host opt-in

Config.AdvertiseManagedReadPolicy defaults to false. A host may set it to true
only when it installs all managed raw-content read fences, including outgoing
root requests, probes/responses, every full-sync batch, queued/broadcast head
updates, subscriptions and revocation. A build containing only this handshake
change must not advertise the policy.

CtxManagedReadPolicy exposes the claim from a successful, retained encrypted
connection. It has no public setter. A private one-use permit binds the account
negotiation to the exact handshake stream and to the connection-derived peer
ID. The resulting claim holds an owned copy of the verified account identity,
the peer ID, and the underlying encrypted connection's lifetime. A wrong
stream, wrong peer, reused permit, changed context principal, or closed
connection cannot retain the claim. Closing a short-lived QUIC/Iroh handshake
stream or canceling its timeout does not close the parent connection proof.

The caller must retain the real peer connection context; a request context that
contains only a peer ID or a replayed signed credential is insufficient.

## Concrete original transport joins

| Original path | Managed proof and payload behavior |
| --- | --- |
| yamux over TCP | Optional StreamSecureService.SecureInboundTransport / SecureOutboundTransport runs the original libp2p TLS handshake and SignedPeerIds on that same TLS connection. Both sides must explicitly advertise the exact V1 policy. The caller then uses the returned TLS connection for every yamux payload byte. The original yamux adapter uses that returned connection. |
| Legacy or one-sided yamux opt-in | The selected payload connection remains the original raw stream used by the existing encrypted document protocol. Neither side obtains a managed claim. An old SkipVerify side remains compatible. This path cannot carry managed plaintext. |
| QUIC | The managedquic adapter accepts the actual original *quic.Conn, waits for its handshake, verifies its actual TLS certificate with the original libp2p identity verifier, and opens/accepts the handshake stream itself on that connection. No supplied peer ID, public key, unrelated stream or detached TLS state can mint the proof. |
| Iroh | The optional managediroh adapter accepts the actual original *iroh.Conn, waits for the RFC 7250 handshake, derives the original peer ID from the authenticated RemoteID, and owns that connection's handshake stream. Original expected-peer and strict account checks remain in effect. The core secureservice package does not import Iroh. |
| Generic HandshakeInbound / HandshakeOutbound | These retain original credential compatibility but neither advertise nor expose a managed policy without the internal concrete transport permit. Consistent claimed IDs plus a captured valid SignedPeerIds payload do not establish transport authority. |
| Old context-only SecureInbound / SecureOutbound | These remain compatible but cannot return a retained TLS payload stream, so they neither advertise nor expose a managed policy. Callers needing managed content must use StreamSecureService and its returned connection. |
| Native or browser WebTransport generic handshake | No managed claim. URL/expected peer IDs and the existing InsecureSkipVerify/browser channel are not promoted to original device-key proof. This change does not relax or replace that transport's configuration. |

The private permit package sits below Go's secureservice/internal boundary.
Only the secure-service implementation and its concrete optional adapters can
construct it. There is no exported arbitrary proof boolean, context setter,
global peer-ID cache, or acceptance of a caller-provided TLS state. Unknown
policy strings never count as V1 support; yamux retains TLS only for bilateral
exact V1 selection.

The original QUIC certificate verifier consumes a critical-extension marker.
The adapter parses owned copies of the actual connection certificates before
calling that verifier, avoiding mutation of the shared TLS state.

## Required consumer behavior

Managed recipients, including replication nodes, need an exact supported policy
claim plus current authorization derived from the original signed Space ACL or
authenticated network node configuration. The claim does not itself grant read
access. Account identity must be nonempty even when peer.CtxIdentity returns a
nil error. Unknown or absent policy claims cannot receive managed plaintext.

The raw-content fence derives managed classification from the actual stored root,
not a request flag. It covers both itorah-managed-document-v1 and
itorah-managed-source-document-v1 and their inline managed assets. It must check
before every original raw delivery and again at queue dispatch against current
authorization. Unqualified stock nodes cannot receive managed roots or bodies.

This source slice alone is not a live network acceptance result. No user content
is migrated, and no default encrypted route is reclassified as managed.

## Qualification boundary

This successor is source-only until the separately owned test run records an
exact input and terminal result. The earlier 109955 test attempt stopped during
workspace/dependency setup; it was not a passing test cohort.

New/affected source fixtures cover actual original libp2p TLS LAN accounts,
bilateral retained payload encryption and legacy raw framing, generic claimed-ID
credential replay refusal, strict account paths, actual original QUIC/Iroh/yamux
connection lifetimes, and private one-use binding. The private permit tests are
DATA mechanism tests; they are not labeled account authentication. Original
wire-serializer and malformed credential controls remain distinct. No fixture
here establishes current Space ACL authorization, coordinated revocation,
application integration, or deployment readiness. Those gates belong to the
native raw-delivery fence and later integration owners.
