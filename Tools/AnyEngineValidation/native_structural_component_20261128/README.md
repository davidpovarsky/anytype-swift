# Native structural component: isolated Go source candidate

This package is an unregistered Go implementation of a bounded compound-event reducer. It uses the actual SDK `crdt.Change` and `crdt.ResolveRecordIds` types and the SDK's unchanged module context. It has **not been parsed, formatted, compiled, or tested**. No native capability, source map, live source tree, account, editor API, or runtime is activated by this commit.

The four current source files are under `overlay/sdk/internal/structural/` and total 68,486 bytes. Their intended native import path is `github.com/anyproto/any-sync-sdk/internal/structural`. `CONTRACT.json` pins the whole sources, exactly fifteen new test parents, unchanged module files, and nineteen complete mapped non-test CRDT package rows. Root separately owns resolution of the real transitive compilation graph and any bounded actual component run. Copying a few CRDT helpers or supplying stubs is outside this proposal.

## What the source implements

The reducer folds a finite set of native envelopes using causal ancestry and a stable native CID tie-break. It validates complete groups in a private candidate state and publishes either all admitted effects or an explicit conflict. Missing ancestry is pending. Native peer-local version IDs are never used for replicated ordering. Unsupported legacy edits remain conflicts; permanent native deletion remains absorbing.

Semantic anchor marker spelling and scope remain fixed. Current physical target vectors may change through explicit lineage; Undo/Redo creates fresh native IDs. The component does not resurrect a permanent tombstone or silently rebind a foreign marker. The result is always provisional, because a newly delivered concurrent event can change global conflict acceptance.

## Preserved first draft and required correction

The complete first draft and its contract remain under `history/`. Source review found that an unbound consume-only row could be restored by two different inverse events. The corrected source requires one applied inverse successor per exact target receipt, rejects duplicate active physical rows for one logical origin, and checks restore births against the post-consumption candidate. Normal Undo/Redo proceeds through each new current receipt.

Only `checkpoint`, `applyGroup`, and the existing inverse test parent changed. The five literal edits and complete unified forward/inverse checks are retained under `reviews/` and `diffs/`. Added controls cover sequential and concurrent double inverse, all six delivery permutations, exact-CID re-delivery, reuse of an old target after later retirement, a valid inverse of the new current receipt, and contradictory checkpoint lineage. All prior test assertions and the fifteen-parent selection are retained. **No method has run.**

Root's source review is included verbatim. It is source clearance for a separately admitted component workload, not native acceptance.

## Native ancestry evidence

The existing native replay item does not itself retain parents. The current object path stamps the decoded change from the native tree before replay admission; that stamp fills `PrevIds` from `tree.GetChange(ChangeId).PreviousIds` when available. The source contract pins this complete chain and its limitations. This component refuses to infer ancestry when that lookup did not provide it.

The two newly observed native type bodies and the exact bounded read-only observer/raw return are retained under `witnesses/`. They establish source identity only. They do not prove a new native execution or authenticated structural event.

## Remaining integration work

Native signature/ACL/current-writer admission, exact activation/checkpoint verification, prepared identity and uncertain-reply recovery, atomic durable projection/receipt storage, editor topology and Unicode rules, supported API/version admission, and incremental/checkpoint integration remain open. The public checkpoint value is data, not an authorization token. This bounded reference fold does not yet provide a production keystroke path.

This additive carrier has sole parent 6057c26f6eb0fbd1ba499f2233fdba15ec439917. It preserves the earlier exploratory model and all parent source paths. The pure model's historical V8 observations remain separate from this Go candidate; no test credit is transferred. The active native64 maps remain unchanged.
