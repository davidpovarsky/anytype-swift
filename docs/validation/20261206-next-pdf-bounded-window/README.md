# Bounded original CoreText context diagnostic

Status: **source only; native NOT_RUN**. The original long-paragraph task remains open.

This finite diagnostic investigates a new, explicit restricted context hypothesis. Every new CoreText typesetter uses nil options and preserves the default work limit. It does not change the PDF writer, original paragraph, persisted identity or Unicode text. It does not replay the earlier explicit-effort oracle.

The exact 12,430-UTF16 source plus original terminator and the recorded 118 original lines /200 pointed words are immutable inputs. Their hashes and the complete allowed scalar, cluster, cut, font, paragraph and comparison rules are frozen in `policy.json`. New constructors receive bounded source windows of at most4,096 UTF16 units. Cuts occur only after existing ordinary spaces; orphan marks, mixed text, numbers, controls, unsafe boundaries and oversized words without safe cuts are refused. No source characters or terminators are invented.

At an artificial window end, its last native line is never accepted. One complete native lookahead line is retained as evidence and overlaps the next window. Original source ranges and glyph indices are translated by the exact source-window offset; positions and glyph data remain untouched. The diagnostic compares every complete native line record byte-exact with the retained whole-paragraph record, including horizontal line origin. The unchanged pointed-word comparator retains its original1e-6 tolerance, and this diagnostic additionally requires actual maximum error0. The original short control and13 refusal witnesses are checked.

A successful result would permit only the next explicit pagination/spacing investigation. These windows are not pages. Vertical placement across them, paragraph-end spacing, actual PDF copy/color/links/structure, arbitrary Unicode/fonts/attributes and whole-product acceptance remain unqualified. Any mismatch rejects this proposed route; no fitting or rounding to expected output is permitted.

## Primary basis and limits

Unicode UAX#9 rules W1, W6, N1/N2, I2 and L1 support the inference that the explicit restricted Hebrew/attached-mark/space/full-stop set has the same resolved RTL level in these contexts. This is not a native shaping or line-breaking proof. UAX#9 explicitly treats line breaking separately; native equivalence must be measured.

- [Unicode UAX#9, revision52](https://www.unicode.org/reports/tr9/tr9-52.html)
- [Apple CTFramesetterCreateFrame](https://developer.apple.com/documentation/coretext/ctframesettercreateframe(_:_:_:_:))

## Source and execution boundary

Qualified parent `45b4efd37ba4613d482ce9b5f5c9de57e2c7580a`; existing writer SHA256 `01f678e1aa94baef7c09a1545bf7b8f81bf366311d45b76b3e789fe15acd368e` is read-only. Fresh exact-path audits on both Macs and GCP retain all old dirty writer deltas and66 missing registrations as UNKNOWN. The two new paths are unowned/absent; no original producer is replaced.

Prospective standalone budget is512MiB incremental disk,512MiB aggregate owned native RSS and20 processes, including actual compilation. A new private module cache, explicit installed Xcode, original installed headers, complete numeric UID/RUID/global PID accounting, live lease budgets, OS margin, exact source hashes and exclusive locks precede any dispatch. Runtime deadline30s and compile deadline120s are finite; resource stops remain evidence, not product failures. No simulator or mutable foreign cache is used.

The previous original forced-RTL and default Framesetter failures, and the explicit-effort diagnostic with production acceptance false, remain unchanged.

## Actual native result

The sole native run on source `daf879f4c8049c39e71fe7d0027bc82a568d2128` ended at **2026-12-06 09:12:27 UTC**. Compilation and the standalone diagnostic both returned zero. Four default-policy source windows covered all 12,431 original UTF-16 units including the existing terminator. All **118 complete native line records and horizontal origins** matched the retained original oracle exactly. All **200 pointed Hebrew words** matched the original glyph/font/status/position/advance witness with observed maximum position error **0**. The short original control remained byte-exact and all **13** unsafe-input witnesses were rejected.

All 20 input bindings stayed unchanged. The original whole-paragraph oracle and earlier 18 controls were not rerun. The captured compile and runtime PIDs/groups were both reaped, ESRCH and empty. Compilation took 2.296 seconds and runtime 4.375 seconds; literal kernel maximum RSS values were 316,686,336 and 56,573,952 bytes respectively. Sampled process-group peaks are separately retained, without claiming an OS hard memory reservation or equal peak measurements.

Two controller defects were corrected before the only run: account the standard memory-lease field using the maximum of supported aliases once per record, and retain a nonterminal lease if the exact owned group cannot be proved closed. The original Swift diagnostic and frozen thresholds did not change. The original publication error, standard original-object recovery, and a corrected heartbeat project-name reporting error remain in the evidence packet.

**This does not accept product pagination or complete PDF export.** It permits a concrete next original-writer integration and vertical-spacing/footnote/table/keep-group qualification under the same bounded policy. No production writer, original glyph rendering, text-color test, logical-copy test or App producer changed.

Machine-readable detail: [native-context-r1.json](native-context-r1.json). Closed packet: `/Users/m1/builds/pinkha-next-pdf-bounded-window-255b921a/delivery/pinkha-pdf-bounded-context-r1-20261206.tar.gz`, 17447734 bytes, SHA-256 `e8be6042b681e52aee5a0fac2632ef760bb5521019e1c5b2f7e400b5aa2764a5`. All 120 regular members / 119 indexed members were independently read back; manifest `pinkha-pdf-bounded-context-r1-20261206/manifest.json` SHA-256 `c4c1f3736335c700982365604288d4350848a053fed1e7b520ee9cb30975ba90`. It includes the executed binary, 65 private module-cache files, all 18 copied inputs, the two external installed-toolchain hash identities, all raw line/word/control/RSS records and original sealed oracle packet. Root owns encrypted archive intake.
