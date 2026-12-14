# Pinkha Rubyzip dependency migration — 14 December 2026

Product commit: 4556d78701c271f3db08151c6d66162ac2b2a3f2.
Base: ada7bb2b499a835f00655f91d6355cf7e31178f2.
Development branch: codex/chatgpt-wave15-v5-yael-rubyzip-20261214.
Owner: Yael, internal Shira V5 agent agent-815a0495058944948aa54f0b4aeba93a, conversation conv-56df3cb99b3b4f8796b9573fc70be6d5.
Existing Dependency Watch task: https://app.asana.com/0/0/1220503028668679/f. This receipt covers Pinkha only.

## Problem and resulting behavior

The original lock contained rubyzip 2.4.1. GitHub's reviewed advisory GHSA-47m2-wp7j-p9vc identifies versions before 3.4.0 as affected. Both original consumers prevented an isolated rubyzip update: Fastlane 2.234.0 and LicenseFinder 7.1.0 required rubyzip below 3. Ruby 2.7.2 was independently hardcoded in the Gemfile and shared preparation action.

The migration changes five files. .ruby-version selects Ruby 3.3.14, and the Gemfile reads that same file. The shared ruby/setup-ruby step uses its documented default selector and its documented BUNDLED WITH selection. Both existing Bundler installation steps now require a frozen lock. The Homebrew/tool checks and release workflows remain intact.

| Component | Original | Qualified candidate |
| --- | --- | --- |
| Ruby | 2.7.2 | 3.3.14 |
| Bundler | 2.2.7 | 4.0.3 |
| Fastlane | 2.234.0 | 2.243.0 |
| LicenseFinder | 7.1.0 | 7.2.3 |
| rubyzip | 2.4.1 | 3.7.1; explicit floor >= 3.4.0, < 4.0 |
| badge plugin | 1.5.0 | 1.5.0 |
| sentry plugin | 1.15.0 | 1.15.0 |
| versioning plugin | 0.6.0 | 0.6.0 |
| Xcodeproj | Git 2b87c2caaf2e142818c0d5a780bb94e4b20962e6 | Same complete Git section and revision |

The original Bundler executable generated the new lock using a targeted conservative update for Fastlane, LicenseFinder, and rubyzip, with checksums enabled. It was not edited manually. The lock preserves arm64-darwin-20, ruby, and x86_64-darwin-19; only the current Apple M4 runtime was executed. Faraday 1→2 and Excon 0→1 are required transitive changes under the updated Fastlane constraint.

Bundler selected CFPropertyList 3.0.8 instead of the old 3.0.9 because the official 3.0.9 metadata requires Ruby < 3.2. Version 3.0.8 permits Ruby 3.3. The native Info.plist and project-reading checks cover the resulting runtime. No license approval or decision file was changed; the complete installed-version and license metadata inventory is in receipt.json.

## Native validation

All timestamps are UTC. Execution used the restored Mac1 Apple M4, 32 GiB, actual Ruby 3.3.14, with a private bootstrap, Bundler path, configuration and cache under /Users/m1/builds/pinkha-yael-v5-56df3cb9-ruby. No global gem installation occurred.

| Phase | Actual interval | Result |
| --- | --- | --- |
| Private Bundler bootstrap | 18:59:19.977–18:59:21.049 | Bundler 4.0.3 installed |
| Targeted conservative resolution | 19:00:25.846–19:00:31.015 | Resolver exit 0; generated checksummed lock |
| Frozen install | 19:03:10.456–19:03:27.328 | Exit 0; 110 installed gems; lock and immutable sources unchanged |
| Final compatibility smoke05 | 19:18:00.455–19:18:01.478 | 13 named checks passed |
| Independent final closure | 19:19:43.696 | 55 known process identities/groups absent, no private Ruby job, workspace lock available, all 20 sources exact |

The 13 checks validate:

- The shared Ruby selector and Bundler lock, patched versions and unchanged plugin versions.
- Every installed runtime dependency, Ruby and RubyGems requirement.
- The original Xcodeproj Git revision.
- Exact Hebrew/binary ZIP member contents and names.
- The original Fastlane Info.plist action.
- Registration of all 23 plugin actions.
- Syntax compilation of 14 original Fastlane files without executing their lanes.
- Read-only opening of all five original Xcode project targets.
- Original local SPM package/license discovery.
- Actual LicenseFinder CLI version output and parsing of the original lane options.
- Rejection of a missing SPM workspace.
- An unchanged lock.

The final CLI subprocess returned exactly version 7.2.3 followed by one newline, exit 0 and empty stderr. The original Thor-backed CLI parsed --enabled-package-managers spm --decisions-file ... to the expected values. It did not execute the license-check lane or prepare/fetch Swift packages. The synthetic SPM fixture preserves revision fallback, recognizes its original MIT license, leaves a missing license empty, and leaves both packages unapproved.

The smoke process and its child ran under macOS sandbox rules denying all network operations and all source-tree writes. ZIP inputs are harmless local text and binary fixtures. No advisory reproduction or exploit input was used.

The 20 runtime source files listed in the receipt were verified again against the committed candidate after the environment interruption. The original Fastlane lane source, Pluginfile and project remain byte-identical to the base.

## Retained failures and limits

The first install dispatch was rejected before any native child because a wrapper incorrectly expected three spaces in BUNDLED WITH; Bundler 4 correctly emitted two. The lock already selected the correct Ruby and Bundler. The corrected wrapper reads values.

