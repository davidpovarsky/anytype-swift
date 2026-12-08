# Revision bookmark identity integrity

Task: 1221275045435624. Parent: IDEA07 / 1219878944126484.
Owner: agent-e5f3e53795564c35a8d9e0db3f7368b4, run chat-3c33b21eeb3f4aae90058dc1f3074308.
Base: 83eac610282470663ef9ae493070ee4576f07d49.
Branch: codex/chatgpt-wave15-next-revision-bookmark-identity-20261208.

## Product defect and correction

The original revision bookmark decoder requires every bookmark identity to be nonempty. The original merge method checked the native revision identity and name but omitted the bookmark identity. A caller could therefore submit a bookmark with an empty identity, have the original compare-and-set acknowledge the write, and leave metadata that the same store refuses to reopen.

The correction adds `!item.id.isEmpty` to the original validation loop before any compare-and-set. It uses the existing `invalidRevision` error. All additions are validated before the single existing write. The metadata schema, 262,144-byte limit, 256-bookmark limit, name limits, native revision semantics, CAS protocol, readback check and historical recovery behavior are unchanged. Nonempty opaque identities remain valid; no UUID restriction or normalization is introduced.

This is a source-level control-flow finding, not a claimed executed Native failure. This consumer stores names for existing native revisions. It does not implement or change native history, checkpoints, restoration, Journal, storage, the writer or provider.

## Original fixture coverage

All twelve existing test methods and every original helper remain byte-identical. Three methods are appended to the original XCTest class:

1. Empty identity on an empty store must throw the existing error, perform zero writes, leave raw metadata absent and allow a fresh store to reopen.
2. Empty identity in either position around a valid recovery addition must perform zero writes, preserve the exact previous UTF-8 bytes and preserve fresh reopen, including Hebrew and multiscalar names.
3. Valid non-UUID opaque Hebrew identities must survive merge, reopen, the original idempotent retry behavior and removal without changing identity or name bytes.

No assertion, input, count, size limit, original fixture or acceptance threshold was weakened.

## Ownership and validation

Current Asana, GitHub, Heartbeat and registered GCP/Mac1/Mac2 sources were checked before the two-path claim. The prior completed consumer and fixture handoffs explicitly released this exact scope. The separate naming UI scope reserves different paths. Original revision providers, checkpoints, writer/Journal and naming UI remain excluded.

The exact owned files are:

- `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionBookmarks.swift`
- `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaRevisionBookmarksTests.swift`

The retained complete private ownership proof is `complete-exact-bookmark-source-ownership-r1.json`, 737,935 bytes, SHA256 `bd38b05d7fbe2fe52f3f7fdcaa354463b69b27d20b99547f7ec054e89074361e`. Both sequential original Mac ownership readers exited zero; all observed Git child groups and GCP SSH transports closed. Unreadable/missing registrations and bounded discovery truncation remain unknown and are not a release.

The complete two-file forward/reverse proof and patch accompany this delivery. The GCP whitespace check produced no stdout or stderr (git diff exit 1 denotes the two-file difference). No Swift compiler was invoked and no Native regression, App, UI, device or TestFlight test was run for this change. Native baseline/candidate qualification remains required before acceptance; this task stays open.

The contemporaneous separate Core40 candidate R6 job does not test these Bookmark files or qualify this change.
