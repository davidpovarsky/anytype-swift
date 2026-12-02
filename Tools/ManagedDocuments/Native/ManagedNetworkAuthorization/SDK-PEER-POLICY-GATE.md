# Explicit managed policy through the original SDK peers

Status: SOURCE_ONLY_NOT_RUN.

## Why these two affected cohorts run again

Original transport retention and native raw-tree authorization changed after the prior
source 5807ad5d23e7c842bb4c92e58dbee44f4823f2d7. Public SDK policy selection
was added in d3bb629d98c49ab71e2fce01ff8162b6006a5b95; additive Any and
embedded propagation followed in 3bbfc6252bfbea125d2fea39409b27a23b984de5.

Each selected existing fixture now supplies only the exact public value
sdkconfig.ManagedReadPolicyV1 in its original per-owner SDK configuration.
Existing discovery, cryptographic identities, real SDK databases, mutations,
assertions and restart/conflict behavior are retained. No test or application
default is changed elsewhere.

The two actual root classes have distinct original builder paths:

- TestUnifiedSignedReceiptsAndLargeAssetsAcrossPeers creates
  itorah-managed-document-v1: signed historical receipt recovery on another
  peer, later edit preservation, receiver close/reopen, exact 4 MiB native asset
  readback and idempotent retry, unresolved absent operation.
- TestUnifiedManagedSourceStructuralOfflinePeers creates
  itorah-managed-source-document-v1: original signed source/seed/epoch,
  independent offline structural groups, complete frontier/projection convergence
  with an explicit whole-group conflict, opaque content and source identity
  preservation, original local-journal replay, no echo and cold receiver DB reopen.

Run only those two original selectors in any/internal/server with the original
four-module root workspace, pinned Linux Go 1.27.4, -race -mod=readonly -p=2
-count=1 -timeout=12m. Retain source/toolchain/dependency hashes, exact runner,
stdout, exit, per-method events and post-run unchanged-source checks.

## Scope and limits

Both peers share one original managed account with distinct actual device keys
and separate native databases. Only loopback discovery is injected. Existing
network-service endpoints remain unreachable and each cohort retains its
zero-network-peer assertion. Protected managed bytes traverse the actual
authenticated original SDK peer transport and current native authorization.

This does not establish a live coordinator/consensus deployment, remote ACL
grant or revocation propagation, an Apple generated ABI, Swift host selection,
three-application acceptance or a global remote ACK. Existing single-owner and
database reopen assertions are not OS-process termination tests.

The already qualified raw account/ACL, local NodeConf responsibility and 19
retained-transport methods are not selected again. Other previous unchanged
cohorts remain reused rather than repeated.
