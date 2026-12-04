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
