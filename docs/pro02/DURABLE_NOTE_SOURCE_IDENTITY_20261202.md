# Original Anytype note source identity

## Scope and ownership

This source-only change is based on Anytype/Pinkha `78a9c52383823453c90c6f44e23e72e711cd7bfb`. It changes the original app `AnytypeTorahNotesService`, adds one pure PinkhaKit helper, and adds six focused helper methods (nine cases). No compiler or test was run by this source owner.

The native association repository, canonical codec, Unified Documents writer, original `T5NoteCreationFlow`, and original related-document service are unchanged. App and module `TorahEditorSession` remain owned by the consumer integration lane. The service resolver is injected by that lane using its existing shared registry and native source/account validator. This patch must be composed with that actual injection and the exact-source Kit API; the base's historical Kit pin alone does not contain that API.

## Persistent source policy

An Inspector selection ID is a UI/cache lifetime key. In the exact-source Inspector it includes the installation generation, so it cannot be the durable identity of an existing note.

New exact notes persist the original Core `TorahSourceReference.stableAssociation`, including provider, stable book, edition, profile, canonical address and actual section/line coordinates. Installation generation is deliberately excluded by that existing Core contract. Opening a new generation must first resolve the actual selected relationship reference through the same registry. The helper compares the returned source to every captured selection witness, including any specified generation, before deriving the persistent association. It never replaces a containing section/range's address with a guessed segment.

The versioned JSON envelope is stored in the original association item's existing `customMetadata["torahNoteSource"]`. `version = 1` distinguishes `exact` (Core association) from `unversioned` (the original T5 source). The origin link retains the actual native note object ID in `anytypeNoteObjectId`, with its original `anytype-note:<objectID>` canonical key. New writes do not persist `selection.id`.

Unknown versions, kinds, missing fields, contradictory fields, invalid source metadata, and a present malformed envelope fail closed. They never fall back to legacy matching. Core's byte-exact equality is retained for exact edition/source identity; no Unicode normalization, edition codec conversion or legacy upgrade is introduced.

## Existing unversioned notes

Old origin links contain an actual native note ID and `torahSelectionId`, but no truthful edition or generation. Their stored UI key is retained as historical metadata and is not parsed to invent a source.

An old link is shown only when the original note-side T5 association actually matches the selected relationship reference and provider. The origin object, note object and source association are read using the same native snapshot repository and actual space/object IDs. Such notes remain unversioned even when displayed from an exact-edition selection. The note DTO keeps the original `Anytype` tag and appends **Edition not recorded** (Hebrew: **מהדורה לא תועדה**). Existing labels, custom metadata and unknown fields are preserved; unrelated user tag fields are neither interpreted as authority nor rewritten.

New unbound selections use an explicit `unversioned` envelope. Unversioned notes may be displayed from different editions of the same original T5 reference, with that label. An exact note from another edition is not shown. An unbound selection is not silently upgraded to exact just because a caller supplied a source value.

## Original creation and unlink behavior

The service retains the original `T5NoteCreationFlow` instances in a dictionary keyed by the durable note source identity. Exact edition A, edition B and an unversioned source therefore have separate pending flows even though their original T5 reference keys are equal. A retry for A keeps A's actual original note object; it cannot adopt B's unfinished object. The original flow's create/write/recovery behavior, source-line attempt flag and authorization calls are unchanged. A same-identity creation that is already running is rejected instead of entering its flow twice.

Before linking a source or origin, the service reads the actual original associations. An already-compatible link is reused without overwriting user metadata. A coarse T5 collision containing another exact identity or an old unversioned source is refused instead of upgrading it. New writes use the original authorized `addAssociation` API, inspect its actual returned record, and recheck cancellation and native authorization after the await.

Unlink captures the exact origin association and only the note-side association IDs admitted for that note. It does not run a broad delete over every later source match. Retry state is retained in the original service while a partial operation remains: its own already-removed source links are accepted as absent, later-added links are excluded, and a changed captured record is refused. The origin is removed through the same original per-item native repository API. This is an in-memory continuation of an admitted unlink, not a new durable journal or a second writer.

