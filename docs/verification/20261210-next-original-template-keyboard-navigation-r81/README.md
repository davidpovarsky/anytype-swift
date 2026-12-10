# Original template keyboard navigation — R81 R2

This isolated continuation adds keyboard navigation to the existing Type catalog and application template picker on source base71ea9c97cbad2f9bcb7d9fee65803ccb1e38d4eb.

## Behavior

The horizontal Type catalog uses unmodified left/right arrows with the existing layout direction; the application catalog uses up/down arrows. Movement changes only local keyboard focus and scroll position. Return delegates to the original Type card callback or application preview-selection snapshot. Apply, default-template changes, native service writes and host closing remain their original separate actions.

The focused result region checks its live focus and search-focus bindings, current full rendered order, query and original model/presentation or reader lifetime. Tab, text editing, IME, modified keys and repeated Return retain the existing system behavior. Type editing and permission gates are preserved. Reentrant callbacks are rechecked and an activation consumes its local target before forwarding.

## Focus-loss correction

Independent R84 found that the first frozen R81 callback could receive a nil action witness while a real child overlay or original pending operation temporarily blocked actions. Its local target could survive focus loss and become valid again. That first source and its unused publication plan remain blocked history; they were not published.

R2 passes the render's full CatalogSnapshot to the actual focus-loss adapter independently of the optional keyboard witness. The original model checks its exact owner/presentation or ReaderKey and current query/catalog before clearing only the matching local target. A stale callback or regained live focus cannot clear the current target. The original action-admission, selection, ApplyIntent and pending/uncertain/default write barriers are unchanged.

## Evidence and acceptance

The seven frozen Swift files total155,617 bytes. They include four original consumers and three genuine App fixtures. All79 baseline consumer functions, all92 first-freeze functions, all45 first-freeze methods and all155 earlier methods in eight original fixtures are byte-exact. The36 retained original contracts remain protected. The architecture register preserves the full244,381-byte base prefix and the explicitly historical R1 appendix, followed by the R2 correction record.

Current new App inventory is50 methods:14 Type,13 application and23 lifetime. Five added regressions use the same production focus-loss adapters, original pending service return/failure, real UIKit over-full-screen cover/uncover, stale query/replaced-reader callbacks and regained live focus. Independent R84 closed the sole F1 finding in source. Its three exact source reports are included unchanged.

All50 App methods, preserved methods, Swift compilation, Native acceptance, CI, mounted hardware-key/IME/RTL/VoiceOver/scroll behavior and device acceptance remain NOT_RUN. Source review does not establish runtime success. No Mac or controller was invoked. This source publication does not retarget Root's separate finite Source520/Native800 acceptance candidate.

Original provider limits, suppressed subscription errors, Type String-equality ambiguity and Void/default acknowledgement limitations remain unchanged. There is no invented durable acknowledgement, rollback or automatic retry.

## Exact publication boundary

This commit contains only seven Swift files, the append-only register, four own source documents and three exact independent peer reports. Private full inverses, raw authority, messages and machine evidence are excluded. No Coordinator, producer, provider, renderer, SDK, project, existing fixture or shared branch is changed. Frozen review entries retain their historical pre-publication status; actual Git custody is a separate author receipt.
