# Original bound native policy lifecycle

Status: SOURCE_ONLY_NOT_COMPILED_NOT_RUN.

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

The mnemonic, account/device keys and control token are generated and retained
only in process memory. Test diagnostics never print request/reply bodies,
credentials or unclassified auth decoder errors. Failure closes the real
owners and retains their synthetic native database directory; success removes
it only after both phases have drained and all Go assertions
have passed. This does not export or introduce a production identity store.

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
