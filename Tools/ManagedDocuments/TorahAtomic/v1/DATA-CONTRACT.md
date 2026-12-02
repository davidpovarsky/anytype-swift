# Torah quote insertion v1 — original native DATA stage

Status: **SOURCE_ONLY, NOT_COMPILED, NOT_RUN, NOT_REGISTERED**.

This successor starts at original native commit
`2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb`. It implements the first bounded
DATA grammar and its use of the existing structural fold. It does not yet
implement or register the declared service, HTTP routes, native prepared
writer, source history admission, public capability or consumer bridge.
Existing product artifacts, live network inputs and all qualification flags
remain unchanged.

The accepted domain choice is a NEW document-local compound authority for
quote insertion, recorded by G3 story `1221082124725045` on 2026-12-02. The
audited proposal is `ff8fec3f473b9b6e141d83c42e679c25dafedefd`,
`Tools/ManagedDocuments/TorahAtomic/v0.1/PROPOSAL.md`, with its original source
witnesses in `source-inputs.json`. This is not a canonical bundle v1 claim,
migration or mirrored cross-tree transaction.

## Exact discriminators and DTOs

| Role | Exact value |
| --- | --- |
| Quote service / compound grammar | `pinkha-torah-quote-insertion-v1` |
| Signed native DataType | `pinkha_torah_quote_group_v1` |
| Source capture wrapper | `pinkha-torah-source-capture-v1` |
| Pure projection DATA wrapper | `pinkha-torah-quote-projection-data-v1` |
| Original nested Group | Existing v2 `structural.Group`, unchanged |
| Native dataset | `editor_blocks` |

The new public declarations are in `space/torah_quote.go`. Their Go field
names are the exact JSON field names, following the original structural
service. Byte vectors use the original JSON base64 representation and remain
owned bytes. `Contract`, `Binding`, and `Compound` are the prepare, commit and
status request fields. The operation ID is the original journal's 64 lowercase
hex spelling, distinct from canonical claim operation32 and annotation UUIDs.

`quote/read.Editor` reuses `space.StructuralEditorRead` and the existing native
block/style/canonical-content parser. Its service Contract remains the original
structural read contract; its explicit Grammar is the new quote grammar. The
Swift decoder must opt into this exact grammar only from the quote read route.
The old v2-only reader and preflight refuse the new signed carrier, including a
caller-supplied node that omits its decoded body. Existing v2 payload bytes and
decode behavior for existing inputs are unchanged.

The agreed future POST suffixes under the existing bound structural base are
`torah-quote/capture`, `torah-quote/prepare`, `torah-quote/commit`,
`torah-quote/status`, and `torah-quote/read`. The original outer HTTP envelope,
strict decoding, bound account/run/Space checks and nonce/authentication remain
required. These declarations do not install any of those routes.

## One original fold and one original projection batch

The new signed body contains the full operation identity, baseline comparisons,
one original Group, the exact quote UTF-8 and the captured original source.
There is exactly one new birth and no write, consume, move or inverse in this
first compound grammar. The original `ResolveRecordIds` resolves the final
physical block ID from the native signed candidate CID and birth record;
neither payload nor consumer invents an ID.

The shared private fold uses the existing causal order, complete native window,
whole guards, concurrent edit veto, original Group application, fixed native
semantic validation and permanent tombstones. Original v2 callers pass no
extension state and retain their previous behavior. The new request-local
state is DATA only; it is not a caller-supplied authority callback or registry.

The operation collision key is the exact historical signer plus original
operation64, within the already fixed object/Space scope. Comparison binds
the full canonical compound and scope, not just a claimed digest. Identical
signed candidates use the first candidate in the original deterministic causal
order; the remaining candidates retain explicit duplicate outcomes and create
no second birth. Any different full intent for the same key conflicts all
variants atomically. All variants remain in the complete effect listing; the
bounded `Related` field identifies a deterministic conflicting CID. Local
OrderId/AddSeq, timestamps and arrival order never determine the winner.

The association effect extends the compound's EXISTING outcome cell. Row,
effect, current outcome and original applied receipt are encoded into the SAME
`crdt.StructuralProjectionBatch`, with the original checkpoint bytes and hash.
Original encoded limits remain 1 MiB per cell, 8,192 cells and 32 MiB of complete
body/key accounting. The actual native caller must still authenticate the
complete frontier and use the original atomic publication and compare-and-swap.
This DATA stage does not claim a database transaction or native signed ACK.

A row-only v2 inverse or consume of an applied compound birth is explicitly
unsupported until a typed association mutation exists. Native permanent delete
still wins: the immutable source/effect remains and its current target becomes
unreachable/permanent. A retained historical applied outcome never implies
the target is currently reachable. Ordinary supported edits retain the original
historical capture and are not represented as new source captures.

## Exact source carriers and limits

The closed carrier tags identify three ORIGINAL serializations:

| Tag | Original bytes retained |
| --- | --- |
| `pinkhaSourceQuotePayload` | Original Pinkha provider payload, including its original version and provider-specific fields |
| `otzariaTextLocator` | Original TextLocator persistence encoding, including legacy-line or canonical-ref identity |
| `otzariaActionTextRef` | Original ActionTextRef wire encoding, including catalog/data revisions when present |

These are distinct encodings. Native does not parse, normalize or convert the
external carrier into a new locator format. `ProviderID` remains the actual
provider identity, not an inference from a backend label. Original anchor and
provider-revision bytes are optional opaque capture. When there is an actual
annotation, the original namespace, UUID spelling, full envelope, optional
registered alias capture and optional CloudKit bytes are retained. Quote-only
captures keep `Annotation` null; no annotation UUID is allocated.

