# Original native image export — contract source, 2026-12-04

Task: https://app.asana.com/0/1219604672449660/1221188789130785
Base: 763ad45fa92fa2d0d42663c9a2bf21d5dfc35533
Owner: agent-de295570067743baa1e9e8d8001c2013

## Exact contract

- PinkhaAuthoringImage(nativeObjectID: String, fileName: String, data: Data) throws.
- Immutable nativeObjectID, fileName, data, format (.png/.jpeg),
  pixelWidth and pixelHeight; format.fileExtension and format.mimeType.
- ImageIO checks the actual data type, complete source/index status, one frame,
  encoded upright orientation, positive dimensions, overflow-safe pixel
  arithmetic and successful original CGImage decode. No re-encoding.
- The bytes are provider-returned bytes. The original provider's cache may
  serialize UIImage; upload-byte identity is deliberately not asserted.
- fileName is display metadata. Generated package paths must not use it.
- Different native blocks may retain the same target file object and bytes.
- PinkhaAuthoringBlock.image defaults to nil at the end of its initializer.
- validated(requireExportable:supportsImages:) keeps images disabled by default
  for export. A renderer explicitly opts in only after implementing images.
  Navigation/footnote projection still checks structural consistency.
- An image block is an ordinary empty paragraph carrier with no text marks,
  inline styles, table payload or table-cell placement. Its native ID, child
  topology, direction, alignment, indentation, citations and footnote anchor
  remain existing snapshot fields.
- The existing footnote projection changes only its empty-note predicate:
  an actual image payload is substantive note content.

## Native-capture handoff

Use the existing default AnytypeImageDownloader and original-size content URL.
Keep the original ownership/RPC fences. Perform the exact existing raw topology
walk before fetching any image; keep the final project walk intact. Validate
original raw image/presentation metadata before conversion. Fetch sequentially,
check cancellation/current context after each await, and validate the real
UIImage is static, upright and dimensionally consistent with this data.
No numeric pixel/byte threshold is invented: none exists in the original
provider route. Arithmetic overflow is rejected. Background auto-download
preferences and display sizes are not export limits.

## State

SOURCE ONLY — NOT_RUN. DOCX, PDF and native capture have not been enabled by
this commit. The root continues the original DOCX implementation/tests;
separate agents own the original native capture and PDF implementation.
One-frame upright PNG/JPEG is the first supported increment. Other media,
orientation transforms, animation and image cells remain explicit open work.
No mounted App, UIKit owner/provider, physical-device, Office-reader, PDF or
whole-product acceptance follows from this contract source.
