# Complete-window public DTO export v1

Status: **SOURCE_ONLY — NOT_COMPILED — NOT_RUN**. This change creates no corpus,
successful producer receipt, native qualification, HTTP acceptance or UI activation.

The isolated parent is `23bf8c031bf673f1dc245c510aa9f0e663417dc1`, containing the
complete-window implementation and its explicit capability/document successor.
Its retained source-manifest SHA-256 is
`3f52dec99b232eb6bf8d84f775814906402ba01d30f55291c9bba11d71737bb4`.
The unmodified parent test SHA-256 is
`50ec5144c73b52c686a29c7279e0c5c90748ca37162b0b1ef382b629d2e0701f`.
Replay/budget repairs and native execution remain separate reviewed inputs. A
future producer must record its actual joined commit and source manifest, not
label this parent or the exporter revision as an executed successor.

## Existing journey and exact roles

The only selected method is
`TestStructuralEditorCompleteActualANYStoreEditingAfterQuote`, in the original
Any module's `./internal/pinkha/migrationnative` package with the `mobile` tag.
Both existing subtests, `creation-v2` and `source-v1`, must complete. The exporter
adds no test method, native operation, fold, capture, prepare, commit or read.
It does not touch `torah_quote_native_test.go` or the prior quote vector exporter.

Each case exports the existing quote-body edit as one operation, with its own
actual native binding and epoch. The two cases must never be spliced together.

| Role | Exact original public value |
|---|---|
| `beforeRead` | Complete `space.TorahQuoteAssociationRead` already obtained before the quote-body edit |
| `request` | `editor.StructuralKeyboardCompleteRequest` echoed by the actual proposal and checked against the exact supplied request |
| `proposal` | Actual `editor.StructuralKeyboardCompleteProposal` |
| `prepared` | Actual `space.StructuralEditorCompleteGroupReceipt` returned by prepare |
| `stored` | Actual complete receipt returned by commit |
| `read` | Complete quote read already obtained after commit |
| `statusAfterReopen` | Actual same-input complete status after the original owner closes and reopens |
| `replayed` | Actual same-input commit response after that reopen |
| `readAfterReopen` | Complete read already used to verify exact replay adds no native head or duplicate |

The receipt's outer contract is
`pinkha-structural-editor-complete-window-v1`; its original public record contract
is `pinkha-structural-editor-service-v2` and its group grammar remains
`pinkha-structural-editor-v2`. The current read retains the complete
`pinkha-torah-quote-insertion-v1` window. No internal Object receipt is substituted
for the public mapper's response.

The existing paragraph edit separately tests prepare, owner reopen, status and
commit before the quote-body operation. That remains evidence of the selected
native method. It is not relabeled as the exported quote-body operation's
pre-commit lifecycle. Existing paragraph Return and boundary-backspace assertions
also remain unchanged.

The original text contains Hebrew, non-BMP scalars and NFD bytes. Full current
reads retain every effect, original source capture, native order and opaque
canonical field. `LocalAddSeq` and `LocalApplySeq` are exported unchanged. The
test's existing local-counter normalization is used only for its equality check,
never for the exported public bytes.

## Optional, bounded producer input

An ordinary invocation with neither variable set produces no export. The
reviewed native qualifier must supply both:

- `PINKHA_STRUCTURAL_COMPLETE_PUBLIC_VECTOR_ROOT`: a fresh absolute output path
  below `/mnt/development/projects/evidence/pro02-structural-complete-window-native-20261202`.
- `PINKHA_STRUCTURAL_COMPLETE_PUBLIC_VECTOR_INPUT`: exactly
  `public-vector-input.json` beside that output directory.

The immediate physical parent must already exist with mode `0700`, without a
symlink path; the input must be a regular `0600` file. The qualifier owns creation
and ownership validation of that private run directory. The test creates only
the fresh output directory and its files under the original process identity.

The strict input JSON has exactly these fields:

