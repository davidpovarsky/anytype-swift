# Causal6 on the current SDK827 source

This carrier preserves the exact source, input admission, installation and first runtime evidence for the six causal-window tests in `internal/structural`. It adds only this evidence directory to the SDK827 metadata evidence commit `29cb57e166f862a3c8761c221a6f084af1b441a8`.

## Current result

The [original final job response](runtime/final-notification.json) records job `job_897341344440` as failed with exit 1 after 0.72 seconds, with untruncated output. The first runtime attempt is **FAIL_UNQUALIFIED**. The retained [command log](runtime/command/original.log) records:

> CAUSAL6_BOUNDARY_REFUSED RuntimeError: fresh namespace has no IPv4 route

The [original command result](runtime/command/result.json) records exit 78, normal closure of process group 3790619, no signals or forced cleanup, and the exact log SHA256. The [terminal failure](runtime/terminal-failure.json) records zero observed test run/pass events, all owned groups positively absent, and no primary or terminal-candidate receipt. The child refused before its Go exec. This is no compiler, default-vet, test, package or native acceptance.

The original route-file bytes were not retained in this failed run. A [separate fresh private-namespace diagnostic](fresh-network-diagnostic/stdout.json) then observed an exact zero-byte IPv4 route file, only loopback DOWN, two zero-address unreachable IPv6 loopback sentinel rows, and no IPv6 addresses. This reproduces a representation rejected by the source predicate; it does not recover the failed run's original route bytes. The [Root qualification](root-runtime-failure-qualification.json) also records narrow upstream Linux v6.17 source corroboration without asserting equality with the Oracle vendor kernel. No corrected source is included in this carrier. Root owns any correction review, fresh admission and later execution. The failed output/build namespaces and all original evidence remain preserved.

The earlier stages have separate qualified outcomes:

| Stage | Retained outcome | Scope |
| --- | --- | --- |
| Current SDK827 staging and metadata | PASS in the sole parent | 827 staged source files and the actual metadata queries; no tests |
| Current causal input capture | PASS, 2.31 seconds | 2,141 observations: 829 fresh and 1,312 reused; no Go execution |
| Seven-control installation | PASS, 0.24 seconds | 2,356,270 source bytes, three Python parse checks and four JSON parses; no child/compiler/test |
| First causal runtime | FAIL_UNQUALIFIED | Child policy refusal before Go; no selected method acceptance |

The immutable source contracts and source peers retain the status at their freeze time. Their historical `NOT_RUN` or source-clear wording is not rewritten into a runtime result.

## Exact executable source and input lineage

The seven installed controls are retained under [controls](controls/). They are bound by the [current runtime contract](contracts/runtime-sdk827.json), [installer contract](contracts/installer.json), exact [capture contract](contracts/capture-current.json), and [capture plan](contracts/capture-plan.json).

The current physical SDK candidate is `/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate`. Its complete source and metadata evidence already exists in the sole parent. The current causal closure contains 191 package descriptions, 1,330 direct source/include files (43 SDK, 339 module and 948 GOROOT), and 13 modules. These counts were derived from the actual SDK827 descriptions; they were not inherited by assumption from the older SDK787 graph.

All 827 current staged SDK files were freshly byte-hashed by the current capture. Unchanged external files could reuse only the exact previous whole-byte pin together with current equality of all eleven metadata fields. Two GOROOT PBKDF2 files whose atime changed were fully rehashed. The successful capture recorded 7,741,799 fresh payload bytes and 77,050,084 bytes under strict reused qualification. Historical ten-field producer metadata is treated only as historical evidence; the current capture's full eleven-field records remain authoritative for current inputs.

The unchanged assembly/include membership consists of 60 assembly inputs, 67 visited source/header nodes and 66 ordered include edges. The preserved [include-order finding](preserved/include-order-finding.json) identified two assembly-order swaps in the first unexecuted current packet. The [exact correction](provenance/capture-order-correction.json) restores the entire prior ordered proof without relaxing equality. The original source, packet and contract before that correction remain under [preserved](preserved/).

The parent and child exact inverses, current data derivation/inverse, baseline input capture, reusable SDK787 controllers, and independent peers are retained in [provenance](provenance/), [preserved/reusable787](preserved/reusable787/) and [peers](peers/). The reusable SDK787 runtime itself was not executed or reclassified as current SDK827 behavior.

## Six selected methods and unchanged execution policy

The logical Go invocation keeps `test -json -x -work -count=1 -p=1 -parallel=1 -timeout=60s`, default vet, and `CGO_ENABLED=1`. The independently derived causal closure has no Cgo inputs. That fact does not qualify Cgo or the separate journal/native graph.

Only these six parents are selected, with no selected children:

- `TestNativeCausalWindowKeepsForeignParentIdentity`
- `TestNativeCausalWindowRejectsIncompleteOrForgedJoins`
- `TestNativeCausalWindowConcurrentEditorBehindForeignNode`
- `TestNativeCausalWindowPermanentDeleteBehindForeignNode`
- `TestNativeCausalWindowCannotInventActivationAncestry`
- `TestNativeCausalWindowTransactionInputClosureAndBounds`

The other fifteen declared test parents remain compile-only. The accepted reducer15, other component events, Native117, Swift23, N64 and C16 are not selected or accepted here.

The reviewed controller retains the same f9 owned-process-group implementation, finite stdout/original-log retention, full input checks, no-egress child boundary, source read-only mounts and original resource gates. The fresh tmpfs build namespace has a 768 MiB allocation cap; initial/live memory floors, group RSS cap, ROOT disk floors, the 540-second command budget, 60-second test timeout and 700-second provider timeout remain as frozen in the contract. This carrier does not lower a gate or assert that a future build will fit.

Default vet must succeed in a successful later run. The compiler/importcfg audit must stay within the admitted compilation set. Analyzer ignored-file names are recorded from metadata, but their unadmitted bytes and all possible resolver I/O are not claimed hermetically qualified.

## Retained originals and publication verification

[N_SOURCE_INVENTORY.json](N_SOURCE_INVENTORY.json) pins N's exact source/lineage members. [ROOT_PUBLICATION_MANIFEST.json](ROOT_PUBLICATION_MANIFEST.json) pins Root's original capture transports, installation, upload and dispatch records. [ROOT_FAILURE_ADDENDUM_MANIFEST.json](ROOT_FAILURE_ADDENDUM_MANIFEST.json) adds all 19 exact runtime-failure, retrieval and separate diagnostic members. Original tool responses, stdout, primary and terminal bytes are stored verbatim; nanosecond metadata is not reserialized through JavaScript numbers.

The first installer transport was rejected before anything was sent because of the provider message-size limit. That original rejection is retained. Root subsequently transferred the identical installer in four documented upload chunks and invoked that exact source; no code or resource predicate was reduced to fit the transport.

The complete carrier manifest and publication receipt record every leaf's whole Git blob, byte count and SHA256; sole-parent source/evidence commits; the complete parent-tree inverse; and the final non-force branch lease/readback. Only the new evidence prefix is added. No active SDK map, original source, test selector, historical receipt, other branch, cache or failed runtime namespace is changed by publication.
