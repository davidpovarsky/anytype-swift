# Refuse cancelled collection before its first canonical write

Task: https://app.asana.com/0/1219604672449660/1221157796711807

## Original defect

The original research repository reads the basket and canonical associations, may upsert a new root relation, and then enters its metadata save method. That existing save method checks task cancellation before metadata CAS. An already cancelled operation, or one cancelled during the preceding read, could therefore create a canonical relation and then throw before recording it in the basket.

The original-source native regression reproduced that sequence twice. Both attempts incremented upserts from 1 to 2 and retained a new Genesis 1:2 canonical relation despite CancellationError. The basket metadata and CAS count stayed unchanged. Four assertions failed across the two cases. A cancelled duplicate that performs no write already returned its existing acknowledgement correctly.

## Minimal original-source correction

Only one product statement and its comment are added: `try Task.checkCancellation()` immediately before the existing `associations.upsertAssociation` call in the new-relation branch. The duplicate no-write return, canonical reuse branch, original unknown-metadata checks, source identity, public API and metadata format remain unchanged.

This is cancellation admission before the first external write. It does not provide rollback if cancellation arrives during or after a completed upsert, and it does not claim an atomic transaction between the canonical repository and metadata storage.

## Original native proof

- Base: `5402503c9806d27212597aca3fde628b77be2f5c`.
- Branch: `codex/pinkha-completion-research-cancel-20261204`.
- Original product blob: `eedb435ac643a90d9c335ec0c9b67596cd87ee58`.
- Fixed product blob: `f52a94b7dbed82f2c78e92bd0e73487c87e73c04`.
- New test bytes are identical before and after: SHA256 `c59fc697b1524988a4f0618ef7defd80b8c530a594f967c143379a2941fd9a29`.
- Native baseline job `9b7ce3649ffa`, 07:14:49–07:14:57 UTC: actual exit 1, two new methods, three explicit scenarios, four failures; duplicate control passed.
- Native fixed job `49316ba7b006`, 07:16:41–07:16:45 UTC: actual exit 0, same two methods and three scenarios passed.
- Assertions cover CancellationError, zero additional canonical upserts or metadata CAS, unchanged canonical collection, exact prior metadata UTF-8, fresh repository reopening, and cancellation isolation from the test-parent task.
- Initial uncancelled collection persists real original component data for each case. The cancelled duplicate retains the existing no-write acknowledgement.
- Original complete PinkhaKit package graph; 165 source/resource inputs and lock stable across each invocation. The original 417-file Kit fc4 dependency is reused by its already accepted hash reference. No manifest, pin, interface replacement or whole-App build.
- Actual changed product compilation appears at green log lines 66 and 68. The test binary UUID changed to `EED7795E-5055-3E1F-B2E6-535904197536`.
- All 21 previously accepted test methods and original provider fixtures are preserved and unselected. The one-shot cancellation hook only affects the new owned child attempts.

Raw commands, source manifests, results, binary receipts and both logs are retained. The source manifests keep their baseline source blob as provenance; the exact fixed file hash and fixed source blob are recorded in the command and source invariants. No test failure is discarded.

## Ownership and limits

The current Asana IDEA01 handoff, actual FINAL04 and FINAL02 source checkouts, exact target Git status, Heartbeat and real processes/capacity were checked at 07:11 UTC. Sibling Session quote and Kit Reader source claims are distinct. The earlier Research source leaf is already integrated by root's 5402503 merge; this separate branch does not repeat that intake.

The actual original UI caller is `PinkhaResearchWorkspaceModel.collect` at lines 173 and 187, under its borrowed mutation owner. Those UI, owner, metadata adapter, canonical policy, native writer, Journal and SDK files remain outside this change.

The first preparation command was rejected by Heartbeat argument-length validation before any source checkout/edit or native run. The literal rejection and safe shortening are retained. Native baseline and fixed runs each ran once.

This component fixture does not establish native Heart persistence, ACL, cross-client atomicity, full App/editor, iPad, SDK or release acceptance. Root's shared integration, source map, PDF and producer scopes remain reserved.
