# Original A2UI package ownership in the R17 inventory

Status: source-only collector correction. No Mac collector, package resolver,
compiler, test, restoration, native runtime, or cleanup was executed for this
source checkpoint. Frozen `1f4805cfdc08e0207ccb1e4662ab0a879068860f` and its actual
R1/R2/R3 observations remain unchanged.

## Observed failure and exact owner

The actual R3 inventory stopped at `package-manifest-bound:a2ui-swift-core`.
The original collector required at least one `Package*.swift` immediately in
`swift/core`. Root's bounded read of exact dependency
`3ed9601862ecc78027e20ac80ad8b1b98a5d9079` established that `swift/core` has no
package manifest. Its real package owner is the repository-root `Package.swift`.

| Original input | Bytes | SHA-256 |
|---|---:|---|
| A2UI root Package.swift | 4,198 | `28501404ddc90b9b9f6d753584e055a0a052b6d867b5688c6bc37d30ffbe55bb` |
| Generated original Hanlin Package.swift | 74,946 | `5a616646a187c08e654dfd4169b91118bab77bb76043910a131626032ff323ae` |
| Original Hanlin package manifest | 3,311 | `81f8fc38bf084527dc7dbb6df353b6bcbe1c8f941bf55902c9c4d874a3e96283` |
| Root A2UI observation | 5,834 | `64e3f386fa66b3db7bfc2f7e99a52249b590512b59e1238c936bb29ce86b87f2` |

The root A2UI file is byte-identical to `git show 3ed960:Package.swift`.
The observed directory entry is lowercase `a2ui`; the original path check is
preserved. The observed file is UID 501, mode 0444. Its mode remains ordinary
captured input data; no permission is changed.

## Original graph join

The generated Hanlin package declares the exact original A2UI URL/revision at
line 25. Its `HanlinA2UI` target (lines 321–323) and `AI_Hanlin` target
(line 398) consume these four original products:

| Product | Original target(s) |
|---|---|
| A2UISwiftCore | A2UIJSON, A2UICore |
| A2UISwiftUI | A2UISwiftUI |
| BasicCatalog | BasicCatalog |
| BasicCatalogSwiftUI | BasicCatalogSwiftUI |

The root A2UI package defines those products and their targets. It declares the
original `A2UISchemaGenerator` executable and build-tool plugin under
`swift/core/Tools` and `swift/core/Plugins`. Core target paths are under
`swift/core/Sources`; SwiftUI target paths are under `swift/swiftui/Sources`.
No nested `swift/core/Package.swift` is required by that original graph.

The exact c629 original-renderer generator
(`fcfc024e6de95450a441710cc304fc22bf560f002ea7c696e47221a1431cf813`)
copies the original Anytype target's package products and retains its existing
local `Dependencies/Hanlin` reference. The generated Hanlin root package is
already covered by the full original copied-snapshot contract. This correction
does not regenerate either package or the derived Xcode project.

## Narrow source correction

The collector now requires A2UI's single tracked root `Package.swift`, with
the exact body above. This strengthens its former optional-root check. It
records an explicitly empty manifest set for the exact `swift/core` source
subtree. An unexpected core manifest, missing root manifest, changed body, extra
root manifest, wrong revision, or changed lowercase route still refuses
collection. Every other package's existing manifest requirements are preserved,
as are all 78 pinned revisions, the generic 16-manifest bound, and all 13
original generator/schema/catalog witnesses.

The existing build controller remains byte-identical at SHA-256
`0f9889be97f70290b6151f1d81b9eebf42341b195606fcf01b7f68706622f5d8`.
Its `verify_current_inventory` rechecks all 78 original checkout revisions
and every `dependencyFiles` body/mode. The exact A2UI root manifest enters
that existing inventory and is therefore checked at build entry and final
source verification under both original locks. The original Hanlin full
snapshot verifier independently checks its generated package at both boundaries.
The change introduces no new build input or alternate package owner.

The original two-body R14 restoration remains separate:

- `GeneratedA2UIJSONSchemas.swift`: 83,366 bytes,
  `bbfa5901da00ec608aebeae9f8501a7b08025b51beb7a1f7bd9ccc0bfe3ca3ec`.
- `GeneratedBasicCatalogComponents.swift`: 103,345 bytes,
  `44d299b60ebbef0a5e5c11b91bcfbfd9135054f343f2aa0c1cf19deb72e3f0ec`.

These are derived build-tool-plugin outputs, not package manifests. Their exact
prior receipt is `300a674c0f61755c268f27917fcfb9e946d2671fe9451b37eb8e59422ffb45ab`.
No new generator invocation or restore is performed here.

## Retained limits and next actual gate

All original collection deadlines, command timeouts, file/receipt bounds,
holder observations, flocks and source/cache ownership rules remain unchanged.
The build controller's 6 GiB increment, original free-space floor plus current peer growth,
single worker, 1800-second build limit and 125-second owned drain remain
unchanged. No lease, allocation, source/package write, cache retirement, or
foreign-process action is admitted by this source.

Root must review this exact successor, then separately run the bounded
collector and inspect its actual result. R3 is still a failed inventory;
the new source has no current full-snapshot or build acceptance. A subsequent
R17 build and DATA8 runtime require their own admissions and evidence.

## Provenance limitation

The original generated Hanlin package and A2UI root package were read through
root's exact retained Mac-to-Google custody and pinned above. A separate
Ubuntu read of supplier Hanlin Git objects encountered EACCES; no permission,
Git trust, or identity change was made. This source uses the actual copied
application snapshot already bound by the 1f contract, not a fabricated clean
Hanlin Git checkout.
