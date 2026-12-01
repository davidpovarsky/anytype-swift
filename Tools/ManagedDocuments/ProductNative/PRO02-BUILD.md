# PRO-02 original native source build

This successor freezes native aggregate d5279d963e2ae43d554956981fd7e484e19bdfe4,
tree 592d3e4eac3be710d8e387de521c0b80ace4ffb4, from the original Heart, Any,
Any Sync SDK and Any Sync sources. The full source manifest is
33cf4cfc3822cd314033e01c3e20a50e830b4bd4f3f90e051e487cbec6127601:
5,168 regular files and 93,092,167 bytes.

The retained fe2c7b8 native artifact remains the earlier accepted asset build.
It does not contain the new Unified Documents mutation, query, history and
restoration endpoints. This profile requires a newly built artifact from the
final source and rejects the retained runtime's version. Existing source files,
source materializers and their evidence remain unchanged.

## Source closure

freeze_pro02_source.py reads the immutable native Git archive. It compares all
files against the verified fe2 full manifest and requires the eight changed
bodies to match qualified-native-source.json exactly. Existing source modes are
retained in the fresh private tree; new files use Git's executable distinction.
It writes pro02-profile.json plus the source delta, with complete before/after
inventory bound by SHA-256. No uncommitted file supplies a source body.

The reviewed delta is 310,044 bytes, SHA-256
eaf86fab5846cae562eb26a7f56d127737eeff19a28ec2c8f4f45b6c04aa0620.
Its retained path is
/mnt/development/projects/evidence/pro02-native-editor-20261201/native-d5279d96-overlay.tar.gz.

The profile digest is
462845419473b5e18e79ea0292d8915923dc85b1bea9e462e41489ae08a0504f.
materialize_pro02.py admits only that profile, original source closure and exact
delta. It checks the archive inventory before writing, creates a new private
source tree, and verifies every resulting file's size, hash, mode and link count.
The original retained tree is read only.

## One simulator build

Use the exact committed successor controller checkout and a fresh root:

~~~sh
python3 Tools/ManagedDocuments/ProductNative/materialize_pro02.py \
  --retained-source /Users/m1/builds/notebook-managed-unified-ec3fdc8a-20261201/source \
  --overlay /Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/native-d5279d96-overlay.tar.gz \
  --destination /Users/m1/builds/notebook-managed-unified-33cf4cfc-pro02-20261201/source

python3 Tools/ManagedDocuments/ProductNative/build_pro02_apple.py \
  --root /Users/m1/builds/notebook-managed-unified-33cf4cfc-pro02-20261201 \
  --slice simulator \
  --native-dependencies /Users/m1/builds/notebook-managed-unified-ec3fdc8a-20261201/native-dependencies.tar.gz \
  --controller-sha EXACT_SUCCESSOR_CONTROLLER_COMMIT \
  --go-jobs 2
~~~

Perform the managed storage status/plan and current budget admission before the
build. The controller also retains the original bounded parallelism, checksum
authority, source-before/source-after checks and its own live disk floor.
Only the new owned build process group is stopped if its budget fails.

build_pro02_apple.py derives from the retained controller SHA-256
1451c7b0cc97e26e3fcabf640320a6513817629bd55ad5986796f726e8b2415b.
It changes the explicit source packet, native commit and generated launcher
selection. Its entry accepts a fresh slice; the old one-off historical resume
switch is not inherited. It retains the original Go 1.27.4 toolchain, qualified
764-module MVS, untouched native module declarations, exact native dependency
archive a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159,
and the original single gomobile invocation for Heart and Any together.

The generated Go launcher uses the new source manifest while retaining all
original module and checksum guards. Final evidence must verify the requested
arm64 platform on every Mach-O member, both original engine exports, exactly one
Go runtime, and the real generated Swift ABI. A successful binary build alone
does not establish app acceptance.

## Product acceptance

Only the owned Dependencies/ManagedMiddleware/Lib.xcframework is replaced after
a successful receipt and a separate before/after artifact inventory. The earlier
artifact is retained. The managed runtime profile in ProtobufMessages expects
the full new manifest and native commit. Other runtime selections are unchanged.

Hosted native and actual app tests execute after this exact source/binary
insertion. Their own source/overlay receipts distinguish the original Hanlin
consumer compatibility corrections. No release branch merge is authorized by
a source or compiler receipt.

The macOS native slice requires its own platform, dependency, framework-layout
and runtime checks. An iOS simulator artifact does not qualify it. Physical
device recovery and full three-app distribution acceptance remain with PRO-03.
