# Original DOCX property ordering

The original DOCX writer emitted the section footnote properties after page geometry, heading outline level before alignment, and several combined run properties out of the declared WordprocessingML sequence. This changes only the order of those existing elements. Their values, conditions, native content and relationships are retained.

The parent is the current owned DOCX continuation cda8a18d419e4baa81858de97a82ab71a7d16521. Its accepted image reuse, original provider bytes, ImageIO orientation/color guards, every drawing occurrence, footnote provenance, table geometry, copy fidelity and document completeness remain intact. No capture, PDFKit, provider or alternate exporter is edited.

## Exact source scope

- PinkhaDOCXExport.swift: four exact operations in parts(for:), Writer.paragraph and Writer.run.
- New PinkhaDOCXPropertyOrderingTests.swift: ten genuine methods using the original PinkhaDOCXExport.parts(for:), native snapshot types, real semantic footnote anchors and XMLParser.
- Existing PinkhaDOCXCalloutExportTests.swift: Root separately handed off one section golden literal. All ten methods, full document/provenance equality assertions and every other byte remain unchanged. The full historical original is retained.

Both fixtures are identical in the fixture-only baseline and candidate. The baseline changes only the new fixture and the exact existing golden literal; the candidate changes only the original writer. The old golden update follows Root authority09ec1bf97f06b30e9841cc6703dc023361eae63de5240d9d91c7de00c18a74bd, preserving the full-byte assertion.

## Meaningful regression coverage

The new methods check section page/footnote values; every heading level and explicit alignment; all32 original style combinations across English/Hebrew and color presence; exact Unicode, tabs and line breaks; overlapping styles, hyperlinks and original color precedence; real footnote references and body headings; real table cells, geometry and header shading; existing Callout/list/checkbox behavior; and the original invalid-heading refusal.

Their property-order oracle is the fixed official Microsoft Open-XML-SDK schema at commit431ab05cf160248cc3885a4a766026d4f8243792, file data/schemas/schemas_openxmlformats_org_wordprocessingml_2006_main.json. The complete retained schema SHA256 is b29e60a07afc3e0a4695eecca6c2a7a35070eb81f53a2f11033c6df6f946212b. The source contract records the exact ordered subsequences.

## Ownership and validation boundary

Task1221303547326484 retains original agent8af61/runf448 source ownership. Original audit b953 closed all2,540 observed groups and original GCP transports/controller. The two known dirty historical writers and408 unknown records remain owned or unknown; truncated discovery is not a global absence claim. Work is on the current isolated Git continuation only. Raw foreign/session evidence stays private.

Whole source inverses and complete byte conservation are source checks. All new Swift/Native methods and original App/Word/PDF/device acceptance are NOT_RUN. XML structure and source checks do not establish Word layout or full original App acceptance. Current source allowance is160MiB disk/256MiB RAM, Native0.
