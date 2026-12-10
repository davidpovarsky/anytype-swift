# R34-F1 — original chapter-return action correction

The original Return to whole-document review Button now uses the production `PinkhaDocumentSectionSourcePresentation.ReturnToWholeDocumentAction`. Its rendered ticket is fixed when the Button is built. On invocation, the action reads the actual SwiftUI State Binding and the live complete chapter context. It admits only the matching current ticket with a selected chapter, invokes the unchanged `focus(nil)` guard, commits the consumed value through the Binding, and only then calls the scroll effect.

This ordering lets the callback observe the cleared chapter and new ticket. Replaying the captured action, including reentry from the effect, is rejected. The action has no native navigation, Reveal, storage, provider or reader authority.

## Exact source and conservation

The published source is `da2c3fea8f61bb133c5b9120c70336e6518d2442`, tree `d9dda1bd4bc90866f3da0489c5d61cd7e0bbe1e8`, sole child of `7fab8824a17816e8876b2752708bd2f1830648be`.

Only the original AssociationsView and its existing App fixture change. The upstream register retains all 212,417 earlier bytes and appends 1,588 bytes. The Sidebar, Core projection and Core fixture remain byte-exact. Existing focus/transfer/reveal helpers, prior 20 Core and 24 App method bodies, and inherited protected original declarations/contracts are preserved.

Three new App methods invoke the same production action that the Button uses:

- Retained action after a different chapter was selected: no scroll and no replacement-state mutation.
- Changed owner, visit, content epoch or input before observation, and explicit retirement/reacceptance: no effect.
- Valid action: state is committed before callback, scroll occurs once, reentry and replay are rejected, and the original occurrence selection and complete records stay unchanged.

The whole forward/reverse proof contains all four exact code-span operations and the register append, complete before/after bodies, and lexical function-body conservation. Its extraction is a comment/string-aware source check, not a Swift compiler or AST result.

## Custody and limits

All three source bodies, 283,800 bytes, were fetched completely at the immutable source commit. Eleven current canonical trees were fetched and compared with the full exact overlay of retained original vectors. Only the three authorized leaves changed.

Historical product `8225f110` and final `7fab8824` remain immutable and SOURCE_BLOCKED by the independent R34-F1 finding. This correction is submitted for a distinct focused peer before shared integration.

An author-side Git descriptor helper initially used a literal backslash-zero instead of NUL. That metadata error was corrected before any Git mutation, with unchanged source bytes/SHA256. Only the R2 inverse/freeze Git OIDs are current; diagnostic evidence is retained. A later local readback verifier used the wrong manifest field name and stopped after saving the complete packet; the corrected verifier consumed that same packet without repeating Git writes or reads.

All Core, App, Swift, Native, mounted UI, accessibility, RTL and device runtime acceptance remains NOT_RUN. Root retains shared integration and runtime admission.
