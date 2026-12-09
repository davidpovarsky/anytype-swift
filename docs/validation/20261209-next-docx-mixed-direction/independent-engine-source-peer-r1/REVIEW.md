# Independent review of the original DOCX mixed-direction change

**Disposition: SOURCE_CLEAR_PENDING_ORIGINAL_NATIVE_AND_WORD_ACCEPTANCE.** No actionable product-source correction was found. This is an independent source review by the original Engine worker; the PDF producer remains the sole writer.

## Reviewed scope and identity

The review covers the complete original and candidate PinkhaDOCXExport writer, both identical baseline/candidate fixtures, all ten existing property-ordering methods, nine new mixed-direction methods, the original Callout fixture and all 26 protected artifacts. It independently fetched all 13 published source/evidence bodies (316,993 bytes), the two complete parent bodies, and the final public-readback body. The first mechanical checker completed successfully without a runtime or source-test rerun.

The normal lineage is 9dea70bb → 2bd7197c (fixture baseline) → 60f1fb67 (writer-only candidate) → 6e0e35d0 (safe docs) → 4b210a70 (readback leaf). The candidate writer is e3a189d7; existing fixture effd2b10; new fixture f3dc7a5d. Three full inverse chains reconstruct the originals, including the complete newly added fixture. Eight existing methods are byte-identical; the other two retain all original inputs and assertions while correcting the mixed-run direction expectation.

## Source conclusion

The original writer unconditionally attached w:rtl whenever its unchanged Hebrew detector matched. The candidate retains that detector and omits only the run override if the same complete run contains a Unicode character with Bidi_Class=L. It neither splits nor reorders text. The primary contract and Foundation/ICU API basis are recorded in the final JSON with official URLs.

Omitting the property is appropriate here because the exporter's complete style tree does not set an inherited w:rtl. Paragraph bidi and alignment remain separate. Both ordinary and complex-script bold/italic variants, fonts and sizes remain paired, and Hebrew language metadata is retained. The original UTF-16 segmentation, links, colors, footnote placement, table/callout geometry, canonical citation payloads and XML escaping remain outside the sole changed block.

The tests use the real PinkhaDOCXExport.parts entry point and original snapshot/anchor types. They inspect complete original output through XMLParser. Coverage includes Latin, Greek, Cyrillic, CJK and supplementary LTR characters; pure Hebrew and niqqud; weak/neutral text; explicit direction controls; rich code traits; UTF-16 style/link/color boundaries; real footnotes; title/table/callout output; canonical source payloads; and all content in 512 paragraphs. The original no-Callout full-byte golden contains LTR-only text and remains applicable unchanged. Existing text-color RTL assertions apply to pure-Hebrew spans whose original mark boundaries isolate English.

## Performance and acceptance limits

The added query is one fixed Unicode-property search only for Hebrew-containing runs. It adds a scan and Foundation/ICU setup cost per such run. There is no data-dependent pattern, nested quantifier, all-spans rescan, added cache, or new retained document copy. Source analysis supports linear scanning in total run length, with per-run overhead; actual throughput and allocation cost were not measured. The 512-paragraph fixture verifies content, not latency.

All 19 changed/new fixture methods remain NOT_RUN in this review. Swift compilation, original Native execution, Word visual/layout behavior, mounted App capture, PDF, device and TestFlight are unqualified. No baseline outcome is predicted. The historical frozen DOCX20 controls, original producer ownership, physical worktrees, unknown owners and source limits remain unchanged.

Only the six safe peer deliverables named in DELIVERY_R1.json may be published. The complete fresh authority/API packet and raw public-response transport are retained privately on GCP. No Mac command, test, Native phase, original source edit or ownership release occurred.
