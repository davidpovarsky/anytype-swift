# Pinkha Inspector consumer — verified source handoff

## Product commits

| Commit | Change |
| --- | --- |
| 6499e1922ab19151a85395fdc9a857c0d9b92540 | Original shared source service/registry, native source ownership, unified search, same-Sheet Hanlin hook, exact Notes object/block targets |
| 5cf2b64b151bd8dd7792e8cdbc160cc46515673d | Retain the exact Hanlin owner for its actual Sheet dismissal |
| 310ce128219287d8a6fe9712b6814d4201b8b76f | Notes-to-original-block test |
| c53524ecae8f8baea6b3912aa8a793d31a6ac83d | Passive original Kit panel/row catalog and reveal witnesses |
| fd98df4aa94537bedc11982dc111cbd9206ca4d3 | Weak fence capture and single failure cleanup |
| 71cf768b8ef673993adc4ec9b4d97adbdbaef2d7 | Prepare the same original registry before publishing an exact source in Heart/native Inspector |
| aec6079a598a7b9bc75e8047d797ca0848cbc078 | Reject retired source badge/association callbacks and stale async reference success/error |

The last delta changes only the original Session and its focused tests.
It preserves 1f8 exact Properties identity, the existing cold preparation fence,
native owner lifecycle and the original formatter. Parent 378735ae25 is only
the local alignment of the already-integrated 1f8 change; it need not be
cherry-picked again.

## Actual gates

| Gate | Native execution | Result |
| --- | --- | --- |
| Source context R4 | 6 Swift Testing methods / 7 cases | PASS |
| Cold preparation and shared Session R1 | 8 methods / 11 cases | PASS |
| T4 baseline before guards | 4 methods / 11 cases, 11 assertion issues | FAIL, retained |
| T4 after guards | Same 4 methods / 11 cases, unchanged tests | PASS |
| Eight initial changed files, Mac1 | Swift frontend syntax only | PASS |
| UIKit catalog geometry / mounted original Sheet | Not executed | NOT_RUN |
| Full app, signed shared corpus, native Zayit engine, physical iPad | Not accepted by these gates | NOT_RUN |

R4 covers exact and adjacent source identity, edition mismatch, retired UI,
changed native engine run, reopened Space ownership and offline provider policy.

Cold R1 covers first source registration, retired preparation, delayed exact
selection, failed preparation, document/host/search cancellation, actual Search
dismissal handoff, user-dismissed Search, Notes-to-block routing and related
cache retirement.

T4 first reproduced the reported failures against the exact root Session blob
7036414e07227a6c3b45a878ef06aabaa719bfc3. The green run changes only Session source
and passes the same tests byte-for-byte: retired badges cannot replace context,
retired malformed associations cannot publish errors, retired requests do not
dispatch, late success/error cannot survive a changed document/context/host,
and still-current requests continue to work.

The harness compiles original Core fc4, original UI/shared sources, AnyHost,
AnyEngine, AnyIntegration, PinkhaKit, full PinkhaTorahPresentation and Loc sources.
Its target named PinkhaAnyUI contains only the original source-context and
presentation-lifetime files; it is not a full native UI build. Providers are
controlled fixtures. T4 includes and typechecks the 1f8 factory and presenter
successor. These receipts do not prove native ACLs, corpus access or mounted UI.

## Immutable execution evidence

| Receipt | SHA-256 |
| --- | --- |
| source-context-r4.log | f6f1993c1467ef67ef642aa21ec61bdfbb3b81ed984687095b7066b1121b4f38 |
| source-context-r4-manifest.json | 547c1f1156485d5d18404ccf87d0f3b7d6f13935b6de450e0106760a807a28ca |
| cold-source-r1.log | f5b18af797b96b899e5c4e9d7d6b7b2ae955e97889fca3a0da2878c4c1a032bf |
| cold-source-manifest-r1.json | aa8e661bb4ba1955069b72d8bfa22229adc0fdcfdb6822c2d475b54c79bea78e |
| t4-retired-red.log | d5e27707b93f7d32c02bb13842af42b28adfca8567457b48ece4b58f645360ca |
| t4-retired-red-manifest.json | 2ffa55572fc9dbb39bbf3389ed686459bb069d200a4f184dfcc54b4ffe8ee261 |
| t4-retired-green.log | ad96c0b2da0d1f2be32596696493e74850cf34d5f631721575cbb525f0989b10 |
| t4-retired-green-manifest.json | 56c36180a425bc6736176e6d18c49814efb1422aadb75d527c25a700e0f721db |

All 15 raw logs, results, manifests and syntax receipts in this directory were
copied byte-for-byte from the owned harness; this README is the sixteenth file.
Earlier R2 timeout and R3 preflight failure are retained and never counted PASS.
Swift Testing did not emit the requested XCTest XML; raw native test output
establishes execution.

Mac2: /Users/m1/builds/pinkha-final03-inspector-20261203/focused and adjacent evidence/.
R4 job_8ad296019f7f finished 22:55:35 UTC. Cold job_ae838ff6cf80 finished 23:16:12.
T4 red job_dc83d88086b7 finished 23:26:48, exit 1.
T4 green job_b6cf11464d13 finished 23:40:00, exit 0.
Each result verifies its inputs were unchanged. Core is
fc4b0aca347e6ad9f9172231b3f06d0fba184fea. The same cache was reused sequentially;
resident TaskStream and release jobs were untouched.

## Remaining product boundaries

The passive catalog adapter requires actual original Kit panel/row views in
the same foreground window, original document/source ownership and actual UIKit
layout/attachment revisions. It observes clipping, masks, visibility and
animations. Its rectangle is not a navigation receipt: the caller supplies the
existing transaction deadline, native admission and covering-presentation checks.
No artificial row/layout witness or new panel is created.

FINAL02 received the exact three Properties pending-child reservation hunks in
continuation story 1221151701979519. That active owner's file was not overwritten.
Original Kitfc4 still lacks per-note mutation capability; Pinkha services enforce
read-only rows, while the original Notes UI needs the producer's additive guard.

The inspected original full-v40 receipt
/Users/m1/validation/otz-final01-library-20261203/RESULT.json has hash
6ab50df2016325490800ce2766f230f8ae5225b75d4e605c88afd6a632e62f76 and explicitly
sets signed_app_group=false and native_engine_open=false. It is not app proof.

Kit/Maktabah use group.com.davidpovarsky.itorah. The inspected emergency release
profile receipts under /Users/m1/builds/pinkha-testflight-nomulticast-20261203
listed group.io.anytype.app.NA6HPWARQ2 and group.com.itorah.shared instead.
Canonical signed corpus access and the exact current
OTZARIA_ORIGINAL_ZAYIT_XCFRAMEWORK path/checksum remain owner handoffs.
No profile, entitlement, corpus installation or producer SDK was modified.

## Coordination

Canonical project Anytype / Pinkha: 7853a1da0910baa288f733d9bac9188b.
Conversation conv-aa43e0f2f8004b958da58c13f4cc2b6d.
Worker agent-3e090fefe0ca4926bbd03d93fdf6703a.

One heartbeat was misrouted to the already-existing legacy namespace 77f31085.
The canonical same-run report was corrected immediately. Root-authorized
maintenance stopped only that misrouted worker report through the original
helper; the canonical session, all 64 registry entries and seven other reporters
remained unchanged. No project or shared history was deleted.

Root owns publication into the shared candidate. The existing release owner
owns TestFlight; these component gates do not close full product acceptance.
