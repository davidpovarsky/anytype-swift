# Original live ACL fixture: compile-only acceptance

The first actual compiler invocation passed on source
63a438a60e0d7eabd0e003532d1fa98b4a5b3ebd, using native production
2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb unchanged. Only the reviewed new
live ACL fixture and its guide differ from that production source.

The compiler used original Linux Go 1.27.4, readonly modules, race
instrumentation, two workers, GOPROXY=off, GOSUMDB=sum.golang.org and a
2 GiB Go memory limit. The exact tags are mobile and
pinkha_managed_live_acl_acceptance. Compilation took 86.327 seconds,
exit 0, with no compiler diagnostics. Go version -m confirms the toolchain,
race instrumentation and exact tags.

All 5,259 native module source files and original Git modes, all three
original service source trees, and all 16 original module/workspace lock
files were verified before and after compilation. The separate owned
seven-module workspace reuses the same three service source directories.
Its 775 selected modules and seven main modules match the actual service
build graph.

R1 stopped in preparation before any compiler invocation. The original
pre-build service graph omitted 227 GoModSum metadata fields. R2 fills
only those absent fields from exact Path+Version/go.mod entries in the
immutable original service workspace sum; one addition is in a replacement.
All 227 additions are recorded. Existing checksums and all other identity,
version, replacement and non-filesystem metadata remain exact. Both
original graphs and the stopped preparation are retained.

No resulting executable, SDK owner, live test, daemon or bootstrap was
started. This is not account grant/revoke runtime acceptance. The
retained exact server-live.test is recorded in closure.json and remains
at its external evidence path for the later authorized single selection:
TestUnifiedManagedAccountACLRevocationAcrossPeers.
The executable is not included in the documentary archive or Git packet.

closure.json binds all documentary files, the independently read-back
ZIP, and the separately retained executable. Product source, original
locks and the existing Apple profiles remain unchanged.
