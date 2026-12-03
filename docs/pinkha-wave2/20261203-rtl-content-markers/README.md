# PINKHA-FINAL-02 — paragraph direction and native marker source

Status: SOURCE IMPLEMENTED; Apple compilation and runtime NOT_RUN at publication.

Base: dfed8b31e11e0358d8199032fb2fc2fc14a541ac (tree afb3f9c720afc84b37ba167128fc0f3e2c185ad8).
Owner: RTL child agent-3f207138a47e451d920578e7d22b2bda, conversation conv-f931f7eba54641b19f21fe164692c345. Root owns runtime dispatch and shared integration.

## Actual gap

UI02 already applied content-based text alignment. The original row's marker group still inherited the application direction, and the existing numbered-marker adapter explicitly read only that direction. Thus a Hebrew interface could place an English paragraph's list/quote/action marker on the Hebrew side despite the text policy. This change addresses that remaining UI04 presentation path. UI03 quote geometry has not been diagnosed or claimed fixed.

## Source changes

- Keep original TextBlockContentView, TextBlockLeadingView, TextBlockIconView, styling, action callbacks, properties, Home and navigation. Replace only the row's plain content-group UIView with a downstream UIView subclass in the existing marker adapter file.
- Resolve its direction through the existing PinkhaWritingDirectionPolicy using live text. Cache unchanged language inputs to avoid recognition on every layout. Empty text follows the outer app. The text adapter skips this content-only grouping when reading application direction, so deleting English in Hebrew UI cannot keep a stale English fallback.
- Refresh at original configure/attachment/layout and after the original text-change callback. Active marked text is untouched. Manual text alignment continues through the existing styler and adapter. No storage/persistence API, text replacement, selection, focus, Undo, writer, engine, schema or source/anchor mutation is introduced.
- Numbered labels consume the same resolved paragraph direction. Context-free rows retain the original Anytype policy. Original marker/icon/color/size and callback ownership are retained.

Four product files change: two downstream RTL adapters and two narrow original-row hooks. The source lineage/classification is explicit in source-change-manifest.json. The standing authorization in AGENTS.md and the current user request authorize these focused original-editor hooks; older per-file approval rules are superseded. The upstream reference in the preserved audit is anyproto/anytype-swift d857b23ea540be33d6faab4f7a7a1a260ab578c1.

## Native checks prepared, not yet executed

Existing AnyTypeTests file now includes PinkhaParagraphContentDirectionTests: mountedContentMarkers(isRTL:) for both directions, emptyAndReusedContent(isRTL:) for both directions, explicitAlignmentAndComposition(). These are three methods and five parameter invocations. Geometry covers numbered, bullet, quote, checkbox and toggle using the original row and native UIWindow. Quote width/height/visibility assertions remain real checks, not an asserted fix. IME requires an actual marked range; focus failure cannot be counted as pass.

The prior physicalMarkerSide test changes its Hebrew-content expectation after switching the app to LTR because UI04 explicitly requires paragraph-owned direction. Its fixture now changes only the app container instead of overwriting every descendant's independent content direction. All old empty standalone marker/attachment tests remain intact. No timing threshold, failed assertion, prerequisite or source acceptance gate is weakened.

Suggested root filters in the existing AnyTypeTests scheme: PinkhaParagraphContentDirectionTests, PinkhaTextBlockLeadingMarkerAdapterTests, PinkhaTextBlockLeadingMarkerTests. Use the real application input set and retained SDK versions. Compilation, component acceptance, original-versus-Pinkha runtime, real editing preparation, UI4, physical iPad and full product acceptance remain distinct.

## Verification completed here

All six fetched preimage blobs were independently recomputed and match authenticated GitHub objects at dfed. Patch application/inversion and changed-path inventory are mechanical source checks only. Local Swift compiler unavailable; no grammar/typecheck/native PASS is inferred. No UI02 or HE18 reimplementation; shared policy and localization catalog are unchanged.

The Google sparse clone attempt timed out before a verified checkout and its follow-up connector reads failed. No clone retry, deletion or assumption of ownership completion was made. Source was prepared against exact GitHub blobs and published in an isolated normal branch so independent native work can continue.
