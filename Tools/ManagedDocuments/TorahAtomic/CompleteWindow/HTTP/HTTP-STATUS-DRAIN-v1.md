# Original complete-window HTTP status and document-owner drain

Status: **SOURCE_ONLY / NOT_COMPILED / NOT_RUN**. No native, Swift, Apple,
SDK, network-service, signing, or UI execution was performed for this source.
Formatting the new Go file and checking the Git diff are source checks only.

## Immutable inputs and scope

- Swift base: `5e1067b06e7ad5f9e274bca7af7aea8f0e73ee63`, retaining the original
  `198c48cfd7f24ac8f07e1109f373f10bad332513` complete-window implementation.
- Native bridge: `e308d96234e0eee096991a9164c721f9086f79c3`, an isolated child
  of `62fa5d049651abdecadb3f90c897eb19ddb97732`.
- Native change: exactly one new file,
  `any/internal/server/structural_complete_window_swift_bridge_test.go`.
  SHA256 `08143dc7f9e423e9a72b9b0c4948e0fdbcc6422327bf5bcc6589029d77a42458`.
- Swift changes: the narrow guarded Store admission, two new Host test/support
  files, this guide, and the adjacent source-input manifest. Packages, lockfiles,
  runtime selection, original sender/journal/worker, and existing tests are not
  edited. The separate Foundation DATA controller does not select this test.

The paired selections are exactly:

| Owner | Selection |
| --- | --- |
| Original Go server test | `TestStructuralCompleteStatusRealSwiftHTTPBridge` |
| Original Swift Host XCTest | `NativeStructuralCompleteHTTPTests/testActualCompleteStatusAndOwnerDrainRetainFirstACK` |

The Go test uses the original account bootstrap, managed-source commit,
activation, epoch, quote capture/prepare/commit and complete keyboard
capture/prepare/commit routes. These run under the original control token,
account/network/run binding, native writer checks, signing and native stores.
The accepted operation therefore originates in a real runtime; the 18-role DATA
corpus is not an input to this test. The first ACK described here is the first
status ACK retained by this Swift journal. Go has already received the original
commit receipt while constructing the operation.

## Guarded status-only owner

`connectForOwnedCompleteStatusAcceptance` exists only under
`DEBUG && PINKHA_STRUCTURAL_COMPLETE_HTTP_ACCEPTANCE`. It validates the actual
managed authorization, literal loopback endpoint, account/network/run,
workspace/journal scope, bound managed-document classification, and exact
native service contracts. All original/quote/complete qualification and
activation flags must still be false. The ordinary public `connect` remains
unqualified, and the selected test requires its refusal.

Only the special instance's `completeKeyboardStatus` and
`readTorahQuoteInsertions` can enter an operation. Every other operation using
the original `begin` refuses before native work or journal reservation. The test
explicitly checks prepare, commit and activation refusal. Read-only retained
journal inspection and the original revoke/drain functions remain available.
Default and release instances retain their original behavior. No complete
mutation bypass, capability rewrite, lease grant, replacement journal or
replacement HTTP sender is introduced.

## Actual ordering that the test requires

1. The Go owner creates and commits a real complete-window body edit. Its
   private handoff contains only the actual request and whole native proposal;
   it contains no native receipt or outcome.
2. Swift reserves that exact request and binds the entire proposal in the
   original protected journal under `complete-window`. It never calls
   `journal.observe` itself. The entry is captured, with zero observations.
3. Swift calls the public complete status operation. The new Go test writer
   holds the exact original native status body before `ResponseWriter.Write`.
   It verifies the native receipt and actual bound response headers first.
   Control can report the body hash/size but cannot disclose the response body
   before delivery. The journal must still have no ACK.
4. Swift starts the original `revokeAndDrain` on this document Store. An allowed
   public read must change from busy refusal to `sessionClosed`, proving that
   revoke/drain itself entered retirement. There is no preliminary `revoke` or
   injected retirement flag. Neither the status task nor drain may finish.
