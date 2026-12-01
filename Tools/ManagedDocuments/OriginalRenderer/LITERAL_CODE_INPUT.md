# Original literal code input candidate

This additive source uses the current original CodeBlockView/CodeBlockViewModel, the original PinkhaSerialTextEditQueue, and EditorDocumentWriteOwner.scheduleMutation. It borrows the same ManagedAnyDocument/native workspace. It creates no storage owner or runtime.

The projection helper is pinned at dffbe480b19f61f4ec99be6695a763cacff3b55b. The manifest beside this file records the exact changed bodies and preimage hashes. This candidate is not compiled or runtime accepted yet. The frozen first framework build at 55f42 and its failure receipts are separate inputs.

## Input and lifetime

The managed code route accepts literal text, with no rich marks derived from Highlightr fonts or colors. It validates the exact proposed UTF-8 body before UIKit user input or programmatic configuration assignment. NUL and bodies exceeding 65,536 bytes are rejected while preserving the previous valid text and selection. A defensive bypassed delegate callback restores that same retained valid buffer and reports the rejection.

Accepted input captures its native block ID and complete native base synchronously. IME composition remains an undispatched model draft until its commit/end-edit callback. Code-row writes use the original coalescing UI queue; every queued UI callback is also synchronously reserved in the original write-owner ledger. Facade retirement stops new admissions and joins the queue tasks even if a retired reservation rejects before entering its body. Exact native CAS, durable queue, signed ACK, and reconciliation remain in the existing SDK adapter.

A refresh of the same row cannot overwrite pending text or its caret. Code-language changes remain disabled. Headings and other unqualified rich styles remain opaque/read-only. Unknown native code languages/metadata remain in the original complete snapshot; no language migration is performed. The regular Heart route has no prepared input policy and retains its original attributed-text callback.

A later draft racing a dispatched write is retained against its actual captured base. It is not silently rebased over an ACK or a peer edit. The host must resolve retained pending/draft state before closing; this source does not claim seamless automatic conflict resolution.

## Qualification still required

Add AnytypeTests/ManagedOriginalEditor/ManagedAnyCodeRowTests.swift and the sibling ManagedAnyCodeTextProjectionTests.swift as explicit --test-source inputs to the real framework generator. The two new UIKit fixtures exercise the actual original code view, literal callback, pending refresh, caret preservation, pre-input rejection, programmatic rejection and unchanged ordinary callback route. They do not simulate a native ACK or establish product acceptance.

Run the two new projection methods, two new UIKit methods, and the previously accepted intrinsic-font opaque case only if its earlier gate has actually passed. Then qualify a genuine original renderer mount/edit/save/reopen against the same original native owner. Do not rebuild native Go solely for this text adapter.
