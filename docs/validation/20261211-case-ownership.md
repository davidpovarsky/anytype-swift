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
