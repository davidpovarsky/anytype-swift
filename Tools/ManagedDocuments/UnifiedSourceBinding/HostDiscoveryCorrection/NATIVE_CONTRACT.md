# Managed source documents v1

This is the native API reference for `pinkha-managed-source-document-v1`, the explicit server-readable source-document class `itorah-managed-source-document-v1`. It uses the original Anytype native object tree, signed changes, editor records, asset records, ACL, and database. The existing signed-root creation-v2 contract and encrypted Anytype path retain their own verifiers.

Hosts must obtain explicit consent for server-readable managed content and use the shared native session owner. Runtime capability discovery and host integration determine whether this experimental class is available. The existence of this reference is not a host activation or distribution approval.

## Identity and authority

A `ManagedSourceKey` has four exact UTF-8 strings:

| Field | Meaning |
| --- | --- |
| `providerId` | The shared provider contract selected by the hosts. |
| `workspaceId` | The existing shared workspace identity. |
| `sourceNamespace` | The original external source namespace. |
| `sourceId` | The original external source identifier, byte for byte. |

The actual native signing account, original network ID and Space ID are added by the native owner. The original `DeriveObjectTreeRoot` derives one immutable native root from these values. A logical UUIDv8 and the initial native editor record ID are derived from the same domain-separated identity digest. Content, operation ID, timestamp, device identity, process identity and acknowledgement policy are not identity inputs.

The derived root is unsigned. It is not an authorship or authorization proof. Inspection requires the complete original bootstrap/projection pair signed by the bound importing account, historical native ACL authority for its changes, and current authority. A foreign writer cannot claim this identity by copying root metadata or trace strings. The loaded account, network and Space must agree with the root; an arbitrary caller-supplied UUID cannot replace that binding.

Native source strings are not trimmed, normalized or case-folded. Each source/scope string and operation ID is bounded to 8,192 UTF-8 bytes; the canonical encoded root is bounded to 65,536 bytes. This preserves identifiers containing Hebrew and other exact Unicode sequences.

## Native API

The public `github.com/anyproto/any-sync-sdk/space` package exposes:

```go
CommitManagedSource(ctx, nativeSpace, ManagedSourceInput) (ManagedSourceResult, error)
RecoverManagedSource(ctx, nativeSpace, ManagedSourceInput) (ManagedSourceResult, error)
ResolveManagedSource(ctx, nativeSpace, ManagedSourceKey) (ManagedSourceResult, error)
InspectManagedSource(ctx, nativeSpace, nativeObjectID) (ManagedSourceResult, error)
```

The native Space and session are borrowed from the existing owner. Hosts must not create another engine or document database to implement these operations.

### Input

`ManagedSourceInput` contains:

- `source`: the original `ManagedSourceKey`.
- `operationId`: the durable, opaque original operation identifier.
- `payloadHash`: the SHA-256 hash of the complete host operation.
- `sourceHash`: the original source content/version hash.
- `title`: a nonblank title, at most 512 UTF-8 bytes.
- `paragraph`: one plain paragraph, at most 65,536 UTF-8 bytes.
- Optional `previous`: the exact previous `ManagedSourceReference`.

Hashes use lowercase SHA-256 hex. The native fingerprint independently binds actual content, source identity, previous reference and operation identity. A supplied source hash is not accepted as proof of arbitrary document bytes.

This import shape supports a title and one plain paragraph. It is not a rich-document import or a batch attachment transaction. Unsupported shapes must be rejected by the adapter before dispatch. Native assets use their separate original API and proofs.

### References and JSON envelope

`ManagedSourceIdentity` has `contract`, `scope`, `digest`, `logicalId` and `projectionId`. Its scope has `accountId`, `networkId`, `spaceId` and `source`.

`ManagedSourceReference` has `logicalId`, `objectId`, `projectionId` and `revision`.

`ManagedSourceResult` has:

`contract`, `identity`, `reference`, `operationId`, `payloadHash`, `sourceHash`, `fingerprint`, `state`, `replayed`, `currentState`; optional `changeId`, `acknowledgement`, `evidenceChangeId` and `currentReference`.

The source revision is a digest of the exact native root/projection and sorted unique native DAG heads, bounded to 32 heads. It is an opaque source-domain revision. It is not the ordinary Markdown/editor CAS token and must not be passed to a generic text PATCH.

## Create, update and durable recovery

With `previous=nil`, Commit resolves the deterministic existing native root before attempting any creation. A new root receives the original native page bootstrap and a native plain paragraph under the stable projection record ID. An existing different source body is not overwritten.

If current source/title/text exactly match an existing complete signed source proof, a new operation can be recorded as a protected local readback observation. This does not create another document or a new signed content change.

