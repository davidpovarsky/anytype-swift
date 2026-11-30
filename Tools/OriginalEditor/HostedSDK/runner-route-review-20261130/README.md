# Original SDK dedicated runner review

This is a source review and component-control packet for candidate
`6819405fba4f184fd8f42637901b5eace34aa549`, based directly on
`3684104376b2e7fdba559705afbede558f5059ed`. It grants no SDK, native, app,
signing or release acceptance. The original producer branch was not advanced.

## Route selection and identity

An unset or empty `OTZARIA_ORIGINAL_SDK_RUNNER_ROUTE` repository variable selects
the existing `xcode-27` job route and retains the existing hosted identity
predicate and receipt shape. The sole additional value is
`scaleway-mac-sdk-20261130`. Unknown values and mismatched actual environments
fail admission.

The additional route requires a canonical descriptor committed at
`Tools/OriginalEditor/HostedSDK/dedicated-runner-route.json`. No such descriptor
is included in this change. The descriptor must identify three distinct actual
ephemeral runner registrations, one for each original job role. Each role has
the exact reviewed five-label set. The current authenticated workflow job must
match its registered ID, name and labels; actual runner variables must describe
the same environment. Explicit authenticated group observations are retained;
an omitted group field cannot be converted to a guessed null value.

The descriptor and runner-identity validation functions are identical, by AST,
to the separately reviewed downstream app admission helper. The producer also
checks actual descriptor bytes against `git show HEAD:<path>`. The app admission
independently binds its own reviewed descriptor reference.

## Evidence plumbing

| Boundary | Route evidence |
| --- | --- |
| Debug admission | Authenticated current job plus committed descriptor |
| Debug packet and FINAL | Explicit actual Debug `runner_route` |
| Release admission and job context | Explicit current platform role |
| Completed Debug prerequisite | Same descriptor, real completed Debug role and source-input binding |
| Release execution descriptor | Current platform route validated against the authenticated job context |
| Release packet, FINAL and production input | Same explicit platform route |
| Source observations | Descriptor file bytes only; the existing returned source-observation structure is unchanged |

The distinct job identities are excluded from source observations so the
original exact Debug/Release source comparison still applies. The legacy
schema and qualified-input status strings are retained for compatibility;
the additional `runner_route` explicitly identifies self-hosted execution.

## Verification scope

Twenty component cases run against real temporary Git repositories. They test
all three role identities, canonical committed descriptor bytes, current
environment binding, exact labels and repository identity, group omission,
cross-route evidence, source hashes, and the actual Release descriptor
creation/validation functions. Their job/environment fixtures are explicitly
synthetic and confer no GitHub or native execution credit.

Source review verifies that the workflow differs only in its two route
expressions and two ordinary environment entries. Original steps, job ordering,
matrix, concurrency, deadlines and toolchain commands are unchanged. The
original native restore, compiler, external-consumer and binary functions are
unchanged. Only three of the twenty governed adapter declarations change; their
original source hashes and reversible inverse checks remain intact. Historical
pin receipts retain their original bytes.

The original source-only transition, generated-source and assistant-source
observers run against the clean committed candidate and the retained real clean
`c8ebfb37bf153e15f02d1d8f6e399e2cb5d8496a` baseline. This is not the complete
hosted `source_observation` or a fabricated production identity. Their exact
results and hashes are retained separately in this packet.

## Activation remains separate

No repository variable, runner registration, listener, descriptor, toolchain
installation, SDK producer or app release was activated. A future actual run
still needs the authentic registered runners, exact original physical
workspace/toolchain inputs, sufficient measured storage, and the original
fresh-workspace checks for each job. All three original jobs must complete on
one source/run/attempt before any downstream SDK admission can be granted.
