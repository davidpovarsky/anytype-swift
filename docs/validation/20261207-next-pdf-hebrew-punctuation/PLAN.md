# Hebrew punctuation: original document baseline

Status: **source written; native execution has not run**. Task: [1221241402258076](https://app.asana.com/0/0/1221241402258076).

The qualified base is `cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011`. This branch adds one fixture and this documentation directory. The original Writer, PDF helper and every existing test remain unchanged.

## What the two methods exercise

The fixture sends real `PinkhaDocumentExportSnapshot` values through the original `PinkhaPDFExport.data` entry point:

1. A full body document containing the target paragraph, a genuine 32×16 PNG, an original semantic footnote reference, an external URL, following text and its real note.
2. A canonical two-column table containing the target cell, an explicit blank cell, a following text cell and an absent cell, followed by the same genuine image/reference/body/note controls.

Each method contains five Unicode cases in both modern and legacy tagging modes. Each genuine short export runs before the corresponding long export. The complete intended baseline contains **20 short controls and 20 long outcomes**. A thrown short premise is retained, its corresponding long attempt is skipped, and the fixed attempt-count assertion fails; it cannot become successful long-export credit.

The five new scalars are U+05BE, U+05C0, U+05C3, U+05F3 and U+05F4. Each case has only one of these scalars. Its remaining source uses the original Hebrew letters, attached marks, ordinary spaces and periods. No reference digit, URL or additional attribute is placed in the long target. Actual links, the note prefix and the image are separate original blocks.

`input-matrix.json` contains every complete short and long target string, exact UTF-8 hash/byte count, UTF-16 length, every punctuation offset and original LF binding. `document-inputs-r1.json` freezes the original block IDs, real semantic anchor/range, URL/range/styles, canonical table membership and exact expected document/tagged-text hashes.

## Baseline truth

The source-level hypothesis is narrow: the unchanged b670 Writer rejects the five scalars in its bounded admission path **when the original default whole-paragraph constructor returns nil**. This has **not yet been reproduced natively** for these inputs.

The diagnostic paragraph uses the original Helvetica 12-point zero-traits factory/fallback, all seven original right-to-left/right-aligned 12/8/3 settings, actual block indentation/RTL metadata and the separately attributed LF without a synthetic foreground. It records the actual default constructor result. Long nil is never asserted. The real full exporter makes its own original constructor call.

Every long export is expected to succeed as a product requirement. Actual errors and successes are retained separately. If the original constructor accepts a case, the fixture does not manufacture a refusal or reinterpret success as use of the bounded path. No production change, reference capture or native attempt is authorized by this source plan.

## Fidelity controls and limits

The complete tagged ActualText is compared as exact UTF-8 in actual traversal order. Table rows/cells, the explicit blank versus absent cell and the Figure's exact placement in the tagged sequence are checked. A deliberately changed cell text remains a negative witness for the table checker.

Native PDFKit markers bind the original body reference and root-note number to their actual source lines. Two distinct annotations must have exactly the reciprocal endpoint edges `[[0,1],[1,0]]`. A self-link or crossed endpoint cannot satisfy the check. The original URL bytes remain exact.

All target native lines between the actual unique start/end markers are retained with raw native text and finite page geometry. Same-page line overlap and body/note overlap are rejected. The original pointed-word count and geometry are retained. The genuine PNG is located through actual PDF raster pixels, with the original independent 10×10 row-orientation control and fixed original edge bounds. These controls do not establish a full punctuation glyph or painting oracle.

Raw PDFKit text is retained without normalization. **Strict copy804, color69, full App and whole-PDF glyph/RGBA fidelity remain OPEN.** No original whole-context capture is present. A later original reference, if needed, requires a separate frozen source and finite allocation.

## Existing controls

All **76 existing inputs** retain their complete original bytes and dispositions:

| Family | Inputs | Disposition retained |
|---|---:|---|
| Older negative methods | 26 | Actual default-whole acceptance with bounded count zero, or actual original refusal |
| Styled controls | 25 | 16 unsupported, 4 consumed canonical integer controls, 5 original 9.5-point positive comparisons |
| Numbered-root controls | 25 | Every original input and its actual whole/default/refusal distinction unchanged |

The two qualified numbered-root document methods, original immutable reference files and previous native evidence also remain unchanged. The exact per-file/method mapping is copied byte-for-byte in `preserved-control-mapping-r1.json`.

The current Writer remains SHA256 `b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1`; the PDF helper remains `ba33efc5b61977fbfd9bde9fc615a7d0e959cc4d39420de882a5892b5f19eb68`.

## Next finite phase

`native-baseline-plan-r1.json` is a **proposal**, not an executable grant. It selects exactly the two new methods in the full original PinkhaKit package with the original 417-file Kit dependency. It proposes one Mac1 Catalyst phase, one job, no simulator, existing finite resolve/test limits and a separately admitted private source/cache path.

The exact new source tree, complete input count, live/sealed previous 38-product identities, current owners/resources, locks and final controller/spec/transport hashes must be frozen and reviewed before dispatch. All current and future peer allocations must be counted by the original canonical reader. No retry or hidden native phase is implied.

A small retained lexical checker diagnostic concerned two legitimate nested functions both named `children`; restricting that checker to class/file scope passed without a source edit. Neither check invoked a Swift compiler or provided typecheck/runtime credit.
