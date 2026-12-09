# Original Type template workflow

Source commit: `dbce52625543a6041a1a563b1f475992d26edaed`  
Source tree: `922adb579e78709dde4cd4184595b5e6d4ec06e3`  
Fixed base: `74f21f940631f7377a28ac5e33aa5210801c256f`  
Task: [1221335914358496](https://app.asana.com/0/1219604672449660/1221335914358496)  
Author: `agent-e6604d60d24c436c8a635beca4de9641`  
Branch: `codex/chatgpt-wave15-next-original-type-template-workflow-20261209-r3`

## Product change

The original Type template picker previously started independent mutation tasks, asserted operation failures without showing them in this sheet, and did not drain its original template subscription when the presentation ended. Source inspection identified these missing consumer behaviors; no native reproduction was run for this delivery.

The existing picker now owns one local operation reservation from admission through the original service return and its synchronous completion callbacks. Create, duplicate, archive and default-template changes use the unchanged original services and exact original arguments. A callback must still belong to the same actual document instance, object, space and current presentation. Row actions additionally retain the complete original preview and default-state intent. A default change rechecks the actual current document metadata before invoking the original service, including the interval before a throttled preview refresh.

The picker keeps installed-template browsing available on a read-only Type and preserves the original canEditDetails gate for mutations. Permission-only document updates refresh edit mode and the Add row. A closed or changed document, old presentation, removed/replaced row, or stale default intent cannot admit a new operation. An admitted native call is never cancelled by this consumer. Reappearance remains busy until its actual return; late results cannot publish through a newer presentation.

The original sheet now shows accessible operation/loading progress, the actual original error with Hebrew/English context, explicit retry/dismiss controls and its original success toast. Retry is a new explicit admission and rechecks the live document/row/permission. There is no automatic retry or backend rollback claim. The existing output opens the same native template editor; it is held weakly by the picker.

One consumer worker serializes the existing subscription instance's start, observations, stop and requested restart. A start that returns after retirement is stopped once. A later start waits for the prior original stop to return. Queued publisher updates are fenced by the matching read and presentation lifetime. The original details/templates streams, preview order, default decoration, count, rendering and 100-result producer limit remain. The original permissions stream is observed directly.

## Original contracts retained

The original initializer and EditorSet Coordinator construction still pass the real BaseDocument and original EditorSetModuleOutput. No editor write-owner, transaction binding, account generation, UIKit child identity or alternate editor was invented. Seventeen original service/model/renderer/caller bodies are identified in SOURCE_BODY_PROOF_R1.json and remain unchanged. All other source and fixture leaves are preserved by the complete ancestor-tree comparison.

The original TemplatesService methods remain the completion boundary. The original TemplatesSubscriptionService returns a Never-failing publisher and internally absorbs startup errors. This consumer cannot infer remote-search acceptance or a new network failure from an empty array. The separate Coordinator.setTemplateAsDefault behavior and the nested editor's mounted cover/dismissal lifetime are outside this exact grant.

The upstream exception is one append of 4,454 bytes to the exact 137,376-byte base register. Root's later normal integration must preserve both this append and the separately delivered Type-selector ae7e append.

## Evidence

| Evidence | Meaning |
| --- | --- |
| SOURCE_BODY_PROOF_R1.json | Five exact leaf bodies, 17 protected original contracts, original upstream preimage correspondence, source hashes, full case names and acceptance limits |
| EXACT_SOURCE_DELTAS_R1.json | Exact changed text regions; forward and inverse reconstructions reproduce complete new and original bodies |
| SOURCE_PUBLICATION_RECEIPT_R1.json | All five full public bodies, 231,209 bytes, exact parent/ref/tree and 24 canonical complete tree bodies across the base and source candidate |
| Repository Swift files | Actual two original consumer changes and two canonical App fixture bodies |

The complete public readback is also retained in the agent's delivery namespace as COMPLETE_SOURCE_PUBLICATION_READBACK_R1.private.json, 333,385 bytes, SHA-256 `15679617e2583d119f515eb22c1662e7ed3c92032e66bd74b7deb6599edf3ef5`. It contains every changed public source body and all exact tree/commit/ref receipts. This is source integrity evidence, not an executed product test.

The first Python evidence-controller attempt had a regex escaping error before writing a proof. Its exact failure is retained in SOURCE_PROOF_CONTROLLER_ATTEMPT1_FAILURE_R1.json in the same delivery namespace. The corrected source-integrity controller produced the recorded full-body/delta proof. No Swift checker was invoked by either attempt.

## Acceptance status

**All 48 new App component methods are NOT_RUN.** No Swift parsing, compilation, typechecking, native service, mounted sheet, iPad, iPhone, RTL rendering, VoiceOver, physical device or TestFlight validation was run by this source-only agent.

The two canonical fixtures exercise the real original picker and original protocol boundaries. Thirty-two operation methods cover original argument/return boundaries, explicit failure/retry, permission/row/default changes, rapid reentry, retirement/reappearance, weak output and synchronous callback retirement. Sixteen subscription methods cover exact scope/order/default projection, permissions, stale delivery, pending start/stop, restart serialization, structured cancellation, original publisher completion and independent mutation lifetime. Shared controlled services record actual call entry/return and cancellation state. Cleanup releases outstanding fixture continuations and waits for inherited task completion; it does not manufacture producer closure.

Original host acceptance must compile both fixtures with the actual App target and dependencies, run all methods, then check real middleware failure/latency, live permission changes, repeated sheet presentation and original nested-editor navigation. Hebrew and English, inherited RTL/LTR, Dynamic Type, VoiceOver and iPhone/iPad layouts require mounted product checks. Source checks do not establish global cross-instance writer exclusion, exactly-once backend effects, physical RPC drain or successful remote subscription.

## Integration and rollback

Consume the isolated branch by normal ancestry after fresh shared-candidate ownership and source checks. Root remains the only writer of the shared candidate. The fixed 74f base is intentional; later original Footnote, Type, IDEA07 and native evidence tails are not rebased or overwritten here.

For rollback, reverse only the recorded two consumer deltas, remove the two exact new fixture leaves and this one register append after checking current ownership and preimages. Preserve every other author's source, test body, evidence and register entry. No persisted schema or dependency change is involved.
