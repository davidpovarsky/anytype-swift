# Original TaskStream finite completion: native acceptance

The original fix is qualified on the complete original AsyncTools package. No new product patch is introduced by this evidence commit: all 15 package files in integrated development commit `cd7708430aa34b6cdd74cabc151a1fc30c08183e` are byte-identical to original candidate `9814137d01da38b46b20e7fe2f5425186a6a3105`.

Task: https://app.asana.com/0/0/1221207814312314/f

## Behavior established

The existing original producer now finishes its continuation when its operation returns. The one-line `defer { continuation.finish() }` retains the original Task, actor inheritance, buffering, cancellation callback and real ConvertData caller.

The identical original 13-method fixture ran once against each whole package:

| Cohort | Product source | Result | Command wall time | Swift Testing suite time |
| --- | --- | --- | --- | --- |
| Original baseline | `808c5075ab260a57844ba2c5127c7e1299ec9ffe` | 11 failed, 2 passed; 84 issues; exit 1 | 56.770 s | 22.745 s |
| Original candidate / integrated module | `9814137d01da38b46b20e7fe2f5425186a6a3105` | 13 passed, 0 failed; exit 0 | 4.513 s | 0.002 s |

The failed baseline preserves the expected missing natural completion: the original watchdog cancels stalled consumers and records failure. The two cancellation controls already passed on the baseline. The candidate passes empty completion, ordered UTF-8 values and duplicates, late buffered consumption, a held producer, cancellation propagation, last-stream release, independent streams, inherited actor context, capture release, finite/empty/error-erased ConvertData input, and 32 independent finite producers. These are correctness results, not a performance benchmark.

No assertion, watchdog, fixture lifetime, public API, caller, manifest or dependency pin was changed. The fixture remains 19,642 bytes, SHA256 `60855bf987f6ee752f496ff079aea8de5c69c2eb72b63ec30683a3b36f8b1ecb`.

## Original graph and native route

The new isolated workspace is `/Users/m1/builds/pinkha-noam-v5-taskstream-56df3cb9` on the replacement Mac1 `host_ad3ff7114858ff16`. The actual toolchain is Apple Swift 6.4 on macOS 27.2.1. The retained Mach-O records macOS minimum and SDK 27.0. Swift Testing prints its own library platform label separately; the actual binary build record is retained in `candidate.closure.json`.

The original complete package and manifest were used with this command shape:

```text
swift test --package-path <workspace>/Modules/AsyncTools
  --scratch-path <workspace>/.build --cache-path <workspace>/.swiftpm-cache
  --force-resolved-versions --skip-update
  --triple arm64-apple-macosx27.0 --jobs 1
  --filter TaskStreamCompletionTests
```

The original 685-byte Package.resolved came from the genuine earlier native output retained at `9aaccfbaa17a44e5832c1eed768d756b49d388ea`, not a newly constructed lock. Its SHA256 is `8f47affd0c0481dd482300ccb21a63430b804601556215eab1ef22d8b2d2e5ba`.

| Dependency | Original revision |
| --- | --- |
| swift-async-algorithms / 1.0.3 | `4c3ea81f81f0a25d0470188459c6d4bf20cf2f97` |
| swift-collections / 1.7.7 | `1fafba0208bc3daf47ecd707fc41d2f40c4337e7` |

Both checkouts were clean. All 1,067 tracked dependency files and all 15 package files were hashed and revalidated after the candidate. The baseline and candidate dependency manifests are identical. Original resolution exited 0 in 4.778 s. No substitute provider, package manifest, test implementation or dependency was used.

## Ownership and closure

Noam: `agent-1f52697d54344dd9aa6a7ca42e490a25`, conversation `conv-56df3cb99b3b4f8796b9573fc70be6d5`, Pinkha run `chat-2af4b624244a46efb6cc908a0ddc9b4e`. Current V5 owner authorization and Shira's allocation govern this new isolated work. Historical WORK3/4/5 controllers, bindings, leases and failures were preserved.

The existing mac-storage plan passed. SwiftPM ran under an exclusive owner lock with private source, scratch and cache because mac-storage's build command wraps xcodebuild. One build job was used. Actual resource observations are retained in each entry receipt; `kern.memorystatus_vm_pressure_level=1` was normal. Reported free percentages are not pressure percentages. Forecast was 1.5 GiB RAM / 2 GiB new disk.

Resolver PID/group 47925, baseline 49138 and candidate 52043 are absent in the final independent observation at 2026-12-14 17:23:19 UTC. No build/test command containing this workspace remained. Future native allocation returned to zero; about 214 MiB of source, cache and products remained protected. No simulator, device, signing or release action occurred.

The first artifact-custody lookup assumed the traditional SwiftPM output directory and returned an empty result before copying. The current engine's genuine bundle was then found at `.build/out/Products/Debug/AsyncToolsTests.xctest`. The failed lookup is retained; neither test cohort was repeated.

## Evidence custody and scope

Raw logs are preserved byte-for-byte, including compiler control characters and whitespace. JSON, report and controller files pass ordinary diff checks; raw logs are excluded from whitespace-only checks.

The complete source/dependency/binary/result archive is 8,957,857 bytes, SHA256 `b1f5a92be293f7808b017d930aa6c4cab91c34a3553a397782b3a42b8ae8b56e`:

- Mac: `/Users/m1/builds/pinkha-noam-v5-taskstream-56df3cb9/taskstream-native-evidence.tar.gz`
- GCP: `/mnt/development/projects/agent-evidence/shira-v5-noam-56df3cb9/taskstream/taskstream-native-evidence.tar.gz`

The archive includes the original baseline package, exact candidate package, original resolved lock, complete tracked dependency sources, both retained test bundles, raw logs, entry/result receipts and full source/dependency manifests. The Git evidence directory retains the compact reviewable records and exact commands. No encrypted Development Archive copy is claimed; the authorized archive helper encountered a persistent shared Drive quota error in this run, while the complete artifacts remain on Mac and GCP.

This qualifies original finite completion and cancellation compatibility for this exact component. It does not close the wider QL05 campaigns, QL06/07, multi-app durable ACK acceptance, native UI or a product release. The original cancellation-soak evidence is separate and was not replayed.