With `previous`, Commit requires the exact logical ID, native root, stable projection ID and previous native revision. It writes the title and owned plain paragraph through two original guarded phases. Every prepared signed envelope is durably checkpointed before the original storage append. A retry cannot silently replace its parents, dependencies, timestamp, body or signature.

Recover is read-only. It never reserves an input, derives a missing root, adopts current values, resumes an incomplete phase or appends a new change. Missing or incomplete evidence remains unresolved. It does not authorize another dispatch.

A complete original signed operation can be recovered after a later edit without replaying its old text. The historical reference and fresh current reference are separate. Hosts must obtain a new current reference for a new edit.

The original native database also holds an immutable operation manifest binding the complete `payloadHash` across source items in the same scope. This is durable local intent metadata, not a distributed consensus or global batch transaction. A host may acknowledge a multi-item operation only after every original item and supported asset proof has been verified. Partial, missing or contradictory outcomes remain unresolved.

Concurrent complete imports with different content at the same source base produce an explicit conflict once both histories are visible. Same-content peers converge on one root and one stable editor record. This is deterministic identity, not a global ordering or exactly-once delivery guarantee.

## Result and acknowledgement meanings

| State | Evidence and interpretation |
| --- | --- |
| `committed` | `acknowledgement=signedLocalCommit`; `changeId` is the exact final signed native change. `reference` is that operation's historical frontier. |
| `unchanged` | `acknowledgement=durableLocalReadback`; no new `changeId`. `evidenceChangeId` points to an earlier signed content proof. The new operation is a durable observation in this original local database. |
| `resolved` | A ready current source-import projection, without an operation acknowledgement. |
| `inspected` | Verified immutable source identity and a descriptive native frontier. This is not an operation acknowledgement. |

There is no `remoteReplicated` acknowledgement from these results. A local adoption record is not replicated merely because the earlier content exists on another peer. A peer without that local observation cannot recover it as a signed remote operation.

`currentReference` is present only when the owned source projection is ready. `currentState` reports `ready`, `partial` or `unavailable` as appropriate to the operation; unresolved operations return their explicit error. Hosts must not equate successful identity inspection with permission to reuse an old import CAS reference.

## Original editor interoperability

The document remains the same native root and logical document when the genuine Anytype editor changes its structure. Additional native blocks, metadata and fields are preserved. Replacing or deleting the importer's initial paragraph does not invalidate the completed original identity proof.

The source importer can edit only its owned plain paragraph. If that record changes type or gains unsupported user fields, source editing refuses. Original native CRDT trace metadata remains supported. Other blocks are not flattened or removed to make an import succeed.

Generic identity inspection can remain available while the importer is unavailable. Original editor capabilities, ordinary editor CAS and source-import capabilities must be discovered separately.

## Native assets

The source class reuses the original `ManagedDocumentAssets` API for attach, read and list. It stores the actual binary in the original signed managed-asset record; it does not introduce a file store or independent host copy.

Each upload binds the original mutation ID, native document, account, Space, name, MIME type, byte count, SHA-256 and captured original editor version. An exact retry retains the same native file ID. Reusing the mutation ID with a different body or metadata is a conflict. The exact original upload must be retained for retry; replacing its old editor version is not recovery.

The per-asset limit is the original 4 MiB binary tier. Source-specific bounded decoding accommodates that native encoded asset and its metadata without enlarging the 2 MiB immutable source-intent journal or the ordinary source-block decoder. Metadata bytes participate in the proof, including fields an adapter does not recognize.

Read and list verify the complete signed source bootstrap, actual asset bytes and signed metadata, and the current captured account/Space authority. A retired runtime or revoked authority cannot release cached bytes. The source read path uses bounded reacquisition of an evicted original native object only for the exact resident-object-closed error, through the same full authority check.

## Complete history bounds and read-only preservation

The complete source operation proof is bounded to 2,048 native DAG nodes including the root, and 32 MiB of raw-envelope plus encoded/decoded payload accounting. A candidate local append is checked against the actual signed envelope before its checkpoint and native `AddAll`. A candidate that would cross either bound is refused before that candidate is appended.

This is a local admission check. It is not a global reservation across offline devices. Two individually admissible histories can merge beyond the complete-proof bounds.

Only that specific, typed full-history capacity condition permits the separate read-only streaming proof. Unknown, malformed, missing, cancelled, revoked or conflicting evidence never becomes capacity by a broad error catch. The stream:

