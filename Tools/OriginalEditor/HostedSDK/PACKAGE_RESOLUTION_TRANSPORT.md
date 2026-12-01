# Bounded original Release package transport recovery

## Observed failure

Source 339c05660c4721bc1349ec1389c586e9593e09e9, push attempt 1
run 46556981965, device job 142355049176 failed during
STRICT_SHARED_PACKAGE_RESOLUTION. The authentic original resolver command returned
74 after 260.138263 seconds, with timeout_seconds=900, timed_out=false,
owned_group_drained=true and unexpected_children_after_parent_exit=false.

The sole final resolver error was HTTP 618 while downloading the original
AnalyticsConnector v1.3.1 binary target. This records an artifact transport
failure; its external cause and whether a repeat will succeed are unknown.
The failed run remains unqualified. Debug success alone is not SDK admission.

The unchanged Package.resolved pins analytics-connector-ios to revision
4adbfe85486e6dcdcdca5fa9362097ffe5ec712b. Its authentic upstream Package.swift
(blob eca49219c1c0e84698ba38438de8605842bed9c1) names the same original URL
and checksum e1817080261a7d156c43c5e79954a00917a2c5682bddf3a2ba9a498aa68f7c9f.

## Narrow adapter

Only HostedRelease/run_release.py delegates its existing resolver call to the
new HostedSDK/package_resolution_transport.py wrapper. DeviceRelease and the
original release_process.command implementation are unchanged. The explicit
CONTROL_ADAPTATION inverse includes this exact callsite edit.

Normal success uses the original command/name/900-second timeout. A repeat is
allowed only after the complete original command receipt and both log digests
match: exact argv/cwd, return code 74, no timeout, fully drained process group, no
unexpected descendants, and exactly the observed URL/target/HTTP 618 terminal
error with no additional resolver error. The original full source observation
must still match, and the same committed dependency pin is checked again.

There are at most two resolver invocations. The second uses the identical argv,
cwd and original process helper, including
-onlyUsePackageVersionsFromResolvedFile. Its timeout is the whole seconds
remaining from one monotonic 900-second deadline started before the first call.
An exhausted budget or late second success fails. No cache is inserted,
rewritten, purged or relabelled; no package URL, revision, checksum, platform,
compiler workload, source predicate, qualification or retention gate changes.

The first failed command and logs keep their original exact-package-resolution
names. A second invocation has separate exact-package-resolution-transport-retry-1
files. A recovery receipt binds the original evidence, remaining allowance and
actual outcome. A second failure is terminal. All original post-resolution,
compiler, API, binary ownership, consumer, EN/HE, source and private-retention
requirements still run. The new receipt grants no SDK or native acceptance.

## Validation scope

The focused controls cover the exact retained failure bytes, wrong URL/status,
checksum and mixed failures, changed command/log/source/lock identities,
unsettled children, timeout and aggregate-budget refusals, no third attempt,
normal-path preservation, and two real synthetic child processes executed by
the unchanged original POSIX process helper. Synthetic children are explicitly
not Xcode or SDK acceptance. Existing full source/adaptation guards remain the
authoritative source-bound preflight before any future genuine producer.

No failed prior run is rewritten or reused as qualification.
