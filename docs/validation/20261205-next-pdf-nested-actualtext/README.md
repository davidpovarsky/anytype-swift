# Native legacy CoreText local ActualText
Conversation conv-255b921ab603498188a57fe1ea49dfdb; worker agent-ebb7b5e133444fe2b05edab1e3730b6d.

## Original failure
The retained PRO-02 raw PDF 5d8fc60b12e9fa99de4872f5ff95b7d9da6e566f5d466f73cabe9e90d8d45f69 (82,190 bytes) belongs to the actual 95-input inline-fidelity control failure. Read-only decoding found an outer /P with MCID3 containing a local /Span whose only property is the UTF-16BE replacement e + combining acute. The old depth==0 guard rejected that genuine CoreText sequence. The original raw PDF, failure and hashes are retained unchanged on Mac2.

## Narrow source correction
The scanner admits one nested Span only inside an existing text MCID. Its dictionary must contain exactly one string ActualText and no MCID or other property. Figure owners cannot grant this text authority. Additional nesting, bare marks, unmatched closure, duplicate or new nested IDs, extra properties and images inside this local replacement remain rejected. The local Span never creates another structure-tree owner or parent entry. Drawing/content bytes, logical outer ActualText, pixel output and annotations are unchanged.

## Verification contract
Two new methods exercise actual native CoreText output and exact malformed-operator fixtures. The actual native fixture must prove it contains the same decomposed e-acute replacement; completion must retain all original bytes, exact outer logical text, pixels and native PDFKit extraction. Thirteen malformed nested sequences must throw. The four existing legacy structure/preservation methods will also run because their scanner gate changed. Image Figure Info-reference rejection will run once. All seven selected methods are NOT_RUN at this source commit.
