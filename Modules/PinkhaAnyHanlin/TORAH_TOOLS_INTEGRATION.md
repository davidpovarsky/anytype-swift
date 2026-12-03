# Shared Torah tools in the original Pinkha host

## Production composition

This contribution extends `PinkhaHanlinHostRouter`, the existing catalog,
executor, replay ledger, cancellation owner and metadata owner used by both
`AnyHanlinHost` and the application's `PinkhaHanlinReadWriteHost`.
It uses the actual `HanlinTorahToolContributor` and the existing
`TorahInspectorCore.TorahProviderRegistry`; it owns no content engine.

The canonical `Dependencies/Hanlin` checkout must contain root HanlinSDK
**f74bf45fc848674b0c647d832364959ed4bff66f**, or a reviewed successor preserving
this contribution. The module consumes its `HanlinTorahTools` and
`HanlinAgentCore` products from that SAME package. It does not introduce the
nested standalone HanlinTorahTools package into the application graph.
TorahInspectorKit is the same **968893c1eb902b7a78e227cb6df9aa26980f96f2**
package identity used by PinkhaTorahPresentation. The existing exact-source
Native job may set `TORAH_INSPECTOR_KIT_ROOT` to its verified checkout.

The current original application materializer is `Tools/Hanlin/application_source.py`,
with tracked `Tools/Hanlin/application-source.json`. At this contribution's
7779cdddcf058e0d6a4aef54c76f790589a03424 base that contract pins
9e35545895e5da16fc7f8e961ee6d42cc75e2140 and explicitly admits nineteen package
manifests plus its application product declaration. Final PRO-03 intake must
update that SAME contract to the merged original generated source, including the
new product and its additional manifest/hash. The historical four-package
`Tools/Hanlin/source.json` profile remains a separate existing profile and is
not repurposed. This feature commit does not claim that final app materialization
or the full app build has already passed.

The native composition owner calls the host's `installReadOnlyTorah` before
the first catalog request, using one `PinkhaHanlinTorahInstallation`:

- `registry`: the actual shared provider registry owned by the content service.
- `providerIDs`: the explicit providers for this original source context.
- `allowNetwork`: the actual host's network policy, false by default.
- `validateSource`: the original Inspector/source lifetime validation. In an
  Inspector this checks the captured `TorahEditorAIContext`; the source-only
  native validation must avoid recursively invoking the full mounted-prompt
  validator.

Installation is one-shot, cannot rebind the original session, and grants no
permission. The original native read adapter must independently approve
`validateRead`. Denied read consent keeps the contribution out of the original
catalog. Source retirement, account/Space/scene changes, native selection or
revision changes, cancellation and deadlines fail closed on invocation and
again before payload publication. Catalog revision remains the original
router's revision 1; delegated legacy validators are not rewritten. Every
dispatch resolves the full current catalog again.

## Execution and original receipts

The actual original Hanlin dispatcher routes `torah_get_section`,
`torah_search_text` and `torah_cite` into this same router. Full original
logical identity and descriptor revision are checked; an ordinary document
read cannot be mistaken for a Torah read. The contributor's original exact
schema and JSON/projection validator run before a bounded fingerprint enters
the existing cross-route reservation ledger. Exact original JSON contributes
to that fingerprint, including scalar spelling and exact numbers.

Read tasks are held by the original router. Cancellation cancels the actual
provider task; drain awaits that same task. Synchronous presentation revocation
also cancels active reads. A bounded timer uses the invocation's original
deadline/timeout even for direct host calls. No result is called drained solely
because cancellation was requested. A provider that fails to honor cancellation
must still settle before drain completes.

Only payload-free `metadataReceipt()` values remain in the original receipt
map. Original-scope disposition is retained before stale/cancelled delivery
checks, so retirement cannot relabel an already dispatched call as a new
attempt. Existing native create/save routes retain their original authority,
confirmation, journals and receipts.

## Mutation boundary

This installation exposes no `torah_insert_quote`. A UI insertion action or an
unsaved draft cannot provide the contributor's required original atomic editor
receipt. The existing native association repository's prepare/commit methods
also do not establish atomic text insertion plus source association. Adding
that route requires an actual original editor operation with expected revision
and selection checks, native consent, original journal/idempotency and a durable
correlated receipt. No substitute transaction or permission store is created.

## Validation scope

`PinkhaHanlinTorahRoutingTests` exercises the original router, original
contributor, actual Core registry and original dispatcher with bounded
synthetic provider/native-access fixtures. It covers the same catalog, original
consent, one-shot installation, real read/search/cite dispatch, source retirement
and consent revocation after awaits, provider cancellation/drain, shared
cross-route replay prevention and exact original arguments. These tests do not
claim actual corpus bytes, a real model, a native write, an installed app or
physical iPad acceptance. The parent PRO-02 lane owns the single Native run.

All changed implementation files are downstream Pinkha-owned. The original
Anytype editor, Heart, protobuf, native engine and document identity/migration
protocol are unchanged by this contribution.
