# Unified Documents native adapter v1

This is an additive boundary over the original Anytype native engine. It does
not own a document database, replace CRDT storage, introduce a second runtime,
or change the default encrypted document route. The experimental baseline is
`fe2c7b8f8260df70af170dd1842938dda761e444`.

## Security and identity

All routes below require the existing control authentication, current engine
binding, account and Space authority. Document routes additionally verify the
native signed managed-plaintext root and its signed logical UUID. Merely
supplying an object ID or setting a client-side flag cannot convert an encrypted
object. Managed creation remains an explicit, consented operation: the server
can read managed content. No real user migration is performed by this change.

The host's workspace identifier is a routing namespace supplied by the host;
it is not a second native authorization authority. The authoritative native
scope is account + network + Space + object. A logical UUID does not grant
access. The Swift SDK retains all these bindings and its owner generation.

Every read rechecks current signed reader authority before releasing its
buffered response. Every new mutation uses the original native CAS and current
writer fence through the signed durable append. TLS, signatures, account
isolation, ACL enforcement and OS protections remain in force.

## Routes

Base: `/v1/pinkha/bound/spaces/:spaceId/managed-documents`

| Method and suffix | Result |
| --- | --- |
| `GET /capabilities` | Versioned native capability discovery, bound to the current Space |
| `POST /:objectId/mutations` | One typed mutation, or reconciliation of the exact original intent |
| `POST /query` | Native workspace query, optionally filtered by title/description, tags and bin state |
| `POST /:objectId/history/query` | Original signed native change metadata and cursor |
| `POST /:objectId/history/view` | Original historical records for `objects` or `editor_blocks` |

Existing signed creation, logical identity, assets, object reads and editor
block routes remain the providers of those capabilities.

The global capability keys are `unifiedDocuments=1`,
`unifiedManagedMutations=1`, `unifiedManagedHistory=1`,
`managedDocumentAssets=1` and `managedDocumentAssetMaximumBytes=4194304`.
Consumers must discover support, not infer it from their own SDK version.

## Mutation contract

The contract name in receipts is `unified-managed-mutation-v1`. A request has:

- `operationId`: a new canonical lowercase nonzero UUID, retained for retries;
- `logicalId`: the canonical UUID from the existing signed native root;
- `action`: `text`, `properties`, `trash` or `restore`;
- `ifStartedAt`: the original native process timestamp captured with the edit;
- optional `reconcileOnly`, which changes delivery policy but not intent identity.

A `text` mutation also contains `blockId`, `text`, and the original editor
`ifVersion`. It changes only that block's text. It does not rewrite native
styles, unsupported blocks, source anchors, relations or opaque application data.

The other actions contain the original complete object `_ver` as
`ifPropertiesVersion` and the original object `_applySeq` as `ifApplySeq`.
`properties` takes a nonempty map of the supported builtin fields `name`,
`description`, `icon` (strings) and `tags` (string array). Unknown fields are
preserved, not accepted for arbitrary replacement. JSON null is not an empty
string. Trash/restore update the original native bin membership and stamps;
they never permanently delete or resurrect a native-deleted object.

The original protected object writer uses flat property-path maps. The adapter
uses that shape and keeps the strict row CAS. For bin membership, it derives a
new list from the native row, retaining other memberships; an intervening row
change makes the write fail. Native policy is not relaxed for convenience.

The exact typed JSON parser rejects duplicate keys, case aliases, trailing
objects, invalid UTF-8, unknown protocol fields and unbounded payloads. Unicode
text is not normalized; Hebrew mark order and NFC/NFD distinctions remain data.

## ACK, retries and conflicts

Each committed mutation carries two trace tokens in the original signed native
change: its operation UUID and a SHA-256 fingerprint of its canonical typed
intent and native scope. The fingerprint includes the original CAS, not a
refreshed precondition. Only `reconcileOnly` is excluded.

Reconciliation queries the original native signed history, verifies the signer,
scope, fingerprint and dataset, then reads the record at the identified change
and verifies the requested result there. It never accepts equality with the
current text as evidence that an earlier request committed.

A successful response contains `contract`, `operationId`, `logicalId`,
`objectId`, `fingerprint`, `changeId`, `dataset`, `recordId`, `state=committed`,
`replayed` and the historical native `record`. That record is a receipt, not a
fresh snapshot or a reusable current CAS. Later edits do not change an earlier
operation's receipt, and replaying an earlier trash after restore does not
trash the document again.

After an uncertain response, a durable client reconciles the original request
using `reconcileOnly=true`. Absence from observable signed history is unresolved,
not permission to resend. A conflict is retained for explicit rebase. A fresh
mutation with a stale process timestamp fails; a prior committed mutation may
still be reconciled after reauthentication and rebinding.

ACK means **historical native local commit**. It is not an acknowledgment from
another device, proof of iCloud replication, or proof of server backup.
Idempotency is scoped to the observable native history of account + Space +
object. Multiple incompatible changes with one operation UUID fail closed.
This does not promise global exactly-once execution across disconnected peers.

Title and block text live in separate native datasets and therefore require
separate CAS operations. Hosts must expose partial success or pending/conflict
state when one succeeds and another does not. There is no invented transaction
across them.

## Query, history and preservation

Query retains the original keyset pagination (`afterId`, `limit`) and adds
`search` (literal case-insensitive title/description search), `tags` (all must
match), and `state` (`active`, `trash`, `all`; default `active`). This does not
advertise full-text content search. Results still include only signed managed
documents visible under the current authority.

History query takes `limit` in 1...100, optional native `cursor`, and optional
`dataset` (`objects` or `editor_blocks`). Its `changes` preserve the original
native `ChangeMeta` JSON field names: `Version`, `Author`, `Timestamp`, `Dataset`,
`TraceIds`, `Touched`, `Truncated`, `GroupSize`. The wrapper uses lowercase
`contract`, `changes`, `cursor`. Native author timestamps are for display, not
conflict ordering.

History view takes `version` and `dataset` and returns `version`, `dataset`,
`records` under `unified-documents-history-v1`. Managed asset binary content is
not exposed through this endpoint; authenticated bounded asset APIs remain the
only asset provider. ViewAt is a read-only native projection, not another store.

This adapter does not flatten Markdown/AsciiDoc, tables, attachments, MiniApps,
Torah annotations, unknown fields or relations into a text approximation. The
original editor remains the editor for those native structures. The Swift SDK
exposes capability-negotiated projections and preserves owner-returned opaque
state; unsupported editing must be refused or delegated to a compatible editor.

## Bounds and compatibility

- Request JSON: at most 1 MiB; text: 65,536 UTF-8 bytes.
- Property strings: 16,384 bytes; at most 100 nonempty tags of 512 bytes each.
- Query: search at most 4,096 bytes, original bounded page size and keyset rules.
- History page: at most 100 changes; buffered native reads: at most 32 MiB.
- Existing managed asset limit: 4 MiB, with original authenticated hash checks.

The only change in the original editor implementation is an optional trace-ID
field forwarded to its existing native `Modify` call. All existing callers
retain their nil/default behavior. The legacy/encrypted write route is covered
by the previously existing editor CAS tests on this changed input. The new
HTTP lifecycle acceptance uses disposable native accounts and documents only.

Backup of the original native store, managed identity recovery, content
migration and integration acceptance are separate operations. A historical
read or a provider readback is not mislabeled as a complete backup. PRO-03 owns
three-application acceptance and any production merge/release; this source
remains an isolated experiment.