| Field | Required value |
|---|---|
| `contract` | `pinkha-structural-complete-window-native-vector-input-v1` |
| `sourceCommit` | Actual executed source commit, 40 lowercase hexadecimal characters |
| `sourceManifestSHA256` | SHA-256 of that joined source's tracked complete-window manifest |
| `gateInputSHA256` | SHA-256 of the immutable actual producer gate input |
| `selection` | Array containing only `TestStructuralEditorCompleteActualANYStoreEditingAfterQuote` |

Unknown fields, trailing JSON, partial configuration, a selected subtest instead
of both cases, or a reused output path fail explicitly. The input is bounded to
8 KiB. Source/provenance labels are supplied by the qualifier; their syntax does
not authenticate them. The test does not run Git, derive an execution result or
claim that an input hash itself proves native authority.

## Output and final-success boundary

The helper serializes each allowed actual public DTO immediately into owned
memory. Prepare and commit wrappers are captured inside the existing helper
before later owner work; the original inner-record return and native journey
remain intact. Only the nine role/type combinations above are accepted, once and
in order for each case. The helper checks the shared object, Space, epoch and
actual proposal/receipt binding without inventing an HTTP or account-run scope.

The per-subtest cleanup checks the original final `SDK.Close()` result and clears
the fixture handle, so the original cleanup does not close it twice. The parent
export callback is registered before either subtest. It runs only after both
subtests and their cleanup, and refuses output if any failure was recorded.
No export directory or DTO file is written while either journey is still active.

There are exactly 18 DTO files, with deterministic safe basenames such as
`creation-v2-beforeRead.json` and `source-v1-statusAfterReopen.json`. Limits are:

- At most 12 MiB per DTO file.
- At most 64 MiB across all 18 DTO bodies retained in memory and written to disk.
- At most 64 KiB for the final manifest, in addition to the DTO aggregate limit.
- A fresh `0700` output directory and exclusive `0600` files; no overwrite or
  deletion of earlier output.

Each file is written fully, synced and closed. The final `manifest.json` is
written last, then the directory is synced. A write/sync/close failure fails the
test and leaves any private partial output in place. Even if a final manifest
exists before a later directory-sync failure, it cannot be qualified by a failed
producer result.

The output contract is `pinkha-structural-complete-window-native-vectors-v1`.
Top-level fields are `contract`, `sourceCommit`, `sourceManifestSHA256`,
`gateInputSHA256`, `selection`, and `cases`. Each case contains `rootKind`,
`testName`, the original public `binding`, `epochCID`, and `files`. Each file entry
contains exactly `role`, `path`, `bytes`, and `sha256`. The binding uses the
original public DTO's field names and values. No network/account-run observation
is fabricated; those belong to the separate actual bound transport.

Only the allowed public DTOs are serialized. Native raw envelopes, provider
credentials, signing keys, configuration files, native databases and private
journals are never exporter inputs or outputs. Synthetic source capture bytes
and opaque native canonical content remain intact within the public reads.

## External custody and Swift use

The actual runner must verify source HEAD, the full required source closure,
locks and exact input before and after execution. After success, a separate
custody receipt must bind the actual source/input/result/log hashes and output
manifest hash. Root review of that joined packet is still required. The test
cannot know its future runner-result hash; it must not manufacture one or make a
self-certifying success field. Missing/partial output or a failed producer is a
hard corpus-admission failure, never a fallback or skipped component test.

This packet supplies genuine DATA for the proposed Swift complete-window parser
and original protected-journal checks. Contradictory/tampered component variants
must retain their DATA-only label. Neither these DTOs nor a protected journal
fixture can manufacture a successful bound HTTP acknowledgement.

Actual capabilities must come from the original authenticated structural
`GET capabilities` endpoint. Its complete-window availability is distinct from
the unchanged false runtime qualification and activation flags. A future bound
HTTP gate must retain real `complete/keyboard`, `complete/prepare`,
`complete/commit`, `complete/status`, exact replay and `torah-quote/read`
responses under one actual session. ACK-before-retirement and awaited drain
require that separate genuine lifecycle; they are not established by this
native Store export. No capability override, additional HTTP engine or positive
Swift mutation acceptance is introduced here.

No compiler, test, service, Apple build, runtime or publication was invoked when
authoring this source revision. The sole future native selection remains the
existing method above, after explicit reviewed replay-fix/source composition.
