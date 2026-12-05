# Native legacy CoreText local ActualText
Conversation conv-255b921ab603498188a57fe1ea49dfdb; worker agent-ebb7b5e133444fe2b05edab1e3730b6d.

## Original failure
The retained PRO-02 raw PDF 5d8fc60b12e9fa99de4872f5ff95b7d9da6e566f5d466f73cabe9e90d8d45f69 (82,190 bytes) belongs to the actual 95-input inline-fidelity control failure. Read-only decoding found an outer /P with MCID3 containing a local /Span whose only property is the UTF-16BE replacement e + combining acute. The old depth==0 guard rejected that genuine CoreText sequence. The original raw PDF, failure and hashes are retained unchanged on Mac2.

## Narrow source correction
The scanner admits one nested Span only inside an existing text MCID. Its dictionary must contain exactly one string ActualText and no MCID or other property. Figure owners cannot grant this text authority. Additional nesting, bare marks, unmatched closure, duplicate or new nested IDs, extra properties and images inside this local replacement remain rejected. The local Span never creates another structure-tree owner or parent entry. Drawing/content bytes, logical outer ActualText, pixel output and annotations are unchanged.

## Verification contract
Two new methods exercise actual native CoreText output and exact malformed-operator fixtures. The actual native fixture must prove it contains the same decomposed e-acute replacement; completion must retain all original bytes, exact outer logical text, pixels and native PDFKit extraction. Thirteen malformed nested sequences must throw. The four existing legacy structure/preservation methods will also run because their scanner gate changed. Image Figure Info-reference rejection will run once. All seven selected methods are NOT_RUN at this source commit.

## Actual native R4

At source12d81b69c5e3a220274699e75c5aab3f5801d00f, Mac2/Xcode27.2 original package executed all seven selected methods:7PASS,0FAIL,0unexpected. All221package inputs were unchanged; original Kitfc4 checkout was independently read back clean. Native CoreText did emit precisely the expected decomposed replacement. Its exact drawing bytes, raster pixels, PDFKit extraction and outer UTF8 stayed unchanged. All thirteen malformed nested cases, old legacy negative cases and the new still-referenced Info xref hole were rejected. The original modern fixture stayed byte-identical. LogSHA2561cda20206c30c6faad4aa7d8cf63f267bcc509a39c72cace5dcfe3fe1d9feb36.

The native runner's selectedClass label incorrectly retained the image-class name; the explicit regex command and original test log show the exact seven selected methods. The raw result is preserved with this correction noted in the public receipt. No general mixed-copy or foreground-color acceptance is inferred.

The closed packet retains every R1–R4 failure/result/log, all221current source inputs, native PDF artifacts and the original historical failure PDF. Its303regular/302indexed members were independently re-read against the manifest after packing. The packet and hashes are in delivery-receipt.json; the parent handles the existing archive/intake workflow.
