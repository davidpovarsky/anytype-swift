# Questions linked to the collected group

The existing group filter narrows collected sources, but the questions list follows its own search, kind and canonical-topic filters. This change adds an explicit current-document question review for the selected collected group.

## Behavior

The user opens “Questions linked to collected group” and chooses Read. One original authorized full-record read is bracketed by original repository source/question reads. The unchanged SourceQuestions resolver is then applied sequentially to each captured source, off the main actor. Rows retain original question order, include resolved questions, and preserve every distinct capture/edition as provenance. Document, block and semantic-excerpt scopes come from the original resolver. Canonical membership is not edition-specific.

The UI states that board search/kind filters do not apply and that coverage is limited to this document. Every capture has its own question and unavailable-record count; unavailable counts are never presented as distinct global records. Empty accepted results, errors, cancellation and retired reads remain separate.

Each Review or Go to location action rereads the complete original working set and association records, validates current owner/scope/generations, then uses the unchanged QuestionReviewView or openQuestion route. A matching question ID or display label is insufficient. New modal admission retires the older document-comparison handoff and is included in the existing presenter guards. The original review's own save/ACK lifetime is preserved; its dismissal triggers a reload without implying a write succeeded.

## Scope and identity

Only the five claimed paths and these scoped docs are changed. Original group membership, canonical resolvers, formatters, SDK/provider, stores, editors and G5 reader-menu ownership remain unchanged. The group input preserves original group selection while fencing the raw group/scope bytes, complete ordered captures, question payloads, both accepted generations, all original record fields, public shadow fields and Date bit patterns. Repeated canonical references and editions remain separate captures.

Projection reads and navigation are explicit and cancellable. Replacement, permission/access change, generation change, cancellation and closing the view retire pending reads/actions. No provider fetch or full-index query runs in a body or background task. There are no new persisted fields.

## Ten planned genuine Core methods

The new suite exercises original group behavior and repeated editions; original canonical codec and document/block/semantic resolvers; exact UTF-8 identity; full capture/question/generation changes; canonical payload/order/shadow/Date changes; partial malformed/ambiguous links; read retirement; fresh action and exactly-once completion; a real suspended Task replaced before its original result returns; and 64 captures with 8,192 provenance matches plus actual Task cancellation.

Core, grammar, App typecheck, mounted presentation, original native reader and device behavior are all **NOT_RUN** at this source publication. The Core fixtures are not substitutes for App/runtime gates. No native dispatch or cache reuse is authorized by these files.

## Ownership

Base e8b7064b0aae93d424066bf3faa4a3189f60a906; IDEA06 task 1219881052322677; claim story 1221202793844308. Fresh Asana/HB/inbox/GitHub and Mac1/Mac2/GCP evidence is bound by ownership-scope.json. Missing, bare, permission-failed and truncated inventory records remain UNKNOWN.

The prior Heading10 source remains 2ebbf65d740d487bfe6abd263fbbd35aa48321eb with its independently closed 10-pass phase. This new source does not alter or rerun that result.
