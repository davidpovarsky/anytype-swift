# Dedicated Xcode SDKSettings read mapping

Status: source reviewed and component tested. No dedicated runner, route variable,
descriptor, toolchain installation, native job or SDK acceptance is created by this change.

The canonical source used for this review is
`6f5bf8e2fa70d3d0508bacda43d0c86cffa1e885`.
The currently running canonical producer remains separate from this review branch.

## Why this adaptation exists

The qualified native donor preserves two historical absolute SDKSettings paths
under `/Applications/Xcode_27.app`. The existing physical Scaleway installation
is `/Applications/Xcode.app`, Xcode 27.0 / 27A266a. The two original Apple plist
payloads were read without modification and match the donor SHA-256 pins exactly.

The optional adapter changes only which existing physical file is opened for
those two historical members. It keeps the donor source, retained index, original
logical paths, member names, sizes, hashes, archive bytes and all original
restore predicates. Other native, Go, Python and toolchain paths remain literal.
A third Xcode path, an alias, wrong content, a replaced inode, a missing member,
a duplicate member or a rewritten index is refused.

The real native preparer supplies this optional reader only after the dedicated
runner descriptor and actual environment are admitted. With the route unset or
empty, the factory returns None and the original restore result shape and behavior
remain unchanged. The original nine transport controls still call the unmodified
default API without this opt-in.

## Runtime checks and evidence

The dedicated route selects the existing physical DEVELOPER_DIR explicitly.
The default GitHub-hosted route retains its original Xcode_27 path. No symlink,
rename, global xcode-select, copied toolchain or environment identity impersonation
is used.

Before the two reads, the adapter verifies actual Darwin/ARM64 runner admission,
the exact native donor, four small pinned Xcode metadata files, the actual Apple
signature, Xcode build, SDK versions and selected physical SDK directories.
Command failures and actual output are retained in NATIVE_TOOLCHAIN_CHECKS.json.
The observed file descriptor and named file must agree before and after each read.
NATIVE_TOOLCHAIN_PHYSICAL_READS.json separately records original paths and physical
read paths; it never replaces or edits NATIVE_RETAINED_FILE_INDEX.json.

These Apple commands have NOT been executed by this source review. The component
signature-failure case uses an explicitly mocked process; it does not prove a
Mac signature or an SDK build. The inline codesign requirement uses Apple's
documented leading equals syntax:
https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements/

## Actual component qualification

The retained Linux result records 53 real source component cases:
20 original runner-route cases, 18 two-path cases, 6 transport integration cases,
and all 9 original private-transport cases. All completed without skips.
The two SDKSettings fixture bytes are the genuine captured Apple files; temporary
descriptors, outer transport/index authentication and native payloads in these
component cases are explicitly synthetic. There were no native builds, actual
Apple commands, private asset downloads or GitHub identity acceptance.

The first Windows attempt is retained as a failure: one negative route fixture
used the path that is now intentionally accepted, and Windows Python3.12 lstat
versus fstat reported differing ctime values. Only the negative fixture literal
was corrected. Production file-identity checks were not relaxed; they were tested
on actual Linux. The first GC invocation was refused before creating its root
because the Sentinel service account did not own the project directory. The same
controller then ran under the already authorized d_povarsky project owner; parent
permissions were not changed.

## Activation remains separate

Before any dedicated activation, publish reviewed source, create and validate the
real per-role runner descriptor, align the existing downstream admission's exact
descriptor path contract, admit all required physical tools and capacity, and run
the original push/attempt1 workflow with all full SDK gates unchanged. Source
controls do not grant that acceptance. No second producer may overlap the current
canonical SDK run.

All original product source, native ABI inputs, generated sources, package pins,
adapter inverse predicates and native/Release workloads stay unchanged. The
complete unchanged source/inverse guard must pass on the frozen review commit.
