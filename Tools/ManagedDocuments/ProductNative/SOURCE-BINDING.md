# Qualified source-v1 native successor

This is an additive, explicit artifact lane. The retained d527 managed runtime,
its controllers, its source profile, and its previous receipts remain unchanged.
The source-v1 successor must be built from its complete exact source closure; an
older d527 or superseded bf7729 binary cannot satisfy this profile.

| Selection | Native source | Manifest | Artifact location |
| --- | --- | --- | --- |
| verified-unified-managed-v1 | d5279d963e2ae43d554956981fd7e484e19bdfe4 | 33cf4cfc3822cd314033e01c3e20a50e830b4bd4f3f90e051e487cbec6127601 | Dependencies/ManagedMiddleware/Lib.xcframework |
| verified-unified-managed-source-v1 | 061dde6aa875bd275e1f45ce0763bee6de0d59b1 | bb18b8efe025eb47360d02f53ab2446fd5f708c1f63930452d6fcc46c876035a | Dependencies/ManagedSourceMiddleware/Lib.xcframework |

The new public native build case is
AnyEmbeddedBuild.pinkhaUnifiedManagedSourceV1. It is compiled only when the
new artifact selector is active; AnyEmbeddedBuild.linked then returns that
case. The original runtime still checks both the exact linked build and the
complete native runtime version before starting. The public profile is
ProtobufMessages.PinkhaUnifiedManagedSourceRuntimeProfile.

Both selections use one dynamic ProtobufMessages library containing the original
Heart and Any exports with one Go runtime. PinkhaAnyRuntime declares no separate
AnyLib binary in either combined selection. Existing account, generation,
authentication, signatures, ACL, TLS, native source checks, and OS protection are
unchanged. Source-v1 is still an explicit managed-content experiment, separate
from the encrypted Anytype path.

## Source qualification and materialization

freeze_source_binding.py pins the exact qualification JSON SHA-256
490b60039e0068ede98f83481ef08aa52de0c0a8a04a9951db754e590dd4d918,
the frozen source commit and tree, and the immutable d527 profile. It derives
the entire source manifest from committed Git blobs, preserving executable modes.
All 47 additions/modifications must match the qualification's bytes, SHA-256,
Git blob, executable bit, and modified-file baseline hash. Deletions, renames,
unexpected paths, and uncommitted source bodies are rejected.

The derived closure is 5,203 files and 93,323,404 bytes. The source profile SHA is
89393cabef49e81d4d4d5cf45a489a56b68d3d00bbeb426bfde00b089905cd45.
The overlay packet is 405,100 bytes with SHA-256
e13bf4e4d2eef770e686167dc00bba558f5d7b75c390808e8f0b4b3f1d487615.

All fifteen native qualification cohorts retain their actual source commit,
command exit status, selected passing cases, and original receipt/log hashes.
Only the new global/bound public-Host capability-discovery gate ran at 061dde.
Earlier source, asset, overflow, identity, and peer cohorts are reused at their
recorded inputs; partial failed commands remain recorded as partial evidence.
The superseded bf7729 freeze is preserved, and no bf7729 Apple producer ran.

materialize_source_binding.py requires the original d527 complete source
manifest and the exact source-v1 overlay. It creates a fresh sibling source
directory and verifies every resulting byte. It never mutates the retained
source, its native dependencies, or a prior artifact.

~~~sh
python3 Tools/ManagedDocuments/ProductNative/materialize_source_binding.py \
  --retained-source /absolute/retained-d527/source \
  --overlay /absolute/native-061dde6a-overlay.tar.gz \
  --destination /Users/m1/builds/notebook-managed-source-v1-bb18b8ef-20261201/source
~~~

## Apple producer boundary

build_source_binding_apple.py and build_source_binding_macos.py retain the
original producer checks: Go 1.27.4, native module graph/checksums, exact native
dependency inputs, original gomobile bridge, complete pre/post source validation,
one Go runtime, required Heart/Any symbols, generated Swift ABI typecheck, and
full artifact inventories. The original d527 iOS controller hash remains pinned.
Go jobs are bounded to two; each producer records its own exact command and exit.

The iOS producer reuses the original dependency archive SHA
a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159.
The macOS producer retains the original Darwin Tantivy input and exactly five
conventional framework symlinks; it does not admit arbitrary source symlinks.
Generated bridge modules are the only module files derived at build time.
The original native modules, module graph, and checksum policy remain protected.

The new native version is:
v0.5.0-pinkha.unified.managed.source.1-bb18b8efe025eb47360d02f53ab2446fd5f708c1f63930452d6fcc46c876035a.

Materialization and producer source review are not native runtime acceptance.
At this source checkpoint, the new simulator/macOS native binaries, new public
Swift source probe, and actual two-process restart probe are NOT_RUN. Their
receipts must identify this exact successor, actual toolchain and binary hash.
No existing d527 acceptance result is relabelled as source-v1 runtime acceptance.
The headless macOS slice does not qualify a UIKit editor on macOS.
