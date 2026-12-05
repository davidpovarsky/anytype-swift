# Original Share provider cancellation
Conversation: conv-255b921ab603498188a57fe1ea49dfdb
Task: 1221195926280573
Base: ca5c6a4983afdf51f7172c6353518c1c6369c6ab

The original five loadItem awaits now have once-only cancellation settlement. Apple's loadItem returns Void, so no Progress is fabricated or cancelled. Original callbacks and errors are preserved, with cancellation preventing publication and cleaning only owned staging through the existing importer/manager. A late callback cannot resume the continuation twice.

Seven genuine NSItemProvider XCTest cases cover never-completing callbacks, precancellation, native error parity, exact Unicode/file values, manager staging and reentry before late completion, sibling task cancellation, and 24 native completion/cancellation races. Three grammar checks passed. Native compilation/runtime have NOT_RUN for this frozen leaf.

The original 17 tests remain byte-identical at their ca5c hash. The later native text-reader repair on the preservation branch is separate and still requires an explicit integrated cancellation-aware typed reader; this leaf does not claim that successor or device/app acceptance.
