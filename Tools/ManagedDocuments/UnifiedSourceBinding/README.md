# Native source binding: exact preview source and qualification evidence

This packet belongs to PRO-02 and the additive source contract described in
`Modules/UnifiedDocumentsSDK/SOURCE_BINDING.md`. Source-v1 remains capability
gated while the final Apple runtime and consumer integration are unfinished.
The ordinary signed creation-v2 path and the encrypted Anytype path remain
separate. This packet does not turn local adoption into a remote or batch ACK.

## Reproducible inputs

`native-source-preview.patch` is the complete binary-safe Git difference from
the retained native d5279d963e2ae43d554956981fd7e484e19bdfe4 baseline to the
explicit native preview head recorded in `manifest.json`. The native repository
is separate from the Swift repository. Apply only to that exact native baseline
in an isolated checkout. No old Lib or generated ABI is substituted.

`source-wire-vectors.json` was emitted by the actual original SDK package,
using NewIdentity, NativeRoot and NewBinding. The Swift contract compares exact
UTF-8 JSON bytes, hashes, UUID bits, previous references and canonically equivalent
but byte-distinct source IDs. The first standalone fixture attempt failed before
execution because NativeRoot was absent; its raw failure is retained alongside
the successful original-package producer and is not counted as qualification.

`native-evidence.zip` retains exact raw logs and start/result inputs, including
the two failed first attempts and their corrections. `manifest.json` lists
each member's original location, size and SHA256. The separate actual asset-peer
test source is retained as an exact test-only input.

## Qualified cohorts, with their original source pins

- Deterministic source peers: one new journey, 3.11 seconds at b0a31e1d.
  Two original SDK owners use the same account and independent devices/DBs;
  offline matching imports converge, divergent imports remain conflicts,
  original signed receipts recover on the other peer and after DB reopen.
  Fresh same-content adoption is durable local readback with no fabricated CID.
- Embedded/mobile HTTP: one new journey, 0.78 seconds at a21ad090.
  Exact original token and account/run binding, strict source intent, actual
  lost HTTP ACK, original recovery, shared identity/read/list/text/history,
  foreign-account refusal and structural identity survival.
  The initial fixture used the desktop gateway; the corrected command uses
  `-tags=mobile` and the original403 behavior without changing authentication.
- Source assets on actual peers: one new journey, 21.25 seconds at46fa9115.
  Exact4MiB P2P transfer, cold offline reopen, exact original replay, no duplicate,
  conflicting ID refusal, retired owner refusal, preserved structure and
  prospective capacity refusal. The first run exposed a closed original object
  handle; the fix adopts the original bounded reacquisition seam for ErrClosed
  only, with complete authority checks on each acquisition.
- Existing native, Notebook49, and unchanged Swift cohorts were not replayed.

No row above claims acceptance of another source pin or of a whole application.
The further source-asset HTTP surface, merged offline-history overflow,
Swift source/queue/opaque workspace and genuine EditorPage renderer each have
their own ongoing qualification. Read current receipts rather than treating this
preview as an enabled capability.

## Security and semantic boundaries

The native root alone is not authority: original signed bootstrap and historical
and current ACL are mandatory. Account, network, Space and all original source
key bytes are preserved. Workspace IDs are opaque data, never URL components or
replacement display names. A source operation's full batch hash is retained even
when only one source item is projected; the importer must prove every item and
attachment before acknowledging its original batch.

Capacity errors preserve the original operation and earlier receipts. A later
stage refusal does not roll back an earlier successful stage. Writes and recovery
must retain their original proof limits; identity-only read handling for large
merged histories must not fabricate a current revision, complete projection or
ACK. Unsupported rich content and opaque Annotation/Hanlin envelopes are
preserved; they cannot be flattened or silently omitted.

Full three-application acceptance and distribution remain owned by PRO-03.
No release merge or real-user migration is performed by this packet.

## Successor source-v1 candidate

See [SourceV1Candidate](SourceV1Candidate/README.md) for the subsequent frozen
native source, additive capability fields and new source/asset/Swift evidence.
This earlier preview and its original hashes remain unchanged in this directory.
