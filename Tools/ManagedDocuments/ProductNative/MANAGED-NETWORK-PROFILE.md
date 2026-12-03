# Explicit managed network policy and original combined native profile

This is an additive source candidate. It connects the original Swift owner to
the native eight-input start API and prepares the original combined Heart/Any
producer. Source custody, native Linux evidence, Apple compilation, live network
acceptance and three-application acceptance are separate results.

## Public host contract

Select `PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-network-v1` when
compiling a host against the matching `Dependencies/ManagedNetworkMiddleware/Lib.xcframework`.
The linked case is `AnyEmbeddedBuild.pinkhaUnifiedManagedNetworkV1`. Only that
selection defines `PINKHA_MANAGED_NETWORK_RUNTIME`, exposes the new generated
symbol in the Swift bridge, and reports compiled managed-policy support.

The host must make its policy choice explicitly:

```swift
let session = try await AnyEmbeddedRuntime.shared.start(
    dataDirectory: originalDirectory,
    network: .custom(nodeconfYAML: approvedOriginalNodeConfiguration),
    build: .linked,
    managedReadPolicy: .accountACLv1
)
```

The original higher-level owner forwards the same typed choice:

```swift
try await existingApplication.start(
    network: .custom(nodeconfYAML: approvedOriginalNodeConfiguration),
    managedReadPolicy: .accountACLv1
)
```

`AnyEmbeddedManagedReadPolicy` has two exact values: `.disabled` maps to the
original empty native policy and `.accountACLv1` maps to
`pinkha-managed-read-acl-v1`. The existing `start(dataDirectory:network:build:)`
and `AnyNativeApplication.start(network:)` signatures are retained. They always
use the disabled, seven-input native entry. Existing calls and typed function
references do not acquire the new policy as a side effect of linking an artifact.

The original presentation and facade now have additive, required-policy
initializers as well. Their previous four-input Native and two-input facade
initializer signatures remain available and delegate to `.disabled`, including
when a caller retains an initializer function reference.

```swift
let presentation = AnyNativePresentationSession(
    application: existingApplication,
    network: .custom(nodeconfYAML: approvedOriginalNodeConfiguration),
    managedWorkspace: true,
    managedReadPolicy: .accountACLv1
)
let nativeView = AnyNativeRootView(session: presentation)
```

`AnyNativeRootView(application:network:managedWorkspace:managedIdentity:managedReadPolicy:)`
accepts the same explicit Native policy for hosts that own the root view directly.
The application facade forwards its own public data enum, without requiring a
consumer to name private Runtime-module metadata:

```swift
let presentation = PinkhaEmbeddedAnyPresentation(
    application: existingEmbeddedApplication,
    managedWorkspace: true,
    managedReadPolicy: .accountACLv1
)
```

`PinkhaEmbeddedManagedReadPolicy` maps exhaustively to the same two Native
values. The facade continues using its original launch configuration and private
application owner. The captured presentation policy is immutable. No policy is
inferred from `managedWorkspace`, account recovery, content consent, the selected
artifact or a saved document. These source additions do not opt in an existing
application or establish that its configured network is approved.

For the explicit policy, an unsupported build refuses with
`unsupportedManagedReadPolicy` before the shared-store lease or native start.
The full linked runtime version is also checked before acquiring the lease.
There is no symbol probing, exception recovery or fallback from the eight-input
entry to the original seven-input entry. The producer checks the actual
`MobileStartBoundWithManagedReadPolicy` export and typechecks its generated Swift
signature and result fields. A retained d527, 061 or 5807 artifact cannot satisfy
the new version and ABI contract.

`AnyEmbeddedSession.managedReadPolicy` reports the configuration captured by
that successful start. It is not evidence of a remote peer's negotiation,
membership, storage or acknowledgement. The native guard still requires its
original authenticated encrypted transport, exact policy negotiation, signed
account ACL or current responsible-node configuration, and fresh delivery
fences. Hosts select an approved original network configuration; this API does
not approve a server or migrate existing user data.

