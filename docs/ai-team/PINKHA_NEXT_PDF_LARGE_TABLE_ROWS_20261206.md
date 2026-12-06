# Original oversized PDF table rows — active qualification

Conversation: conv-255b921ab603498188a57fe1ea49dfdb
Agent: agent-ebb7b5e133444fe2b05edab1e3730b6d
Asana: https://app.asana.com/0/1219604672449660/1221196454382816

## Source and ownership

This branch descends from qualified 5380ec83f4948eade265b09c421f93fd5c2f6f4a with only independently accepted PDF reference-index production 6fb7eff50dac25f98125470592e07a52a6c80b19 and original fixture 1a534d6b6d14b8edbf3fdee0bbbcdad7a4d049c2 transplanted. No unqualified color ancestry is included. Original upstream develop was observed as 7f4faf14b1d14274564a182c223d408527ce028f on 2026-12-06. The edited writer, tests and runner are downstream-owned PinkhaKit files.

## Product requirement

The original writer currently refuses a valid native table row taller than a printable page. The new feature will continue that same original row across pages, preserving complete source cells, original identity, native paragraph context, sparse columns, reciprocal notes and structure ownership.

The new fixture requires full long body rows, an actual long note-table row and complete fitting-row output controls for modern and legacy PDF. Native structure/text/raster/link signature helpers are copied unchanged from the accepted inline-output fixture. Only the old valid 80-paragraph refusal case will be replaced after feature qualification, with stronger positive complete-content assertions. Its fitting-note and deferred-note assertions stay intact.

## Status

Baseline fixture source prepared; native tests NOT_RUN. The production writer is the accepted baseline. No claim of completion, PDF color acceptance, general mixed-direction copy acceptance, full App or device acceptance is made.

## Actual baseline and first implementation

R1 (5236d636, Mac1/Xcode27.0): actual new3 failed. Both long valid rows hit the original fresh-page refusal; the small control exposed a new-fixture column/block identifier collision. The strict original table validator was retained.

R2 (f79841ea): only the corrected small control was run, actual1 PASS at 2026-12-06T00:21:12Z. Only test metadata column IDs changed. Both long fixtures and every assertion remain unchanged. Full modern output signature3697e888d87bf9f7bd6dcfc0d81d0e461cfdd4ed06de3b162914036faf9c79da and legacy signaturee00eedb276b9b09b75845d0c15ea6844cf67d340432d638e14b8d662c1146892 cover all raster bytes, selected text, structure and annotation geometry. 241 original package inputs remained stable, exact Kitfc4 clean. Both phases retain all source/dependency inputs and actual test bundles before cache reuse.

The production delta now shares original complete-paragraph cell typesetters across strictly advancing layout fragments. It retains original table/row IDs and modern cell ownership across pages. Each reference is attached only to the fragment containing the actual marker offset. Rows that fit a fresh page return the original layout object. No glyph ordering, color, image or legacy-parser change is included.

Candidate native3 is NOT_RUN. The old explicit 80-paragraph refusal test remains unchanged until this feature passes its full positive assertions.

## Actual candidate qualification

Native R5 at64cbb64d passed all4 methods at00:27:20 UTC, Mac1/Xcode27.0,241stableinputs/417exactKitfc4files. LogSHA4d57639124208620de3645059c2c59bba4bafed51c04651ad2a988e03ae60310. Body row6pages, note-table4pages and singleRTLparagraph3pages are complete in both modern andlegacy output; paired raster hashes match acrossboth tag paths. Full fitting-control signatures are byte-exact R2. All frozen source inputs and actual native bundles are retained.

The original80paragraph refusal block is now replaced by stronger whole-source paragraph/niqqud uniqueness, selected bounds, finite ordered pages and original identity assertions. Its preceding fitting and deferred-note assertions and original ParentTree/MCID verifier are unchanged. Only the method name additionally reflects the newpositivebehavior. Focused native qualification of this updatedoriginalmethod is pending. One exact fragment-boundary marker case is also beingadded following independentparentreview. No furtherproductionedit accompanies either.
