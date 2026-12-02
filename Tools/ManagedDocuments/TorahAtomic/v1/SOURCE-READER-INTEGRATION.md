# Source reader integration correction

Status: **SOURCE ONLY — not compiled or executed.** This additive checkpoint
follows the reviewed native implementation `b2f09acf8c01307af434589cbbb46102a2cd82ab`.
That checkpoint and the earlier six-method DATA receipt remain immutable.

## Concrete boundary corrected

The new Object structural reader admission did not by itself make the actual
Host chain usable by the same source-origin account after a signed downgrade
to Reader. Store source-mode and source inspection still called the original
writer identity check. Inspection's full-to-stream fallback and source asset
read/list also selected the original writer proof. They are genuine reader
operations and now select explicit reader entry points.

`CheckManagedSourceReaderAtHead` derives the identity again from this original
Store's signing account, actual native network, Space and exact SourceKey. It
reads permissions and the current signed ACL head from the actual Space handle.
Its returned head is comparison data. The final call checks the same identity,
current reader membership and exact head; it grants no lease or source import
authority. Original source-origin hashing and all identity bytes are unchanged.

## Read/write call matrix

| Entry | Current authority | Proof and result |
| --- | --- | --- |
| `InspectManagedSource` | New explicit Store reader check before/after | Complete original full source proof, or only its typed history-capacity fallback; immutable identity evidence, no operation ACK |
| `ObserveManagedSourceEditorMode` | New explicit Store reader check before/after | Original whole-stream proof with exact native count, EOF, heads, bootstrap and typed-control linkage; mode DATA only |
| `CaptureManagedSourceForRead` | Explicit Object current reader | Same initial/final signed ACL head across full capture and possible streaming fallback |
| Source asset `ReadManagedAsset` / `ListManagedAssets` | Explicit Object reader plus existing public `readguard.Value` | Complete proof for every returned target ID, including late divergent signed bodies; final ACL-head delivery check |
| Structural constructor/replay and `quote/read` | Reviewed b2f09 current-reader entry | Full original source witness, ancestry, scope and current reader checks; no identity-only structural fold |
| `CheckManagedSourceIdentity`, `ManagedSourceJournal`, `ExistingManagedSource`, `EnsureManagedSource` | Original current writer | Unchanged |
| Source resolve-for-write, import, adoption and exact operation recovery | Original current writer | Unchanged full proof and journal semantics |
| `managedSourceAssetProofsLocked`, attach/reconciliation and final capacity fence | Original current writer | Unchanged; no new read helper is used by append or writer reconciliation |
| `CaptureManagedSource`, old `streamManagedSourceReadLocked`, prepared/payload/final append | Original current writer | Unchanged defaults; historical authors still require historical `CanWrite` |

The private closed access selector shares one original stream implementation.
The old stream entry still chooses writer. Only the explicit reader entry
chooses the original finite Reader/Guest/CanWrite predicate. No public permission
boolean, caller principal, alternate source parser or new history limit exists.

## Completeness and race boundaries

Unknown, malformed, corrupt, conflicting, missing or revoked evidence never
becomes a capacity result. Only the existing typed `ErrHistoryCapacity` allows
the existing bounded metadata stream. It still traverses the entire native
storage, authenticates every envelope and historical writer, proves stored and
attached parents, strictly increasing native order, exact count/EOF/heads,
bootstrap pairing and all requested target-ID claims. No early match can hide
a later source or asset collision.

The full capture releases its existing ACL read lock before the fallback or
outer final check. The stream checks current membership/head directly while
holding its own final ACL lock; it does not recursively call a locking fence.
Asset rows are parsed and verified before their final reader/head check; the
existing public readguard also checks the captured account/Space generation.
No new retry exists: the original one-time closed-handle reader retry remains.

## Pending focused qualification

The native quote fixture must cover the actual public sequence after an
original signed Writer-to-Reader downgrade: source inspection, editor mode,
complete quote read, asset list/read, and cold owner reopen. Source identity and
canonical bytes must remain exact. Original write preparation/final append must
refuse; after original signed removal the same read paths must refuse.

Component controls must retain cancellation and final ACL-generation refusal,
full-to-stream handoff comparison, and late target-ID divergence. Existing
writer source/asset/commitguard controls are reused only where this changed
proof path is a direct input. No runtime, UI, peer, HTTP or capability acceptance
is claimed by this source checkpoint. All qualification/activation flags stay
false. The public `space/torah_quote.go` c75 DTO bytes remain unchanged.
