# Original checkbox state in DOCX — 2026-12-04

The original native export projection can now represent checked and unchecked task blocks. This leaf emits those states through standard Word structured document tags with the Office 2010 checkbox extension. It depends on the exact coordinated model and PDF leaves named in [qualification.json](qualification.json); all three leaves must be integrated together.

Each control contains exactly one visible character, ☑ or ☐, and the corresponding checked bit and explicit symbol definitions. IDs remain distinct across main-body and footnote controls. The following space, native text, rich-text spans, hyperlinks and semantic footnote references stay outside the control, so their original offsets and meaning are retained. Checking a task does not add strikethrough. A checkbox interrupts an ordered list. Additional namespaces and `mc:Ignorable` are emitted only when the snapshot contains a checkbox.

The representation follows the primary Microsoft specifications for [checkbox content](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-docx/3350cb64-931f-41f7-8824-f18b2568ce66), [state properties](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-docx/d4682d85-ae4d-48a7-8376-ec2448ae7e35), [symbols](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-docx/70732972-df74-479b-87bc-b401df8fb03c), and [extension compatibility](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-docx/a15c02c6-ea05-453e-9ec1-d13f04f015ad).

## Actual native evidence

Three new tests passed with zero failures at **2026-12-04 15:04:52 UTC**, through the unchanged original native document exporter and ZIPFoundation. All **88 inputs** stayed byte-identical during the run. This is an original exporter component graph with the coordinated changed sources, not a full current App build. No already accepted suite was replayed.

The five real DOCX archives cover both checkbox states in RTL and LTR, Hebrew niqqud, combining characters, emoji, XML-sensitive text, original bold/italic/underline/strike spans and external links; body and footnote controls with true footnote references and separate ordered-list instances; and an off→on→off cycle preserving every non-control part and exact native text. Each ZIP passed independent CRC/XML readback. The two actual off-state archives in this run also have the same SHA256; the tests require identical archive parts, not timestamp-independent ZIP reproducibility.

Two earlier fixture failures are retained. The first stopped before test execution because Swift 6 disallows the directory iterator in an async context. A synchronous read helper corrected that. The next executed three methods but failed to locate members because macOS temporary URLs had different symlink prefixes; relative paths now use normalized URL components. The original failing test sources and raw logs remain preserved. No product Writer change or assertion removal was needed. Artifact capture now precedes readback so later failures retain their actual output.

Independent source review confirmed the single-character content rule, explicit state, conditional namespace compatibility, unchanged original rich text and distinct control IDs.

## Custody and remaining gates

The closed 318,801-byte private source/receipt/artifact bundle has SHA256 `1e142771172685f5fdd6aa195ca2f23c369721f509393016122d6ba0497dc5da`. Two project hosts were read back and verified. The existing encrypted archive verified upload and an independent restore; an earlier quota failure is retained separately. Private infrastructure receipts remain outside this repository.

This qualifies the native DOCX exporter component. Word visual layout and interactive checkbox editing, the original App converter/runtime, real iPhone/iPad, SDK and release gates remain open. The coordinated native App adapter tests have not been presented as executed.
