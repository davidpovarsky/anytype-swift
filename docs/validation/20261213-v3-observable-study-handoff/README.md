# Remove the private Observation module shadow in the Study handoff

Base: `c821f0c60a640cb2f6e8771919edcc700461caa9`.

Shira's actual BFT13 reached Anytype compilation and reported:

```text
type 'PinkhaResearchSourceStudyQuoteHandoff.Observation' has no member 'ObservationRegistrar'
```

The `@Observable` class has a private nested `Observation` struct. The generated
macro code needs the imported Swift `Observation` module, but the nested type
occupies that name in the expansion's scope. The fix renames the private value
type to `StudyObservation` and updates its stored-property type and initializer.
There are exactly three changed identifier occurrences, in one product file.

No alias named `Observation` is introduced. `import Observation`, `@Observable`,
`@MainActor`, the property name, three stored fields, `Equatable`, UUID epoch,
pending intent, weak captures, admission, cancellation, and outer-dismissal logic
remain byte-identical. The type is private; no caller-facing API changes. Reversing
the three identifier replacements reconstructs the exact original file bytes.

## Exact scope

| Input | Before | After |
| --- | --- | --- |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift` | 100,387 bytes / `797055df424cca471d0de38f81c3199e7c353a966e1d3bf12e181cc8f1db1af1` | 100,402 bytes / `05a99e916f8c6a3d0015e4354fb5367a67cf301f3928d49e8633cc74cb0bc1b7` |
| `AnytypeTests/PinkhaResearchSourceStudyQuotePreparationLifetimeTests.swift` | 39,445 bytes / `642118cf35ec16f80cd6230c47208a11d49f98c2b53eab060264781d51a10b03` | Unchanged |

The all-Swift/Python source search at c821 found the class declaration, its actual
workspace `@State` construction, and the existing test suite's `Handoff` alias.
All uses of the private `Observation` name are the three changed occurrences in
the product class. The only remaining standalone `Observation` token in that file
is the module import.

`INPUT_MAP.json` records source bytes, Git blobs, modes, usage locations, the
reported diagnostic, and the bounded source verification. `product.patch` is the
complete product delta with full old/new Git blob IDs. It can be reviewed or
applied on the accepted App lineage without importing any UI-tool ancestry.

`AFFECTED_TESTS.json` lists all 32 existing XCTest methods in
`PinkhaResearchSourceStudyQuotePreparationLifetimeTests`. Their whole source file
is unchanged. The map also records their presence in the existing App174 plan;
it does not change that plan or substitute declared selectors for actual compiled
enumeration. The real card-action and outer-dismissal factories remain the test
subjects.

Noga read the three changed identifiers against the original file and returned
SOURCE_CLEAR for naming, scope, and caller-facing behavior. Source inverse and
test-byte preservation checks passed. No Apple compilation or native test was run
for this isolated source candidate. BFT13's failure remains preserved; a new App
build must establish that the macro expansion now compiles. This change does not
resolve the separately owned C++ interoperability build failure.

Live Mac App, SDK, DerivedData, c048 UI tooling, fixtures, and historical receipts
were not modified by this source branch.
