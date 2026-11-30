# Dedicated original-SDK runner: finite external delta

## Decision

No immediate product, SDK-input or Release-controller integration is required from this delta. The new source is an inactive OriginalEditor SDK producer-routing proposal. It is compatible with the already-reviewed Maktabah runner-descriptor contract, but it establishes neither an available registered runner nor a capacity handback. Keep the proposal and evidence with their existing owners; do not merge it as a substitute for current Anytype Application or Release readiness.

Scope: exact task 1220996313512546, its 18:51:04.693 UTC snapshot, the reported source/evidence commits, and the subsequently observed two-document branch child. The original seven-file Maktabah consumer review was not repeated. One pure consumer helper was compared to the new producer helper. No candidate module was imported or executed; no tests, host/Apple operations, job/artifact reads, registration, dispatch, ref update, cleanup or archive operation occurred.

## Primary lineage and live refs

Repository: `davidpovarsky/anytype-swift`.

| Role | Whole commit | Whole tree | Relationship |
| --- | --- | --- | --- |
| Canonical producer, still current at this read | `3684104376b2e7fdba559705afbede558f5059ed` | Existing canonical tree not re-reviewed | `refs/heads/codex/otzaria-wave1-sdk-shared-deps-20261129` |
| Reported nine-file source | `6819405fba4f184fd8f42637901b5eace34aa549` | `721c72a6d218262831f4b7f559b7684cfa65007d` | Sole child of 36841043, 18:26:13 UTC |
| Reported 19-file evidence | `6f5bf8e2fa70d3d0508bacda43d0c86cffa1e885` | `e9b72977896f9f69c155a76ceb6cb1fd23b65202` | Sole child of 6819405f, 18:47:29 UTC |
| Actual review-branch head observed | `d8cf7f513e4f38e7f4cefefc4ee2d799d678d6f8` | `e90060fc9885da76297789f7c39c1c30c7488029` | Sole child of 6f5bf8e2, 19:00:55 UTC; only bootstrap MANIFEST and PLAN added |

The actual review ref is `refs/heads/codex/original-sdk-dedicated-runner-review-20261130`. The source-only inspection timestamp was 19:13:08 UTC. The preserved Asana original is Anytype blob `9b2ab151372026818a6100e4f61ea21ee57b9ac6`; Mini's version/owner report is `7ca5a32fded18a031515e0c70f2dd5c74bded348`. The task's newest reported note was 18:49 UTC and its task modified time 18:51:04.693 UTC.

## Exact source delta

Primary comparison 36841043→6819405f contains exactly seven modified and two added files. No product source, native producer source, dependency lock, SDK package manifest, signing validator or consumer workload path is in the delta.

| Path | Primary Git blob | Bytes |
| --- | --- | ---: |
| `.github/workflows/otzaria-current-original-sdk.yml` | `f6af8e7dfe73f33bccf27643d57fd15de09bfebb` | 7,053 |
| `Tools/OriginalEditor/HostedRelease/release_contract.py` | `eacf99bd8013697d9c031338be44657a70a6c386` | 12,681 |
| `Tools/OriginalEditor/HostedRelease/run_release.py` | `edbe9076b10f0438092fb3045fba0fc00287ae69` | 35,417 |
| `Tools/OriginalEditor/HostedSDK/CONTROL_ADAPTATION.json` | `dc0c57fb94169b699f5ea0aeef6c03984aa3e584` | 104,680 |
| `Tools/OriginalEditor/HostedSDK/runner_route.py` | `899f68b80801e9b8235ce6e6aa2a9b9c89cdf37c` | 14,046 |
| `Tools/OriginalEditor/HostedSDK/test_runner_route.py` | `d077b2e337faded47e3d8526cb8801d65feb55dc` | 20,291 |
| `Tools/OriginalEditor/hosted_framework_profile.py` | `bd015b9ddb428635b68ff77808f0bd6cba145fee` | 24,257 |
| `Tools/OriginalEditor/hosted_release_job.py` | `2a70707556ba95385c6ff2d81a20934d5407fc60` | 17,897 |
| `Tools/OriginalEditor/hosted_sdk_job.py` | `d29b923e4867265fa1b7cb0a25e601f26cc98d52` | 26,369 |

The workflow changes only its two `runs-on` expressions and two ordinary route-environment entries. Its sole push branch remains `codex/otzaria-wave1-sdk-shared-deps-20261129`; the review branch does not match. Unset or empty `OTZARIA_ORIGINAL_SDK_RUNNER_ROUTE` retains the original `xcode-27` route. The only additional selected value is `scaleway-mac-sdk-20261130`; unknown values fail admission. The Debug job, Release platform matrix, dependency, steps, 240-minute limits and existing toolchain commands are retained.

