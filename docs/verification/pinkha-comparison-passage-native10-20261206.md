# Loaded comparison passage review — original-package Native10

**Implemented and component-qualified. Original App/provider/native insertion acceptance remains open.**

Conversation: conv-255b921ab603498188a57fe1ea49dfdb  
Worker: agent-30674a23edc04dc3b3771c6d255c64dd; /root/research_workspace  
Heartbeat: chat-b7578f4c020e43849da5337f9fd906ab  
Asana IDEA09: 1219882510891343; exact-path claim: 1221198685992597  
Branch: codex/chatgpt-wave15-next-comparison-passage-20261206  
Executed product: **c6916c88cf43ea71190c7e73fc2e71ec3e90bc20**  
Prepared base: 3238f598163fbdc19b0fba7e229c74519d6fd93c, normal merge of 5ba and qualified dd5. No reset, force push or qualification replay.

## Implemented behavior

A reference-only source in the original two-pane comparison now offers Select passage → review complete original text/reference/edition/provider/license → explicitly insert into the document through the original native chain. Previously retained excerpts keep their original insertion path. Body rendering and selection do not fetch a provider, save a capture or infer retention permission.

The ephemeral request binds the exact source/space/document, accepted source snapshot, selected pane input/retry/load generation, complete source and original document payload, and segment identity. Original TorahSourceReference.hasSameEdition preserves edition/profile/generation bytes; original TorahSourceTransfer(segment:document:) preserves the original transfer fields. An unavailable edition is not synthesized from a title. Duplicate or ambiguous segment identities, changed payloads and empty text are rejected.

The Model rechecks owner and accepted scope before original save, then reads current repository sources again inside original performMutation before unchanged insertSource. The original Receipt/verifier/editor/session is the only writer and native acknowledgement authority. Neither a snapshot refresh nor dismissal means saved. Failed/uncertain attempts cannot automatically retry; retired presentations cannot dismiss a replacement on late completion. The two insertion entry points are mutually exclusive.

Independent source review caught a queued-state boundary before native. c691 now retires queued work if scope changes before operation admission, with actual no-dispatch controls. Already inserting work deliberately survives the original save's own nil/new snapshot; otherwise a valid save could lose its real acknowledgement. Actual pre/post captured native-owner checks remain in the original route.

## Actual execution

| Item | Evidence |
|---|---|
| Host | Mac1, 109bcd84-6a7a-475f-9c53-0cf427912d04; authorized strict GCP SSH |
| Controller | job_5d2c0a1f10b5 |
| Time | 2026-12-06 09:08:31.210774–09:09:35.355709 UTC |
| Toolchain | Xcode 27.0 build 27A266a; Apple Swift 6.4; arm64 macOS 27.0 |
| Original graph | Full PinkhaKit, unchanged original TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea |
| Result | **10 PASS, 0 FAIL**, exact ten started/passed names in raw log and public JSON |
| Completion | Native/controller/SSH exit 0; no timeout or replay |
| Inputs | All 270 frozen source/App inputs and 417 original Kit files unchanged and matched exact Git blobs |
| Configuration | Original Package, pins, mirrors and previous source pointers unchanged |
| Executed bundle | All 38 regular members copied and independently re-read |
| Closure | Actual waited PID59733; own group empty; lease finished 09:09:35.421823UTC; separate 09:11:44 readback verified empty group and released locks |

Exact command:

    /usr/bin/xcrun swift test --package-path /Users/m1/builds/pinkha-next-255b921a/comparison-passage/Modules/PinkhaKit --scratch-path /Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review --cache-path /Users/m1/caches/pinkha-next-255b921a-outline-filter --disable-automatic-resolution --jobs 1 --filter PinkhaSourceComparisonPassageTests

Before reuse, the owned warm cache's ca4d native10 raw receipt, immutable 18dac packet and all 38 live/sealed binary members were verified. No peer or SDK cache was used. Fresh admission retained actual nonterminal leases, announced peer resources and OS margins. Complete installed libproc counts do not imply absence of foreign native jobs. The separate closure readback also checked memory aliases in the actual two nonterminal foreign records; neither contained a declared memory value.

## Ten meaningful component controls

| Control | Actual boundary established |
|---|---|
| Original Hebrew editions | Unchanged SHA-bound Miqra/Taamei DTOs retain exact text/ref/edition/license/direction/raw provenance through original transfer constructor |
| Fresh membership | Removal, duplicate UUID, changed group/date/label/full source or edition rejects the captured request |
| Exact scope and pane | Byte-distinct Unicode space/object identity, snapshot, side, retry and generation reject stale action |
| Complete document | Text, license/version, raw provider payload and adjacent-reference changes detected |
| Edition contract | Different edition/generation/provider and missing resolved provenance rejected |
| Segment eligibility | Retained-excerpt route untouched; empty text, duplicate IDs, canonical-equivalent aliases, ID/ref mismatch and forged segment refused |
| Review and queued lifetime | Other pane cannot retarget review; selected pane/scope clears it; nil/new queued scope retires and perform closure never runs |
| Exactly once | Duplicate begin/perform refused; own-save snapshot retirement/reload does not invent or discard supplied-operation completion |
| Failure/cancel/late result | No automatic retry; retired queued work never dispatches; retired in-flight completion cannot acknowledge |
| 4,096 segments | Actual first/middle/last canonical targets and repeated Hebrew text retained byte-exact without mutating the original DTO |