5. Control releases the original status bytes unchanged. The next real health
   response used by `AnyApplicationSession.perform` is held by the same owned
   writer. The original sender has by then synchronously retained the status
   envelope. The test reads the journal while that actual post-response lease
   check is suspended and requires one exact ACK, with the operation and drain
   still pending. Control's delivered body is only a comparison witness; it is
   never inserted into the journal.
6. Control releases the original health bytes unchanged. The original session
   validates the same native run. The retired Store must then throw
   `sessionClosed`, its drain must join the admitted operation, and the genuine
   first status ACK/request/proposal must remain retained.
7. The first helper returns without any Store, journal or Task reference. A
   second helper cold-opens the same protected journal and its real file lock,
   under the same still-active original application owner. It performs only
   complete status followed by the separate original current read. It requires
   the same native change, a verified provisional current outcome, the edited
   quote body and unchanged historical effect, then drains the child Store.
8. The Go side checks the returned native request/proposal/ACK and current
   closure against the actual original runtime. It requires exactly two status
   requests and zero other non-control mutation POSTs after handoff. Every
   non-control POST is counted, even one sent to a wrong scope. The final current
   read comparison excludes only the original two local replay counters.

This is a real HTTP and Darwin protected-journal acceptance path. It is not an
embedded `Lib.xcframework`, UIKit editor, separate OS-process account recovery,
three-app, or production activation acceptance. The borrowed application owner
remains alive across document retirement and journal reopen; it is revoked and
drained only in the test's final cleanup. The original native owner is also
unchanged across the handoff and recovery.

## Original source witnesses

Exact body hashes are recorded in `http-status-drain-source-inputs.json`.

| Original method | Role in this test |
| --- | --- |
| `AnyHTTPClient.requestStructuralJSON` | Actual bound response returns before a later lifetime await. |
| `AnyStructuralDocumentStore.send` | Synchronous original `journal.observe`, then original session delivery fence. |
| `AnyApplicationSession.perform` / `validateCurrentRun` | Real pre/post lease checks use the actual health endpoint; no injected `verifyRun`. |
| `AnyStructuralDocumentStore.revokeAndDrain` / `finishOperation` | Public retirement and actual admitted-operation join. |
| `AnyStructuralIntentJournal.openForTesting` | Original Darwin protected file, durability and flock implementation. |
| `completeKeyboardStatus` / `completeGroupObservation` | Original status sender, receipt reconciliation, current read and local terminal state. |
| `completeHTTPStructural` / `completeHTTPRead` | Original native HTTP handlers and complete current-read decoder. |
| `newUnauthorizedDeps` / original teardown | One owned synthetic SDK/server, preserving the root-owned shared fleet. |

## Required execution inputs, all still pending

The execution owner must admit and freeze both compiles before starting the
bounded native bridge. This source packet does not allocate a Mac or start a
service, transfer, SSH forward, helper, compiler or test.

### Go side

Use the already reviewed seven-module workspace/source and selected dependency
graph with this exact isolated native successor. Preserve all original module
and workspace locks, source inventories and service tuples. The five original
`PINKHA_MANAGED_ACL_*` inputs remain required by `managedLiveACLPreflight`,
including its strict public deployment receipt and private original client
configuration. The deployment, actual Tree policy, six process identities and
private configuration hashes require fresh root-owned readback before a run.
All SDK listeners/discovery remain disabled as in the existing Tree-only gate.

The exact additional source tags are:

```
mobile,pinkha_managed_live_acl_acceptance,pinkha_torah_quote_http_acceptance,pinkha_structural_complete_http_acceptance,pinkha_structural_complete_swift_bridge
```

The future finite compile is the original `go test -c -race -p 2 -mod=readonly`
for `./internal/server` from the original `any` module with those tags, the
original Go 1.27.4 binary, `GOPROXY=off`, `GOMAXPROCS=2`, `GOMEMLIMIT=2GiB`,
and the reviewed exact graph. The future binary selection is only
`^TestStructuralCompleteStatusRealSwiftHTTPBridge$`, with no old HTTP/ACL
cohort rerun. No compile/run command has been executed for this source.

