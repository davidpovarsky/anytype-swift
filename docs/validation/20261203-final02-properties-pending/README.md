# Properties waits for original Inspector preparation

Status: **source implemented; mounted UI acceptance NOT_RUN**.

The original Properties sheet reserved a child before opening a saved source, but its availability and release checks only observed an already-presented Inspector. The original source provider now prepares cold exact-source entries asynchronously. During that interval the old checks could release the reservation and allow a second child.

This leaf consumes the actual `TorahEditorSession.isInspectorPending` API from FINAL03 producer `1c9ee5738b18ebf810918213bbf82b788ff0a091`, already preserved in base `198fb07caa85071a9e80edfa4815a779d5a0789e`. The shared Session blob read before publication is `03876d6128115943ed547b1daab713a555a23960`, including the current formatter alias. Its computed pending value covers both source preparation and prepared Search-to-Inspector handoff.

Exactly three changes in the existing `AnyNativePropertiesView.swift`:

1. Treat pending preparation as an occupied Inspector when deciding whether another child can open.
2. Retain the existing reservation while Inspector preparation or Search handoff remains pending.
3. When pending becomes false, release through the existing absence check and `propertiesPresentationID` ownership fence. Actual Inspector/Search dismissal callbacks remain responsible for presented sheets; no synthetic dismissal is emitted.

All original Type/property controls and C14 historical-value reads are retained. No Session implementation, engine, SDK, schema, source identity, native fixture, test assertion or new Sheet is introduced.

## Verification

The shared Properties preimage is blob `97d15906e47a0391b1fba515cf6ec366784224f8`. All three exact preimages were unique; reversing the three replacements reconstructs the entire original file byte-for-byte. The result is blob `1a2b70120690782f515290a75b4c1bc749a11966`, SHA-256 `22c4f3625495beca16aa3ef874ab95ae8c0592ef235d8eeef9d338248d896712`. The companion source-proof JSON includes both hashes and all inverse replacements.

The actual Session API and source-preparation lifetime guards were read; this consumer does not duplicate those guards. No new compiler, component test, simulator run or UI test was launched by this leaf. The root's existing App runner remains its sole owner and keeps its frozen source cohort. Mounted Properties preparation/failure/handoff/reopen behavior must still pass on the coherent source before runtime acceptance.
