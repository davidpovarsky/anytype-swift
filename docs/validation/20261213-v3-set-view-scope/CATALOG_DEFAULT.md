# Refresh the original template default after the type catalog returns

This is a separate source successor of
`220464251ab7d4cf41bf5e1ed53389852a3ac42e`. The captured-view fix and its original
four App method bodies are preserved.

## Concrete ordering defect

`SetObjectCreationSettingsInteractor` receives an original object-type provider
notification. Its handler calls `updateObjectTypes()`, which starts an asynchronous
`TypesService.searchObjectTypes` read, and then immediately calls
`updateTypeDefaultTemplateId()` against the previously held `objectTypes` array.
The template callback also computes the default when its own data arrives.

When template previews arrive before the type read completes, both computations
see the old or empty type catalog. On successful type return, the consumer assigns
the new `objectTypes` but did not recompute `typeDefaultTemplateId`. Its original
`userTemplates` publisher combines the preview records, the view default and that
type default; it does not observe `objectTypes` directly. The default card could
therefore remain unmarked until an unrelated later notification. A later change
of the type's default had the same ordering problem.

The successor adds one call to the existing `updateTypeDefaultTemplateId()` after
the original successful type-catalog assignment. It does not add a request,
subscription, retry, writer, UI component, permission, public API or provider.
The existing view-specific override retains precedence over the type default.
Failure and cancellation continue through the original service return. The
independent stale-request and mutation-lifetime boundaries are not changed or
declared solved by this correction.

## Focused App checks

Four additional methods in `SetObjectCreationSettingsCatalogDefaultTests` use the
real interactor and its original publishers. They reuse the original
`ObjectTypeSelectorControlledTypes` actor, whose controlled continuation is
completed with real `ObjectDetails`, and the existing strict provider double.
A finite legacy template reader invokes the exact original callback. No native
document, data write or simulator is created by these fixtures.

The cases cover type catalog after previews, previews after type catalog, a
view-specific default overriding the type, and a later type-default change.
The wait observes the consumer's catalog assignment rather than the desired
default value, so a missing refresh is reported by the subsequent assertion.
All fixture waits have a one-second deadline; cleanup retires controlled pending
reads, removes observers and restores the existing Factory registration stack.

All eight methods in the source file are **NOT_RUN**. No Swift compiler is
available on the source host, and no App, UI or native acceptance is claimed.
Source checks preserve the complete previous register prefix, the literal
one-call inverse, all four earlier method bodies and every existing fixture from
App3be. Original acceptance controllers and the successful UI runner remain
unchanged. Actual four-configuration UI execution remains pending a qualified App.

The original upstream-owned path and owner authorization are the same as in
README.md. This same private consumer must refresh the value after its own await;
a downstream wrapper cannot correct the private published default without
replacing the original consumer. The successor has its own append-only exception
and can be reverted independently without undoing the captured-view correction.
