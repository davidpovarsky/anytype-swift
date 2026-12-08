# Core40: bounded SwiftPM extraction sampling

The original candidate attempt `job_8a652e53d41c` failed before Native. The complete native receipt records an ENOENT at `allocated_owned_bytes` line380 during `original-resolve`; the resolver was stopped with -15 and tests_run remains0. Thirty complete original raw bodies (4,257,887 bytes) were decoded and checked against the original envelope and native receipt86be1f65. No candidate or baseline result is promoted to PASS.

## Change

The current source is `allocated_owned_bytes.protoc-extraction-r2.py` (e7844429), inserted into the original candidate controller only as a source-only prototype. All42 other top-level functions remain byte-exact. The original a909 native-intermediate, module-lock and PCM-temporary branches remain literal unchanged.

The added branch is eligible only for one retained, live, unreaped original-resolve process and an ENOENT under this attempt's exact `cache/source-packages/artifacts/extract/swift-protobuf/protoc/<uppercase UUID>` subtree. It checks the actual owner record and every surviving owned ordinary ancestor; disappearance is allowed only inside that temporary UUID subtree. The fixed extraction target and all its ancestors remain strict. Revived nodes must have the expected file/directory type and wholly present, owned, non-aliased ancestry. An old directory enumeration is pruned after retirement or revival and the existing second sweep measures current contents. Both allocated-byte samples remain bounded and the larger is retained.

Permanent artifacts, dependency checkouts, original sources, control inputs, pins, non-resolver phases, finalization, unknown/retired processes, non-ENOENT errors, symlinks, foreign ownership and incompatible node revivals remain strict. The two-sweep,150000-node and256-race limits, original disk/RAM ceilings and all post-resolve dependency/source/artifact verification functions are unchanged.

## Actual controls

All39 focused GCP controls passed in one real execution (9.22seconds). They reproduce the original file and directory failures; exercise real file/directory/whole-UUID retirement, relocation to the permanent artifact tree, revival and300 stale siblings; and check the protected scope/owner/phase/ancestry/type/error/finite-limit boundaries. The runner reuses all six original probe helpers. Its three retained Python Popen children exited0, were reaped and observed PID/PGID absent. The previously accepted36 PCM controls are reused as historical evidence and were not rerun. These are filesystem/process-ownership control probes, with modeled phase labels: Swift tests0, Native runs0.

The r1 source remains preserved. Before any probe execution, source review found that a revived directory still carried stale children from its old walk enumeration. The r2-only refinement prunes those stale children and measures the revived tree in the existing second sweep. It does not raise the race limit.

## Evidence and ownership

The original raw read `job_698abe6056a7` returned0 in2.73seconds; reader11841/11841 spawned no children, and its GCP SSH2616259 was reaped and observed absent. No separate reader self-absence is claimed. The original282,758,996-byte Mac archive and old workspaces remain untouched; its producer report is retained and this raw read is not an independent full archive acceptance.

Root14998aa0 separately retired only the ended Native2560/2048 future-growth/RAM forecast. Current Engine source commitment is64MiB disk/256MiB RAM; historical physical bytes, leases and ownership remain protected. Any new Native attempt requires a fresh namespace and separate actual allocation; the prototype is not executable authority and the consumed32c3 grant must not be replayed.

Current upstream SwiftPM source independently documents the same package/target/UUID extraction layout and subsequent removal. This supports the scoped interpretation, but the actual remover PID and equivalence to this Xcode binary are not proven. The observed lstat failure and original lifecycle, not an inferred upstream version, define this correction.
