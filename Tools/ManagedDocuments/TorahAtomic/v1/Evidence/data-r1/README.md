# Torah quote DATA gate R1

This packet records the single actual gate on source
`1e82060cc5b69ddc04d714799ec23d4beda95b9b` (DATA base `e02da733fab7757b9800f2884cf003ada174e049`,
native baseline `2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb`).

**PASS:** exactly four new compound DATA methods and two directly affected
original Object controls, under Go 1.27.4 with `-race -mod=readonly -p=2 -count=1`.
No methods failed or skipped. The actual command, environment, selectors and
source hashes are in `input.json`; the earlier reviewed `gate-plan.json`
is preserved unchanged. Root explicitly added `-race` to the first invocation.

The four new methods exercise closed original source-carrier/direction DATA,
owned canonical decoding, whole-operation duplicate/collision closure, one
original projection batch, original permanent/conflict behavior and refusal
by the unchanged v2 entrypoint. Two affected original methods cover lifecycle
capture/retirement/inverse and the original signed first prepared envelope,
replay, cold restore and exact retry. These existing controls are not new
quote native-write acceptance.

The actual Go process was PID 1952216 (start ticks 13375500); runner PID 1952203.
Sentinel job `job_d14f31a6cc52` completed successfully. The durable runner
measured 37.288396 seconds, ending at 2026-12-02T06:51:44.542129Z.
Package reports: structural 1.179s; object 2.268s.

Before and after the gate, all 5,268 required tracked source/descriptor files
(93,785,202 bytes), exact Git blob identities and executable modes matched.
All ten module/workspace lock inputs remained identical and HEAD stayed clean.
The original root four-module workspace and Ubuntu caches were used, with
`GOPROXY=off`. No source, dependency version, lock or capability flag was
modified by the gate.

`source-closure.json.gz` is a deterministic gzip carrier of the exact original
uncompressed source manifest; its uncompressed SHA256 is
`ce225c6780878d8bfc7959f608c9241f9ae69039389e4b1dda7b4d28791f8c82`.
The immutable preflight plan/input descriptions retain their state at capture;
`result.json` and this packet are the subsequent actual outcome. Initial
sparse inputs were expanded from the same Git commit before dispatch; a
read-only repository-instruction inventory stopped before that materialization
until the three existing Heart instruction files were read. No compiler or
test had run during that preflight.

## Exact selected methods

- `TestTorahQuoteCanonicalCarrierAndPreparedPositionData`
- `TestTorahQuoteOperationClosureDeduplicatesAndConflictsAtomically`
- `TestTorahQuoteMixedWindowOneBatchAndLegacyRefusal`
- `TestTorahQuoteWholeConflictPermanentAndUnsupportedInverse`
- `TestStructuralEditorLifecycleCaptureRetireAndExactInverse`
- `TestStructuralEditorGroupPreparedFirstEnvelopeMatchesActualReplay`

## Scope still awaiting integration

This result does not qualify a native quote prepared writer, quote signed
append/receipt, current-reader association listing, native semantic
birth/style/selection join, HTTP/Swift consumers, peer replication, runtime
activation or Apple products. Existing runtime/activation flags remain false.
No unrelated prior native/network/renderer cohort was rerun.
