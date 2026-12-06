# Explicit CoreText effort diagnostic

This isolated probe investigates the original valid 12,430-UTF16 pointed-Hebrew paragraph. It changes no product source.

The documented `kCTTypesetterOptionAllowUnboundedLayout=true` constructor is used only in this diagnostic process, followed by the original `CTFramesetterCreateWithTypesetter` API. The paragraph, base direction and all original glyph/shaping/coverage assertions remain unchanged. No forced bidi, slicing, text substitution or rendering fallback is introduced.

The complete short-control output is compared against the existing exact default control2 receipt. The previous 18 default/forced controls and default whole-framesetter experiments are retained and are not repeated. All 200 pointed words must match the original glyph IDs, font, RTL status, advances and positions, with the original strict numeric comparison.

This probe has no product acceptance authority. The historical requirement to retain CoreText's default work limit remains unresolved even if this finite measured case succeeds. Task cancellation checks cannot interrupt synchronous CoreText work already in progress. An external controller must enforce this diagnostic's finite wall time and resident-memory budget and retain actual CPU/RSS measurements before any invocation.

See `source-provenance.json` for exact sources, original evidence and primary Apple references. Native status at this source checkpoint: **NOT_RUN**.
