# DOCX source preservation — original encoder

## Scope and source

Base: `bc3d434e4a5fe8041a3249207cc9e314810c15c4`.
Branch: `pinkha/completion-docx-preservation-20261204`.
Asana: https://app.asana.com/0/0/1221155803265703 .
Root journal: https://app.asana.com/0/0/1221170360846664 .

Only the original `PinkhaDOCXExport.swift` and two existing export test files changed. The app's original `PinkhaNativeDocumentExporter`, snapshot, footnote projection, formatter, PDF renderer, source associations, storage, package manifests, dependency pins, UI and source-refactor map are unchanged.

The previous encoder filtered XML 1.0 disallowed Unicode scalars out of native body text, real footnotes, titles and source metadata. It could return a successful but truncated DOCX. Legal CR was also normalized in text; literal tab/LF/CR in XML attributes lost their exact values.

The original XML encoder now throws the existing `PinkhaDocumentExportError.invalidSnapshot` for unrepresentable scalars, propagating through its existing writer. It retains exactly the original allowed scalar ranges. Legal tab, LF and CR use character references after ordinary XML escaping. The original WordprocessingML tab and break elements remain. Native source data is never rewritten.

Primary specification: https://www.w3.org/TR/xml/#charsets and https://www.w3.org/TR/xml/#AVNormalize . XML's allowed scalar production and attribute/line-ending rules explain the separate rejection and preservation tests. Valid nonprinting characters are not rejected merely because they are invisible.

## Actual native before and after

The existing component acceptance setup was reused with a new isolated source/build directory:
`/Users/m1/builds/pinkha-completion-export-f3d749a0/docx-preservation`.

The harness builds seven actual original PinkhaKit source files, the unchanged native app export adapter, the original pinned TorahInspectorCore and ZIPFoundation sources, and the two existing test files. It does not replace the exporter or ZIP implementation. All seven product inputs plus the native adapter were independently matched to base Git bytes. Fifty-six input files are hashed in each manifest. The only changed input between the red and green native runs is the original DOCX encoder; tests and dependencies are identical.

Explicit toolchain: Xcode 27.2 (27B52), Apple Swift 6.4.2 (swiftlang-6.4.2.1.9, clang-2100.4.1.1), arm64 macOS 27.0 target. `DEVELOPER_DIR=/Applications/Xcode_27.2.app/Contents/Developer`. Raw XCTest timestamps use the Mac host's timezone; receipt timestamps are UTC.

| Run | UTC | Real result |
| --- | --- | --- |
| Original encoder `bfce657cbe9130d7c8c54381b72050032802f3d6` | 04:52:25–04:52:46 | Build succeeded; 4 methods, 9 expected assertion failures; exit 1 |
| Fixed encoder `89d9669ac765e4a29963d8f28a7b8359a4508097` | 04:55:14–04:55:19 | Same 4 methods; zero failures; exit 0 |

Both runs use the exact same filter:
`(PinkhaAuthoringExportTests/testDOCXXML|PinkhaNativeDocumentExporterTests/testNativeDOCXXML)`.

The three core methods independently establish:

- Explicit rejection of five separate original snapshot cases: body U+000B, real anchored footnote U+0000, title U+FFFE, source canonical ID U+001F, and source label U+FFFF.
- Exact UTF-8 round-trip of legal Hebrew, niqqud, emoji, tab/CR/LF, U+0085, RTL controls and BOM through the original DOCX XML and Foundation XMLParser.
- Exact Hebrew and English metadata attribute tab/CR/LF round-trip, separately from invalid-scalar rejection, with the original association payload unchanged.

The native method calls the actual app adapter and original ZIPFoundation. The original run returned a successful DOCX after dropping U+000B; the fixed run throws the existing error, leaves the snapshot byte-identical, returns no successful artifact, and removes its temporary export directory.

