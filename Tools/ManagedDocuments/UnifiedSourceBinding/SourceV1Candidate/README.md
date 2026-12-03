# Native source-v1 integration candidate 1

This packet advances the earlier source preview without relabelling its receipts.
The native freeze is bf7729c1bf10a39371f8faad84ff11604eb216f5, based on the
unchanged d5279d963e2ae43d554956981fd7e484e19bdfe4 native baseline.
The patch contains original native/HTTP source and focused tests; it does not
replace Anytype with another engine.

The authenticated capabilities route now advertises the four additive source-v1
fields listed in manifest.json. Earlier d527 Apple artifacts do not expose those
fields. A newly compiled native artifact and a real source-v1 Swift/native round
trip are still required before an application activates this source path.

## Evidence

The archive contains exact raw logs and receipts for source assets over the
original authenticated mobile HTTP path, original signed streaming proof
components, and two original peers whose offline asset union exceeds the full
history proof budget. Both peers retain fully verified identity and asset reads;
full-proof writes, importer resolution and recovery continue to refuse capacity.
No read fallback invents an acknowledgement or current projection reference.

The original Swift source-wire/route/owner/queue eight cases and the one opaque
workspace case passed on Apple. Their two exact evidence archives are included.
The stale original Host lock failure is preserved alongside the actual
manifest-resolved lock output; the passing lock change is committed separately.
The new awaited observation cancellation case and its sole affected existing
watch case passed under the sole Apple owner; their archive is not part of this
initial packet and the manifest records that distinction.

Each gate retains its own source commit and input hashes. This is not a claim
that all historical tests ran again on the final combined commit. The three
independent passing stream functions from the failed first stream fixture run
remain explicitly partial/reused; only the corrected affected function was
rerun. HTTP asset runner failures are recorded as not run, and the first executed
failure remains distinct from the successful fixture correction.

The prior preview, its native peer/HTTP proofs, its original Go wire producer and
the raw earlier failures remain in the parent directory. No unchanged passing
baseline was replayed to create this packet.

## Integration limits

The native source key must use original provider/workspace/source identifiers.
The original importer retains its durable operation journal and whole-batch ACK
authority. Assets do not imply atomic batch import or remote acknowledgement.
Overflow streaming is bounded and refuses corruption, truncation, scope, ACL or
metadata-capacity failures; it is not an unlimited-history promise.

Original renderer compilation/mount, actual source-v1 Apple native invocation,
signed three-bundle account sharing, physical device behavior, reversible
consumer migration and PRO-03 three-application acceptance are separate gates.
This packet activates no release branch or real-user migration.

## Selected native successor

This pre-production bf candidate was superseded before an Apple native build.
Use [HostDiscoveryCorrection](../HostDiscoveryCorrection/README.md), source061,
which also advertises source support on the exact global route consumed by the
public Host. All original packet and evidence hashes above remain their own inputs.
