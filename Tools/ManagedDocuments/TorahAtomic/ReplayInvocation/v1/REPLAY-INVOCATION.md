# Invocation-local native replay proof

Status: SOURCE_ONLY_NOT_COMPILED_NOT_RUN. This candidate is an isolated child of native `707a47b865e8dbda18c3c2073718f9d0c9d73f02`. It does not qualify a new native artifact, a Swift consumer, the aggregate acceptance, or a network/UI path. The external source checkpoint supplies the eventual immutable commit and full source-closure hash.

## Actual failure and bounded source diagnosis

The retained R9 aggregate child failed at its second original ColdRestore, after its first signed layer, S2 witness, current read and prospective arithmetic had passed. The child lasted about 240.74 seconds and reported protected lifecycle replay refusal plus `structural: invalid checkpoint`. The original result/log remain retained; this source packet does not replace them.

R9 evidence root: `/mnt/development/projects/evidence/pro02-torah-atomic-native-20261202/native-r9`. Result SHA256: `e1309e37213f5f52037ce21e5969d2078d89a02aaceadb90672264296aff168c`. Phase receipt SHA256: `58f7caab6cd0150eed309a843fd2542c7a8de436aaf2d4c79d0f1a45f7130a69`. Log SHA256: `d6d526acd3b56fb92c1922b6247be432dee370e24073763b2eee6d6a6e58f47f`.

The source establishes repeated work: replayLocked invokes the protected dispatcher for each actual native item, while the prior dispatcher captures/verifies the whole epoch and folds the complete current batch for each such item. Torah verification authenticates each carrier's causal prefix again. All of this occurs under the same original locked tree/frontier. The original DATA fold can convert its validator's context error into a rejected checkpoint, explaining how cancellation can be masked by an invalid-checkpoint error. The R9 timing is consistent with that path; no profiler or retained context value proves that it was the unique cause. This patch retains the original refusal and joins an already-observed context error instead of substituting success or retrying it.

## Product change

Only two existing production files change:

- `internal/object/object.go`: one local window in one replayLocked invocation, passed to its two original protected dispatch sites.
- `internal/object/structural_editor_replay.go`: private window/fences and a shared internal dispatcher. The existing standalone dispatcher keeps its signature and allocates a fresh window.

The first protected item uses the original epoch factory and original complete batch builder. Later protected items in the SAME invocation reuse that result. No window is stored on Object or Controller, returned to callers, persisted, or reused on a later invocation. The original full proof is recomputed after any error, incomplete cohort, new invocation or cold open.

Every original item still joins actual CID, plaintext bytes/hash, native type, native OrderId, native AddSeq, timestamp and creator with the captured native row. Control identity must equal the captured epoch CID. Every original per-item projection transaction, native cohort, durable floor, CAS, batch comparison and original dispatch/AfterReplay behavior remains in place. The matcher and commit helper are byte-identical to the parent.

Before and after each original per-item commit, the window checks context, exact Object/Controller/tree identity, object/space scope, closed/deleted state, native storage ID, exact native frontier, local account identity and actual current ACL head. The unchanged source-class reader fence checks current permission at that same ACL head. An observed mismatch refuses; it never silently builds a new proof halfway through a cohort.

The original encrypted historical replay path still permits a nil local signer. Source documents still require the original source-class current-reader policy. This change adds no writer grant, permission flag, capability override, journal, native append, new ACK, new cursor, or alternate projection store.

## Unchanged original authority and ownership witnesses

The manifest binds exact complete files and relevant function bodies:

1. `structural_activation_replay.go / structuralReplayOwnsTreeLocked` retains exact tree identity and constructor buildingTree admission.
2. `structural_editor_epoch.go / verifyStructuralEditorEpochAtTreeLocked` captures the entire actual history. Its count loop rejects more than one signed editor epoch with ErrStructuralEditorEpochAmbiguous even if a particular CID was requested, and requires exactly one. Both full captures must have the same frontier and record hashes. Every lifecycle/quote group is validated against that sole epoch. Therefore the new control-item equality does not exclude an originally valid multi-epoch history.
3. `managed_source_structural_reader.go / structuralSourceReaderFenceLocked` selects current reader checks only for ManagedSourceDocumentChangeType. It preserves original encrypted/creation behavior and uses the original CheckCurrentReadAtHead.
4. `crdt/structural_projection.go` copies input/frontier ID slices and every document body before its transaction. Original commit/replay helpers only read the supplied batch. Invocation reuse therefore does not alias mutable transaction-owned bytes.
5. Original native replay ordering/cohort, storage iterator failure propagation, CRDT lifecycle/Torah commits, activation replay and public readiness boundaries remain unchanged.
6. Original default history, quote, seed, input-set, event, parent, aggregate-work and four-minute fixture bounds remain unchanged. No timeout or limit is increased.

## Two new real-native controls

`TestStructuralEditorReplayInvocationReusesWindowAndDiscardsIt` ingests genuine signed sibling carriers through original AddRawChanges, verifies their actual shared AddAll sequence, and runs original ColdRestore. A delegating tree observer counts the actual GetChange calls for those carrier CIDs. The expected two visits correspond to the original epoch and seed-prefix captures once per invocation, not once per item. A later genuine signed carrier requires a fresh whole proof. Same-database/controller reopen then preserves the exact shared current read. The observer supplies no native item, epoch, AddSeq, OrderId, signature or permission. This is a verifier-work assertion, not a benchmark or peak-memory claim.

