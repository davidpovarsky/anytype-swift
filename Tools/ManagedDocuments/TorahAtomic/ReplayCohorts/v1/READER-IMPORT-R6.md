# Reader fixture R6 import correction

Status: **SOURCE_ONLY_NOT_COMPILED_NOT_RUN**. Exact parent: `026f0321c23d053528a88f3ff3f46ec22d91ff3f`.

## Actual R6 observation

The Reader/ANY gate stopped before any test method ran. The original readonly compiler reported that `torah_quote_reader_linux_test.go:23:2` imports nonexistent `github.com/anyproto/any-sync-sdk/index`. No package installation or module mutation was attempted.

Retained R6 result: `/mnt/development/projects/evidence/pro02-torah-atomic-native-20261202/native-r6/result.json`, 7,525 bytes, SHA256 `06080248e06f0a726803782fd502f3dde7c6198177e2d2a2c7e2c01dea542ccb`.
Private 249-byte compiler log SHA256 `96e2bcefb3f1e588f1fe72175898dfc97de73dce6c0bcf60fd97e516c43ab6db`.
The sole started Go process exited1, was reaped and drained without signals. All5,323 source files and ten locks were unchanged. Reader/ANY test methods and both corpora remain unexecuted/absent.

## Exact correction

The original SDK defines `ApplySeqField` in `internal/crdt/applyseq.go` as `"_applySeq"`. The same SDK's original conditional-write and row-CAS implementations use `crdt.ApplySeqField`. The fixture already imports this original CRDT package.

Remove only the nonexistent index import and change the single record-field reference from `index.ApplySeqField` to `crdt.ApplySeqField`. This preserves the original query over editor rows (including deleted rows), actual maximum sequence and original asset conditional-write API. No literal replacement field, new library, dependency, module/lock, production source or validation bypass is introduced.

All25 actually passing R3a/R4 method bodies are unchanged. Their receipt/source attribution stays intact. The five Reader/ANY selectors and all ANY bodies remain unchanged; the Reader body changes only this qualified reference. A future exact five-method gate must still compile and execute; this source correction makes no success claim.

## Remaining acceptance boundaries

The aggregate-prefix fixture is separately unresolved: R5's original four-minute context expired during commit before the prospective-budget assertion. Its result SHA256 is `43686df236bc5a68a7ba0dd8d79dbeefc27b035e7e16b00d3440a7b33e93c99a`. This correction neither reselects nor qualifies that case.

Any future seven-role/eighteen-role corpus must come from actual successful original Reader/ANY execution and receive separately scoped root DATA qualification. No whole31 native acceptance, runtime activation, Swift ACK, Apple build or three-application acceptance follows from this source commit.
