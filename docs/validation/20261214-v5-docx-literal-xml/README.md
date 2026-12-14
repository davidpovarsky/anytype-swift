# DOCX literal XML preservation and plain-text export cost

## Product behavior

The original DOCX exporter could leave an XML delimiter unescaped when a combining mark followed it. The retained original generated `word/document.xml` contains literal U+003C followed by U+0338 inside its title and body text. The original XML parser rejects that actual output at line 1, column 336. The precomposed symbols U+226E and U+226F remain distinct source text.

The fix keeps the original Foundation exporter and its eight replacements. Each replacement now uses `options: .literal`, so XML delimiters are matched as exact scalars even within a grapheme. Ampersand remains first, and tab, LF and CR still become the same numeric references. The complete original XML 1.0 validity predicate and its rejection of unsupported source characters are unchanged. [Apple's literal comparison option](https://developer.apple.com/documentation/foundation/nsstring/compareoptions/literal) and [replacement options](https://developer.apple.com/documentation/foundation/nsstring/replacingoccurrences%28of%3Awith%3Aoptions%3Arange%3A%29) document the underlying API.

A separate fast path records whether any of those eight delimiters occurs during the same validity scan. Valid text with no delimiter returns unchanged, avoiding eight replacement passes. There is no normalization, alternate XML encoder, source mutation or new storage.

Product commits: `29a54164c9400c926da05d2dbfd46a90a6b6132a` (plain text) and `c66ab5cfb710aea031d72054395871a3037e6cc3` (literal delimiters). Exact tested source: `c66ab5cfb710aea031d72054395871a3037e6cc3`.

## Actual native evidence

| Stage | Exact source | Actual result |
| --- | --- | --- |
| Original exporter, long/plain and escaped corpus plus DTO contract controls | db0279b612be085286c00b3965ce70eb5b179ea3 | 5 PASS |
| Original exporter, canonical symbols and decomposed delimiters | ff0321e73287087455ff20642eb06dd286366a4a | 1 FAIL, actual XML parser error |
| Same original exporter, added raw-output logging without changed assertions | 443b28300bb481e66dd0b56d3cfa0540117a4ff9 | 1 FAIL, rejected XML retained |
| Candidate, focused new controls and original DOCX fixtures | c66ab5cfb710aea031d72054395871a3037e6cc3 | 43 PASS, zero failures |

The 43 methods comprise five original-document XML/plain-text controls, two DTO contract controls, the original property-ordering10, mixed-direction9, quote8 and image-reuse9. The exact symbol method that failed in the original exporter passes without a weakened body. The additional combining-mark test checks every XML delimiter in body text, title and native identity metadata. Forbidden XML scalars remain refused across text, title, block ID, Space ID and document ID.

All ten ordinary-document parts and all ten escaped-content parts are byte-identical to the baseline. The symbol case deliberately changes an invalid serialized document into valid XML while preserving exact decoded UTF-8 source text and metadata.

## Same-input performance observation

Full `PinkhaDOCXExport.parts(for:)`, three samples per input, median milliseconds; Debug build on the same Mac1 with concurrent fleet work. There is no timing assertion.

| Original paragraph count | Baseline ms | Candidate ms |
| ---: | ---: | ---: |
| 128 | 59.297417 | 12.90325 |
| 512 | 213.230875 | 50.379125 |
| 2,048 | 996.994 | 196.934 |

The benchmark method and its input were unchanged. These measurements qualify this component and input; they do not establish release or device latency.

## Custody and remaining gates

Candidate entry 2026-12-14T18:37:42.775635+00:00; return 2026-12-14T18:37:50.996150+00:00; independent closure 2026-12-14T18:38:56.077732+00:00. PID/PG 96047 was absent, with no remaining owned build/test jobs. All 368 package files were stable and the original TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` checkout was clean. The actual full-package test executable is hash-bound in the receipt. The original exporter and failed outputs are retained separately.

Complete packet: `/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/docx-literal-and-plain-complete-20261214.tar.gz`, 185312 bytes, SHA-256 `66118a9149940bceac43555c31d65a166b9263bd51a8161d40d74849fe23e539`. It contains the closed original baseline and symbol-failure packets. Original rejected XML: 1801 bytes, SHA-256 `9a5e506c2acc2afe0f97db4396898ee16f46e4409d1c00775c270e1047d27443`.

The first newly authored DTO control omitted explicit retry arguments and failed compilation before XCTest; its source and log are retained. A diagnostic controller also had a syntax error before native entry; it was corrected without changing any test assertion. Neither is counted as a passing test.

The frozen original IDEA09 fixture remains unchanged and its 61/62 combined run remains failed. The two separate controls use actual optional `hebrewSectionRef` to distinguish nil from empty, and prove the original mandatory `rawProviderPayload` rejects missing/null while retaining empty as explicit data. This is not a claim that the old fixture passed.

ZIP packaging, Word/Pages, PDF69, whole App, physical devices and release gates remain open. Root Shira will intake this branch through the staged development branch and perform the focused post-merge run.

Identity: Yael, `agent-815a0495058944948aa54f0b4aeba93a`, parent `conv-56df3cb99b3b4f8796b9573fc70be6d5`.

## Development integration and post-merge validation

Root integrated the change by normal merge `ada7bb2b499a835f00655f91d6355cf7e31178f2` into the staged development branch. The full 368-file PinkhaKit tree was matched to that exact Git source before the warm original-package run.

**Post-merge43 passed, zero failures**, 2026-12-14T18:44:33.496939+00:00–2026-12-14T18:44:41.202817+00:00. All 40 parts across ordinary, escaped, symbol and combining-mark corpora are byte-identical to the qualified candidate. The same full-package test executable was hash-identical before, after and at independent closure. PID/PG 97243 was absent at 2026-12-14T18:46:07.793550+00:00; source and Kit pin remained clean.

Post-merge packet: `/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/docx-literal-postmerge-20261214.tar.gz`, 26260 bytes, SHA-256 `20b095132ad2589d9add9f21b598db4f4feea762fd22f65627a3400c2738bc13`. Exact details are in `postmerge-receipt.json`.

Noam, the independent sibling agent in this conversation, reviewed both product deltas in source only. His final delta review verified exactly eight literal options plus two explanatory lines relative to the earlier fast path, with all remaining source bytes unchanged and writer SHA-256 `36cbe31ab3807e5176669bfa1f33c3ee0e34ceaa7a33bdf4674a621b7087e690`. No source blocker was found; the native results above remain the separate execution evidence.
