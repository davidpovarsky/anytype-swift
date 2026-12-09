# Original DOCX quote fixture correction R2

The original writer d4197e8e remains byte-identical. This immutable successor corrects one source-only fixture assertion identified by Engine: the document contains a table plus a divider, so a document-wide w:bottom query also sees the table border and table-cell margin.

The same eight-method fixture is installed in both original baseline and candidate. Its sole change scopes the count to w:bottom within w:pBdr. Existing actual table checks and every other fixture byte remain unchanged. The full reverse operation reproduces exact edce69b1. No Swift or Native test was run, so the finding is not reported as an observed test failure.

The baseline starts from original 8eee; candidate changes only the original writer to unchanged d419. All 38 prior export methods and the 50 full original input bodies remain protected. Original R1 product372beef3/docs9c33/readback12725 and every actual publication receipt remain intact. Original native quote/OOXML provenance is reused byte-for-byte.

The original source peer continues on this isolated correction. No new Mac observation, owner release, Native reservation, target or exporter is introduced. Word border joining, wrapping and visual geometry remain unqualified.
