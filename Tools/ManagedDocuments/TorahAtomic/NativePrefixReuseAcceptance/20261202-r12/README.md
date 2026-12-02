# Native prefix reuse: exact R12 source and component proof

This checkpoint publishes native source `1fd6ae61ef4314527444ce56d7e9ac8ad6cd9651` and the independently reviewed R12 result. The root qualification is `QUALIFIED_AFFECTED_NATIVE_METHODS_ONLY`: **12 whole methods, two explicitly selected children, and 17 required nested cases passed**. This evidence-only child changes three documentation/evidence files; its direct parent is the executed source. Packaging uses a new isolated Git worktree and invokes no test, compiler, service, dependency resolver or native runtime.

## Source and authority

| Item | Exact identity |
| --- | --- |
| Executed source | `1fd6ae61ef4314527444ce56d7e9ac8ad6cd9651` |
| Executed tree | `e752062ff0da53c7d0c007792b438d7a18a43acf` |
| SDK subtree | `7ab2a2d1573ec2656b0ac81c7fe69376db9e5ed3` |
| Already-public patch base | `566fbe9601aacd5929614e62e474d3fc1dce06ed` |
| Base DATA proof | `1c99b3b57ba4e6c97f1fb677395045f0ecff9e9f` |
| Source patch | 137,753 bytes; SHA-256 `108300839e415c6bd594b00a8205ad61e3c5e4d30fa6c118fb5e8bc5d8760c1e` |
| Original input | 64,380 bytes; SHA-256 `41018e9b88c89547e7e95767d0bae787921f810890581f8c54c5884dc3063924` |
| Original runner | 25,259 bytes; SHA-256 `9d52fc98cd93a3d8ad4bd3abb587feca145062c708181e50d04bfbb1d04b8c00` |
| Original actual result | 23,510 bytes; SHA-256 `6d3271e2527bfe91dd02cea1ad6fc09d5cb112e646ad0cb483edc910871d4c12` |
| Independent root qualification | 14,778 bytes; SHA-256 `c0271ae48b137eaa83762e493115bde81e1e06096a9deb9689972037c04d2f3d` |

The ZIP retains the exact original result, whose state remains `PASS_REQUIRES_ROOT_REVIEW`, and the separate completed root qualification. It also carries the original source closure: **5,332 files / 94,372,107 bytes / ten original module/workspace locks**, unchanged before and after all three phases. Its full Git body/mode inventory is metadata, not a compiled artifact. Original checkout permission differences remain recorded in that closure; this packet does not modify source permissions or pretend POSIX modes and Git executable bits are the same concept.

`source/lineage.json` preserves every commit from public base 566f through the signed-DAG fixture, original-codec S2 fixture correction, invocation-local replay proof reuse, and the final two-entry prefix memo. `source/native-source.patch` is the exact binary-capable Git diff across that lineage. The published Git history also contains the actual source and original tests, so the patch is supplementary and must not be applied a second time to source 1fd.

## What changed

The replay correction keeps proof state private to one actual native replay invocation and preserves fresh authority/context checks around each original commit. It does not change native watermarks or let a historical nil signer act as a current writer. The final prefix correction reuses at most **two successful pure fold-and-digest results** for an exact causal parent prefix within that invocation. Evidence traversal, candidate semantics, original input charging, cancellation, current authority and final complete fold remain authoritative. A losing signed variant still has to pass its own semantic checks; exact-prefix reuse is not a global peer, document or identity cache.

The source guides and manifests in the ZIP are exact Git bodies from their original source commits. Earlier SOURCE_ONLY or NOT_RUN statements in those bodies remain chronological facts; this later R12 receipt supplies only the finite qualification described here. It does not rewrite their historical state.

## Actual execution and finite coverage

Root dispatched one original R12 job, `job_a254dbfdd387`, on 2026-12-02. The wrapper exited zero in 239.79 seconds; the actual retained runner measured 224.817236 seconds. The original Linux Go 1.27.4 command used `-race -mod=readonly -p=2 -count=1`, a Go timeout of eight minutes per phase, a 600-second phase wrapper and 2,100-second overall bound. The aggregate fixture's **original 240-second context remained unchanged**.