The first capability has explicit unsupported bounds: 64 KiB of aggregate
original source bytes, 64 KiB of valid non-NUL quote UTF-8, original finite
Group/field limits and a maximum 256 KiB canonical compound body. Encoding and
whole retained proof costs are checked again. Oversized or unknown input
refuses; it is never truncated or reported as an empty association list.

Native binds captured bytes and their digest only. Source freshness, scene
ownership, registered aliases, corpus revision and original annotation identity
resolution remain host/provider responsibilities. Annotation snapshot hashes,
rich editor revision, catalog revision and data revision are distinct domains.

## Placement, read and immutable recovery

Capture preserves original `insertQuote` semantics: create a new native quote
block before an explicit target, or after the last visible block through the
original allocator. There is no caret split or inline replacement. Native must
recheck the selected block, UTF-16 range, full content/state writer and exact
baseline frontier/projection before preparation and append. The original
presentation owner checks scene/focus and provider currentness. The DATA fold
alone does not join quote text to native anyenc birth content; that exact
original-parser semantic join is a mandatory next integration gate.

`QuoteDirection` is an explicit closed field on Capture, Compound and retained
Effect. Its only admitted values are the ORIGINAL `AnyWritingDirection` raw
spellings `natural`, `leftToRight`, and `rightToLeft`. The original
`AnyDocumentPresentation.insertQuote` maps a provider transfer's `rtl` to
`rightToLeft`, `ltr` to `leftToRight`, and any other/unspecified transfer string
to `natural`. That existing HOST mapping precedes the new native capture; native
does not infer direction from the opaque carrier. The new contract rejects an
empty value, `auto`, `rtl` and unknown values. Original quote style is exactly
`pinkhaWritingDirection: <raw value>` plus `pinkhaTextAlignment: natural`.
Capture also requires owned `QuoteInlineUTF8` bytes produced only by the
original host `AnyInlineMarkdown.escapeLiteral`. Its 65,536-byte limit is
independent of the visible quote limit; oversized escaping is a refusal. Native
must join the existing inline parser's exact displayed bytes to `QuoteUTF8`,
refuse formatting/source marks and bind the unchanged inline bytes in the
original canonical Group birth. Compound has no redundant inline serializer or
second field. This DTO declaration is source-only; the native join follows.

Direction participates in canonical input bytes and whole-operation collision
comparison. The later native semantic join must prove these original style
fields in the actual birth, rather than certify them from the DATA enum alone.

Original mapping witnesses at Swift `7af892605d412cdd12d34e4a440ae080e93eee3c`:
`Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyEditorSnapshot.swift` (enum,
SHA256 `d2956d5e698631a7ab90c039b2647ac518da2dea224f4e01c59dd4ca0cf9ea9f`),
`Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeTextBlockKind.swift` (style,
SHA256 `61f1fe2d2d2a282dd846279db9be519c00628bf6d2b2f4771bb52350ec889275`),
and `Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyDocumentPresentation.swift`
(transfer mapping, SHA256
`f57e901dbe2319f0b1f160a6da5d9008e24b23b3a1f4e14397df1b05e04f8441`).

`read` is a current-reader operation. Empty EpochCID requests read-only discovery
of the exact verified active epoch; missing, inactive, partial or unknown state
is a typed refusal. Reading must not open a writer journal or call capture or
prepare. Managed source identity and any existing role restrictions remain
native requirements; no derived root shape is accepted as authority.

Complete `read` includes the original Editor, every effect/collision variant,
exact source capture bytes/digest, signed candidate identity and separate current
whole-group outcome/target state at one verified frontier. Filtering can only
follow that complete proof. Canonical v1 listings remain a separate observation
and must not claim cross-tree atomicity with this document-local carrier.

Prepare/commit/status return a small original-shaped native record receipt plus
correlated effect identity/current summary. They do not return the full Editor
or full source list, because the original protected ACK journal has a 1 MiB
record bound. A verified historical receipt remains available if the current
read is unavailable. Status never recaptures, appends, refreshes CAS or rewrites
an immutable terminal journal record. Exact retries retain the original
operation, request and signed prepared bytes.

## Qualification plan, not execution evidence

Four new DATA methods are authored in `internal/structural/torah_quote_test.go`:

1. `TestTorahQuoteCanonicalCarrierAndPreparedPositionData`: original opaque
   carrier ownership, closed/canonical grammar, native current versus
   unpositioned candidate distinction, all three original directions and
   invalid direction refusal, missing ancestry and bounded refusal.
2. `TestTorahQuoteOperationClosureDeduplicatesAndConflictsAtomically`: complete
   same-operation duplicate/collision outcomes across delivery permutations,
   no duplicate birth, no global ACK and no peer-local ordering authority.
3. `TestTorahQuoteMixedWindowOneBatchAndLegacyRefusal`: original v2 history and
   unknown bytes preserved, one original batch, original signed-ID resolution,
   current/prepared v2 refusal and unsupported old inverse facade.
4. `TestTorahQuoteWholeConflictPermanentAndUnsupportedInverse`: original whole
   guard/concurrent edit veto, old row-only inverse refusal and permanent delete
   with historical source preserved.

After source review, a first targeted selection should include those four and
only the directly affected existing structural controls selected by the
integration owner. Prior native/peer/renderer cohorts are reused at their exact
original input pins; no claim is made that they ran on this successor. Subsequent
required gates include the original Store's signed preparation/append/status,
same-operation journal collision/reopen, actual native quote/opaque semantic
join, current reader and both managed identity classes, same-batch rollback,
offline concurrent group merge and the consumed typed association bridge.
Native capability and all runtime/UI qualification flags remain false until
those specific gates are satisfied.
