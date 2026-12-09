# Independent QuestionSourceSelection source review

**Disposition:** source clear after the author’s one-action Close correction. Swift37, App, native clipboard, mounted RTL and device acceptance remain **NOT_RUN**.

## What changed during review

The original product `5840c208ffb9843873ee7d39691ba602726413cd` introduced selected question-linked reference copying through the existing CitationReview and WorkspaceModel paths. The review found one App wiring gap: Close called only `dismiss()`, while the new retained copy task was retired later by `onDisappear`. A suspended original read could therefore resume before disappearance with its operation still current. This is a source-level ordering finding, not an observed device failure.

The author published `db485932724f8ed3d724f91b7c260116c5e293a6`, changing only that action to `retireSourceCitations(); dismiss()`. The complete View inverse proves every other byte unchanged. The original Core and ten-method fixture remain exact. The prior source and finding are retained. Apple’s [onDisappear documentation](https://developer.apple.com/documentation/swiftui/view/ondisappear(perform:).md) describes a callback after disappearance; the accepted original CitationReview already retires synchronously in its Done action.

## Complete source review

The selected IDs are raw original storage-target/item identities. They select original ordinals in the full ordered records, retaining duplicate reference occurrences at different targets. Eligibility still comes from the original document/block/semantic-anchor projection, including ambiguity rejection and unavailable-record handling.

The copy witness includes all original records, including hidden and unselected rows, unknown fields, exact payload and order. The original full question and both generation boundaries remain authoritative. The View rereads through the actual protected WorkspaceModel contract before the original CitationReview validates the request. No suspension occurs between final current validation and the original synchronous pasteboard helper. Feedback is recorded only after that helper returns.

Cancellation and operation identity prevent late read completion after retirement. Access changes, replacement, retry, navigation, removal and formatting changes retain their original checks. The corrected Close action now invokes that retirement before dismissal. No storage, provider, formatter, editor, RPC or clipboard implementation was replaced.

## Independent evidence

- **51 complete fixed Git bodies / 761,513 bytes** were independently compared against stable local originals. This count includes separate original and current fixed-reference fetches.
- **34 unique producer bodies / 474,467 bytes** were rechecked unchanged after verification.
- The full original Core and View inverse chains contain **3 and 21 operations**. The Close correction adds **one** full forward/reverse operation.
- All **27 existing methods** remain byte-exact; all **10 new genuine methods** were read in full.
- The first independent GCP source checker exited **0 in 0.186515 seconds**. It reads, hashes and compares source; it does not run the Swift fixtures.

The new tests cover selected ordinals, raw Unicode identity, ineligible/foreign records, hidden payload and order changes, question/source generations, all existing formats, suspended-read retirement, cancellation, single-use feedback and a 512-record correctness case. Existing 4096-record cases are retained. There is no measured timing or memory claim.

## Remaining boundary

The fixtures exercise genuine Core types and the original Presentation retirement primitive. They do not execute the SwiftUI Close action or the native clipboard. Full App/typecheck, mounted cancellation/dismissal, actual clipboard and RTL presentation remain separate acceptance work. No Mac observer, Swift run or Native phase was invoked by this reviewer.

Only the delivery-listed safe files may be published. Complete API responses, ownership and authority packets remain private.
