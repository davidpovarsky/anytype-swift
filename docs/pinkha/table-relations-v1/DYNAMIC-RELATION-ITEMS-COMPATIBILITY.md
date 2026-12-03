# Dynamic relation Items compatibility v1

This is the explicit source compatibility addendum to the published `pinkha-structural-relation-value-v1` proposal (caea581e83ae08d81dbf48b8cf3d45f0081a6e57b77e44cde6adfca4d800666b). It changes one eligibility case; all request/response keys, routes, contracts, journal grammar, limits and false capability flags remain unchanged.

## Original native representation

The original SDK `internal/spaceimpl/types.go` (38,048 bytes, SHA-256 a666d6cc42bdd2deced0a4bf3b3a684128231d073a77798f9ee43f67c3060ff6) does not write `PropertyDraft.Items` in `propertyDefPayload` and does not restore it in `decodePropertyDef`. A real dynamic Array property with the relation descriptor therefore has `PropertyDef.Items == nil`; its complete JSON has `"Items":null`. The new capture must preserve that actual definition, including the null, rather than manufacture a string-items schema.

## Narrow eligibility

The original locked native `definitionKind` must first establish a current type or collection owner with matching ID and Space and no tombstone. The original `staticOwnerKind` must be empty, and that exact owner must be present in the original ordered locked dependency set, for a null Items to be eligible. Reserved or registered owners do not satisfy this dynamic discriminator.

The effective predicate is:

```text
Items present: Items.Kind must be String.
Items absent: the original native locked dynamic-definition discriminator must be true.
```

Array kind, synced scope and the original relation descriptor remain mandatory in both cases. The discriminator is private native state; it is never a wire Boolean, supplied Comparison field, inferred ID prefix, caller assertion or durable authority token. Registered definitions with null Items continue to refuse. Present non-string Items continue to refuse for both dynamic and registered definitions.

The compiled original ANY descriptor validator still checks the full descriptor and every value through the original fastjson array, string, bare-any URI and cardinality checks. Accepting null Items as input to that pure value validator does not grant write authority; the native locked predicate remains mandatory.

## Capture, reservation and replay

Capture retains the actual full PropertyDef JSON/hash, current object-row hash, selected value bytes/presence and exact locked definition heads. An unappended operation repeats the original current owner/membership/definition checks and compares the entire captured state. No definition field is synthesized or rewritten. Stored exact status/replay continues through the retained original record before current definition resolution; the null is part of its immutable intent fingerprint.

The generic post-activation property-write refusal, original ordered locks, shared Store/journal/worker, current ACL checks, signed objects DataVersion, full future complete fold, source-v1 final witness and limits are unchanged. This addendum does not promise target liveness, cross-object atomicity, definition editing, Apple/UI qualification or activation.

## Focused verification boundary

The first four new relation selectors passed before this correction. The first actual Store selector refused both root kinds at capture because of the original null Items; its full source and output remain retained. The correction is checked with the changed eligibility cases, the affected original descriptor wrapper, and the previously failing actual Store cases. No earlier passing lifecycle or broad SDK suite is replayed.
