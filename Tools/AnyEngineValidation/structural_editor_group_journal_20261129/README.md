# Private structural editor-group journal

This package contains two proposed SDK files: a private first-envelope journal and eight new real-database control methods. All 68 selected parent/child events are **NOT_RUN**. No parser, compiler, native append, source-map adoption or account access occurred while creating this package.

## Result and interface

The journal uses the existing destination-local Store collection under the separate key prefix `structural-editor-group-v2/`. The named binding contains StoreID, AccountID, SpaceID, ObjectID and OperationID. It retains EpochCID, SeedActivationCID, SeedSHA256 and ExpectedProjectionSHA256 as four distinct immutable values, together with the exact ordered native-parent vector and payload.

The fingerprint includes the fixed journal contract, payload grammar, complete binding, those checkpoint values, parents and payload SHA256. It deliberately excludes the proposed native change ID, raw envelope, raw hash and timestamp. Two otherwise-valid preparations for the same immutable operation therefore return the first stored envelope, including its original bytes and time.

Reserve validates individual bounds before encoding or copying caller buffers, owns one write transaction, inserts on the unique operation key, validates the canonical stored entry, and directly compares all immutable fields and complete payload/parents. It commits before calling the original full-checkpoint EnsureDurable. A retry repeats that barrier, including after a prior logical commit followed by a Flush error. An error supplies no append authority.

Load owns and closes a read transaction, rejects unknown, duplicate, case-alias and noncanonical JSON, and returns owned decoded values. It does not establish durability. Both operations refuse an ambient transaction. The unchanged activation journal has a different named binding and key grammar; its files and accepted methods are preserved.

## Bounds

Raw and payload are each limited to 1,048,576 bytes. The encoded stored entry is limited to 4,194,304 bytes. IDs are nonempty valid UTF-8 without NUL, bounded to 1,024 bytes; StoreID, OperationID and SHA256 fields are canonical lowercase 64-character hexadecimal. Parents are nonempty, sorted and unique, with at most 32 entries. Epoch, seed activation, object, candidate change and parent identities follow the explicit distinctions in IMPLEMENTATION_REQUEST.json. The timestamp is a positive int64.

These are journal-owned input and allocation bounds, not a hard RSS or any-store FindId materialization bound. The stored body is a JSON string inside the private document, so its typed int64 timestamp does not pass through anyenc numeric storage.

## New controls

| Method suffix | Child cases | Purpose |
| --- | ---: | --- |
| FirstEnvelopeAndColdRead | 0 | Retain first bytes/time, reject slice aliasing and recover through graceful reopen |
| DurabilityFailureKeepsFirst | 0 | Real logical commit, injected Flush error, loadable first envelope and repeated barrier |
| ImmutableCollisions | 7 | Reach typed collisions with otherwise-valid changed checkpoint, payload, parents or object |
| OwnTransactionAndCancellation | 5 | Ambient read/write, ended transaction, cancellation and nil-context refusal |
| BindingAndValueRefusals | 36 | Closed identifiers, immutable constructors, hashes, field and vector bounds |
| CanonicalStoredBody | 12 | Top-level/nested duplicates and unknown fields, canonical encoding, binding and stored-size refusal |
| InclusiveLimits | 0 | Exact byte/count/ID maxima and positive MaxInt64 roundtrip |
| OperationNamespaceAndForeignStore | 0 | Old activation coexistence, distinct operation allocation and another real Store refusal |

The fixtures use a real disposable any-store/v2 database with explicit full-checkpoint durability. Opaque byte labels do not fabricate signed native authority. Cold reopen is graceful; the Flush error is injected after a real logical commit. These controls do not simulate power loss or prove native history, ACL, current projection or append semantics.

SELECTION.json contains all eight parents and 60 children, the exact anchored filter, and the old activation methods that remain excluded. A future execution owner must supply the complete current package/dependency graph and actual resource admission. This packet creates no runtime controller.

## Evidence and preservation

SOURCE_DERIVATION.json contains the complete 18-record forward/inverse derivation from unchanged activation source d03305. TEST_CORRECTION.json preserves the first unrun test draft and the exact two changes for ended-transaction cleanup and nested canonical fixtures. IMPLEMENTATION.json records the source checkpoint before independent review; any later peer is retained verbatim as a separate artifact.

The reference bodies are exact copies of the inherited Store/activation sources and primary any-store/v2 API definitions. They support review and are not proposed replacements in a current source map.

The Object owner separately verifies signed epoch/seed identity, complete current frontier, current writer/ACL, group grammar and semantic inverse, native envelope correspondence and lost-ack reconciliation. Its new signed DataType `pinkha_structural_editor_group_v2` is outside this journal. A successful private reservation is neither native append success nor global conflict acceptance.
