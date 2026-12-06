# Original DOCX complete-content reader evidence

## Actual outcome

**FAIL — installed Apple QuickLook omitted the original footnote reference, target and JPEG.** This is a measured reader-compatibility failure, not a proven defect in the original DOCX writer. The original package still contains its exact footnote XML, reference, relationship and image.

One genuine `/usr/bin/qlmanage -p -o` invocation finished at **2026-12-06 08:32:08.537 UTC**. QuickLook exited 0; the independent content checker exited 1. Native PID/group 44973 both closed with ESRCH, no timeout occurred, and all 20 recorded input hashes stayed unchanged. No export, Swift compilation, SDK operation, simulator, GUI or global cache reset ran.

The input is the existing original ZIP3 artifact `1a228908d6f96122621395e1d0b84447088b32d3e768567fa3cc914468563f6d`, 15,471 bytes. Its actual original native export finished on December 5 at 21:24:52 UTC with three methods passed and 226 stable inputs. This reader run does not replay or enlarge that original acceptance.

## What was observed

| Original content | Native HTML result |
| --- | --- |
| Title “מסמך תמונות & מקורות” | Exact decoded Unicode text |
| Body “עִיּוּן English é 😀” | Exact original Unicode scalar sequence and order, including NFD e plus combining acute |
| External link on English | Exact text and decoded target `https://example.org/source?a=1&b=2` |
| One-row/one-cell table “תא ראשון” | Exact content and original row/cell structure |
| Body PNG, 32×16 | One attachment, encoded bytes exactly equal to original media |
| Note 1 reference after English | Absent |
| Reachable note 1 content | Absent |
| Note JPEG, 16×24 | Absent from both HTML and attachment plist |

The raw output has exactly three files: Preview.html (1,995 bytes), Attachment1.png (177 bytes), and PreviewProperties.plist (1,234 bytes). The HTML SHA256 is `418fdebb9d5daaf8f698220695b1cda6b951b387884f360387ef722c56f170f5`. The attachment equals original `word/media/image1.png` at `012fc4e28f3257e2bc528b3834d7f6ab4f5656a75c6d09f5c3f231fc0f2a56f3`.

The only produced image is byte-exact. No image was re-encoded, so no pixel-equivalence claim or additional ImageIO replay was needed. The missing note image fails the full-content requirement.

## Scope and original witnesses

Frozen tooling source: `42717a4efe188491c68c27ab6103ea28194d6f93`, qualified parent `5baee4c49c534328285437ecd2700d3e6943a053`. The original adapter SHA256 is `1fccffb1bcbd7f7667868656168903b846591317b68174616ebbaf026f63b9b8`; the unchanged original fixture is `testOriginalAdapterWritesCompleteUnchangedPackageAndNativeImages`, SHA256 `947c513554cab6472502d80fb25d3f67de5b4a4b1439f1ea68adc474a2c020dc`.

All original input copies, complete original 283-indexed-member export packet, raw native output, parsed tree, exact witness, controller, installed usage, actual before/after hashes and finished lease are retained. The actual qlmanage binary was hash-bound before and after execution. Its installed symlink and resolved binary are preserved. Office.qlgenerator version 5.0/build 48 and its binary were observed after the run; that later observation is not represented as a before/after generator binding. Host macOS is 27.0 build 26A428.

The checker does not normalize Unicode or strip unknown note markers. Future positive acceptance must distinguish a forward note reference from a reciprocal note backlink; the current absence failure does not depend on this unresolved positive-case distinction.

No formatting, actual RTL glyph geometry, pagination, long-document, Word, App, capture, device or release acceptance is claimed. A valid input package and successful preview-process exit do not establish full-document preservation.

## Closed evidence

- Packet: `/Users/m1/builds/pinkha-next-docx-reader-255b921a/delivery/pinkha-docx-complete-reader-r1-20261206.tar.gz`
- Bytes: 955076
- SHA256: `d3d229d4b64fb0ebb182fafcb0790b5a593975ead5372fc5a857f79fdae3b75d`
- Manifest: `pinkha-docx-complete-reader-r1-20261206/manifest.json`
- Manifest SHA256: `945ca70f01ca3fdd3eb4614aa44020ca82da9117894eb8cbdaf4d2cb11d0709b`
- 43 regular members; 42 indexed; 37 exact source/input/environment bindings; no links in the archive.
- All members, bindings and actual input hashes independently read back during sealing at 2026-12-06T08:41:31.754133+00:00.

The initial remote setup failed before execution because an argument exceeded the OS size limit; compressed transport through the same authorized strict SSH route succeeded without changing trust or privileges. Two sealing-only failures are retained: the first inventory incorrectly included native ZIP directory entries among expected file parts; the second attempted to treat the installed qlmanage symlink as a regular input. The corrected seal verifies exact directory ancestry and original regular parts, and preserves the resolved original executable plus its path binding. No native operation or checker assertion was rerun or weakened.

Root owns encrypted archive retention. Product tasks remain open. The next work is a fresh source audit of the original long-paragraph export limitation.