`TestStructuralEditorReplayInvocationRefusesChangedContextAndAuthority` has seven children: cancelled, acl-head, reader-account, native-frontier, tree-owner, closed and deleted. Its hook runs only after the original Controller's actual ApplySeq proves the first protected transaction occurred. Cancellation is real; the ACL change is an original signed ACL record; the frontier change is a genuine signed raw carrier admitted through the original incoming API under the held tree lock. Account/tree-owner/closed/deleted injections are explicitly test-only lifetime failure controls. They are not authority proofs.

Each child requires refusal before the second sibling commits, applyGap, exactly one apply increment and the durable completed floor remaining before the shared cohort. The next invocation uses the same surviving DB and a fresh native proof; no watermark or DB reset is used. Injected lifetime fields are restored for recovery/cleanup, while actual ACL/native changes remain. No new native append is permitted except the explicit frontier fixture ingest.

These are source assertions pending execution. Original Go testing temporary-directory cleanup is retained. Same-process native-owner/DB reopen does not claim separate OS-process restart.

## Finite proposed affected gate

No execution is authorized by this document. Root reviews and dispatches through the original bounded runner. All selections are in the original SDK module `any/.runtime-artifacts/sdk-source`, package `./internal/object`.

The union is **11 unique top-level names: 9 whole methods and 2 explicitly partial parents**. Required nested children total 13 (11 in phase 1 and one each in phases 2 and 3). A partial parent never earns whole-method coverage.

### Phase 1: nine whole methods

- TestStructuralEditorReplayInvocationReusesWindowAndDiscardsIt — new; invocation reuse/discard and same-DB reopen.
- TestStructuralEditorReplayInvocationRefusesChangedContextAndAuthority — new; all seven named children.
- TestNativeReplayCohortsKeepProtectedSiblingsAndReversedInsertion — affected original; shared-addall-false and shared-addall-true.
- TestNativeReplayCohortsKeepEncryptedCausalBatchAndReadiness — affected original encrypted/ordinary causal replay and public-readiness boundary.
- TestStructuralEditorEpochColdReaderUsesHistoricalAuthority — affected original nil-signer constructor/control-only historical replay.
- TestStructuralEditorGroupPreparedCurrentWriterAndColdHistoricalReaderStaySeparate — affected original epoch-plus-group cold historical replay, current local writer refusal and nil signer.
- TestStructuralEditorGroupPreparedFirstEnvelopeMatchesActualReplay — affected original prepared group, replay and first-envelope identity.
- TestTorahQuoteNativeOperationClosureHasOneBirth — affected original changed-intent-false and changed-intent-true siblings.
- TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused — affected original protected snapshot refusal.

### Phase 2: only the protected cursor interruption child

Exact Go selection:

`^TestNativeReplayCohortsRetainIncompleteFloorAcrossNativeReopen$/^protected-cursor$`

Require the parent and this one child to pass. Its other ordinary/error children remain attributed to their prior receipts, not this run.

### Phase 3: only the unchanged aggregate child

Exact Go selection:

`^TestTorahQuoteNativeSemanticPrefixAndCapacityRefusals$/^aggregate-causal-prefix-budget-includes-prospective-candidate$`

The entire 707 fixture file is byte-identical, including the authentic signed DAG, S2 proof, final Prepare ErrLimit, no journal/no append and unchanged full current-read assertions. Require the parent and this one child. Do not select or credit the other semantic-prefix cases. No corpus is exported by this phase.

Use the original four-module workspace, pinned toolchain/cache, `-race -mod=readonly -p=2 -count=1 -v -timeout=8m`, GOMAXPROCS=2, GOMEMLIMIT=2GiB and GOPROXY=off. The original finite runner uses a 600-second phase bound; root must size its overall deadline for the actual selected sequence without changing the original fixture context. The previously proposed 900-second outer bound is appropriate only if root's concrete sequential phase plan fits it; it does not license an unbounded or per-method timeout extension.

Require the exact expected top-level/child names and zero FAIL/SKIP at every nesting level. Keep exact source/ten-lock pre/post proofs, process identity/deadline/drain, raw logs and original failure custody. Root may choose the aggregate phase first to resolve the actual remaining failure before spending time on affected regressions.

## Prior evidence and limits

Prior passed storage, CRDT, migration-intent, DATA, Reader/ANY exports and HTTP cohorts retain their exact original inputs and qualification. They are not relabeled as having executed this changed Object replay implementation. The finite list above selects the direct changed replay dependency rather than rerunning all historical 49 methods or whole suites.

There is no fresh artifact, runtime, native aggregate, corpus export, HTTP, Swift, Apple or UI qualification in this source packet. All original public capability/qualification flags remain unchanged. Static work comprises exact Git/source/hash/mode comparisons and diff review; it is not Go compilation, gofmt, a Go AST check, a test, or a timing measurement.
