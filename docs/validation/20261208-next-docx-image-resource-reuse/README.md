# Original DOCX repeated-image resource reuse

The original DOCX writer previously appended a media resource and re-ran its native orientation display conversion for every repeated image occurrence. This continuation reuses a resource only when the native object ID has identical UTF-8 bytes and the entire immutable capture is equal, including exact file-name UTF-8 bytes. Different provider bytes, dimensions, formats, orientations or opaque metadata remain distinct.

Every block still passes the original validation. Each occurrence has its own drawing ID, fallback name, alignment, direction, indentation, aspect ratio and original provenance row. Body and real footnote occurrences can share package media without sharing their drawing identity. The same original ImageIO/CGContext display renderer, original provider bytes, full color/profile/alpha checks, relationship writer and document projection remain unchanged. The lookup exists only inside one Writer.

## Source and ownership

Parent: e7f0b77cfe25f7586ede07bed24c95381e3d44e2, Root's current accepted original Callout/DOCX continuation. Exact original writer: d70716b0, 55,518 bytes. Root succession: 1ced6ee6, 2,206 bytes. Task: 1221298413946491, child of 1221188513008398.

This does not take over the retained historical GCP or Mac2 dirty worktrees. Their complete private original ownership evidence remains unchanged. Public evidence contains only own source and safe hash references.

## Genuine regression fixture

Nine new original PinkhaKit tests use real Apple ImageIO payloads and the actual DOCX writer plus XML parsing. They cover PNG/JPEG reuse, native orientations across body/footnotes, changed bytes/dimensions/orientations, canonically equal but byte-distinct IDs/names, unique drawings and fallback names with per-occurrence geometry, per-export isolation, original callout/table/color/link/footnote content, and a 512-block document with 256 retained image occurrences. The baseline and candidate use the identical full fixture.

The media-footprint assertions are deterministic output checks; no wall-clock benchmark is claimed. Existing image, orientation, source text, color, copy and complete-document fixtures are unchanged. All new methods, Swift compilation, Native execution, original App/device, Word and PDF acceptance are NOT_RUN. Full output fidelity in those applications requires their original separately authorized acceptance route.