## Resolver supplied by the app owner

```swift
typealias ResolveSource =
    @MainActor @Sendable (TorahInspectorSelection) async throws -> TorahSourceReference

init(
    spaceId: String,
    objectId: String,
    associations: any AnytypeTorahAssociationSnapshotRepository,
    resolveSource: ResolveSource? = nil
)
```

For an exact selection, the app resolver reads `selection.relationshipRef` with its existing registry, original consent/account/source witness and `fillInMissingSegments: false`. It supplies `expectedSource` only when that witness has the same actual canonical reference; otherwise the captured source remains `sourceContext`. It validates the original host before and after preparation/read. This patch does not provide a provider, perform an alternate content query or reconstruct provider fields. Missing resolver capability is explicit.

The service preserves its original write authorization before/after source resolution and at every native write boundary. The normal caller's cancellation and source lifetime guards remain required for reads and presentation.

## Focused controls and remaining gates

The new existing-target file is `Modules/PinkhaKit/Tests/PinkhaKitTests/Torah/TorahNoteSourceIdentityTests.swift`:

1. `generationChangesDoNotHideAnEditionButOtherSourcesRemainDistinct`: generation-independent keys, distinct edition/profile/book/address/unversioned identities, byte-exact edition distinctions and the original T5 coarse-key collision.
2. `selectedRelationshipRequiresARealResolvedAddressAndMatchingContext`: actual segment resolution, no resolver, wrong adjacent address/edition/profile/book/generation, exact section metadata and explicit unversioned behavior.
3. `exactAndLegacyNotesUseTheirOriginalBacklinksWithoutUpgradingLegacy`: actual legacy backlink requirement, exact-edition isolation, unversioned labeling input, no rewrite of user metadata.
4. `malformedOrFutureExactMetadataCannotFallBackToLegacy`: four malformed/unsupported payload cases at both origin and note-side boundaries.
5. `originalCreationRetryRefusesCoarseEditionCollisionsAndPreservesMetadata`: original T5 link admission rejects edition and legacy collisions while preserving existing fields.
6. `admittedUnlinkCannotBroadenOrEraseChangedRecordsOnRetry`: captured-only unlink, retry after own removal, changed-record refusal and duplicate-ID refusal.

All **six methods / nine cases are NOT_RUN** in this source handoff. They exercise the changed pure admission policy, not a fake native note store. The original T5 flow tests already cover its retained object and partial-write behavior; they were not copied or rerun. Actual app service compilation, injected resolver integration and native note creation/open/unlink still require the parent's admitted native/app gate.

The original repository explicitly remains the single-active-writer track with per-document queueing and native readback. This patch does not add a compare-and-swap API for captured association records, a cross-document transaction, multi-client synchronization, durable process-crash recovery, or stronger uncertain-write receipts. Concurrent native mutation beyond that original boundary and the experimental `PinkhaAnyIntegration.AnyTorahNotesService` remain with the original document/G3 owner. A source-only helper pass must not be reported as their acceptance.

For qualification, use the same original PinkhaKit package and its existing `TORAH_INSPECTOR_KIT_ROOT` override pointing at the parent's verified exact-source Kit checkout (source `ff570c4719a5f5609d3116f58e69502e33676f46` or its byte-identical published composition), plus the parent's admitted original shared reader dependency. No package pins or test harness are changed here. Final dependency integration and release remain PRO-03-owned.

## Native compile correction — 2026-12-02

The parent's first combined Native attempt used public source `773305353b9c523c1d30afd32aa39823c0a3d772`. It compiled production sources but stopped before executing any tests: three new `#require` expressions in this helper test file omitted the inner `try` for `identity.match`. The retained failure log SHA-256 is `3f421ed9716eb2bcc22e70efdd7c9849985c65119623365c4ccc1630d03e0935`.

This isolated successor adds only those three inner `try` expressions, preserving every assertion, fixture and all six methods / nine cases. The production source is unchanged. The existing inventory now records the corrected test bytes and this receipt. No Swift, compiler, resolver or Native command was run by this correction's author; the corrected cohort remains **NOT_RUN** pending the parent's next admission.
