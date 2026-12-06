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
