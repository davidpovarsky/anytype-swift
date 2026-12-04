# Original inline Unicode projection: bounded source-unchanged result

Task: https://app.asana.com/0/1219604672449660/1221158167721833

The published original parser at `4c013701230c446d4ab5c2753d73c5472e07c154` remains byte-for-byte unchanged (product blob `e143497cb6e2d4be6500ceb646f898126bdf6d6a`). This continuation checked whether repeated UTF-16 length queries in the existing emitter caused a material synchronous delay for a bounded long Unicode literal. The 7,867-byte fixture completed projection in **0.027630874996248167 seconds**. No meaningful stall was reproduced at this bound, so there is no additional product correction or stress extension.

## Native observation

Only the new `unicodeLongLiteralAndNestedStylesKeepExactRanges` method was selected. It contains a Hebrew/niqqud/emoji prefix, nested bold and italic, an escaped literal and a URL suffix. Assertions retain exact source/display UTF-8, contiguous nonempty UTF-16 runs, total displayed length, mapped source selections, nested traits and link identity. The previous two accepted methods are byte-identical and were not rerun.

The first native invocation (`job_f8313db3638f`, 07:33:13–07:33:19 UTC) failed at test compilation because the new fixture-size `#require` assertion lacked `try`. Actual exit 1 and its raw log remain in `baseline-*`; no test execution or product failure is attributed to that attempt.

The corrected invocation (`job_875c762c0008`, 07:36:05–07:36:12 UTC) added only that missing `try` to the new test. Actual exit 0, one new method passed in 0.039 seconds. Its literal source manifest, command, process, binary and raw log are retained in `baseline-r2-*`. This is a single bounded diagnostic observation, not a statistical performance benchmark or a timing-based pass threshold.

## Source and dependency custody

- Branch: `codex/pinkha-completion-inline-unicode-20261204`; parent: `4c013701230c446d4ab5c2753d73c5472e07c154`.
- Only the existing Host test file gains one method. There is no production source, manifest, lock, dependency, SDK pin, public API or UI change.
- All 568 original source/resource inputs, the original lock, and the exact original Kit fc4 / swift-crypto / swift-asn1 checkouts remained stable across each invocation.
- Corrected test SHA256: `9de628213e455b052320c67059242c23eb6d20ff05dcd451b0e592f12a92f8d6`.
- Product SHA256: `3f91327d64fbf12ad6a71284d942efd24a55ce215520ff48ea9a6601ecc5d545`.
- Raw successful log SHA256: `e9b01158e235da74e9ed7b2275eda97748f23f10147bb33a23a01c96f5c61024`.
- Existing dependency custody is referenced by hash; its accepted manifest is not duplicated.
- Removing only the new method restores the entire previous test file exactly. `source-invariants.json` records that check.

Fresh 07:30 Asana/Heartbeat, actual Google FINAL04 and Mac FINAL02 source/status, native process and capacity checks preceded this scoped claim. The actual synchronous AnyNativeEditor caller and AnyUI alias remain read-only and excluded, as do original writers, Journal/recovery, AnyApplicationSession, SDK/native producer and root's shared integration/PDF/source map.

This result closes only the bounded diagnostic. It does not establish a further performance fix, full editor/App acceptance, live Heart persistence, candidate CI, SDK or TestFlight success. Parent parser intake and broader gates remain open.