| Phase | Qualified scope | Actual phase wall time |
| --- | --- | ---: |
| Aggregate budget | One named child only | 173.401220 s |
| Directly affected controls | Twelve whole methods and fifteen required children | 42.114052 s |
| Protected replay cursor | One named child only | 8.217376 s |

The raw Go output includes the two partial parents' normal PASS markers. Those markers do **not** qualify either complete parent or any unselected sibling. All exact selected markers passed, with no failure, skip, race report, automatic retry or timeout. Original PID/start-tick, exit and owned-group receipts are retained; all three groups were reaped and drained without signals and with no remaining members. These are retained execution observations, not fresh process inspections during publication.

### Twelve whole methods

- `TestNativeReplayCohortsKeepProtectedSiblingsAndReversedInsertion`
- `TestNativeReplayCohortsKeepEncryptedCausalBatchAndReadiness`
- `TestStructuralEditorCompleteNativeQuoteGuardsAndFutureBounds`
- `TestStructuralEditorEpochColdReaderUsesHistoricalAuthority`
- `TestStructuralEditorGroupPreparedFirstEnvelopeMatchesActualReplay`
- `TestStructuralEditorGroupPreparedCurrentWriterAndColdHistoricalReaderStaySeparate`
- `TestStructuralEditorReplayInvocationReusesWindowAndDiscardsIt`
- `TestStructuralEditorReplayInvocationRefusesChangedContextAndAuthority`
- `TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused`
- `TestTorahQuoteNativeOperationClosureHasOneBirth`
- `TestTorahQuotePrefixReuseStillChecksLosingCandidate`
- `TestTorahQuotePrefixReuseSeparatesFrontiersAndInvocations`

### Two partial-parent children

- `TestTorahQuoteNativeSemanticPrefixAndCapacityRefusals/aggregate-causal-prefix-budget-includes-prospective-candidate`
- `TestNativeReplayCohortsRetainIncompleteFloorAcrossNativeReopen/protected-cursor`

The unchanged public input and root qualification enumerate all 17 required nested cases. The authority cases cover cancellation, ACL head, reader account, native frontier, tree owner, closure and deletion. Other nested cases cover original AddAll variants, unchanged/changed operation intent and forbidden quote-target type replacement, split, consume and inverse shapes.

## Aggregate fence actually reached

The selected aggregate child passed in **114.74 seconds**. It used the original capture, codec, signing, ingestion, cold replay, current read and prepare paths. Its actual original S2 decoded-buffer charge was material to the decision:

| Observed quantity | Bytes / count |
| --- | ---: |
| Original limit | 67,108,864 bytes |
| Current charged history | 66,139,750 bytes |
| Prospective history including candidate | 68,840,036 bytes |
| Prospective decoded-buffer charge | 38,471,494 bytes |
| Prospective value without decoded charge | 30,368,542 bytes |
| Stored raw signed bytes | 442,794 bytes |
| Large / small signed candidates | 14 / 31 |
| Native records | 49 |
| Current effects / applied births / duplicate effects | 45 / 2 / 43 |

The existing signed history still completed its full current read. The final actual original prepare refused with `structural.ErrLimit`, returned no prepared receipt, left the original journal absent (`migrationintent.ErrNotFound`), and changed neither append count nor native heads. The full current read stayed equal and the unchanged fixture context was not expired. The retained arithmetic log line occurs only after those source assertions. Arithmetic guides finite fixture selection; it is not a replacement validator, fabricated signed envelope or fabricated ACK.

## Earlier outcomes remain failures

The ZIP contains byte-identical original R5, R8, R9, R10 and R11-diagnostic result files. R5 did not reach the budget assertion within its original fixture context. R8 correctly exposed an incompressible fixture whose original codec retained plain bytes and therefore produced no S2 decoded increment. R9 reached positive charging but failed its second cold restore near four minutes. R10 and diagnostic R11 still did not reach a successful final limit refusal. Their sources, logs' hashes and failure states remain distinct from 1fd/R12; no earlier receipt is rewritten.

Earlier R1/R2/R3/R4/R6 failures and original R7 DATA acceptance remain attributed through the verbatim input provenance and the public 1c99 checkpoint. R12 produced **no new DATA corpus** and does not transfer old passing results wholesale onto changed production source. The retained diagnostic profile's 150.08 CPU seconds under `runtime._System` remain unattributed; this packet makes no product-function speedup claim and includes neither profile nor binary.

