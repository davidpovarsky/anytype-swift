# Original Rich12 producer intake — Host9 evidence

The original read-only producer from 74af11991e595e39188e835d03ab8c62fec77bf7
was integrated by a normal merge, 9287c39ff7c877a079b5d1f85b06dd173aff47e1,
over the accepted SDK identity/ACK fixes and PinkhaKit graph at 88b739.
This supplies the original managed rich-reader admission API, typed style comparison,
and SDK rich-read entry point. The producer keeps the original account, Space,
signed identity, lease and run checks before/after read; it does not require write
qualification, create a new provider, or replace native decoding.

The complete intake delta is:
git diff 86ca272b20caa07b9957676bc708ffbcb676aab4 9287c39ff7c877a079b5d1f85b06dd173aff47e1
It contains the original ten-file addition. The three production postimages and
four original fixtures are byte-exact to 74af. CONTRACT.md also retains the
previously accepted UTF-8 opaque identity paragraph; it is not claimed byte-exact
to the older contract.

## Actual result and limits

| Cohort | Actual executed | Outcome |
| --- | ---: | --- |
| AnyManagedRichReadTests | 8 | All passed |
| Typed original-decoder style-only drift | 1 | Passed |
| NativeRichReadAdmissionTests in this first attempt | 0 | No matching cases discovered |
| Original aggregate Rich12 acceptance | 9 of 12 | **FAILED** |

The original controller entered 2026-12-14 18:26:25 UTC and completed at
18:29:51 UTC. Host compilation and the nine exact original cases succeeded.
The later SDK command reused a Host-only SwiftPM build description in the shared
scratch, printed that no cases matched, and produced no SDK public compile witness.
The original strict parser rejected the aggregate. Exit zero from that empty SDK
command is not SDK test acceptance. The unchanged raw RESULT.json, both SDK
streams, test enumeration, source/dependency checks and all closure records are
retained here.

A separate three-case continuation uses source 9287, the original SDK fixture
and mandatory public compile witness, and a private SDK-only scratch. Its acceptance
is recorded separately. This Host9 record does not claim SDK3, twelve-case
acceptance, the later DOCX graph at ada7bb2b, Notebook-host behavior, live native
engine/storage, three-application synchronization, UI, signing, or release.

## Source and physical return

The actual graph contained 863 immutable files, 11,718,350 bytes, and the original
three pins: TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea,
swift-crypto e8d6eba1fef23ae5b359c46b03f7d94be2f41fed, swift-asn1
811e7af3a1829600a9bc34e03ff70d2e849c28c7.
All source, dependency and control bookends passed. Peak observed owned RSS was
1,128,710,144 bytes under the original 2 GiB ceiling, with jobs1.

The original component and independent close reader verified all recorded
identities/groups absent and the original workspace/lease returned. An external
caller separately observed outer/controller/reader PIDs 92087, 92097 and 94417
absent at 18:37:32 UTC. This phase's future allocation is zero. Source, cache and
products were retained; zero allocation is not a deletion or disk-reclamation claim.

## Retained artifact

/mnt/development/projects/agent-evidence/shira-v5-noam-56df3cb9/rich12/rich12-host9-preserved.tar.gz

- 41,148,695 bytes; SHA-256 b6a1a8816a79f439696415f1ef176c14852805e6c9284b78bb12d66c031e642a.
- 934 original files / 155,443,638 uncompressed bytes, including full source,
  original controllers, all raw receipts/logs and the sealed Host test binary.
- Archive manifest SHA-256 4b65033754392d62fdbcc5f2653f31f3e2322716d88e10ee28431d6287ea13de.
- Sealed Host binary tree manifest SHA-256
  4a80624593be5baa8dab0df15cb8e01d53ccb0cb3f847aeff9b534d2534192be.
- The independent GCP copy matches the Mac artifact byte-for-byte.
- The original Git control archive is retained separately, 313,651,345 bytes,
  SHA-256 f7066ff2bedf9dcd046e20e4825a3b27bf13dc4a5ee49641e7e08119c16c6c93.

The separate SDK3 continuation is now qualified in SDK3-QUALIFICATION.md.
The coherent merged-graph checks remain open for staged development intake. No broad Asana acceptance is closed
by this component evidence.
