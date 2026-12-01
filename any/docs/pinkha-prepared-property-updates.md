# Prepared property-update HTTP contract

This opt-in migration route finalizes remapped object references after destination
object IDs have been reserved and committed. It uses the SDK's separately
versioned `pinkha-native-prepared-property-update-v1` contract.

Routes under `/v1/spaces/:spaceId/pinkha/migration`:

- GET `/property-update/capabilities`
- PUT `/intents/:intentId/property-update/prepare`
- GET `/intents/:intentId/property-update`
- POST `/intents/:intentId/property-update/commit`

Preparation uses the existing MigrationPrepareRequest envelope, with exact
base64-encoded source JSON and SHA256. The closed specification contains
`objectId`, `ownerId`, `patch`, `expectedApplySeq`. The sequence must come
from the ordinary native GET properties row in this exact durable store.
Duplicate/unknown/case-alias fields and lossy numbers are refused. On a known
intent, retain the original immutable body and sequence.

For a relation descriptor, values use in-space `any://<objectID>` references
inside an array. Typed/global object URIs and identity URIs are not relation
values. Descriptor validation occurs under actual native definition locks and
is repeated on status and commit. The adapter explicitly converts the durable
normalized JSON representation into fastjson values; direct Go scalar inputs
would otherwise be skipped by the ordinary HTTP descriptor validator.

Successful component qualification on 2026-11-24:

- Four new native methods: real cyclic references and SDK restarts; immutable
  intent/revision/scope refusals; modified/deleted terminal outcomes; and two
  actual SIGKILL processes before append and after a discarded native commit
  response. Repeated commit does not append or change the native row sequence.
- One new production-router method: real cyclic relations and readback, malformed
  descriptor refusal before reservation, exact retries, current descriptor
  invalidation and strict JSON refusal.
- The affected existing prepared-object restart/readback regression passed on
  unchanged shared primitive bytes.

Initial compile, native scope-admission and HTTP descriptor failures remain in
the evidence set. The successful assertions were preserved; only the diagnosed
implementation/diagnostic issues were corrected. See the adjacent qualification
manifest for original log hashes and source hashes.

This milestone does not include the future Swift adapter or Apple binary for
this new route. The separately frozen Apple candidate44cb tests full files,
definitions and atomic parts. Complete-Space semantic mapping, source/history
admission and physical-device acceptance require their own evidence.
