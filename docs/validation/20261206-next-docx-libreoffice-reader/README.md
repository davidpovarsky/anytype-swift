# Original complete DOCX: actual LibreOffice reader observation

The original adapter's unchanged 15,471-byte DOCX was opened and converted by the existing **LibreOfficeDev 26.8.0.0.alpha0** reader on workspace Linux on 2026-12-06. Both reader conversion and Poppler rendering exited **0** and their process groups closed. **Exact pointed-Hebrew Unicode copying failed. This is not full DOCX acceptance.**

## Source and input

Native controller source: `00f80e061142b704687f8002a278211a194edc48`. Analysis-only correction: `da206a01a0f0e492ea67cbbeb09dc962538f8630`. Product base: `e13181796c65e98bbfbe74c2d98a28544d8c9916`. The controller and witness are under `Tools/pinkha-docx-libreoffice-reader/`. No export writer, DOCX package part, text, style, image, note or link was changed.

Input SHA-256: `1a228908d6f96122621395e1d0b84447088b32d3e768567fa3cc914468563f6d`. All 12 original OPC file parts and five empty directory entries were checked. Original fixture: `testOriginalAdapterWritesCompleteUnchangedPackageAndNativeImages`, SHA-256 `947c513554cab6472502d80fb25d3f67de5b4a4b1439f1ea68adc474a2c020dc`.

## Observed result

The resulting PDF has one page and is 44,750 bytes, SHA-256 `5cf797fb73f3e99b602997d6a7274270e1b0e16544fc726ed503b991a6e91bcf`. A complete page render was visually inspected. The original Hebrew title, mixed body, bold underlined English link, emoji, one-cell table, body PNG, note reference and footnote JPEG appear. The source PNG (32×16) and JPEG (16×24) decode to the exact original RGBA pixels and are each drawn once. The external URI retains both query parameters. Actual internal annotations provide a forward note link and a return link.

The original pointed word `עִיּוּן` is absent as an exact Unicode sequence from extracted text. The Hebrew title, English, decomposed `é`, emoji and table text are present. An independent Poppler extraction of the same PDF also shows split Hebrew components and bidi controls. No normalization, hidden replacement text or looser copying criterion was introduced. Precise mixed-direction body layout, niqqud and copying remain unqualified.

The public JSON records eleven diagnostic predicates: nine true, two false. These are individual observations, not XCTest counts or a complete acceptance result.

## Retained controller history

R1 stopped before any reader native process because its preflight incorrectly assumed 12 ZIP entries rather than 12 file parts plus five empty directories. R2 corrected that inventory check and ran the actual reader and renderer. Its controller exited 2 on content checks while both native programs exited 0.

The R2 return-link detector only looked for a hotspot over the lower note digit and reported a false negative. Raw PDF annotation xref 30 covers the exact footnote JPEG beside that digit and targets the actual body callout. R3 corrected only that detector and reanalysed the same PDF bytes. **It did not replay conversion.** Both strict Unicode failures remain; every original R1/R2 receipt is retained.

## Evidence and remaining gates

Private custody packet: `pinkha-docx-libreoffice-reader-20261206.tar.gz`, **109,204 bytes**, SHA-256 `47da02a82fcf7d04587640e3a89ae6e771dcfe7f5ae770614cafc959fc563fef`. All 71 regular members (70 indexed payload members plus manifest) were verified locally and independently on the second host at 09:48:46 UTC. Manifest SHA-256: `6aa638bc6c4e2f019593a8428852e59d5eff38adf5cd74b5c92a76a8f4d533ad`. No cold-archive transfer is claimed. Inputs and installed reader bindings were unchanged after execution.

The packet retains actual PDF/PNG, both text extractors' output, exact program bindings, original input and fixture, admitted resource observation, both native phase receipts, closed process groups, three controller revisions and all failures. The public `actual-reader.json` binds their hashes without publishing private binaries.

Microsoft Word, complete App flow, iPhone/iPad readers and full Hebrew copying remain **NOT_RUN or OPEN**. The earlier installed QuickLook observation remains separately retained; this second reader does not erase its missing-footnote result.
