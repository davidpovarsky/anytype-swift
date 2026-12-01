# Managed structural foundation — isolated successor

## Source and ownership

This candidate starts at frozen native `061dde6aa875bd275e1f45ce0763bee6de0d59b1`.
It does not mutate that source, its published selector, Apple runtime or release
branches. The shared typed DATA witness is
`051616def3f5ad3b4f5c901ccdf9f3aac398f658`; the data-only mode DTO is
`ea52989a1da753874f16be6d3a90c819155931e2`.

The foundation reuses the original native structural activation, epoch,
whole-group/inverse service, prepared migration journal, signed native DAG,
original editor codec and actual storage transaction. It introduces no document
store, second engine, ID allocator, derived legacy version or caller policy flag.

Creation-v2 structural writes require the ORIGINAL canonical managed creation
metadata/root verifier, actual signed account/Space/root, current writer ACL,
captured native parents and exact immutable journal envelope. The new managed
prepared context retains the one-use guard, storage-before-updater ordering,
signature verification and final ACL fence. The existing encrypted path still
uses the original encrypted prepared context. The root-class constant's bytes
remain `itorah-managed-document-v1`; moving its definition to managedintent only
removes an import cycle so the original verifier can be reused.

Source-v1 admission was added in the separately reviewed native-bound successor
`7622c23320ae694955e2a29ccdc2b6af97a0318c`, with prospective bounds in
`a61d973ff5897761cbedfacd5819d515b55de903` / `179009b9fdd37e679389f6f62b44474487626383`.
It reuses the complete original signed bootstrap pair and actual native Store
account/network/Space binding. A pure payload witness remains DATA and never
substitutes for native signatures, historical/current ACL, actual storage bytes,
complete ancestry or the final original append fence. See
[SOURCE-PREPARED-QUALIFICATION.md](SOURCE-PREPARED-QUALIFICATION.md) for exact
source pins, the preserved mixed R2 outcome, and the genuine public Store gate
at `0c5387ee8af52d7446c8e91621d24f8b1c13a40f`.

## Native mode boundary

`Object.ObserveManagedDocumentEditorMode(context.Context)` returns
`space.ManagedDocumentEditorModeObservation` using contract
`unified-managed-document-editor-mode-v1`. It checks the original managed root
class, actual Space, complete signed native history and current reader ACL.
Original P1 roots lacking logical creation metadata may report their mode; this
does not grant a creation-v2 logical identity or structural write authority.

The mode is `legacy` or `structural-required`, with the exact sorted native
frontier. A signed structural seed, epoch or group requires the original
structural route. The observation certifies neither a valid rich projection nor
an operation ACK. Partial, corrupt, pruned, cancelled or changed-ACL reads refuse.
The observation is not a lease; callers must use the original final write fence.

The header-only scan streams original `Storage.GetAfterOrder`, compares each row
with actual `Storage.Get` and the attached native tree, verifies CID/signature,
historical writer permission and complete parent order, and requires EOF to
match native `Len` plus current heads. It retains bounded ID metadata and no
decoded asset bodies. Its explicit window is 65,536 attached native nodes and
8 MiB per raw envelope, with **no aggregate payload byte limit**. It does not
reuse the smaller structural projection capture budget. Exceeding a window
returns unavailable, never legacy by assumption.

Generic creation-v2/P1 managed writes are fenced before ordinary no-op/CAS
success, and again in the original native append context against the exact
captured native parents. Once any structural control exists, new text, objects
and asset writes cannot use unchanged legacy rows. Exact historical creation
reconciliation and immutable asset replay/readback run before this NEW-write
fence and remain recoverable. Source-specific no-op/final-append closure is
included in the coordinated source successor described below; historical
source/asset receipt recovery remains separate from current projection state.

Structural capture itself keeps its original 1 MiB per raw/decoded envelope and
8 MiB aggregate window. Existing larger asset graphs cannot be structurally
activated by skipping assets or weakening that verifier. Ordinary unactivated
managed documents use the separate header scan, subject to its declared limits.

## Qualification at this checkpoint

The original logs and input hashes are retained beside this file. These are
focused native component results, not full application or Apple acceptance.

| Gate | Actual selection | Result |
| --- | --- | --- |
| R1 foundation | Four NEW managed structural guard methods, plus seven directly affected encrypted/current managed controls | 11 top-level methods passed; exit 0; 28.028 seconds |
| R2 native mode | Two NEW complete-stream/mode/final-parent tests, plus five directly affected generic/creation controls | Seven top-level methods passed; exit 0; 31.335 seconds |
| Creation-v2 actual ANY Store lifecycle and large-asset mode | Two NEW public-service methods plus one directly affected original encrypted Store reopen regression | Three top-level methods passed; exit 0; 46.904 seconds including compile |
| Source prepared authority | Four NEW native guard methods plus two affected original controls | Six passed on da61; exact input retained |
| Source prospective limits | One NEW native count/raw-bound method; one NEW Object seed/epoch budget method plus one affected group control | Guard passed in R2; R2 Object compile failure retained; corrected R3 Object selection passed |
| Source-v1 actual ANY Store lifecycle | One NEW public-service method on clean 0c538 | Passed in 1.70 seconds; package 1.847 seconds; exit 0 |
| Mode service/HTTP/Unified routing | Separate root-owned successor | Coherent source HTTP integration is outside this branch's acceptance |
| Genuine renderer/keyboard activation | Separate original renderer owner | No acceptance claimed here |

