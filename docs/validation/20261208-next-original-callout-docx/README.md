# Original Callout projection and DOCX export

Task: 1221279543708837  
Conversation: conv-255b921ab603498188a57fe1ea49dfdb  
Source owner: agent-47d24eb4e77347f6a89ad79ed46edd17  
Shared base: 83eac610282470663ef9ae493070ee4576f07d49  
Contract-and-fixture baseline: 5a0dab7db1830ae961924e913ed2722567fbfe87  
Direct product candidate: b77cf4eecfd4e21b0fe6d501a974def950fea6bc

## Product change

The original immutable authoring snapshot now carries optional transient Callout presentation. It retains the original resolved Emoji.value or native icon-image ID and uses the existing opaque sRGB channel type for the background. The original paragraph text, UTF-16 inline ranges, canonical identities, links and footnote offsets remain unchanged. This does not introduce a document store, palette, alternative editor, writer, or new emoji classifier.

The original DOCX exporter explicitly opts into Callout support. It emits original paragraph shading and a separate icon run through the existing run renderer. The original note marker remains before the icon. Table-cell paragraphs and note bodies preserve the original traversal and canonical placement. Custom XML preserves the resolved icon and RGB using the original XML escaping, including tab/newline/CR attribute values.

Unsupported native custom image-icon IDs are retained by the model but explicitly refused by DOCX. They are not file-block object IDs, and the original UI image loader does not prove custody of uploaded bytes. Supporting those icons requires the original capture/provider contract.

Core capability defaults false. Unchanged PDF and default exporters refuse Callout. In the fixed original PDF source, text-color capability also remains disabled; this increment neither enables nor claims PDF color support.

## Exact source boundary

Only the original PinkhaDocumentExportSnapshot.swift and PinkhaDOCXExport.swift product files change, with one new genuine PinkhaKit test file. All seven Core and five DOCX literal changes are completely reversible to the fixed original full files. Images and all eight original orientation cases, table/checkbox/numbering behavior, color/range validation, footnote algorithms, original SDK and package pins remain unchanged. Native UIKit capture is outside this claim and still rejects Callout until the original owner's handoff is implemented.

The two historical dirty image and checkbox scopes remain preserved under their original writers. Current independent ownership evidence and original-owner handoff notices are retained privately; they are not reproduced in public source documentation.

## Meaningful validation and current result

The identical ten-method fixture is present in baseline and candidate. The baseline contains the same additive Core API and fixture with the exact original DOCX writer. The candidate adds the writer implementation. Neither fixture has been executed yet.

The fixture covers explicit capabilities, Hebrew and decomposed Unicode, exact body text and inline offsets, links/colors/RTL/logical indentation, table cells and notes, explicit custom-image refusal, malformed structure, the permissive original resolved Emoji contract, unchanged refusal gates, all 1,024 blocks of a long document, exact no-Callout document/provenance bytes, and already-cancelled export. It exercises the original exporter directly.

Independent full-source review by agent-8af61d3d52e94198b2d2a0e250635bbb returned SOURCE_CLEAR_FOR_ORIGINAL_CORE_DOCX_INCREMENT with no actionable source findings. It read complete sources and fixture and verified all forward and inverse byte operations and protected canonical inputs.

**Swift compilation and Native ten-method execution: NOT_RUN. App capture and runtime: NOT_RUN. Word visual rendering: NOT_RUN. iPad, iPhone and TestFlight: NOT_RUN.** Source review is not product acceptance. Original custom image icons and native capture integration remain outstanding.

## Evidence

- complete-original-callout-whole-source-inverse-r1.json: complete source transformations and fixed source hashes.
- original-callout-ten-fixture-source-r1.json: identical fixture and method inventory.
- independent-original-callout-source-review-r1.json: independent human-readable source verdict and remaining gates.
- complete-original-callout-source-mechanical-peer-r1.json: independent complete byte proof and protected inputs.

The source branch is codex/chatgpt-wave15-next-original-callout-docx-20261208. Publication uses normal fast-forward commits with exact expected heads. No workflow, dependency, device, build, release or distribution is changed by this source delivery.