The self-hosted path requires three distinct real ephemeral registrations, one each for Debug, Release iPhoneOS and Release iPhoneSimulator. Each binds its actual server runner ID, name, exact five-label set, repository ID and authenticated group observations. The canonical descriptor must be committed at `Tools/OriginalEditor/HostedSDK/dedicated-runner-route.json`; the primary directory listing confirms that file is absent from this candidate. The new source does not perform registration or populate hypothetical IDs.

The added `runner_route` travels through Debug FINAL/PACKET, Release job context, completed Debug prerequisite, Release execution, FINAL/PACKET and production input. The legacy route emits no new field and retains its previous runner predicate. The full Debug/Release source observation remains separate from differing job identities.

## Consumer compatibility

The existing Maktabah source is `e0745937815bf323ae42497c212afac5cdf555fb`, with its existing evidence head `4f72f06b1123616f90f1e8592db3d7e85885e995` retained as prior review provenance. Only `Scripts/CI/original_sdk_runner_route.py` was reread for this narrow new producer join: 8,685 bytes, Git `a0044d4e405341472a233a39fb05987bc17f48ab`, SHA256 `5506234c78d5a6932cae4e70ace69b2e9253da5abff674a9ecf19abfafef108e`.

The new producer and existing consumer have exactly matching ASTs for all five shared functions (`require`, `positive`, `labels`, `validate_runner_descriptor`, `validate_runner_identity`) and all eleven shared constants. The comparison is a static data inspection, not a rerun of the old component tests. The consumer still must independently pin the genuine descriptor; the producer's own route record cannot authorize it. No additional consumer adaptation is identified by this producer delta.

This route remains explicitly Xcode 27.0 / 27A266a, SDK 27.0, with physical developer directory `/Applications/Xcode_27.app/Contents/Developer`. It is not the current Anytype Application/OwnerRelease 27.2 route. Its three role labels and original native absolute workspace cannot be reused as an arbitrary Anytype job registration.

## New bootstrap documents and capacity boundary

The later d8cf7f51 commit adds only:

| Path under `Tools/OriginalEditor/HostedSDK/runner-route-bootstrap-20261130/` | Primary Git blob | Bytes |
| --- | --- | ---: |
| `MANIFEST.json` | `5894b0e32491d7b1ac12ff3fbaba4bb107fec9bb` | 5,113 |
| `PLAN.md` | `ef2c3c8b9d16cb0762375784e0619be1a2e05c55` | 25,616 |

The manifest is `PLAN_ONLY_NOT_EXECUTED`. Every listed action flag is false, including installation, Xcode clone, registration, listener, route-variable change, native restore, compiler, simulator, archive and cleanup. It describes future authentic package reuse, a physical Xcode 27.0 clone, three isolated configuration roots, and one role at a time on the immutable shared native workspace.

Its last owner-reported free-space value is **3,690,876,928 bytes at 18:58:08 UTC**, explicitly not reserved. Its cold-job planning allowance is **31,138,512,896 bytes after setup**, explicitly not a measured peak bound, with setup's incremental peak still unknown. This is no Release or SDK build admission and no returned capacity lease.

The plan also quotes another owner's archive accounting: 15 earlier retired batches, 335 original units, 1,491,313,204 logical source bytes. It explicitly declines a net physical gain claim. The latest quoted 34,519,040-byte container had reported transfer/readback/restore, but its open-file check failed; its later maintenance-lock attempt also failed, with zero retirement. These are owner-reported plan inputs, not independently read archive receipts in this review, and not a new handback. No archive action is delegated or performed here.

## Evidence scope and next actual prerequisite

The existing primary source-result receipt at `6f5bf8e2:Tools/OriginalEditor/HostedSDK/runner-route-review-20261130/original-source/RESULT.json` has SHA256 `ee284b564d37175d4f5f7bdd45fa3e8d0d9cdb050e7f9932fa8f626a2b6dfdde`. It records 65.062 seconds, all 20 original inverse adaptations, 66 unchanged package pins, zero generated/native-ABI changes, and no full hosted identity, SDK or native acceptance. Existing Windows/Linux 20-case results remain historical and were not repeated.

A future activation still requires a genuine measured resource/lease admission, actual supported tool bootstrap, three real registrations, the committed canonical descriptor and independent consumer pin, exact source integration, then one genuine original three-job workflow and normal downstream qualification. No one of those execution prerequisites is supplied by this new source or plan. No central merge or readiness promotion is warranted now.
