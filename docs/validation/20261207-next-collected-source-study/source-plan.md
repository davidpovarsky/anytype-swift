# Ordered saved-source study — source review

Claim: [1221205778055067](https://app.asana.com/1/1219597879016953/task/1221205778055067). Base: `1e640c7058d04649cd826a05cefc3258be79baf7`.

## Observable behavior

An explicit **Read saved excerpts in this group** action opens the original saved-excerpt review for the first saved capture. Previous and Next follow the group's original relative order. Repeated references, different editions and separate capture UUIDs remain distinct. The view reports the position, saved-excerpt count, total group count and link-only count. Link-only entries remain available through the existing source list.

This is study of text already retained with the document. It does not request provider text, create an edition, persist a study position or build another canonical source store. The existing group filter applies independently of the board's text search.

## Original authority and lifetime

The Core projection reuses `PinkhaResearchTopicDocuments.Input` unchanged, including complete ordered payloads and link-only members. The original Model supplies the native owner, scope/generation and full authorized group reread. A presentation is accepted only after that reread and a complete current Input comparison.

The existing saved-excerpt view keeps its metadata, text rendering, text selection, RTL/LTR rules and original selected-capture reread. Its new optional hooks default to nil for standalone use. In the study, hooks recheck current presentation/owner before and after each suspension, and perform the original full-group reread after the selected-capture read.

Previous, Next and Refresh synchronously retire the previous card before starting another read. A stable outer ZStack keeps the containing sheet lifetime distinct from replacement of an inner review. The old child's disappearance or failure can only affect its own presentation ID.

The final reader action requires the current workspace presenter, full current group Input and original selected-capture Input. It consumes the card once before the original synchronous `model.openSource`; no await separates final validation and that existing route. New workspace reader/modal actions, Close, source/group generation changes, loading/saving, matching access invalidation and sheet disappearance retire prior authority. Late success/error cannot open a source or replace the new card.

## Source verification and genuine fixtures

The two existing consumer files have an exact ordered inverse to their full original preimages. The five source files are listed with bytes, Git blobs and SHA256 values in `source-manifest.json`.

Ten original-type component methods cover ordered occurrences and edition provenance, original Codable reopening, no fabricated link-only text, original legacy edition refusal, exact UTF8 scope/group/generation, complete capture and link-only payloads, member order/add/remove/recapture, Previous/Next boundaries, refresh/request replacement, once-only reader validation, explicit error/retry/access/cancel retirement, two real held Task/continuation scenarios with joins, and 4,096 captures including 3,072 saved excerpts. Large-group assertions check actual source order and bytes; there is no speed claim.

**All Swift/native/component/App grammar/typecheck/mount/device acceptance is NOT_RUN.** This publication is source only. The allocation permits 64 MiB source disk /256 MiB RAM on isolated GCP/GitHub, with no Mac source/cache/ref changes or compiler invocation. Later native work requires an exact full-package freeze, peer review and a distinct current resource grant. Hierarchy and Topic historical evidence remain immutable.

## Review slices

- Core plus all ten fixtures: ordered original values, exact input guards, request retirement, held Task drain.
- App: optional default-nil review hooks, stable outer sheet, final original reader handoff, all competing presenter and lifecycle guards.
- Original Model/provider/renderer/Coordinator/Repository/schema/native SDK/editor/ACK/Undo paths remain unchanged.
