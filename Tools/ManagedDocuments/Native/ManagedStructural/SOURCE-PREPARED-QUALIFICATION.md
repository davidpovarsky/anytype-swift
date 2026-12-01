# Source-v1 prepared structural qualification

## Immutable input and scope

This is an additive native successor of `061dde6aa875bd275e1f45ce0763bee6de0d59b1`.
The frozen source, original Apple runtime, published selector, default encrypted
route and release branches were not modified by this worktree.

The latest executed public Store input is
`0c5387ee8af52d7446c8e91621d24f8b1c13a40f`. It includes:

| Input | Purpose |
| --- | --- |
| `7622c23320ae694955e2a29ccdc2b6af97a0318c` | Native-bound source prepared authority and separate outgoing control guard |
| `da61c410de52e56d38b0a1dcd411313718383968` | Four source guard methods |
| `a61d973ff5897761cbedfacd5819d515b55de903` | Prospective source node/raw limits and managed seed/epoch future-history accounting |
| `179009b9fdd37e679389f6f62b44474487626383` | Binding-only activation status uses original default history limits |
| `0c5387ee8af52d7446c8e91621d24f8b1c13a40f` | Genuine public source Store lifecycle method |

Source codec/bootstrap extraction `6dba5a6709ac747e245681b32cbc03610f46312d` and
its tests `b45bcd540fac9e294af68341ae952d309cd87f71` were intaken without modifying
their parser. Their independently qualified two new and seven affected methods
are reused, not counted as new executions here. The original codec body after
its package declaration remains byte-identical (SHA256
`546fd2a52277a388fb3fad85c9d1b485840afeeb063b110127fe4abb10227911`).

## Actual authority and storage

`ManagedSourceBoundBuilder` captures the original Store's signing account,
native network ID and Space privately in the native storage guard. A caller's
SourceKey, a source-shaped root or an unbound ordinary builder cannot grant
structural authority.

The Object path first performs complete original source capture under its native
tree lock, before taking the final ACL lock. It then supplies owned copies of the
original signed bootstrap/projection pair and the exact native frontier. The
guard independently verifies the original pair codec, actual stored bytes,
attached ancestry, every enclosing signature and historical writer permission,
native account/network/Space, current heads and current ACL. Initial replay uses
the explicit original at-tree capture seam, including when Object construction
has not yet bound `o.tree`.

The exact prepared envelope is retained in the existing native journal. The
one-use prepared guard checks it again at original `Storage.AddAll`, while the
original current ACL lock is held. No replacement document store, journal, Go
engine, block-ID allocator or legacy `_ver` is introduced.

The generic source outgoing context still permits only its original ordinary
datasets. Extended incoming recognition of structural DataTypes does not make
that generic context a structural writer. Creation-v2 and source-v1 remain
separately verified authorities; the encrypted prepared context is unchanged.

## Prospective capacity and historical read distinction

The source prepared guard has a narrower explicit structural window: 2,048
native nodes, 1 MiB per raw envelope and 8 MiB aggregate signed raw bytes.
Ordinary source full capture and verified overflow streaming retain their own
existing limits. This narrower prepared window is not applied to ordinary asset
read/list or source identity-only observation.

The guard counts actual verified native storage, not a supplied estimate. It
admits a new candidate only when both the current proof and that candidate fit,
first at prepared-context creation and again at final append. A historical
payload at an exact boundary remains readable/status-checkable; a new envelope
that would cross the boundary is refused.

Managed seed and epoch now use the original structural group's future-history
accounting before journal reservation and before append. The extracted helper
preserves the original raw/plain/codec/digest arithmetic and both original group
coverage vectors. The candidate's actual native ancestor superset is used only
for conservative size accounting; it is not a fabricated projection or proof.
The existing structural capture window remains in force, so an otherwise valid
large-asset document can be unavailable for structural activation.

These gates do not raise `runtimeQualified` or `keyboardActivated`. Explicit
native service entry points, client qualification and a genuine original UI
mount remain distinct acceptance boundaries.

## Executed focused gates

All execution used the original Google source owner and shared Go toolchain/cache.
When direct control transport was unavailable, the existing pinned Windows SSH
route reached that same Google worktree; no SSH/OS permissions were changed.
Each cohort records a clean source pin and a post-run unchanged-source check.

