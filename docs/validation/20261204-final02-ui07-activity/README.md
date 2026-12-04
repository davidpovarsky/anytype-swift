# UI07 — original Chat Activity sheet accessibility

This leaf changes one original product file with three additive SwiftUI modifiers:

- The existing overflow Menu uses the existing `Loc.more` accessible name (More / עוד).
- The existing activity run title is a VoiceOver heading.
- Decorative status glyphs are hidden from accessibility while their existing localized status Text remains in the original combined call row.

The visible original sheet, typography, layout, buttons, menu action, activity controller, per-run announcements, user text and copy-as-JSON implementation are unchanged. No replacement view or editor is introduced.

## Original evidence and accepted localization

The exact mapping JSON is `rtl-audit/Pinkha_Anytype_Audit_2026-11-30.json`, SHA256 `bbf2481532738f9184cad2c460c1e04ab8cc6c0452cdd1709fcae00a92d8de90`. Its UI-07 finding is SOURCE_FIXED_RUNTIME_PENDING and explicitly requires real Activity messages, %@/%d, plurals, VoiceOver and bidi. This leaf does not close that runtime gate.

The complete Workspace catalogue remains byte-identical to accepted source `202d977d536f23aa90cf691c530ec26b510570cd`, blob `88765ebbd7b5f66cbfa3746235c5d7922c73fb36`. All616 Hebrew keys, the18 Activity entries,23 text forms and15 placeholders were read and preserved. HE18 is not implemented again. The existing generated accessor is untouched.

## Source validation

Protected baseline586c98, fresh official upstream7f4faf14 and current shared3b0111ed all contain the same original sheet blob09ec669f. Three exact inverse replacements restore all4375 original bytes. The candidate is4515 bytes, blobdb9e372e, with3 added and0 removed lines. See source-proof.json and localization-source-proof.json.

No mirror-of-implementation test was added for these three reversible modifiers. No native build, resolver, simulated AX tree, synthesized screenshot or substitute component was used as acceptance.

## Actual App acceptance handoff

Reuse the original `AnyTypeTests/ChatActivity/ChatActivityTextTests.swift` (unchanged bloba90723a5): typingLabels, runLine, runLineCountsActivitiesWhenMixed, missingTextReadsTyping, callStatusLabels, announcesFinishAndFailureOnly and accessibilityLabelSpeaksTheGlyph. Its existing literal assertions are English and must not be presented as a Hebrew runtime test.

Within the real Chat Activity sheet in the accepted current App, observe the existing UI-07 requirements in Hebrew and English, including %@/%d, plurals and mixed user names/text. In the changed surface, verify the title is reachable as a heading; the overflow Menu is named More/עוד and still opens the original Copy as JSON action; each call's localized status is spoken without decorative asset names or duplicate glyph meaning. Raw tool names, metadata previews and copied JSON must stay unchanged. Verify existing terminal announcements once per run through the real controller. These checks remain NOT_RUN in this leaf.

No second build or resolver was started; the root conversation owns the current original App and UI acceptance.

## Integration

Apply the single guarded product path against preimage09ec669f. Append the one guarded source-map row from source-map-operation.json and append UPSTREAM_EXCEPTION_APPEND.md to the existing register while preserving every concurrent row/history. This leaf does not overwrite the whole map/register.

Before publication, shared head was re-read at `b843d8e5d95603e060c621065b41a34adc58a6f9`; the original sheet and source-map preimages still matched. The code leaf is based on that current shared commit, with no other product paths changed.
