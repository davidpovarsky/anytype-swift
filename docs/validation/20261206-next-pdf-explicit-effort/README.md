# Original CoreText explicit-effort diagnostic — actual measured result

Conversation `conv-255b921ab603498188a57fe1ea49dfdb`; agent `agent-ebb7b5e133444fe2b05edab1e3730b6d`; Asana `1221175029626881`.

## Scope and conclusion

The documented explicit-effort option preserves the exact original 12,430-UTF16 pointed-Hebrew paragraph in this finite diagnostic. All 200 pointed words match the retained original glyph IDs, fonts, RTL status, positions and advances exactly, with zero positional error. All source coverage and prefix/suffix checks pass.

**This is not product acceptance.** The production writer still uses CoreText's default effort policy. Its historical requirement to keep that policy enabled remains unresolved. The diagnostic changes no Modules, Anytype or AnyTypeTests product source. A successful measurement on one fixed input does not establish a general runtime bound or an interruptible in-process CoreText call.

Diagnostic source `25882ebf029a4a8dffcd6cb7b6dc4f5ae92f79d8`, branch `codex/chatgpt-wave15-next-pdf-effort-probe-20261206`, descends from qualified heading-navigation leaf `40d840b5c4638a12624f7d92d785aa692e6204c7` / product `eef6055d8071bf08cb3c00c5ced3412c21ad6ece`.

## Original evidence and distinct question

The historical default typesetter returned nil for this valid paragraph. The retained bounded forced-RTL experiment also returned nil. The retained default whole-framesetter call returned three frames but damaged all 200 pointed words, emitting unshaped LTR glyph records. Those failures remain in the independently sealed packet:

`/Users/m1/builds/pinkha-next-pdf-typesetter-255b921a/delivery/pdf-bounded-paragraph-investigation-20261206.tar.gz`

SHA256 `501061e22bc2e89c7d5a73fea588f855c3318f91fe292f050b8ff5917a3350d6`; 1,148,284 bytes. No previous true-option experiment was found in the original task comments, retained source audit or these original probes. The old review explicitly excluded it without execution.

The new source uses `CTTypesetterCreateWithAttributedStringAndOptions` with `kCTTypesetterOptionAllowUnboundedLayout=true`, followed by the original `CTFramesetterCreateWithTypesetter`. It keeps the complete paragraph, attributes, base direction and original strict shaping assertions. There is no forced embedding, disabled bidi, slicing, hidden text or alternate renderer.

