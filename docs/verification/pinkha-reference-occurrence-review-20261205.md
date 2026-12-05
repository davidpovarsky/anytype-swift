# Review recognized references by original occurrence

Date: 2026-12-05
Conversation: conv-255b921ab603498188a57fe1ea49dfdb
Worker: agent-30674a23edc04dc3b3771c6d255c64dd
Base: 84f5a81a35d5c22c3143a55ce1a5fdf01b816714
Implementation tested: 45abf33be753f61ff02b1930fd3d5718f8686926
Branch: codex/chatgpt-wave15-next-reference-review-20261205
Requirement: https://app.asana.com/0/1219604672449660/1219878105398561

## User workflow

The original recognition sheet now groups alternative references by their exact mention in the selected excerpt. Repeated mentions at different positions remain separate, and overlapping mentions retain their original independent ranges. Selecting a mention underlines it in the original excerpt and scrolls there; Next mention and Clear highlight are available. Users can dismiss an occurrence's suggestions and restore them without another recognition request. All dismissal state is temporary.

Reference confirmation still calls the original save path. Highlighting, navigation, dismissal and restoration cannot save or remove a link. The original consent, selected-excerpt upload limit, current-selection validation, request lifetime and canonical association bridge remain intact. Close, save and the complete original bridge were compared byte for byte with the base. The original recognition service and interaction model are unchanged.

The new downstream review validates exact original UTF-16 scalar ranges and citation bytes. Invalid ranges, surrogate splits and canonically equivalent but byte-distinct citations cannot become review actions. A returned partial-grapheme match receives whole-grapheme visual emphasis, while its actual candidate range stays unchanged. The original native Text is composed from verbatim parts; no replacement editor, source rewriting, synthetic whitespace or Unicode normalization is introduced. Unplaceable suggestions are disclosed explicitly.

## Executed focused acceptance

Mac1, original complete PinkhaKit package, job job_e5d2510280cc:
- Seven new PinkhaReferenceCandidateReviewTests methods: **7 PASS, 0 failures**.
- Started 21:29:44.158660 UTC; ended 21:30:32.998344 UTC.
- Test suite 0.008 seconds; complete package build 42.52 seconds.
- All 224 package/task input files were identical before and after the run.
- Original Package.swift and Package.resolved were retained; actual TorahInspectorKit checkout fc4b0aca347e6ad9f9172231b3f06d0fba184fea was clean.
- Both workspace and package mirror configurations were absent before and after execution.
- Exact modified App View grammar parse: exit 0. This is syntax, not App typecheck.
- Previously accepted recognition and interaction tests were not replayed.

The new checks cover the unchanged captured public response fixture with its 24 original candidates; repeated mentions and byte-distinct ambiguous alternatives; focus/dismiss/restore lifetime; Hebrew niqqud, decomposed Latin, emoji and regional indicators at whole grapheme boundaries; invalid and overflowing ranges; overlapping mentions; and fresh/empty review state. The captured fixture is an earlier actual public service response. This run made no live HTTP request and sent no private text.

Command:
```text
xcrun swift test --package-path /Users/m1/builds/pinkha-next-255b921a/reference-review/Modules/PinkhaKit --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-reference-review --cache-path /Users/m1/caches/pinkha-next-255b921a-reference-review --disable-automatic-resolution --jobs 2 --filter PinkhaReferenceCandidateReviewTests
```

## Exact source and retained evidence

SHA256:
- Review helper: fd10901349f32e66e55abf9abc25ed4c0a9290a3ef13c144add9447c6289cb5e.
- New tests: 7cd3056d735b7596f0783e42f1f81c28f438ee79cc35f54c73608b4870ca31c2.
- App View: 695bd0e93ca7a9e0587f5fe1c74d719fa1ee1941aaa086806a4d34e837078024.
- Full native log: db4dd04c1044eb9cca48f075f9d3c970efc185c5924dcdad73ba5ec4ca9436f4.
- Preserved original close: 172 bytes, ab974536d66653a562b2e58e6bed19f1bd5af9d19e3dd45cba64dd066a855080.
- Preserved original save: 877 bytes, c96cbff739a5da50e31c9e91d5cb2d18787204c91b9fc93d950aa0972460f72e.
- Preserved original association bridge: 1,121 bytes, 99cd4254ac3767ce271cae1f4378237ed3e8a4699d3fa4495bac3952f71adce6.

Full before/after manifests, terminal receipt, full log and grammar output remain in /Users/m1/builds/pinkha-next-255b921a/reference-review-native/r1 on Mac1. Source was normal-pushed and independently read back at 45abf33be753f61ff02b1930fd3d5718f8686926.

After those successful operations, Mac1 Sentinel began returning internal resource-unavailable errors even for read-only scripts. The attempted packet-sealing call did not return a successful receipt. A sealed packet, test-binary checksum, second-host packet intake and encrypted-archive upload are therefore **not asserted** here. The source and original test output remain retained; host recovery and artifact readback are separate pending work.

## Open product acceptance

Mounted original App UI, scroll/focus behavior, exact selection/copy, VoiceOver, RTL layout, actual iPhone/iPad, confirmation/reopen/Undo and original writer qualification remain **NOT_RUN** for this addition. Component tests and syntax checks do not close IDEA02 or grant a broad product/release PASS. Original service, SDK, native writer and full-App owners remain unchanged.
