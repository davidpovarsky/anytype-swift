# Native9 bounded readiness: actual refusal

The one authorized readiness job `job_1fd754b0c46c` ended before dispatcher entry. It ran from 2026-11-28 19:44:20.359007 UTC to 19:54:15.466415 UTC (595.11 seconds), returned exit 1, and exhausted its 120-sample budget.

| Observation | Bytes |
| --- | ---: |
| Required memory, including the existing 128 MiB reserve | 3,355,443,200 |
| Minimum observed | 2,292,543,488 |
| Maximum observed | 3,456,741,376 |
| Final sample | 2,758,721,536 |

Sample 22 was the only qualifying sample. The maximum consecutive count was one; the required count was three. No dispatcher or native controller was entered. The coordinator recorded zero created children and no runtime/build/cache outputs. Its same-PID isolation bootstrap and the transport's temporary script are separate from those outputs.

## Preserved evidence

The complete original stdout contains all 120 sample rows and the terminal refusal. The original tool response is retained verbatim. The extracted terminal file is exactly the final stdout JSON line, without re-encoding its fields. The earlier three refusals remain in the parent history.

The unexecuted first coordinator draft, its original plan, N's READY-flush deadline finding and exact correction, Root's one-shot grant, and N's final source peer are all retained. The current coordinator embeds the unchanged dispatcher a912 and native controller pin f4e0. No threshold, target selection, source input, or native policy was changed by the readiness loop.

## Scope

This packet records an actual readiness failure. Native117, Swift23, native64, C16 and Apple work received no execution credit. No automatic retry follows. The previous RAM custody remains standalone byte preservation, not an admitted restored compiler cache. Existing source-only records remain historical; OBSERVATION.json is the later actual result.

Only this new evidence directory is added to the existing owned branch. The publication proof records complete blob readback and parent-tree preservation.