The original truncated artifact is retained as failure evidence, not a deliverable:
`artifacts/baseline-truncated.docx`, 8,951 bytes,
SHA256 `edec856216ef016ed1838b52c7738773e720bc80a41ea49cfc1216ccd44d40c3`.
Independent ZIP/XML readback yields `שימור תוכןלפניאחרי`; the original vertical tab is absent.
This records the data-loss defect in an actual archive.

## Receipts and limits

- Baseline log SHA256: `0a610bf69605c9bb732e60da07f2a16d2e3fb057d65d478fdcbecc804ac2e1fd`.
- Final log SHA256: `72b3df2998be1e909692485b528fe3d161bc31e9afa9fe1b3f249d316f6ea8bb`.
- Baseline input manifest SHA256: `8375e8e636d897b3373ad686cbb6b9437f3a3596c234c2b6bb83c3b829318006`.
- Final input manifest SHA256: `b26f46e6f57d5f1e9d8413053e03637861fd62c80ba3238a39feb127ca61c544`.
- Original dependency pins: TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`; ZIPFoundation `02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0`.
- Native preflight had 65.7 GB free and an unrelated Hanlin build. Private source and build cache were used, with two compiler jobs. Other jobs were preserved.
- Initial preflight aborted before staging because its command filter matched its own Python argv. A later read-only provenance check used a wrong adapter path and failed before producing its receipt; exact Git path discovery corrected it. These operational errors are recorded separately and are not test outcomes.
- The original accepted test methods remain byte-identical. R7/R16/R17/R18/R19, formatter combinations, previous actual valid DOCX/PDF and original 30-marker PDFKit case were not replayed.
- This is focused original-component acceptance, not a full PinkhaKit/App build, native document storage, device UX, TestFlight or end-to-end release claim. Existing CI remains a separate gate.
- The original PDFKit mixed-identifier selectable-text failure is still open and untouched. These DOCX results do not resolve it.

Current file-level ownership was checked against Asana, canonical Heartbeat (sessions sorted by at), actual clean FINAL04/FINAL02 linked source and live processes. Explicit original FINAL04 handoff—not report age—supported the isolated scope; root reserved this encoder and its two existing tests.

## Existing automatic CI #77 — full result retained

After publication, the existing workflow ran on source `21678e808f5db659603abf039cdb3ff979288c34`: [Pinkha Tests #77](https://github.com/davidpovarsky/anytype-swift/actions/runs/47270507040), job `144831698584`. It built the actual full PinkhaKit target with Xcode **26.4.1 / Swift 6.3.1**, then **FAILED**. No rerun was requested.

All three new DOCX methods passed in that full target. The existing DOCX footnote/rich-run/RTL case and all four formatter methods also passed, including the real provider fixture table and DOCX parts. Actual resource registration therefore succeeded for these cases.

The full XCTest result was **89 methods, 3 failures (2 unexpected)**:

1. The existing selectable Hebrew PDF test threw `exportFailed` at the original PDF renderer's line37.
2. The existing 30-marker footnote continuation PDF test threw the same error before reaching its extraction assertions.
3. The existing shared-codec vector artifact test required an explicit owned output path that this CI environment did not provide.

After XCTest, the separate Swift Testing helper exited with **signal10**. Its completed test count is not established. This is recorded independently from the three XCTest failures; the full suite is not green.

The unchanged original PDF source uses `#if compiler(>=6.4)` for the macOS27 structure-element API. This run's Swift6.3.1 therefore compiles its legacy `CGPDFContextBeginTag` fallback. Line37 requires a resolved `StructTreeRoot.ParentTree` dictionary. The log proves that guard failed, but contains no generated PDF artifact to distinguish absent from unresolved structure. No PDF renderer file or assertion was changed, and no duplicate PDF suite was run. The original Mac2 mixed-identifier extraction defect remains separately open.

Raw job log, exact workflow/job responses, minimal affected-test excerpts and the source-based assessment are retained in `ci-77/`. This evidence-only successor changes no CI configuration; the existing workflow's path filters exclude `docs/acceptance/**`, so it does not request another build.
