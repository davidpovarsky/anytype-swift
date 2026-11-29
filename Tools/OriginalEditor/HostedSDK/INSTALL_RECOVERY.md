# Current SDK consumer install recovery

The exact original SDK producer at source 638cdda52cf6ad8d347dc432c059a88525c91ad1,
run 46288845411, built the Debug framework and its external consumer successfully.
Both strict consumer signing and exact committed dependency resolution passed.
The actual simulator install then exceeded its 300-second budget with empty
stdout/stderr. No runtime observations were recorded and qualification stayed
FAIL. Its 757,786,701-byte/1224-file signed consumer was retained with archive
SHA-256 321ce4814f01ae6024bd5dd214e4a7d749ea78521e65c9c4308b2b66eb638f33.

The hosted adapters now give the same single install 600 seconds and retain its
elapsed time, actual app size, free space and bounded simulator service/install
diagnostics on failure. No automatic retry is added. The actual install command
must still exit successfully. The original container, nonce, English/Hebrew
resource, source closure, product inventory and qualification predicates remain
mandatory. A command receipt alone grants no runtime or SDK qualification.

Both Debug and Simulator Release use the same helper. Device Release has no
simulator install. Original controls remain byte-identical; the explicit adapter
manifest must invert every hosted control back to its original committed source.
The new focused tests verify failure propagation, finite attempts, no byte
mutation and exact inverse preservation. A new actual producer must pass all
three variants before these SDK products can be adopted by Maktabah.

Independent Mac diagnosis restored the exact 1224-file signed app inventory,
passed strict codesign, installed in 8.67 seconds on an owned iPad/iOS 27.0
simulator, and emitted actual nonce-bound English and Hebrew resource
observations with the original localized cancel text. This supports an environmental install
timeout diagnosis; it does not replace the required current hosted producer.
