# Pinkha original App acceptance continuation

This consumer runs the existing Anytype XCTest target through the retained original V3 UI API. It does not build a substitute app, replace native services, grant plugin trust, change signing, or declare a release accepted.

## Immutable inputs

- Original API commit: `c34cde781f0d0d548450fb801d646d6d2bfc7c94`.
- API path at that commit: `Tools/PinkhaV3UIAcceptance/current_ui.py`.
- API bytes: 66,732; SHA-256 `b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88`.
- Consumer SHA-256: `3532c31162c3593bf2be015641c391dcd4fc605999c114ea8ffcb0609971b64a`.
- Original managed Hanlin SDK: `58a3ade7353cc083263124730e246560eeb14daa`.

The plans are source-pinned records, not a claim about whichever commit is checked out later. Each selected Swift fixture and every exact method name is verified against both its Git object and physical source before execution.

| Plan | Source | Available methods | Intended first selection |
| --- | --- | ---: | --- |
| `plans/native-plan-88b739.json` | `88b73927541ff939a1f451858ddc5cd2acc5cb53` | 210 | Original `settingsProfile8` baseline |
| `plans/native-plan-abcf24-243.json` | `abcf24b403747a389e76bd86c957f9a19c33fc75` | 243 | Original `settingsProfile8` and new `settingsInvocation3`; remaining original groups as required |

The 243 methods comprise app71, home88, settings5, creation10, footnote28, settingsProfile8, settingsInvocation3 and sidebar30. The original profile8 fixture is unchanged; its baseline result must be retained even when it fails. Invocation3 exercises the real SettingsViewModel and original invocation admission with an isolated final effect recorder. Sidebar30 is the original App fixture, separate from the accepted Core68 result.

## Required original producer and host

A successful original `build-for-testing` receipt, exact original Products inventory and generated xctestrun are required. Failed BFT08/09/10 outputs do not qualify. BFT11 is prepared at this checkpoint but has not entered; neither plan has native acceptance from this continuation yet.

The consumer requires Apple Silicon, the original Aqua domain, Xcode 27.2, the original app bundle and test target, exact managed SDK check, preserved dependencies, source and signatures, and a fresh private evidence directory. Runtime selection is read from the actual simulator inventory. The caller must additionally join current peer forecasts immediately before entry.

Arguments: `--source`, `--bft`, `--api`, `--plan`, `--root`, `--storage-plan`, one or more `--cohort`, and `--device-type`. `--producer-transport` is optional and requires its exact original producer transfer proof. Use `--help` for syntax; do not invent a successful producer receipt.

The original resource limits, fixture enumeration, command observation, independent ownership and cleanup mechanisms are retained. A successful test command alone is not a full-product, physical-device or TestFlight acceptance.

## Development provenance

Root Shira and Gilad reviewed the consumer and its original API boundaries. The current plan changed only its exact source binding after the Sidebar, lifecycle and R35 search fixes were integrated. `plans/source-binding-abcf24.json` records verification of all 13 fixture files and all 243 distinct methods; it is a source check, not a native run. The Settings product fix is `9cbc7c558a4a2b65585a67e3e62c7bf97127bd12`; invocation fixture source is `370eb8a4330598319a69e1be06995d77017156e4`.
