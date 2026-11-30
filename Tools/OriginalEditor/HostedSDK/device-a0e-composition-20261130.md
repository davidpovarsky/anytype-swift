# Device export and cancellation handoff

This change is based directly on `a0e6cdf60d56a71c0fad67bf53b5c1d0ce595803`. It supplies the reviewed device export/preflight work and a narrow cancellation correction. Logging ownership, private transport, packet naming and the active workflow remain owned by the separate producer-fix owner. The review-only parallel Logging/packet proposal is preserved at local commit `e412f1d22d4c8e7c0f3218597b0115194a715731` and is not part of this change.

## Source composition

Thirty-nine device helper, fixture, profile and evidence files are exact Git bytes from reviewed source `42a130ead07fcfaf8707150da1f3169ae9c7489e`. The controller adopts its already-reviewed ordering: genuine Hanlin preparation, the bounded libssh2/OpenSSL device fixture, the separately bounded Python device fixture, then original native donor restore and complete SDK acceptance.

The Release driver adds only the explicit device routes for the two pinned IOSSystem products and Python. It preserves a0e's newer boot/install calls. The original source, signatures, resources, architecture, install-name, compiler API and external-consumer gates remain mandatory. The control-adaptation manifest retains all original-driver inverses.

| Device product | Reviewed export-only operation |
|---|---|
| libssh2 | Select the original arm64 slice; use the pinned Apple bitcode tool and exact semantic preservation verifier; repair the one observed MinimumOSVersion literal; run the original sealer. |
| OpenSSL | Select its sole original arm64 slice from the FAT container, preserve its resources and run the original sealer. |
| Python | Select its sole original arm64 slice from the genuine prepared framework; preserve the exact prepared file/metadata closure and run the original sealer. |

Original prepared frameworks and archive witnesses remain unchanged. The existing simulator transforms are not rerun by this source handoff. The six other inspected device IOSSystem products were already thin arm64 and need no new container transform.

The current `hosted_consumer_install.py` retains a0e's 600-second install, 600-second ready wait, three diagnostic commands and ordinary failure behavior. Six immediate `InterruptedError` rethrows preserve the actual original signal-handler exception at the install/boot, diagnostic-loop and failure-receipt boundaries. The old 900-second helper is not adopted.

## Actual verification

The exact source-controls receipt is retained under `device-a0e-evidence/device-cancellation-execution-1/RESULT.json`, SHA256 `6e5e94b0e2c2fe901d7e999e7abfaf6d83948f3cd1336a8120a4212084569e7f`.

- Both original cancellation controls failed in the expected way before correction; the original outputs are retained.
- All seven new cancellation controls passed with identity-preserved immediate interruption.
- The unchanged six install controls and six boot controls passed, including all 19 original control inverses against real Git objects.
- All 39 device additions matched the reviewed donor's exact Git bytes.
- The newer a0e workflow, observer, Debug caller and original install/boot/observer test sources were preserved exactly.
- The original a0e ownership implementation and private packet implementation were preserved for the active owner to reconcile.

These are source and synthetic command controls. They ran no Apple tool, network request, simulator, compiler or SDK qualification. The final two-device fixture still requires two actual positives and its 15 refusals; the Python fixture still requires its one actual positive. Both run before the heavy framework build through the reviewed controller.

## Integration

Apply this narrow delta to the active producer owner's published source. Preserve that owner's Logging/profile, terminal naming, private transport and workflow changes. Merge `CONTROL_ADAPTATION.json` by retaining both sets of explicit edits and recomputing the affected current file hashes; then run the unchanged original inverse control on the composed source.

The complete SDK still needs one genuine successful Debug job and both Release jobs from the same final source/run. The existing qualified original native ABI donor is reused; this change does not rebuild it. Actual SDK qualification, private mirror inputs and app admission cannot be inferred from this source handoff. The final publication and sole producer execution remain coordinated by the root and active producer owner.


## Composed handoff on the active owner source

The reviewed device/cancellation delta is now composed as `536b41be7978df9df5ac942df84ba1d3233283ef` directly on active owner source `bd9f405238e466d3a988f104fc18d2098cc29bf2`. The original isolated a0e delta remains `79700cf2099eba3f5a97579ff8b0cd5c81fe900c`.

`device-a0e-evidence/BD9_COMPOSITION_PASS.json` (SHA256 `bfc00401fb2522fb32597ca097aa03350233812e656b1baa64f3a52022555ecb`) retains the actual joined-source proof. The complete bd9 controller is recovered byte-for-byte by removing only the device preflight addition; the complete bd9 control-adaptation manifest is recovered by restoring its original Release-driver entry. All eight other bd9 changed files, including Logging/profile, terminal naming, private transport, workflow and tests, are preserved exactly. The unchanged original inverse control passed on the joined source and covers all 19 original driver inverses. Its raw output is retained alongside the receipt.

This is an unpublished source handoff. The active producer owner retains the current bd9 run and watcher. No device fixture, native tool, compiler, SDK qualification, mirror or app acceptance was executed by this composition.
