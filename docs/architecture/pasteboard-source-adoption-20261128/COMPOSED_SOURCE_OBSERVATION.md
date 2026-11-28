# Explicit current source composition

The source observation now distinguishes the historical Wave 1 record from the
current source projection consumed by the unchanged native ABI donor reader.
The historical document and validator remain byte-identical, as do all 17
original SDK execution driver bodies and the policy pinned to dce7e7b7.

## Records and chain

`historical_wave1_product` is the complete original observation of the 19 Swift
files from 75a98ba98d6455eefc2c98113fa744b0f3c2e7bf to
7e03c5b264b23e0afe3ffa5e83ecfb5cc8dc7fb4. `wave3_pasteboard_product` is the
separately admitted one-file observation from that reviewed source to
d6090c03b9ac4e5760941e34f4c04478db4ae59f through its exact parent
1be970356c655bcef3688ddf1d129d5029bbc533.

`wave1_product` now has the new schema
`anytype.original-wave1-pasteboard-composed-source/1`. Its actual base is
75a98ba, its reviewed source and trees are d609, and its changed paths are the
exact complete 20-file Git delta. The `segments` array preserves both complete
observations without changing their source identities, schema, tree identities,
document digests, path lists or acceptance scope. `adoption_chain` identifies
both original source documents and their fixed SHA-256 digests. The composed
record does not reuse the historical schema or assign a single historical
document digest to the new composition.

All runtime, saved-body focus and historical byte checks still consume the
original Wave 1 observation. Composition occurs only after those checks and
the exact current product tree check. It independently rejoins each segment to
its fixed actual Git trees and validates the full base-to-successor path delta.

## Every downstream consumer

A whole-repository Git search at d43c820eab7fb76bd40737acae1e85cfdecd0355 found
one production reader of the exported `wave1_product` observation:
`Tools/OriginalEditor/donor_abi_input.py`, in `verify`, reads the base source,
source-only scope, exact reviewed Swift base/current trees, and changed paths.
Its bytes remain pinned at
7f0e2bf498facabfd28a5e889c5a8476fe340a79e5c3538af989c7be1da11aff.
Other matches are the native-files exporter, profile binding names, Wave 1 and
Wave 3 control scripts, and historical source-provenance documentation.

## Causal controls

The controls extract and execute the exact unchanged donor source predicate
from its pinned AST. The historical-only projection fails on the actual d609
Anytype/Sources tree; the explicit composition passes the same predicate.
Changed segment identities, document hashes, trees, paths or acceptance claims
are rejected by composition. The original donor predicate also rejects a wrong
current tree, a non-Swift delta and an attempted native-acceptance claim.
The original 25 source-integrity controls remain, including the actual wrong
Git product commit and an identical-product-tree commit with wrong ancestry.
No compiler, native test or SDK acceptance is supplied by these controls.
