# Footnote Navigator: retire state after initial context failure

The original Research peer identified a source defect in the new consumer's open method: its initial synchronous catch only assigned the visible error. If the initial account, document, owner or presentation validation failed, that path skipped the existing recordFailure mechanism. The asynchronous catch already used that mechanism.

This correction replaces exactly one line in PinkhaNativeFootnoteNavigator.swift:

    self.error = error
    -> recordFailure(error)

The unchanged recordFailure method checks the real presentation and original context. An invalid context closes the consumer lifetime, stops preparation, clears its navigator/source/rows/selection, and calls the original controller's presentationDidDisappear. A still-current context marks the source as changed, retiring freshness before a new read. The original error remains visible. No original validation guard, navigation task, handoff exception, renderer, source producer or SDK behavior is replaced.

## Exact delivery

- Task: 1221314470114906, OPEN.
- Frozen original five-component final: c1c41bf83514aaefa6a60e06bff841a3eef60c89.
- Corrective source: 59310446f5806dea24cef47aa70750da5e93a98c.
- Corrective source tree: 0f034c1bcbc1e31ffc17ea70d65e608d56fe6f48.
- New branch: codex/chatgpt-wave15-next-footnote-stale-context-repair-20261209-r3.
- Native consumer body: 22,091 bytes, blob 7c3596f2bcd3d62f05ad4bcbdeaca90563060f5a.
- SHA256: 7e44b37b4b89fee3545356c93e97a1f9d0e705810c022d4c09d2910caf8c5053.
- Exact Root grant SHA256: 819a0d059997b5b7861ac28afa52fd54f0230d281a7ba81381c9c991a594dc93.
- Original peer finding SHA256: f1b54e47aff4d446da266b1c075db4594de40b75e7330f1d8ec7cc7e391f041f.

The complete native body was read back from GitHub. All six changed source tree objects and their 90 entries were read in full, checked against the complete derived trees and canonical Git hashes, and inverted to the exact original tree. Only the one authorized source leaf changes. The old source and delivery branches remain frozen; publication uses normal ancestry and no force push.

## Preserved boundaries and acceptance

The other four delivered source bodies, all 58 declared fixture methods (30 Core and 28 App), all 13 original contracts, the additional original SemanticText contract and the 019-owned Coordinator are unchanged. The accompanying proof includes the complete native preimage/postimage and one-line diff, all original fixture method names, and the complete tree/inverse comparison.

This is a reviewed source correction. No new tests were introduced and no original checker, Swift compiler, parser, typecheck, Core, App, device or Native execution was performed. All 58 methods remain NOT_RUN. The original 019 Coordinator entry is still HELD and NOT_WIRED. This delivery does not claim a reachable finished navigator or product acceptance.

The real author remains agent-e6604d60d24c436c8a635beca4de9641 in conversation conv-255b921ab603498188a57fe1ea49dfdb. Root remains the sole shared candidate writer and Native operator.
