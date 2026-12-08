# Filter questions linked to one original source

The original source-questions sheet now offers local text/resolution search, question kind and an option to hide resolved questions. It shows how many original linked questions remain visible, distinguishes a filter with no matches from an actually empty source result, and provides a clear action. The bilingual caption explicitly separates these controls from the study board filters.

Matching uses the existing PinkhaResearchBoardProjection rules. Terms are joined with AND and can match the original question text or resolution with the same case and diacritic treatment. Only original linked Row values are selected, in their existing order and UUID identity. A source label, unrelated question or different canonical reference cannot create membership.

## Identity, authority and lifetime

This is a descendant of accepted batching delivery 307f06876910888a4344d0ae22dd5b76ae204c85, with its complete batch preparation, collision handling, raw Unicode keys, source/capture/edition payloads and all hidden question/record witnesses byte-identical. The source projection and its full input are never replaced by the filtered subset.

The complete original read and fresh navigation methods are unchanged. Changing a filter synchronously cancels the original pending navigation before setting the local value. Filtering triggers no provider request. A subsequent row action still rereads original canonical links through the existing authorized Workspace route and compares the full retained witness. Changes to hidden questions, hidden links, source capture, edition or generation therefore still invalidate a selected row.

Incomplete canonical links remain reported using the full original unavailable count, even when no visible row matches. Local filtering does not upgrade completeness or permissions.

## Real fixtures and unexecuted acceptance

Ten new original-domain XCTest methods cover default order/scopes/edition, AND text and resolution search, Unicode/case/diacritics, all four kinds combined with state, identical-looking UUID occurrences, canonical membership boundaries, full unavailable counts, hidden input and record changes, capture/edition/generation retirement and a 2,048-question value/order check. The large fixture is not a timing benchmark.

The seven original SourceQuestions tests, five original presentation tests and ten accepted batching tests remain byte-identical. The focused source/presentation/filter set is 22 methods; none ran for this change. Swift compilation, original App typechecking, mounted SwiftUI, RTL, device, provider/RPC and performance acceptance remain NOT_RUN or NOT_MEASURED. Historical original source acceptance does not qualify the new feature.

## Ownership and evidence

Task 1221296018507344 under IDEA06 1219881052322677 continues positive original story 1221197087124426 for the same Research owner. The one original exact-path ownership audit job_5a4afda081f2 closed all 2,388 recorded command groups, three transports and its GCP controller; no scoped dirty/read conflict was observed. Known historical copies were compared with their own Git HEAD. Limited discovery and unknown owners remain protected; remote reader self-absence is not separately asserted.

The scope is only the original SourceQuestions Core, its original View, the new filtering fixture and these docs. Workspace, original producers, providers, SDK, package, dependencies and native controls are untouched. Raw foreign-containing host/registry/Asana/HB/inbox artifacts remain private. No physical bytes, leases, caches, archives or resources are released by this source delivery.
