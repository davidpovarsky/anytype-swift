# Structural paragraph style display DATA v1

Status: **NATIVE SELECTED 3 PASS** on exact source
`fe19b86dadaa3c5f118476a82b88affcd486b4cb` (base
`088f1f67c064cd0218b6490150ad098628f802ce`). The separate Host source is
`be156f4144d41abda9602de7fdc23f4046cda530` (base
`8b1f9e68c911bfefac38cafb729dee2066f33b43`); its Apple result is not included
in this native receipt. Earlier accepted cohorts retain their original inputs.
No existing peer, seed, reducer or keyboard cohort was rerun in this selection.

## Additive wire data

Each native current-read block adds two fields. The outer structural service v2,
grammar, signed frontier, projection digest and capability gates are unchanged.

| Field | Meaning |
| --- | --- |
| `StyleProjectionContract` | Exact `pinkha-structural-paragraph-style-v1` display-data discriminator. |
| `Style` | A complete bounded compatible JSON object, or explicit JSON `null` when that presentation is unavailable. The field is never omitted by this producer. |

The native publisher reads the **current** `CanonicalContent` using the original
`anyenc.Parser`, `Object.Visit` and `FastJson(...).MarshalTo(nil)` helpers. It
does not decode anyenc in Swift or replace native serialization. Only the three
existing shared keys are projected: `pinkhaWritingDirection`,
`pinkhaTextAlignment`, and `pinkhaAlignmentWasExplicit`. An object must have at
most three unique keys, string fields must be valid UTF-8 of at most 64 bytes,
and the explicit-alignment value must be a native boolean. The complete JSON
projection is bounded to 1,024 bytes. Unknown/duplicate keys, unsupported value
types or an exceeded display bound produce `null`; no field is silently dropped.

An explicitly observed native absent or empty style produces `{}`. Native
absent-versus-empty remains preserved in `CanonicalContent`. A missing wire
field, a missing/unknown contract, or `null` never means an observed empty style.
Canonical hash/identity/shape/codec corruption remains a typed read failure.

`CanonicalContent` and its existing digest are unchanged and remain the sole
lossless content representation. They retain every unsupported field. The new
style observation is not a native row, write payload, new revision, ACK, writer
lease, authority transition or feature grant. The original response bound is
unchanged, and every returned style byte slice is owned.

## Host consumer

`AnyStructuralBlock.paragraphStyle` is a computed optional value implemented in
the new `AnyStructuralParagraphStyle.swift` file. It requires a paragraph, the
exact discriminator and the entire known-key JSON object. Values are decoded
with the original public `AnyWritingDirection` and `AnyTextAlignment` enums and
the original `AnyJSON` boolean value. Unknown enum strings remain unsupported.
The returned value preserves the complete projected object as `original`.

This DATA result does not assert that an editor can represent every direction
or edit the paragraph. A renderer must separately check its original text codec,
markup, block, alignment/direction and native keyboard compatibility. Existing
`AnyStructuralEditorContract.swift` and `supportsPlainKeyboard` are unchanged.
Consumers retain the entire original read/canonical content for unsupported
cells; they must not fabricate `_ver`, an `AnyEditorBlock`, or a style write.

## New focused selections

Native source adds only current-read publication/DTO copying and new tests:

```text
TestStructuralParagraphStyleDisplayProjectionBoundsAndCorruption
TestStructuralParagraphStyleReadUsesCurrentNativeContent
TestStructuralParagraphStylePublicWireOwnsObjectAndNull
```

The first method checks the new display admission, including UTF-8/escaped-byte
bounds and separation of unsupported style from corrupt canonical input. The
second uses the original signed native tree, activation/epoch, protected
prepared group and current read; it verifies a later style change is observed
without changing ordinary seed rows or creating writes during a read. The
third verifies the original Space DTO copy owns the new bytes and emits actual
JSON objects/null rather than base64 strings or an omitted field.

Host selections are the two methods in `AnyStructuralParagraphStyleTests`:

```text
testCompleteNativeParagraphStylesUseOriginalEnumsAndRetainInput
testMissingUnsupportedAndInvalidStyleProjectionNeverDefaultsToEmpty
```

These are DATA decoder tests, not native authentication or mounted renderer
acceptance. The parent reviews both immutable sources before selected dispatch;
the original Apple runner owner schedules Swift compilation/tests. Native
`runtimeQualified` and `keyboardActivated` remain unchanged. No UI, forced RTL,
physical-device or three-application acceptance is inferred from this extension.

## Provenance and rollback

The native seam is limited to the Object current-read DTO/helper, its owned
Space conversion and the public block DATA fields. The canonical seed reader,
materializer, reducer, keyboard proposal, signed write formats, journal and
capacity/ACL fences are untouched. The original anyenc dependency remains
`github.com/anyproto/any-store/v2 v2.5.0`.

The Host seam consists only of a new extension, its new focused tests and this
contract. Reverting these isolated commits removes the optional display fields
and consumer while leaving all original canonical documents, identities and
native receipts intact. Older native reads remain usable as retained data, with
this new paragraph-style projection explicitly unavailable.

## Exact native qualification

[NATIVE_QUALIFICATION.json](NATIVE_QUALIFICATION.json) records the three selected
methods and the complete retained evidence index. R2 ended
2026-12-02T00:25:22.554547Z with exit 0; the Object package took 0.438 seconds
and SpaceImpl 0.121 seconds. Controller wall time, including dependency
compilation after the canonical derivative cache was observed absent, was
236.848 seconds. The input's full native source manifest, HEAD and tracked bytes
remained unchanged.

R1 was a preparation refusal and executed no tests: optional module-graph
inspection added only checksum entries in the worktree's original go.work.sum.
Its complete before/after/diff and failure receipt are retained. After exact
restoration of that controller-confirmed delta, R2 reused the recorded module
graph and the original root workspace, dependency requirements and toolchain.
No alternative module, source codec or synthetic passing envelope was used.

This receipt proves the new native DATA seam only. The original real peer test
compares complete public read fields, so the added style fields invalidate reuse
of that test as qualification for this combined revision. The joined candidate
will receive exactly one affected peer selection and a separate receipt; the
prior peer result remains attached to its original source.
