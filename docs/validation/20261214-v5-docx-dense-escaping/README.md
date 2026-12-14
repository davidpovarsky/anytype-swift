# DOCX dense escaping — V5 original product continuation

## Change and source

Long documents containing XML delimiters previously traversed and copied their text for each of eight literal replacements. This change expands the original Unicode scalars once inside the existing private `PinkhaDOCXExport.xml()` helper. The complete XML 1.0 validity predicate and the no-substitution fast path remain before output. The eight expansions have the same spellings, including numeric references for tab, LF and CR. Generated entity bytes never become input to a subsequent expansion. All other scalars are appended unchanged, including Hebrew niqqud, combining sequences and emoji.

- Parent development source: `db384fbbc0eaebd4cd7c7bc204f82e0575f4f7f8`.
- Baseline with two new regression methods: `54f9fa5d9d3af0f38d852520c6963d4bb3b37009`.
- Product: `31d21f9d01457f59ddccdbdfa69483b22fbb26d4`.
- Branch: `codex/chatgpt-wave15-v5-yael-docx-escape-20261214`.
- Product scope: one existing writer function; one new original-package fixture. Existing fixtures, graph, DTOs, native engines, persistence and permissions are unchanged.

Product writer SHA256: `d18cff15817fa3c6eac787b144d8bdcbdc01f78d05bd0ac86e771f6419b64a73`. New fixture SHA256: `8696e7d0f779203df2f62a3968ac8bbb49f20c86059d116b40d4dddd24967a87`. The detailed [receipt](receipt.json) retains exact commands, input and binary identities, native results, output hashes and physical closure.

## Actual original-package validation

All times below are UTC on 14 December 2026. Tests ran on the new M4 Mac1, macOS27.2.1, installed Xcode27.0 / Apple Swift6.4, using the complete original PinkhaKit SwiftPM package and unchanged TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. All 369 source files and the clean dependency pin were verified before and after. The exact original test fixtures and XCTest runner were used; no substitute module was created.

| Phase | Actual execution | Outcome | Independent physical closure |
| --- | --- | --- | --- |
| Baseline2, source54f9 | 20:28:39.412–20:28:53.743 | 2/2 PASS; exit0 | 20:33:12.300 |
| Candidate7, source31d21 | 20:35:33.568–20:35:42.002 | 7/7 PASS; exit0 | 20:39:46.706 |
| Paired original baseline method | 20:44:17.306–20:44:22.064 | 1/1 PASS; exit0 | Joint closure20:49:25.693 |
| Paired original candidate method | 20:44:22.172–20:44:25.342 | 1/1 PASS; exit0 | Joint closure20:49:25.693 |

The new long-document fixture exports128,512 and2048 blocks with dense reserved characters, Hebrew/niqqud, composed and decomposed Latin, emoji, CR/LF/tab and delimiter-plus-combining sequences. It parses every XML/rels part with external entities disabled and compares exact UTF8 visible text, block IDs, Space and object identity. The second new method preserves literal entity spellings and valid XML scalar boundaries. The five original plain/symbol/combining/forbidden-scalar methods remain unchanged and pass, including rejection of nine invalid scalars across five original fields.

All60 full part hashes match: the20 parts from the two new fixture corpora match baseline54f9, and the40 parts from the original four corpora match the accepted original postmerge43 sourceada7. This verifies byte-for-byte output identity for the complete parts in those corpora. The original source, archived test logs and hashes remain distinct; no earlier failure is relabeled as a pass.

## Measured behavior

The first baseline's2048-block median was1241.10ms and the candidate's356.19ms, but that baseline overlapped root App09. Those original measurements remain in the receipt and are not used to imply a3.5x product guarantee. A separate paired run used the retained immutable original XCTest bundles sequentially, with no rebuild. `otool -L` confirmed each monolithic test binary uses only Apple system/Swift/XCTest/Testing libraries, so the baseline cannot load the candidate's PinkhaKit implementation. Both binary hashes were verified before and after.

| Blocks, same dense text | Paired baseline median, ms | Paired candidate median, ms |
| --- | ---: | ---: |
| 128 | 48.199750 | 24.187708 |
| 512 | 190.364166 | 94.721667 |
| 2048 | 758.357583 | 374.986208 |

Each median uses three exports from the unchanged original method. Assertions check content and identity, not elapsed time. Both paired methods pass and all10 dense parts are identical. These are local Debug measurements of `parts(for:)`, not a release/device performance guarantee or a ZIP, Word, Pages or QuickLook qualification. No broader runtime-memory reduction is inferred from sampled process RSS.

## Preserved evidence

