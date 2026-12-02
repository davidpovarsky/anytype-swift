# Original bound native policy lifecycle

Status: corrected fixture source only; successor NOT_RUN. Initial R1 failed before peer negotiation.

Source prerequisite: `3bbfc6252bfbea125d2fea39409b27a23b984de5`, the additive
original Any configuration, embedded options and mobile ABI forwarding over
SDK policy selection `d3bb629d98c49ab71e2fce01ff8162b6006a5b95`. This successor
adds one test source and this guide. It does not change any production file,
generated binding, native artifact, capability default or existing test.

## Selected acceptance

Only `TestBoundManagedReadPolicyLifecycle` in
`any/mobile/android/managed_read_policy_lifecycle_test.go` is new. The source
uses the original `gomobile` build tag and `mobile` package.

The one method performs these sequential phases:

1. Call the new eight-argument bound API with an unknown policy version and a
   non-exact V1 value. Require the original bad-options code, no returned
   listener/network identity, no native data directory, and successful rebind
   of the exact requested loopback HTTP address. Do not call Stop before the
   next valid start: its success must also prove that the original temporary
   owner reservation was released by the failure path.
2. Call the unchanged seven-argument `StartBoundWithResult`. Authorize the
   actual HTTP server with its original managed control token and a synthetic
   account held in memory. Before authentication, use the original tokened
   `PUT /v1/local-discovery` to enable the fixture's discovery Driver on this
   owner, independently of platform defaults. Verify the running
   account/network via health and obtain the actual device identity from
   `/v1/debug/p2p`.
3. Open a genuine companion SDK with the same account, a fresh distinct device
   key and explicit public V1 selection. Observe the original SDK pool's real
   peer connection, produced by the original transports and discovery flow.
   Require no managed policy claim on the legacy bound owner connection.
4. Await original Stop and companion SDK.Close; require connection retirement,
   no surviving managed claim, empty Address and successful exact-address
   rebind. Restart the original native owner on the same data directory using
   the explicit eight-argument V1 API. Repeat actual authentication and the
   genuine companion connection. Require exact V1 and a parsed original
   signed account identity matching that authenticated owner, then drain and
   rebind again.

This crosses `StartBound` -> original options/configuration -> managed HTTP
authentication -> `server.OpenSDK` -> original SDK configuration -> actual
secured peer context. A successful unauthorized health response alone would
not establish SDK propagation, so the test never treats it as that proof.

## Fixture and custody

The original SDK `e2e/local.yml` supplies valid native peer/network identifiers.
Its service ports are changed only to the existing offline fixture value
`127.0.0.1:1`. The original `p2p.Driver` announcement/browse seam supplies
loopback discovery; it supplies no account, credential, managed-policy context,
native response or authorization. Each running peer is a real original SDK
owner with its own database. No live coordinator, consensus or relay is used.

The fixture generates credential inputs in process memory and writes no
additional mnemonic, key or token file. Test diagnostics never print
request/reply bodies, credentials or unclassified auth decoder errors. This
is a fixture-input and log-redaction claim; it does not assert that the
original native runtime or device provider has no legitimate private identity
persistence. Failure closes the real owners and retains their synthetic native
database directory; success removes it only after both phases have drained
and all Go assertions have passed. No production identity store is replaced.

## Future dispatch and limits

The integration owner alone dispatches the test after source review. Use the
original four-module workspace and pinned Go 1.27.4, with all original SDK,
Any, heart and sync source present. The nodeconf fixture is required at its
tracked relative path; a sparse checkout containing only mobile files is
insufficient. Select only this new method in `any/mobile/android`, with
`-tags=mobile,gomobile -race -mod=readonly -p=2 -count=1 -timeout=6m`.
Preserve exact source/lock hashes, runner, raw output and exit before and after.

This is a Go execution of the original gomobile input surface and real native
lifecycle. The C export, generated Apple/Android symbols, Swift policy
selection and regenerated Apple artifacts need their own artifact gate.
The test proves no live ACL grant/revocation, remote code attestation, remote
content ACK, three-application integration, E2EE regression cohort or managed
content peer transfer. Those remain separately attributed acceptance cohorts.

## Retained R1 and narrow source correction

The initial execution at `0e6879f101e8900af8fc14dcf8f4c5bcf5780889`
failed on opening the genuine companion SDK, after the legacy bound owner had
started and passed its authenticated health, discovery and P2P observations.
No secured companion connection or policy result was reached. The original
runner result, log and synthetic database remain retained; this source change
neither deletes them nor reclassifies that attempt.

The fixture passed `ed25519.PrivateKey.Seed()` (32 bytes) as DeviceKey. The
original `anysyncx.loadAccountKeys` calls
`crypto.NewSigningEd25519PrivKeyFromBytes`, whose original private-key parser
requires the full 64-byte raw key (or its existing 96-byte redundant form).
The original `auth.GenerateDeviceKey` contract and accepted SDK peer fixture
also use the full raw key. The correction passes `private` directly, retaining
the original in-memory account returned by `auth.DeriveAccount`. No production
provider, parser, configuration or authorization logic changes.

R1 result SHA-256:
`af2f3c7d07d66602ddb09ef25429bbc77ea47cc80bfd6fb7c0127a95eb20c4a2`.
R1 log SHA-256:
`11547a254ee0ea37a19a3cbf207e483ee3e48ad0af639599b17abeb8eef58856`.
The integration owner alone may execute the same one selector on this
corrected source; there is no acceptance result for this successor yet.
