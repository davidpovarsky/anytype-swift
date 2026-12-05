# Inline text differences in the original source comparison

Date: 2026-12-05
Conversation: conv-255b921ab603498188a57fe1ea49dfdb
Worker: agent-30674a23edc04dc3b3771c6d255c64dd
Base: e013d8025a9611a8655f40e7f02c5f80faa109c3
Implementation tested: cb5ad65d2101bdb0494454e09107d256c1a30e5f
Branch: codex/chatgpt-wave15-next-comparison-20261205
Asana: https://app.asana.com/0/1219604672449660/1221180249548307

## Product change

Optional source comparison now underlines changed passages inside an already admitted pair of source segments. Previously it marked only the entire differing segment. The existing source attribution, same-source and range guards, original loaded-segment counts, explicit unspecified-language message, next-difference navigation, pair/retry lifetime and actual provider ownership are preserved.

A downstream read-only helper aligns byte-exact tokens using ordered unique shared anchors. Exact shared prefixes/suffixes preserve repeated unchanged text. Repeated or reordered ambiguous passages are marked conservatively; the output is not a semantic or minimum-edit diff. Every displayed byte and extended grapheme comes from its own original source; no Unicode normalization, text rewriting or synthetic whitespace is introduced. The algorithm uses linear retained memory and an ordered-subsequence alignment rather than an unbounded quadratic text matrix.

Changed-segment runs are calculated once when the existing comparison is accepted, and retired by the existing pair generation. Row rendering reads that cache. The App composes and underlines the original AnytypeText component, retaining text selection, direction, typography and unmodified providers/transfer/storage. A Hebrew/English legend explains the underline. No upstream source, package manifest, lockfile, engine or editor was changed.

## Executed acceptance

On Mac1, Xcode 27.0 (27A266a), Apple Swift 6.4.0.34.1, macOS 27:

- Actual complete original PinkhaKit package, filtered to seven NEW PinkhaSourceComparisonTextDifferencesTests methods: **7 PASS, 0 failure**, 0 skipped reported.
- Exact frozen source cb5ad65d2101bdb0494454e09107d256c1a30e5f.
- Original Package.swift/Package.resolved retained. Resolved original TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea checkout was clean.
- 222 task/package input files were identical before and after execution.
- Exact modified App View syntax parse: exit 0. This is syntax only.
- Test job job_e1cddbba0c28, 21:08:02 to 21:08:42 UTC.
- Dedicated source/workspace and caches; no existing original suite was replayed.

New checks cover separated edits; insert/delete and whitespace preservation; NFC/NFD, Hebrew niqqud, emoji and bidi at whole grapheme boundaries; repeated/reordered conservative alignment; two unchanged actual-provider Genesis 1:26 fixtures through the original captured-document path; original provenance rejection and pair/retry invalidation of the new inline cache; and 16,384-word unique/repeated stress inputs.

The actual fixtures remain SHA256 d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114 and f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f. Other negative/Unicode/ordering/stress strings are synthetic unit controls, not provider observations.

The single Debug component timing for 16,384 unique words with four separated changes was 0.09579475 seconds. It is not a device measurement, percentile, backend estimate or full-app performance acceptance.

## Retained evidence

- Full source/log/receipts packet: inline-comparison-cb5ad65-evidence.tar.gz, 482,532 bytes, SHA256 5bb87fad196702b8416d5ebb12a13cab99fbfc86669d234d0b925acbe5fad98c.
- Source input manifest: ed5e382d56536012a9ab7191ed0111077cc777c3c5c5072e438cf56d7df16a11.
- Terminal receipt: 1e8a1983e845f21c7c6c6b459cf66f2e3acd9fb63dfdaea6ddad7ac1191baf04.
- Full native log: 22ceb3ae97fb6201cdd6ea683952e44bb0f5b3d8e09f6b27f8c24c4daebb6aa2.
- Actual original-package test binary: ef6149ec005bcc285f806435a0830db041a4a5227127588a65c33cdcbbd4baf3, 23,664,672 bytes, retained separately on Mac1.
- The closed packet was read and every included source member checked against its pre-run manifest. No encrypted-archive upload is asserted by this document.

## Open acceptance and ownership

Mounted original AnytypeText rendering, copy, VoiceOver, rotation/scroll, actual iPhone/iPad app and physical-device acceptance remain **NOT_RUN** for this addition. App syntax and component tests do not close those gates or broad IDEA09. Original FINAL02/SDK/native/producer ownership remains separate. Shared integration is the root coordinator's operation.

All nine study-idea specifications were read before scope allocation. The selected consumer enhancement does not claim the outstanding original QuickCapture created-object owner, immediate native-history checkpoint, canonical topic-wide T5 producer, or complete writer/sync acceptance is implemented.