1. Uses the original native storage iterator under the original tree lock.
2. Verifies native stored rows, strict original order, actual attached node count, parents and the exact full frontier.
3. Verifies original signatures, historical ACL and the final current ACL generation.
4. Requires complete, consistent native source bootstrap/projection linkage.
5. Validates the original per-entry codec bounds, including the real 4 MiB asset tier.
6. Retains bounded hash/linkage metadata instead of all decoded content bodies.
7. Scans the entire current native history for each requested asset ID, refusing a later contradictory signed claim before delivering bytes or a page.

The streaming metadata summary has its own 32 MiB bound. Exceeding it is an explicit refusal, never a truncated success or recursive fallback.

An identity-only result is `state=inspected`, `currentState=unavailable`, with no `currentReference` or acknowledgement. Its `reference.revision` describes the exact observed native heads. That descriptive frontier is not proof that an import edit can be accepted.

Generic document reading and individually proven asset reading can remain available after an oversized union. Import, adoption, full operation recovery and new attachments continue to require the complete bounded proof and fail closed when it is unavailable. A history-capacity error must not be relabeled “nothing committed”: an earlier phase may already exist and must retain its original durable intent.

## Error classification

| Native error | Meaning |
| --- | --- |
| `ErrManagedSourceNotDocument` | The immutable native class is different. This alone can select another class verifier. |
| `ErrManagedSourceScope` | Actual account/network/Space authority differs. |
| `ErrManagedSourceInvalid` | Invalid bounded input. |
| `ErrManagedSourceCollision` | An original operation is bound to different input. |
| `ErrManagedSourceConflict` | Incompatible source/projection or requested-asset evidence. |
| `ErrManagedSourceUnknown` | Missing, incomplete or otherwise unresolved native outcome. |
| `ErrManagedSourceCorrupt` | Invalid native evidence. |
| `ErrManagedSourceObsolete` | The original prepared envelope no longer matches its original fences. |
| `ErrManagedSourceCapacity` | The prospective local candidate exceeds complete-proof capacity. |
| `ErrManagedSourceHistoryCapacity` | Existing complete history exceeds its bounded proof budget; also matches Unknown. |
| `ErrManagedSourceReadCapacity` | Streaming metadata cannot be retained within its bound; also matches Unknown. |

A scope, unresolved, corrupt or conflicting source object must never be silently reclassified as an ordinary non-source document. Generic access must dispatch to the separate verified identity class rather than accepting a source UUID as a creation-v2 signature.

## Host integration boundary

Notebook and Otzaria consume the headless native owner through the Unified Documents SDK. Source identity is separate from existing Annotation Exchange source anchors and migration authority: original source identifiers and the existing ledger remain authoritative. This API does not activate a migration, switch the active authority, or grant another host permission to publish user data.

The same configured native account, network, Space and workspace must be used across hosts. Managed identity recovery, cross-app credential access groups, consumer editor support, actual application acceptance and distribution remain their separate explicit integration gates.

## Additive capability advertisement

The original public Host first discovers these fields at
`GET /v1/pinkha/capabilities` under its authenticated account/run checks.
The session-bound native workspace capabilities route reports the same fields,
retains the original `unified-documents-native-v1` contract, and continues to
validate the current account/run binding. Both routes add four integer-version fields:

| Field | Version | Scope |
| --- | --- | --- |
| `managedSourceBinding` | 1 | Native signed source commit, recover and resolve routes. |
| `managedSourceIdentityAdmission` | 1 | Complete verified source identity admitted by common document, mutation, query and asset routes. |
| `managedSourceAssets` | 1 | Exact bounded asset attach/list/read in the same original source object. |
| `managedSourceOverflowReads` | 1 | Bounded, fully verified identity/asset streaming reads when full history exceeds its capture budget. |

Consumers must discover these fields on the actual borrowed native session; a
Swift source version alone does not enable them. The earlier frozen d527 native
artifacts do not advertise source support and remain incompatible with the new
source-only gates. New Apple native artifacts require their own build and runtime
receipts before consumer activation.

The overflow field does not promise unlimited history. Only the typed native
`ErrHistoryCapacity` path can use the signed streaming verifier, whose own
metadata/per-entry limits, complete traversal, original signature/ACL checks,
exact current heads and final account permissions still apply. Overflow identity
returns unavailable editing state with no current projection reference or ACK.
Full commit/recover/resolve and new attachment writes remain fail closed beyond
the full-proof budget. Asset support does not imply an atomic whole-import batch
or remote acknowledgement; the original consumer ledger remains responsible for
its complete batch and persisted outcome.

The initial bf7729 advertisement was present only on the bound workspace route.
It was held before native Apple production when the actual public Host discovery
route was audited. The successor exposes the same versions on the exact existing
global discovery route; it changes no token, account, run or Space permission.
A focused real mobile-HTTP discovery case covers this cross-layer prerequisite
without replaying the earlier source, asset or peer journeys.
