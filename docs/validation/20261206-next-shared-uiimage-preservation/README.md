# Original SharedContent UIImage preservation

Task1221200082233367; real agent-3f0aa566e5f5467cb3a39b8f30884658 / conv-255b921ab603498188a57fe1ea49dfdb.

## Original behavior and intentional format policy

The original UIImage route in SharedFileStorage converts every image value to JPEG at0.5 quality. It has no encoded original file stream to copy. The allocated successor uses native PNG encoding and a matching.png filename to preserve alpha and avoid introducing JPEG compression. File-backed inputs continue through the unchanged exact-byte copy path.

This baseline changes no product file, original importer, ACK, AppGroup, Codable, UI consumer, dependency manifest or pin. It adds ten genuine native image fixtures. The candidate changes only saveImageToGroup and the single existing expected filename PHOTO.jpg→PHOTO.png. Every other assertion/body in the accepted26 stays byte-identical; this explicit suffix correction reflects the new format contract.

## Genuine fixtures

The tests use actual UIImage/CGImage, native ImageIO/UIImage decoding, original SharedFileStorage, owned filesystem directories and the original SafeSendable wrapper for immutable concurrent images. Expected visible pixels come from UIKit drawing the input at native pixel dimensions into explicit sRGB/RGBA8, independently of the encoder. They compare all pixels, alpha and orientation, including all eight UIImage orientations and a DisplayP3 input. Scale checks physical pixels; a separate test confirms genuine PNG type/header/Unicode filename and rereads the actual file. File-backed PNG/JPEG bytes must remain unchanged. Cancellation and occupied-path errors retain unrelated bytes; concurrent equal names retain distinct actual images/directories.

Actual output image bytes are retained as keepAlways XCTest attachments. Failed/throwing fixtures remain in their owned temporary directory for investigation; successful synchronous or structurally joined work permits only owner-marker-checked cleanup. No synthetic callback, replacement UIImage/model or provider is used.

## Ownership and contract

Fresh Asana/HB/GitHub and both Macs/GCP exact-path checks were clear. Historical missing worktrees remain unknown. The original two App consumers carry opaque file URLs through saveObjects and exact ACK; original FileService uses style.auto and consumers use returned FileDetails. That source review does not prove middleware or UI acceptance of PNG. Original upstream provenance and all scoped hashes are in source-baseline.json.

## Qualification

All new10 runtime, full App/extension/device and true RPC gates are NOT_RUN at this source freeze. The genuine original package already has a native Catalyst27.0 route with unchanged manifest and original pins; its prior26 acceptance is historical, not acceptance of this new source. Baseline10 must execute against the original JPEG product; candidate must execute the same ten fixtures plus accepted26 after the declared one-suffix correction. No numerical process-headcount admission caps, foreign cleanup or simulator are introduced.

Apple's UIImage documentation identifies pngData as the native PNG encoder and imageOrientation as the display transform. Those API descriptions do not substitute for the new actual color/alpha/orientation tests: https://developer.apple.com/documentation/uikit/uiimage/pngdata() and https://developer.apple.com/documentation/uikit/uiimage/orientation.
