# Torah native R1: seed row access correction

Status: SOURCE_ONLY / NOT_COMPILED / NOT_RUN.

## Observed input and failure

The single native gate job_23c4837bdd07 used exact source
d97506d0fa73cdd5df7a9a47325663f1104d57bd. Phase 01 exited 1 before the
other two phases. Three selected controls passed: the two original
migration-intent journal methods and
TestManagedSourceStructuralGuardRechecksFinalACLFrontierAndStoredPair.
There was no test FAIL or SKIP marker. Eleven intended methods did not run.

Retained result SHA-256:
3233f60d81ae9f1579c21fa230747ecde549a4fe44a77657b546bac474f8d1e4.
Retained phase log SHA-256:
5815ee415d82e1ece8effe38d701d7411db9442938aaee2ee6fb203b3045cbb7.
Both remain under
/mnt/development/projects/evidence/pro02-torah-atomic-native-20261202/native-r1.

The Object compiler reported epoch.seed.nativeRows at
internal/object/torah_quote_projection.go:277. The CRDT test package also
reported two missing test-only refresh helpers; those are a separate
fixture-closure repair and are not changed here.

## Exact production correction

The original structuralNativeEditorSeed owns
cells *structuralNativeSeedCells, whose nativeRows retain the exact
canonical bytes. structural_editor_seed.go:23-40 documents that ownership;
its original seed budget uses cells.nativeRows at lines 51-74.
structural_projection_seed_cells.go:32-38 declares the retained field and
lines 414-420 clone its bytes before storing it.
structuralEditorBatchEpochValid already rejects a nil seed.cells.

The quote prefix work budget now traverses epoch.seed.cells.nativeRows.
The charge expression, limits, canonical rows, signing, reducer and public
interfaces are unchanged. This is the only production hunk.

The original d975 checkout, gate inputs and results are preserved. No
compiler or test was invoked for this successor. The three passing controls
remain scoped to d975 and their unchanged production inputs; no new pass is
claimed by this source correction.
