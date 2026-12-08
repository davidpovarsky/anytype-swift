# Original Atomic sampler: narrow PCM temporary-file integration

## Implemented change

The original Atomic baseline and candidate acceptance controllers both contain the same `allocated_owned_bytes` race as the actual Core40 baseline failure `job_b33cbbcdaf89`: a generated PCM temporary leaf can disappear after enumeration but before `lstat`. This source change applies only the five accepted changes from the original Core40 sampler. It does not change the Atomic product implementation or any of its ten original fixtures.

The new Atomic function is byte-identical to the accepted Core function after exactly two existing Atomic literal mappings:

| Core original literal | Atomic original literal |
| --- | --- |
| `original-native40` | `original-native10` |
| `.anytypecore-cohort40-owner.json` | `.atomic-storage-owner.json` |

Those same Atomic literals already occur in the original controller's caller and owner-file writer. All other function bytes, helper functions, process identities and owner guards remain unchanged.

Only one retained live `original-native10` process may account for an enumerated temporary leaf at `cache/derived-data/ModuleCache.noindex/<uppercase alphanumeric key>/<bounded module name>.pcm.tmp` that yields ENOENT. The original owner record and every ordinary UID501 ancestor are checked. A reappearing leaf must be an owned regular file. The existing module-lock/intermediate scopes, two-sweep maximum, 150,000-node bound, 256-record race bound, inode deduplication and allocated-byte accounting remain intact. Source/control inputs, permanent PCM, wrong phases, multiple/unknown/retired children, aliases and permission failures remain strict.

## Source and evidence

Root source grant: `28e5dfe15373c53ae9ad27b1a52780c6f4afa7c7133ffcd8d1aa7c730711b0b3`.

The complete five-change function inverse, both whole-controller inverses, the two exact literal mappings and unchanged function hashes are in `complete-source-inverse-and-control-reuse-r1.json`. Only `allocated_owned_bytes` changes. The other 42 baseline functions and 43 candidate functions remain byte-exact. The evidence rechecks all 214 protected source bodies, 42 current frozen controls, 144 older files and six source-review-bound outputs.

Original product revisions remain baseline `523cfc1622fa9b7ea749fb4b95b0f8f6d614e771` and candidate `e1d56f2a1474cb486e1acd475670470fe6b7be5a`. The identical ten-method fixture remains SHA256 `a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946`. Both complete 69-file package inputs, three pins, 1,028 dependency entries and 80 App pins were rechecked from full retained bodies.

Original accepted Core source and controls are at fixed commit [41064cc86ab7d4a2944378791ddf9380a7d5874a](https://github.com/davidpovarsky/anytype-swift/tree/41064cc86ab7d4a2944378791ddf9380a7d5874a/docs/validation/20261207-next-anytypecore-four-fixture-cohort/core40-baseline-r3-failure-repair-r1). Root acceptance `5d317a3fdf56dee1eb6da2c882cf0e8ec447712693507b24b3fccadb8239bace` is copied unchanged beside this document.

## Verification credit

The previously executed 36 Core controls are reused through the complete two-literal mapping and exact original called helpers. These controls used real isolated filesystem entries and retained Python process objects on GCP, with modeled Native phase labels. Their accepted result is 36 passed, 0 failed; the three original GCP children were reaped and absent. This Atomic adaptation did not rerun that suite or start new control processes. The unchanged complete control evidence and all 36 case outcomes are referenced by `reused-original36-control-evidence-r1.json`.

Only Python AST, full-byte inverses, source/input hashes and Git blob verification are credited here. No Swift, XCTest, App, performance or Native result is claimed. The initial ownership observer stopped before writes because its own Sentinel argv contained the source-path text; the full diagnostic is retained. Its successor identifies and excludes only its exact live ancestry and found no other matching process.

## Execution boundary

The two complete controller files are **source-only prototypes that must never be invoked or staged**. Their unchanged control/path literals are retained to make the single-function inverse exact. They are not a new Native attempt and do not replace any reviewed or consumed controller. Future execution requires an explicitly allocated fresh original attempt, current reviews/specification/hash bindings, live capacity/ownership admission and a separate one-use Root grant. Candidate authorization remains false and the actual qualified baseline remains absent.

Original Atomic product and Native owner: `agent-8af61d3d52e94198b2d2a0e250635bbb`, run `chat-f4487ab8e6b34c8dabbdda5d676e76ed`; conversation `conv-255b921ab603498188a57fe1ea49dfdb`. This allocation is GCP source 160 MiB/256 MiB, Mac0/Native0. No other owner, hold, lease, cache or historical failure is released.
