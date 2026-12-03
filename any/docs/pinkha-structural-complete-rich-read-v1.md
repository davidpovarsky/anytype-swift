# Complete rich read v1

This opt-in native observation exposes the eight existing complete-rich style
keys from the same actual complete snapshot. It does not change the original
paragraph-style grammar, complete Window DTO, mutation contracts or activation.

`POST /v1/pinkha/bound/spaces/:spaceId/objects/:objectId/structural/complete-rich/read`
uses the original bound account/run/Space/Object transport and strict JSON
decoder. All three case-sensitive request keys are required:

```json
{"Contract":"pinkha-structural-editor-complete-rich-read-v1","ObjectID":"native-object-id","EpochCID":""}
```

An empty epoch uses the original locked sole-active-epoch discovery. A nonempty
epoch must match the native snapshot. Null, omitted, duplicate and unknown keys
are refused by the original decoder.

The response has exactly `Contract`, `StyleContract`, `Window` and `Styles`.
`Contract` is `pinkha-structural-editor-complete-rich-read-v1`; `StyleContract` is
`pinkha-structural-rich-style-v1`. `Window` is the unchanged original
`TorahQuoteAssociationRead`, obtained exactly once through the original object
service, Store and signed ACL/current-frontier/complete-effect read fences.

Every `Styles` row has `BlockID`, `Type`, `ContentSHA256`, `Supported` and `Style`.
Rows have exactly the same count and order as `Window.Editor.Blocks`. Native
validates canonical ID, type and SHA before projection. Zero rows serialize as
`[]`. For a supported kind, an absent or empty style serializes as `{}` and
`Supported=true`. No omitted key receives an invented default.

| Key | Native type and bound | Allowed block type |
| --- | --- | --- |
| level | Integer 1 through 6 | heading |
| ordered | Boolean | list_item |
| number | Integer 1 through 2147483647 | list_item |
| checked | Boolean | check_list_item |
| lang | UTF-8 string, at most 64 bytes, no NUL | code |
| pinkhaWritingDirection | natural, leftToRight, rightToLeft | All seven supported types |
| pinkhaTextAlignment | natural, left, center, right, justified | All seven supported types |
| pinkhaAlignmentWasExplicit | Boolean | All seven supported types |

Supported types are paragraph, heading, list_item, check_list_item, quote, code
and divider. A type-specific key on another kind, unknown key, invalid known
value, non-object style or unsupported block kind makes the entire typed style
unavailable: `Supported=false, Style=null`. No known subset hides unknown data.
The original Window and all opaque canonical bytes remain present and unchanged.
Corrupt canonical data or mismatched identity/hash is an error, not an empty
fallback. Original read validation remains authoritative and may reject malformed
data before the optional projector runs.

Only scalar known fields are converted to JSON after native type and size checks.
The original row-byte bound applies; typed style has at most eight keys and 1024
JSON bytes. The existing c13 write predicates define compatible values. There is
no UIKit anyenc decoder, parallel store, journal, reducer or formatter.

The three additive capability fields are `completeRichReadContract`,
`completeRichStyleContract` and `completeRichReadServiceAvailable`. Interface
availability grants no mutation, Apple artifact, runtime or UI acceptance; all
existing activation/runtime flags remain false.

The wrapper introduces no operation ID, private journal, signed record or writer
lease. The unchanged original read can refresh its derived projection cache;
this is not a claim of zero physical SQLite writes.

Focused checks cover typed heading/list/check/code values, absent/unknown styles,
opaque canonical preservation, corruption and strict HTTP shape. One original
creation-v2 Store fixture supplies an actual heading insertion and the new read;
an optional test-only exclusive export retains its exact native response for
Swift decoding. This does not repeat the c13 rich lifecycle or qualify Apple,
UIKit, semantic-marker editing, table/assets/relations editing or activation.
