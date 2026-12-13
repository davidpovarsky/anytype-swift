# Original typed rich read-only entry — 2026-12-13

## Source and scope

Base: `91ec1fff80ed53b190d859998f49735e3240f564` (original producer; direct child of `3f00685fb75d7b2bee07c2792637ac5c33a227ce`). This successor extends the existing downstream `PinkhaAnyHost` and `UnifiedDocumentsSDK` packages. It changes no native binary, protocol, schema, library implementation, mutation flag, runtime, store or host mapping.

The existing native complete-rich/read route and typed decoder were reachable through a Store admitted for rich mutation. The new public `AnyManagedWorkspaceService.readStructuralRichDocument(objectID:epochCID:authorize:)` calls that same route under the original application owner, workspace lease, native account/run, managed-object read permission, caller authorization and independent rich-read capability. The owner and current read permission are checked again before delivery. Omitted epoch uses the original locked sole-active-epoch discovery; it does not activate an epoch.

`ManagedDocumentsAdapter.readNativeRichDocument(_:epochCID:)` checks the original document scope and signed logical identity, then delegates to the original service. A generic backend is refused. `withNativeRichDocument` and its mutation-qualified journal scope remain byte-identical.

The original `requireSameWindow(AnyTorahQuoteRead)` remains unchanged. A typed-to-typed overload also compares both complete original observations through `AnyStructuralContract.same`. The original native contract derives these styles from the same canonical block bytes; the extra comparison also refuses an internally inconsistent style response without adding a canonical parser, digest or replacement DTO.

## Focused acceptance

- Host8: original owner + controlled HTTP client; independent reads with all mutation flags false, full unsupported/Unicode content retention, omitted/exact epoch, unavailable read service, current read permission after response, caller revocation, changed native run/revoked owner, invalid route components.
- Host1 decoder regression: same native window with a different valid style row is refused by typed-to-typed comparison; the existing window-only comparison is unchanged.
- SDK3: foreign scope/changed signed logical identity, revoked adapter and generic backend refusal. No synthetic backend is represented as a successful native rich reader.
- Public external compile fixture: new reader and comparison are callable without @testable/SPI or a journal.

These component tests do not establish actual native storage/signature, original UIKit/editor, Notebook integration, three-app synchronization, device or release acceptance. Execution receipts record their exact scope and status separately. No existing accepted Host12/SDK7 or original decoder cohort is scheduled for a duplicate run.

## Notebook consumer

The separate Notebook successor calls this exact API, stages the original rich observation and structural asset-reference observation only after their original windows match, then uses Notebook's existing structural asset export loop and final asset read. A final typed rich comparison must pass before return. Every read and callback retains the current child/owner fence. Partial staged data is not publication or a batch ACK.

Notebook remains on schema2/sharedWrites=false. Its root producer pin is not changed by these isolated sources. Production workspace mapping and actual native consumer acceptance remain separate open gates.
