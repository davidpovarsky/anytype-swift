# Pinkha test path ownership

The comparison starts at `7e721162456b89bf057a46d27f1ad1b1d3eaea97`.
The shared ancestor with [anyproto/anytype-swift](https://github.com/anyproto/anytype-swift/tree/d5650321577a209505a3277c8437b7608cff1cb9)
is `d5650321577a209505a3277c8437b7608cff1cb9`, measured against upstream
`develop` at `7f4faf14b1d14274564a182c223d408527ce028f`.

The initial case cleanup `95dfab8f` changed the spelling of upstream test
paths. Its correction restores 91 paths and the Quick Capture preparation
references. These include 73 unchanged upstream files, two locally modified
upstream Quick Capture tests and 16 local Services additions. Their exact
starting contents and modes are preserved.

Comparing all 5,802 ancestor file paths with the starting and corrected trees
shows no change in presence, blob or mode. The one ancestor path already absent
at the start was `AnyTypeTests/AnytypeTests.xctestplan`. Its existing local
placement under `AnytypeTests` stays unchanged. The Xcode project is unchanged.

The remaining 106 exact-content moves are fork additions. Their 84 introducing
commits record 80 Pinkha tests, six project scripts, one local editor test and
19 validation records. Each retains its original blob and mode. The Pinkha
tests use the existing `AnytypeTests` synchronized root. Moving them back
under the other spelling made the original native acknowledgement source
check fail on a case-sensitive volume.

The retained files have no whole-blob match in the reviewed upstream
`develop` history. A comparison of six consecutive substantive lines in
the retained Swift, Python and shell files surfaced the same six named
`createObject` arguments in the local Torah middleware probe and upstream
homepage code. The probe was added in `fe3923d9`. It calls the existing API
with its own test inputs. The upstream implementation remains in place.

## Remaining directory spellings

Counting normalized, case-folded Git paths including directory prefixes gives
11 collision groups at the starting tree and four after correction. No complete
file paths collide. Three groups come from upstream, covering the test root,
`Markdown` and `Markdown/Mocks`. The fourth is the mixed `Services` subtree.
Both Services paths stay intact to preserve source placement and membership.

For exact source inspection, create a fresh checkout on case-sensitive Linux
storage or a case-sensitive APFS volume. Verify that `AnyTypeTests` and
`AnytypeTests` exist as distinct directories. On a case-insensitive volume,
use the Git tree to inspect the recorded spellings. Changing Git's case
configuration cannot give the filesystem two distinct directory entries.

The focused Linux check materialized 321 test, tool and reference paths and
verified their bytes and executable modes. The following suite passed 92 tests.

```sh
cd Tools/PinkhaSimulatorGate
python3 -B -m unittest test_current_properties_products test_local_properties_origin \
  test_t5_host_actions test_t5_native_account_retry test_t5_native_account_retry_pending \
  test_t5_remaining_freshness test_text_native_ack
```

Xcode registers the existing `AnytypeTests` synchronized group. A case-sensitive
checkout keeps the two directories separate, so this source check cannot
establish that Xcode discovers tests in both. Native target discovery and
product acceptance remain with the application owner.

## Local Services tests after the correction

A follow-up to `c2c596af` keeps all 32 files in `AnyTypeTests/Services`
at their original paths. These include 16 inherited files and 16 fork
additions. The opposite directory, `AnytypeTests/Services`, contained
17 fork-added Swift test files. They now live in
`AnytypeTests/ServiceLifecycle`, inside the same Xcode synchronized root.
The tree contains three remaining case-folded directory groups, all inherited.
The upstream path comparison and the case-sensitive checkout guidance above
still apply.

Git history records each of the 33 local additions individually. One file,
`QuickCaptureSpaceConflictConfirmationTests.swift`, was first added in
`881e13dd` and received its former path in `04937f65`. The follow-up keeps
every moved blob and mode, Xcode project, scheme, test plan and app source
unchanged. The 17 files have no whole-blob or six-consecutive-substantive-line
match in the reviewed upstream history. The reference check covered 16,221
repository paths, including build scripts, source, configuration and older
evidence checkers. Historical checkers for specific source snapshots keep
their original paths. No active loader or symbolic link needs an update.

The application scheme selects the checked-in test plan. Its
`AnytypeTests` target (ID `03C5C53F22DFD90C00DD91DE`) owns the
`AnytypeTests` synchronized root. None of these files or directories is
excluded or explicitly duplicated in the Sources phase. The membership check
compares both case-sensitive and case-folded views. Apple Swift 6.4 on Xcode 27
parsed the 17 files containing 363 test methods. Native parsing and static
membership checks do not execute the application-hosted XCTest suite.

The clean case-sensitive checkout verified 283 paths against Git. The
synchronized Swift set retained 187 files with exact casing and 273 when
projected onto a case-folding filesystem. On the first Xcode 27 Mac the
decoded group, test plan, exceptions and 17 content hashes produced identical
before and after records with SHA-256
`f31025918b281807838097e6aed1fdb256b9eb16248cddd61a8e9de7564bfc54`.
On the second Mac the Swift parse trees matched after normalizing the source
directory and transient compiler addresses, with SHA-256
`e541d87e7e36775c98eb31e45aa22831771c18ff5d84be976ad51c15291535cc`.
