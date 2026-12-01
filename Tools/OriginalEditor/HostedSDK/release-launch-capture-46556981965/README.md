# Release launch failure custody

This source change preserves missing diagnostics from the original Release consumer.
It does not identify or repair the cause of the launch timeout in run 46556981965.

The prior run at 339c05660c4721bc1349ec1389c586e9593e09e9 is unaccepted:
Debug passed; device dependency resolution failed on the original pinned HTTP 618
download; simulator framework, consumer build, signature, boot and installation
passed, but the original English launch timed out after 30 seconds. All four
launch/application streams were empty. The owned command group drained and the
owned simulator was deleted. Those facts do not establish a product or host cause.

The separately reviewed 9cfd26e98db076695d21f8101ab6da80ecfa8a08 transport repair
remains unchanged. Its nine focused controls are inherited evidence, not rerun here.

The new Release capture adapter is byte-identical to the original Debug capture
after reversing its one actual simulator-owner-name literal. The original helper
and original DeviceRelease remain untouched. The new request uses the authentic
Release preflight and installed app. It adds only the same stdout/stderr capture
paths; it never renames or impersonates the owned simulator.

The Release caller keeps the original 30-second launch, 20-second resource wait,
English/Hebrew order, nonce, installed-resource oracle, producer-path quarantine,
and 9600-second outer controller bound. On a real launch or oracle failure it
invokes the file-only capture CLI through the original owned command runner with
a 30-second timeout. That CLI retains bounded exact app streams and attributable
crash reports, never retries, launches an app, or grants acceptance. The original
exception is rethrown even if capture or subordinate error recording fails.
Original owned simulator cleanup remains in the outer finally.

Eight focused POSIX source controls execute the new Release request and original
capture format against explicit synthetic file/OS boundaries. They prove the
owner-name inverse, rejection of foreign owner/source/run, and primary-failure
preservation. They do not run Apple tools, an SDK, or a simulator.

## Integration checks

Actual preflight and get_app_container receipts bind the required run/source/name,
owned device, and installed path structure. The retained original built app has
the expected bundle/executable and a regular executable. The earlier simulator
was already deleted: installed inode/byte/alias checks were not reobserved and
remain mandatory live checks in the next real run.

The original final qualifier reads qualification and the two exact language
observations, not application log filenames. Original private retention recursively
includes all regular nested evidence and hashes each actual path before archiving.
A bounded source search found no reader depending on old flat application log
names. The untouched old DeviceRelease still writes its own flat paths.

Original raw private archive and index identities are retained in FAILURE_CUSTODY.
All old failures remain failures. All three roles must pass the next genuine
original push/attempt-1 workflow before private SDK admission or app release.

## Owned launch-service diagnostic addition

The initial eight controls and their exact source hashes above remain historical file-capture scope. The service-diagnostics directory retains the additional reviewed source contract and the genuine thirteen-control POSIX run (nine caller/file controls and four service-window controls). No Apple command or simulator executed in these controls.

The additional helper requests only CoreSimulator messages for the exact owned UDID and launch-service messages inside that device for the exact original consumer identity, during the actual failed launch interval. Each query uses the unchanged original owned command runner with a 30-second bound; all captures remain within the unchanged 9600-second controller. Successful launches trigger no service query. Both diagnostic layers preserve the original exception and cannot grant acceptance or establish a cause.

The authentic bootstatus log contains a trailing blank line. Its sole per-file Git attribute exception preserves those original bytes; no production source whitespace rule or original source gate is changed. The earlier failed custody attempt is retained in PREPARATION_FAILURE.json.
