# Native PDF checkbox export

The original PDF Writer now preserves native checked and unchecked task state as selectable `☑` and `☐` glyphs. The prefix is layout only; source text, semantic anchors and inline style ranges remain unchanged. A checked value does not add strikethrough. Original CoreText paragraph shaping and CoreGraphics output remain the rendering path.

## Coordinated source

This PDF leaf starts from `dd19435a2dde55a10188a3ed2af12498fb7f6bdc`, including the qualified reciprocal footnote links and unchanged original strikethrough geometry. It depends on the coordinated additive `PinkhaAuthoringBlockStyle.checkbox(Bool)` model and DOCX switch, supplied by their respective owners. The exact four source identities and test identity are in [qualification.json](qualification.json). These dependencies must be integrated together; this leaf is not a standalone build of the pre-checkbox enum.

No experimental heading-outline code is included.

## Actual native qualification

Only the two new PDF methods were selected in the retained original authoring component graph, using Xcode 27.2 / Swift 6.4.2 on macOS 27 with one build job.

- The unchanged `dd19435` Writer reproduced the missing state: **2 tests, 24 failures**, with four actual PDF artifacts retained.
- Changing only the PDF Writer to SHA-256 `9f1834ca8a1989596d5cf9fc9cb3948dd8cf4bdae19e5708c2d8ade1075505b6` produced **2 tests, 0 failures** at **2026-12-04 14:55:43 UTC**.
- All **86 input hashes** remained stable within each run. Comparing the two runs changes exactly one input, the PDF Writer. The coordinated model, DOCX Writer and new test source are identical between the failing and passing runs.
- Raw failing log: `bed13527d08ca45eaac8dde5649a2d9eb09bdbc1dfb34ab24708d710a3e40fa6`.
- Raw passing log: `818d4b7e345bd4c0a3813385007440a222a679bdcdc9850cf6a7c41c3e3de1dd`.

The first method produces a one-page document with both checkbox states in RTL and LTR paragraphs, Hebrew niqqud, English, emoji and four original rich-text hyperlinks. Actual PDFKit glyph searches and selections verify the state and leading-edge position of every checkbox. Native annotation selections retain each source word and exclude the layout prefix. Full original source text and inline styles are unchanged.

The second method produces a five-page document with a long checkbox paragraph, two semantic source anchors, two checkbox footnote bodies and 45 continued note paragraphs. Both modern and forced legacy rendering preserve all five state glyphs, the final source word, four reciprocal native footnote destinations and the sole source URL. The later note resolves on a continuation page. Every original semantic mark and inline style is unchanged.

Both methods inspect the actual CoreGraphics structure tree, original logical `ActualText`, every page's `StructParents` row, and each populated ParentTree entry's owning page and MCID. Visual readback of the rich modern PDF confirms distinct empty/checked boxes, correct RTL/LTR placement, preserved niqqud and emoji, and no implicit strikethrough.

## Boundaries

This proves the coordinated PDF component behavior. The native application converter, original editor UI, iPhone/iPad, SDK, whole application and release gates remain separate.

The existing mixed Hebrew/Latin/numeric PDFKit continuation-copy failure is still open. Heading-outline navigation remains an unpublished failed experiment with its exact candidate and failed evidence preserved privately. These unrelated acceptance conditions were not weakened or relabelled.

Raw source snapshots, logs and PDFs remain in the private development evidence custody. Public metadata in this directory identifies the exact tested bytes without publishing private infrastructure data.
