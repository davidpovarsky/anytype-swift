# Explicit Release install-name platform adapter

## Actual failure

Original run 46414052395 at 17571c3a ended FAILURE. Debug and Release Simulator passed; device Release compiled its framework and sealed 29 dynamic framework images, then its target install-name check called the immutable Simulator-only helper. The exact error was: Actual load-command image is not uniquely an iOS Simulator binary. External consumer build had not run.

Authenticated raw asset 812874008 was streamed in full: 462,214,408 bytes, SHA256 3b4bac0082f3460a6499f1d08110253aa4ed528b30a5c0cc0eb80e801300774c. The actual target was 164,354,448 bytes, SHA256 fd8e9e2b980389e1232605bbbf3cb681eaf0db0d535a02e41654a21328436bc7. Its complete 15,072-byte header/load-command prefix has exactly one LC_BUILD_VERSION with platform 2, minimum OS 27 and SDK 27, and no legacy LC_VERSION_MIN command. The full target digest and prefix are bound to that authenticated packet; no device image was fabricated. The original packet remains retained privately.

## Source change

Source 03c7ff5379673b39049afc6583aa4561c398320b changes exactly five paths. Separate HostedRelease/release_install_names.py is an explicitly reversible copy of Tools/OriginalEditor/framework_install_names.py. The required keyword-only selector admits only iphoneos/platform 2 or iphonesimulator/platform 7 and reaches both target and external-consumer call sites, including reachable debug images. All original architecture, type, bounds, string, rpath, strong/unique load, path, file-size and hash predicates remain.

The immutable original Simulator helper remains SHA256 a5555c17dd7609558577a622e4df25424e9dea16d01e7f354600e62a21b483f9. The new Hosted adapter is SHA256 4da4f90d452e924bdc9acf847dc3fed97c777d21242383ae8bd3de1755d0a6a9. CONTROL_ADAPTATION.json declares the exact twentieth inverse and the four call-site edits. No generic legacy allowance is added. Existing pinned Amplitude device signing is outside this install-name image closure and unchanged.

The sole workflow addition runs seven structural controls before the original producer. All original workloads, deadlines, source/ABI/signature/owner/retention requirements and validation bodies remain unchanged.

## Executed evidence

* Six read-only actual Apple-image controls passed. The authenticated 175 device prefix accepts device selection and rejects Simulator selection; the unchanged original helper still rejects that device; an unknown selector rejects. The complete retained genuine f2 Simulator file returns an exactly equal original/adapted result for Simulator selection and rejects device selection. This is binary parser/identity evidence, not a current full SDK qualification.
* Seven portable structural controls passed. They cover both explicit platforms, cross-platform and missing/unknown rejection, direct/debug consumer threading, mismatched embedded and reachable images, and original strong/unique-load rejection. These fixtures are synthetic and receive no native/UI credit.
* The unchanged original verify_adapters passes all 20 declarations. The unchanged hosted_shared_torah_source.observe, including original generated and assistant history, passes against a real clean sparse c8 baseline: 66 unchanged package pins and zero generated/native-ABI changes. All four original guard byte hashes are retained.

A first inverse refusal caused by checkout CRLF and a later preparation refusal caused by refreshing already tracked historical evidence under an ignored build directory are retained. Physical files were restored only from their exact Git blobs; index objects and product diffs were proven unchanged. These preparation failures were not relabeled as successful checks. The successful sparse baseline contains 843 exact files / 21,732,052 bytes; no full resource/framework checkout was expanded.

This local control uses the same previously retained source-only entry points and does not simulate GitHub or local-Mac execution identity. Full hosted source_observation and all three native SDK qualifications remain the responsibility of the next genuine original workflow. No R1 application build, menu UI acceptance, archive, upload or TestFlight success is claimed by this packet.

## Custody

actual-platform-controls.manifest.json binds every archive member. The packet includes original terminal failure/API receipts and authenticated load prefix; actual and synthetic control logs; unchanged inverse/source observations; exact five-path diff and hashes; and earlier failed preparation receipts. It excludes the reproducible sparse checkout itself. Historical SOURCE_CHANGE.json precedes the four-line workflow hook; code-inputs-03c7.json and the Git commit bind the complete five-path change.