The first smoke dispatch was rejected before any native child because a controller string substitution accidentally changed the disk threshold. The original 12 GiB disk floor was restored without changing the capacity policy; the smaller smoke forecast remained 1 GiB RAM / 128 MiB new disk. Both rejected provider records are retained.

Smoke02 completed four checks and failed the new fixture's comparison of Rubyzip's raw ASCII-8BIT names to UTF-8 String objects. The corrected fixture compares exact name bytes and uses those bytes for lookup. Smoke03 completed ten checks and failed a formatting assumption about CLI help. Smoke04 passed 13 checks using the actual option parser; final smoke05 additionally requires a real version command, precise output and no stderr. Every earlier fixture, result and log is preserved; none is relabeled as a successful execution.

The pinned Xcodeproj emits eight warnings about explicitFileTypes / explicitFolders on synchronized root groups. It opens the original project successfully, but this does not qualify saving or rewriting that project. No save was attempted and the original pin was preserved.

This qualifies Ruby dependency resolution, frozen installation and the listed local compatibility checks. It does not qualify GitHub Actions execution, a complete Fastlane build/license/release lane, signing, TestFlight, application acceptance or a protected-branch release. Focused validation after development intake remains required.

## Evidence and reproduction

Full source/provider/metadata packet:

/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/pinkha-rubyzip-migration-20261214.tar.gz

- Packet: 150,923 bytes; SHA-256 9f527044e98a9eac754442963f3da208f08f5ba0847ef833e5e60b928f7aa093.
- Final native packet: 58,534 bytes; SHA-256 a606c876508ba060271887eb8b8cf6eaff1400b6dc2947d6513922c739fc8807.
- Lock SHA-256: a8b7f3b12575cd801f4e30679189eb6d00b2d396672de2fda74105c37e1431f2.
- Smoke SHA-256: 30cfaa4a019d3ae57b933589c0de62403aff1ff2ebee1c84049e14ee8baad472.

With the selected Ruby, Bundler and a private bundle path, the reusable source check is:

    BUNDLE_FROZEN=true bundle _4.0.3_ install
    BUNDLE_FROZEN=true bundle _4.0.3_ exec ruby Tools/PinkhaRubyToolingSmoke/smoke.rb

The native receipt records the actual sandboxed command and resource controller. Source review by Noam found no blocker in the selector/action/lock delta and verified the exact Xcodeproj Git section, plugin versions, retained platforms, and checksums.

## Primary references

- Advisory: https://github.com/advisories/GHSA-47m2-wp7j-p9vc
- Rubyzip: https://rubygems.org/api/v2/rubygems/rubyzip/versions/3.7.1.json
- Fastlane: https://rubygems.org/api/v2/rubygems/fastlane/versions/2.243.0.json
- LicenseFinder: https://rubygems.org/api/v2/rubygems/license_finder/versions/7.2.3.json
- Bundler: https://rubygems.org/api/v2/rubygems/bundler/versions/4.0.3.json
- CFPropertyList: https://rubygems.org/api/v2/rubygems/CFPropertyList/versions/3.0.9.json and https://rubygems.org/api/v2/rubygems/CFPropertyList/versions/3.0.8.json
- Original setup action: https://github.com/ruby/setup-ruby#supported-version-syntax and https://github.com/ruby/setup-ruby#bundler

## Validation after development intake

The normal development merge is b33b17dc53039f2f903211525c0d0f1e72bb68a5. The focused run used exact shared source 5b61f33b8f74a27fed9ae891040bfc57d51aecdd. All 20 runtime files, the original 14 Fastlane files, three plugin pins and lock were byte-identical to the qualified candidate; the existing private installed bundle was reused. No reinstall or release lane was required.

On 2026-12-14, the original sandboxed smoke ran at 20:23:17.387274–20:23:19.435244 UTC and passed 13/13 checks. The complete checks JSON is byte-identical to candidate smoke05 (SHA256 1d816fe55ef19801b61f4736b91441a61835934f45b4a2e9dba47af3babafb5e), including actual LicenseFinder CLI stdout 7.2.3, original Thor option parsing, all 110 runtime requirements, exact Hebrew/binary ZIP round-trip and unchanged Gemfile.lock. Network and source writes remained denied. The pinned Xcodeproj warnings remain recorded; no project save, lane, signing or license approval was executed.

Independent closure at 20:24:40.461159 UTC found controller28227 and process/group28234 absent, no private Ruby jobs, a free workspace lock and all 20 source files unchanged. Actual own future RAM/NEW is 0/0; the warm bundle and all source/evidence remain retained.

The first caller was rejected by the remote shell before Python because a structured argument lacked SSH quoting; the caller then used shlex.join. Two later admission checks refused entry at 14.20 GiB available versus an 18 GiB joined forecast and 14.05 GiB versus a 15 GiB forecast. All three refusals are preserved. Success followed independently confirmed peer closure and updated live forecasts; the original run controller, test assertions, resource monitoring and sandbox were unchanged. Fresh successful entry had 23.94 GiB available and pressure1.

An independent Git readback of later root db384fbbc0eaebd4cd7c7bc204f82e0575f4f7f8 confirmed that all 20 tested inputs were unchanged. The actual test source remains 5b61f33b; no new runtime claim is inferred solely from a newer HEAD.

Receipt: [postmerge-receipt.json](postmerge-receipt.json). Full closed GCP packet: /mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/ruby-postmerge-5b61-complete-20261214.tar.gz; 57393 bytes; SHA256 fa3f009f45500f86501af1332d2978dc598ded0e1b11873a4867a74b1648f5f4. Its seven verified members include the 31-member native packet, exact receipt and all transport/admission outcomes.