## Original owner and restart behavior

There is still one `AnyEmbeddedRuntime.shared`, one original native listener,
one generation and one shared-directory lease. An already active runtime rejects
another start with `alreadyRunning`; an already active application rejects it
with `busy`, including a contradictory disabled/V1 request. Changing policy
requires the existing operation cancellation/drain and awaited owner stop before
a new start. No owner or policy registry is introduced.

The application records the selected policy beside its existing `lastNetwork`
only after successful native startup. The existing protected-credential recovery
retry forwards that same choice when it restarts the original runtime. Failed
starts do not replace that saved successful configuration. Original stop,
emergency generation fencing, account ownership, credential vault and document
session drain remain unchanged.

Presentation resume enters the existing serialized application transition. It
reuses an installed owner with the same selected policy, without starting a
second engine. A contradictory policy produces the distinct
`AnyNativeApplicationError.managedReadPolicyMismatch`. Error reconciliation
observes the actual installed generation, network, emergency handle and account
metadata in one actor turn after that same policy check. A rejected observation
does not mark the model started, attach recovery/account state from the other
owner, or expose an old workspace. Existing workspace/lifetime handles remain
available for their original awaited drain. If a protected-credential failure
left no runtime, its pending backup remains recoverable only under the last
successful policy; the original vault error is retained.

Presentation suspension still cancels and awaits its own operation, join and
presentation lifetime before asking the application to stop. Its internal stop
checks an actually installed matching policy synchronously in the original
shutdown prelude, before retirement or generation changes. A mismatched owner,
or an in-flight start that has not installed a session, is not stopped. The
unrestricted public `AnyNativeApplication.stop()` signature and original
partial-start cancellation behavior remain available to the actual application
owner. The draining stop is not wrapped in a transition ticket that it would
have to drain itself. The original generation-bound emergency signal is borrowed
only from a matching observation.

The selected policy controls managed raw network admission. It does not change
the original encrypted document class, account recovery-phrase requirements,
content format, signed writes, ACL, TLS or OS protection. The HTTP control mode's
existing `managed` label is not this network-policy switch. Existing managed
content consent remains required independently of the policy.

## Exact source and producer

The producer input is public native commit
`2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb`, tree
`aa0aabccc24d121c776c9d595eb8ea88e4044826`.
Its source manifest and descriptor are generated by
`freeze_managed_network.py` over the retained 5807 full closure. The freezer uses
the unchanged original `freeze_managed_structural.py` archive/mode algorithm,
the original checked-delta parser, immutable Git bodies, exact NUL-delimited
path inventory, and all ten original workspace/module lock hashes. The full
original four-module graph contains 5,258 files under `sync`, `heart`, `any` and
the SDK nested in `any`; root workspace files are retained separately. Unicode
original fixture names remain present.

| Source artifact | SHA-256 |
| --- | --- |
| Complete source manifest | `919a2f7985889ec9262f74e00d960da7c01bcc248f6effcba24a11c1816f6143` |
| New profile | `8db4138f0affe702ddc50bb6ddf9f499ef1cfa2db8ec3fa348c53622c43006a2` |
| Scoped qualification | `3383a6bd4320ad4db9d21ec8611f04cae4245f7db8adcc5f219f08b6da740273` |
| Source overlay | `2f0165bb529a76959cf0199fe4feccdabda3752808975f26b693cf33ffaf7eac` |
| Freeze receipt | `d6d531fec89d4475efb2ae6ecf4eae906a2e334ab89dd2a731df94feba926609` |

The actual source freeze completed once with exit 0 in 6.997 seconds, using
controller `4dbe436329aa3fd8e1bdd4a006713bb92d0c2155`. Its complete closure is
5,388 files and 104,690,189 bytes, with 89 added/modified paths. The immutable
packet is at
`/mnt/development/projects/evidence/pro02-managed-network-profile-20261202/source-freeze-r1/packet/`.
That command only verified and packaged source and existing evidence.

