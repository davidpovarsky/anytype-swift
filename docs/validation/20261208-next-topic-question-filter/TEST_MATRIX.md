# Real fixture matrix — not executed

All cases call the original TopicQuestions/Input/State and original canonical DTOs. No parallel resolver or fake provider is introduced.

| Method suffix | Boundary |
| --- | --- |
| DefaultFiltersKeepOriginalRowsAndAllCaptureProvenance | Default and whitespace query preserve native question order, resolved questions, all capture UUIDs/ordinals/scopes and exact action tokens. |
| TextSearchUsesOriginalANDWhitespaceCaseAndDiacriticRules | Manual AND/cross-field expectations and original BoardProjection parity cover Hebrew, Latin, composed/decomposed accents, whitespace and bidi text. Source labels are not searched as question text. |
| EveryKindAndOpenOnlyComposeWithoutChangingQuestionPayloads | Every original kind, open/resolved inclusion and query intersection retain the original question objects and coverage. |
| CaptureUUIDFacetKeepsRepeatedEditionsAndRejectsUnknownCapture | Repeated canonical references with separate editions remain separate capture choices. Filtering one retains both matching captures; unknown/out-of-group UUIDs do not fall back to all. |
| AllFourFiltersIntersectAndKeepTheOriginalQuestionOrder | Query/kind/open/capture intersection preserves supplier order and complete multi-capture matches. |
| NoMatchesAndPartialCoverageDoNotHideOriginalUnavailableLinks | Malformed links and all-kind collisions retain per-capture unavailable counts and the complete input, even when visible rows are empty. |
| HiddenQuestionAndUnselectedCaptureChangesRetireFilteredRows | Hidden question payloads, unselected capture unknown fields/order/removal and replaced generations reject a retained visible token. |
| HiddenCanonicalRecordBytesOrderAndDatesStillInvalidateActions | Unrelated full-record metadata, shadow fields, positive/negative zero Date bits, removal and supplier reorder remain in the authorization witness. |
| FilteredRowActionsKeepFreshReadSingleUseAndRetirement | Filtered tokens carry the full input; a fresh original read, one-use completion, retirement and hidden-input failure keep original state semantics. |
| LargeGroupFilterRetainsOriginalOrderAndEveryCaptureWitness |64 captures/128 questions/8,192 matches; a composed filter selects eight exact original questions while retaining64 matches per row and complete coverage. No elapsed-time assertion. |

Original TopicQuestions10, SourceQuestions7 and batching10 methods are retained byte-for-byte. New filtering10 methods are source only. Core20 immediate /37 across the four retained files; all Native/App/measurement gates remain NOT_RUN.
