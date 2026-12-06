# Loaded comparison passage selection and original insertion

Conversation: conv-255b921ab603498188a57fe1ea49dfdb  
Worker: agent-30674a23edc04dc3b3771c6d255c64dd; /root/research_workspace  
Heartbeat: chat-b7578f4c020e43849da5337f9fd906ab  
Asana IDEA09: 1219882510891343; scope claim: 1221198685992597  
Prepared source: 3238f598163fbdc19b0fba7e229c74519d6fd93c, normal merge of qualified 5baee4c49c534328285437ecd2700d3e6943a053 and dd5da4700aa57a31c0222d9762ad5678589b9358.

## Product gap and behavior

The original comparison already displayed two original provider panes, preserved saved excerpts, marked differences, and searched loaded passages. Only previously retained excerpts had an insertion action. A reference-only source's actually loaded passage now has an explicit Select → review its complete original text, reference, pane, edition, provider and license → Insert into document flow. Selection does not fetch another provider, save a capture or infer a retention permission. Existing saved-excerpt insertion is retained.

The new transient request freezes the accepted original pane input, selected pane load generation/retry, exact document/space and source snapshot, complete source and original document payload. The original TorahSourceReference.hasSameEdition contract preserves byte-exact provider/book/edition/profile/generation, while allowing the original reader's section/segment addressing. A missing original edition envelope is not synthesized from a title. Ambiguous native segment identities and changed payloads are rejected.

Only the existing WorkspaceModel.save → captured native owner.performMutation → existing insertSource → PinkhaSourceInsertionReceipt → original editor/session/verifier/writer chain writes. The accepted snapshot is checked before save; save intentionally retires it. Inside that original mutation, a fresh repository.sources() read must match the entire captured source before original insertion. A new snapshot UUID is never treated as a write acknowledgement. The real original receipt controls success; a failed/uncertain attempt cannot be automatically retried in this presentation, and a retired presentation cannot dismiss a replacement on late completion.

The selected pane's actual load generation retires its review. Loading the other pane does not retarget it. Pane/body rendering makes no provider calls or full JSON witnesses. Exact JSON checks occur at explicit selection and insertion. Original comparison scroll, Find, differences, reader routes and saved-excerpt transfer remain the implementations. The two insertion entry points are mutually exclusive.

## Exclusive downstream scope

- New Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaSourceComparisonPassage.swift
- New Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonPassageTests.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonView.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift

No original Pane, Insertion, Receipt, Coordinator, provider, retention producer, engine, SDK, schema, dependencies or pins changed.

## Ownership and source admission

The full nine IDEA parents / 34 children and Workspace parents were read. Fresh exact-path Asana, canonical and broader Development Heartbeat, current GitHub branches/PRs, Mac1/Mac2 worktree and original GCP checkout audits preceded the claim. Mac1 audit: 80 rows/77 readable; protected broken SDK registrations had none of the five paths physically present. Mac2: 50 rows, 36 common repositories, no target dirty diff. GCP: 39 existing rows plus 67 missing registrations retained as unknown. Two historical alternate-store warnings were preserved and separately checked: all five paths absent both physically and in actual HEAD tree; no repair or inferred release. Existing owners of SDK, T5, naming drafts, provider/editors and original insertion remain protected.

Broad original Heartbeat intake at 08:43:08 UTC: 104 records, no new conflicting exact scope. Evidence remains in the original worker intake directories and Asana claim. Raw historical warnings are not clean-owner claims.

## Original contracts and validation boundaries

Original TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea supplies the actual DTOs, source equality/edition validation, transfer constructor and repository. Existing recorded Hebrew edition fixtures remain unchanged:

- PinkhaSefariaGenesis126Miqra20261204.json — d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114
- PinkhaSefariaGenesis126Taamei20261204.json — f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f

Ten focused original-package cases cover those real recorded editions and original transfer fields, fresh-source removal/duplicate/full-payload change, exact Unicode document scope, pane/retry/load changes, complete document/version/raw payload changes, original edition/generation/missing provenance, retained-route separation/empty/ambiguous segments, selected-pane/scope invalidation, exactly-once operation admission, thrown/uncertain/cancelled/late operation outcomes, and selecting first/middle/last from 4,096 original DTO segments. The synthetic long-source case proves identity and byte preservation, not mounted rendering performance.

At this source publication, the ten new component methods are NOT_RUN. Grammar parsing and source review do not establish full App typechecking. Original provider/SDK App graph, mounted iPad/iPhone comparison, native insertion/ACK, cancellation during actual mutation, Undo/Redo, persistent readback, Hebrew/RTL and accessibility acceptance remain NOT_RUN for this new workflow. No full IDEA09 or parent completion is asserted.

## Later qualification

The sole actual original-package run at c6916c88cf43ea71190c7e73fc2e71ec3e90bc20 passed all 10 methods at 09:09:35UTC. The queued-scope source finding was corrected before native. Complete custody is recorded in [the Native10 handoff](pinkha-comparison-passage-native10-20261206.md). Earlier NOT_RUN text above describes initial source publication; mounted App/provider/native insertion gates remain open.
