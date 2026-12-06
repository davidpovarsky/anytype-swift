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
