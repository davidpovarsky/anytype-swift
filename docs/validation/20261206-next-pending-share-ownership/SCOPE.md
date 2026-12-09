# Original PendingShare progress ownership

Status: source fixture preparation only. Native tests, actual SpaceShareViewModel subscription execution, mounted UI, and middleware acceptance are NOT_RUN.

## Ownership and provenance

Task 1221200615169788. Conversation conv-255b921ab603498188a57fe1ea49dfdb; real agent agent-3f0aa566e5f5467cb3a39b8f30884658. Qualified base fbbae69ff389441fe9afd55f3be0b7e832b58384.

Original upstream service blob17ff276e53375a7026caf3015c4b86ad308afb74 and storage blob4f5c4685ed56ec86b6d7be36984caaa86878ba54 match the current original f34 producer delivery. The implementation preserves that authorship, original WorkspaceService/participant contracts, persisted PendingShareState schema and key, invite policy, and writer/reader policy. It does not replace a producer or establish backend ID ownership.

The current real writer of reduced pending membership is SpaceShareViewModel.cleanupMatchedPendingIdentities from participant subscription updates. There is no current removePendingIdentity UI action. Current savePendingAndRunChain is called after genuine createSpace returns. A direct same-space replacement is a defensive API case, not a claimed current UI flow.

Fresh audit: 162 project tasks/103 open; exact metadata search and open PR search show no competing PendingShare claim. Mac1 98 registrations/18 common stores (d0286540…), Mac2 54/37 (8b090a2c…), GCP31 (243da10c…). The one old missing alternate-object store was reconciled using its actual materialized bytes and index; no paths were restored. Bare-HEAD errors are not worktrees. Historical missing registrations remain UNKNOWN. Additional ServicesDI exact-expression audit is clean on97/53/30 actual worktrees (7f85b370…,6e447ef0…,90367469…). Heartbeat61537076… retains original SDK/App/engine ownership.

## Baseline seams

Only dependency construction is exposed for genuine unit fixtures: PendingShareService receives the same original three protocols; the single ServicesDI.pendingShareService expression supplies the same original singleton factories. PendingShareStorage takes UserDefaults with its original .standard default; the baseline persistence and service workflow are otherwise unchanged. No test-only product behavior or substitute model/protocol is introduced.

The fourteen common service fixtures run the actual original service and storage with genuine original nominal models, actual Tasks and UserDefaults in newly owned suites. Controlled original WorkspaceServiceProtocol responses are unit boundaries, not real RPC acknowledgements. Direct current-record changes reproduce the data written by the observed original participant subscription; this is not mounted SpaceShareViewModel execution. Tests separately identify a defensive newer-intent write.

The baseline and candidate must share all fourteen fixture bodies and constructor/defaults seams byte-for-byte. Native admission and original enabled-testing source/declaration closure are pending. No compiler/run is credited here.

## Candidate contract

Apply only known step/member progress to the current record under the original storage transaction. Never recreate a removed record; never copy an old identity list over a newer reduction or unconditionally delete newer pending members. Preserve ordered captured intent and original writer/reader split, filtering each imminent batch against current pending membership. Successful writer progress is retained even if the later reader step fails.

The original participant consumer must call that same atomic current-record operation. The same original key and Codable body remain. A process lock coordinates original instances; this does not claim cross-process atomicity or protection from unrelated global defaults deletion. No lock spans an RPC await.

All original failures, gate errors and uncertain RPC results remain separate. This change does not undo already-admitted RPCs, invent conditional backend writes, or infer permissions from local pending state.