R1 log SHA256:
`2964d7607a04f070039def1d8e3cc25641e4e898133aa7dadb660332bd0fcabe`.
R2 log SHA256:
`27a45bafa416b0b0f8158f3d420db0a9ba08847c47bf2c7a64262211a0048b7a`.
Store R1 executed clean source 5a2ab146d7eab2bb4888fa721a3bb629561701f6; log SHA256
7249b9e46c51a001bce62282f9b9378f059aedc1ac5f07e8d15e73c8bb09b128.
The new managed method exercised real seed/epoch, Return, original receipt-derived
Undo/Redo, join, stable logical/native IDs, unknown-style retention, unchanged
legacy version fields, cold exact-journal recovery and seed-time generic/no-op/
new-asset refusal. Exact prior asset recovery and byte readback survived activation.
A second new method proved ordinary writes continue with two real 4 MiB assets
while the unchanged full structural capture correctly refuses that larger graph.

The input manifests preserve distinct pre-mode and mode-fence bytes. R1 is not
misrepresented as a run of the later R2 input.

New guard checks include real signed native append, lost reply after actual
storage commit, exact historical byte matching, one-use token, durable storage
before updater, revocation, ACL advance, cancellation, complete original stream,
truncation/repetition/corruption refusal and real reader revocation. Native
history/current CAS and receipt identity remain separate. Local `_addSeq` or
opaque returned snapshot bytes are not global cross-peer hashes.

No production `runtimeQualified`/`keyboardActivated` flag is flipped. Those flags
are client qualification metadata; they are not a substitute for native server
authorization. Explicit service routes still need the new native and routing
gates before this candidate is distributed. The original structural projection
does not rewrite ordinary `editor_blocks` rows or fabricate their `_ver`.

## Original Dec 1 baseline37 provenance

The user-authorized carry-forward source is the original handoff directory
`/mnt/development/projects/evidence/notebook-quota-handoff-20261201/`
(`README.md`, `state.json`, `notebook-shared-storage.md`) and published c94's
`Tools/ManagedDocuments/Native/current1742-linux-acceptance.json`.

That receipt's executed native source is
`3a4260db3df653bfc29689ce3ae50d6e1d2abdf9`. Its 37 top-level methods comprise:

| Count | Packages and selectors | Original log SHA256 |
| --- | --- | --- |
| 14 | SDK `./internal/object ./internal/spaceobjects`, `^(TestManagedDocument\|TestNativeConditionalBlock\|TestNativeCurrentWriter\|TestNativeObjectRowCAS)` | `e8b58e16535b4e02e454dd6f740fcdbc3d071483a52cdf099f5222e3ae5b465f` |
| 21 | SDK `./internal/commitguard`, whole package at that original input | `d6996844b73242a136402b4d4b1b50817b1224eeedd0071a3cc40469aadad523` |
| 2 | Native `-tags mobile ./internal/server -run ^TestManagedDocument`, authenticated and bound HTTP roundtrip | `0af868c29e475e7a25182bc71a7b461d33a4d1cafa2cdfe2038bd513cb105c52` |

The later original handoff carries that evidence into native
`8c5a92182101e265f0eac37c8737a4f0d92d3538` with reviewed source lineage. This
document does not claim an independent rerun or prove every carried byte anew.
**No Structural selector belongs to baseline37.** The Nov 29 structural keyboard
source handoff separately listed native/Swift/two-sided bridge qualification as
NOT_RUN. Later managed creation-v2, assets, network, d527 HTTP and source-v1
cohorts are distinct evidence groups. Unchanged accepted inputs were not rerun
as a substitute for the new managed structural gates.

## Source generic no-op fence qualification

Source `c17d7ebd950060d452e03a6d056a5303b985465d` passed the new exact `TestManagedSourceStructuralGenericNoopRefusesLegacyProjection` method (0.09 s; Object package 0.160 s; job `job_553cdee688ae`, exit 0). The original source fixture proves a legacy no-op before controls succeeds without a new native change; after a signed seed, both an empty operation and the same visible text return `ErrStructuralEditorPreparedRoute` before a stale-row success. Native heads, original source envelope bytes and the untouched legacy row remain unchanged.

The earlier source proof cohort at `2e37af6a7ea2117505225b6a74bc5baaec332a4d` is reused. This new method does not claim a prepared source structural activation or full editor acceptance. Exact historical source and immutable asset reconciliation retain their separate earlier routes. Input, result and complete bounded log are in `source-generic-fence-r1/`.
