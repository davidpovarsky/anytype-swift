# Actual Stage1 UI runner build for current App6d

UI source: `36d7adfc253b705d54357e30e02cc1f7bab08e04`.
App source: `6d0e25e0cb187f8b7f2cca46aa4d48d95dcf63b5`.
The UI source is a normal merge of the managed-producer controller2248 and App6d. App6d is an ancestor; productSourceDelta is empty. The Stage1 tree and current_ui.py are identical to2248.

## Observed result

The actual UI-only build-for-testing exited0 in21.914613008499146s on Mac2 using Xcode27.2. All15 copied source inputs were unchanged before/after. Original source-copy replay, generated project, physical Product inventory, Runner and xctest signatures passed. Both actual Mach-O load commands use platform7 (iOS Simulator), with minimumOS17.0/18.0 and SDK27.2.

Private workspace:
`/Users/m1/builds/pinkha-v3-ayala-ui-49d39a71-36d7adfc`.
The exact build command, producer/environment pins and retained result are in the byte-exact receipts here and in that workspace. `ui-build-row.json` is the actual builds.ui row for the current V3 intake; its external paths deliberately identify the retained physical artifacts.

`UI_BUILD_VALIDATION.json` SHA256:
`f8e58cafc3e3b5cfa700b12779a9c105f421f7560f7a93fe37052e2ca43a09c3`.

`ui-build-row.json` SHA256:
`75c33c8ad541ca7a8481a417f1b8e1acb8f5ea8102c57828f3eb9de3c6a07aed`.

## Actual managed-producer verification

The unchanged current_ui.py SHA256 is
`65cb1e28da4e413f5ec7d12347eb757384cbff449c632b2a4e182ca8e2d19e78`.
Its27 portable controls passed at2248 (original19 test method bodies preserved,8 managed-producer controls added).

The real App BFT07 process, actual kernel-captured xcodebuild argv and identity, original mac-storage source, running lease snapshot and before-Popen environment passed metadata/provenance checks. BFT07 actually exited65. The full terminal admission rejected it with `producer did not finish successfully`; no result was modified or replaced. See `FAILED_BFT07_METADATA_VALIDATION.json`.

## Resource return and acceptance scope

Private producer/command groups and compiler identities were absent in two physical observations at15:56:50 and15:56:54UTC. Future owned RAM and NEW-disk are zero; the retention marker is `.storage-keep`. Free disk at the final observation was40,703,373,312B, an observation rather than a future reservation. No simulator was created, installed, booted, shutdown or retired by this UI-only build.

App build success, original Heart preparation, fixture execution, Stage1 UI interaction, four-configuration acceptance and TestFlight remain NOT_RUN by this delivery. The old successful UI2248/e455 and all earlier failed UI/App receipts remain separate and unchanged.

## Custody

Seven actual receipts are copied byte-exact; SOURCE_TRANSFER.json records original physical paths, bytes and SHA256. This documentation commit is intentionally separate from the frozen UI source36d. No code, fixture, assertion, product source, SDK, historical receipt or App branch is changed by this evidence commit.
