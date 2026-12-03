# Original generated-message wire retention controls

The original full `ProtobufMessages` framework and real SwiftProtobuf were reused after the native owner's Runtime3 run. The small executable ran once on the existing iOS 27.0 Simulator on Mac1 at 2026-12-03 23:04:53 UTC. Its exact source, compiler/linker command, module and framework hashes, executable hash, raw output and exit codes are preserved here.

## Result and limits

- **12 binary retention controls passed.** The current generated History.Version and ChatMessage preserve the exact bytes for the newer upstream integrationName fields (tags 7 and 19), including known-field edits, reopening a new message instance, repeated field occurrences, explicit empty values and Unicode payloads.
- **Six JSON boundary observations confirmed limitations.** A current message projected to JSON drops the unknown binary field. Default JSON decoding rejects the newer unknown named field. Enabling ignoreUnknownFields accepts that JSON while discarding the field.
- The report deliberately uses **BINARY_PASS_WITH_JSON_LIMITATIONS**. This is not native database migration, downgrade, transport, device or full product acceptance. No assertions, generated models, producer artifacts, dependency pins or migration gates were changed.
- These JSON findings concern generated-message JSON projection. The existing [AnyHeartNativePreservationArchive](https://github.com/davidpovarsky/anytype-swift/blob/6e3d3799ec119de1887baa79cf59b827e96a7a80/Modules/PinkhaAnyIntegration/Sources/PinkhaAnyIntegration/AnyHeartNativePreservationArchive.swift) retains original captured member Data, verifies member size/SHA and keeps those bytes separate from its JSON envelope header. The codec observations are not evidence of loss in that archive.

The newer field definitions come from [upstream 7f4faf14](https://github.com/anyproto/anytype-swift/commit/7f4faf14b1d14274564a182c223d408527ce028f). The tested generated types remain from the selected dfed source; no newer middleware was adopted. Original U12/U13 gates remain open.

Source owner: pinkha-final01-migration. Serialized execution owner: pinkha-final01-native. Source SHA256: 41d630d03b65fb57c9832fa8a49dd49b2862bc4fb332a3e70a081fa982ab6389.
