# Original PDF footnote reservation

Task: https://app.asana.com/0/0/1221201896290568

## Current status

Source preparation only. The page-reservation hypothesis is **not yet reproduced natively**. The original writer remains byte-identical to e09ab920 in this baseline. No compiler, native test, simulator or new cache operation has run for this scope.

The existing writer first measures all notes referenced by a full-height body page. It then shrinks the body and draws only notes actually referenced by that smaller body, without reclaiming space reserved for excluded later references. Valid anchor deferral is distinct from leaving earlier unreferenced paragraphs on the following page.

## Genuine baseline

Two methods cover a late long note and an early short note followed by a late long note. Each uses the original public exporter in LTR and RTL, modern and legacy modes. Four complete documents are retained per mode: same body with short notes, the exact prefix with only its own notes, a real continued long note alone, and the complete long-note document. The original controls prove fitting and legitimate deferral independently of the candidate.

Every original paragraph's tagged UTF8, every unique visible marker and its original order, actual page membership, finite selection geometry and distinct reciprocal links are retained. Reclaimed prefix geometry uses the existing 0.05-point bound against the complete original prefix control. No values will be fitted to a candidate result.

## Source boundary

Only Writer.render/page-plan logic may change in PinkhaPDFExport.swift. The new PinkhaPDFFootnoteReservationTests.swift and this documentation are owned by this scope. BoundedParagraph, CoreText font/drawing operations, LegacyStructure, ActualText, glyphs, CMaps, work-limit policy and all older controls are frozen.

Existing 804 exact UTF8 copy failures and 69 color assertion failures remain open. This scope cannot qualify full App, Word or other export formats. A fresh source/spec review and measured admission are required before the two-method baseline; the previous executed 38-member bundle remains preserved for root intake.