Apple documents that the option permits work the default policy may refuse. The installed SDK header and [Apple's option documentation](https://developer.apple.com/documentation/coretext/kcttypesetteroptionallowunboundedlayout.md) agree. The [typesetter constructor](https://developer.apple.com/documentation/coretext/cttypesettercreatewithattributedstringandoptions(_:_:).md) and [framesetter constructor](https://developer.apple.com/documentation/coretext/ctframesettercreatewithtypesetter(_:).md) are the original APIs used here.

## Actual result

Job `job_6be44fc89768` ran on Mac1 using installed Xcode 27.0, Swift 6.4 and macOS SDK 27.0. It ended at **2026-12-06 05:11:16.946 UTC**, exit 0. The two exact owned PIDs were reaped through wait4 and the owned storage lease was marked finished.

| Measurement | Actual observation |
| --- | --- |
| Original source | 12,430 UTF16 units; SHA256 c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235 |
| Complete paragraph | 12,431 units including its original terminator |
| Typesetter creation | 0.03240441670641303 seconds |
| Framesetter creation | 0.000017041689716279507 seconds |
| Whole-paragraph frame layout | 0.02994191669858992 seconds |
| Output layout | 3 frames, 118 lines, complete source coverage |
| Pointed words | 200/200 exact; maximum position error 0 |
| Source coverage | No missing strong-character indices; zero missing glyphs; both exact markers represented |
| New true-option short control | Byte-identical to retained original control2 JSON, SHA256 a764e0e49f35af088d1dad5b8888fa092e272177b985e5ba2009331923c95c28 |
| Previous default/forced control executions repeated | 0 |
| Full diagnostic runtime | 4.067358917 seconds wall; 3.790753 seconds user CPU; 0.019654 seconds system CPU |
| Sampled resident-memory peak | 42,024,960 bytes |
| Kernel ru_maxrss | 42,582,016 in the retained Darwin native-unit field |
| Compilation | 2.2641825 seconds wall; 1.723577 seconds user CPU; 0.325564 seconds system CPU |
| Compile kernel ru_maxrss | 324,304,896 in the retained Darwin native-unit field |
| Stop threshold / deadline | No threshold reached, no timeout, no signal sent |
| Frozen runtime inputs | All 11 unchanged before/after |

The diagnostic's remaining runtime includes retaining complete glyph records and checking all 200 words; it is distinct from the measured constructor and layout durations. One measurement is not a benchmark distribution.

A read-only comparison of existing records found the same two font families in the old and new layouts. The new layout has 12,031 glyphs, all with RTL run status, including 2,202 Helvetica and 9,829 LucidaGrande glyphs. The old refused-policy whole-framesetter result has 12,431 unshaped LTR glyphs, including 2,202 Helvetica and 10,229 LucidaGrande glyphs. This records the actual difference; it does not establish a general root cause or authorize font substitution.

## Isolation, cancellation and unchanged product gate

Only the exact retained input hashes are admitted by the standalone probe. It cannot silently substitute a different paragraph.

The controller preserves two complete native libproc process snapshots, conservative UID/RUID/global unions, the real kernel limits, original cache/workspace locks and live lease ownership. Fresh admission retained the engine worker's pending 2.5-GiB disk / 2-GiB RAM / 100-process forecast and the four-GiB OS disk margin. Research explicitly held its next native gate until this probe closed. No foreign process, cache, permission, host trust or global limit changed.

Compile deadline: 120 seconds. Runtime deadline: 30 seconds. The runtime's known owned PID was sampled through the installed 96-byte proc_taskinfo ABI at approximately 20 Hz, with a 512-MiB resident-memory stop threshold. That is an external sampled stop rule, **not an OS hard memory reservation**. Actual CPU and peak kernel rusage are also retained. The process finished normally well within the limits.

Task cancellation is checked before and after the synchronous CoreText calls. It cannot interrupt a constructor already in flight. External process isolation in this diagnostic does not make the application's in-process export cancellable. The recorded flags deliberately remain:

```json
{
  "productModified": false,
  "featureAcceptance": false,
  "historicalWorkLimitConstraintSatisfied": false
}
```

No whole PDF, native footnote interaction, PDFKit copy/color, original App, iPad/iPhone or release gate is claimed by this probe.

## Exact identities and custody

| Artifact | SHA256 |
| --- | --- |
| New Swift probe | 49a85b39d5da1ec4d51fcf27f1f0f1bb0f42390e2607170d527a8860406f6df8 |
| Frozen external controller | bbc7ac3fc2f85c8238286d63d881a293040e85f9803711cd0991596303590fcb |
| Native binary | d43dcdb88b18eb9291ffb1748c204fe4cf0d9ad8c346f32c1bce3a9ccc8150c4 |
| Native runtime log | da473b6e214e176b86feb4e15ded14f1c361e10938c6064ad5946a02d13e7609 |
| Full shaped layout | 4934d5c0bad8d552370983a0f739219056730bd6b3bb045e9dcf48f9e3c4d5f4 |
| All 200 word records | 3a2eba1965d8cfbbc27c4f9ffce2c53f753d5500b0f676c03b60ab98f6f97c6a |
| Full native acceptance/custody JSON | 041acae6262811730d60219a94f28c9ed4b2e5f4c24b1e482999c9c90c37b4f1 |
| Original CTTypesetter header | eb20e3035f3b5e9ada9265b020d4d0918c1e488e8cb90f6fb7e2e04f781523f0 |
| Original CTFramesetter header | ad156560d84d4df9bf86c053b871a0aad90c2f56cfb068931a7fb0dd095e800d |
| Original task-info ABI header | e427fa96b348537b21552b9de71e01039410bcad2cedee5584c5e5fddafd70fc |
| Original libproc header | 246d87709fc6b9157ce5cf3c475656ac48e0e1ae8bbdc46cf45acd34294448cd |

Evidence base: `/Users/m1/builds/pinkha-next-pdf-effort-255b921a`.

The packet preserves the actual binary, original headers, exact original paragraph and short control, original previous probe source, source-only provenance, controller/admission/closure, every runtime measurement and complete shaping records. Rebuildable module cache and live Git objects are excluded. See `packet-receipt.json` for the exact closed packet identity and independently read member count. Root owns encrypted archival.