The package's original storage plan was read, the private workspace lock was held, and fresh RAM/disk/pressure checks preceded each phase. Completed original Products were retained through APFS clones before any rebuild. The independent final observer found controller32406 and test PID/PG32410 and32523 absent, the lock available, all369 source files unchanged, both binary hashes unchanged and the dependency clean. Future Apple RAM/NEW allocations returned to0/0. Source, caches and retained Products were preserved.

Both complete archives were copied to GCP and read fully after copy:

| Packet | Bytes | Members | SHA256 |
| --- | ---: | ---: | --- |
| `docx-dense-baseline-54f9-20261214.tar.gz` | 34326150 | 884 | `63a1cf6da0bbb919b79e51555bd87f7ced596a8fff79762976460f1c47b5365f` |
| `docx-dense-candidate-31d21-20261214.tar.gz` | 31938682 | 936 | `286f49f47b6cf3a1e7875c9de5e5e307a38a9c8d557c6e0d5be135391ebb29fe` |

Location: `/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/docx-dense-escaping/`. The candidate packet includes all369 original package source files,417 tracked TorahInspectorKit files,121 complete Products records, both manifests and original native/paired controllers, logs, results and closure. Raw process/command custody stays in the private archive; this report does not publish shell environment output. GCP packet readback finished20:52:18.974 UTC.

Noam reviewed the new fixture and the exact writer delta independently and returned SOURCE_CLEAR. Root Shira also read the entire product delta and returned SOURCE_CLEAR. These source reviews are separate from the actual native acceptance above.

## Intake and remaining gates

The normal development merge and exact focused7 are now complete on54f64, as recorded below with all input/output bookends and independent closure. No release branch, signing, TestFlight, external system action or user data is changed. Original PDF colors/copy69 and the frozen IDEA09 fixture failure stay open. Wider App, mounted UI, device and release gates remain separate.

Owner: Yael under Shira, conversation `conv-56df3cb99b3b4f8796b9573fc70be6d5`, agent `agent-815a0495058944948aa54f0b4aeba93a`, run `chat-3c603807686d461bbc08ebe0505522a5`.

## Postmerge7 — actual shared development source

Root merged the four-path delivery normally at `54f64c3f931b510524698badb4f60cd2451130f5` (parents9cbc+95e1), then pushed and read it back. All369 PinkhaKit files in that merge match the tested candidate31d21 exactly. The unchanged original controller used its existing `--skip-build` option with the exact candidate binary, so the focused run is bound to those compiled inputs. The complete [postmerge receipt](postmerge-receipt.json) contains the actual source manifest, original command, seven method identities, all output hashes and independent closure.

The first admission at21:00:57 UTC refused before any test Popen:17.66GiB available versus the conservative20.25GiB accounting that still included Today12. After the actual Today closure was received and its original receipt hash verified, the successor accounted for Naama6, Niv4, prospective Noam2, own2, CoreM0.25 and1.5GiB reserve. The original16GiB threshold remained. Actual entry capacity was28,989,046,784B available, pressure1 and744,531,005,440B free disk.

**Postmerge02 executed21:02:35.248–21:02:40.536 UTC:7/7 PASS, exit0.** All60 complete part hashes equal the accepted candidate. Independent closure at21:05:58.024 found controller36205 and PID/PG36215 absent, the workspace lock free, all369 source bytes and original physical modes unchanged, Kitfc4 clean, and every one of121 Products records unchanged. The test binary remains SHA256 `f9f76d2a88762ee3f8f34497be9191318279d6a06336cbdafe6e77d77b633d9f`. Own future Apple RAM/NEW returned to0/0.

The first independent observer correctly found the process IDs absent but failed a newly added comparison of physical file permissions against Git permissions. The actual retained candidate archive proves363 old files were already0664, while Git records0644; the six newer files were0644. The corrected observer compares all369 files against that pre-existing physical archive, retains the Git executable-bit check, and verifies all source bytes and Products. No file permissions or source bytes were changed, the native controller was unchanged, and no test was rerun. The initial observer, its full failure and the mode analysis are retained with the successful observer.

Complete postmerge packet: `/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/docx-dense-escaping/docx-dense-postmerge54f64-complete-20261214.tar.gz`,41,882B,10members, SHA256 `b98f0e8eefd0bb084c241eaa8c5ca6da3d360d83f5f7a02a639afb3cb1e9ef40`. It includes the native12-member packet, both native dispatch outcomes, both observer outcomes, both observer sources and the physical-mode analysis. Every member was read and checked after transport. Earlier complete baseline/candidate archives remain unchanged. This is a documentation-only follow-up for normal parent intake; it adds no new native obligation.
