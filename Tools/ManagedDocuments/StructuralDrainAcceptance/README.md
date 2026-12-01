# Original structural Store drain and late-ACK acceptance

## Status and exact sources

**SOURCE_ONLY — NOT_COMPILED / NOT_RUN.** One new Swift test and one separately
selected real Go fixture producer are supplied. No Apple or native test process
was dispatched while authoring this packet.

- Host implementation base: `8b1f9e68c911bfefac38cafb729dee2066f33b43`. Its public borrowed
  scope and drain implementation are reused unchanged.
- The first unexecuted Host test candidate `a46ab089b5816ad7a177c34b98800beb23621b2b`
  is preserved. This successor strengthens the entry observation after review;
  it does not claim a result for that earlier candidate.
- Host test: `Modules/PinkhaAnyHost/Tests/PinkhaAnyHostTests/NativeStructuralDrainHTTPTests.swift`.
- Host test SHA-256: `5bf8ee7803afb0e6ffcf151d96be08f442e3704278f14a72a2221c4d90341668`.
- Native fixture parent: `088f1f67c064cd0218b6490150ad098628f802ce`, preserved as
  the qualified production source. The new fixture is not part of that frozen
  source or its qualification manifest.
- Separate test-only native commit: `3d8c57a0b38f0b0cf2589d0739e605acc6ae9011`.
- Native fixture: `any/internal/server/handlers_pinkha_structural_drain_bridge_test.go`.
- Native fixture SHA-256: `cf784e74390482cdc2082b4f44d841a9db63f1fc4f09ddc2a76ca93f44065533`.

Both new files use the existing selected acceptance boundaries. The Go file
requires `pinkha_structural_http_bridge`. The Swift file requires
`DEBUG && PINKHA_STRUCTURAL_HTTP_ACCEPTANCE && canImport(Darwin)`.

## What the one scenario observes

The producer reuses the original `structuralHTTPNativeFixture`: one disposable
SDK/Store, the real original bound router, the exact original local network and
its paragraph containing Hebrew, a surrogate-pair emoji and an opaque style
field. No fake native envelope, replacement engine or replacement journal is
used. Native signature, frontier and ACL admission remain in the original
handler and Store.

1. Swift first verifies that the public production constructor still refuses
   the actual unqualified runtime. It then uses only the existing owned
   loopback/nonce acceptance constructor and the original application session.
2. The original activation, epoch and keyboard capture/prepare paths run. One
   actual group commit is admitted and stored by the original native handler.
3. The fixture retains that original request and response, including status and
   headers, in a private no-overwrite `*.native-ack.json` artifact. It holds the
   actual response delivery; it does not alter the native commit or mint an ACK.
4. Swift starts `revokeAndDrain()` without a separate `revoke()` call. It
   boundedly observes `open()` refuse with `sessionClosed`; an earlier
   `unresolvedOperation` only means the original operation remains busy before
   retirement enters the actor. This public refusal proves the new method's
   own retirement mark. Swift then observes that neither drain nor the accepted
   operation has completed during a bounded interval. The producer separately
   confirms that its real response is still waiting and unreleased.
5. Only then does Swift release the response through the nonce-bound fixture
   control. The original status, headers and body are forwarded unchanged.
   Successful UI delivery is refused by the retired Store, while the original
   synchronous journal observation retains the entire bound JSON ACK.
6. After the original Store and journal references leave their lexical scope,
   Swift reopens the same protected journal files. It checks the exact original
   keyboard request, group input/CAS and single commit acknowledgement.
7. A replacement document Store borrows the **same still-active application
   owner** and the reopened original journal. Original read-only status/read
   reconciliation verifies the same operation and signed CID. The producer
   independently reads the native projection and proves exactly one group
   commit and one native provisional outcome.

The original owner lease surrounds the complete first editor lifetime. Store
retirement does not revoke that owner. Explicit final test cleanup closes the
application owner only after its continued validity has been observed.

