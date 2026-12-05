# Original native image capture — PINKHA-NEXT

## Scope and source

This is the downstream native-image capture continuation of task
1221188924664201, parent execution journal 1221195729950908.
Parent conversation: `conv-255b921ab603498188a57fe1ea49dfdb`.
Reporter: `agent-3f0aa566e5f5467cb3a39b8f30884658`.

Base is `0896cfcb63056b23ae21e1eabacd97244ef562fe`, the existing immutable
image contract, on top of shared `763ad45fa92fa2d0d42663c9a2bf21d5dfc35533`.
The source uses the original Anytype raw protobuf, BlockFile converter,
FileDetails and .original image provider/cache. No provider, FileService,
SDK, Heart, Journal, RPC whitelist or original write-owner implementation is
modified. The old dirty Mac2 sidebar source and all historical evidence remain
untouched. Image Core/DOCX and PDF rendering have separate execution owners.

## Product behavior

- The already authorized exclusive export read now acquires images between
  the original before/after native and visible fences.
- Navigation does not fetch or decode images and keeps its existing export
  restrictions; an unavailable image never becomes an exportable empty block.
- Before the first provider call, the full native tree is checked for exact
  reachable identities, duplicate/cyclic references and the existing depth
  bound. Original ordering and repeated references to the same file object
  survive.
- Only completed original image blocks with represented presentation enter
  the provider. Unknown protocol/field metadata, other files, image-table
  content, background colors, non-top vertical alignment, explicit link/embed
  style and unjustified image alignment remain explicit refusals.
- Left, center and right native alignment, child blocks, original source
  citations and footnote anchors remain part of the exported image block.
- The original .original URL and default downloader/cache are used, sequentially,
  with cancellation and original owner/account/space/document checks around
  every await and before retaining results. A cancelled original nil result
  remains cancellation.
- The actual provider UIImage must be static, upright and backed by valid
  nonzero CGImage dimensions. The provider's data callback runs only after
  those checks. Original ImageIO then validates the existing immutable Core
  PNG/JPEG contract; pixel dimensions must agree.
- The returned bytes are retained exactly after the provider supplies them.
  They are not represented as necessarily equal to the originally uploaded
  file, because the original cache can serialize an image.
- Original file object identity, same-space metadata, non-deleted state and
  FileDetails.fileName are checked before/after acquisition and at final
  document projection. No URL, local path or credential is stored in the
  image payload. A provider failure discards the entire partial capture.

## Actual validation

On Mac1, 2026-12-05 21:09:38 UTC, Apple Swift
`6.4.0.34.1 / clang-2100.3.34.1` parsed the three exact new/changed Swift
sources using `xcrun swiftc -frontend -parse`. All three returned 0 and
all input SHA-256 values remained identical. This is grammar validation only.
The original `mac-storage plan` returned 0; the estimated incremental grammar
need was 10 MiB. The complete literal receipt is
`docs/validation/20261205-next-native-image-capture/grammar-receipt.json`.

Nine new original App XCTest methods cover exact bytes and repeated native
file identity, navigation without image reads, raw metadata rejection before
any fetch, tree identity and topology, UIImage rejection before serialization,
missing/mismatched data, context retirement after await, original nil
cancellation, and provider failure stopping later reads.

These nine methods are **NOT_RUN**: the original coherent Anytype App/Services/
Protobuf/UIKit graph is still under the existing original producer's gate.
No fake module, replacement editor, stubbed SDK, weakened assertion, duplicate
producer, replay of the CSQLite failure or App-pass claim was used. The closure
fixtures validate the consumer boundary when executed; they do not establish
live provider/cache/offline behavior.

## Remaining acceptance

The existing original producer must build the actual App with these sources
and execute the nine methods, followed by mounted export tests against real
original image blocks and cached offline images. Full PDF/DOCX image rendering,
mixed text/table/footnote completeness, live read-only permissions, cancellation
during a real fetch, cross-account/window invalidation, iPhone/iPad behavior and
TestFlight remain separate original acceptance gates. Extended image formats,
animated/oriented images, background styling, attachments and table images
remain unsupported and must not be reported complete.
