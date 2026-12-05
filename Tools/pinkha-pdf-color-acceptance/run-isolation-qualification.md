# Original PDF color run isolation experiment

Current parent8786296b7a15f4eef48d978878107959e4faf2eb compiled with the full original PinkhaKit, Kitfc4 and actual native ZIP adapter/app ZIP02b6 on Mac1 Xcode27.0/Swift6.4. Native4 ended22:34:40UTC:2 PASS/2 FAIL, exact prior63 cross-format plus6 note-label RGB assertions. All237 inputs stable and dependencies clean. Log SHA17a3e0d096dbc378a6727f523bbebb30612026ef1ef9be191425d1afb70c85c1. Both colorless signatures49f591/4ba9 and original cross-format RGBAe210/text5404 remained byte-identical. This is preserved failure, not color qualification.

This isolated experiment retains complete visual CTRun order and every shaped glyph position. It calls the supported native CTRunDraw with separate graphics state only on a line whose original runs have distinct foreground values. It never reorders glyphs, creates replacement text, reshapes fragments, or changes ActualText. The installed original CTRun.h explicitly says run drawing omits line-dependent underline decoration, so every underlined line retains the complete original CTLineDraw path. Single-foreground lines and folios also retain CTLineDraw.

This differs from the preserved old probe that sorted both glyphs and runs. It is a diagnostic product candidate, not an accepted renderer. Original3 PDF tests0688f207 and strict cross-format e9afb27e remain byte-for-byte unchanged; all69 currently failing assertions must pass. Full raster/text/structure/annotation signatures and a native4x whole-page raster of the cross-format PDF must also remain identical to parent. No assertion relaxation is allowed.

Source status: NOT_RUN until its distinct native receipt is recorded. All original R1 actual inputs/dependencies are frozen before the source change. Original app/device/palette, full mixed-copy and release gates remain separate.

R2 actual compile stopped22:40:45UTC before XCTest: Swift6.4 rejects conditional
downcast to the CoreFoundation typeCGColor. All237 inputs stayed stable; raw log
ddbb76b057494289652eced5db704e3064ebb1877caded834d98c297c7cc58c1 is retained. The
successor uses the public CFTypeID check before a forced CF cast and preserves the
original CTLine path if any run has no explicit CGColor. Original tests unchanged.

R3 actual compile stopped22:46:46UTC before XCTest because the Swift importer
exposes the C color-type function as CGColor.typeID. This one-token spelling
correction is recorded in the successor.237 inputs stable; raw log
05be17cbeb346411da5c9034e09ec37f577011b4be39a7d040ad0270c9ae41bd retained.
The current source remains an experiment until all original native gates pass.

R4 actual XCTest ended23:50:19 server-local /22:50:19UTC with2 PASS/2 FAIL,
the same69 RGB assertions;237 inputs stable and original6 signatures unchanged.
Raw log cce98210276935193655356917679f4b1924266f197b6bcda560c8cbb99d175b.
Decompressed page content also remained byte-identical, so this did not prove
that the guarded run-isolation path executed and cannot falsify that hypothesis.

The successor compares explicit original foreground objects with CFEqual and
permits native default/terminator runs to omit a foreground, without changing
any run object or its color. Underlined lines still retain CTLineDraw. Changed
native stream emission must be observed in addition to all original gates.


## Whole native run source-order candidate
R5 a77e0b81 executed all4 unchanged native methods:2PASS/2FAIL with the same69 RGB failures,237 stable inputs, exact clean Kitfc4/ZIP02b6. Its7 decoded page streams are byte-identical to original R1; state-save optimization can produce identical streams, so this is not evidence that the helper was bypassed. Native Swift/CoreText inspection confirms real CTForegroundColor keys, black/blue native color objects and an uncolored newline in the note. R5 source and native test bundle are frozen.

This new source candidate changes only the ordering of complete existing CTRun objects on multicolor nonunderlined lines. It never sorts individual glyphs, changes positions/fonts, reshapes text or inserts replacement glyphs. Original ActualText, native line decoration fallback, all original fixtures and assertions remain unchanged. This differs from the original historical probe that also sorted glyphs inside each run. Status before actual execution:NOT_RUN; no color qualification or intake.


## R6 rejected; original native run-layer color candidate
Actual R6 source9d139044 ran4 unchanged methods on Mac1 at23:25:45UTC:2PASS/2FAIL,51 assertions (45 cross-format+6 note labels),237 stable inputs, original Kitfc4/ZIP02b6 exact clean. English becomes correct green, but the original PDFKit single line is split into three lines. Therefore source-order emission is rejected. Native whole-page4xPNG is byte-identical to R1 (2eaaf4dcad022e1b36d11cb8faf5f85e56d84508df19de212fa2124315967e50); all6 prior fixture signatures/10 ZIP parts match. R6 original sources, binary, text, RGB and failed logs are frozen. Raw logbb89577f299fca318431730315083d60ee1fd8b03da725ab3b1486c63a8967d4.

Read-only original evidence lookup recovered NativeGroupProbe.swift SHA75782eaa91acd0c34b72c519ee6b4035e4d5a3ce5a1ac770c2635ed75fadca42 and native-group-probe.jsonl SHA5cc92fdf31a52728b932647319ce0dd2ee5b08c7af49e2fd900376a0092548d0 under /Users/m1/builds/pinkha-completion-export-f3d749a0. Its original visual-order runLayer retains existing Hebrew/niqqud extraction while still failing the old mixed identifier; isolated PDF embedding variants damage niqqud and are excluded. DirectionRunTagProbe.swift SHAdec289eb2bb226b8bcb4b51f180ac04c15bf421b751ca643e3fca3f443893a7f likewise fails after whole-run sorting and is not reused.

This candidate reuses only the genuine native runLayer call sequence for a distinct new objective: all unchanged original color/notes/cross-format assertions. Visual run order is restored, glyphs/positions/fonts/ActualText remain original, and no per-run reshaping, embedding, hidden text, raw-PDF rewrite or test relaxation is introduced. The original32+4+2 copy probes are not replayed; no mixed-copy fix is claimed. Before actual execution:NOT_RUN.