The full source-manifest/profile/overlay/qualification hashes are recorded in
`managed-network-freeze-receipt.json` and the source-only profile. Prior 5807,
088, 061 and d527 sources, descriptors, artifacts and qualification records are
preserved. Their executions keep their own exact source pins. The new packet
retains fifteen original structural cohorts and five narrowly scoped network
cohorts: transport 19 methods, native raw ACL/queue 1 method, real local NodeConf
1 method, two affected original SDK peer methods, and bound native policy
lifecycle 1 method. Prior failed preparation and lifecycle fixture attempts are
retained. None becomes an execution at the new Apple artifact.

`materialize_managed_network.py` verifies the retained full 5807 bodies and modes
and the exact new delta before creating a fresh sibling source directory.
`build_managed_network_apple.py` and `build_managed_network_macos.py` are scoped
successors of the retained structural controllers. Their original Go invocation
wrappers use the same four native modules, checksum-enabled exact MVS, native
dependency archives and gomobile generator. Both engines still link through
the single original `Lib` product; the unified graph adds no `AnyLib` binary.
The existing six selector manifests route to this same product.

The controllers preserve Go 1.27.4, Xcode 27, the original iOS 18.4/macOS 14
native deployment floors, at most two Go jobs, the 2 GiB memory target, disk
admission, owned-process timeout handling and framework ABI/source checks. They
add the eight-input generated symbol to the original export and typecheck
requirements. New build roots use `notebook-managed-network-v1-...`. No producer
starts when the source package is imported or the profile is selected.

The original framework generator's selector integration remains separately
owned; this change does not edit its app/UI flow. The single Apple owner will
review the final descriptor and schedule any actual production once.

## Focused unrun gates

The two new Swift source selections are:

- `AnyEmbeddedManagedReadPolicyTests/testUnsupportedManagedPolicyRefusesBeforeSharedLeaseOrNativeStart`.
- `AnyEmbeddedManagedReadPolicyTests/testExplicitManagedPolicyNativeStartRestartAndLegacyDefault`, compiled only for the new artifact selection.

They are not executed by source preparation. The first requires a real linked
runtime package and checks refusal before the original App Group lease lookup.
The second uses the real native listener with an isolated synthetic network and
no wallet, proves original seven-input default-off plus explicit eight-input
start/restart, and retains a failed synthetic directory. It does not prove a
remote peer's ACL or receipt. The already accepted native Linux lifecycle
cohort separately verifies an actual secured peer policy after native
authentication; its receipt is reused, not rerun here.

The presentation/facade addition is source-only and has not been typechecked
or run on Apple. Its remaining focused acceptance must exercise the actual
original owner and all three old initializer function-reference shapes: matching-policy
resume reuses the same generation; a contradictory active disabled/V1 request
is refused; error reconciliation does not attach that owner's account/workspace;
and the rejected model's subsequent suspension leaves that owner, generation
and protected state intact. Include suspension while another presentation's
native start is still in flight and no session has been installed. Also retain
the genuine protected-credential retry case so last-successful-policy recovery
and pending backup behavior are observed with the same original runtime. These
are pending native lifecycle cases, not mirrored model-state tests or results
inferred from the existing Linux cohort.

Still required for this new Apple profile: the genuine combined library build
and generated ABI typecheck, the focused Swift runtime selections, appropriate
original application-owner restart acceptance, and platform-specific consumer
integration. Live administrative invite/grant/revocation across actual original
coordinator, consensus and Tree services remains a separate acceptance gate.
Neither `runtimeQualified` nor `keyboardActivated` is enabled by this profile.
No full UI, three-application, production migration or remote durable ACK claim
is made.

Reverting this additive source selection means choosing the retained selector
and its matching artifact. It never rewrites or downgrades a user's database.
