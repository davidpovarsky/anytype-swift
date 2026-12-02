# Original managed structural persistence across clean OS-process exits

## Scope and input

This is one new Linux acceptance selector, `TestUnifiedManagedSourceStructuralProcessReopen`, authored on exact native source `5807ad5d23e7c842bb4c92e58dbee44f4823f2d7`. The successor changes only its new server test source and this guide. It does not change production source, frozen source archives, runtime qualification flags, Apple profiles or the existing test cohorts.

**Source only; not compiled or executed at this commit.** Review the exact source pin before dispatch. The test is not evidence of crash recovery, macOS Keychain recovery, cross-application identity sharing, Apple UI acceptance or device synchronization.

## Three real process lifetimes

The parent test opens no SDK or native journal. It generates a synthetic account and device key in memory, then starts the same compiled Go test executable three times, selecting only this method. A nonsecret environment marker selects the clearly named child helper. Each child opens exactly one original SDK with the original server types, collections, modules, discovery fixture and identity-provider interface.

1. Create a managed source document with the original stable source identity. Attach a valid tiny PNG through the original asset API and CAS. Store unknown nested style data through the existing native editor API. Capture, prepare and commit the original structural seed and epoch. Capture the original keyboard Return proposal and **prepare only** the resulting exact group in the original native journal. Verify that preparation did not change the native projection or frontier.
2. After the first OS process exits, reopen the same original native database with the same synthetic account and device. Verify immutable source identity, asset metadata and bytes, the retained legacy row, and every shared structural projection field. Call **status before commit**, with the exact serialized group input captured in phase 1. The existing native journal entry must still be prepared with the same native ChangeID, raw hash, original StoreID and complete receipt. Commit that original reservation without preparing again, then independently read the current native projection.
3. After the second OS process exits, reopen again. Verify the committed historical record and the complete current projection. Replay exactly the same group input, reconcile the original source operation, and replay the original asset operation. The native current read must remain unchanged, including its local counters within this process: no new head, duplicate block or echoed outcome.

Each successful child must finish and check the result of the original `SDK.Close()` before emitting its public success receipt. The parent then calls actual `Wait()`, checks exit code zero and the child's actual PID, and only then starts the next child. This proves clean OS-process persistence, not merely in-process owner replacement.

## Identity, opaque content and receipt limits

All source keys, logical/native document IDs, account, network, Space and original projection ID remain supplied and verified by the native source mechanism. The fixture preserves Hebrew, RTL text, emoji, composed and decomposed Unicode, and slash-bearing opaque source/workspace identifiers.

The structural read comparison retains native block order, IDs, lineage, bindings, outcomes, frontier, style publication and complete canonical content. Only the explicitly native-host-local `LocalAddSeq` and `LocalApplySeq` counters are excluded **across process** comparisons. The complete shared DTO is compared through its original JSON encoding: an unknown style is native `nil` and explicitly `null` on the wire. This avoids confusing the Go representation of an optional raw JSON field with changed native content. No shared canonical field is normalized. The original block's complete canonical bytes and every block's unknown nested style bytes are checked exactly. The prepared/stored native record is never presented as a final global ACK, a continuing writer lease, or UI/renderer qualification.

The comparison DTOs sent from parent memory do not replace a journal: the reopened child calls `StructuralEditorGroupStatus`, which must load and validate the original durable reservation. Phase 2 and phase 3 never call `PrepareStructuralEditorGroup`. Loss of the reservation fails this gate even if its original request survives in parent memory.

## Secret handling and failure retention

The two synthetic provider keys remain in parent memory and child stdin only. They are never placed in command arguments, environment variables, test credential files, public result DTOs or logs. The original SDK receives the original `unifiedPeerIdentity` provider; the test introduces no identity store. Serialized secret-bearing stdin buffers and decoded key buffers are cleared when their lifetimes end.

The parent captures child stdout/stderr in bounded memory and reports only their byte counts and SHA-256 hashes, plus the typed public stage and PID/exit/close receipt. It never emits raw child diagnostics. JSON errors do not print the offending input. A separate public-only DTO carries synthetic document data and original operation comparisons. A private temporary directory retains the original native databases and a public receipt JSON on failure; the parent never reads that receipt as native authority. Successful temporary databases are removed after the third clean exit.

## Exact later runner

Use the original root `go.work` with `any`, `heart`, `sync` and the tracked materialized `any/.runtime-artifacts/sdk-source`. Reuse the qualified original Go 1.27.4 toolchain and caches; do not construct a replacement workspace or select prior cohorts.

From the isolated checkout's `any` directory:

```sh
GOTOOLCHAIN=local GOPATH=/home/ubuntu/go GOMODCACHE=/home/ubuntu/go/pkg/mod \
GOCACHE=/home/ubuntu/.cache/go-build GOMAXPROCS=2 \
/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go \
test -tags mobile -p 2 -count=1 -timeout 8m \
-run '^TestUnifiedManagedSourceStructuralProcessReopen$' -v ./internal/server
```

The count is one new parent-selected method with three explicit sequential child executions of that same method. Record the frozen source/test hashes, the actual PIDs, all actual exits and failures, and the exact result before making any qualification claim.

## Subsequent qualification

The source-only description above records the authored input. See [RESULT.md](RESULT.md) for the later single executed gate, exact source/receipt hashes and the separately retained relay failure.
