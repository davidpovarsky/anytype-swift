# GNU7: exact changed four-file / four-link witness

## Observed result

Root ran the frozen witness once. The original provider returned exit 0 in 0.09 seconds; the worker reported 0.02623763494193554 seconds. It completed all three fixed traversals, read exactly 3,691,896 file bytes through 64 bounded requests (3,691,900 bytes requested, including four EOF probes), and read the four original raw symlink targets totaling 77 bytes.

All four complete SHA256 values and all four raw target byte sequences match the retained originals. Every current full11 leaf observation and all five required ancestor observations remained exact, including atime. The worker recorded 782 counted operations, a peak of six owned descriptors, positive final descriptor closure, and no alarm-restoration errors.

The original provider does not expose explicit timeout or truncation fields. The preserved complete bounded frame, gzip EOF/CRC/ISIZE, canonical raw JSON, whole SHA256, expected rows, and exit 0 are the qualified evidence. The 53,364 KiB ru_maxrss values are the inherited provider process-lifetime high-water mark, not a fresh-worker peak.

## Exact scope

The regular files are:

- /usr/bin/aarch64-linux-gnu-ld.bfd — 1,710,520 bytes.
- /usr/lib/aarch64-linux-gnu/libbfd-2.42-system.so — 1,648,264 bytes.
- /usr/lib/aarch64-linux-gnu/libctf.so.0.0.0 — 265,360 bytes.
- /usr/lib/aarch64-linux-gnu/libsframe.so.1.0.0 — 67,752 bytes.

The four symlink targets belong to /usr/bin/aarch64-linux-gnu-ld, /usr/bin/ld, /usr/lib/aarch64-linux-gnu/libctf.so.0, and /usr/lib/aarch64-linux-gnu/libsframe.so.1.

The exact packet preserves original expectations from eec42451cc7ba71f5f0bb4f0b1b2adab51b44bc8, current leaf metadata from b12895e4f7f90b441b023ac893a824e22ff62b4f, and the five necessary current ancestors from 3b3de9c189904b1ee32820534a4a4928147dbec2. Historical atime-only changes remain explicit; no generic atime exception was applied.

No GNU command, compiler, test, child, target write, network operation, directory enumeration, xattr read, unchanged payload read, or accepted nineteen-action replay occurred in this witness. This observation is not GNU or native runtime acceptance and grants no automatic input reuse. C owns the separate explicit GNU7 refresh; any later runtime owner must enforce its unchanged resource and current-input lifetime gates.

## Preserved artifacts

- source/witness.py: exact executed source.
- source/input-packet.json: the eight fixed leaves and five necessary ancestors.
- source/whole-source-inverse.json: complete six-rule forward/reverse to the exact current66 donor and nineteen-definition map; fifteen complete donor helpers remain unchanged.
- source/contract.json: immutable source-time contract. Its pending-at-freeze wording is preserved.
- peer/root-source-peer.json: Root's independent source review, also preserved at its original source-only scope.
- actual/provider-original.json, actual/stdout-frame-original.json, and actual/decoded-original.json: exact original result bytes.
- actual/root-qualification.json: Root's separate actual qualification.
- actual/publication-receipt.json: the additive source/evidence publication manifest and verification record.

The original source contract and source peer are not relabeled after the actual result. The actual qualification supplies the later observed fact.

## Additive publication

Repository: davidpovarsky/anytype-swift
Branch: codex/chatgpt-wave15-w1-gnu7-changed44-evidence-20261129
Sole base: 7017c239819643de6ee9b8f94cdbce8b2a1a0001
Fresh prefix: Tools/AnyEngineValidation/gnu7_changed44_witness_20261129

Only this new prefix is added. Existing production source, source maps, old failed jobs, accepted original command evidence, and the newly published shared-custody carrier remain unchanged. Publication itself performs no host or test action.