These state controls exercise production transient state with controlled operation closures. They do not impersonate a native database or prove a native write. The 4,096 case proves identity/coverage; it is not a mounted UI, frame-time or provider benchmark.

Original unchanged fixtures:

- PinkhaSefariaGenesis126Miqra20261204.json — d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114
- PinkhaSefariaGenesis126Taamei20261204.json — f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f

## Immutable evidence

Packet closed and fully re-read 09:18:50.708796UTC:

    /Users/m1/builds/pinkha-next-255b921a/comparison-passage-native/comparison-passage-c6916c8-evidence.tar.gz

- **10,973,019 bytes**
- Packet SHA256: **7c41d6dfa45af9be7c3ed1bcd6bfb734707a3d99f2ad2c380784ba4632c10d4e**
- 814 regular = 813 indexed + manifest.json; 0 links
- Format: pinkha-component-custody-v1
- Manifest SHA256: **955234b57b370be0cc8b4bdf642e818414ed8e76aff65ab3826ef8bbe0e3690c**
- Raw receipt: **b4bd18d352274f3b11b30787e5ca36986766eaec093ea855a1f2376ef8b3ff74**
- Raw log: **6c1b29fe47ef7dbbb3408fd686648e1fc3f69ab4bce7408309f4e47dde78aaea**
- Runner: **9555500f390d009ab183cfd43d701e8603b21b523637f89c94ac225360d1e387**
- Binary manifest: **e4a0e042dc6d7162e3e3db6bd79aa258cf7f3da7e42406212e6e23239aef4d78**
- Executable 31,827,648B: **55b9f5213b8e7d643e4029ba249173a5b985d563dcc05865066dcf39499d2471**
- Independent closure: **37998feb9c4318869eeace73e0abf571af138af98ff696c5da68b1a141939a82**

All members were reopened from the closed archive and checked by size/SHA/mode.270 source/App and 417 dependency inputs additionally bind to original Git blobs. Original contracts/preimages, full ownership evidence, the source finding, both final reviews, raw native/closure records, all 38 executed binary members and the all-nine map are preserved.

The first assembly stopped before archive creation because an optional original SharedSourceVerifier path is a Git symlink. The generic copier applied mode 120000 as regular permissions, producing an unreadable file only inside the new owned stage. That failure, controller, exact Git metadata and failed stage remain. The successor records the original symlink binding and copies the real original source:

- Git symlink Modules/PinkhaSharedTorah/Sources/PinkhaSharedTorah/PinkhaSharedSourceVerifier.swift; mode 120000; blob e2b6e8567b7349f0addd1a578690f7c1f8abf59f; literal ../../../PinkhaKit/Sources/PinkhaSharedTorah/PinkhaSharedSourceVerifier.swift
- Regular source Modules/PinkhaKit/Sources/PinkhaSharedTorah/PinkhaSharedSourceVerifier.swift; mode 100644; blob 4a59e7394b634d06cadefad4bb70a373ceb095c3

No original link/source, package, native binary or cache changed for this repair, and no native rerun occurred. Root owns independent intake and encrypted archive; no worker PUT/GET claim is made.

## Explicit open gates and continued scope

All three changed App files passed genuine grammar checks. Root independently reviewed original permissions, current-owner fences, fresh repository read, retirement, original route and ACK-only dismissal. Engine independently reviewed Core and ten fixtures against original Kit APIs. These are source reviews.

**NOT_RUN for this new flow:** full App typecheck, mounted comparison/selection/review, live provider/edition read, native insertion/ACK/readback/Undo, iPad/iPhone, Hebrew/RTL interaction, VoiceOver, relaunch and sync. No full IDEA09 or project completion is asserted.

All nine IDEA parents / 34 children plus Workspace/Sidebar were read for admission. A new parent scan after the component run retained the same 34-child graph; original T5/SDK/editor/history naming/restore/Quick Capture producers stay protected. The worker continues a fresh ownership audit for another substantial original feature.

[Public receipt projection](pinkha-comparison-passage-native10-20261206.json) preserves all exact method names and raw hashes. [Initial source record](pinkha-comparison-passage-source-20261206.md) retains the pre-native ownership and source-only state.