## Verification and reproduction

1. Fetch this checkpoint into an isolated checkout. Its parent must equal the source in this document. Compare the source tree and SDK subtree above.
2. Hash `public-native-prefix-evidence.zip` against `public-proof-index.json`. Verify the index's exact member set, CRCs, regular-file modes, byte counts and SHA-256 values. Reject traversal, symlinks, encrypted members, duplicates or undeclared members. The maximum member is 2 MiB, expanded total 4 MiB, archive 1 MiB and member count 80; the included full source inventory needs the explicitly declared larger member allowance.
3. Compare each original source-closure Git body and executable bit with source 1fd and compare all ten original locks. `source/native-source.patch` is reproducible with `git diff --binary 566fbe9601aacd5929614e62e474d3fc1dce06ed 1fd6ae61ef4314527444ce56d7e9ac8ad6cd9651 --`.
4. Verify input and runner hashes against both the actual result and independent root qualification. Inspect each phase's exact selection and process/drain receipt. Public log members contain only line-numbered allowlisted markers and the one synthetic arithmetic line; complete raw logs remain private and hash-addressed.
5. A separately admitted reproduction must use the exact original four-module workspace/source closure, Go 1.27.4 and unchanged locks. Original dependency/cache bodies are not bundled. Preserve the input's environment and source checks, use a fresh owned output path, and do not execute the historical runner against its already-closed original directory. Path relocation or a new cache requires explicit new preparation rather than a false claim that the historical hash covers it.

The exact three Go selections, run from `any/.runtime-artifacts/sdk-source`, were:

```sh
go test -race -mod=readonly -p=2 -count=1 -v -timeout=8m -run '^TestTorahQuoteNativeSemanticPrefixAndCapacityRefusals$/^aggregate-causal-prefix-budget-includes-prospective-candidate$' ./internal/object
```

```sh
go test -race -mod=readonly -p=2 -count=1 -v -timeout=8m -run '^(TestStructuralEditorReplayInvocationReusesWindowAndDiscardsIt|TestStructuralEditorReplayInvocationRefusesChangedContextAndAuthority|TestNativeReplayCohortsKeepProtectedSiblingsAndReversedInsertion|TestNativeReplayCohortsKeepEncryptedCausalBatchAndReadiness|TestStructuralEditorEpochColdReaderUsesHistoricalAuthority|TestStructuralEditorGroupPreparedCurrentWriterAndColdHistoricalReaderStaySeparate|TestStructuralEditorGroupPreparedFirstEnvelopeMatchesActualReplay|TestTorahQuoteNativeOperationClosureHasOneBirth|TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused|TestTorahQuotePrefixReuseStillChecksLosingCandidate|TestTorahQuotePrefixReuseSeparatesFrontiersAndInvocations|TestStructuralEditorCompleteNativeQuoteGuardsAndFutureBounds)$' ./internal/object
```

```sh
go test -race -mod=readonly -p=2 -count=1 -v -timeout=8m -run '^TestNativeReplayCohortsRetainIncompleteFloorAcrossNativeReopen$/^protected-cursor$' ./internal/object
```

These commands describe the retained execution. Packaging did not invoke them, resolve modules, compile code, inspect live processes or run services. Source/review/actual result provenance is preserved separately, and publication is independently confirmed by the later remote-ref receipt.

## Privacy and qualification limits

The public payload is limited to original source, allowlisted synthetic test metadata, immutable reviews, exact selected markers and documented derived joins. It excludes complete raw logs, private configuration, passwords, account/device keys, mnemonics, auth tokens, run-binding headers, raw signed envelopes, native databases, service state, profiles and binaries. Original private files remain untouched; public copies in the ZIP use regular-file mode 100644.

Every original qualification flag for HTTP runtime, Swift ACK custody, Apple native artifacts, original editor UI, three-application acceptance and runtime activation remains **false**. No protected macOS Keychain, app/device, crash-recovery, cross-process restart or live-network acceptance is established by this SDK component gate. The original close/reopen observations occur within the selected test process. The separate HTTP source composition, compile receipts and paired Swift work require their own proof and are not admitted by this packet.

This is an isolated source/proof checkpoint. It does not merge a release, change consumers, enable a capability, authorize a real-user migration or change production configuration.
