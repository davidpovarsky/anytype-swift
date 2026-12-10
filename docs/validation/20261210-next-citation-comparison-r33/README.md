# Citation review → original comparison → verified return (R33)

This source change adds a complete workflow to the existing document citation
review: select exactly two displayed reference occurrences, compare them in the
original comparison screen, and return to a freshly verified citation review
with those same two occurrences selected.

Product commit: ab89636382f5dd14f8a9c19964e17fb888bc9824.
Tree: a624c9db75b09ca8c93dd9b81a186c12b3c94bfe.
Sole source parent: 5bb24941db0d0e5e1adc938864959ad205c20f7c.

## Actual product flow

The existing Read, formatting, all/one/selected Copy and original row details
remain. The Compare button uses the original occurrence ordinals within the
displayed Review UUID. Two occurrences of the same reference or record ID are
still two distinct choices. Selecting one, more than two, duplicate ordinals,
or an occurrence absent from the displayed review cannot admit comparison.

The actual Button captures a RenderedAction before it is invoked. That action
contains the review witness and the consumer visit. Admission checks the
current review, selected set, locale/style, visible parent and native scope.
The visit is consumed before the first await. An old action retained across
close/reopen, review replacement or changed selection cannot start a read.

After the original Workspace read, the whole ordered Input must still match,
including records not displayed as citations, unknown fields, raw UTF8 and
Date bits. The unchanged DocumentReferenceComparison presentation performs its
original read, choose and compare gates. No provider, pair implementation or
saved source capture is substituted.

The unchanged SourceComparison renderer owns its original NavigationStack,
source reads, panes, Close, find/difference/alignment controls and reader
navigation. This consumer supplies the exact original pair and adds a Return
button below it. Invalid semantic reference data can still be displayed by
the original citation review but cannot become a comparison pair.

## Real dismissal and return

The old citation presentation is discarded before the child is shown. Setting
the child binding to nil requests hiding only. Its exact UUID remains held
until matching actual onDismiss. If the parent actually disappeared, a separate
parent onAppear is required; neither callback fabricates the other.

Return performs a fresh original read and full original Input validation.
Success creates a new Citation Review UUID and selects the same two occurrence
ordinals. It never reactivates an old Copy request. Installation consumes its
restoration value before calling the View. Failure leaves the old review
retired and requires an explicit new Read.

The original renderer can still request the reader. Its original comparison
handoff must observe real matching dismissal and verify the entire original
Input again. Both that handoff and this consumer continuation are consumed
before the synchronous original Workspace native-owner/open call. An original
Void callback return is not evidence that a screen was presented or that any
persistent operation completed.

## Scope and preservation

Only these product files change:

- Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchCitationReview.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchCitationReviewView.swift
- Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchCitationComparisonTests.swift
- AnytypeTests/PinkhaResearchCitationComparisonLifetimeTests.swift

The whole original Core prefix and all 19 original Core declarations remain
exact. Eight of the 12 original App functions remain exact. The four explicit
function deltas add admission/lifetime integration to Read, Copy and retire,
and comparison-specific user error messages. Whole forward/reverse
reconstruction also covers every import, computed property, View modifier and
new declaration.

Both prior citation fixture bodies and all 20 of their methods are unchanged.
The original Workspace, comparison presentation/session, renderer and all
retained target configuration bodies remain byte-identical. The register
retains its complete 206,214-byte source-parent prefix and adds only this
workflow's appendix. The separately frozen R32 Study workflow and original
native control proposals are not rewritten by this branch.

## Genuine fixture coverage and remaining acceptance

There are 20 new PinkhaKitTests methods and 26 new AnytypeTests methods. They
use the real consumer, captured production action, original record types,
original comparison presentation and the actual retained Task. Per-instance
read gates exercise uncooperative completion without inventing a native owner,
provider or replacement workflow. Gates are released and Tasks joined.

Coverage includes full hidden-record mutations, raw identity, repeated
occurrences, stale actions before admission, stale completion after retirement,
both dismissal/parent-appearance orders, original scope denial, new Review
identity and consume-before-callback reentrancy.

The original Package.swift target path, pinned Kit fc4b0aca347e6ad9f9172231b3f06d0fba184fea,
AnytypeTests synchronized group, Anytype scheme/Debug configuration and existing
test plan are unchanged.

The author performed only bounded GCP source conservation and normal Git
publication. Swift compilation, Core/App execution, mounted sheets, reader
presentation, iPhone/iPad layout, Hebrew/English layout and VoiceOver are all
NOT_RUN. A separate independent semantic source peer and actual original target
acceptance are still required. Public Git readback proves the published bytes,
not runtime behavior.
