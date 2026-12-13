# Original Host/SDK source and Linux qualification attempt

Source branch remains frozen at `74af11991e595e39188e835d03ab8c62fec77bf7` (base91ec). Notebook consumer is `6f548968718a963c6f4a28bab38e20d2d575592d`; its application pin is unchanged.

## Actual result

Original Host package dependency resolution **passed** (16.5877 s). The original `swift test` compilation **failed** (exit1, 115.1016 s) in the unchanged PinkhaKit production dependency: `Torah/Providers/SefariaSearchProvider.swift:1` imports Apple CryptoKit, unavailable on this Linux toolchain. No Host9 or SDK3 test began; the new APIs did not receive a full typecheck here. No SDK rerun was made against the same known platform blocker.

Toolchain: existing Swift6.4.3 Linux. The new methods/fixtures separately passed syntax parse only. No manifest, CryptoKit import, production source or SDK dependency was substituted to manufacture success. Apple package acceptance is still required.

The full production package manifests were used, with supported SwiftPM mirrors scoped to this private package invocation. All three original dependencies are exact: swift-crypto3.12.3/e8d6eba1fef23ae5b359c46b03f7d94be2f41fed, swift-asn1 1.7.6/811e7af3a1829600a9bc34e03ff70d2e849c28c7, TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea. All1547 dependency files were independently checked against their original Git blob/mode/bytes. All814 materialized tracked module inputs remained unchanged.

## Source and lifetime evidence

Dependency acquisition used three private shallow mirrors, 12 finite original Git commands, and completed8.82 s. The existing common Git origin was a local preserved source; source publication used the explicit intended GitHub URL and did not change shared remote configuration. An initial publication precondition rejected that local origin before any push; the successful explicit publication has readback receipts.

The Host phase used an owned systemd unit with MemoryMax1.75GiB plus outside allowance, forecast2GiB RAM/1GiB NEW, finite420 s and2GiB live disk margin. The actual retained growth was197,568,138B. All five command groups and the outer controller were absent in two independent post-return observations; the unit was inactive/dead. Owned future RAM/NEW returned to0. No source/cache/artifact was removed and no foreign process was signalled.

This is source, dependency-resolution and failed Linux build evidence. It is not a native engine/storage, UIKit, Notebook host, multi-app synchronization or release acceptance. The original Apple Host/SDK controller handed off by Lilach is the next route; its accepted12/7 and cached binaries are read-only custody, not writable scratch or proof for this successor.