| Cohort | Exact input and executed methods | Observed outcome |
| --- | --- | --- |
| `source-prepared-guard-r1` | da61: four new source guards, two affected original prepared-storage controls | Six top-level methods passed; commitguard 1.084 s; other selected packages compile only; exit 0 |
| `source-prepared-capacity-r2` | a61: new prospective native bound method, intended Object budget/group selection | Native bound method passed (4.73 s). Overall exit 1 because Object activation status referenced an unavailable request variable; Object tests did not execute |
| `source-prepared-capacity-r3` | 179: new Object seed/epoch budget method and affected original group-envelope replay method | Both passed (0.49 s and 0.30 s); Object 0.905 s; Store/spaceimpl compile only; exit 0 |
| `source-store-r1` | 0c538: `TestManagedSourceStructuralActualANYStoreLifecycleAndReopen` | One new method passed (1.70 s); actual native package 1.847 s; exit 0 |

R2 is retained as a mixed outcome, not reported as an all-pass run. Its native
guard method's source was unchanged by the one-line status fix, so that passing
method was reused rather than repeated in R3. The R1 six-method cohort and the
older creation-v2/encrypted Store cohort were not rerun without changed inputs.

The new guard cases exercise unbound/bare-root/foreign network/account/Space
denial; swapped or corrupt pairs; stale native frontier; generic-source and
creation-v2 context misuse; revocation, ACL advance, cancellation, changed
stored pair/frontier at final append; and exact historical recovery after an
actual committed write loses its reply. Native capacity fixtures exercise real
2,047-to-2,048 storage growth and refuse the next node, plus an actual signed
raw-history prefix whose candidate would exceed its aggregate budget.

## Genuine public source Store lifecycle

The new Store method uses the original native application, account, Space,
source service, structural service, editor service, native journal and storage.
Its synthetic SourceKey retains opaque Hebrew, composed/decomposed Unicode and
slash-bearing workspace bytes. The source identity and projection ID come from
the original native source service.

It verifies the following sequential path:

1. Original public source commit produces a signed local receipt and ready
   native reference. A small binary attachment is committed/read through the
   original managed asset service, with unknown original style fields retained.
2. The original capture/prepare/commit activation service writes the seed; the
   original epoch prepare/commit service activates the structural projection.
3. Source identity remains unchanged. Current importer state becomes unavailable,
   with no current reference or inferred source ACK. Generic equal/new text and
   new asset writes refuse the stale legacy route.
4. Original keyboard capture prepares Return and the original group service
   journals its immutable envelope. The native process services close and reopen
   before status/commit. The exact prepared change ID/raw envelope is preserved.
5. The committed projection retains the first native block ID and unknown style,
   and uses the original native allocator for the split child.
6. Exact historical source recovery retains its original signed receipt and
   fingerprint, while current importer state remains unavailable. Prior immutable
   attachment replay and bytes remain readable.
7. Another close/reopen retains the structural frontier/projection and historical
   group status. The old source identity and untouched legacy editor row remain
   unchanged; no new legacy CAS token is fabricated.

This is a native single-account Store lifecycle acceptance. It is not a claim of
three-application UI roundtrip, source structural HTTP acceptance, peer structural
merge acceptance, new Apple binary qualification, or supported image/table/relation
toolbars. Those require their own concrete integration gates. Existing unrelated
baseline37, Notebook49 and accepted SDK/native results remain separate cohorts.

## Evidence closure

Each named cohort directory beside this document contains the exact input JSON,
result JSON and complete bounded Go log copied byte-for-byte from the durable
Google evidence directory. `source-prepared-evidence.json` lists hashes, observed
verdicts and the retained failed attempt. Native debug IDs in the synthetic
fixture logs are test data; no production document is migrated.

| Log | SHA256 |
| --- | --- |
| Source guard R1 | `7aac9e45c022d1421d94d8f8e4b943299688f1794bad3e0cd33cd6e31c2ed1a0` |
| Prospective R2 (mixed) | `7fc5fd4cd88dfc181483262529a91eb3bc4df36fccb00b6d964b2de7c2a6d325` |
| Prospective R3 | `b9649f212cb9a725c53836e13844ba5c4c96fd26f4e404fa325379b628ce660b` |
| Genuine source Store R1 | `86ca6667e0df90c1cdbe5c6086f8bdee2cbfb2a5101c5f20ea6875dc91546957` |
