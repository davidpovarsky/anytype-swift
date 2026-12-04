# Main source-basket edition identity and search

Asana child: `1221188511746501` (IDEA01 / IDEA04).
Declared base: `763ad45fa92fa2d0d42663c9a2bf21d5dfc35533`.
Branch: `codex/chatgpt-wave15-pro02-basket-source-identity-20261204`.

## Existing gap

The main source-basket rows previously displayed the shared reference title, optional group and a short saved excerpt. Two captures of the same canonical reference could therefore have the same visible title and beginning of the text while representing different editions. The board source-search fields also omitted the actual provider ID, captured edition title and license. The accepted comparison choice sheet already presents those stored fields; this leaf brings that existing information into the main basket.

## Bounded consumer change

Only `PinkhaResearchWorkspaceView.sourceRow` changes in the App: it uses the unchanged `PinkhaSourceComparisonChoice` and shared formatter to show the reference, original provider, actual captured edition title and any captured license. A missing title is explicitly reported; an opaque edition ID is not decoded or relabelled as a title. A source with no retained excerpt is labelled as a link only. Metadata labels have no added line limit and are combined with the existing accessible button content.

The original row action, capture UUID, source-open selection, group, excerpt, drag transfer and all context-menu actions are unchanged. Displaying a recorded license does not establish permission to retain or insert text. The original retention and native insertion boundaries remain authoritative.

The only Core change adds the same provider ID, captured edition title and license to the existing board search fields. Existing AND-term matching, canonical/custom/localized reference fields, group filtering, capture order and the empty-query fast path remain unchanged. No new public filtering API, formatter, provider call, metadata schema, index or store is introduced.

## Original source and fixtures retained

The complete collected-source initializer, capture identity, reading selection, transfer and captured-document methods remain byte-identical. The complete WorkspaceModel, comparison choice and formatter, repository, native owner, CAS and provider implementations are untouched.

The three new component methods use the existing actual-provider Genesis 1:26 captures:

| Fixture | SHA256 |
| --- | --- |
| PinkhaSefariaGenesis126Miqra20261204.json | `d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114` |
| PinkhaSefariaGenesis126Taamei20261204.json | `f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f` |

These are the frozen captured Miqra / CC-BY-SA and Taamei / Public Domain records, with original source context. The new test exercises the actual main-board projection, not a replacement provider or owner. Negative variants explicitly remove the captured title/license or retained excerpt while leaving the original opaque identity and payload intact; search must not infer missing fields from that metadata.

## Qualification at implementation cutoff

**Three new native component methods and the exact changed App file grammar are NOT_RUN.** Planned focused checks cover actual edition/provider/license queries, absent-title/link-only behavior, mixed Hebrew/English multi-term matching, existing group filtering, native capture order, custom labels and unchanged encoded payloads. Previous comparison/provider/basket acceptance methods will not be replayed.

Fresh ownership checks found 93 actual worktrees plus one excluded bare mirror, no scoped dirt/errors/processes, and exact shared/GitHub source bindings. New runner admission follows the current owner directive: process counts/headroom are diagnostic; actual capacity, source/cache ownership and real spawn failures govern dispatch. No compiler or native lease is implied by source publication.

This leaf does not establish App typecheck, mounted row selection, Dynamic Type/VoiceOver behavior, native retention, store persistence or broad IDEA01/04 acceptance. Those gates remain open.

## Native qualification of the immutable implementation

The exact implementation commit `150a2c03309e1c6113d5333d7f55367184e10f38` completed its focused Mac1 run on **2026-12-04 at 23:48:55 UTC**. This section records the later result; the implementation-cutoff NOT_RUN statement above is retained as history.

The original full PinkhaKit package, original Package/lock and original TorahInspectorCore dependency `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` were used. All **235 inputs** matched before and after the run. The actual toolchain was Apple Swift **6.4.0.34.1**, macOS **27.0** SDK, with jobs1 and the existing isolated task-owned caches.

| New original consumer method | Actual result |
| --- | --- |
| `testMainBasketFindsActualCapturedEditionProviderAndLicense` | PASS, 0.012 s |
| `testMissingEditionAndLicenseAreNotInferredFromOpaqueIdentityOrPayload` | PASS, 0.009 s |
| `testCombinedSearchAndGroupKeepOriginalCaptureOrderAndCustomLabels` | PASS, 0.042 s |

Exactly three methods ran, with zero failures. The exact changed `PinkhaResearchWorkspaceView.swift` also passed `swiftc -frontend -parse` with exit 0. App grammar is a separate result from the native Core tests.

The new runner followed the owner policy using actual own-path argument/handle checks, an owned lease, the original storage planner and measured compatible-cache/next-phase disk accounting. Process counts, unrelated jobs and memory percentages were diagnostic. All four admission snapshots were accepted. No prior accepted suite was selected, no simulator/device was used, and the earlier basket baseline/candidate sources and closed packets remained unchanged.

### Exact source and evidence bindings

| Item | SHA256 |
| --- | --- |
| App WorkspaceView | `a61b4cec94ae0ba5328830093a47fe6e3ccb34c2d3e1515c734b774e8e1dc619` |
| Core ResearchModels | `8672c03f416b33ee6b6a9295987a82b452f2c09294716495890527175c688fc6` |
| Three-method test file | `9b5e6e5f891ce267ee8851b657a0a3a365592961685cc1fdd89fce308f984445` |
| 235-input manifest | `eebb04ff209ac1bbf6953233ab2591ae0e97f6037336a42cbe4ea8cbac634248` |
| Native log | `1197ba66621699e7e36037902e8e980a67a7900139188b4a8f38ca07a3c0512c` |
| Final result | `94e54369ed56f5bbfa09357477a402171e5e42c80c0b05f13fd96c23821d8af9` |
| Closed private packet, 284,790 bytes | `ce1db3cab9f13c99e5b340c822630138c2509bf896773d1a9c0281918e5a0050` |
| Packet manifest | `ddc5bc0540acbfa28becda60d4c7b3e0e83fa29b22117b731ced1f49afc90f9f` |
| Independent Mac1 readback | `9048b874c16040a90d1eab492be14f462f250c9295590a220bd15e03c58a028e` |
| Independent Mac2 readback | `50299f9fdc4889f9a0774b4b7a6429ed82882e7e89b96e5af4de0a3bf17f2e40` |
| Independent source review | `7e99086870145d83ecf2451253b12566453f59d2e4e206d1f8023806f5d71072` |

Both Macs independently verified every one of the packet's **54 regular members / 53 indexed files**. The private packet was transferred through the supported host file APIs and retained on both Macs; the small verification receipts are also held on the development server. Private process diagnostics are excluded from this public report. No argument-read timeout occurred in this run. Encrypted cold-archive acceptance is not claimed.

This qualifies the three new consumer behaviors and the exact App grammar. Whole-App typecheck, mounted selection/drag/VoiceOver/RTL, live provider reading, native store/relaunch and broad IDEA01/04 acceptance remain open.
