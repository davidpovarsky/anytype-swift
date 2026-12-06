# Original UIImage sharing: PNG preservation — qualified component handoff

The original UIImage branch now writes native PNG with a matching .png filename instead of JPEG at compression quality0.5. Existing URL-backed PNG/JPEG copying remains byte-exact. AppGroup/key/schema/importer/ACK/UI APIs are unchanged.

The genuine original SharedContentManager package ran on its real Mac Catalyst destination with unchanged original Pulse/SwiftLog/SwiftProtobuf revisions. Original JPEG baseline10 produced3PASS/7FAIL and40assertionfailures. The same new10 image fixtures plus existing17preservation+2text+7cancellation all passed together: **36PASS,0FAIL,0SKIP** at13:50:33UTC, native/controllerexit0.

The failures concerned exact native-raster pixels (including alpha, colors, all8orientation inputs and12concurrent equal-name images) and intentional PNG filename/container assertions. Scale dimensions themselves were not shown to shrink; its original test failed the pixel equality. Original cancellation, occupied-path failure retention and existing file-backed exact bytes passed on both revisions. All old26 fixture bytes remain exact except the separately reviewed PHOTO.png expectation.

The RGBA oracle uses independent UIKit drawing, never candidate encoder output. P3 coverage proves the rendered sRGB result; it does not assert original ICC metadata bytes, HDR or16bit preservation. UIImage has no guaranteed original encoded stream, so PNG re-encoding is not described as encoded-byte retention. Mounted App/Share-extension/device/real middleware PNG acceptance remains open.

## Evidence and distinct controller identities

Raw baseline native exited65. Its original controller exited125 only after native completion because the evidence reader compared /var and /private/var strings. That receipt was never changed or called a successful controller. A separate completion verifies samefile/device/inode, actual native-created owner markers and full stable trees. The first overly strict completion reader incorrectly equated independently generated marker/root UUIDs; its failure is retained too. The actual test source independently creates both UUIDs.

Original native runner SHA9f1f6763f866a675d97584c79ec0b22af96a11964d89991c174de4bda04230b0 is distinct from completion-reader SHAe096d537f36fc630d4f2bd9fc03ca9d628e55c51211dc60529d622d837e82401. Future candidate runner SHAce4538beae794ad8cd1ff2ff0d4d14bc553f11e53a7372e1388516bdd8ee3657 fixes only the filesystem collector. No native replay occurred.

All85 source inputs,1028 dependency inputs,124 actual product members and full xcresult trees are sealed. Candidate exact36 runtime IDs are reconciled, three child/group lifetimes are closed and original managed lease is finished. Every archive member was read back and content/symlink verified. Native allocation is released.

See handoff.json for exact commits, complete packet paths/hashes and scope, and candidate36-native-reconciliation.json for actual case IDs and original input bindings.
