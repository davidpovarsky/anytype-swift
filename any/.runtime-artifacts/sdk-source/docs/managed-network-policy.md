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

## Native Any and mobile propagation

The additive native forwarding candidate follows SDK source `d3bb629d98c49ab71e2fce01ff8162b6006a5b95`.
Any's per-instance `config.Network.ManagedReadPolicy` forwards the exact string
to the SDK selection above. A single validator rejects every nonempty unknown
selection; it is used by `server.RunWith` before data-directory creation, by
`OpenSDK` before account SDK boot, and by `embedded.validateOptions` through
the original bad-options/owner-cleanup path. Embedded
`Options.ManagedReadPolicy` is copied without whitespace or case normalization.

The original nodeconf parser, account `mode`, key custody, account binding,
single engine owner, listener, native databases, and shutdown/drain remain the
same. Neither `mode: managed` nor the contents of `NodeconfYAML` imply this
selection. There is no new environment variable or global setter.

The bound-start entry points are additive:

| Surface | Existing API | New explicit API |
| --- | --- | --- |
| Original gomobile `package mobile` | `StartBoundWithResult`, seven strings | `StartBoundWithManagedReadPolicy`, the same seven strings followed by `managedReadPolicy` |
| Original iOS C archive | `AnyLibStartBoundWithMode`, seven C strings | `AnyLibStartBoundWithManagedReadPolicy`, the same seven C strings followed by `managedReadPolicy` |

Both new APIs return the existing bound-result type and call the original
`embedded.StartBound`. The old seven-argument APIs delegate with an empty
policy. The older unbound start APIs also retain their empty-policy default.
Argument order and existing result layouts are unchanged. Unknown embedded
selections produce the original `ErrBadOptions` / code 5; unsuccessful bound
starts expose neither an address nor another run's network identity.

The combined Heart/Any producer already binds the original
`any/mobile/android` package. Its Mobile-prefixed export is generated from
that package; no second engine or handwritten Heart forwarding owner is
introduced. Actual generated signatures/symbols must be verified from the
original binding generator and a new immutable native artifact. This source
change does not regenerate bindings or assert that an installed artifact has
the new API.

## Swift and artifact intake still required

The existing Swift `AnyEmbeddedNetwork`, `AnyEmbeddedRuntime.start`, and
`PinkhaAnyEmbeddedBridge` are unchanged. A Swift host still needs an explicit,
default-off versioned selection, the additive generated/native entry point,
and a matching exact runtime profile before it can use this policy. It must
fail as unsupported on older artifacts rather than silently invoke the
seven-argument default-off entry point after an explicit selection.

This native candidate is source-only. It does not change Swift wrappers,
runtime profiles, generated bindings, Apple producers, installed products,
or publication/activation flags.

## Required acceptance

No setter-mirroring test or new test dispatch accompanies this declaration.
The next genuine SDK network gate must select this public field on the actual
SDK instances and observe the real secured peer connections and native read
fences. It must retain original same-account source identity, an actual
administrator-owned Space grant/removal, current ACL/configuration retirement,
foreign-account denial, reconnect, and native duplicate suppression. A getter
value, a mocked peer context, or the earlier same-account offline peer receipt
does not qualify those outcomes.
