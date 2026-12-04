# Optional loaded-source text differences — implementation

Asana: `1221180249548307` (IDEA09).
Source base: qualified comparison identity `071cad7bc91a8f28839991f76b5d30b7e1640d0e`.

## User behavior and exact scope

The existing two-pane reader gains an optional per-segment text-difference marker, an explicit count of differing **loaded segments**, and Next difference navigation through the existing scroll IDs. Both texts, edition titles, source references and license labels remain in their original panes. This is a literal text comparison at segment granularity; it does not claim semantic, word-level, whole-chapter or whole-book comparison.

Pairing requires exact UTF8 provider, original stable book, canonical range, profile/generation/range context, and unique matching ordered canonical segment IDs. Missing original provenance, unequal structures, duplicate/ambiguous IDs, missing segment text and known unequal actual languages produce an explicit unavailable state. Original source IDs and text are never normalized or rewritten. Canonically equivalent but byte-distinct IDs that collide in the existing String scroll bindings are refused instead of merged.

## Original retained-excerpt metadata

Actual source inspection found that the original `PinkhaCollectedSource.capturedDocument` supplies an empty language and no actualLanguage. IDEA09 has no known-language prerequisite. The approved display policy therefore allows exact-aligned literal text when language is unspecified and visibly says **שפת המקור לא צוינה**. It does not claim verified same-language text.

Language is never inferred from script, direction, a title, opaque edition identity or raw provider data. Original Transfer, capturedDocument, provider and metadata contracts remain unchanged. The genuine original capturedDocument path is included in a new regression using the two retained original edition fixtures, with its missing language values unchanged.

## Lifetime and cost

The View uses a transient presentation cache keyed by the existing exact pane inputs and both retry generations. Beginning a read retires old results; current-pair lookup hides stale results even before the new task starts. A retired request cannot publish. Failed/cancelled reads never restore earlier markers. After either original guarded pane load completes, the View derives a result only from both currently matched, non-loading documents, using the current pair. This also handles an unchanged pane finishing after the other pane changes.

Comparison runs only after the user enables marking, and at most once for the accepted pair until a read/retry invalidates it. Row markers and Next difference use the cached projection; scrolling does not rebuild the text comparison. Existing source-input validation remains authoritative. Turning marking off and on reuses a still-current result.

## Preservation

Only the existing Comparison View plus a new Core projection/presentation file and new focused test file change. Original Pane/repository/request coalescing, retained-text/selection rules, capture/metadata models, native source producer and the original open-source function remain unchanged. Consumer lifecycle calls are additive to the existing guarded load methods. No new provider call, store, index, export, retention permission or source authority is introduced.

The original fixtures remain byte-exact:
- `PinkhaSefariaGenesis126Miqra20261204.json`: `d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114`.
- `PinkhaSefariaGenesis126Taamei20261204.json`: `f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f`.

Their actual full documents and original capturedDocument projections are reused for new display assertions; no provider call or original accepted method is replayed. Additional synthetic DTO controls test incompatible inputs and ordering, and are not presented as provider observations.

## Qualification cutoff

Source implementation only: **native seven-method run NOT_RUN**; App syntax NOT_RUN. Prepared methods cover the real two editions, equal loaded text, actual retained excerpt/unspecified language, incompatible source/language, ordered/ambiguous/missing segments, exact UTF8/niqqud and next-target wrapping, and pair/retry/retirement lifecycle.

Mounted iPhone/iPad controls, VoiceOver, visual rotation/scroll behavior, current native owner, whole App and release acceptance remain open. Component assertions and grammar parsing cannot close these gates.
