# Original Sidebar opaque identity — V5

The existing Sidebar could apply a retired preference to a different native heading whose ID had a canonically equivalent Unicode spelling. Swift `String` membership accepted that alias when hiding children, choosing an active heading, retaining scroll/visit preferences, and admitting keyboard disclosure. The original keyboard capture/matching and other facet anchors already required exact UTF-8, so these paths disagreed.

## Product change and limits

Product `258a456e0dd78dd3e9d5b7e2a9162770d3783019` changes two original Core files. Outline visibility and active-heading selection use byte-indexed membership. Sidebar reconciliation reuses its existing `containsExactID` helper. Keyboard navigation builds one immutable set of collapsed-ID bytes and uses it at its existing ancestor and disclosure checks. Original RTL, filtering, focus, row-order and complete-witness logic remain in place.

The public `Set<String>`, Codable keys and constructor are unchanged. A Set can retain only one representative of two canonically equivalent strings; this fix honors the bytes of that retained representative. It does not recover a discarded ID or claim simultaneous representation of both IDs. The regression fixture tests both insertion orders and explicitly preserves the original constructor's duplicate-ID rejection. No App surface, writer, permission/Space isolation, CRDT, durable ACK or stored document is changed.

## Native evidence

| Stage | Exact source | Actual result | UTC interval |
| --- | --- | --- | --- |
| Original R41 Core23 | `54f64c3f`, original fixture/model from `3cb14ddf` | 23/23 PASS | 21:15:39.833–21:15:41.949 |
| Regression baseline6 | `2205e9a0` | 1 PASS, 5 FAIL, 17 assertions | 21:28:51.021–21:28:57.893 |
| Candidate | `258a456e` | 64 XCTest + 4 Swift Testing PASS, no failures | 21:35:15.444–21:35:32.903 |

The six new tests use the original public APIs, both Unicode directions, byte comparisons and RTL/LTR keyboard operations. They were frozen before the baseline. The candidate selected those six plus 62 original controls: R41 keyboard23, focus13, filter7, Sidebar facet/preference/link15, and Outline4. The unchanged controller counts 64 XCTest methods; the separate log witness requires all four exact Swift Testing method names and the four-test suite summary. Neither an empty selection nor the XCTest count alone establishes 68.

The original Core23 fixture SHA is `3c3540ec12130219ddb9ca54c5561853aad3455b88b0066feec3c80bd6cd3dfc`. App30 fixture SHA is `6ac497a6d187ffc0de30f30278002160026c044f17ebdaa4e5edff8f22b36976`; it is unchanged and was not run here. Source files are in the two source manifests; all370 package inputs and TorahInspectorKit `fc4b0aca` were checked before and after each original full-package run. Noam separately reviewed the initial fixture, the retained-Set control and the product delta.

Independent physical closure at21:30:57 proved baseline controller44599 / PID-PG44609 absent. Candidate closure at21:37:06 proved controller47236 / PID-PG47246 absent, the workspace lock free, all370 source hashes and physical modes stable, and the dependency clean. Full121 Products entries were retained for both sides. The candidate binary is `6c4ed74f171b8e00ec9d2711efcf5d7a463f37cfdc4ed6f7849e32df3eacf3c0`. Own native allocation returned to0/0.

## Retained packets and integration

All packets are under `/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/sidebar-core-r41/`; their sizes, full hashes and source bindings are in `receipt.json`.

- Original Core23 packet: `sidebar-r41-core23-54f64-20261214.tar.gz`, SHA `01a00f63ef4c68c41bf7ddac2d53116dadd1bc7927321c22f8f7fb46a65ab344`.
- Baseline: `sidebar-identity-baseline2205-20261214.tar.gz`, 31,705,631 bytes /885 members, SHA `2f82be5e9dd3fe2dacea985405893438b13708211a610c7f41c16ae25411e682`. All370 sources,417 dependency files and88 product file/link records are included; the full121-entry Product tree is separately retained, with its directory inventory included in the candidate packet.
- Candidate complete: `sidebar-identity-candidate258a-complete-20261214.tar.gz`, 31,746,905 bytes /924 members, SHA `63d575ed53c8938be15099e4e87ebdd82f2280e1898e4fe1440923e336e0b831`. It preserves every member of the original920-member native packet and adds the exact candidate source manifest and executed independent observer sources. The primary packet retained the baseline manifest; this custody addition supplies the manifest named by the candidate controller without changing any native result or repeating execution.

The source is delivered for a normal merge into Shira's approved development branch. The initial delivery left postmerge68 pending; its accepted result on the actual merge SHA is recorded below. App30, mounted keyboard/VoiceOver/device and full App/release acceptance stay open. Task1221383634601410 and Sidebar parent1220172423938123 are not marked complete.

## Accepted postmerge68

Shira merged the source normally at `a3334dcaf9d737fee516b83327612a433daee29d`. All370 compiled package tree entries are identical to candidate258a, and all121 Products entries and binary6c4ed74f matched before execution. The unchanged original controller used `--skip-build` and passed at21:52:03.751–21:52:05.330 UTC: the same64 XCTest methods and all four exact Swift Testing methods, no failure.

Independent closure21:52:57.393 proved controller49419/PID-PG49429 absent, namespace empty and lock free. Source bytes/modes, all121 Products and Kitfc4 remained unchanged. The scoped postmerge packet was copied toGCP and all11 members verified: `sidebar-identity-postmerge-a333-20261214.tar.gz`, 36,586 bytes, SHA `552a05a772771563e2416d4a1c875d5a548e77e08fed3e91edf9293612755251`. It binds the full candidate packet and includes the actual original controller, source manifest, config, logs, result and independent observer. See `postmerge-receipt.json` for complete source/process/custody records. The initial `receipt.json` preserves the state at premerge delivery.

The reconciliation helper was re-read during review: `Set.firstIndex(of:)` performs the set lookup, followed by comparison of one representative's UTF-8. [Apple's Set documentation](https://developer.apple.com/documentation/swift/set/firstindex(of:).md) documents O(1); the [original Swift implementation](https://github.com/swiftlang/swift/blob/main/stdlib/public/core/Set.swift) delegates to `_variant.index(for:)`. No quadratic live-heading scan, code change or additional native run was introduced for that review.

Own Apple RAM/NEW returned to0/0; global and direct resource couriers were sent. No successor native allocation is retained. App30/mounted/VoiceOver/device and full App/release acceptance remain separate/open.