### Swift side

Use the original `Modules/PinkhaAnyHost` package and its exact Engine,
Integration, Kit and locked dependencies on a genuine Darwin host. Both Host
and its test target must be compiled in Debug with
`PINKHA_STRUCTURAL_COMPLETE_HTTP_ACCEPTANCE`. A precompiled exact test executable
and its source/dependency/callee witnesses must exist before the Go fixture's
six-minute window starts. Resolve/cache admission is separate and must preserve
the existing owner lock and the actual dependency pins. This HTTP test needs no
new embedded native artifact or simulator; those acceptance gates remain
separate. It requires the original Darwin journal implementation, so a Linux
Swift substitute is not acceptable.

### Private paired handoff

Both sides require the following explicit variables. Paths are private and
host-local; path values may differ across hosts, but the exchanged file bytes
must remain exact.

| Variable | Meaning |
| --- | --- |
| `PINKHA_STRUCTURAL_COMPLETE_SWIFT_HANDSHAKE` | Fresh Go output / exact Swift input; canonical owned private parent. |
| `PINKHA_STRUCTURAL_COMPLETE_SWIFT_HANDSHAKE_SHA256` | Swift requires the actual admitted handshake SHA after its exclusive publication. |
| `PINKHA_STRUCTURAL_COMPLETE_SWIFT_NATIVE_SOURCE` | Exact compiled native successor pin. |
| `PINKHA_STRUCTURAL_COMPLETE_SWIFT_GATE_INPUT_SHA256` | Actual root-reviewed paired gate input hash, never a placeholder. |
| `PINKHA_STRUCTURAL_COMPLETE_SWIFT_RESULT` | Fresh Swift output / exact Go input, copied only after exclusive completed publication. |
| `PINKHA_STRUCTURAL_COMPLETE_SWIFT_EVIDENCE_DIR` | Owned mode 0700 synthetic native state or Swift journal parent. |

No controller is implemented or qualified by this source packet. Since the
native source is Linux-only and the protected Swift journal is Darwin-only,
future execution needs an explicitly reviewed existing pinned SSH route with
an owned forward of the **same literal 127.0.0.1 port** on the Swift host. Keep
the original handshake bytes/URL/nonce/token unchanged. A port conflict,
unavailable route, or failed custody check refuses that attempt; do not rewrite
the endpoint or fabricate a handshake. Only the two private handshake/result
files cross this approved development route, using private directories and
original account ownership. No credentials are printed or added to Git/public
evidence.

The new fixture owns its response barriers, HTTP server and synthetic original
SDK only. It never starts, stops or reconfigures a shared Tree, coordinator,
consensus or Mongo process. A response is held for at most 45 seconds; Swift
control waits are monotonic and bounded, and its retirement observation has a
five-second bound. The eventual execution controller must retain the original
finite process-group identity/deadline/drain rules and pre/post source/lock,
binary, fleet and private-input checks. It must not replay either selector
automatically.

## Privacy, evidence and qualification

Handshake, control token, scope/run details, complete Swift result, raw logs,
journal and native database are private. The handshake includes no mnemonic,
private account key, native ACK or response. The private result includes the
whole real request/proposal/ACK/current DTO so the original Go decoder can
compare them; it must not be copied wholesale into a public source packet.
Original failures and owned private state remain retained. Failure cleanup
releases only these owned response barriers, joins owned Swift work and drains
the original application owner. The Go test's existing teardown closes only
its synthetic owner and server.

Only allowlisted phase/outcome booleans, operation/change IDs and hashes may be
published after independent inspection. A PASS requires both real paired
selectors, exact source/binary/input identities, unchanged original service and
private-input custody, and the actual ACK/drain/reopen assertions. A manifest,
source review, compiled binary, control flag or DATA corpus alone establishes
none of that. All runtime/activation/UI claims remain false in this packet.
