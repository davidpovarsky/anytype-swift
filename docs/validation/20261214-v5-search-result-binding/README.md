# R35: bind section-search results to their original request

Source acceptance base: `e0eeefa1567be11d2efaf689150f15096266aa8d`.
Product: `32a0f36e4e496014a20be05d317b66cc50250267`.
Task: [1221370173160140](https://app.asana.com/0/0/1221370173160140/f).
Conversation: `conv-56df3cb99b3b4f8796b9573fc70be6d5`; Yael agent `agent-815a0495058944948aa54f0b4aeba93a`.

## Finding and change

The original SearchState validated a request when finishing but discarded its UUID after producing results. SectionSearch validated its pending ticket, presentation and raw query; a completed result from another valid request with the same query could therefore satisfy that check and consume the pending ticket.

The two-file Core change retains the original completed request UUID as internal transient state. Original result retirement clears it. SectionSearch requires that same UUID before changing pending state, matches or selection. Rejected late callbacks return before mutation. This adds no persistent store, query index, public setter, new native authority or alternate provider.

Synthesized Equatable now distinguishes completed states belonging to different original requests, even when their displayed fields are identical. Copies of the same completed value remain equal. Query change, invalidation, reset and failure remove the completed identity. The public tests explicitly cover both sides of this behavior.

The current App already validates the original native Context and current request, then synchronously calls finish and complete on the same state. This evidence establishes the Core consumer invariant; it does not demonstrate an App race or permission bypass. App and native Context code are unchanged.

## Original-package validation

| Phase | Source | Actual UTC on 2026-12-14 | Result |
| --- | --- | --- | --- |
| Baseline six public regressions | `0b98ace8` | 22:15:15.638–22:15:21.976 | 2 PASS / 4 FAIL; 16 assertion failures |
| Candidate six regressions + 28 original controls | `32a0f36e` | 22:21:38.218–22:21:45.606 | 34 PASS / 0 FAIL |
| Independent baseline closure | `0b98ace8` | 22:16:30.124 | Two absent-PID/group observations; source/modes/pin exact |
| Independent candidate closure | `32a0f36e` | 22:22:51.516 | Two absent-PID/group observations; source/modes/pin exact |

Both executions used the complete original PinkhaKit package, private retained scratch/cache, the original controller `87b5d9c3`, one worker and the exact clean TorahInspectorKit pin `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. All 371 source inputs were checked before and after. Native Context, search provider, raw-query and block-ID checks, UTF-16 highlight validation, section filtering, original fixtures and their assertions were preserved.

The new fixture uses only public API. It covers foreign same-query results, a previous completed same-query request, foreign empty results, accepted value copies and retirement/replay, result identity and retirement equality, and rejected late callbacks. Noam and Shira independently read the fixture and product changes.

Fresh joined admission was 20.75 GiB for the baseline and 24 GiB for the candidate. Candidate available RAM was 26,002,489,344 bytes with pressure 1. No simulator, App build or signing was used. The final own Native allocation is 0/0 with no standing reservation.

## Preserved evidence

Both archives are present on Mac1 and GCP. Every archive member was verified after transfer. Each contains all 371 sources, 417 dependency files, all 121 Products entries, exact manifests, original controller, native logs/results and executed independent observer.

| Archive in the GCP evidence directory | Bytes | Members | SHA-256 |
| --- | ---: | ---: | --- |
| `search-binding-baseline0b98-20261214.tar.gz` | 31,735,035 | 920 | `8a8eff6962aa042604c28b0dbba2d3c6a60d7c8edcb1bbacfa69ef93726baf62` |
| `search-binding-candidate32a0-20261214.tar.gz` | 31,747,199 | 920 | `d3828c6b5dce6564f847583756567650af88ca98fca82a7b89fcd76929154593` |

GCP directory: `/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/search-result-binding`.
Mac source/cache: `/Users/m1/builds/pinkha-yael-v5-56df3cb9-export`.
The baseline and candidate Products are retained separately. Preparation metadata refusals and unused staged configurations remain recorded; they were not test executions, and the original controller was not changed.

## Development intake

Deliver through Shira's existing PR11 development branch with a normal merge. After merge, bind the exact 371-input graph and run the same 34 methods once using the retained Products and original skip-build path when the graph is identical. Postmerge validation is pending at this delivery.

App23, native UI/device behavior and full-product acceptance remain open. No release, signing or TestFlight action is implied by this component result. Full receipts, actual method names, toolchain, source manifests, source-review boundaries and physical closure are in `receipt.json`.