## Evidence boundaries

This is a Store drain/lifetime/late-ACK and protected-journal test. It does not
execute `AnyManagedWorkspaceService.withStructuralDocument` against a qualified
managed runtime: the public production capability guard correctly refuses this
unqualified fixture. The managed wrapper has its separately recorded source
review and public-import compilation gate.

The fixture keeps `runtimeQualified=false` and `keyboardActivated=false`.
Native receipt presence is not a write lease, globally final conflict result,
remote replication ACK, or production activation. The independent projection
remains explicitly provisional. This is neither a full original editor UI test,
an OS-process restart test, an iCloud recovery test nor three-app acceptance.

## Sole runner prerequisites

`native_editor` owns dispatch and evidence closure. Reuse the existing admitted
Scaleway Mac toolchain, exact package dependency locks and compatible build
products. The Host package requires Swift 6 and supports macOS 14 or later for
this Darwin package-test route. Compile the exact selected test product with
the acceptance define **before** starting the five-minute Go fixture deadline.
Do not rerun `NativeStructuralKeyboardHTTPTests` or its four-commit lost-ACK
producer as part of this new selection.

The Go side must use its exact new fixture commit and original SDK dependency
closure. Its original disposable local-network prerequisite is mandatory:
`structuralHTTPNativeFixture` checks `stagingPath` byte-for-byte against
`internal/pinkha/migrationnative/testdata/local.yml`. Reuse the established
fixture service admission; a missing or different network fails instead of
skipping or weakening the check. Do not use `-tags mobile`: the existing owned
Swift acceptance constructor rejects a managed-authorization client.

Use fresh, distinct, absolute evidence paths for:

- `PINKHA_STRUCTURAL_DRAIN_HANDSHAKE`
- `PINKHA_STRUCTURAL_DRAIN_RESULT`

The producer creates the handshake exactly once. Swift reads those exact bytes;
both sides compare the random 32-hex nonce, protocol and whole handshake hash.
The endpoint must be the actual owned `http://127.0.0.1:<port>` route. When using
an established cross-host fixture controller, retain its exact-byte artifact
transfer and owned loopback forwarding; do not manufacture or rewrite a
handshake to disguise a different service.

The new selections are:

```text
# Native fixture; cwd is the exact ANY root (the any/ directory).
go test -count=1 -tags pinkha_structural_http_bridge ./internal/server \
  -run '^TestStructuralDrainRealSwiftHTTPBridge$' -timeout=6m

# Swift selection in the original PinkhaAnyHostTests product.
NativeStructuralDrainHTTPTests/testActualNativeLateACKRetainedWhileStoreDrains

# Existing package invocation shape, with the already-admitted package inputs.
swift test --package-path Modules/PinkhaAnyHost \
  -Xswiftc -DPINKHA_STRUCTURAL_HTTP_ACCEPTANCE \
  --filter NativeStructuralDrainHTTPTests/testActualNativeLateACKRetainedWhileStoreDrains
```

Use the runner's existing prebuilt-test invocation after compilation; the
commands above are source selection, not evidence of execution. Keep both
producer and Swift exit results, exact source/toolchain/selection, handshake,
Swift result, native ACK artifact and their hashes. Both independent sides must
pass before recording this cohort as accepted.

## Failure retention and bounded controls

The response barrier waits at most 45 seconds; the producer waits at most five
minutes for the final Swift result. Test controls are confined to the selected
loopback fixture, exact nonce path/header and body-free status/release requests.
They never reach production routing or confer native authority. Cleanup can
release only this held response, then joins the test's own operation tasks.

The native ACK artifact is retained even if Swift later fails. Swift writes a
nonsecret phase and protected synthetic journal path on failure and leaves that
journal in place. Successful completion removes only its own temporary journal
after recording the result. Output artifacts use complete no-overwrite
publication; the sole runner archives them before any owned cleanup.
