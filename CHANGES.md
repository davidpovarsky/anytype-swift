# Changes

Every fix, addition or adjustment: what it was, what changed, why, and what must not be broken.
Read the entries for an area before changing it. Newest first. Major choices are in `docs/FORK_DECISIONS.md`.

## 2026-12-26 — Sample channel: the approved texts are in the app

- **Was:** the code was ready, but without the text neither the signup nor the button did anything.
- **Changed:** `PinkhaSampleChannel.json` (21 documents) is a PinkhaKit resource. A new account gets the channel once; others add it from Settings.
- **Why:** the owner read and approved the texts.
- **Do not break:** no text changes without the owner's approval; a deleted channel does not come back by itself; Anytype's own first space is unchanged.
- **Tests:** `PinkhaSampleChannelTests`, `PinkhaHeartSampleChannelWriterTests`.
