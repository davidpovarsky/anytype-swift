# Explicit managed read policy in the original SDK

Contract: `pinkha-managed-read-acl-v1`.

This additive SDK configuration starts from native source
`3a5f43baab4f7dd63b9898e29196b32cf298ce66`, which includes the original raw-read
fences and concrete encrypted-transport proof. This document specifies the
configuration boundary; it is not a live-network, revocation, Apple, or product
acceptance receipt.

## Public selection

```go
cfg := config.Config{
    Storage: config.Storage{DataDir: dataDir, Topology: config.StorageShared},
    Network: config.Network{
        NodeConfYAML:      nodeConf,
        ManagedReadPolicy: config.ManagedReadPolicyV1,
    },
}
sdk, err := anysyncsdk.Open(ctx, cfg, originalAccountProvider)
```

`config.ManagedReadPolicy` is a string type. The only accepted selections are:

| Value | Result |
| --- | --- |
| Empty, including the omitted zero value | No managed read-policy advertisement; the original default is retained. |
| `config.ManagedReadPolicyV1` (`pinkha-managed-read-acl-v1`) | Explicit per-SDK-instance opt-in to the matching original secure-service negotiation. |
| Any other value, including whitespace, case changes, or a future version | SDK component initialization returns an error. No fallback to another policy. |

The policy belongs to `config.Network`, not to the serialized nodeconf, a
global variable, an environment override, or an editable document property.
`configAdapter.Init` checks the exact selection against the compiled
`secureservice.ManagedReadPolicyV1`; it is the first registered original app
component. App component execution has not begun when this check rejects a
selection. The existing SDK pre-initialization order is unchanged: storage
and account-provider work can precede component initialization.

`GetSecureService` maps only the exact supported selection to
`AdvertiseManagedReadPolicy`. Its own comparison also stays false for invalid
or mismatched values if the getter is inspected before initialization.
`RequireClientAuth`, compatible protocol versions, and the existing default
configuration are not otherwise changed.

## Authority and deployment boundary

The opt-in is a claim that this deployment implements the managed raw-content
read fences. It is not remote code attestation, an ACL grant, a verified remote
commit, or permission to import existing user data.

The original transport publishes a peer claim only after account verification
and proof tied to the same concrete encrypted connection. A matching receiving
peer or original Tree node must use the coherent shared sync dependency with
both the read fences and transport-proof correction. A stock node role or
advertised peer ID is insufficient. Native current ACL and configuration
generation checks still authorize each actual managed delivery and retire
stale queued permits.

The switch does not change E2EE document classes or encryption, managed source
origin account hashing/signatures, account keys, Space membership, logical or
native document IDs, native storage, or content consent. Unsupported or
non-negotiating connections receive no managed-policy authority. The default
remains off for existing SDK callers.

## Native Any and Swift forwarding are separate

A direct caller of `anysyncsdk.Open` can select this field. At this source base,
the existing Any server still constructs `sdkconfig.Network` with only
`NodeConfYAML` in `any/internal/server/sdk.go`; its
`any/internal/config/config.go` Network type carries only nodeconf/path.
Consequently the server and embedded Apple runtime do not opt in merely by
including this SDK source.

A future explicit Any/embedded host configuration must validate and forward
the same versioned selection to that constructor. The Swift runtime's current
network configuration and native launch arguments also need an additive,
default-off propagation seam before a Swift host can select this policy.
Account `mode: managed` alone must never enable it: account-key custody and
plaintext network policy are distinct choices. This SDK change does not edit
the Any server, mobile ABI, Swift wrappers, runtime profile, or installed
products.

## Required acceptance

No setter-mirroring test or new test dispatch accompanies this declaration.
The next genuine SDK network gate must select this public field on the actual
SDK instances and observe the real secured peer connections and native read
fences. It must retain original same-account source identity, an actual
administrator-owned Space grant/removal, current ACL/configuration retirement,
foreign-account denial, reconnect, and native duplicate suppression. A getter
value, a mocked peer context, or the earlier same-account offline peer receipt
does not qualify those outcomes.
