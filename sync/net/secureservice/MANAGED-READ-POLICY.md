# Managed read policy handshake, version 1

This is an additive extension of the original any-sync TLS and SignedPeerIds
handshake. It creates no document storage, transport, account identity, or ACL
system. The encrypted Anytype protocol retains its original peer signatures,
TLS and strict node/Iroh account-check paths.

## Wire and compatibility

PayloadSignedPeerIds has optional protobuf field 3, managedReadPolicy. Version 1
uses the exact UTF-8 string `pinkha-managed-read-acl-v1`.
The original account signature remains Sign(localPeerId + remotePeerId), and is
checked against the actual TLS-bound peer identifiers. The optional field is
authenticated by that connection, not added to the signed byte string. It is an
authenticated peer capability claim, not remote code attestation.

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

CtxManagedReadPolicy exposes the claim from the successful secure connection.
Its setter is private. The value is bound to a nonempty verified account identity
and TLS peer ID, and becomes unavailable if either context identity is changed.
The caller must retain the real peer connection context; a request context that
contains only a peer ID is insufficient.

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
