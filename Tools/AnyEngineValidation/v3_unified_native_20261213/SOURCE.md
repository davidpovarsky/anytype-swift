# Unified Heart + Any native successor source

The real native commit is de1ac2132439604a3e62fe141f8a1f781181afc5, parent
16c5d90bd3393dd19eac8e6f1a69875ea12e45d1. Its 5,199 files retain every Any
postimage from the iOS Bonjour adapter and all 27 witness files. There are
158 changed/added paths, 63 additions and no deletions.

The Heart addition is the complete original PR3386 comparison
5ffd2854e89ccd723fee0106d8d2b6719f019481 to
5e5c5ab0c93df687d2781c7c4de0af2016ca8a36, plus original fixes
840697460588f3d2cf43ec6d5b878bdcc6fa0b5c and
0ba57a410ead5db57d3af4ed118f60392e84ea00. The necessary any-sync delta is
the original v0.13.8 to v0.13.11, while the custom witness remains exact.
This is a composed fork with a real native Git parent; no shared ancestry
with an unavailable historical upstream Heart pin is asserted.

The original pinned anyproto gogo producer generated the four changed
Go protobuf files. A baseline run is preserved with byte equality false:
gzip representation and formatting differ. A separate exact descriptor
and Go-token comparison passes. The candidate protocol check retains
every original declaration, field, enum, option and all 358 old RPCs,
with only the declared upstream additions and AccountGlobalP2PSet (359).

The source carrier uses the original e305 materializer contract. Its
603 members total 22,455,547 uncompressed bytes. The native manifest,
all physical modes, real Git component trees and authority map are
bound before a build. All four sourcePins now identify this actual
unified Git commit and the named component prefix. Historical component
pins remain provenance in the source composition.

The existing original five-phase CI producer will be selected explicitly
in a subsequent commit. It must build both arm64 Apple slices in one run,
retain the original graph/toolchain/resource/process gates, preserve all
377 public C functions and all original Objective-C declarations, and
typecheck both actual original consumer adapters against the new library.

The old Any driver is IPv4-only and supplies no TXT entries. The original
driver source, exact blob/hash and Announce/Browse behavior are included.
The new iOS route uses the existing system DNSService host; its automatic
host record differs from the old peerId hostname. Do not claim IPv6,
TXT or interface-scope behavior that the old callback did not expose.
Both-engine LAN discovery/data sync, multiple instances, cancellation,
restart, background transitions and real permission behavior still need
native/device acceptance. The current Release multicast requirement and
disabled discovery flag are unchanged. This source is not App, signing,
runtime, LAN or TestFlight acceptance.
