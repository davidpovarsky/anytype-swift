# Original source difference review

This continuation adds direct changed-passage selection, Previous/Next navigation, a local query, both complete texts, and opening either original passage in the existing comparison View.

The original difference admission and text-run algorithm remain unchanged. Rows are built only from the original accepted changed references and cached runs, in loaded order. The UI distinguishes an unavailable comparison, accepted zero differences, and a query with no matching changed passages. It continues to disclose the loaded range and unspecified-language literal mode.

The actual View-owned MainActor presentation binds both the current accepted review and its current filtered membership. Each navigation or reader action validates the current original Pair and both full original TorahTextDocument payloads, including unchanged and hidden passages, source/version/license metadata and raw provider payloads. Query folding affects display only; identity and witness comparison use exact bytes. Acceptance builds the retained witnesses once; explicit actions validate them. Rendering rows and scrolling do not rebuild the original diff.

The View uses the existing canonical scroll bindings and unchanged original open(document:pane:source:segmentRef:) route. Opening a reviewed passage consumes the matching review presentation before calling that route. The original Study child dismissal and reader handoff remain unchanged. A delayed callback from an earlier presentation or filter cannot alter the current presentation. Turning review off, replacing/loading/retrying a source, starting an insertion, closing or disappearing retires review authority. It does not cancel or clear an admitted insertion.

## Source boundaries

Base: b0ec8276ad8103c1b53b7a50d2012dc0b55d65f6 / tree654594c2519372c8dd52e0b52583aa5d266c4115.

Exactly two existing consumer files change and two genuine fixture files are added. The existing 14 Core test methods, original text-diff algorithm, Pane, Find, Alignment, insertion/passage operations, original model reader and current Study successor remain unchanged. Package, project, test plan and scheme remain unchanged.

Root grant: 46db6a5ff02de0526cceaf612a3c62135d1e9fafab5afd6453c0bf173833acb3.
Original Research author: agent-30674a23edc04dc3b3771c6d255c64dd / chat-b7578f4c020e43849da5337f9fd906ab.
Own OPEN task: 1221353915594972.

## Verification and limits

The source-only checker replays all six Core and fourteen View edits in both directions, checks 19 complete original inputs (601,546 bytes), preserves 36 complete original function bodies plus the original admission prefix and View initializer, and inventories the exact fixture methods and unchanged target configurations.

Sixteen new Core methods use the original immutable edition receipts and explicit original-DTO controls. Sixteen new App methods exercise the actual presentation used by the View, including hidden-payload invalidation, same-UUID replacement, filter/presentation generations, original insertion reservation and original model reader resolution. The old 14 methods remain byte exact. The complete scope is 30 Core methods and 16 App methods.

The Python source checker is not a compiler or a test run. Swift, all Core/App fixtures, mounted UI, Native/provider/Editor integration, device/RTL and performance acceptance remain NOT_RUN. The App cases use controlled original DTOs and do not claim live provider or mounted UI behavior. There is no new provider request, writer, retry mechanism, canonicalization, permission, retention policy or persistence guarantee.
