# Durable prepared property updates

Contract: `pinkha-native-prepared-property-update-v1`.

This is the second phase for migrating cyclic references between ordinary
objects. Create all destination objects through the prepared-object contract
first. Read each actual destination property row and its positive native
`_applySeq`, remap source references to the reserved destination IDs, and bind
the complete update to a new immutable plan/entity intent.

`space.PreparedPropertyUpdateService` is an optional interface on
`Space.Objects()`. It provides capabilities, prepare, status and commit.
The specification is exactly `objectId`, `ownerId`, `patch`,
`expectedApplySeq`. An operation contains 1–128 non-null synced SET fields.
The ordinary object's native type, collection membership, property definitions,
scope, kind and current writer are checked while the corresponding native trees
are locked. The universal `any` property owner is permitted; definition carrier
owners and changes to `any.type`, `any.collections` or `any.template` are
excluded. This does not change ordinary object creation's metatype/From guards.

Preparation checks the original native sequence, signs one exact encrypted
native change, and checkpoints its bytes, original CID, target row ID, native
dependency heads, normalized specification and source digest in the durable
native ledger. It does not append the change. Commit uses that original signed
change. It never chooses a replacement CID or refreshes the caller's sequence.
A retry first reconciles that exact CID before considering stale preconditions.

Receipts use kind `propertyUpdate`, stage `properties-prepared` or `complete`,
and exactly one `recordIDs` entry equal to the existing target object ID.
A complete receipt is valid only while requested field values and their native
field versions match the original change and current definitions still accept
them. Later updates to unrelated fields/owners may advance the global row
sequence without invalidating this field-scoped receipt. Obsolete, modified and
deleted observations are retained durably. Restoring an old value or definition
cannot revive a terminal intent; retries never overwrite or recreate it.

The optional pure validator is called under current native locks on preparation,
status and commit. It must perform no I/O, SDK calls or mutation. Any's HTTP
adapter normalizes the exact patch into the ordinary descriptor validator's
fastjson representation before invoking that validator. Native membership,
scope, kind, revision and signed current-writer checks always run even when
the application callback is absent.

Limits: normalized/source specification 256 KiB each, raw native change 512 KiB,
payload 256 KiB, exact safe JSON numbers, no unsets, local/account fields,
membership edits, definition edits, caller DAG bytes or template copies.
No complete source census, history replay, physical-device result or network
synchronization claim follows from this destination component contract.
