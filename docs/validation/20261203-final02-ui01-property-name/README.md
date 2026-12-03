# FINAL02 UI01 original property-name alignment

## Source scope

The original `PropertyBlockView` already places its 40-percent name column on
the semantic leading side. Its private `AnytypeLabel` uses
`UIKitAnytypeText`, whose paragraph alignment is explicitly `.left`. This
retains left-aligned glyphs inside the mirrored RTL name column, matching the
specific UI01 symptom in the existing 2026-11-30 audit.

Only the native name label receives semantic-leading alignment. It is reapplied
after normal/deleted attributed-text updates and during layout, including live
direction changes. No property data, action, value renderer, column, width,
spacing, global font helper or document paragraph alignment is changed.

The complete current preimage at 10ddb2d, protected baseline 586c98b and original
upstream 7f4faf1 is the same blob:
`9d7ecfe9d35aefc2da79251283daf6e002c59ad3`.
Its SHA-256 is
`f0b0026b65259ddc2c02f79c1bd029e7fec01ed5731a811d4907357265c6a49c`.
The retained `PropertyBlockView.before.swift` and `source-inverse.json`
reconstruct the complete preimage from the 15-line additive change.

## Original-App test selection

Target `AnytypeTests`, suite `PropertyBlockNameAlignmentTests`:

- `originalColumnsAndNameLeading(isRTL:)`: two cases, LTR and RTL.
- `reuseAndDirectionChangesKeepNameAligned()`: one case.

The two methods / three cases exercise the real original row and all real
collaborators. The first iterates original native English/Hebrew names, mixed
values, nil/empty values, read-only metadata, multi-tag and URL value formats at
320, 400 and 640 points. It observes the native name UILabel's paragraph style
and actual glyph raster margins, and checks the unchanged 40-percent/12-point
row geometry. The second checks attribution replacement, reuse, deleted names
and direction changes with and without a new configuration.

The raster is produced by the actual UILabel's `drawText(in:)`, with its
original font and attributed text, then examined for semantic-leading ink.
No golden image is fabricated, no screenshot acceptance is inferred and no
private UIKit API is used. The leading margin must be smaller than the opposite
margin; no arbitrary pixel tolerance or new product acceptance threshold is added.

## Execution status and retained obligations

**NOT_RUN**: new three native cases, current original App screenshot parity,
all eight iPhone/iPad × Hebrew/English × light/dark cells, physical devices and
full Properties/VoiceOver/Dynamic Type acceptance. Existing old audit photos are
historical evidence only.

The complete PropertyBlockView dependency closure includes original SwiftUI
property renderers, Services markup and font resources. A substituted closure
would not qualify this row. FINAL02's existing original App runner owns actual
execution; the RTL child reviewed this limitation and is not duplicating a build.

Existing accepted UI02/HE18 source and all earlier Properties tests are retained.
This source correction does not relabel C14, migration, quote Undo, persistence
or full sheet UI gates. Source inverse verification is provenance only.
