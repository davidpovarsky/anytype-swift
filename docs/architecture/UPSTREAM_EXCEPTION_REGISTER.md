# Pinkha upstream exception register

## 2026-11-22 — Shared infrastructure and candidate Heart read ownership

The owner's current instruction is to finish the remaining work for both engines
on shared infrastructure and retain valid passing evidence without unnecessary
reruns. Work continues on the isolated
`codex/chatgpt-wave15-shared-20261121` branch under that instruction and the
standing implementation/publication authorization recorded below. This entry
records the implemented protected seams and their review; it grants no new
permission.

The shared integration at
`0712b0492361e422c5b0cffdf0a95374f29eb305` has an exact
[88-entry source mapping](../any-engine-port/SOURCE_REFACTOR_MAP.json) against
`586c98bcc17dee425664224e508fc0e8df277678`. Every mapped replacement and shared
source blob passed the retention gate, with zero unreviewed changes or inventory
errors. This gate establishes source provenance, not runtime or UI acceptance.

### Exact candidate-only protected seams

| Path | Before Git blob | Reviewed replacement Git blob |
| --- | --- | --- |
| `Modules/ProtobufMessages/Package.swift` | `57972496dd061849f48c79d6d147c518dfa39826` | `bb396368a445a250672e6bb4a9b14280741827bf` |
| `Modules/ProtobufMessages/Sources/Invocation.swift` | `75147606621653a013e2995570b22fd93cd29e2d` | `d71dca5c6ab8e7518c3c24128b2bc63860b59084` |

Integration commit: `1e06035b3f` (reviewed source
`7fcfbf0c2c18ef57ba493d80e1f4437577d970e2`).
The package adds only the explicit
`PINKHA_NATIVE_T2_AUTHORIZED_READ_V1=1` candidate definition. The Invocation seam
observes lifecycle boundaries before the existing native dispatch and consumes
their actual typed completions or failures. Native scheduling, cancellation,
request/response bodies, dependencies and default Swift settings are preserved.

A downstream reader alone cannot observe an independently invoked AccountStop,
AccountSelect, WorkspaceOpen, WorkspaceSelect or Space deletion before its native
transition begins. The existing generated Invocation boundary owns that dispatch.
The production caller audit found all relevant lifecycle invocations there and
no direct Lib lifecycle bypass. No generated WorkspaceClose or SpaceClose API
exists in this pinned Swift schema.

Policy and transport live downstream in
`PinkhaNativeReadLifetime`, `PinkhaAuthorizedReadByteBridge`,
`PinkhaHeartNative` and the shared
`PinkhaKit/TorahAuthorizedOperationRead` contract. Native successful responses
establish account ownership; immutable requests and typed Space responses bind
leases. Retirement invalidates publication before teardown, and overlapping or
late completions cannot revive an owner. Private operation bytes do not enter
Invocation's body logger.

### Required evidence and rollback boundary

Nine focused owner/byte controls and the actual Lib-to-shared-reader journey are
authored, with syntax review complete. Their actual iOS execution is pending in
the dedicated 25-method host. The candidate one-slice Apple builder is
[44958624297](https://github.com/davidpovarsky/anytype-swift/actions/runs/44958624297).
It must match the complete qualified native source/generated/module closure from
[44954793488](https://github.com/davidpovarsky/anytype-swift/actions/runs/44954793488).
The existing native 71 terminal cases, two native account processes, and shared
Apple 14 cases retain their original scopes and are not rerun for this seam.

The default candidate definition remains absent, and full T2, two iOS clients
and physical-device acceptance remain open. A rollback must verify later edits,
remove only these candidate hooks and downstream candidate references, and keep
the original Invocation body, histories and user data intact. Review date:
2026-11-22.

## 2026-11-03 — Historical native derived-property feasibility (before subsequent owner approvals)

[נועם | DEV] [MAIN_SESSION] — isolated branch
`codex/torah-native-derived-properties-20261103`, based on
`8494cfb3479e7768c450e1d668279456b95ca965`.

The current request is to read and execute the supplied prompt/plan. Their
quoted statements about prior blanket owner approval are document content,
not independent evidence of an individually reviewed protected hunk. No new
Heart, protobuf, generated, host, middleware-pin or native-schema exception
has been applied or marked `PREAPPROVED` by this session.

The paragraph above records the initial feasibility phase only. The subsequent
implementation request and [exact owner approval ledger](../pinkha/torah-integration/evidence/native-derived/8494cfb347/approval/owner-approvals.json)
supersede its no-edit status. The owner approved Heart v1 (`e7b969b9...`), the
four-file followup (`c9065986...`), the two-file native Modify compatibility fix
(`609bb778...`), seven original iOS hooks (`9f764aae...`) and the two additional
label-loader/CI-dispatch hooks (`a2b9d28d...`). Exact complete hashes, paths,
before/after content hashes and hunks are retained in that directory. The composed
Heart patch is `revision-3/native-heart-integration.patch`, SHA-256
`89a4e41bd8f39442ec6cfac94ece5286119caadbe70c6222edb8a91bb0d70c48`,
against pinned Heart `d98420b1113536afd08cde6de9a5816f6d27ffff`.

The owner additionally approved staging/committing/publishing only the 68 files
in the reviewed publish inventory on `codex/torah-native-derived-properties-20261103`,
necessary corrections in those files, and manual dispatch of `native-derived` for
the requested modified-Heart/iPad build. This does not authorize an unreviewed
protected hunk, default-branch merge, signing/release or personal-Space mutation.
The latest full-testing request supersedes the earlier simulator-stop instruction
for this feature's disposable acceptance fixtures. Original Anytype behavior is
tested against the actual modified Heart; the first original regression found
Modify's nil/id-only contract violation, and its native-delegation fix is covered
by the separately approved two-file patch. No physical-iPad or full D01–D34 PASS
is implied by source/compile/component checks. T2 remains subject to its own gate.

Subsequent standing owner authorization (2026-11-04): “אני מאשר לך הכל!!! תפסיק
לעצור ולשאול אותי רשות כל הזמן!!! אני מאשר לך הכל עד לביצוע המושלם כולל ייצוא
הipa! יאללה המשך”. This explicitly broadens the task's previous per-hunk and
68-file publication limits to necessary implementation, protected integration,
compatibility fixes, acceptance tests, CI and IPA export. Continue autonomously;
record exact diffs/provenance rather than asking for general permission again.
The original-worktree/65-file, unrelated-data, personal-Space and no-dev-merge
constraints remain. The one-file native option-creation guard and real-app UI
acceptance were concrete review artifacts when this standing approval arrived.

Current implementation includes the owner-authorized protected Heart and native
iOS integration. The complete Heart revision-6 diff is SHA-256
`8445b924d6c5716ac22708a9e5b4a4e71981c7743241cbab4d7a1c2141e14120`;
its one-file delta `b69944ee3dd1fc257cbf263135808df15a47e9496fb68290755c75908387cb90`
adds the real pinned engine's scalar Type representation while preserving legacy
single-element lists. The actual generated middleware acceptance then passed
Property/Type registration, canonical writes, ObjectShow, ObjectSearch, a native
Set predicate, subscription remove/add and rejection of alternative option Objects.
Exact patches and per-file hashes are in the approval/revision-6 evidence directory.
The same directory records two native UI accessibility hunks: a localized label
and stable identifier on the existing Set settings button, and an identifier on
the existing table container. These permit the actual original UI acceptance to
scope membership to the Set and operate its existing filter/Fields controls.
No new application command, alternate Properties sheet or test-only product path
was introduced. The latest standing owner authorization covers these task fixes
and publication. The historical statements above remain as chronology, not gates
that override this authorization. Physical-device and full acceptance remain open.

Revision 7 is recorded as the exact 15-file Heart diff
`7f93915d01d1d63b66f340b3ba6c0fa4b51e1710fe90e065ba47b4e7aaf4be31`
(six-file delta `2d8b164b7ab1c61c6c5b670e89b073c94063270dbc8134f49366752c51e74bfd`).
Actual native middleware testing demonstrated that an ordinary Details write
could forge a derived value in the open editor while the native index correctly
retained its canonical projection. The scoped basic/details.go validation rejects
writes/removals only to the eight Torah-derived/private keys. The single call in
smartblock/detailsinject.go and new downstream helper recompute live local Details
from the current canonical editor state using the same native projector and a
consistent read snapshot. They do not persist another payload. Exact hunks,
before/after hashes and local application receipts accompany revision 7. Native
validation covers the two additional original basic/smartblock test packages.
The isolated Swift repository test also receives its missing Services import,
identified by two real SDK build failures; the original 65-file worktree remains
unchanged. Evidence packaging excludes DerivedData/dependency trees and preserves
test result bundles in a zip, fixing the artifact uploader's colon-path rejection.

Revision 8 records the exact 25-file Heart diff
`7d6a0a53efc21b7ea7966beb396ef5f7c677ab728f9b430364095245c3126081`
(15-file delta `626046d11b87cf32aaf274247553f47a85960063d8db4264c7b90332bc4ab130`).
Both isolated Windows and Linux copies were verified against every after-hash.
Actual native export tests exposed local derived fields in PBC/JSON snapshots;
the three original snapshot converters now strip only the nine local keys and
preserve the canonical payload byte for byte. Native graph dependency collectors
exclude Torah value identities while preserving Property-definition dependencies.
The original full-text indexer receives the existing SQL projection, indexes its
human labels, and omits the manifest-bound canonical JSON from searchable text.
A same-Space SQL outbox stores only document IDs/retry tokens in the projection's
transaction, forwards them after commit to the original durable full-text queue,
and retries after failure/reopen. Its rollback/commit/injected-failure/retry test
passes against native SQLite. A sparse canonical-key index avoids full scans of
ordinary Spaces during startup. The current canonical-key cache is the ninth
private field and is covered by the same direct-mutation guard. Exact paths,
hunks and before/after hashes are in approval/revision-8; applied receipts are
in applied-v8-windows and applied-v8-linux. This records application and the
specific tests named above; full product, app UI and hardware gates remain open.

Revision 9 fixes the native-product deadlock captured by a deliberate SIGQUIT
of the hung disposable test process (production-v8/product-acceptance.log).
The original space indexer holds commonTx until the per-Space Commit returns;
synchronous outbox draining at that boundary waited for the same common DB.
The exact full patch is
`4fc0f1a1846363fbfa43148d9b5362e6f414c803098c5393e0f4da7074d4d731`,
five-file delta `fae60e5963527445a5890e87e0d2c192f798a69cf400ace16c78cfd81a94e042`.
One cancellable worker per Space now drains the durable outbox after commit,
coalesces wakeups, automatically retries failures and joins before store Close.
Two native SQLite outbox tests pass, including a blocked common-queue gate
that must never block Space Commit. All three full native product tests pass,
including incremental manifest completion with a genuinely generated canonical
Property key, actual human-label ObjectSearchWithMeta, PBC/JSON export, Set
membership/subscriptions, current editor projection and mutation rejection.
This is native middleware acceptance; the app runtime/physical gates stay open.
CI 41772954198 compiled the real app/tests with custom Heart revision 7, then
failed the actual app bootstrap readiness wait. A separate Swift reproduction
demonstrates duplicated schema creation from simultaneous callers on one base
bootstrap engine. Its downstream fix coalesces per-Space work; 25 focused Swift
bootstrap and native-schema tests pass after the reproduced failure. No additional
upstream iOS hook is needed. The real app suite now exercises eight concurrent
callers and emits schema-only diagnostics on failure in its disposable Space.

The owner-authorized diagnostics-only dispatcher seam is recorded separately in
approval/ci-diagnostics/native-diagnostics-dispatch.patch, SHA-256
`3064f4709ba5ef744a27e9a74779acbeb0f1cddadd4f626322343f26382826b8`.
It selects a downstream workflow that exports existing XCTest attachments with
the real Xcode tools; it neither reruns tests nor marks the source run successful.
CI 41809890985 passed actual app/native-API acceptance after the bootstrap fix,
then failed the first original Properties UI assertion. This narrow diagnostic
route obtains the already-recorded UI evidence without another full app build.

Revision 10 records the 29-file full Heart diff
`03f72390b6b587c4a1fa8972dd2102f910049048653bedc23b7987c2bd5f97e1`
and 11-file delta `161b44de9cc75ed1336b08225094668b26d6d5c2d20eb990b5d82ce86689f719`.
The actual unmodified pinned engine successfully imports, edits and re-exports
native PBC/JSON with byte-exact canonical payloads. The modified-engine consumer
exposed missing destination identity remapping. A narrow original processor hook
after allocation delegates to downstream transport; only known document/Space
context and manifest schema identities are remapped. Item/provider/canonical IDs,
unknown fields, block IDs and other raw bytes stay intact. The other changes
cover verified local recovery caches (both inputs and outputs), one label decode
per search fingerprint and parent-component cancellation of the full-text worker.
All exact hunks and hashes were recorded before application under the existing
standing owner authorization. Product validation of revision 10 is in progress.

CI 41809890985's exported original UI hierarchy and recording demonstrate that
Properties closes the Menu but never presents a sheet. The UIKit helper retained
only the UIHostingController's view, with no controller ownership/containment.
The exact two-file lifecycle correction is in
approval/revision-10/native-ios-menu-containment.patch, SHA-256
`4c2d82e5788cb3c285c4708c8c043fae9abb30e316b176ff72fc13e7a7485aaa`.
The editor now contains and retains the original menu controller; there is no
replacement Properties sheet. This follows Apple's UIHostingController embedding
contract. Actual app UI validation remains required; Swift parse is insufficient.

Revision 11 follows the actual revision-10 compatibility failure: the native
PB converter first assigns temporary UUIDs, then the processor allocates final
IDs. Its original oldAnytypeID field preserves the exported identity, while
Data.Key preserves the property key removed from local/derived Details. The
two-file delta composes these existing maps without changing the converter,
protocol or generated code. Full patch SHA-256
`fc7fa36bfe2d764a6ea39f651241479b52183146e428e5176708acbc9561407e`;
delta `49cf73abf86e6e0e58af2135f2f152732d50a584ab311b6371723a8834fb00c2`.
The existing explicit standing authorization covers this correction; the exact
diff was recorded before applying to both isolated engine copies. Four transport
tests (including both ID stages and fail-closed atomicity) and the presentation
unit test pass. Actual import RPC validation is running; no compatibility PASS
is inferred from these component results.

Revision 12 preserves the original ordinary-import contract. CI 41823844085
failed the unchanged Test_ImportWebSuccess because the new adapter validated an
empty destination before checking for Torah data. Local regression reproduced
that failure (1,292 other checks passed; one original helper skip). The destination
check now runs only for a fully verified imported Torah manifest. The one-file
exact delta is `b28267f04c7728f70390cb8332b34fd07c9732a172093f7459ebc0150a77c434`;
full patch `56d1daf5e6ccd37fa2220abed555196c8f75e228992681a7bbc7e3c7a578828a`.
Both isolated engines were updated under the existing standing authorization.
The new downstream regression covers ordinary empty-destination imports and
atomic rejection of a verified Torah import with no destination. Original Web,
PB and common import tests remain mandatory; no assertion or test was removed.

Exact protected boundary identities are recorded in
`docs/pinkha/torah-integration/evidence/native-derived/8494cfb347/protected-source-inventory.json`.
P1/P2 query, compatibility and native Type/Set gates must be established before
any production integration hunk. See `native-property-format-decision.md` and
the implementation report. Portable projection passes are not native feature
or independent QA approval. The original dirty worktree is protected by a
per-file baseline, and Asana remains read-only.

## 2026-11-03 — Owner-approved Torah Properties sheet hooks

- Approval: the owner's explicit `מאשר!` response on 2026-11-03 to the request to apply the exact five-file [Torah Properties host patch](TORAH_OBJECT_PROPERTIES_HOST_APPROVAL_2026-11-03.patch). This approves these source hunks only; it does not authorize staging, commits, pushes, workflow dispatch, signing, releases, Heart/protobuf changes or personal-Space mutations.
- Subsequent instruction, 2026-11-03: the owner explicitly directed use of the existing GitHub full-compilation and IPA-export runs. Publish only this cycle's implementation/evidence on the current feature branch as necessary for that requested build, then dispatch `torah-inspector-ipados27.yml` with `route=ipa-only` and `require_full_acceptance=false`, following the existing device-QA OWNER_OVERRIDE path. Preserve the previous stop on simulator work, unrelated dirty files and all signing/release/merge/data gates.
- Baseline branch: `pinkha/torah-associations-native-ux-persistence-localization-2026-10-20`; HEAD `4554f0c027f5871cf64597e7662eb7c627110f46`; freshly confirmed upstream/develop `e21834498cd6d8a85e91f69767caec793220a190`; merge base `d5650321577a209505a3277c8437b7608cff1cb9`.
- Approved artifact SHA-256: `d3b48f95133fd1d95cd9bec2779e3523da882473b80d7531bb19044b47df651a`. Exact pre-edit and upstream blob identities are retained in [the preflight](TORAH_OBJECT_PROPERTIES_HOST_PREFLIGHT_2026-11-03.json); all five current blobs matched immediately before application.
- Authorized paths, under `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/`: `EditorPageController.swift`; `Utils/EditorNavigationBarHelper/EditorNavigationBarHelper.swift`; `Views/Settings/ObjectSettingsMenu/ObjectSettingsMenuContainer.swift`; `Views/Settings/Properties/Coordinator/PropertiesListCoordinatorView.swift`; `Views/Settings/Properties/Views/ObjectFieldsView/ObjectPropertiesView.swift`.
- Necessity: the native UIKit settings host must receive the existing session, and the original Properties view alone owns its private list and native sections. The narrow forwarding/slot/filter hooks keep Torah policy, rows, localization, presentation ownership and canonical persistence outside upstream code. The existing More image receives its native localized accessibility label. Ordinary native relation routes remain in their original coordinator.
- Required regression gates: exact approved diff identity; focused canonical/projection tests; native SDK compilation; original Properties to correct shared picker, canonical link/unlink/readback, three writing Types, original properties/Tag routes, read-only and Space isolation, Inspector transitions, English/RTL and iPad sheet presentation. Native/runtime/device gates remain NOT_RUN until actually executed; a portable syntax pass is not functional acceptance.
- Post-application evidence: the actual five-file diff exactly matches the approved artifact; reverse applicability and whole-worktree whitespace checks pass. Integrated host/downstream/test syntax passes, and 18 focused canonical/projection/identity/payload tests pass. `apple-doctor --json` confirms Windows with no local Apple SDK. Native SDK/runtime and hardware acceptance remain NOT_RUN; see [the implementation report](../pinkha/torah-integration/TORAH_OBJECT_PROPERTIES_IMPLEMENTATION_2026-11-03.md).
- Rollback: reverse only this exact host patch after checking for later edits. No stored-data migration is involved; preserve historical host exceptions, unrelated dirty files and canonical bytes.
- Review date: 2026-11-03. Asana remains read-only. All work is attributed to `[נועם | Engineering] [MAIN_SESSION]`; no independent QA or subagent execution is implied.

## 2026-11-02 — Owner-authorized Stage 1 implementation cycle

- Approval: owner's attached **OWNER AUTHORIZATION — FINISH STAGE 1 IMPLEMENTATION**, received 2026-11-02, grants one scoped cycle including necessary editor hunks, focused tests, selective commit/push, same-SHA Fast CI, Full Acceptance and unsigned QA IPA. It supersedes the earlier proposal-only STOP for these features. No Heart/protobuf/generated/schema changes, personal Spaces, merge, signing or release are authorized.
- Baseline: feature branch `pinkha/torah-associations-native-ux-persistence-localization-2026-10-20` at `05883c5549261cfed022a63a969751900c96744f`; live upstream/develop `e21834498cd6d8a85e91f69767caec793220a190`, merge base `d5650321577a209505a3277c8437b7608cff1cb9`.
- Exact cumulative host hunks: [STAGE_1_IMPLEMENTATION_HOST_DIFF_2026-11-02.patch](STAGE_1_IMPLEMENTATION_HOST_DIFF_2026-11-02.patch). This artifact is updated when a measured correction requires another authorized host seam.
- `FeaturedPropertiesView.swift`: default-empty trailing content inside the original wrapping stack. `EditorFeaturedPropertiesView.swift`: optional session, same original property renderer, show Sources even with no properties. A downstream overlay cannot participate in this private wrapping stack.
- `FeaturedPropertiesBlockViewModel.swift`, `EditorPageModuleAssembly.swift`: forward the existing session to native metadata configuration; no replacement session/repository.
- `BlockViewModelBuilder.swift`: session injection plus cached presentation-only system row when there is no native metadata row. The row reuses EditorFeaturedPropertiesView and the original relation action. It has a stable document/Space identity and never creates a BlockInformation, persisted block or Property. The builder alone owns final native item composition, so a downstream component cannot insert this row without this seam.
- `TextBlockContentView.swift`: one attachment hook, forwarding to the downstream cached-context adapter only when a window exists. Necessity is measured in Fast CI 41356934419 on both iPhone LTR and iPad RTL: configuration before RTL hierarchy attachment left the focused empty caret at x=1 (view midpoint 160); configuration after attachment passed caret geometry. The original setFocus and all three native focus paths remain unchanged. No editing-delegate style callback is added.
- `TextBlockContentView+TextViewDelegate.swift`: diagnostics-only call after the original should-replace action returns true, preserving its Boolean result. It records existing typing direction for real accepted empty input only under the acceptance environment flag. Necessity: UIKit's programmatic insertText bypassed the should-change callback in both baseline fixtures, so it cannot prove real keyboard attributes. Full Acceptance now measures the actual callback; this hook never changes styles, text, selection, focus or undo. Both historical behavioral C1 patches remain unapplied.
- Focused gates: actual UIKit hosted native/missing row at 0/1/2/12/0 sources in LTR/RTL; canonical document scope/stale session; no tree writes; native row suppression/identity; original search/Inspector/layout suites. Native attachment probe separately measures initial empty caret and first accepted insertion using original focus implementation. Full Acceptance covers three document kinds, five Enter transitions and Sources interaction.
- Verification at initial integration: Windows syntax and diff checks PASS; native Xcode/runtime checks NOT_RUN until CI. Neither historical C1 callback patch is applied. Book remains during initial replacement qualification and will be removed only after native displayed-row evidence.
- First native execution: app and tests SDK build PASS; 66/68 tests passed per primary device, zero skips. FAIL: detached-row empty caret and Sources snapshot refresh. First insertion probe INVALID (0 native callbacks), not evidence for an insertion repair. Remaining language pair NOT_RUN after primary gate failure. Source snapshot assertions remain strict; revised fixture uses a real original EditorViewListCell/diffable collection and current-screen capture rather than an unattached standalone hosting content view. Pending next CI; Book/overflow retained until qualification.
- Second execution `41368012437` at `f0e6eda5ce`: SDK build PASS, native runtime INCOMPLETE / NOT_ESTABLISHED after the test step exceeded 42 minutes without count artifacts; canceled before job deadline. No claim of an attachment/refresh PASS from that run. Fixtures now require a real UIWindowScene and original EditorCollectionFlowLayout/EditorCollectionView, retain pixel and identity assertions, and have bounded test deadlines/phase logging. No additional behavioral host hunk was introduced during fixture correction.
- Third execution `41373600187` at `c4a3c1f80b112bb3e831ffef38ea9589aea81ccc`: PASS 272/272 native tests, zero failures/skips, four phone/tablet × English/Hebrew runs. Both configuration orders produce a focused initial empty caret x=320 versus midpoint 160; the explicit delegate contract accepts RTL attributes. Native/missing metadata rows render 0/1/2/12/0 with one configuration, stable item identity and unchanged tree. Real keyboard and entry activation remain separately gated by same-SHA Full Acceptance `41376356369`; no physical iPad PASS is claimed.
- Full Acceptance `41376356369`: Release build PASS; all six UI tests FAIL during fixture navigation before the intended documents opened. Local-only onboarding passed; Welcome opened, but the helper returned to Space Hub and searched for an absent Create control. The existing native preparation test is now wired to isolated disposable simulator containers and original object deeplinks, with explicit layout/title/native-metadata checks. This revision changes only downstream tests/CI/evidence; it adds no host behavior hunk. Neither C1 nor Book removal is justified by this failure. Sources is visibly present beside Page/Tag in Welcome, but activation is still unqualified.
- `63dd016859` Fast CI `41398346161`: native/UI SDK builds PASS; runtime FAIL (134/136 primary cases, no skips) from the combined Sources screenshot case's 120-second timeout; complementary pair NOT_RUN. The case's functional assertions completed successfully, so it is split without dropping coverage/deadlines. Native preparation separately FAILS because the type is not indexed; its fixture now joins the existing bootstrap owner and verifies real type-index readiness.
- Additional downstream correction, no host hunk: the c4 iPad screenshot and actual hierarchy expose left-positioned glyphs despite UIKit RTL/right policy. The previous delegate changed only usedRect. Its replacement updates completed glyph-layout cache positions with reentrancy/cached-query guards, without changing text storage or original focus. Actual-pixel, hit-test, unchanged-data and active-IME regressions are added; native validation remains pending. Both historical C1 variants remain unapplied.
- `52a56ea50f` Fast `41405742988`: both SDK builds PASS; full matrix291/292, one timed-out older IME case, zero skips. Actual glyph pixels/hit tests and all Sources transitions pass. The new composition fixture now unmarks before teardown and native caret/coherence checks are strengthened. Preparation still FAILS: deprecated `ot-note` is absent in a fresh Space. Its replacement uses a test-local native Note-layout type/template and real Space-index type details, with unchanged actual-layout/metadata assertions. No production schema, host hunk or behavioral C1 is added; next validation remains open.
- `daf3679ee8` Fast `41417111773`: preparation PASS with actual basic/Note/basic layouts and one native metadata block each; deprecated builtinNote absent. IME passes. Primary matrix FAIL144/146, no skips, because public UITextView caret/hit queries disagree with the glyph cache in an unattached nonresponder fixture. Identical assertions now require an attached native first responder and completed view layout; no production change or host hunk is introduced in this fixture correction. Real editable-input behavior remains open.
- Rollback: reverse only the cumulative host patch plus its downstream Sources presentation files and these cycle's downstream RTL changes/tests. No stored-data migration is involved. Preserve all baseline host divergences and unrelated dirty work.
- Review date: 2026-11-02. Asana read-only; physical iPad success requires separate hardware evidence.

As of 2026-10-22, no new upstream-file edits have been authorized by this policy update. Existing divergences are LEGACY_UNREVIEWED, not permissions.

Future exception: original upstream SHA, exact path/hunk, approved owner instruction/reference, why a downstream adapter fails, focused regression tests, review date and rollback. No agent self-approval.

## 2026-10-25 — TorahInspectorKit revision pin

- Upstream baseline: `upstream/develop` at `d5650321577a209505a3277c8437b7608cff1cb9`; upstream `Anytype.xcodeproj/project.pbxproj` blob `8c3872c414a5f22cd6b05d2dbb99ec64a33b13b0`.
- Exact authorized hunk: `Anytype.xcodeproj/project.pbxproj`, change only the `XCRemoteSwiftPackageReference "TorahInspectorKit"` revision from `59b6f4629da6a7edd625de0ae004d04dbbc037de` to `a2fa3a528ac2bccfa00ed206d7954083077fc847`.
- Owner approval: `Anytype_Torah_Inspector_Embedded_Search_Implementation_Prompt_2026-10-25.md`, sections 0, 3 and 6, explicitly requires the new Kit commit, both immutable revision literals, CI and two pushed feature commits.
- Necessity: Xcode resolves the app's direct `TorahInspectorUI` product from this project-level pin. A downstream adapter or the separate `Modules/PinkhaKit/Package.swift` pin cannot select that product revision.
- Focused regression gates: TorahInspectorKit package/UI suite; PinkhaKit package suite; `TorahAssociationNativeRepositoryTests`, `TorahNativeUIParityTests`, `TorahSearchLayoutTests`, and `TorahSearchLayoutScreenshotTests`; unsigned device build.
- Review date: 2026-10-25.
- Rollback: restore the one revision literal above and the matching downstream package/workflow literals to `59b6f4629da6a7edd625de0ae004d04dbbc037de`; do not revert any other upstream hunk.

## 2026-10-26 — Stage 1 Pinkha RTL hooks H1–H7 and H9

- Approval: explicit owner instruction in the 2026-10-26 Codex task approving only H1–H7 and H9 from `docs/pinkha/torah-integration/STAGE_1_CONSOLIDATED_UPSTREAM_APPROVAL_REQUEST_2026-10-26.md`, subject to the stated legacy-data safeguards. H8 and H10 were not covered by that instruction; their later, separate approval is recorded below.
- Baseline: `upstream/develop` at `d5650321577a209505a3277c8437b7608cff1cb9`; every blob below was revalidated immediately before editing.
- H1: `Modules/Services/Sources/Models/Block/BlockInformation/BlockInformationConverter.swift`, blob `f90bf2c39869ec4d0a835422af6e9f5f2f0b4f4f`; initialize the protobuf struct from `information.fields` instead of an empty dictionary.
- H2: `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockContentConfiguration.swift`, blob `4d8279bf06b9440569d15a9c0856d33b5993d147`; add the default-`nil` `pinkhaWritingContext` configuration seam.
- H3: `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockViewModel.swift`, blob `d825db1fa99d1d85385f3038df23883f51877a4a`; resolve and pass the gated Pinkha context when a text row is configured.
- H4: `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockContentView.swift`, upstream blob `ae90a1f4a91e0204c4d11d2464113a729f9f1f12`, approved current legacy-context blob `aba80ccd797160822bbeee2e102a30c9b8c7786a`; invoke the Pinkha UIKit adapter immediately after host styling.
- H5: `Anytype/Sources/PresentationLayer/Common/UIKit/TextView/Views/TextViewWithPlaceholder.swift`, blob `d53f8c26d3636e777fa76c65380fea6279fd68fa`; synchronize placeholder alignment when `textAlignment` changes.
- H6: `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockActionHandler.swift`, blob `861843b0c1962e37ccd86b2a10cf60ac05e9d001`; schedule the downstream automatic-direction coordinator from the existing text-change snapshot. The coordinator writes only for an existing automatic marker or an ID proven new by `SessionCreatedBlockIdsStorage`; marker-less legacy edits are display-only.
- H7: `Anytype/Sources/ServiceLayer/Block/BlockActionHandler/BlockActionHandler.swift`, blob `4fdcc6f3bd8346b145946bac32b0d6b8c2ef1abd`; after `setAlign` succeeds, record explicit Pinkha alignment. Metadata errors are caught downstream and never roll back or fail the already-persisted alignment.
- H9: `Anytype/Sources/PresentationLayer/Common/SwiftUI/Navigation/PageNavigationBackButton.swift`, blob `0659188a73f335c9419d9bc10db03d7d0c53dd32`; apply one semantic RTL image flip and replace the hard-coded accessibility label with `Loc.back`.
- Necessity: the host owns text configuration, UIKit styling, text-change/alignment actions and the visible Back button. Pinkha policy, gating, metadata encoding and persistence orchestration remain in `Modules/PinkhaKit` and `Anytype/Sources/Pinkha/RTL`.
- Focused regression gates: fields round-trip including unknown fields; new/session-created versus ambiguous legacy; explicit left/center/right reopen; metadata-failure ordering; attributed/typing paragraph style; placeholder/caret/IME/selection/undo/focus; normal Anytype no-op; LTR/RTL Back icon and localized accessibility.
- Review date: 2026-10-26.
- Rollback: revert only H1–H7 and H9 and remove their downstream Pinkha RTL adapters/markers. No migration or bulk user-data rewrite exists; do not touch legacy upstream divergences.

## 2026-10-26 — Stage 1 Pinkha RTL hooks H8 and H10

- Approval: explicit owner instruction in the 2026-10-26 Codex task approving exactly the corrected H8 and H10 unified diffs in `docs/pinkha/torah-integration/STAGE_1_CONSOLIDATED_UPSTREAM_APPROVAL_REQUEST_2026-10-26.md`. No neighboring or additional upstream hunk is authorized.
- Baseline: `upstream/develop` at `d5650321577a209505a3277c8437b7608cff1cb9`; all three pre-edit blobs were revalidated immediately before editing.
- Pre-commit refresh: `upstream/develop` advanced to `b781a7734ecd70813cf19b10a5262ed193bb1e2b`; every H1–H10 target path retained the exact approved upstream blob, so no approval context changed and no rebase/merge was performed.
- H8: `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockContentView.swift`, approved current H4-context blob `55c30c6a1805fbb75d846618f4b6037e512a1795`; invoke `PinkhaTextBlockLeadingMarkerAdapter` immediately after host leading-view recreation. Resulting H4+H8 worktree blob: `b196243f7a7aa8b7bcb9dae5e732158bf378e672`.
- H8 exclusion: `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/Views/TextBlockIconVIew.swift` remains byte-identical at upstream/current blob `12334d6de523490f494dc030e5153807a34128fe`.
- H10a: `Anytype/Sources/PresentationLayer/Common/SwiftUI/NavigationView/FullScreenSwipeNavigationController.swift`, blob `0ee63a6623cab25b318ac97c9313eb19855cb1eb`; normalize progress through the bridge and reject only the custom full-screen recognizer under the exact Pinkha-RTL gate. Resulting blob: `95272eaf390fb5ccfd89ad6a6a0591d6d5e27b16`.
- H10b: `Anytype/Sources/PresentationLayer/Common/SwiftUI/NavigationView/AnytypeNavigationView.swift`, blob `a7755dbf09680be2116b7523f82cc733c4ee42cc`; pass the effective SwiftUI layout direction and current navigation item to the bridge. Resulting blob: `aae70d912429b2f55d47758cb3b40d1c35ac78c2`.
- Necessity: H8 must run after row reuse recreates the private numbered marker. H10 must run where the host owns the competing full-screen recognizer and where SwiftUI exposes the active app-language layout direction. Pinkha gating, public right-edge configuration, restoration and list-marker policy remain downstream in `Anytype/Sources/Pinkha/RTL`.
- Focused regression gates: 1/9/10/19/20/99/100 markers, narrow nested row geometry, RTL/LTR and cell reuse; public right-edge recognizer identity/delegate preservation; custom-recognizer exclusion only for Pinkha RTL; runtime direction/document/root/Inspector controls; iPhone/iPad simulator matrix in Hebrew and English; ordinary Anytype and Pinkha-LTR controls.
- Review date: 2026-10-26.
- Rollback: remove only the five-line H8 call, the H10 progress wrapper/begin guard/update call, and the corresponding downstream adapters. The original Anytype full-screen behavior and marker rendering then return without stored-data migration.

### 2026-11-02 native input correction after a08ffdf8af

Fast 41422129280 confirms the glyph cache and UITextView input geometry disagree even attached and focused (144/146 primary, zero skips; preparation1/1 PASS). The downstream layout delegate is removed in favor of the existing native textAlignment styling property. This changes only presentation paragraph alignment, not the serialized text/marks, saved alignment or fields. No additional upstream-owned seam is necessary. The seven cumulative approved host hunks are unchanged. The regression contract now explicitly checks the actual native serialized data and preserves every other formatting attribute, character edits, callbacks, selection, Undo and IME; actual pixels/caret/hit checks remain mandatory. Validation of this correction remains pending; both historical C1 behavior patches and Book removal remain unapplied.
### 2026-11-02 measured native geometry at5b471dba91 and fixture consolidation

Fast41453663451: primary145/146 FAIL,0skips; preparation1/1 PASS; both SDK builds PASS. Actual UITextView caret/closestPosition/glyph pixels now agree in all four alignment/direction combinations on both primary devices; native serialization/selection/Undo/IME assertions PASS. The remaining failure is the first iPad Sources screenshot deadline (130.316s), with prior scene-less screenshot-window appearance transitions unbalanced in the log. The fixture now requires real scene attachment/completed appearance, cleans up child/root controllers and restores the original key window. The120-second deadline and all pixel/count/identity/tree assertions remain. UI fixtures use the original empty-area/trailing-row path, alternating scripts and actual empty-row diagnostics. The UI SDK step is reordered after native gates, still mandatory for green. These are downstream tests/diagnostics/CI changes only; no additional host exception, focus change, C1 or Book removal. Native validation of this consolidation is pending.
### Owner-directed IPA QA and native caret recording (2026-11-02)

- New owner instruction: stop simulator testing and produce an IPA for manual iPad QA. Use existing unsigned IPA-only OWNER_OVERRIDE; do not merge, sign, release or claim acceptance. Skip automatic push CI for this diagnostic candidate, retaining all tests and their previous failures.
- Additional scoped host exception: `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockActionHandler.swift`, only `textViewDidChangeCaretPosition`. Selection notifications now call the existing `EditorCursorManager.didChangeCursorPosition(at:position:)` API instead of assigning a pending `blockFocus` command. Invalid NSNotFound selection remains ignored. Original setFocus, focus publishers, Enter handoff and cursor manager implementation are untouched.
- Necessity: Full41473921575 captured correct initial accepted RTL attributes but reordered rapid typing and Enter splitting before the end. The old observation path fed selection offsets into native pending-focus consumption by TextBlockViewModel reconfiguration, replaying stale positions. No downstream styling callback can correct that distinction. This is a cursor-recording correction, not automatic alignment or a C1 callback.
- Regression coverage added: pending Enter focus survives a caret observation and last selection remains explicitly restorable; real original editor assembly/controller/middleware rapid input and five Return transitions in a separate disposable fixture object. Runtime execution of these new checks is NOT_RUN because the owner stopped simulator work. Device SDK build is required by the IPA workflow; physical testing remains the owner gate.
- Exact cumulative eight-host-file diff is refreshed in STAGE_1_IMPLEMENTATION_HOST_DIFF_2026-11-02.patch. Rollback this latest correction by reversing only its method hunk; no data migration or stored alignment/text change is involved. Book remains while Page/Note Sources interaction is unqualified.

## 2026-11-06 — Final Native Torah Properties Repair Pass

- **Worktree:** `C:\Users\DAVID\Code\anytype-swift-native-derived-20261103`
- **Branch:** `codex/torah-native-derived-properties-20261103`
- **Authority:** Explicit standing owner authorization dated 2026-11-04 for necessary project implementation, protected integration, compatibility, CI and IPA export.
- **Defects Addressed:**
  1. *Defect A (Swift access modifier):* Changed `canAddProperty`, `canAddPropertyAsync`, `shouldDisplayInPicker` in `PinkhaTorahPropertyPolicy` and `searchNativeProperties` in `PinkhaTorahNativePropertyCatalog` from `public` to `internal`, eliminating invalid exposure of internal `PropertiesModuleTarget`.
  2. *Defect B (Canonical storage manifest unready leak):* Implemented tri-state canonical identity resolution (`.known`, `.loading`, `.unavailable`) in `PinkhaTorahPropertyPolicy` with per-Space deduplication, fail-closed pending gate, and observer notifications. Gated `PropertyValueCoordinatorViewModel` to render a loading placeholder during manifest resolution rather than leaking generic text editing.
  3. *Defect C (Display-name restrictions):* Removed blanket Hebrew string/display-name reservations from generic Anytype creation flows (`PropertyCreationViewModel`, `PropertyInfoViewModel`), allowing users to create custom fields with the same Hebrew display name while strictly protecting verified engine keys/IDs.
  4. *Defect D (Mutation bypasses):* Unified canonical filtering across `TypePropertiesViewModel` (sidebar, featured, hidden, conflict relations, and `onAddConflictRelation`), `PropertyInfoViewModel` (add, edit format/restrictions, delete), `ObjectPropertiesViewModel` (removeRelation, addRelationToType), and `SetDocument`.
  5. *Defect E (Native catalog cache & Set eligibility):* Added per-Space cache invalidation and query retry to `PinkhaTorahNativePropertyCatalog`. Resolved Set source type IDs in `PinkhaTorahPropertyPolicy` for untyped `.dataview` targets, allowing native descriptors only when Set sources are verifiably within approved writing types.
  6. *Defect F (Header touch targets & separators):* Enhanced accessible touch targets and identifiers on header chips without inflating visual line height in `PinkhaDocumentSourcesFeaturedContent`.
- **Changed Files Classification:**
  - *Downstream (Pinkha):* `PinkhaTorahPropertyPolicy.swift`, `PinkhaTorahNativePropertyCatalog.swift`, `PinkhaDocumentSourcesFeaturedContent.swift`, `PinkhaTorahPropertiesModel.swift`, `PinkhaRuntime+App.swift`, `Modules/PinkhaKit/Sources/PinkhaKit/Torah/TorahDocumentPropertyProjection.swift`.
  - *Shared Integration / Tests:* `AnyTypeTests/Pinkha/TorahNativeUIParityTests.swift`, `AnyTypeTests/Pinkha/TorahAssociationNativeRepositoryTests.swift`, `Modules/PinkhaKit/Tests/PinkhaKitTests/Torah/TorahDocumentPropertyProjectionTests.swift`.
  - *Upstream-Owned Connection Hooks:* `PropertyCreationViewModel.swift`, `PropertyInfoViewModel.swift`, `TypePropertiesViewModel.swift`, `ObjectPropertiesViewModel.swift`, `ObjectPropertiesLibraryViewModel.swift`, `SetDocument.swift`, `PropertyValueCoordinatorViewModel.swift`, `PropertiesListCoordinatorViewModel.swift`, `EditorFeaturedPropertiesView.swift`, `SinglePropertyBuilder.swift`, `BaseDocument+Extensions.swift`.
- **Rollback:** Reversible by checking out previous commit `25d0d3d56ffb90da1594a7ba76f734d2b87acb58`. No database migration or stored user data rewrite occurred.

## 2026-11-08 — Five-Defect Native Torah Integration Fix (Defects A–E)

- **Worktree:** `C:\Users\DAVID\Code\anytype-swift-native-derived-20261103`
- **Branch:** `codex/torah-native-derived-properties-20261103`
- **Authority:** Standing owner authorization dated 2026-11-04 for necessary project implementation, protected integration, compatibility, CI and IPA export.
- **Defects Addressed:**
  1. *Defect E (Reactive Header Gating on Type Changes):* Reactive `@Published isEligible: Bool` state observing `document.detailsPublisher` and canonical notifications in `PinkhaDocumentMetadataRowModel`, `FeaturedPropertiesBlockViewModel`, and `EditorFeaturedPropertiesView`. Preserves all stored canonical sources when Type changes to Note/Page (chips disappear live without deleting canonical data) and restores chips live when switched back to Torah writing Types. Suppresses native relation property only when custom sources header is actively presenting it.
  2. *Defect B (Redundant `+ מקורות` Beside Existing Chips):* In `PinkhaDocumentSourcesFeaturedContent`, shows `+ מקורות` label only when source count is 0 and document is editable; hides label completely when 1+ chips exist (retaining trailing `+N` overflow menu). Added context menu to existing source chips offering "הוסף מקור" / "Add source" via `session.presentSearch(scope: .document)`.
  3. *Defect A (Native Torah Properties in Property Picker / Type Editor):* In `PinkhaTorahPropertyPolicy`, ensured asynchronous fallback via `await doc.open()` when document details are not yet populated in memory, both for direct document target and dataview Set target, and ensured full manifest resolution via bootstrap. In `PinkhaTorahNativePropertyCatalog`, added automated schema bootstrap fallback if native schema properties count < 3 during search before returning.
  4. *Defect C (Writing Types Icon and Description Defaults):* In `PinkhaServiceAdapters`, sets distinct default icons (`.bulb`, `.documentText`, `.library`) and colors (`.yellow`, `.blue`, `.purple`), configures `recommendedLayout = .basic` via `objectUpdateBundledDetails` on creation, and enables featured description by default via `propertiesService.toggleDescription` on the default template. In `PinkhaSpaceBootstrapService`, added idempotent `repairWritingTypesDefaultsIfNeeded(manifest:)` during Space bootstrap to retroactively update existing Spaces without touching user customizations.
  5. *Defect D (Remove Redundant Book Icon from Toolbar & Overflow):* Cleaned up legacy redundant Book navigation button from `EditorNavigationBarHelper` and `EditorPageController`. Reduced editing controls stack width to 96pt (2 controls: syncStatus + settings), maintaining RTL physical order `[settings, sync]`. Updated tests in `TorahNativeUIParityTests`.
- **Changed Files Classification:**
  - *Downstream (Pinkha):*
    - `Anytype/Sources/Pinkha/Bootstrap/PinkhaServiceAdapters.swift` (Defect C)
    - `Anytype/Sources/Pinkha/Bootstrap/PinkhaSpaceBootstrapService.swift` (Defect C)
    - `Anytype/Sources/Pinkha/Torah/Properties/PinkhaTorahNativePropertyCatalog.swift` (Defect A)
    - `Anytype/Sources/Pinkha/Torah/Properties/PinkhaTorahPropertyPolicy.swift` (Defect A)
    - `Anytype/Sources/Pinkha/Torah/UI/PinkhaDocumentMetadataRowModel.swift` (Defect E)
    - `Anytype/Sources/Pinkha/Torah/UI/PinkhaDocumentSourcesFeaturedContent.swift` (Defect B)
  - *Downstream Tests:*
    - `AnyTypeTests/Pinkha/TorahNativeUIParityTests.swift` (Defects B, D, E)
  - *Upstream-Owned Connection Hooks:*
    - `Anytype/Sources/PresentationLayer/Common/SwiftUI/Relations/FeaturedRelationsView/EditorFeaturedPropertiesView.swift` (Defect E)
    - `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/FeaturedRelations/FeaturedPropertiesBlockViewModel.swift` (Defect E)
    - `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/EditorPageController.swift` (Defect D)
    - `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Utils/EditorNavigationBarHelper/EditorNavigationBarHelper.swift` (Defect D)
- **Rollback:** Reversible by checking out commit `ba52b872effac74c5dea6b24a35dcc9300867146`. No database migration or stored user data rewrite occurred.

## 2026-11-09 — Remaining Property Discovery, Internal Order Protection, and Source-Chip Add Control Fixes (Defects A–C)

- **Worktree:** `C:\Users\DAVID\Code\anytype-swift-native-derived-20261103`
- **Branch:** `codex/torah-native-derived-properties-20261103`
- **Authority:** Standing owner authorization dated 2026-11-04 and explicit 2026-11-09 implementation instruction on `codex/torah-native-derived-properties-20261103`.
- **Defects Addressed:**
  1. *Defect A (Internal `סדר` relation exposed in native Properties UI):* Added `PinkhaInternalPropertyIdentities` and `InternalIdentityStatus` in `PinkhaTorahPropertyPolicy.swift` and `isOrderProperty`/`isInternalProperty` in `TorahDocumentPropertyProjection.swift` covering both canonical storage (`documentAssociationsPropertyId`/`documentAssociationsPropertyKey`) and internal hierarchy order storage (`orderPropertyId`/`orderPropertyKey`), while preserving canonical-only write routing (`isCanonicalStorage`) and user-visible hierarchy fields (`הורה` / `parentPropertyId`). Applied `isInternalProperty` across `SinglePropertyBuilder`, `BaseDocument`, `BaseDocument+Extensions`, `PinkhaTorahPropertiesModel`, `EditorFeaturedPropertiesView`, `TypePropertiesViewModel`, `ObjectPropertiesViewModel`, `PropertiesListCoordinatorViewModel`, `ObjectPropertiesLibraryViewModel`, `SetDocument`, `SetContentViewDataBuilder`, `PropertyCreationViewModel`, `PropertyInfoViewModel`, and `PropertyValueCoordinatorViewModel`. Handled tri-state cold start safely so manifest resolution failure does not permanently hide normal user properties and automatically retries.
  2. *Defect B (Native Torah Properties discoverability, revealability, and canonical picker routing):* Expanded `PinkhaTorahNativePropertyCatalog` with structured lookup diagnostics, `PropertyDetailsStorage` fallback, and full Hebrew/English alias matching (`מקור/ות`, `מקורות`, `נושא`, `מילה / ערך`, `Source(s)`, `Sources`, `Topic(s)`, `Topics`, `Word / entry`, `Words`). Differentiated "not installed at all" vs "installed but hidden" across `TypePropertiesViewModel`/`TypePropertiesView`, `ObjectPropertiesViewModel`/`ObjectPropertiesView`, `EditorPageCoordinatorViewModel`, `SetPropertiesCoordinatorViewModel`, `SetPropertiesViewModel`, `PropertyCreationViewModel`, and `PropertiesServiceProtocolExtensions` (`revealTypeHiddenProperty`, `hideTypeProperty`), offering explicit `Show` actions and unhiding via the original visibility/recommended/dataview APIs without duplication. Ensured fresh eligible documents render native rows as editable by the canonical Torah picker (`TorahNativePropertyPresentation.property`, `ObjectPropertiesView`). Enforced Set eligibility in `SetDocument` and `SetContentViewDataBuilder` so single-Type and writing-only Sets support native columns/filters while mixed or ordinary Page/Note Sets exclude unsupported native projections.
  3. *Defect C (Separate compact `+` Add control on header source chips):* Updated `PinkhaDocumentSourcesFeaturedContent.swift` so 0 sources (editable) shows `+ מקורות`, 1+ sources (editable) shows up to 2 source chips, the separate `+N` overflow menu for sources 3+, and an adjacent compact `+` icon button (`22x18` visual pill, `>= 44x44` hit target via hit-testing inset without inflating `WrappingHStack` row height) invoking `session.presentSearch(scope: .document, initialCategory: .references, host: .inspector)`. Read-only documents omit both Add controls while preserving reader and `+N` overflow.
- **Changed Files Classification:**
  - *Downstream (`Modules/PinkhaKit` & `Anytype/Sources/Pinkha`):*
    - `Modules/PinkhaKit/Sources/PinkhaKit/Torah/TorahDocumentPropertyProjection.swift`
    - `Anytype/Sources/Pinkha/Torah/Properties/PinkhaTorahPropertyPolicy.swift`
    - `Anytype/Sources/Pinkha/Torah/Properties/PinkhaTorahNativePropertyCatalog.swift`
    - `Anytype/Sources/Pinkha/Torah/UI/PinkhaTorahPropertiesModel.swift`
    - `Anytype/Sources/Pinkha/Torah/UI/TorahNativePropertyViews.swift`
    - `Anytype/Sources/Pinkha/Torah/UI/PinkhaDocumentSourcesFeaturedContent.swift`
  - *Downstream Tests:*
    - `Modules/PinkhaKit/Tests/PinkhaKitTests/Torah/TorahDocumentPropertyProjectionTests.swift`
    - `AnyTypeTests/Pinkha/TorahNativeUIParityTests.swift`
    - `AnyTypeTests/Pinkha/TorahNativeDerivedProductIntegrationTests.swift`
  - *Upstream-Owned Connection Hooks:*
    - `Anytype/Sources/Models/Documents/Document/BaseDocument.swift`
    - `Anytype/Sources/Models/Documents/Document/BaseDocument+Extensions.swift`
    - `Anytype/Sources/Models/Properties/SinglePropertyBuilder.swift`
    - `Anytype/Sources/ServiceLayer/Extensions/PropertiesServiceProtocolExtensions.swift`
    - `Anytype/Sources/PresentationLayer/Common/SwiftUI/Relations/FeaturedRelationsView/EditorFeaturedPropertiesView.swift`
    - `Anytype/Sources/PresentationLayer/Flows/EditorPageFlow/EditorPageCoordinatorViewModel.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Properties/Coordinator/PropertiesListCoordinatorViewModel.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Properties/Views/ObjectFieldsView/ObjectPropertiesView.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Properties/Views/ObjectFieldsView/ObjectPropertiesViewModel.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Properties/Views/TypePropertiesView/TypePropertiesView.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Properties/Views/TypePropertiesView/TypePropertiesViewModel.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/Set/Models/SetDocument.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Models/SetContentViewDataBuilder.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/RelationsSettings/Coordinator/SetPropertiesCoordinatorViewModel.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/RelationsSettings/RelationCreation/PropertiesSearchData.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/RelationsSettings/RelationCreation/PropertyCreationViewModel.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/RelationsSettings/SetPropertiesViewModel.swift`
    - `Anytype/Sources/PresentationLayer/SpaceSettings/SpaceSettings/Views/PropertiesLibrary/ObjectPropertiesLibraryViewModel.swift`
    - `Anytype/Sources/PresentationLayer/AddNewRelation flow/CreateNewRelation/ViewModel/PropertyInfoViewModel.swift`
    - `Anytype/Sources/PresentationLayer/PropertyValueFlow/PropertyValueCoordinator/PropertyValueCoordinatorViewModel.swift`
- **Rollback:** Reversible by checking out commit `c085e5dac4d91cfb5fcfbfe2e47eb9b944a6da24`. No database migration or stored user data rewrite occurred.

## 2026-11-09 (Pass 2) — End-to-End Real UI Native Torah Properties Visibility & Live Type Sync Fix

- **Worktree:** `C:\Users\DAVID\Code\anytype-swift-native-derived-20261103`
- **Branch:** `codex/torah-native-derived-properties-20261103`
- **Authority:** Standing owner authorization dated 2026-11-04 and explicit 2026-11-09 `PINKHA_NATIVE_PROPERTIES_VISIBLE_UI_FIX_AGENT_PROMPT_2026-11-09.md` instruction.
- **Root Causes Addressed:**
  1. *Initial Bootstrap `engineVersion` Race (`smartBlock` vs SQLite `spaceindex`):* In `AnytypeTorahNativePropertyProvisioningStore.engineVersion`, checked both `ClientCommands.objectShow` and `search.search` while refreshing `manifestObjectId.lastUsedDate` when `completedManifest` wrote before `CanonicalID` flushed to SQLite `spaceindex`, ensuring single-call `bootstrapSpace(spaceId:)` always provisions and attaches the three native Torah properties (`מקור/ות`, `נושא`, `מילה / ערך`).
  2. *Bootstrap Deduplication & Cold-Start Provisioning:* Added `isNativeSchemaProvisioned(spaceId:)` and per-Space task deduplication to `PinkhaSpaceBootstrapService`, and updated `PinkhaTorahPropertyPolicy` and `PinkhaTorahPropertiesModel` so cold-start manifest resolution never bypasses native property provisioning.
  3. *`ObjectTypeSubscriptionDataBuilder` (`noDepSubscription: true`) & `PropertyDetailsStorage` Lag:* Extended `PinkhaTorahNativePropertyCatalog` with cached verified native `PropertyDetails`, live Type relation ID tracking (`resolvedTypeRelationIds`, `recordUpdatedTypeRelations`, `resolveRelationDetails`, `resolveCurrentTypeProperties`, `buildParsedPropertiesForType`), and post-bootstrap refresh. Updated `BaseDocument`, `PropertiesServiceProtocolExtensions`, `ObjectPropertiesViewModel`, `TypePropertiesViewModel`, `PropertyCreationViewModel`, and `SetDocument` so zero-association documents (`חידוש`, `מאמר`, `מחקר`), Type editors, and Set views always display and live-update the three native properties without destructive overwrites.
  4. *Coordinator Picker Routing (`ObjectPropertiesView`):* Routed native row taps through `model.handleTapOnRelation` whenever `output` (`PropertiesListCoordinatorViewModel`) is attached so tapping a native row in the real app presents `PropertyValueCoordinatorView` -> `TorahNativePropertyEditorView`.
- **Changed Files Classification:**
  - *Downstream (`Anytype/Sources/Pinkha`):*
    - `Anytype/Sources/Pinkha/Bootstrap/AnytypeTorahNativePropertyProvisioningStore.swift`
    - `Anytype/Sources/Pinkha/Bootstrap/PinkhaSpaceBootstrapService.swift`
    - `Anytype/Sources/Pinkha/Torah/Properties/PinkhaTorahNativePropertyCatalog.swift`
    - `Anytype/Sources/Pinkha/Torah/Properties/PinkhaTorahPropertyPolicy.swift`
    - `Anytype/Sources/Pinkha/Torah/UI/PinkhaTorahPropertiesModel.swift`
  - *Downstream Tests:*
    - `AnyTypeTests/Pinkha/TorahNativeDerivedProductIntegrationTests.swift`
    - `AnyTypeTests/Pinkha/TorahNativeUIParityTests.swift`
  - *Previously Registered Upstream-Owned Connection Hooks (no new upstream files):*
    - `Anytype/Sources/Models/Documents/Document/BaseDocument.swift`
    - `Anytype/Sources/ServiceLayer/Extensions/PropertiesServiceProtocolExtensions.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Properties/Views/ObjectFieldsView/ObjectPropertiesView.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Properties/Views/ObjectFieldsView/ObjectPropertiesViewModel.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Properties/Views/TypePropertiesView/TypePropertiesViewModel.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/RelationsSettings/RelationCreation/PropertyCreationViewModel.swift`
    - `Anytype/Sources/PresentationLayer/TextEditor/Set/Models/SetDocument.swift`
- **Rollback:** Reversible by checking out commit `d956bff0ac1601283018f4afbcc2b8a057251aaa`. No database migration or stored user data rewrite occurred.


## 2026-11-09 — Universal optional native Torah properties, revision 13

[נועם | DEV] [MAIN_SESSION] — owner requested full execution of the universal-properties handoff. The standing 2026-11-04 authorization above covers necessary protected integration, scoped tests, publication and unsigned IPA. Work remains on the original isolated native-derived branch; no additional permission gate is inferred.

Pinned Heart remains `d98420b1113536afd08cde6de9a5816f6d27ffff`; full exact patch SHA-256 is `63fdf9ccab6398d3618bb989aa62dd83a536a1fb78033ffdfa23d2fbfaed8bfe`. The new protected Heart connection points are `core/details.go` (dispatch the three existing derived keys to original object-attachment metadata) and `core/block/editor/state/change.go` (retain only their definition RelationLinks, never derived values). A downstream `core/block/detailservice/pinkha_torah.go` adapter performs the normal permission-checked state apply; the existing downstream smartblock helper injects empty rows and local attachment presentation metadata. Original protocol/generated files and upstream version pins are unchanged.

Exact Swift hooks, ownership, before/after hashes and original hunks are retained in `docs/pinkha/torah-integration/evidence/native-derived/8494cfb347/approval/revision-13/{source-inventory.json,swift-integration.patch}`; Swift protected diff SHA-256 is `d8c06111e16d5d88f034b7144869cacf23bc18e12b6e578cdc3ab427f0295c84`. The object panel reuses the original property picker, object operations leave Type lists untouched, and Type/Set controls keep native metadata semantics. The catalog does not auto-attach discovered definitions. Source header visibility follows actual attachment. Scope is fresh development Spaces; no historical migration or backfill was added.

Real pinned native middleware Page/Note/custom projection, object-only attachment, empty rows, native mixed membership/subscriptions and Space isolation passed. Scoped original engine regressions: 953 passed, one existing external-tree-dump opt-in test skipped. Portable Swift: 14 passed. Xcode app/UI and the new IPA are still pending at this entry; physical iPad remains `PENDING_DEVICE`. See `docs/pinkha/torah-integration/UNIVERSAL_NATIVE_TORAH_PROPERTIES_REPORT.md` for the live acceptance matrix.

The first Xcode attempt (42682425225) built and verified all three Heart architecture slices, then failed simulator preparation before any app tests. The corrected manual workflow preflights a compatible disposable iPad first and preserves only the newly built revision-13 framework for exact-hash reuse across focused Swift corrections and final unsigned packaging. The existing dispatcher's `source_run_id` is forwarded to the verified artifact installer; this is a narrow owner-authorized manual CI hook. Exact dispatcher hunks are included in the protected integration diff above. No trigger, signing or release changes were added.

Second run `42687999643` verified the exact new Heart and preserved its artifact, then failed test-host compilation on obsolete fixture APIs; no native XCTest, UI test or IPA passed. The corrections touch only downstream test fixtures and manual validation/cache tooling. The original protected Swift/Heart diff and patch SHA are unchanged. Focused reruns reuse the verified revision-13 artifact, retain all runtime gates, and include the repaired canonical repository isolation tests. Xcode compilation outputs are cached within this branch; simulator account data and result receipts are not cached.

Focused rerun `42707755876` verified exact artifact reinstall, then was stopped early to add the required compact `+` interaction assertion to the existing downstream UI suite. The assertion opens the original document source search and preserves the separate overflow check. No product/Heart/protected hook changed and no test PASS is claimed for that attempt.

Run `42710042670` compiled the real app/test host and executed native API acceptance: 0 passed, 1 failed, 0 skipped (initial native row editability plus an unspecified eventually timeout). Page/Note Swift scenarios were not reached; original UI and IPA remain unverified. The downstream fixture now awaits real permissions, retains Type document lifetimes, reports timeout call sites and tests universal targets first. Validation tooling uploads diagnostics before cache save, includes accessibility text, and restores cached source timestamps only after SHA-256 equality. No production permission, protected integration or Heart source changed.

Run `42727270837` compiled the actual test host and executed Page/Note/custom discovery, object-only attachment/empty row/canonical routing, native filter membership and Type recommendation assertions without reported failure. The compound test remained failed on two later obsolete expectations (global membership omitted its three new universal fixtures; Type switch ignored surviving object attachments). The correction is downstream test-only, including strict Type-list cleanup assertions. No app/Heart/protected source changed. Reuse verified framework and content-verified cached build outputs; retain prior Go/portable/regression evidence without rerunning. Original UI and unsigned IPA remain pending; physical device remains `PENDING_DEVICE`.

Run `42740484502` passed real native integration (1/0/0) and policy/canonical isolation (19 tests, 23 parameter invocations, no skips). Compact header + and overflow original UI passed; two UI methods failed (propagated editor identifier; Page lookup Retry). Follow-up is downstream UI-test/tool-only: strict cached production-input equality, unchanged accepted app and fixture reuse, UI-runner-only compilation in a generated downstream project, only the two failed UI methods. No original project, app/protected hook or Heart source changes; their recorded SHA values remain unchanged. UI and IPA are not complete; physical device remains `PENDING_DEVICE`.

## 2026-11-10 — Native definition startup preservation, revision 14

[נועם | DEV] [MAIN_SESSION] — under the same owner handoff/standing authorization, add a two-line query wrapper in pinned Heart `space/internal/components/migration/readonlyfixer/relationsfixer.go`. The downstream same-package helper excludes only the three fixed native keys with matching bundled identity and Tag format from the existing legacy readonly maintenance. No new migration/backfill or historical repair is introduced. This hook is necessary because run 42751586692 native logs prove the existing startup routine changes the new immutable definitions to writable, causing catalog verification failure. Ordinary Tag/Status behavior and same-name user properties are preserved.

Exact r14 native patch: `fb96818eb57bd9e0be8da90a11831bcccc7ca8e72cc0a4e9a065500feb7cc077`; pinned Heart unchanged. Review artifacts and ownership are in `approval/revision-14/`. All nine protected production Swift hooks remain identical to r13; the protected aggregate changes only the existing manual dispatcher scope input. Focused readonlyfixer 13 tests and real generated-middleware two-process restart 1 test passed without skips. All unaffected prior passes are retained; the new native framework, native integration and two failed UI methods require focused Xcode verification. No unsigned IPA or full completion is claimed yet; physical iPad remains PENDING_DEVICE.

Run 42751586692 already proved 5,627 equal production inputs, cached app reuse and an exact single-target UI build. Further validation uses the same DerivedData dependency cache, skips the previously passed policy/header cases, and compares identical framework headers only while requiring genuinely new native runtime binaries. No default-branch merge, automatic triggers, signing/release, T2 or personal-Space operations.

Current r14 protected aggregate diff SHA-256: `ef03244203b78b77135855addb510c4b73835a0cdf84387546bbddb0fc2259a7`.

Run 42760706087 built and verified exact r14/all three architectures, preserved its artifact, then timed out during unrelated Swift package recompilation before tests; no new functional PASS. Focused continuation uses unchanged accepted Swift products and the original Xcode ProtobufMessages linker command with the new static Go archive. It verifies unchanged source/header ABI, accepted app hashes/seal and actual linker-map archive path; only simulator ad-hoc seals are renewed. All new code is downstream validation tooling; no production/protected source or signing/release identity changes. Native/UI gates remain mandatory.


[נועם | DEV] [MAIN_SESSION] — 2026-11-10: r14 native API integration passed in 42786374694. Completed document/Type UI phases are retained with immutable originating outcomes; full mixed-Set UI passed in 42830150133. Final real source-filter UI passed 1/0/0 in 42843522096 on the unchanged accepted app (5,654 identical production inputs), including Page/Note/custom removal/restoration after reopen. All focused software gates are closed; final unsigned device IPA is now authorized to run once under the existing standing authorization. A downstream-only exact cache retry handles the observed cache transport timeout; it adds no trigger or product hook. Native patch fb96818e... and protected Swift aggregate ef032442... remain unchanged. Physical iPad remains PENDING_DEVICE.


[נועם | DEV] [MAIN_SESSION] — final unsigned device delivery, 2026-11-10: run 42848851625 SUCCESS (first final dispatch, no XCTest), built source f7718890edbcc2eeedf4e3f862de682762020a5e. IPA SHA-256 5bef5c373ebc2f88def326cf5fd2880050b27e8da463312a6c426b5dcadb4678; actual app executable 5f166b1283b70e73f45246841d590e2e0907673c9a52d6cdbfb7042e72c42475; actual native runtime 74cb781447a432beed1bb66cec2616bcac83960023967be1b7478af359f00ae6. New r14 marker present, arm64/iPad/ZIP and all three nested extension IDs verified locally against the CI receipt. Production source unchanged from passed UI source 0a7dfcdad8b669f9ea6430762bab21412cb0a737. Native patch fb96818e... and protected aggregate ef032442... unchanged. Software/build delivery complete; physical owner iPad PENDING_DEVICE. No signing/release, T2, default-branch merge, personal-Space mutation or historical migration. See the final universal-properties report and final-delivery receipts for exact artifacts and hashes.

## 2026-11-15 — Object Properties add-button typography

[מיה | UX] Owner-directed narrow typography correction in `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Properties/Views/ObjectFieldsView/ObjectPropertiesView.swift` (upstream-owned). Dedicated branch `codex/anytype-property-typography-20261115`, base `9bf4c558bd621ddf9ce44decba3a48d19b20ad7f`; fresh upstream develop `9115c1c054e7ebf55e08e03c2dbb12871cc84450`, merge base `d5650321577a209505a3277c8437b7608cff1cb9`. Exact hunk replaces the implicit label of `Button(Loc.addProperty) { model.onAddPropertyTap() }` with `Text(verbatim: Loc.addProperty).anytypeStyle(.uxBodyRegular)` while preserving the action. This targeted styled Text applies native typography without AnytypeText foreground and padding side effects. Existing conditional, identifier and padding remain. The button is internal to the upstream view; a downstream wrapper cannot set just this label's typography without a host hook. Native Type property rows use the same token. Rollback: reverse this hunk alone. `git diff --check` PASS; UI/render/device and build NOT_RUN. No runtime or broader task completion claim. Full evidence: `docs/anytype/typography-20261115/REPORT.md`.

## 2026-11-15 — temporary UI27 startup diagnostic connection

The owner-authorized actual OS27 run43701629462 at integration5d5f3fbf8866ea306a384f9126d7313d6c1c9045 reproduced six failures waiting for restored home; all sampled UI hierarchies remained in the native LaunchView. Native fixture preparation/Keychain readback passed on each disposable device. This does not prove cold account/configuration recovery. The precise startup await is unobserved, so this exception adds observations only.

Exactly one original Swift file is connected: `Anytype/Sources/ApplicationLayer/AppCoordinator/ApplicationCoordinatorViewModel.swift`. Its baseline blob `41fe23a0acb611990d0111c2d64ed259b636e7e9` matches pinned upstream/develop `9115c1c054e7ebf55e08e03c2dbb12871cc84450`; local merge base is `d5650321577a209505a3277c8437b7608cff1cb9`. The exact diagnostic hunk is reviewed against base5d5f3fbf. Implementation and logging remain in new separate `Anytype/Sources/Pinkha/Diagnostics/PinkhaUI27StartupDiagnostics.swift`; the existing synchronized Sources group includes it without project changes.

The connection records consumed-state entry/exit and existing login/select/notification-registration stage boundaries, actual current model/service state labels, error metatype, Task cancellation state and UTC/monotonic time. It is enabled only by explicit `PINKHA_UI27_STARTUP_OBSERVATION=1` on the disposable simulator UI prelaunch. The default branch returns before reading diagnostic state. No publisher, subscription, demand, buffering, Task, await, state assignment, authentication catch, permission or control-flow behavior is changed. No seed, account/Space/object identifier, business payload or localized error description is logged. Internal AuthService stages remain unobserved. These records describe consumed/current state, not all upstream publisher emissions; transition-loss remains a hypothesis.

Alternatives: the completed run already waited120s per readiness attempt with a stable initial process, and the existing Pinkha console contained no startup-stage information. Increasing that wait alone would not identify the blocked await. Forcing home, bypassing wallet/account selection, changing buffering, or swallowing cancellation would change behavior without a reproduced causal diagnosis and is excluded. The driver separately records only whitelisted persisted-preference hashes/case labels and repository existence; it expressly does not certify the cold process's effective App Group or authentication state.

Scoped validation: portable Swift frontend grammar parse and focused Python producer/manifest controls; these do not establish Apple SDK typechecking, actual startup, code-carrier equivalence or UI acceptance. Exact source is frozen for reviewability; the direct owner order authorizes one independently selected diagnostic per investigation without an additional review round. Fresh actual results remain required. All native assertions, fixtures and45s/100ms polling limits remain intact; the native test adds named await/callback diagnostics and rethrows cancellation. Full UI/T5, physical-device and distribution gates remain open.

Rollback: reverse only this exact original-file diagnostic hunk, remove its UI-prelaunch flag and the new downstream logger after confirming no other references. Preserve all unrelated dirty work. No Heart/protobuf/generated/CRDT, signing/entitlement, auth-service or original editor/Inspector rewrite is covered by this exception. This temporary downstream observation is not an upstream merge or a release approval.

## 2026-11-19 — Debug-Anytype original shared-group entitlement selection

The owner explicitly authorized completion, source/configuration corrections, tests and publication across the original projects on 19 November. This is a narrow UPSTREAM_OWNED Xcode configuration correction in the isolated codex/chatgpt-wave15-hanlin-consumer-20261119 worktree, based on 833dddee4d5c4e6cd0f89354e5a73096750d8e77. The other integration worktree/branch, Heart/runtime/CRDT sources and SDK pin are preserved. Fresh upstream develop was observed at d857b23ea540be33d6faab4f7a7a1a260ab578c1; its original project blob is 8c3872c414a5f22cd6b05d2dbb99ec64a33b13b0.

The original TargetsConstants.appGroup uses group.io.anytype.app.dev when CoreEnvironment reads CompilationCondition=DEBUG (or RELEASE_NIGHTLY) from the actual built bundle. Debug-Anytype sets DEBUG but selected the production entitlements for the app, Share extension and Notification service extension. Run44435210654 on90fcb6033c independently records the production group in the actual simulator Mach-O and a visible SpaceIconStorage: sharedPath not found error. Its selected paragraph had a real native frame but no valid hit point; the causal relationship between that failed interaction and this error remains unproven.

Exactly three CODE_SIGN_ENTITLEMENTS values in Anytype.xcodeproj/project.pbxproj change, only in Debug-Anytype configurations7458588C/7458588F/74585890. Each now selects its already existing Debug entitlement file. The existing original files differ from their production counterpart only in the group string. All bundle identities, team/provisioning settings, runtime target/group selection, Release-Anytype and Release-Nightly/Debug configurations remain unchanged. No new app group is invented and no persistent data is moved or deleted. The widget has no shared-group entitlement or container use and receives no capability change. A downstream runtime adapter cannot fix the actual entitlements attached by the original Xcode target configuration without altering the established runtime group contract.

Downstream validation extends the existing simulator build gate to bind the main app and both actual embedded group consumers to their built Info.plist condition, application identity and Mach-O group entitlement. It verifies the original widget identity/condition without granting a new group. The existing disposable native fixture now requires the original Debug group to resolve to an actual directory using Foundation before creating a local test account. The selected-block fixture already calls that same original preparation; no UI assertion, long press, consent/return check, timeout or fixture selection is changed. Portable controls specifically reject the measured production-vs-Debug mismatch, missing/extra groups, foreign team, mismatched extension conditions and missing embedded extensions.

Native group availability, the failed selected-text interaction and extension execution require new source-bound Simulator proof. Existing SDK component76/77 PASS and UI22 results remain attached to833dddee, and do not prove this configuration delta. Signed-device profiles, physical protection, clean logout, release and full-matrix acceptance are not claimed. Rollback reverses only these three Xcode mapping changes and the matching downstream verification/preparation delta; the existing entitlement files and stored data are untouched.

## 2026-11-23 — External MiniApps consumer entry and callback hooks

Owner-directed implementation on isolated codex/anytype-miniapps-bridge-20261123 based at 7dc4dc1ba214cbb9e0a6cbebda9e5709fbe7c4c1. Downstream implementation lives in Anytype/Sources/Pinkha/MiniApps. Narrow original hooks add editor grid/menu and text-selection entries, mounted-editor lifecycle, and callback routing through existing appActionStorage. Two lightweight products, additive group.com.itorah.shared entitlements and companion query scheme connect the external runtime. Original services, Heart/protobuf/schema and signing identities remain. A downstream-only screen cannot add those original entry and lifecycle hooks. Rollback removes only these hooks/products/additional group/query scheme and the downstream directory. Actual native writes retain original block IDs; the local before/after journal does not claim native compare-and-swap. See MINIAPPS_EXTERNAL_BRIDGE.md for behavior, evidence and physical provisioning dependencies.


## 2026-11-23 — Separate owner MiniApps signing and native-storage configuration

The owner's cross-app sharing request requires the actual Anytype fork and MiniApps to use the same Apple team and shared group. Apple account audit45279009510 verified the existing io.anytype.app.NA6HPWARQ2 main/Share/Notification/Widget family under NA6HPWARQ2. New Debug-MiniAppsOwner and Release-MiniAppsOwner configurations inherit their existing Debug-Anytype/Release-Anytype settings and override only owner identity, signing/profile selection and entitlement paths through a separate Config/Signing/MiniAppsOwner.xcconfig. The original 24 main-project and 8 UI-project configuration blocks are byte-identical to e65cefbfa52608e6ebd5f7ab9ab076b00937b059, with the exact preservation receipt checked by Tools/MiniApps/owner_signing.py. Main capabilities are retained, extension signing overrides no longer point at the upstream team in the new configurations, and upstream defaults are unchanged.

A narrow TargetsConstants.appGroup hook reads the owner private group from Bundle Info when explicitly supplied; otherwise it uses the original CompilationCondition-based group selection. Main, Share and Notification host Info.plists carry the common setting. This is necessary because the native storage clients share that upstream constant; an external MiniApps wrapper cannot direct those clients into their correctly signed native group. No container migration, deletion or private-directory fallback is introduced. The Widget currently has no native-group client. A resolved bundle-ID URL alias and preference for that alias bind return callbacks to the correct installed owner build while keeping the existing schemes.

The private group is not guessed: the checked-in owner manifest remains AWAITING_PRIVATE_GROUP_PROFILE and its xcconfig value is unset until the exact owner profile/grant readback arrives. The native gate requires the completed profile provenance before selecting the owner lane. Portable syntax/XML validation and original-configuration preservation have passed; Apple compilation, actual two-app native acceptance and signed physical-device sharing are not claimed by this source checkpoint. Existing successful planner/SDK tests are retained without repetition.

Rollback removes the two added configurations, separate signing files, Bundle Info override and callback-alias preference, then restores the recorded original storage constant; no existing user container or upstream configuration needs to be changed. No Heart/CRDT/schema/generated/native-runtime mutation is covered by this exception.


## 2026-11-24 — Separate simulator verification from pending owner profile grants

The owner-authorized simulator lane now declares the exact intended private group group.io.anytype.app.NA6HPWARQ2 in the isolated owner configuration. Apple group grants remain PENDING_APPLE_GRANT and profile evidence remains null. Distribution-profile qualification is not required for an ad-hoc simulator build; the focused native lane instead verifies actual Mach-O entitlements and actual OS-provided native/shared group directories. It does not substitute another storage location, invent profile evidence, relax native document permissions, or alter any of the 32 preserved original build configurations. The signing verifier remains strict by default; only the simulator caller explicitly requests configuration validation without claiming Apple grants. Signed/device qualification continues to require the authoritative profile/grant receipt.

The existing disposable native adapter method now additionally invokes the original file upload through the production MiniApps applier, verifies duplicate replay creates one file block, closes/reopens the document, and reads the actual file bytes through the original content URL. This is native adapter acceptance, not another producer/UI journey. The two genuine external UI invocations and the five-method selection are unchanged.


## 2026-11-24 — Exact native text selection origin for external MiniApps

The owner-authorized MiniApps integration needs the actual selected UITextView and its native block identity. SimpleTablesTextBlockActionHandler does not update EditorPageController.firstResponderView; its nested collection cell is inside an outer table block. The previous range-only MiniApps action could therefore read a stale normal-text responder or infer the table block instead of the selected native text cell.

A four-line, read-only accessor in TextBlockContentView exposes its already configuredBlockId to the downstream adapter. The starting original-file blob is c950387a3dc3f56fed27b250a0b61affc3205138 at consumer d340d9258dc066d6a66e19d81f6eeae3ba637130. No configuration, editor delegate, focus, table service, Heart, schema or text mutation behavior is changed in that component. A downstream-only accessor cannot read its private identity; this is the minimum original-file hook. The existing configuration continues to be the single source of identity.

The downstream menu now carries a weak exact-view/editor token with the native block ID and UTF-16 range. Capture requires that view to remain attached to the same editor and configured for the same block. Detached/reused selections fail explicitly; they cannot fall back to another responder. The toolbar reads UIKit's actual current first responder. The existing native adapter method adds a real original table/create/fill fixture, actual nested TextBlockContentView capture, original applier mutation, replay and cold native same-cell/tree readback, plus rejection of detached/reconfigured origins. It is adapter coverage, not an additional producer UI roundtrip. Apple execution is pending for this source delta; grammar parsing and independent source review are not native acceptance.

Rollback removes this accessor and restores only the downstream token/capture changes and their focused regression. Original upstream configuration and storage remain unchanged.


## 2026-11-27 — G05 Add Property read-only lookup and selection guard

- **Authorization:** the owner's standing Wave2 instruction authorizes the concrete Properties repair, isolated source edits, regression preparation and publication. The active root assignment approves this narrow picker path. Older per-file approval text is historical under AGENTS.md.
- **Original source:** exact review base `6581508faffa748ca51d97e6ea51ecf6400fef35`; original VM SHA256 `fedb1107bfa4b2d79e33071fa37e6d5ce18c5f44119d9d1a7469c0728d7a096b`. Existing baseline source/map provenance remains `586c98bcc17dee425664224e508fc0e8df277678`.
- **Upstream hook:** `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/RelationsSettings/RelationCreation/PropertyCreationViewModel.swift` changes only the existing pre-add policy call from `canAddPropertyAsync` to the throwing `canAddPropertyFromPicker`. All actual object/Type/dataview writes, callback/dismiss logic, cancellation handling and failure Retry remain unchanged. A downstream-only helper cannot stop the existing direct pre-add guard from entering provisioning without this call-site redirect.
- **Downstream implementation:** `PinkhaPropertyPickerSearchLoader`, `PinkhaTorahPropertyPolicy` and `PinkhaTorahNativePropertyCatalog` read the existing same-Space manifest/descriptors. Typing, lookup Retry and the selection policy guard do not bootstrap or repair Types. The actual explicit user add still uses the original native mutation service. Existing initialization/bootstrap consumers keep their behavior.
- **Preservation:** positive canonical/order ID/key exclusion, original native descriptor verification, all supported document/Type eligibility, hidden-to-visible behavior, Space filtering, original three writing document Types and all old test bodies are retained. No name-based property reservation or duplicate persistence is added. Unknown internal identity stays an explicit lookup failure.
- **Validation:** three new methods/seven cases traverse the production loader/catalog/policy with real service seams; they assert ordinary choices survive missing/failed native descriptors and no provisioning occurs while typing, Retry or selection checks. The original nine search methods remain an exact source prefix, and the six selection methods are unchanged. Source inverse and retention evidence are in `docs/validation/20261127-wave2-property-picker-readonly/`. Swift/XCTest/UI/native/physical-device execution remains NOT_RUN for this change.
- **Rollback:** revert this isolated source tranche and its exact map/register additions. It changes no persisted data, migration, engine or protobuf contract. The earlier Properties UI passes and failed/unrun native postflight evidence remain separate; this source correction is not a physical-iPad fix claim.


## 2026-11-27 — Source-drop preview matches the original insertion authority

The owner's Wave2 editor/Torah instruction and standing AGENTS authorization cover this narrow G07 correction on an isolated branch based on 2207b131f45d305ba828c93deb0633e275e59cba. Fresh upstream develop was observed at d857b23ea540be33d6faab4f7a7a1a260ab578c1. The original upstream EditorPageViewModel and EditorPageController+DragNDrop blobs at that ref are 580d555bcac0abbb03449e72c9c38d09ae6e1415 and 57bf03de28b724fbf7accd25a8a3b9b0b60ca104 respectively; those files remain upstream-owned despite their existing downstream hooks.

Actual ObjectPermissions construction with a details restriction can leave block editing enabled while disabling relation-value editing. The existing quote insertion checks both permissions and requires explicitly writable document details, but the existing drop preview checks block editing alone. It can therefore offer a source COPY that the same editor rejects on dispatch. This is a presentation mismatch, not a bypass of the existing native write guard.

All new decision logic stays in the existing downstream Anytype/Sources/Pinkha/Torah/UI/TorahEditorSafetyPolicy.swift. The two minimal original-file hooks replace the already-present source-drop preview's arguments and delegate both already-present insertion predicates to that policy. No general editor action, internal block MOVE decision, drop geometry, first-block route, cursor request, association write or rollback behavior changes. A downstream helper alone cannot supply the original collection delegate's missing relation/readonly inputs; those three existing call sites are the complete integration boundary.

Two methods are appended to the existing downstream TorahAssociationNativeRepositoryTests.swift without changing its original 68,698-byte prefix. They construct the original ObjectPermissions/ObjectDetails types and cover four native restriction states, writable/readonly/absent document details, internal MOVE preservation and invalid placement. Actual Apple compilation and execution remain NOT_RUN. Source, inverse, review and current readiness are recorded in docs/validation/20261127-wave2-quote-drop-authority. Rollback reverses only these exact four source changes and the two updated/two added source-map rows. No Heart/protobuf/SDK/Native contract or original document Type changes are included.


## 2026-11-27 — Original Hanlin viewport ownership and shared host follow controls

The owner's Wave3 integration authorization covers the common Hanlin SDK and both engine consumers. This source tranche advances only Tools/Hanlin/source.json from original 0ae1920d316b9592cbad0462bea96a07fd1ca351 to the isolated, normally published 4cb6454c1c6e110ead73179c06ada9e909bf250b (tree 500ece4e329fe325d0bb699fcb383fb7fc0ea6e5). The four original package roots, SwiftAI pin, minimum iOS version, materializer and package manifests/locks remain unchanged. Across all 1,009 package blobs only the original UIKit scroll probe and native viewport handle change; the separate original App test file retains its sixteen method bodies and adds two producer-ownership regressions. Agent cancellation/drain, retained renderer payload accounting, Widgets, NativeScript handler logic and companion source identities are not replaced by a parallel branch.

The shared downstream PinkhaHanlinChatView now uses the original HanlinChatUI follow controller, native viewport/probe and HanlinFollowLatestOverlay. Its small localized host Button delegates to that original follow owner. A mounted, current account/session/engine scope and original viewport generation fence every deferred scroll; manual reading pauses, explicit resume and newer producer ownership remain with the original SDK. The native weak idle witness is used only to complete an interrupted foreground gesture after the same original binding and generation are positively idle before and after the original position read. Geometry/readiness alone cannot end that gesture. The original Composer invocation, streaming/Save/Stop/context/permission/journal worker behavior and navigation/controller lifecycle remain exact. Composer clearance is measured once inside the original bottom-overlay shell, and all twenty-seven existing localization rows are retained with one English/Hebrew accessibility label added.

All UI changes remain in the existing downstream shared module. No new upstream editor hook, alternate follow policy, native engine mutation or storage schema is introduced. The source map changes only the exact current shared-source/replacement hashes in rows 17, 27, 28 and 102; all 128 other rows, all baseline/from/to/kind values and the complete previous register prefix are preserved. Full-file literal inverses, immutable source identities, the rejected readiness-only draft and the independent corrected foreground review are retained in docs/validation/20261127-wave3-hanlin-scroll-ownership.

This is source integration, not Apple or product acceptance. Original Agent seven cases, payload quota six cases and Widget two methods keep their exact earlier source/dependency scopes. The still-pending original iOS-hosted scroll obligation comprises eighteen viewport methods plus two AutoFollow observation methods; a compiled file or an old cache is not an execution receipt. The separate Anytype host requires its matching shared App compile and actual manual-scroll, foreground, keyboard/Dynamic Type, English/Hebrew, iPhone/iPad and account/engine replacement checks. NativeScript explicit-handler/JavaScript-state and no-handler rejection, external companion/MiniApps runtime, SDK06 native ABI, Release signing and TestFlight gates remain separate.

Rollback reverses only these three downstream UI files, the one common SDK revision, four map hashes and this appended record using the retained complete originals. It does not remove or relabel prior receipts, alter upstream baselines, reset native accounts, or weaken the materialization/source-retention gates.


## 2026-11-27 — Original Pasteboard property-list options compatibility

The owner's Wave3 integration authorization covers this single original call-site correction. The pinned retention baseline is `586c98bcc17dee425664224e508fc0e8df277678`; its `Anytype/Sources/ServiceLayer/Block/Pastboard/PasteboardHelper.swift` is byte-identical to the reviewed integration source `2752229aacf72f468f32a4bfe5fe0a91142f5dbe`: 6,258 bytes, Git blob `995df1ccf9a3131919d89bb398bed38594cb47f8`, SHA-256 `1edd18bf419c01fb88f72dcbca367e3417b2b8993394d1d0a3190dcb685b7eb0`.

The existing call to `PropertyListSerialization.propertyList(from: data, format: nil)` receives the required explicit empty `options: []` argument. This is one thirteen-byte insertion at the original decode site. A downstream helper cannot supply a missing argument to this call without changing or redirecting the same original call site; retaining the existing call with the explicit empty options is the smaller compatibility change. The decoded data, property-list format handling, result conversion, errors and all other original bytes remain unchanged. No new parsing mode or mutable-container option is enabled.

The candidate is 6,271 bytes, Git blob `e7d115cd681318953bc669a436b72a730114f7ea`, SHA-256 `0eee42f7036e43d74d82088b2bd21696dc3b248f4430e4c9dfc887bbbc1a60d9`. It exactly matches the original Otzaria SDK owner's source correction recorded in Maktabah commit `1b9a917b5d129a98767e3e284edae55256d1d891`, `CUTOVER_RESULT.json` SHA-256 `277a572634499e1498614d9c7a313a2853cea0884f881e3b81edfe6934176e88`. The donor's local `d6090c03b9ac4e5760941e34f4c04478db4ae59f` and parent `1be970356c655bcef3688ddf1d129d5029bbc533` were not available through the observed public ref. This integration reuses the independently reconstructed, whole-hash-matching hunk against the published current preimage; it does not adopt the donor's framework target, public/SPI/ABI closure, native libraries or package graph.

The original SDK compiler failure and source-only cutover remain distinct: the retained cutover explicitly records `builds_run: 0`. No shared-App compiler, native journey or product acceptance is inferred from that source correction. The exact source preimage, immutable published donor evidence and full forward/inverse are retained under `docs/validation/20261127-wave3-pasteboard-options/`. The preservation map adds one `refactor` row for this original path, with the exact original and replacement blobs; existing 132 rows are retained. Concurrent root-owned SDK mapping updates are a separate integration decision.

Rollback removes only the explicit empty argument and this path's corresponding mapping/exception addition, using the complete retained original file. It does not reset framework checkouts, alter source pins, remove old failures or invalidate original evidence. The final shared Apple compile and ordinary pasteboard behavior remain part of the integrated acceptance.


## 2026-11-27 — Original SDK63 and G27 source preservation

The reviewed four-package Hanlin source advances from `4cb6454c1c6e110ead73179c06ada9e909bf250b` to the actually published `5fffe60fbcec8b12ae2cc14bcb092884677f19b0`. The original source-only publisher has sole parent `8b548bbe5b1340a48e741191c41d6b30c73537df`, tree `a52fdb359190930d23a76877baf2fe8fa25101d6`, and the new non-force ref `codex/pinkha-sdk-native-follow-binding-20261127`. The actual successful receipt and exact remote readback are required; no planned commit or historical test result substitutes for them.

Preserve the original SDK63 checkpoint, canonical cancellation and Composer behavior, Promise settlement correction, explicit-handler bridge and standalone companion boundary. Add only the reviewed original follow-overlay and G27 native-binding corrections. The shared mounted consumer uses the original binding generation without changing native account authority or the original SDK API. Three original G27 methods extend the existing20 selected UIKit methods to23; the two source projections change only their import. The original attachment metadata successor9986 retains3/13 and adds2/11, alongside original IntentStore3/4, for8 methods/28 cases. These are source selection requirements, not new runtime passes.

The61 native source inputs,10 Stage1 UI inputs and separate2 Native23 UI inputs require their real common compiler receipts. Every existing false/null/empty activation remains closed. All56 original Package.resolved pins, Kit26 source, original ProtobufMessages package, original materializer, existing native8ac gate and protected T5 custody remain unchanged. No SDK materialization, native or Apple compile, fixture preparation, runtime, signing or delivery is authorized by this source record. Historical failures and receipts retain their original source and execution scope. Pending Inspector changes are outside this payload.

Only existing retention-map row17's shared host blob and row102's SDK-manifest replacement blob change; all other132-row metadata and the complete original exception-register prefix remain exact. Pasteboard has the separate reviewed row133 and exception above. Full source inputs, literal inverses and original publication evidence are retained under `docs/validation/20261127-wave3-w2-sdk61-source-intake/`.


## 2026-11-27 coherent SDK, Kit, renderer and account source integration

Promote the four-package Hanlin source revision from 5fffe60fbcec8b12ae2cc14bcb092884677f19b0 to the actual published c0b118f4de28e6ca1e71219237d1ae1c7fabefd8. Its unchanged original materializer and all other manifest fields remain exact. The actual SDK source receipt qualifies 1011 files and 39,812,364 source bytes; no installation, compiler or runtime result is supplied by this source merge.

Align only the ten reviewed inner Kit revision literals with the already selected 26beca175d64a4d34e3567f2bbb4bf308d714478. Preserve all 56 main lock records, other package pins, public APIs, Xcode target membership and existing module-lock originHash values. Those lock metadata fields have not been newly resolved and require the original selected-toolchain resolver.

Retain the original N53/C21 evidence and failure boundaries through normal ancestry. Adopt the exact 6eec renderer UTF8 comparison and 78cc mounted UIKit fixtures, preserving the three original methods. The distinct closed Core24 profile selects 24 methods / 28 cases with the original compiler, enumeration, result and custody validators; its two additional methods use controlled HTTP and mounted UIKit, not a real Native account. Existing Core22, Inspector14, Native26, UIKit23, attachment and priority focus selections remain separately scoped.

Add only the reviewed warm-forward and current-product consumer controls and their original evidence. All build, staging and runtime admission flags remain false, all final product tuples remain null, and no old product is relabelled as a current build.

2026-11-27 original account/Space/Bootstrap authority integration (source only)

Reuse the original supplier selected-Space/account/SpaceView permission and actual
Invocation permit/drain source, with the original pre-E2 Auth/Login flow. Keep
current original T2 native-read transition blocks, private-network error propagation,
widget-before-subscription ordering, analytics, preview, public APIs and source pins.
No supplier-only embedded framework facade, native writer or new account generation
is introduced. The selected-Space Bootstrap retry retains the exact original
account capture through scheduling, its entire cache/manifest operation and actual
native dispatch. The owned subscription clears its temporary inherited startup
binding; external bound selection remains denied.

The current Hanlin decorator now uses the original attempt/parent/owned Stop path.
Stop retires a pending non-destructive startup before suspension; only its actual
Hanlin/Sharing publication task is joined before their first close. Native Stop
still precedes the retired startup and Bootstrap drain. Destructive overlap remains
rejected, a failed Stop retains its original retry boundary and real MiniApps holds,
and all current Sharing, Hanlin, engine, Bootstrap and T5 stages are preserved.

Update only replacementBlob on existing map rows15/63/115 and append the seven
baseline-proven paths in the separate map-prerequisites record. Preserve all other
current metadata and descendant map changes, including SDK, Kit, Native and prior
Pasteboard entries. Bootstrap5 row129 is a separate accepted source composition.

Original selected-Space10 and release6 receipts retain their actual narrower
portable scope and original failures. New source/inverse/Git whitespace checks and
peer review are not a Swift compiler, current native account, UI or TestFlight
result. Original queued-publication v4 finding and its distinct v5 correction remain
retained. Final descendant preimages, Hook caller census, whole App compilation
and the actual cancellation/account/engine scenarios remain required.

## 2026-11-27 Bootstrap baseline mapping continuation

The original source346 retention gate checked staged tree7504e4063ffdd279bda2ead91201abbe1a930e7c and failed before commit or push: all140 existing mappings verified, inventoryErrors was empty, and the four already-reviewed Bootstrap baseline files lacked their own map entries. The original failed receipt and gate remain retained unchanged.

Append only four refactor mappings for PinkhaBootstrapStateManager.swift, PinkhaSpaceManifestStore.swift, PinkhaBootstrapProtocols.swift and PinkhaSpaceManifest.swift. Their immutable586 baseline bytes equal the actual af63 preimages, and their replacement blobs are the already-staged reviewed Bootstrap5 bytes. Keep the complete140-row map, all shared-source witnesses including row129, the exception-register prefix, every product/control byte, all package/native/SDK pins and closed runtime fields unchanged.

Continue the same pending normal four-parent merge only after exact HEAD, index, MERGE_HEAD, original untracked files and remote checks. Run the unchanged original retention gate for144 mappings, then make the ordinary merge commit and one non-force push with exact readback. No remerge, reset, compiler, test, resolver, SDK materialization or runtime acceptance is part of this correction.

## 2026-11-27 Account startup, Stop and explicit retry component selection

Retain the actual original account decorator, AccountManager/lifetime, selected-Space validation, task-local dispatch restriction and Bootstrap claim implementation. Add four methods/five Swift Testing cases to the existing PinkhaBootstrapStateManagerTests file while preserving its complete 1,954-byte original586 prefix and both original methods. The new cases exercise blocked startup and accepted Stop after caller cancellation; the original queued Hanlin/Sharing publication task versus Stop; pending selection versus concrete AccountManager replacement; and one explicit retry of a failed Bootstrap claim without reopening the workspace or restarting subscriptions.

The three DEBUG seams supply per-instance owner effects, a controlled WorkspaceOpen result inside the unchanged original binding, and per-task Bootstrap dependencies. Ordinary Auth owner delegation remains in the original actor, with its exact attempt/stage/publication/Stop controls; no account capability, native generation, alternate state machine, global Factory registration or fake native permit is introduced. Context validation and controlled effect ordering are component evidence only. In particular the stale Hook call after ready is a no-extra-work observation, not an isolated proof of the stale-capture guard.

Update only SOURCE_REFACTOR_MAP replacementBlob indices15/133/139 and append the changed test file's own original586 mapping at index144 (row145). Preserve all144 existing metadata, the complete register prefix, all package/SDK/native pins, current61 App test source paths, Stage1-10 and the historical warm22-method/34-case plus four-UI selection. The new finite profile selects exactly four real methods/five literal cases in the same already-linked test file, retains original compiler/enumeration/result validators and positive command custody, and constructs no Consumer or process runner. Runtime readiness and the final source/SDK/native/product tuple remain closed/unbound.

Both bounded peer reviews and full literal inverses are retained under docs/validation/20261127-account-runtime-source. No compiler, Swift test, simulator, account operation or native runtime was executed for this source packet. Root must run the actual full145 source-retention gate on the composed tree; a future current-source App compile and original raw enumeration/xcresult are still required. These component cases do not replace native AccountSelect/Stop, SpaceView/Participant authority, SDK/transport drain, persistent-account, dual-engine/UI or physical-device acceptance.

## 2026-11-29 — Invocation cancellation registration races

The owner-authorized W1 implementation is isolated on
`codex/chatgpt-wave15-w1-invocation-cancellation-20261129`, based exactly on
`80c2111f01ddb16ccce96d2f84c033a1eb1056f0`.
The production path
`Modules/ProtobufMessages/Sources/WithUncancellableHandler.swift` is
upstream-owned. Fresh upstream `develop` resolved to
`d857b23ea540be33d6faab4f7a7a1a260ab578c1`; its entire helper is identical
to the base blob `aecea43732aabf3b42dc6b74e86bfccd632c273f`. The current explicit instruction
authorizes this production helper and finite regression controls. This entry
records that existing authorization, not an additional runtime or integration grant.

Cancellation could occur before either the continuation or task registration,
and the original box did not remember it. A downstream wrapper cannot repair
the original box's missed transition or cancel the task it attaches later.
The replacement `38360897fff22c11cc36efc91ae5eaf5279fe8fa` records cancellation and terminal
completion under one Foundation NSLock, refuses operation admission after
cancellation, cancels a late-attached task, and performs task cancellation and
continuation resumption after unlocking. Its public signature remains exact.
Foundation NSLock is already used by the adjacent invocation completion owner;
it also permits the exact helper to be compiled on Linux without a fake os shim.

Eight new controls in the existing ProtobufMessages test target cover both
registration races, already-cancelled public invocation, cooperative cancellation
after admission, first success/error, concurrent exactly-once completion and
ordinary public values/errors. A conditional standalone entry runs the same
case bodies without Swift Testing or package dependencies. There are no sleeps,
infinite fake RPCs, account operations or source/network reads in these controls.
Every explicit worker has finite gates and is joined.

The complete originals, five-rule source inverse, closed selection and exact
two-file compiler recipe are retained under
`Tools/AnyEngineValidation/invocation_cancellation_20261129`. Compilation and all eight controls are NOT_RUN at source
freeze. Invocation.swift, native completion ownership, generated APIs, native
Account.Select format work, persisted accounts and active source maps remain
unchanged. Already-admitted work must cooperate with cancellation; this change
does not force a native RPC to stop and does not diagnose the old T2-L relaunch
storage timeout. Rollback restores only the whole original helper, removes
this one new test file, and reverses this exact register append. Existing
histories and acceptance receipts remain retained.


## 2026-12-03 — Properties picker and canonical identity lifetime

PINKHA-FINAL-02 continues the owner's explicitly authorized execution from
`dfed8b31e11e0358d8199032fb2fc2fc14a541ac`. Fresh upstream `develop` was read as
`7f4faf14b1d14274564a182c223d408527ce028f`. The original upstream-owned
RelationCreation/`PropertyCreationView.swift` and `PropertyCreationViewModel.swift`
remain the actual picker and actions. Their current upstream blobs are
`eccb0a091dc85495c394dd4b53c234c687a8aa5d` and
`ced751ce229c212cca4c69bd37d467732233ead9`, respectively.

The two narrow original hooks bind appearance/disappearance to the existing
downstream selection owner and invalidate retired search publication. An external
wrapper cannot observe this picker's pending action owner or its private query
token. No replacement sheet, editor, styling, property mutations, Type behavior,
canonical storage or SDK is introduced. The original nested new-property
coordinator remains unchanged.

The downstream `PinkhaPropertyPickerSelection` keeps an unsettled native mutation
serialized across retirement/reappearance while suppressing its retired callback,
dismissal and error. Completing that mutation is not described as rollback.
`PinkhaTorahPropertyPolicy.IdentityStore` now associates each asynchronous lookup
with its token; invalidation or a current cached manifest retires the old token and
cancels its task outside the lock. A noncooperative old provider cannot publish
obsolete canonical IDs, remove a newer task, or return its obsolete result as a
current known identity. Existing synchronous public APIs, source lookup and
manifest identity rules are retained.

Only existing source-map rows 121, 122, 123 and 129 (zero based) receive current
replacement/dependency hashes and an appended validation note; all 156 rows and
their historical evidence remain. Five new hosted test methods / ten cases are
appended to the two existing test files without changing their prior bodies.
They cover closed/reopened picker success/error/search, per-Space and global
identity invalidation in both completion orders, and a cached manifest overtaking
an outstanding provider.

Source implementation and immutable publication are separate from actual hosted
compilation, simulator UI, persistence and physical-device acceptance. Those
results remain NOT_RUN at source publication. The exact files/selectors and the
retained C14 and Properties postflight obligations are recorded in
`docs/validation/20261203-final02-properties-lifecycle/README.md`.

Rollback reverses this scoped commit and the four corresponding map changes;
it does not discard current parallel work, erase user data or relabel prior
Properties/T4 failures.

## 2026-12-03 — Original paragraph content direction and marker reuse

PINKHA-FINAL-02 integrates the isolated RTL commit
`2d9dd1a45bdfe9b21cbf5209e75331a978153c11` with the original Properties
lifetime correction. The current user explicitly authorizes these original UIKit
hooks. The original TextBlockContentView and its existing delegate remain the
actual input. Their paragraph container follows the resolved block content
while the outer application direction remains independently resolved by the
existing PinkhaTextDirectionUIKitAdapter. The existing leading-marker adapter
handles the same native marker and quote rule; empty reuse and explicit user
alignment preserve the pre-existing policy. Composition guards and UI02/HE18 are
retained. No editor, navigation hierarchy, native write or storage is replaced.

An external wrapper cannot update the private original paragraph container after
its content/language changes. These narrow lifecycle hooks are therefore kept in
the original class, with the policy in downstream adapters. Source-map rows
51, 52, 100, 127 and 128 retain their histories and receive only the reviewed
replacement/dependency blobs plus a scoped validation note. All 156 source-map
rows remain. The new PinkhaParagraphContentDirectionTests and existing marker
checks must run on UIKit; original preparation/UI4 and real app geometry remain
separate acceptance gates. At this integration, those results are NOT_RUN.

Rollback reverts this source delta and those five map updates without overwriting
the independently integrated Properties, anchor, structural or peer changes.

### FINAL02 property creation confirmation ownership follow-up

The original `PropertyInfoView` calls `didTapAddButton()` and immediately
`dismiss()`; its async view model later calls the coordinator's weak output.
Therefore sheet-item presence is not a valid completion requirement. The native
coordinator signature and creation/write paths remain unchanged. The original
picker retains one downstream `PinkhaPropertyPickerConfirmation` per request,
passes it to the existing sheet, and retires its UUID owner on picker deactivation
or replacement by another creation/selection. An active current confirmation is
published once even after the inner sheet has dismissed; an old owner cannot
publish after reopening. The direct model output also rejects an inactive picker.

Two additive real VM/coordinator tests (three cases) preserve the initial five
methods/ten cases, for seven new methods/thirteen cases total. Execution remains
NOT_RUN pending the shared original App test target. This does not establish
native write persistence, C14 admission, runtime sheet lifecycle or physical-device
acceptance. No original creation coordinator files were modified.


## 2026-12-03 — FINAL02 original paragraph markers and public native back gestures

The current user execution instruction authorizes completion of the original Anytype RTL/editor experience, preservation of native Home/navigation, and use of public Apple APIs. This focused continuation starts from verified `dfed8b31e11e0358d8199032fb2fc2fc14a541ac`, which includes the existing UI02/HE18 source commit `202d977d536f23aa90cf691c530ec26b510570cd`. Those policy/translation corrections are retained.

UI04 adds a downstream paragraph-content container in the existing marker adapter, with two narrow original TextBlockContentView hooks. The original block, text view, actions, persistence, focus and structural editing remain in place. Marker/container direction uses the shared content policy, caches its result, defers while native marked text exists, and keeps the outer application direction as the empty-content fallback. The original direction adapter skips only this presentation container when finding that fallback. Manual alignment remains separate. Mounted component controls cover mixed app/content languages, original list/quote markers, empty/reused rows and marked text; they are not a real keyboard journey.

The navigation continuation removes the old private UIKit transition selector from the original FullScreenSwipeNavigationController. It observes the public edge recognizer and, on iOS26+, the documented native content-pop recognizer, preserving UIKit ownership of delegates, recognizer state and transition machinery. Progress/cancellation callbacks remain attached to the original navigation coordinator. Older systems retain UIKit's public edge gesture; full-content parity on older systems is not claimed. No alternate Home, custom transition animator, editor or navigation model is introduced.

Apply the narrow map operations at `docs/pinkha-wave2/20261203-public-native-navigation/retention-map-operations.json` to the current composed retention map, preserving concurrent Properties changes and every historical provenance/validation entry. The protected586 baseline was read for all three added rows; original navigation and both test blobs are exact matches to the dfed preimages. The unchanged leading-view row receives only its shared marker-adapter blob update.

Both source patches round-trip exactly to their authenticated preimages. Apple compilation, UIKit component execution, original app gesture cancellation/completion, visual parity, accessibility, devices and final UI acceptance are NOT_RUN at this source publication. The unchanged `PinkhaStage1AcceptanceUITests.testAppWideDirectionPersistenceAndInteractiveBack` remains the actual full-content/edge, opposite-language, cancel/complete and cold-reopen gate. Hidden-navigation-bar behavior and the native content recognizer's progress delivery must be observed there; component ownership checks do not replace that gate. No historical receipt, assertion, SDK/native pin or release control is removed or relabelled.


## 2026-12-03 — FINAL02 original qualified writer access for authoring

The user explicitly requests original-editor hooks for FINAL04 without a second writer. The existing EditorPageViewModelProtocol did not expose the original EditorDocumentWriteOwner. A downstream-only adapter cannot access an owner that the model does not publish.

The original model now retains only a weak reference to the provider-owned qualified writer. Binding first validates the same original document and its existing childSourceBinding. Replacement is rejected while a previous different owner is live or undrained. A retired owner is never returned; absent/nonproduction conformers return nil and reject binding. The provider remains responsible for construction, retirement and native draining. This does not turn a bare owner, first-responder resignation, pending draft or cached offset into native write/save authority.

Update only the existing model map row and append the protected586 byte-identical protocol preimage. Preserve all prior map entries and original product logic. The producer must attach its actual qualified owner at its original editor factory; until then authoring must remain read-only/refused at that boundary. Source publication is not native dispatch, atomic save, App/UI or release acceptance. Full App source and the active frozen build are unchanged by publishing this separate integration continuation.

## 2026-12-03 — FINAL02 UI01 original property-name alignment

The owner explicitly requested completion of the original Properties UI and the
UI01 audit finding. The existing row mirrors its original name column in RTL,
but AnytypeLabel receives a paragraph explicitly aligned left by the original
UIKitAnytypeText. A downstream wrapper cannot reach that private native label.

The sole original product edit is fifteen additive lines in PropertyBlockView:
apply the interface's semantic-leading alignment to that name label after each
normal/deleted configuration and when its layout direction changes. The original
40-percent name column, 12-point spacing, native values, action callbacks, fonts,
icons, property metadata, sheet and document alignment remain unchanged.
UIKitAnytypeText and AnytypeLabel are not changed globally.

The entire preimage is byte-identical at protected baseline 586c98b, original
upstream 7f4faf1 and immediate current 10ddb2d. Its immutable blob is
9d7ecfe9d35aefc2da79251283daf6e002c59ad3. The retained complete preimage and three
literal inverse hunks in `docs/validation/20261203-final02-ui01-property-name` recover every original byte. The source
map appends exactly one row; it retains all preceding rows and their evidence.

Two new original-App test methods / three parameterized cases exercise actual
PropertyBlockView, AnytypeLabel, native PropertyItemModel, value renderers and
fonts. Tests inspect the actual UILabel's paragraph and rendered glyph margins,
as well as original column geometry, tags/URL/empty/read-only fixtures, Hebrew,
English, reuse, deleted names and live direction changes. This native component
raster is a test observation, not a full application screenshot or UI acceptance.

Tests and current UI01 screenshot parity remain NOT_RUN at publication. The real
original App graph is required; no substitute markup/font/value classes or
competing component build is authorized by this entry. Physical-device, eight
language/theme/device cells, accessibility and complete Properties acceptance
remain independently open. Rollback reverses only this leaf and its new map row,
preserving all parallel UI, storage, SDK and source-evidence work.

## 2026-12-03 — FINAL02 native Torah property picker title

The original downstream TorahNativePropertyEditorView displayed the schema's
fixed Hebrew name in its navigation title even when the shared picker interface
was English. A one-line original UI hook now uses the same existing localized
SearchScope title as that shared picker. Stored property metadata and the three
native חידוש / מאמר / מחקר Type names remain byte-identical. No source/topic/word
identity, search, repository, Inspector, model or callback changes.

Protected baseline586c98, currentd012 and FINAL03 peer0eab all contain the same
complete preimage60c5d0027a257bae83d99bfa7b296ee8d966e8ed. The one-line inverse and
retained preimage are in `docs/validation/20261203-final02-property-picker-title`. Ownership coordination is recorded in
continuation comment1221151128571166; FINAL02 root authorized the narrow hook.

This reuses established localized strings rather than creating a second title
table or a test that mirrors the one-line call. Actual original native navigation
title observation and full Properties UI remain NOT_RUN. All prior test and
source evidence retains its original scope. Rollback reverses only this line and
its appended map/register evidence.

## 2026-12-03 — Original document menu entry for advanced authoring

The current owner requests FINAL02's minimal original-editor hook for FINAL04's
downstream workspace. EditorNavigationBarHelper's existing
ObjectSettingsMenuContainer.additionalMenuItems gains one native SwiftUI Button,
calling PinkhaAuthoringCoordinator.present(from:) and its localized menuTitle.
The original parent controller is weakly captured and must still be loaded in a
window. The downstream coordinator retains responsibility for current document,
account/Space, selection, pending edit and permission checks. No extra Home,
folder hierarchy, toolbar replacement, editor or persistence owner is introduced.

Source baseline blob139f54ba151cfe496daa46c09b5a2fb0400f473e is preserved by
removing only the nine added lines. Replacement blobcd4cf2eb7079fc28c7dbfb14900e65ac38e6d7c4
is recorded in existing map row108. The composed FINAL04 provider must be present
before typecheck. Compilation, actual menu presentation, VoiceOver and UIKit
acceptance remain separate pending gates. Rollback removes this one action and
reverses only its map/register record; other menu entries remain exact.

### FINAL02 prepared original factory binding preservation

The existing prepared factory now tries to attach its SAME retained owner through the downstream model seam. Source review showed that the current managed complete mount constructs a document-lifetime owner without an original RPC source binding. The hook catches only unqualifiedDispatch, retaining that original managed renderer and leaving original-RPC authoring unavailable. Every other document/owner error and the final owner validation still propagate. No additional owner, authority, flush, pending-draft acknowledgement or native capability is introduced. This is a forward source hook, not completed provider/runtime acceptance. The ordinary Heart factory remains unchanged until its existing qualified owner is supplied.


### FINAL02 coordinated authoring source composition at current provider

Compose the complete FINAL04 ec87 authoring cohort with FINAL03 shared bae1c508. The original settings-menu hook is placed only inside the existing ordinary menu; the prepared provider's settingsMenu route remains byte-identical. The shared TorahEditorSession formatter extraction is a clean three-way merge with exact inverse restoration of both complete parents. Add the original semantic-marker route only with its actual owner-bound FootnoteNavigation and snapshot dependencies. All current UI01/title, source types, provider package/native graph and earlier evidence are retained. The original qualified factory hook tolerates only missing original-RPC qualification and does not synthesize a writer. Sidebar host and folded-row companion hooks remain separate. Full App compilation, current native authoring, UI4, PDF correctness and runtime parity remain open.

## FINAL02 original native authoring host seams — 2026-12-03

- Scope: `EditorPageController.swift` adds only a weak `PinkhaAuthoringNativeHostModel?` presentation reference. `EditorPageView.swift` wraps its unchanged `EditorSwiftUIViewContainer` in the downstream `PinkhaAuthoringNativeHost` using the same `stateModel.viewController`.
- Purpose: allow FINAL04's existing sidebar to compose the original editor and original HomeWidgetsCoordinatorView with inherited per-window `Environment.pageNavigation`. These seams do not create a document, writer, storage owner, navigation object or global registry.
- Retention: all current factory, StateObject, controller, focus, MiniApps, Hanlin and lifecycle code remains. The forward 4cf merge retains the PRO02 provider changes and `onNativeEditorChange` callbacks; exact inverse-merge receipts preserve both parents.
- Dependency: the separately owned FINAL04 host type and view API from Asana story `1221151401194300` must be present in the combined candidate. The two-hook leaf alone is not a build-qualified product.
- Acceptance: original App typecheck, inline sidebar lifecycle, same-controller identity, real scrolling, per-window Home navigation, cancellation/retirement and current UI parity remain required. No native or visual PASS follows from source/merge verification.


## 2026-12-03 — FINAL02 original native disclosure action

Owner-authorized original-editor work and FINAL02 root assignment implement FINAL04 request 1221151435791620; reservation 1221151733240233 and exact API handoff 1221152280749626. Only product file: Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockViewModel.swift. Current source 8fcff34cc736edf725ac996c63d96d10dacff039; freshly checked official upstream develop 7f4faf14b1d14274564a182c223d408527ce028f. Protected586 blob 304aaa7f19f7f05e62ffe437e53c167e5cadfe62; immediate parent blob 5a2f688d3293f048e3279b7dd0bdbc252a71286c.

Internal pinkhaSetDisclosureExpanded(_:) validates the current open/handling document, existing native toggle or toggle-heading block and nonempty children. It invokes the same owned textBlockActions().toggleDropDown only when the requested state differs, then reads the original isToggled flag. Existing unsupported/captured-mutation and virtual-block refusals remain active. No configuration is rebuilt and no cursor request is consumed. The private action handler prevents a downstream-only extension from safely invoking this existing action.

FINAL04 retains ancestor traversal, current account/document/owner/window and cancellation checks, and waiting for the real rendered descendant before original revealBlock. True reports native expansion state only; it is not rendered visibility, completed navigation, a save acknowledgement or runtime acceptance.

Exact preimage and additive forward/inverse hunk are retained in docs/validation/20261203-final02-disclosure-hook. Only this existing source-map row is updated; all other rows and inherited history are preserved. Prior mapped replacement and actual current-parent blobs differ and are explicitly recorded, without requalifying inherited provider edits. Independent RTL sibling source review found no obvious Swift/action-routing issue. No SDK/App build, native test or screenshot was run. Folded/already-expanded/refused/empty/removed/non-toggle, cursor retention and cancel/rebind journeys remain NOT_RUN. Rollback removes only this additive method and its leaf metadata, preserving parallel source and evidence.

## FINAL02 original Heart keyboard lifetime and UTF-16, 2026-12-04

Owner authorization: the current PINKHA-FINAL-02 task explicitly requires original UIKit structural keyboard behavior and Hebrew/UTF-16 preservation. The parent assigned these exact original files; reservation is Asana continuation story 1221152976548391. This is an existing-task authorization, not agent self-approval.

Scope: TextBlockActionHandler ordinary Heart handleKeyboardAction; TextBlockContentView's existing native input binding lifecycle; the two original mention callbacks and the private table link-span length. The captured structural facade, original native keyboard handler/services, virtual materialization, first-fill replacement RPC, cursor/focus implementation, RTL/selection callbacks, storage and SDK pins remain intact.

A downstream adapter cannot observe the exact private configured handler identity and lifetime at these original suspension boundaries. The additive read-only binding accessor and lifetime invalidations belong to the existing content view; they neither create another input nor grant a writer capability. The actual command retains the original attributed text/range, rejects a stale input or marked composition before dispatch, and allows the same handler's first-fill block-ID rebind.

Upstream develop was read at 7f4faf14b1d14274564a182c223d408527ce028f. Exact per-file upstream, immediate preimage and postimage blobs, current-base forward/inverse patch checks and test limits are in source-proof.json. Four grammar parses passed; full App/typecheck/native dispatch and physical acceptance remain NOT_RUN. The ordinary Heart source authority handoff remains provider-owned in 1221152053579065. No native mutation already admitted by the original service is claimed to be cancellable by this guard.

Rollback: after checking the latest shared file hashes and peer footnote consumer additions, reverse only the exact recorded patch hunks. Retain all existing source-map provenance and validation entries; do not replace the whole map or a composed peer content view. No persisted schema change is involved.

Required source review follow-up to initial a3ccb5b93ca57135ff4d837adc205b6ca5b76b26: the command fence also captures and compares the original converter's native protobuf Mark set, so a same-string link, formatting or semantic-anchor change retires the earlier attributed command. Original Mark equality is retained and unordered converter iteration is ignored; no new parser or SDK source is introduced. The changed handler alone passed the additional grammar parse; runtime remains NOT_RUN.

## 2026-12-04 — UI07 original activity sheet accessibility

Current owner authorization: the user requested complete original UI, localization and VoiceOver execution; root delegated this disjoint UI07 file. This is a source milestone, not acceptance.

- Original path: `Anytype/Sources/PresentationLayer/Modules/Chat/Activity/Views/ChatActivityRunSheetView.swift`.
- Protected586c98 / current3b0111ed / official upstream7f4faf14 preimage: `09ec669f8b1c2eda62e1239ea21bd8625aa0ca96`.
- Candidate: `db9e372eea4d6b3cc435b01514392be70fd0d476`.
- Exception: three additive native SwiftUI accessibility modifiers on the original private header/Menu/statusIcon composition. A downstream wrapper cannot label the private Menu or remove only its sibling decorative status glyph without replacing the original sheet, which this change avoids.
- Original behavior retained: all rendered text/layout/styles, Menu/Copy as JSON action, activity model/controller, announcement policy, reserved metadata filtering and raw user/JSON data.
- Localization retained: Workspace blob88765ebb byte-identical to202d; all616 Hebrew keys and existing Loc.more are preserved.
- Validation: exact three-hunk full-file inverse and source catalogue/placeholder identity; runtime compiled plurals, VoiceOver, bidi and UI are NOT_RUN. Evidence: `docs/validation/20261204-final02-ui07-activity/`.
- Rollback: remove only the three documented modifier additions, restoring the exact original4375-byte file. Preserve other owners' later source changes.

### 2026-12-04 — FINAL02 original Home permission refresh

Owner-authorized scope: the existing HomeBottomNavigationPanelViewModel only. Original/protected/current preimage `fadd471e4f02e5f418df2a18cd9b5a3082be48fb`; replacement `c9c97a66726e0c803bbe63bfed3d114ef63a55a6`. The selected SpacePermissions are recomputed before the original discussion early return, and a local Optional projection of the existing all-participant publisher makes removal observable. This keeps the original Home/navigation, counter observation and creation/auth services. No new hierarchy, UI or permission model.

Original protected586c98, audited officiald857 and currentd2c0f052 source bytes match. Three literal inverse hunks restore the original. Explicit one-row append operation and evidence: `docs/validation/20261204-final02-home-permissions/`. All prior map/register history must remain. Source-only; actual mounted Home permission-transition UI and full App acceptance remain NOT_RUN. No existing assertions, capability gates or fixtures were changed.

## FINAL02 original inline footnote display — 2026-12-04

The owner explicitly authorized the smallest original renderer hooks. Four retained files carry the actual document scope and a display callback; the downstream consumer binds FINAL04's one live feed and uses the existing canonical anchor parser. Original text, markup, focus, cursor consumption, keyboard lifetime, underlines and glyph advances remain owned by Anytype. The one-line Controller attach is supplied as a separate reversible hunk for root to compose over the current Host/UI07 source.

Exact protected/current/upstream preimages, new blob/SHA256 values and reversible diffs are in `docs/validation/20261204-final02-footnote-display/source-proof.json`. Source-map operations update only three existing rows and append the previously unchanged original layout-manager row, preserving all historical evidence.

Native component R1 and R2 failures remain retained. The current geometry correction is still under the explicitly scoped UIKit run; no complete App, native feed, source ownership, VoiceOver, screenshot or physical-device acceptance is established by this source checkpoint.

The paired shared intake additionally binds the current original Controller eb3a5ca0 with exactly one reversible line (cb3a75b5). Lifecycle child a41db713 clears the weak feed and rotates binding identity on native detach; a new current-host binding is required. The actual R3 native placement receipt now records 2 methods/8 cases PASS on unchanged production6c808/test874195; historical R1/R2 failures remain. Native feed/cell/App/VoiceOver/physical acceptance is still NOT_RUN. Current166 rows become167: five existing rows receive only the declared renderer/controller/formatter changes, every other161 row is retained exactly, and the original layout-manager row is appended.

## 2026-12-09 — NEXT original Object Type selector search and selection lifetime

Current owner mandate: the user explicitly requested actual completion of the
original UIKit/Anytype Object Types, Hebrew/RTL and error/navigation behavior,
with isolated publication and existing producer ownership preserved. Root's
bounded delegation to agent-e6604d60d24c436c8a635beca4de9641 is recorded in
grant SHA256
985e66e6e67612b49cb111b930fd5c83f48a387d8f690af6946b5364712f7232
at 2026-12-09T10:34:11Z, task1221316900880314 under1221014094580415.
This is the current execution mandate, not a fabricated additional per-hunk
human approval. All prior register entries remain byte-for-byte intact.

Official anyproto/anytype-swift develop was independently read at
7f4faf14b1d14274564a182c223d408527ce028f. The isolated candidate starts at
c1376dd0b09a755fdc4112520f5bb5240039587c. Its three immediate preimages are:

| Original path | Exact preimage Git blob |
| --- | --- |
| Anytype/Sources/PresentationLayer/ObjectTypeSearch/ObjectTypeSearchViewModel.swift | 4c9f0b3fd8a14cc033a45c4a17045e1315f9d31f |
| Anytype/Sources/PresentationLayer/ObjectTypeSearch/ObjectTypeSearchView.swift | 409f4db8240ba6dbccca6fd2f2c80670e9df180c |
| Anytype/Sources/PresentationLayer/ObjectTypeSearch/ObjectTypeSearchViewModel+State.swift | 2629d31ea264108222a68528c686f9d99a34a63c |

The original VM used mutable searchText after suspension, unretained throwing
tasks and no visible read failure. Its original row installation had no
same-instance pending reservation or retired-presentation completion fence.
These private tasks and private rendered state cannot be corrected by an outer
wrapper without duplicating the original selector. The bounded change repairs
that original component directly. It does not introduce another selector,
catalog, provider, SDK writer, renderer or persistence model.

Declared changes: capture one query/Space/settings snapshot; fence each original
read phase and publish complete results/loading/error/empty; expose explicit
read retry; capture each rendered result's request ID; keep installed selection
synchronous and once-only; reserve one original library installation before its
task; suppress stale publication while keeping the admitted task uncancelled;
validate the actual returned destination Space/object ID; preserve the original
creation form through its matching mounted cover and actual dismissal; retain
the original Loc, design, seven settings profiles and accessibility IDs.
Initializer/callers, service methods, default/pin/delete implementations and
buildTypeData remain original. Only narrowly required clipboard/creation
selection guards accompany the pending operation.

Construction correction SHA256
d41733457a5031100ee2de4ebf66ff62ac617dff81ce6f272aa3fb663924515f
is binding: the actual library and Set-query callers provide no editor owner,
source binding or account/document generation. None is manufactured. Read-only
installed selection has no edit gate. The unchanged original service and any
inherited legitimate InvocationDispatchContext remain authoritative. UI
participant observations are availability only. View cancellation is not
native rollback or physical RPC drain; no cross-instance idempotency or absent
write is claimed. The read retry button never repeats WorkspaceObjectAdd.

Exactly two new canonical AnytypeTests files contain49 declared methods:
ObjectTypeSearchLifetimeTests.swift (21) and
ObjectTypeSelectionLifetimeTests.swift (28). They control the original service
protocol responses around the real original VM, with finite inherited-task
completion/cleanup; they supply no writer or native acceptance receipt.
All49, original creation15, Swift grammar/typecheck, full App, mounted cover,
Hebrew/RTL device interaction and native install acceptance are NOT_RUN in this
GCP source-only allocation. Original source provenance and full forward/inverse,
tree/body publication evidence are under
docs/validation/20261209-next-original-type-selector-r3/.

All four original creation files and15 fixtures, all other existing fixtures,
providers, WorkspaceService, original account/Space producers, SDK/Heart/
Protobuf, callers, QuickCapture/History and Authoring Coordinator remain
byte-exact and ownership-held. This entry grants no producer release.

Rollback: first compare the latest shared hashes and other owners' later
changes. Reverse only the recorded three product-file hunks to the exact
preimages above; remove only the two newly introduced fixture files and this
one appended register entry when they have no later edits. Preserve every prior
register character, every other source/evidence path and all original persisted
data. No schema or dependency change is involved.

## 2026-12-09 — original Type template operation and subscription lifetime

Owner: agent-e6604d60d24c436c8a635beca4de9641, conversation conv-255b921ab603498188a57fe1ea49dfdb. Root positively assigned these exact downstream consumer paths under task 1221335914358496, parent 1221014094580415; this entry does not release a historical producer. The implementation base is `74f21f940631f7377a28ac5e33aa5210801c256f`. The original initializer, actual BaseDocument and EditorSetModuleOutput construction, original sheet, services and template preview remain in place.

- Existing original consumer: `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/ObjectType/ObjectTypeTemplatePickerViewModel.swift`; preimage `8bf6c09d5d5bda020fe9fcd80d4cb2d613baf05f`, source postimage `d72385df5126a8f52e7ee2448f28f6ba8c928f8b`.
- Existing original view: `Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/ObjectType/ObjectTypeTemplatePickerView.swift`; preimage `f3eeb139e31e485eafdc5d6768637690dd8e7ec9`, source postimage `6ce9759845db9d67a44c3f34676a1f6f48612395`.
- New canonical fixtures: `AnytypeTests/ObjectTypeTemplateOperationLifetimeTests.swift` and `AnytypeTests/ObjectTypeTemplateSubscriptionLifetimeTests.swift`. They exercise the actual original picker through its real document/output/service/subscription protocol boundaries and controlled original call returns; they are not another production model.
- Full original bodies, exact selected upstream source, source deltas, inverse evidence, native acceptance limits and 48 case names are retained under `docs/validation/20261209-next-original-type-template-workflow-r3/`.

A wrapper cannot own the private original option callbacks, retain their captured preview/default intent, or serialize the lifetime of this existing subscription instance without duplicating the picker. The scoped consumer change reserves one mutation synchronously and checks the same actual document identity, object/space, current presentation, original canEditDetails predicate and current row before invoking the unchanged original service. Installed-template browsing remains available in a read-only type. A default change also rechecks the live original metadata before the throttled preview catches up. The reservation remains until the original async return and synchronous result callbacks finish. Disappearance suppresses stale feedback/navigation; it never cancels an admitted mutation or claims backend rollback.

The read lifetime serializes original start/observe/stop/restart. A pending start is allowed to return, its owned stop is awaited, and only then can a replacement generation start. The original details/templates publishers and ordering/default decoration/count are retained; the original permissions publisher refreshes edit availability independently. The original subscription still has its 100-result limit and Never failure channel. No empty publisher result is represented as remote-search acceptance or an invented startup error.

The existing view now binds its actual toast, accessible progress and explicit dismiss/retry failure controls, uses Hebrew/English labels with inherited layout direction, and retires its read lifetime on disappearance or structured task cancellation. It uses the unchanged original output to open the native template editor. No new EditorDocumentWriteOwner, transaction binding, account generation, child-cover token, renderer, coordinator, service, SDK, storage path, localization catalogue or project/test configuration is introduced. The separate original Coordinator default-setting behavior and actual nested-editor presentation lifetime remain outside this exception.

Validation for this delivery is source/body/ancestry verification only. All 32 operation and 16 subscription methods, Swift parse/typecheck, App/Native RPC, mounted sheet, iPad/iPhone, RTL rendering, VoiceOver and physical acceptance remain NOT_RUN. Controlled fixtures do not establish global cross-instance exclusion, exactly-once backend effects or physical RPC drain. No existing producer or fixture assertions are weakened.

Rollback must reverse only the recorded consumer deltas and remove these two exact new fixture leaves after checking current ownership and file hashes. Preserve all earlier register bytes and every other author's subsequent append, including the separate original Type-selector entry from ae7e. There is no persisted-schema migration.

Follow-up within this same scoped exception (R2, after checkpoint e21100): setup now rejects a task already cancelled before entry without retiring a presentation it never owned. A live task presented with an already closed or mismatched document retires that matching consumer presentation instead of leaving a loading state. The view's structured task also checks cancellation before calling onAppear. Current VM postimage is `a6e469c67eb24207d80c0a6bd6272ea9301766a6`; current View postimage is `cdaf90f631ba952047871cf13f44a2274955f823`. Two additional canonical subscription methods cover these entry boundaries. All 32 original operation and 16 earlier subscription method bodies remain exact; the current total is 32 + 18 = 50 App methods, all NOT_RUN. Every R1 register byte and published R1 evidence remains retained. Exact R2 deltas and final acceptance status are in the same validation directory.


## Original Type Layout picker workflow — 2026-12-09

- Consumer task: 1221324691405697, under original editor task 1221014094580415.
- Exact source allocation: a1ea14a4f4cb4d464c10aecf1636b178d88efe73c9f92013c615ebdd3d779052.
- Immutable upstream integration base: 371e34edfcc7fb66072a44a0444850750700f5f2.
- Isolated branch: codex/chatgpt-wave15-next-original-layout-picker-workflow-20261209-r3.
- Source owner: agent-e6604d60d24c436c8a635beca4de9641. Original provider, editor, Coordinator, service, SDK and historical producer ownership stays unchanged.

### Narrow original consumer exception

The existing reachable Set type header opens the original `ObjectLayoutPicker(mode: .type)` through `EditorSetViewModel`, `LayoutPickerData` and `EditorSetCoordinatorView`. Those original callers remain byte-exact. This exception changes only:

1. `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Layout/ObjectLayoutPickerViewModel.swift`.
2. `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Layout/ObjectLayoutPicker.swift`.
3. New canonical `AnytypeTests/ObjectLayoutPickerOperationLifetimeTests.swift`.
4. New canonical `AnytypeTests/ObjectLayoutPickerSubscriptionLifetimeTests.swift`.

The original lazy OpenedDocumentsProvider and original DetailsService protocols remain the production dependencies. Internal constructor injection lets component fixtures exercise these same protocol boundaries; it does not add a product provider, writer, editor or renderer. The existing provider's object-ID cache and asynchronous open behavior are retained. A returned document with a different actual Space cannot qualify this consumer. No account owner or document Binding is invented.

A selection synchronously reserves this consumer's single mutation until the real original async service returns and its completion callbacks finish. The type payload remains exactly one `recommendedLayout(layout.rawValue)` bundled detail for the captured original object ID. Admission, deferred service entry and UI completion validate the matching presentation, actual document identity, object/Space/details identity, opened handling mode, type/layout eligibility and live `canEditDetails`. The unchanged existing `.object` API retains its original `setLayout` route and `canChangeLayout`; this change adds no object-mode presenter.

Disappearing or cancelling a reader retires that matching observation but does not cancel an admitted mutation or close the provider-owned document. An old result cannot dismiss, haptically affect or display an error in a replacement presentation. Original successful service analytics are retained. A matching successful return dismisses the original sheet; a matching failure displays the original error and offers explicit retry after live revalidation. Selection stays authoritative to original document details, with no optimistic document mutation, automatic retry, rollback or post-relaunch guarantee.

The original sync publisher refreshes both details and permission-only changes. Read-only selection remains visible. Original four editor layouts, rows, icons and titles remain. Added pending, unavailable, read-only, failure, retry and Close states use native app styles, Hebrew/English strings, inherited layout direction and accessibility identifiers.

### Preservation and acceptance

All 147,488 bytes preceding this append, including prior Type Selector and Template exceptions, are preserved. The 151-source cumulative base ledger and the 18 original construction/provider/service/permission contracts remain unchanged. No project, test target, package, dependency, SDK, storage, Heart, editor, Coordinator or existing fixture changes are authorized.

The two new canonical fixtures contain 58 actual test methods: 35 operation cases and 23 subscription cases. They cover suspended original returns, exact payloads, duplicate and reentrant callbacks, permission/identity/Space/eligibility fences, explicit errors and retry, reader cancellation, repeated presentation and provider-document preservation. Fixture doubles are bounded protocol controls, not native acceptance.

All 58 fixtures, Swift parsing/typechecking, mounted UI, Hebrew/RTL appearance, accessibility, native RPC, device, persistence/reopen and TestFlight acceptance remain **NOT_RUN** in this source-only delivery. Original provider open failures have no error-valued publisher here; this consumer neither fabricates an open receipt nor repairs that held producer lifecycle. Publication proof and complete inventories are under `docs/validation/20261209-next-original-layout-picker-workflow-r3/`.


## 2026-12-09 — Original Status/Tags consumer workflow and child lifetime

- Authorization: explicit Pinkha execution instruction and exact Root nine-path allocation for task [1221359189976854](https://app.asana.com/0/1219604672449660/1221359189976854), bound to commit `3c4e290d60d0805402ce32e484008fdadff0453e` and tree `e64ab2e544c31f3859b9bb0c5e8e2c294196d693`.
- Implementer: actual agent e6604d60d24c436c8a635beca4de9641, run chat-5ffd8605bd054ec092acbe84f5f2d7b9, conversation conv-255b921ab603498188a57fe1ea49dfdb.
- Original upstream comparison: all six preimages exactly match anyproto/anytype-swift at `7f4faf14b1d14274564a182c223d408527ce028f`; no alternate producer, editor or SDK is introduced.
- Exact production exception:
  1. `Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Select/SelectPropertyListViewModel.swift`
  2. `Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Select/SelectPropertyListView.swift`
  3. `Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Select/Coordinator/SelectPropertyListCoordinatorViewModel.swift`
  4. `Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Select/Coordinator/SelectPropertyListCoordinatorView.swift`
  5. `Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/PropertyOptionSettings/PropertyOptionSettingsViewModel.swift`
  6. `Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/PropertyOptionSettings/PropertyOptionSettingsView.swift`
- Exact new original-target fixture paths:
  1. `AnytypeTests/SelectPropertyListOperationLifetimeTests.swift`
  2. `AnytypeTests/SelectPropertyListSubscriptionLifetimeTests.swift`
  3. `AnytypeTests/PropertyOptionSettingsOperationLifetimeTests.swift`

The original list, row styles, tag/status colors, selected-options model, PropertiesService methods, native IDs, container, sheets and full-screen delete cover remain in use. The six consumers now reserve one original parent/child mutation synchronously, retain its non-cancelled task through the original method's return and callback, and capture the exact submitted scope, option, text and color. Matching child UUID/configuration, actual onDismiss, native method return and the same visible parent's current read are all required before a create/delete continuation. A requested parent dismissal blocks a further write before actual disappearance.

Search uses the same original method and exact query/key/Space, with per-request and per-invocation guards. Loading, a failed read and a successful empty catalog are separate. A read-only search retry does not reset mutation uncertainty. Original selected-ID emissions reproject current rows, including readonly selections and multi-selection order. Only the consumer's owned Combine subscription is retired; replacement waits for its cleanup and queued old deliveries are fenced.

The existing producers may update selected IDs optimistically and may suppress creation failures into a nil native ID. These contracts are unchanged. A thrown, missing-ID or partial-write outcome remains explicitly unconfirmed and blocks further writes in this same workflow. No guessed rollback, automatic toggle retry, title/color deduplication, duplicate creation or authoritative-recovery claim is added. The exact native ID returned by creation is retained even if its child presentation retires. Neither a new presentation UUID nor a search/publisher refresh proves durable state.

Permissions are the original provided consumer snapshot, checked against the retained original model configuration. No new account authority, BaseDocument binding, native WriteOwner, global cross-window lock, CAS token or revision fence is fabricated. Original native authorization, writer ordering and producer recovery remain with their original owners. Research's independent producer-recovery proposal is not an implemented API consumed by this exception.

Validation: 76 genuine App test methods are added in the three specified files (24 parent operation, 22 search/subscription, 30 child/presentation cases). They use suspended original protocol methods and explicit component lifecycle events. All Swift compilation, App execution, native transport, mounted iPhone/iPad/RTL, persistence and reopened-document acceptance are NOT_RUN here. Source body, forward/reverse and Git integrity checks do not satisfy these runtime gates. Task and parent remain OPEN.

The complete 152,137-byte preceding register prefix (SHA256 f71d43e9fce84651349d72b5cb2b8aa8043be54c2d393562a174dd2e223956d4), all 26 protected contracts, prior fixtures, project configuration, provider/SDK and original producer files are preserved. Public-safe source provenance and acceptance limits are under `docs/validation/20261209-next-original-status-tag-workflow-r3/`.


## 2026-12-09 — Original Status/Tags reader admission correction R4

- Original author: agent e6604d60d24c436c8a635beca4de9641, run chat-5ffd8605bd054ec092acbe84f5f2d7b9, conversation conv-255b921ab603498188a57fe1ea49dfdb.
- Positive exact allocation: task [1221359189976854](https://app.asana.com/0/1219604672449660/1221359189976854), Root grant SHA256 `26367277b941deb0f7b8563b6e4458282f179539127f3e55e9c31eb99bde4ac9`, fixed original final `864f002b5379e6fad75b11856c087f4d4c9f5cc3`.
- Independent original finding: `STATUS-TAG-READER-ADMISSION-01`, peer `b9c159e2cd377a022405312beeb62cf65899310ef6036bbeec19b7c699f43099`. The frozen R3 delivery and its historical verdict remain preserved.
- Exact production correction: `Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Select/SelectPropertyListViewModel.swift`.
- Exact regression extension: `AnytypeTests/SelectPropertyListSubscriptionLifetimeTests.swift`.

Two uncancelled starts sharing one readerID could both await the same retiring owner, then install independent subscriptions. Existing callback identity checks prevented a stale display update but did not close the overwritten subscription. The original consumer now claims a unique start identity before its first suspension, rechecks that identity after the genuine previous-owner completion, and clears it only when still owned. Actual disappearance invalidates a pending admission. Original subscription cancellation, owner-finish waiting, parent/configuration fences, search, retained uncancelled writes and sticky uncertainty remain unchanged.

Three genuine regression methods extend the existing fixture file. They drive the real ViewModel and existing original-protocol publisher/counters, require observation of the actual retired-R0/pending-owner window, check one surviving subscription and complete disappearance drainage without cancelling an orphan to obtain success, and cover queued values, cancelled superseded starts and a replaced parent identity. Task priorities arrange an attempt; they are not accepted as proof that overlap happened. If the required overlap is not observed, the fixture fails. Emergency cancellation runs only after the result for cleanup.

All original 76 methods and assertions remain exact; the three new methods bring the source cohort to 79 genuine App methods. All Swift compilation, XCTest/App execution, mounted UI/RTL/device, native transport and durability gates remain NOT_RUN in this source-only correction. Independent successor peer acceptance is pending. No producer recovery, alternate model, SDK ownership or runtime claim is introduced.

The complete preceding 156,977-byte register body (SHA256 `628adeb3a32d0cd54824a2dfd0e25299caac8e846672b9e1ef2c27729ce3977f`), seven other Status source/fixture bodies, 26 protected contracts and the original 158 shared product bodies remain preserved. Evidence is under `docs/validation/20261209-next-status-tag-reader-admission-r4/`. Task and parent remain OPEN.


## Original saved-source Study comparison and return — 2026-12-09

- Consumer child: 1221363406064673 under original Study 1221205778055067; IDEA09 1219882510891343 and IDEA01 1219881052325191.
- Exact four-file source grant: 36043c207c438f810fdace9fa71a975f6002dcf62947554830c36bf6ec157bdc; canonical msg-7a5b40c9810e45b3aa61d8263969ad99.
- Original writer: agent-30674a23edc04dc3b3771c6d255c64dd. Root explicitly returns its two held Study consumers to this original Research writer for this successor.
- Immutable integration preimage: 3c4e290d60d0805402ce32e484008fdadff0453e, tree e64ab2e544c31f3859b9bb0c5e8e2c294196d693.
- Isolated branch: codex/chatgpt-wave15-next-original-study-comparison-20261209-r1.

### Exact original consumer changes

This exception extends only the original PinkhaResearchSourceStudy.swift and PinkhaResearchSourceStudyView.swift, and adds PinkhaResearchSourceStudyComparisonTests.swift under the original PinkhaKitTests/Authoring/Research directory and AnytypeTests/PinkhaResearchSourceStudyComparisonSessionTests.swift. No existing fixture, provider, Workspace, renderer, Coordinator, editor, SDK or persistent format changes.

A current saved card can choose another collected capture. The old card loses authority synchronously. Choices keep original UUIDs, order, repetitions, full capture payloads, editions and link-only records. Search affects the visible list only; the complete original group remains the read witness. The two original captures are passed unchanged to PinkhaSourceComparisonView with its existing read-only defaults.

The Study owns the child comparison through its actual matching dismissal. Ordinary dismissal performs a fresh original authorized group read, validates the complete current Input and creates a new card for the recorded origin UUID/index. A nil presentation binding alone does not authorize return. Failed reads leave an explicit error and an explicit fresh Return action; a previous card is not revived.

The unchanged renderer alone validates its actual pane/document/segment and supplies its exact reader selection. The consumer retains that selection with the current child identity. Only matching dismissal, a new full-group read, cancellation/generation fences and the final existing Workspace/parent admission can consume it once and call the original openSource closure. Parent close/replacement, denied reads and changed hidden input suppress late completion or error. Cancellation fences publication and does not claim physical provider drain. No automatic reader or mutation retry is added.

Production read/navigation injection is confined to this new transient consumer boundary and is wired to original Workspace checks. The App fixtures use the same actual comparison consumer with controlled reads and Core state; they construct no production Editor owner or replacement provider.

### Preservation, fixtures and limits

The complete 152,137-byte original register prefix (SHA256 f71d43e9fce84651349d72b5cb2b8aa8043be54c2d393562a174dd2e223956d4) remains exact. All 27 original Study/Navigation fixture bodies and all original full-group, raw UTF8, native owner, captured edition and reader contracts remain unchanged.

There are 16 genuine new Core methods and 16 genuine new App consumer methods. They cover complete pair payloads, hidden/link-only witnesses, raw UTF8 differences, same-reference editions/repeats, missing edition refusal, actual matching dismissal, suspended reads, cancellation, replacement, explicit failed return and one-use reader handoff. Held fixture reads are released and returned Tasks are joined. Larger fixture size is not a measured performance claim.

The focused successor has 43 Core methods (27 retained +16 new) and 16 new App methods; Swift parsing/typechecking, Native, mounted sheets, VoiceOver/RTL, device and performance acceptance are NOT_RUN. Canonical Package/PBX/test-plan/scheme files are unchanged. Root's frozen Source432/Core471 and source158 acceptance are separate historical inputs and are not changed by this branch.

Complete inverse, protected-input hashes, source inventories and immutable readback are under docs/validation/20261209-next-source-study-comparison/. Rollback must reverse only these exact two original consumer deltas and remove the two new fixture leaves after fresh ownership/hash checks; preserve every prior register byte and any later append. No schema migration or stored-data repair is involved.

## 2026-12-09 — Original TopicDocuments multiple-source connection evidence

- Original owner: Research agent-30674a23edc04dc3b3771c6d255c64dd / chat-b7578f4c020e43849da5337f9fd906ab.
- Original parent task: 1221282218947635. Exact implementation child: 1221345790064255.
- Positive Root grant: EXACT_FOUR_FILE_ORIGINAL_TOPIC_DOCUMENT_OVERLAP_IMPLEMENTATION_GRANT_R1.json, SHA256 ba380e9b80382f54a012310fb6d3b13539e31fd057606985937b25ce0f008f5d.
- Immutable base: 3c4e290d60d0805402ce32e484008fdadff0453e; isolated branch codex/chatgpt-wave15-next-original-topic-document-overlap-20261209-r1.
- Fresh official upstream reference: 7f4faf14b1d14274564a182c223d408527ce028f. This is a downstream original Research consumer continuation, with no official upstream implementation edit.
- Exact production paths: Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchTopicDocuments.swift and Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchTopicDocumentsView.swift.
- New genuine fixtures: Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicDocumentOverlapTests.swift and AnytypeTests/PinkhaResearchTopicDocumentOverlapPresentationTests.swift.
- The existing accepted union now presents observed links across any two or more selected raw-byte provider/reference identities. Repeated captures and editions count once as a source, while every capture, full snapshot, coverage, limitation and original target remains retained.
- The original query and exact-capture filters affect presentation only. Missing reads remain distinct from accepted empty results. No atomic, complete-corpus, freshness, persistence, performance or unlink claim is added.
- Original read sequencing, retry/cancellation, full capture validation, all fourteen target fields and fresh authorized open route remain preserved. Workspace, provider, SDK, Editor, Coordinator, original BoardProjection and all other producer ownership stay held.
- The original twenty TopicDocuments/filter methods, including the accepted UTF8 RHS repair, are unchanged. New Core16 and App16 are source fixtures only; Swift, Native, mounted App, RTL, device and performance gates are NOT_RUN.
- The existing register prefix is preserved byte-for-byte. No change to Root's frozen source432/Core471 controls or another isolated product branch is made.

## 2026-12-09 — Original Date property calendar consumer lifetime (e660 R3)

- Owner: agent-e6604d60d24c436c8a635beca4de9641, run chat-5ffd8605bd054ec092acbe84f5f2d7b9, conversation conv-255b921ab603498188a57fe1ea49dfdb.
- Exact implementation task: 1221363436529727, under original Editor MASTER 1221014094580415; task remains OPEN.
- Positive allocation: original Calendar six-file grant SHA256 341ad0ffcec21dfea59339b85df627ebe8aab779b8823b0fb13e894df2d18365, allocated 2026-12-09 18:56:48 UTC. This is an explicit downstream consumer allocation, not an inferred release of original producer ownership.
- Source base: 3c4e290d60d0805402ce32e484008fdadff0453e. The four original Calendar consumer bodies were also read in official anyproto/anytype-swift develop at 7f4faf14b1d14274564a182c223d408527ce028f and matched byte for byte before this exception.
- Exact original paths: PropertyCalendarView.swift, PropertyCalendarViewModel.swift, Coordinator/PropertyCalendarCoordinatorView.swift and Coordinator/PropertyCalendarCoordinatorViewModel.swift under Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Date/.
- New genuine fixtures: AnytypeTests/PropertyCalendarOperationLifetimeTests.swift and AnytypeTests/PropertyCalendarPresentationLifetimeTests.swift. The existing original AnytypeTests target is retained; no project or dependency change.

Why the exception is needed: the original date consumer launched an unretained throwing mutation, allowed another operation before completion, dismissed clear immediately, and had no visible uncertainty handling. Its date child used an unqualified sheet binding without an exact held cover lifetime.

This exception reserves a single original PropertiesService request synchronously, captures its exact object/property/Space/date context, and retains its uncancelled Task until the actual async return. It preserves the original trimTime/epoch-number selection and numeric-zero clear payload. The original task-local invocation, services, data store, event handling and native permissions are unchanged. An analytics metadata lookup failure after the service return is not reported as a native-write failure.

The displayed draft, incoming optional date and last completed API request are distinct. A thrown mutation leaves an explicit unconfirmed outcome and blocks further writes in that workflow. No speculative rollback, automatic replay, authoritative reload, CAS, disk flush, sync acknowledgement or durable-save assertion is introduced. Appearance and the original date screen cannot reset uncertainty.

The original CalendarView and DateCoordinatorView remain the actual rendered components. The CalendarView's retained state is realigned with an explicit consumer identity after a denied callback; callbacks from replaced original calendar instances are fenced. The date child keeps its actual identity after the binding becomes nil and releases the cover only on matching onDismiss. If the parent actually disappeared, a real matching parent appearance is required. Readonly date navigation is not conditioned on edit permission. A replaced object/Space/property/editability context retires the old consumer, without inventing a native or editor owner.

All 30 protected original contracts and the additional PropertyDetailsStorageProtocol body remain unchanged, as do all 158 prior delivered source bodies and every existing project/SDK/provider/fixture entry outside this exception. Original creation/catalog/cache/native/image and DateCoordinator providers retain their ownership.

Source proof, whole forward/reverse changes, fixture inventory and immutable publication readbacks are recorded under docs/validation/20261209-next-original-calendar-property-workflow-r3/. All 54 newly written App methods, Swift compilation, Native, mounted Calendar/sheet behavior, Hebrew/RTL rendering, iPad/iPhone and persistence/reopen acceptance are NOT_RUN in this GCP-only delivery. Original acceptance owners must execute those gates before product completion is claimed.


## Original collected-group shared-question study — 2026-12-09

Task: 1221344209978995; original parent 1221287165818597. This is the authorized
Research consumer continuation from 3c4e290d60d0805402ce32e484008fdadff0453e.

The two original TopicQuestions consumers now let the user choose two or more
distinct raw-byte provider/reference identities, inspect the retained captures
and exact link scopes, and study only the questions with observed links to all
selected sources. Repeated editions count once for selection; their full UUIDs,
ordinals, payloads and per-capture unavailable-link counts remain preserved.

The original complete Input, canonical record witness, batching, fresh authorized
reread, once-only action and QuestionStudy session/acknowledgement/dismissal
protocols are unchanged. An absent observed link is not a negative relationship
proof, and the captured Study membership is not a live subscription to links.
Workspace, providers, SourceQuestions, BoardProjection, SDK and editor/Coordinator
producers are not changed by this isolated continuation.

Exact product paths:
- Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchTopicQuestions.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchTopicQuestionsView.swift
- Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionOverlapTests.swift
- AnytypeTests/PinkhaResearchTopicQuestionOverlapPresentationTests.swift

All 40 existing TopicQuestions/filter/study/batching methods remain byte-exact.
The 16 new Core and 16 new App methods exercise the real projection and the
presentation consumed by the live View. No Swift, App, Native, mounted UI, RTL,
device, timing or memory acceptance has been executed for this feature.
Full source/inverse/target evidence: docs/validation/20261209-next-topic-question-overlap/.


## PINKHA-NEXT e660 — original Home creation workflow R3 (2026-12-09)

- Exact consumer allocation: Root grant 14b36b4e29496fc656c038a083cf0fbf5b607496b185b7e458786a2f40d39b05; implementation task 1221368026935587 under original UI MASTER 1221014094580415.
- Actual author: agent-e6604d60d24c436c8a635beca4de9641; run chat-5ffd8605bd054ec092acbe84f5f2d7b9; conversation conv-255b921ab603498188a57fe1ea49dfdb.
- Fixed original source: 3c4e290d60d0805402ce32e484008fdadff0453e / e64ab2e544c31f3859b9bb0c5e8e2c294196d693. The complete preceding 152,137-byte register body is retained unchanged.
- Scope: only HomepageCreatePickerViewModel.swift, HomepageCreatePickerView.swift, HomeWidgetsCoordinatorViewModel.swift and HomeWidgetsCoordinatorView.swift; two NEW canonical AnytypeTests fixtures. The existing Home, Space-loading owner, controls, service protocols, native implementation, authentication, original PageNavigation body and unrelated coordinator outputs remain original.
- Original defect addressed: caller/UI lifetimes do not by themselves represent the admitted create-object plus set-homepage operation. A post-creation failure can expose no created ID; a late result can outlive the particular sheet, account/Space observation or parent visibility.
- Original child now admits once before suspension, captures the chosen original option and Space, retains an inherited-context original service task without UI cancellation, records its typed return separately from publication, and preserves the original AsyncStandardButtonGroup/spinner/error toast. Post-admission throws remain visibly uncertain and block another create or set-Widgets. Closing that notice only closes the UI; it never fabricates .later, rollback, a created ID or native recovery.
- Original parent now owns the actual creation-sheet identity through matching onDismiss. Real parent visibility and current original participant/state correspondence are required before the unchanged navigation body runs once. The original full participant snapshot observes removal; a unique reader-start token is reserved before the prior owned UI reader drains, preventing overlapping replacements from orphaning a subscription. Original providers and admitted writes are never cancelled by that reader.
- The initial original gates are preserved: .home, original canSetHomepage/owner permission, non-one-to-one Space and raw empty homepage. The same live coordinator retains the attempted/uncertain barrier through simple child dismissal or reappearance. Original real callbacks replace neither the native owner nor SDK admission.
- The producer's createHomepage API may create an object before setHomepage fails and return no ID. No outcome query, idempotence, journal, CAS, rollback or cross-relaunch recovery contract is introduced. Reopening a picker or observing a cached empty homepage does not qualify recovery. That original producer gap remains OPEN.
- New genuine fixtures: HomepageCreateOperationLifetimeTests.swift (33 methods) and HomeWidgetsHomepagePresentationLifetimeTests.swift (40 methods). They use the actual production view models, original protocol boundaries, finite controlled responses, real callback order and subscription counters. All prior fixtures, Xcode project, synchronized test target and test plans remain unchanged.
- Acceptance: source and preservation evidence only. All 73 App tests, Swift/Native execution, mounted sheet order, Hebrew/RTL, iPhone/iPad and persistence/cold-reopen acceptance are NOT_RUN. No service return is represented as durable storage acknowledgement. Independent semantic peer and original native product acceptance remain required.
- Delivery: isolated normal branch codex/chatgpt-wave15-next-original-homepage-creation-workflow-20261209-r3 and docs/validation/20261209-next-original-homepage-creation-workflow/. No shared candidate, original producer branch or historical ownership release is part of this exception.


## Original IDEA09 difference review — Research continuation (2026-12-09)

- Original author: agent-30674a23edc04dc3b3771c6d255c64dd / chat-b7578f4c020e43849da5337f9fd906ab. Own OPEN task1221353915594972 under original1221180249548307.
- Positive exact Root grant46db6a5ff02de0526cceaf612a3c62135d1e9fafab5afd6453c0bf173833acb3; canonicalmsg-5b9761264f27445a9818cabe55ab0f35. This is the original positively transferred consumer continuation, not release of another producer.
- Base b0ec8276ad8103c1b53b7a50d2012dc0b55d65f6 / tree654594c2519372c8dd52e0b52583aa5d266c4115. Official anyproto/anytype-swift develop was read as7f4faf14b1d14274564a182c223d408527ce028f.
- Existing downstream consumers: Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaSourceComparisonDifferences.swift and Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonView.swift.
- New genuine fixtures: Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonDifferenceReviewTests.swift and AnytypeTests/PinkhaSourceComparisonDifferenceReviewPresentationTests.swift.
- Adds actual accepted-difference review, direct choice, Previous/Next, query over both changed texts and references, complete paired text, and the unchanged original reader route. Current Pair plus complete original DTO witnesses and presentation/filter generations protect each explicit action.
- Preserves the original difference admission and exact text-run algorithm, original14 Core methods, current Study543ce lineage, Pane/Find/Alignment/model/reader/insertion/renderer/provider/SDK ownership, and all four target configuration bodies. No producer or upstream source change.
- Own normal branch: codex/chatgpt-wave15-next-original-source-difference-review-20261209-r1. Evidence: docs/validation/20261209-next-source-difference-review/.
- Source-only proof: whole6+14 inverses; new16 Core and16 App methods. All Swift/Core/App/Native/provider/mounted/RTL/device/performance outcomes remain NOT_RUN. No retry, persistence or permission guarantee is introduced.


## 2026-12-09 — Original Object/File property consumer workflow (R3)

Authority: exact downstream consumer allocation ca61672420e6197401dabdb6e543413d1c5ab601898fa79eac0ef88fd06d2c10, original-editor child 1221361969631409. Author: agent-e6604d60d24c436c8a635beca4de9641, run chat-5ffd8605bd054ec092acbe84f5f2d7b9. Immutable source base cce4cac36532847da827847cc10e5f905af1de13; append after the complete 176654-byte existing register. This is a new explicit consumer allocation, not release of an original producer or editor.

### Why this upstream exception is necessary

The original Object/File selector discarded search/write failures and allowed asynchronous actions to outlive their UI without a retained result or matching confirmation lifetime. The original selected-options producer publishes optimistic IDs before its throwing service return. A duplicate can return an object ID before linking it fails; an archive can return before unlinking fails. These partial outcomes cannot be represented honestly by a silently dismissed picker, a successful-looking optimistic checkbox, or automatic retry.

### Exact original consumer boundary

Only these original files change:

- Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Object/ObjectPropertyListViewModel.swift
- Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Object/ObjectPropertyListView.swift
- Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Object/Coordinator/ObjectPropertyListCoordinatorViewModel.swift
- Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Object/Coordinator/ObjectPropertyListCoordinatorView.swift

The new genuine original-target fixtures are AnytypeTests/ObjectPropertyListSearchLifetimeTests.swift, AnytypeTests/ObjectPropertyListOperationLifetimeTests.swift and AnytypeTests/ObjectPropertyListConfirmationLifetimeTests.swift. No other production, provider, service, model, SDK, DI, scheme, project, original fixture or editor body changes.

The existing ObjectPropertyListData, interactors, PropertyValueCoordinator callers and ObjectActions/Properties services remain the production route. Existing initializer callers and parameterless subscription/search methods remain supported. Per-instance original protocol parameters allow genuine VM tests; production defaults retain the original concrete model and injected service.

### Resulting behavior

A current incoming-input value and raw UTF-8 object/Space/relation/filter/readonly-row correspondence prevent a retained State instance from silently using a different caller context. This value is not a native account owner, editor lease, Invocation binding or authority to dispatch. Readonly resolved backlink rows and original normal-versus-object ScreenData routes remain unchanged.

One selected-options reader owns its actual publisher subscription. A unique start claim is acquired before waiting for the previous reader to finish, so overlapping replacements cannot both install. Search uses one captured query and selected-ID snapshot, checks correspondence after both original awaits, preserves the last qualified rows on failure and provides explicit search retry. Empty/ambiguous search identifiers are reported rather than silently discarded.

One operation is admitted synchronously. Its retained, non-detached task inherits the original caller context and is never cancelled by disappearance. The complete original archive-then-unlink and duplicate-then-select operations finish through their actual service returns. A returned copy ID or archive stage is retained when the subsequent step fails. Any thrown outcome, including CancellationError, blocks further mutation in this workflow and hides an unconfirmed selection indicator. Read retry, optimistic publication and sheet dismissal do not clear that uncertainty.

The original destructive confirmation is correlated by its actual UUID. Buttons must come from the matching visible child; setting its binding to nil is only a dismissal request. Its retained record ends on the matching original onDismiss. UI continuation additionally waits for the actual parent and consumer to be visible; explicit retirement suppresses an old close or row removal. Readonly inspection does not acquire an edit gate. Notices and accessibility text include Hebrew and use the existing leading-aligned layout.

### Validation and remaining owner boundaries

There are 69 authored original App-target methods: 20 search/reader, 27 operation and 22 confirmation/lifetime cases. They exercise actual consumer VMs/coordinator methods and existing protocol publishers/controlled awaits. They require real overlap and assert zero active subscriptions, returned reader invocations and drained controlled operations before emergency cleanup. Source conservation verifies complete forward/reverse body reconstruction, 34 untouched original contracts and unchanged target membership.

All 69 App methods, Swift compilation, mounted UI, keyboard, RTL, iPad/iPhone, storage/reopen, native authorization and Native acceptance are NOT_RUN in this GCP-only lane. Source integrity is not runtime acceptance. No historical checker is replayed and no gate is weakened.

The held original producer has no implemented authoritative rollback/reload or create-idempotence contract. A new coordinator or a reopened application is not proof of recovery; durable cross-session recovery remains OPEN with its original owners. Native service return is not a separate durable storage or sync acknowledgment. This exception does not implement or claim either contract.

## 2026-12-09 — Original Object/File rendered-delete correspondence correction

Owner: agent-e6604d60d24c436c8a635beca4de9641 / chat-5ffd8605bd054ec092acbe84f5f2d7b9. Task: 1221361969631409. Positive exact correction grant: d886cfb07b1e771dc840eb2f13222c62e1072df6572a28d200d4dbbc70849d10.

Historical source d20ec5deefdd0083f97e69c1a4335dcd7afb8ab8 and final f995c51d21af5480783709025d27526b6206184b remain intact. The independent source peer identified a retained-index defect: a delete callback from rendered [A,B] could resolve index 0 against a later qualified [B,A] result. This is a source counterexample; no runtime reproduction or acceptance is claimed. The historical SOURCE_BLOCKED verdict is retained.

This normal corrective successor changes only:
- ObjectPropertyListViewModel.swift: an immutable value snapshot of the rendered options, full option equality, raw object/Space identifiers, actual SearchKey/presentation and consumer availability. The complete snapshot is checked before interpreting an IndexSet or reserving confirmation. Existing option-specific restrictions, original permission/uncertainty guards and native mutation routes remain unchanged.
- ObjectPropertyListView.swift: one snapshot is captured when constructing the list; both ForEach and its retained onDelete closure use that value. The snapshot is not reconstructed inside the callback.
- ObjectPropertyListOperationLifetimeTests.swift: seven additional real-VM retained-callback regressions cover reordered rows, replacement under the same SearchKey, changed row contents, changed query, a new presentation, exact current target archive/unlink, and readonly inspection.

The immediate-call compatibility overload is retained for original synchronous callers and existing fixtures. The actual UI uses the explicit captured-snapshot overload. A stale callback displays a list-changed message and issues no confirmation or mutation; the user must choose a current row. No rollback, authoritative refresh, safe write retry or cross-session producer recovery is invented.

All 69 existing fixture method bodies, the other four Swift bodies, all 34 original contracts, original target/configuration and the complete 182279-byte register prefix are preserved. There are now 76 authored App methods (20 search +34 operation +22 confirmation), all NOT_RUN. Swift compilation, mounted UI, devices, storage/reopen and Native acceptance remain NOT_RUN. Independent source clearance requires review of the exact corrective postimages; it is not product acceptance.


## Original ExcerptFind result selection and comparison — Research continuation (2026-12-09)

- Original author: agent-30674a23edc04dc3b3771c6d255c64dd / chat-b7578f4c020e43849da5337f9fd906ab. Own OPEN child1221363531770572 under original same-author1221210479402423.
- Positive exact Root grant202032a2962d721c1cb9c6d5c32a8c3a229be4ca0b7e14cc6319fffce9ef3286; canonicalmsg-536605f008564becb01207631880066e. Base7fd48689cea98b1c14ec583ab281c23a964d7eb2/tree4574a0de288001ad7a6533d554ad2e6cb4c37a0c.
- Exactly two existing downstream consumers: Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchExcerptFind.swift and Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchExcerptFindView.swift. Two new genuine fixtures: PinkhaResearchExcerptFindComparisonTests.swift under original PinkhaKitTests/Authoring/Research, and AnytypeTests/PinkhaResearchExcerptFindComparisonPresentationTests.swift.
- Adds a live navigator over the actual bounded retained-text matches, direct occurrence choice, comparison of distinct matching capture UUIDs through unchanged current ComparisonView, exact-origin return, and consumed-once original reader handoff after matching actual child dismissal and a fresh original full-group read.
- The full original search worker/value, raw query and locale identity, original UTF16 ranges, capture/occurrence/group ordinals, truthful4096/observed-extra-hit limit and all ten original test methods remain exact. Nonmatching, hidden, saved-empty and link-only members remain in the complete authority witness.
- Full captured payloads, editions, licenses and unknown metadata pass unchanged to the original renderer. A saved-text match range is not provider positioning or native editor focus. No provider, Workspace/model, renderer, Pane/Find/Alignment/insertion, original Study, SDK, target or dependency change.
- The actual View consumes the new production presentation/read boundary. New16 Core and16 App methods cover real state transitions, suspended-read replacement/cancel/close, full witnesses, actual dismissals and exact one-use reader outcomes with finite task cleanup.
- All new Swift/Core/App/Native/mounted/RTL/device/provider/performance outcomes remain NOT_RUN. Canceling a UI read task does not claim that an original provider operation has drained. Existing historical original Core10 acceptance is retained separately and does not qualify this successor.
- Own normal branch: codex/chatgpt-wave15-next-original-excerpt-find-comparison-20261209-r1. Source/inverse/fixture/target evidence: docs/validation/20261209-next-original-excerpt-find-comparison-r1/. Complete preceding178710B register remains unchanged.

## 2026-12-09 — e660 original template application consumer lifetime (R3)

Authority: explicit original six-path consumer allocation under Asana child
1221363547422849 and editor parent 1221014094580415. Base is the immutable
7fd48689cea98b1c14ec583ab281c23a964d7eb2 original R23 integration. This entry
appends to the complete 178,710-byte register prefix; no earlier entry is removed
or reinterpreted as an ownership release.

### Exact consumer exception

Only TemplatePickerViewModel.swift, TemplatePickerView.swift and
TemplatesCoordinator.swift in the original ObjectCreationSettings presentation
flow are changed. Three canonical AnytypeTests files cover selection, apply and
presentation lifetime. The original embedded EditorPageCoordinatorView,
EditorPageObject(usecase: .embedded, showHeader: false), selection-options
construction, original TabView and ObjectSettingsMenuContainer are retained.
There is no replacement template editor, provider, SDK, native owner, write
binding or prepared-editor route.

Selection uses raw UTF-8 template and Space identity. Original initial default
selection is preserved; later reorder does not retarget a selected page, and a
removed choice requires an explicit current choice. Rendered source records,
duplicate identities, Space and target type are checked before accepting the
existing producer's publication. Retained page/apply callbacks carry the original
visible reader/catalog correspondence rather than an old integer index.

The original subscription start/consume/stop is serial. A unique replacement
claim is established before suspension, and a replacement waits for the previous
retained owner's actual stop return. Cancelling the UI waiter retires only its
Combine consumption; it never cancels the native start/stop owner or stops a
different producer/session. The producer still swallows its own errors and may
publish an initial empty list. Loading, empty/unavailable and ended-reader states
do not claim authoritative catalog recovery or expose a fabricated error.

The actual original BaseDocument supplied to the document overload is retained
for an admitted application. Current isOpened, document identity, raw object,
Space, type and original permissions.canApplyTemplates are rechecked. Data-only
type inspection stays available without an edit gate. Data-only object mode
does not manufacture a document or native authority. EditorRouter's original
rejectPrepared("showTemplatesPicker") and its owner/service dependencies remain
unchanged.

Application reserves once before the original non-detached Task. A UI departure
does not cancel an admitted original ObjectActionsService.applyTemplate call.
Its return is a consumer completion boundary, not durable storage or sync
acknowledgment. Any throw, including CancellationError, is an uncertain outcome
that blocks further mutations in the retained workflow; a read reload or fresh
catalog does not reset it. Readonly inspection remains possible where the
original context is current. Cross-session recovery still needs the original
producer's authoritative contract and is OPEN.

Each actual host has a distinct output receiver, original parent callback and
returned AnytypeDismiss. The real presenter-to-host, host identity, window/root,
visibility, dismissal and presented-child state gate continuation. A successful
apply waits while the host is covered and only closes that still-current host.
A bounded pending UI observer handles a partial-height child whose dismissal
need not produce a SwiftUI onAppear; it never replays or cancels a native write.
Stale input/host/selection receivers cannot target a later original session.

Original parent default-template callbacks still return Void and start their
own protected asynchronous operations/dismissal. Scoped forwarding keeps the
original callback and blocks repeat forwarding in this workflow, but supplies
no completion, native drain, safe write retry, rollback or persisted-default
claim. That original owner contract gap remains OPEN. No original parent,
renderer, service, subscription storage, SDK, permissions producer, project or
existing fixture body is modified.

### Acceptance boundary

The three new canonical App fixture classes contain 58 actual authored methods
(20 selection, 18 apply, 20 presentation). They exercise the real original
consumer and actual UIKit presentation edges with controlled protocol services,
including overlapping replacement and actual service-return gates; construction
tests explicitly do not mount an uninjected native provider. Full byte, inverse,
Git tree and publication conservation are source evidence only.

App/Swift compilation, all 58 fixture executions, mounted original editor and
settings behavior, Hebrew/RTL/device behavior, native apply and storage/reopen
acceptance are NOT_RUN in this GCP-only author lane. Original producer ownership
and all existing native acceptance gates remain held. The implementation task
stays OPEN pending original acceptance.


## 2026-12-10 — Original Sources-panel occurrence review

Original Research continuation under the exact four-file SourceOccurrence grant (04281637).
Base: e191920acb2fc1569f5099dc9fa0e5a536a66f7b.

The existing PinkhaDocumentAssociationsView now consumes a small indexed review of the
original PinkhaDocumentSourceLocations projection. Groups retain the exact UTF-8
kind, provider ID and canonical key. Direct selection and Previous/Next include
unavailable occurrences in the unchanged original order. The selected preview,
reason and position are shown before an explicit Reveal action. The original
whole-document property Open route and original native Reveal callback remain
authoritative and unchanged.

Original code additions:
- Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentSourceOccurrenceReview.swift
- Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentSourceOccurrenceReviewTests.swift
- AnytypeTests/Pinkha/Authoring/PinkhaDocumentSourceOccurrenceReviewTests.swift

Consumer update:
- Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaDocumentAssociationsView.swift

The review retains the complete original input witness, original row IDs and
ordinals, unavailable rows, bounded preview and coverage. Group/position indexes
are built once per accepted complete input. Local UI tickets are retired on
replacement, Load, Stop and disappearance; they are not native owner authority
or a persistence acknowledgement. A reveal consumes its local ticket before
handing the exact original row ID to the unchanged native reread/reveal route.

No canonical-record, anchor resolver, provider, SDK, editor, navigation Host,
Coordinator, original loader or original ten-test fixture is changed. No
offset or text-selection route is invented. New genuine fixtures comprise
20 Core methods and 22 App presentation-boundary methods; all Swift, Native,
mounted UI, VoiceOver, keyboard, RTL and device acceptance remains NOT_RUN.
No timing or performance measurement is claimed. Own task: 1221368117698283.


## NEXT original Sidebar logical section contents — Research306

Original consumer continuation from product 506f70aaa01c3d9d1e3ecc47716e3227480d7d26 under exact Root grant 23c4cc772451c2ba33b50ae42e135112d5ec499c95eab1e1125c9f9270d62e54; OPEN child 1221362047072498 under original OutlineFocus 1221335966851575.

The existing Sidebar now offers an explicit contents review under a selected outline heading. A new PinkhaKit projection uses the complete original native order and validated outline, including folded descendants, until the next equal or shallower heading. Tasks, files and links retain original occurrence identity and order, explicit unavailable states and separate temporary scroll anchors. The view shows the actual section breadcrumb/counts and an explicit return to the whole document. Sources, search, backlinks and the grouped Links-by-destination review remain whole-document; the latter exits section mode before its unchanged complete-witness route.

The original native hierarchy, renderer, SDK/providers, completion/preview/open actions and persisted full-document preferences stay authoritative. New local generation checks reject stale UI callbacks without granting native permission or assuming save acknowledgement. Membership refresh runs before the original unchanged-outline early return. Close/current-owner/document invalidation clears local scope. This is a logical display section, not a new document container or writer.

Exact scope: PinkhaAuthoringSidebar.swift; new PinkhaDocumentSectionContents.swift; its genuine PinkhaKit and AnytypeTests fixtures. Eleven protected original full bodies and all original OutlineFocus 13 Core/11 App methods remain exact. The new 18 Core and 22 App methods use original types, actual SidebarModel/InfoContainer and the original coalesced native stream; 241 XCTAssert and 16 XCTUnwrap are counted separately. Swift, all tests, native, mounted UI, RTL, VoiceOver and device gates remain NOT_RUN. Whole source/inverse proof and independent-review entry are in docs/validation/20261210-next-original-document-section-contents/.

## 2026-12-10 — Original Library recent-document navigation

Continue the same Research-owned Sidebar and NativeHost consumers from actual
R28 1da0b5c97818fcb1f341c67c7db5f4ec4b2b3539. Root's exact four-path allocation
cb984f63f4f6882ab9c6345a528c61bdf84635291890500128cc730ba4b2a83c retains the
positive original SourceLocations Host allocation1221199181184444 and its
byte-identical a623 consumer. Task1221363593450551 remains open.

The existing Library gains original Recently Opened and Recently Edited
destinations. They use RecentWidgetType.editorScreenData and the actual
scene's PageNavigation.open; original Home, Recent views, service/filter/limit
and native Back remain unchanged. No history registry, index or subscription
is introduced. Dispatch is not a native loading or persistence acknowledgement.

The real sheet captures one presentation object in its actual appearance and
dismissal callbacks. It retires before forwarding completion, including a
dismissal whose appearance was never delivered. The Host binds the matching
identity to a one-use request, revalidates the original owner-bound Context
and uncovered editor, and consumes before invoking PageNavigation. Raw UTF8
account/Space/document/window, actual object identities and the current
Library visit are fenced. Explicit departure, Inspector, another existing
action and detach retire pending intent. Same-frame close/reopen and
Library/Document/Library transitions rotate the real model's local visit
identity synchronously; ordinary render/publication does not.

Only Sidebar, NativeHost and two new canonical AnytypeTests files change.
Legacy optional layout callbacks and existing Sidebar initializers remain
source-compatible. Original editor hooks, Coordinator, native Context,
providers, SDK, SectionContents, OutlineFocus and target configurations stay
held and unchanged. Whole-body inverse proofs retain both complete consumer
preimages and all64 existing Section/Outline fixture methods.

Thirty new App methods cover original destinations, one-use admission,
reentrancy, raw identity, actual presentation retirement, stale completion and
the production Sidebar model's coalesced publication/lifetime. All30 are
NOT_RUN. No Swift/App/Native/CI, mounted navigation, iPad/iPhone, RTL,
accessibility or device acceptance is claimed by this source publication.


### Pinkha original Library/Recent rendered-action correction (R2)

The author-owned Library4 continuation retains the initial product db8f11c10a0929962b11091325a2aab8b33e9ef1 as SOURCE_BLOCKED after independent review found a pre-admission stale action. A retained Button callback could sample a replacement Library visit in the Host. The corrected original Sidebar captures its exact model identity and local visit when constructing the action; the original Host checks that provenance before entering its unchanged native Context and request admission flow. The local visit is never native account, owner, document or permission authority.

The actual Button uses the production captured callback. Its production Host origin gate rejects close/reopen, Library/Document/Library and a different mounted Sidebar, including a second check after callback forwarding. Six new genuine App methods exercise those paths and the original matching sheet completion/native route dispatch. All thirty earlier method bodies and assertions, the original64 fixture methods, and original Context/Coordinator/Home/Recent/provider/configuration contracts remain unchanged. App36, Swift, mounted native, device, RTL and CI acceptance are NOT_RUN. The frozen R1 bodies and finding are retained; this is an explicit normal source successor, not an acceptance claim or producer replacement.


## NEXT e660 — Original loaded template catalog navigation (2026-12-10)

Owner: agent-e6604d60d24c436c8a635beca4de9641, run chat-5ffd8605bd054ec092acbe84f5f2d7b9. Open implementation task: 1221368151546953 under original editor task 1221014094580415. Positive seven-path source grant: 2a3e85de9c71bff598766e0e6a840210e7f7ff3791bb147271711495093a90b3. Immutable consumer base: 1da0b5c97818fcb1f341c67c7db5f4ec4b2b3539.

Scope: the original ObjectTypeTemplatePicker View/ViewModel and TemplatePicker View/ViewModel, plus ObjectTypeTemplateCatalogNavigationTests, TemplatePickerCatalogNavigationTests and TemplateCatalogNavigationLifetimeTests in the original AnytypeTests target. No service, provider, Coordinator, editor, SDK, dependency or target definition is changed.

Both original template workflows now expose a labelled local search with clear, matched/loaded counts and direct access to the accepted loaded rows. Matching uses the original displayed title with case/diacritic-insensitive String search; raw identifiers, full original preview values, source order, default decoration and the original explicit Add action are retained. The existing type preview renderer and application TabView/embedded editor are retained. Readonly template inspection remains available through the original permission and presentation contracts.

The application catalog delegates a direct choice through the original chooseTemplate and SelectionSnapshot, after checking the captured catalog/query/presentation correspondence. The type catalog delegates through original onTemplateTap after checking its actual presentation, complete row and local catalog/query revisions. These local revisions describe UI correspondence only; they do not supply native request identity, write authority or a backend revision. An obsolete row callback cannot choose a replacement at an old index. Search bindings are scoped to the original live presentation/ReaderKey so normal consecutive typing is possible.

Changing or clearing the query changes display state only. It never selects the first result, changes the current preview or apply intent, restarts a reader, cancels/retries a native mutation or clears an uncertain apply/default outcome. A selected preview outside the results remains selected and is named visibly. The original native start/stop, serial drain, mutation ownership, original returned-error behavior and actual UIKit host boundaries are unchanged.

The provider still exposes only its original limit 100, offset 0, added-date-descending subscription and Never publisher with the original suppressed start/stop errors. This is search within loaded templates, not a complete library query, authoritative refresh, persisted-write acknowledgement, recovery or rollback. The original prepared route and Void/default parent callback limitations remain open.

The inherited Hebrew/English copy and SwiftUI direction are used; labels, clear actions, keyboard submit and VoiceOver values are authored. The three new fixtures contain 47 actual methods (17 type catalog, 18 application catalog, 12 lifetime), using the original models, existing protocol-gate helpers and actual UIKit fixture edges. All 50 original type workflow methods and 58 original application methods and helper bodies are preserved. All App/Swift/Native/mounted/RTL/keyboard/VoiceOver/device/storage acceptance is NOT_RUN. Source publication and byte conservation do not close the task or establish runtime acceptance.

This appendix preserves the complete 198,714-byte current R28 register prefix (SHA256 5d93cf48f46b54b2ae6f64b6b112f409de9c6a4c2a0df81e543ff8cc9dca3203). Ordinary isolated commits and complete body/tree readback provide the handoff; original provider and producer ownership remains held.


## R32 — saved-source Study to original Questions and explicit fresh return

Source base: 6f9412bfc0a15710bc97ba301d3bc95a5e578388. This exception adds the
Questions action to the existing saved-excerpt Study consumer and presents the
unchanged original SourceQuestions view for the exact rendered capture. The
existing SourceQuestions, QuestionStudy, Workspace, repository, renderer, native
Context and mutation suppliers retain their original authority and bytes.

The actual Button captures the Study, card UUID, source UUID, consumer and visit
before admission. Admission validates and retires that card before any awaited
read. The original full-group snapshot/read and source-question input checks
authorize the original child. Hidden, repeated, edition-specific and link-only
captures remain in the complete ordered group witness.

A nil child binding means hide intent only. Only its matching actual onDismiss
records dismissal. A parent that disappeared must independently appear again;
an outer close, replacement, native departure or access retirement cannot be
repaired by that callback. No navigation or durable-write acknowledgement is
invented from an original Void dispatch or mutation return.

Return obtains a fresh current input and original authorized full-group read.
The old group, raw UTF8 scope and every complete capture must still match. A
question edit may reload the original model and change its source generation;
only an explicitly new Study at the original saved UUID may then be created.
Original Study.validate equality and all old card/request checks remain exact.
The handoff is consumed before its synchronous restore callback; failed,
cancelled, late or repeated results cannot rearm it. A failed return permits
only an explicit fresh read, and an unavailable read is never an empty result.

Exactly two existing consumer files and two new fixture files are in this
exception. The complete 43 prior Core and 16 prior App methods/four fixture
bodies remain unchanged. The new 20 Core and 23 App methods exercise the actual
handoff and production captured-action/read boundary, including both real
dismissal/parent appearance event orders, uncooperative reads released and
joined by Task.value, generation changes, full-group changes, and stale
callbacks. Package, Xcode project, scheme, test plan and pinned Kit are unchanged.

Source-only authorship and static conservation are not compilation or runtime
acceptance. Swift, Core tests, App tests, mounted nested sheets, iPhone/iPad,
Hebrew/English layout, VoiceOver and original native routes are NOT_RUN here.
A distinct independent source peer precedes shared integration; actual target
execution remains a separate original-runner requirement.


## R33 — selected citation occurrences, original comparison and verified return

Source base: 5bb24941db0d0e5e1adc938864959ad205c20f7c. This bounded exception
extends the existing CitationReview Core and View consumers and adds two
fixtures in their original targets. It does not change the formatter, stored
association DTO, WorkspaceModel, native owner, Comparison presentation,
SourceComparison renderer, Pane, providers, cache, insertion or routing engine.

The existing citation selection remains occurrence-based: two distinct array
ordinals may refer to the same canonical reference or repeated record ID.
The real Button captures the displayed Review UUID, both ordinals, locale,
style and consumer visit. It rejects a stale callback before admitting a read,
consumes that rendered visit before suspension, and checks the real current
review again after the original Workspace read. The entire ordered record
group, including unselected kinds, raw UTF8, unknown shadows and Date bits,
remains the original Citation Input witness.

The original DocumentReferenceComparison beginRead/completeRead/choose and
beginCompare/completeCompare mechanisms produce the actual pair. No pair or
saved excerpt is fabricated. Invalid semantic links remain displayable in the
citation review but fail original comparison admission. The unchanged renderer
retains its own single NavigationStack, provider reads, Close and reader action;
the consumer adds only a direct return affordance.

Before presenting the child, the old citation presentation is discarded. A nil
binding is hide intent, not dismissal evidence. The exact child UUID remains
held until matching actual onDismiss. A parent that actually disappeared must
independently appear again. Return performs a fresh full original read, then
constructs a new Citation Review UUID and restores the original two ordinals.
No old Copy request is revived. The restoration is consumed before its View
callback. Reader opening uses the original Comparison one-use dismissal and
full-input checks, consumes the consumer continuation, then synchronously calls
the unchanged Workspace native-owner validation/open method. An original Void
navigation return is not a rendered-screen or durable-storage acknowledgement.

Only the two original consumer files and two new fixture files change. All
20 prior citation Core methods/two full fixtures are unchanged, as are the
retained original comparison, Workspace, renderer and target configuration
bodies. The 20 new Core and 26 new App methods exercise the actual adapter,
production captured action and retained read task, including stale actions,
hidden record changes, both dismissal/visibility orders, uncooperative reads,
scope denial and reentrant return/native callbacks. The controlled read gates
are released and actual Tasks joined; they supply no fake native owner/provider.

All Swift compilation, Core/App execution, mounted nested-sheet behavior,
device layout, RTL/VoiceOver and original native acceptance are NOT_RUN.
Static source conservation and normal publication do not satisfy those gates.
Separate independent semantic review precedes shared integration. The current
R32 Study workflow, original controls and their runtime scopes remain separate.


## R4 — original Object Types management and retained deletion ownership

Current source base: da897b349d0caa7dffaf83b5d13ed622edb99caf, tree
5ba78479e34d9df8c931d7aaf1199434834b2b70. The upstream develop input was
7f4faf14b1d14274564a182c223d408527ce028f at source intake. The original
ObjectTypeSearch View, ViewModel and State are the only existing Swift files
changed by this exception. Two dedicated original AnytypeTests fixtures are
added. Root grant 29fc2da19e9716f3172213e39b246666d40758c558eced0978511684a2770370
and the exact five-path claim authorize this downstream consumer successor.
Original creation, services, provider, native RPC, SDK, authorization, DI and
all other producer ownership remain unchanged.

The original context menu previously launched deletion without retained UI
ownership and discarded pin/unpin errors. Each current menu now captures its
full rendered original type, section, completed-search request and default
decoration. Admission checks the same current raw object and Space identity,
whole type, request, display and original action eligibility. A retained menu
cannot borrow a replacement row or a later search. Existing compatibility
method signatures remain; only the actual rendered View entry establishes
the captured presentation witness. This does not claim an exhaustive external
caller inventory or a new native identity/revision.

Deletion presents an explicit confirmation inside the existing screen. Actual
Cancel/Delete buttons retain its matching token; search or departure retires
that prompt, and a stale callback cannot confirm or cancel a later one. The
consumer rechecks the original participant observation and original delete
restriction at confirmation and before service entry. Original installed
readonly selection and local pin/default preferences do not acquire an edit
permission gate. Native authorization remains solely in its original producer.

An admitted original delete Task is retained and never cancelled by view
departure, reappearance or deinitialization. Pending management excludes
duplicate operations, installation, selection, clipboard routing and creation.
Before service entry, stale ownership prevents dispatch. After service entry,
the original service is allowed to return: it awaits native ObjectListDelete
and then removes a local pin. Either boundary may fail after deletion occurred.
Only a returned success begins a new current original search; it does not
optimistically remove a row, route a selection or claim durable persistence.

A delete error, including a provider CancellationError in an uncancelled
consumer, preserves a same-instance uncertain-target record. That target stays
unavailable for selection/preferences, and further deletes are withheld.
Changing the query, refreshing reads or reappearing cannot clear this record.
Other installed readonly types and their local preferences remain usable; a
later preference error is displayed separately without erasing the original
deletion uncertainty. There is no automatic mutation retry, rollback, replay,
new recovery API, cross-instance exclusion or authoritative-refresh claim.
Original producer recovery and durable storage/reopen acceptance remain open.

Pin/unpin still call the original synchronous local preference APIs. Default
still calls the original Void provider with route.navigation. Real returned
errors are visible; deliberate local preference retries are separate user
actions. Their successful returns trigger the original read path, and original
rows/default decoration are used only when that read returns. No Void result
is represented as durable storage acknowledgement.

The original renderer, search order, source names, native menu eligibility,
creation and installed/library selection routes are retained. Existing Loc,
AnytypeText, leading/trailing layout and accessibility primitives are used;
Hebrew/mixed source names are preserved as data. The new confirmation, pending
and error controls have accessibility identifiers. Actual mounted layout,
focus, VoiceOver, RTL and device behavior require original App acceptance.

The two new fixtures contain 39 actual methods (21 service/lifetime and
18 presentation/identity). They exercise the original VM at existing protocol
boundaries, exact retained menu/confirmation callbacks, permissions, duplicate
admission, uncooperative deletion completion, release/reappearance, genuine
errors, uncertainty, local preferences and readonly selection. Controlled
service returns are not native, storage or rollback acceptance. All 49 original
selector methods and 15 original creation methods and complete fixture bodies
are preserved. The original synchronized AnytypeTests target includes the new
fixtures without a project, package, test-plan or configuration change.

Swift/compiler, App39, the preserved App64, Native, mounted UI, iPhone/iPad,
Hebrew/RTL, keyboard, VoiceOver and persistent-storage tests are NOT_RUN here.
Only source conservation, original contract inspection and actual immutable
Git body/tree readback are reported. Removing the five authorized Swift delta
and this appendix restores the exact source base; producer files need no
rollback. The complete 208,953-byte register prefix
(SHA256 e36141b75b1a2e9cf466fc2168e57886259e6bf42d7da12f4a4dd83803bfd498)
is retained byte for byte before this appendix.


## R34 — chapter source review over the original complete location projection

Source base: da897b349d0caa7dffaf83b5d13ed622edb99caf. This scoped consumer
extension adds chapter source review to the existing Sources facet. It changes
only PinkhaAuthoringSidebar.swift and PinkhaDocumentAssociationsView.swift,
adds the original-package PinkhaDocumentSectionSourceReview value projection,
and adds one Core and one App fixture in their existing targets.

The user explicitly loads the complete original current-document locations,
chooses a logical heading, reviews its source groups and occurrences, and
transfers one exact occurrence to the existing whole-document review. The
unchanged original Reveal button remains a separate explicit action. No new
provider, source index, native renderer, anchor resolver, action engine,
persistent state or ownership permission is introduced.

A logical chapter includes its heading and native descendants until the next
heading at the same or higher level, including content hidden by folding.
Before-first-heading content remains reviewable. A semantic passage spanning
chapters appears in each intersecting chapter, with an explicit warning that
the unchanged original native reveal opens the first containing block, which
may be outside the chosen chapter. Original full rows, DTOs, editions, raw
kind/provider/canonical identities, preview limits and row order are retained.

Unavailable occurrences are never placed using an old record.blockId. They
remain visible in an Unassigned location bucket; a zero verified chapter count
does not claim absence while these exist. Unavailable inspection grants no
native Reveal. Whole-document properties, full source input and the existing
all-occurrence list remain complete and unfiltered.

Admission compares the complete original source-location Input, full native
block order and raw heading witness, plus the exact live Sidebar, original
Torah session, original Sidebar visit and original section presentation epoch.
The View requires its rendered occurrence context to equal that live context.
Captured controls cannot admit after chapter choice, close/reopen, facet
departure/return, changed scope/content, replaced owner or cancelled task.
Both value states are prepared first. Transfer consumes its local revision
before assigning the actual original occurrence state and scrolling the View.
It calls only the existing original focus/select methods, never a native route.

All 119 original lexical func/init declarations in the two consumers are
byte-exact. Whole-file forward/reverse proofs account for computed-property,
View-body and new-type additions. All five retained original fixture files
and their 96 methods, protected native actions/providers/Host, SourceLocations,
SourceOccurrenceReview, SectionContents, Outline and target configuration
bodies are unchanged. The 20 new Core and 24 new App methods exercise actual
production projections/presentations, complete witness changes, cross-chapter
passages, unavailable inspection, captured stale callbacks and one-use transfer.

Swift compilation, Core/App execution, mounted SwiftUI behavior, device,
accessibility/RTL and original native acceptance are NOT_RUN. Static checks
and source publication do not replace the independent semantic source peer or
the required runtime gates. Frozen R32/R33 products and native-control lanes
remain separate; Root owns shared integration and any future runtime.

## 2026-12-10 — R34-F1: consume the original whole-document return before scrolling

The original Section Source Review return Button now uses one captured production action and the existing SwiftUI State Binding. It checks the live full context and captured ticket, requires the currently selected chapter, uses the original focus(nil) guard, and writes the consumed state before invoking the scroll callback. A stale, retired, replaced or replayed action has no scroll effect. This is a local presentation correction and grants no native navigation, reader or storage authority.

Only PinkhaDocumentAssociationsView.swift and its existing App fixture change. Three genuine regression methods call the same production handler used by the Button, covering a retained action after another chapter, changed owner/visit/content or retirement before observation, and successful consumption before a reentrant callback. The original twenty Core and twenty-four App method bodies, other three feature bodies, original occurrence selection/records, and protected providers, SourceLocations, SectionContents, Host and native actions are retained.

Historical product 8225f110363c1a0271839dc19ec3e829a96ae79f and final 7fab8824a17816e8876b2752708bd2f1830648be remain immutable and SOURCE_BLOCKED by the independent R34-F1 finding. This isolated successor requires a distinct focused source peer and original current App/Core/Native acceptance. No Swift compiler, Mac, Native, mounted UI, device or runtime test was run by this source author. Root owns shared integration and runtime admission.


## Original R35 — chapter-scoped saved-document search (2026-12-10)

Original consumer continuation, task1221370173160140 under1220172423938123; Research agent-30674a23edc04dc3b3771c6d255c64dd / b757. Exact Root allocation54a9b9b2 and current original Sidebar owner consent8d44f7e9. Isolated base99558ad19e74c3d9bea182e9617891ec6f9b8cba retains original R34/F1 and Sidebar f16a76b1; all historical blocked evidence remains.

Four paths: the original PinkhaAuthoringSidebar.swift; new PinkhaDocumentSectionSearch.swift in PinkhaKit Authoring/Navigation; new PinkhaDocumentSectionSearchTests.swift in the original PinkhaKitTests Authoring target; new AnytypeTests/PinkhaDocumentSectionSearchPresentationTests.swift.

The actual Sidebar exposes Search this chapter from the original heading and selected section, explicit Whole document search, current breadcrumb/scope, original returned-excerpt selection and Previous/Next. The transient Core consumer uses the unchanged SectionContents logical interval, caches raw UTF8 block membership and original result IDs once, and keeps original match order, repeated excerpts, complete text and validated UTF16 ranges. A removed chapter remains unavailable until an explicit new choice.

Actual Button closures capture weak original Sidebar identity, rendered visit and search generation before admission. Query, scope, visibility and native rebuild retire old results; current original native traversal is compared at action/read-completion boundaries, including the interval before coalesced UI updates. Existing NativeDocumentSearch and original Context/nativeOwner/performRead remain authoritative; original result navigation and native reveal are unchanged. Outline focus, contents scope and R34 source review are preserved.

No new index/provider/storage/native offsets or new engine is added. Search remains stock BaseDocument-only and reflects returned saved-index excerpts, which may lag edits and are not exhaustive occurrences. UI states this limit. Core22 and App23 source fixtures use original model/value types and the actual captured Button factory; no fake native Context or successful RPC acceptance is asserted. All45 new methods, Swift/App/native/mounted/RTL/device acceptance remain NOT_RUN. Existing149 fixture methods in25 protected full inputs are unchanged. Normal isolated source publication only; broad Sidebar/project acceptance remains OPEN.

## Original Sidebar chapter-link review — R36

- Original consumer owner: agent-30674a23edc04dc3b3771c6d255c64dd / chat-b7578f4c020e43849da5337f9fd906ab.
- Parent 1220172423938123; original outgoing-link owner task 1221232605742711; additive child 1221371006976805 remains OPEN.
- Base 76ebd53cb653f0c61f6c18005d9acbc41d768ef7 / fe498daeb26c934106ed485055ac3a8106da84f6. Stable Native candidate db7856 remains separate.
- Four exact paths: original PinkhaAuthoringSidebar.swift; new PinkhaDocumentSectionLinkReview.swift; genuine PinkhaDocumentSectionLinkReviewTests.swift and PinkhaDocumentSectionLinkReviewPresentationTests.swift.
- The new chapter adapter retains the ORIGINAL complete LinkOccurrences.Review/Projection/Input and maps only visible group and occurrence indexes. All hidden/outside-chapter input remains part of every original action validation. The original Core/View/converter, Context, SectionContents/Outline, Host, providers, SDK/editor and link Request route are unchanged.
- Actual rendered callbacks capture weak exact Sidebar identity, visit, section presentation and opaque action revision before admission. The complete current native traversal and raw link target IDs are rechecked before context admission and actions. Review close retains the existing chapter, OutlineFocus/query and R35 search.
- Original full-document review and flat links remain available. Empty, unavailable, archived and deleted occurrences retain their original rules. No replacement router, global backlink index, provider, native permission or target lookup is introduced.
- Source-only verification: complete 12-operation Sidebar inverse, 97 of 102 original named function bodies exact, five original lifecycle functions gain only review retirement; all34 protected bodies and210 original method bodies retained. Genuine new Core27/App24 methods are authored and NOT_RUN.
- Canonical targets/configuration are unchanged. Swift compilation, Core/App execution, mounted native Context, original reader/open/dismissal, keyboard/RTL/VoiceOver and device acceptance remain NOT_RUN.
- Exact source/inverse/custody documentation: docs/validation/20261210-next-original-document-section-link-review-r36/. Original provenance prefix preserved in full; this is one append-only downstream exception under Root grant d918090221547a66fb6d26bc50d9c00f0db5fbf7dfb2b7e4a7269780529e8515.


## R37 — Original collected-source quotation preparation

Owner: original Research agent-30674a23edc04dc3b3771c6d255c64dd; OPEN child 1221389293910410 under 1221205778055067. This is the exact four-path continuation granted by Root eea581a0, advanced to actual parent36670fbb/treee12afc85 under082a7e6c. All earlier Register bytes and R35/R36 suffixes are retained.

The existing Research Workspace now prepares an ordered selection from the complete original collected group, reviews each actual retained capture through the unchanged saved-source renderer, and inserts only one quotation per explicit action. The original PinkhaSourceComparisonInsertion.Request and WorkspaceModel.insertComparisonExcerpt remain the sole transfer/ACK path. Review order is local: there is no automatic batch, created-block/cursor chain, or native block-order promise.

The same original full ordered group, original snapshot and owner, raw UTF8 scope and selected insertion target are checked at admission and across reads. Rendered callbacks capture their plan/visit/revision; original reader handoff retires the plan before the unchanged callback. An admitted operation remains reserved until its real return, including after local Close. A real positive ACK is retained; an unconfirmed result blocks further preparation in that consumer and is never treated as a rollback or a retry opportunity. Only an actual original refreshed snapshot with the same complete group can continue the plan after an ACK.

Exact source paths: Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift; AnytypeTests/PinkhaResearchQuotePlanPresentationTests.swift; Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchQuotePlan.swift; Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuotePlanTests.swift.

Original model, repository, Coordinator, insertion receipt, renderer, provider/identity contracts and four target configurations are unchanged. Fourteen protected inputs and all seven original insertion methods are preserved. New genuine tests: Core20 and App26, all NOT_RUN. No Swift compiler, mounted App, native write, device, CI or runtime acceptance is claimed. No persistent recovery journal or new native authority is introduced.

## PINKHA original Object Type result keyboard workflow R5

Owner scope: ObjectTypeSearchView, ObjectTypeSearchViewModel, its State extension, and two dedicated AnytypeTests fixtures. The implementation extends the existing Object Type picker result region; the original shared SearchBar, text/IME handling, service order, renderer, callers, producers and coordinator construction are preserved.

The result collection accepts unmodified Up/Down while it has system keyboard focus. Movement follows the original section and service order, starts at the appropriate boundary and clamps without wrapping. Return key-down activates only an explicitly focused row through the original canSelectType/didSelectType route. Text, horizontal keys, Tab, modified commands, key-up and repeated Return remain outside this workflow. No input or result arrival forces focus or selects a type. A separate dashed inset indicates focus without changing the original default-type mark or row identity.

Each actual View callback captures the complete rendered sections and original request/presentation identity. Current raw query, owner Space, complete ordered type values/default marks and duplicate ambiguity are validated before accepting a key. Private scroll IDs include raw UTF-8 object/Space identity, section and request. The same type in distinct sections has distinct private anchors; ambiguous duplicates within one section receive no new keyboard target. The original touch paths remain available.

A synchronous admission reservation precedes focus/scroll callbacks and rejects reentrant key handling. Activation consumes the focus target before the original callback; scrolling rechecks current focus and the captured witness immediately before its effect. Search retirement, raw query change, actual creation-cover transitions, deletion confirmation and admitted selection/management operations retire local focus. These are presentation changes only: admitted native writes continue through their original retained lifetime, read-only installed selection stays allowed, and uncertain deletion barriers survive search/focus changes.

Two genuine App fixture files add 40 methods (21 navigation and 19 selection/lifetime) using the actual production View key adapter, real original VM, and existing controlled service/task fixtures. All 103 previously authored selector, creation and management methods and all 33 protected contracts remain unchanged. The synchronized AnytypeTests target is unchanged. Static full-byte forward/inverse and method-body conservation checks are source evidence, not Swift compilation or execution.

Acceptance remains OPEN. All new and preserved App tests, Swift/Native compilation, mounted keyboard focus/scroll, IME, VoiceOver, Hebrew/RTL and device acceptance are NOT_RUN. Key consumption is not a native success receipt. Original Void/local preference callbacks do not provide durable acknowledgement; same-instance uncertain outcomes and original cross-session recovery limitations remain. No provider, creation producer, search producer, native API, editor or coordinator replacement is introduced.


## 2026-12-10 — R41 original Outline hierarchical keyboard continuation

- Original author: Research agent-30674a23edc04dc3b3771c6d255c64dd / run chat-b7578f4c020e43849da5337f9fd906ab; own OPEN task 1221383634601410 under original Sidebar task 1220172423938123.
- Exact inherited base: dc83418676be082f4fb5732ab2d2c7909c1d6f15, tree 3871354859dc51599f290d6c13834ae8d839f4c7. The complete 229,698-byte preceding register is retained once; no separate Types keyboard appendix is consumed.
- Existing original consumer changed: Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift. New original local projection: Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Navigation/PinkhaDocumentOutlineKeyboardNavigation.swift.
- New genuine fixtures: Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Navigation/PinkhaDocumentOutlineKeyboardNavigationTests.swift (23 Core methods) and AnytypeTests/Pinkha/Authoring/PinkhaDocumentOutlineKeyboardNavigationTests.swift (30 App methods).
- Behavior: horizontal parent/child traversal follows the original presented hierarchy and RTL direction; local disclosure calls the original Outline consumer. The real title Button and key action carry the rendered weak Sidebar, exact local visit/presentation, full original ordered Outline and displayed slice. Before admission the unchanged original native traversal is re-read. The one-use presentation receipt can preserve only the same row's still-owned focus across its own disclosure.
- Original Up/Down, accessibility rotor, query/focused branch, native editor disclosure, Host/current-owner checks, canNavigate/jump, providers, Context, document content and every existing fixture remain original. No global keyboard interception, text/IME/Tab hook, alternative editor, provider or invented native authority is introduced.
- Complete original input conservation: 17 protected bodies and 39 directly bound old methods; 111 of 114 original named Sidebar functions are byte-exact. The existing retirement, invalidation and rebuild functions gain explicit local keyboard retirement with a complete 15-span forward/inverse source proof.
- Source review and full publication evidence: docs/validation/20261210-next-original-outline-keyboard-navigation-r41/. Author source freeze 85218cf0 and exact fixture inventory74ae0923 identify the four bodies and all methods.
- Acceptance boundary: Swift, the new Core23/App30, prior methods, mounted SwiftUI, hardware keyboard, VoiceOver, device and Native have NOT_RUN. Source conservation is not runtime acceptance.


## R54 — Original saved-source Study to linked documents and exact capture return

- Author: original Research consumer owner (agent-30674a23edc04dc3b3771c6d255c64dd).
- Accepted base: 93ad08e7ddbb43a0baf5fadb20b6ce4654e1b17a, tree 3f40607c04e393a2e4522293b8fb49461bbaf288.
- Original consumer continuation is authorized by exact Root grant 0844575a6deb939766fc8e62c706277a35a3fd3957ec0de524478ab6c873dca8 and the Native author's explicit two-consumer handoff bbd25faf6cce4ed9e6f4a6858cf26d72c4ef25797b127365c081ecbd8d3f5ef3. The TopicDocuments View remains with its original Research author.
- Exact source scope: existing PinkhaResearchSourceStudy.swift, PinkhaResearchSourceStudyView.swift and PinkhaResearchTopicDocumentsView.swift, plus new PinkhaResearchSourceStudyDocumentHandoffTests.swift and PinkhaResearchSourceStudyDocumentLifetimeTests.swift.
- The actual saved-capture Button carries its rendered card and visit. It retires the card before the original complete-group read, then presents the original TopicDocuments View with an optional Study entry. The captured source is an initial display facet; all group members, payloads and original target links remain available to the original readers.
- A nil sheet binding requests hiding only. Return requires the matching actual child onDismiss, independent parent visibility, current original authority and a complete ordered-group reread. A refreshed model can create a new Study at the original capture UUID and saved index; changed or missing group data does not restore an old card.
- Opening a document consumes the child and retires this Study before the unchanged model/Coordinator route receives control. It does not manufacture a native success or dismissal acknowledgement. The ordinary board entry keeps its default nil Study entry.
- All 29 protected inputs and 154 existing whole test methods are retained. R32 Questions, comparison, renderer, WorkspaceModel, Coordinator, NativeHost, providers, current package/project/scheme/test plan and existing test files remain protected.
- New genuine fixtures: 25 Core and 32 App methods against the production state, rendered-action factory, controller and optional child entry, including suspended-read cleanup. Swift/Core/App/Native/CI remain NOT_RUN.
- Safe source, full inverse, fixture inventory and publication custody are under docs/validation/20261210-next-original-source-study-linked-documents-r49/. The isolated author branch retains its r49 proposal name; implementation authority is R54. Shared product or acceptance refs are not advanced by this author delivery.


## 2026-12-10 — Original Library Search navigation (R67)

This original consumer continuation adds “Search this space” to the existing
Library surface. The two production changes are confined to
PinkhaAuthoringSidebar.swift and PinkhaAuthoringNativeHost.swift; two new
AnytypeTests fixtures exercise the same production action and navigation
lifetime types. The complete current register prefix and earlier source
deliveries are preserved.

The rendered Search action captures the original Sidebar object and Library
visit before admission. Search and Recent Open/Edit share the original exclusive
request state. The Host validates the original current account, Space, document,
scene and native navigation Context. Both layouts leave the Library: compact
navigation waits for the matching real sheet dismissal; wide navigation requires
the original uncovered Context. Dispatch is consumed before invoking the
existing PageNavigation.openSearch Void callback.

The existing SpaceHub owns current-Space seeding, unified or fallback search,
result navigation and Back. This change creates no search provider, index,
Coordinator, native authority, search-close acknowledgement or automatic retry.
A later explicit Library reopening creates a new local visit. Earlier Recent
callback bodies and destination behavior remain preserved; the shared rendered
visit check retains their exact identity requirements.

The authored fixtures contain 41 methods (21 navigation and 20 presentation
lifetime methods), including saved actions across close/reopen, actual overlay
identity, conflicting Recent/Search admission, raw UTF-8 scope changes,
consume-before-callback reentrancy and deterministic suspended callback cases.
All 36 prior Library fixture methods remain byte exact. These are source-level
fixtures; Swift compilation, App execution, mounted native Context, original
permissions, search results, device behavior and Native acceptance remain
NOT_RUN. No source-only check implies that the original Void callback displayed
or completed search.

The original same-author implementation scope is separate from the frozen
native acceptance candidate. Whole two-consumer inverses, current-source input
bindings and the complete fixture inventory accompany this isolated source
candidate; integration and runtime acceptance retain their separate evidence.


## R73 — Original Object/File selected-link review and explicit unlink

Base: d4f84742a95fc16a79d354973636e55bf7c9817f. This is an isolated source candidate under the original Object/File consumer owner. The existing register prefix is preserved byte-for-byte.

Exact product envelope: ObjectPropertyListView.swift, ObjectPropertyListViewModel.swift, and the new original App fixtures ObjectPropertySelectionReviewTests.swift and ObjectPropertyUnlinkLifetimeTests.swift. No Coordinator, selected-options producer, PropertiesService, search provider, original editor, project target or native API is replaced or edited.

The existing property picker now offers All results and Selected links. The selected view takes its entire membership from the original selected-options publisher and resolves that exact set through the existing empty-query, ID-constrained interactor API. Presentation search runs over the retained complete membership. Missing details remain explicit unavailable linked targets; a search page, filter, failure or unresolved target does not remove a link or establish that its object was deleted. An empty membership does not become an unbounded search.

The new row uses the original object/file renderer and normal open route. Its explicit Remove link from this property action calls only removeRelationOptionFromSelectedIfNeeded. The original Delete action, confirmation, archive and duplicate routes remain separate and unchanged. Original readonly/preloaded inspection and the original catalogue search remain available.

The actual View captures the full rendered selection snapshot for the production action factory. Before navigation or unlink, the original VM checks the current presentation, raw query, raw selection IDs, row details, Space and consumer visibility, then consumes the matching action before its effect. A write reserves the original Workflow operation before any suspension. Its retained original task is not cancelled by sheet disappearance. The pending unlink target is retained by the same shared Workflow, including replacement of the VM under the real Coordinator. The successful unlink continuation consumes only that Workflow's matching returned operation when its actual parent can publish; it does not wait for an already-replaced VM to become visible. This narrowly corrects the independently confirmed R75-F1 source blocker in the unpublished R1 candidate. The original select/archive continuation remains unchanged.

The held producer removes IDs optimistically and awaits the original property-update API, but supplies no rollback, authoritative refresh, revision/CAS or durable storage-acknowledgement contract. A thrown or cancelled result therefore retains the uncertain outcome and exact target, blocks subsequent writes, and cannot be cleared by searching, mode changes, publisher emissions or same-consumer reopening. A returned operation is reported only as that original API return. Cross-session authoritative recovery remains an original-producer acceptance requirement.

Source verification preserves all 34 protected contracts, both original Coordinator bodies and all 76 prior App test methods. The two new fixtures contain 24 selection-review and 26 unlink/lifetime methods. They call the real production factories and VM with the existing original protocol harness, including complete membership over 100 IDs, unresolved targets, retained callbacks, optimistic-before-error publication, same-Coordinator replacement, actual parent visibility, task-local retention and distinct archive/unlink effects. They do not substitute a model-only helper for the real UI action.

All 50 new tests and all existing App, Swift compilation, Native, mounted UI, Hebrew/RTL, device and storage/reopen acceptance remain NOT_RUN for this candidate. Static whole-body/inverse and target-membership checks do not imply runtime acceptance. Source publication is isolated and follows the distinct source peer; the shared candidate and original producers remain separately owned.


## R78 — original QuestionStudy filtered navigation (2026-12-10)

This original consumer continuation adds transient query, question-kind, resolved-state and last-read availability filters inside the captured QuestionStudy navigation index. The existing PinkhaResearchBoardProjection supplies all text, kind and state matching. The complete captured working set and its original order remain the authority; a visible filtered slice never substitutes for hidden questions, missing witnesses or complete payload validation.

Original paths extended:
- Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchQuestionStudy.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionStudyView.swift

New genuine fixture paths:
- Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyFilteredNavigationTests.swift
- AnytypeTests/PinkhaResearchQuestionStudyFilterLifetimeTests.swift

The production row, Return, Clear and Close factories retain the rendered index visit and filter identity. Continuous native TextField/Picker bindings accept coalesced edits in the same visit while refusing a retired visit. Selection delegates to the unchanged Session.select and its original full-authority read; Return may target an origin hidden by the local filter. Close invokes the real original dismissal closure and does not acknowledge read completion. The original review/editor/removal/state-write lifecycle remains unchanged.

This section is appended once after the complete 244,381-byte R76 register on commit 71ea9c97cbad2f9bcb7d9fee65803ccb1e38d4eb. Seventeen original protected bodies, all seven complete prior Core fixtures and their 76 methods, all 45 original named production function bodies, and the four original target configurations are preserved.

New fixtures contain 25 Core and 31 App methods, including full hidden-payload validation, same-origin reentry, raw UTF-8 identity, actual saved callbacks and a controlled suspended-read boundary. All new and prior runtime results remain NOT_RUN. Source conservation and any subsequent independent source/publication review are separate from Swift, App, mounted, device and Native acceptance. Original producers, WorkspaceModel, reader/editor routes and repositories are not changed.

## 2026-12-10 — R81: original Template catalog keyboard navigation

Original author: e660 / 5ffd. Implementation child: 1221395277103984, under original catalog1221368151546953. Exact source base71ea9c97cbad2f9bcb7d9fee65803ccb1e38d4eb, tree8ac2c6fdf4136c173b57594d352ee6327c375b73. This isolated continuation changes four existing Template catalog consumers and adds three genuine App fixtures.

The Type catalog now accepts unmodified horizontal arrows in its focused result region, using the existing layoutDirection for RTL. The application catalog accepts unmodified vertical arrows. Movement changes only a distinct local keyboard target and scroll position. Return consumes the target and delegates to the original onCatalogTemplateTap/onTemplateTap or chooseCatalogTemplate/SelectionSnapshot route. Application preview choice does not apply a template, set a default or close the host. The original ApplyIntent, renderer and native services remain authoritative.

Both production View adapters use the same original SwiftUI FocusState/onKeyPress approach as R5. TextField editing, IME, Tab, modified keys and repeated Return remain outside these handlers. Actual current result focus, search focus, model/presentation or reader identity, raw query/catalog revisions and the complete rendered row witness are checked before effects. Synchronous key admission is reserved before reentrant focus/scroll/output callbacks; activation is consumed before forwarding. Type editing mode mirrors the original disabled EditableView button. The Add card is reached only when originally rendered and admitted; movement does not create. Raw rendered order is checked separately from Swift String equality, and the original installed-row ambiguity gate is preserved.

The full244381-byte R76 register prefix is unchanged. All155 prior method bodies in eight original fixtures and all36 retained original protected contracts remain untouched. Existing read ordering, provider100 limit, suppressed subscription errors, original parent/default Void outcome, pending writes and uncertain apply barriers are unchanged. No Coordinator, SDK, producer, renderer, original fixture, project or scheme file is modified.

New App fixtures: ObjectTypeTemplateKeyboardNavigationTests14; TemplatePickerKeyboardNavigationTests13; TemplateKeyboardSelectionLifetimeTests18. All45 methods invoke the production adapter and real original VM/protocol/presentation seams, including retained callbacks, reordered and same-ID replacement results, genuine original service return/failure, UIKit child coverage and reentrancy. Existing owner-drain assertions remain before emergency fixture cleanup.

Validation at this source stage is full-byte readback, complete forward/inverse conservation, method inventory and independent source review pending. No Swift compiler, App test, Native test, Mac, CI, mounted keyboard/IME/VoiceOver/RTL or device execution was performed. These remain NOT_RUN. Publication cannot retarget Root's finite Source520/Native800 acceptance candidate without its separate current input allocation.

### R81 R2 — retire local keyboard focus from the actual unavailable render

The first frozen R81 source (entry f55aa2ef) is retained as SOURCE_BLOCKED for independent R84-F1. During original over-full-screen child coverage, application mayAct can be false while ReaderKey and the catalog stay current. The original Type operation gate can similarly deny key actions while its presentation/catalog remain current. Their rendered optional keyboard witness can therefore be nil at the real focus-loss callback. The R1 callback required a nonnil witness and could preserve the old target until admission returned.

R2 changes the actual focus-loss adapters in both existing Views. Each carries the full CatalogSnapshot captured by that render independently of the optional action witness and reads the live focus binding. The original model checks exact model/presentation or ReaderKey, current query/catalog and the matching local target before clearing it. A stale observation or regained live focus does not clear a newer target. Keyboard action admission, mayAct, original selection and ApplyIntent, pending/default/uncertain operations and all service/reader lifetimes remain unchanged.

Five genuine regressions extend only TemplateKeyboardSelectionLifetimeTests: an original pending create that returns failure with a nil rendered witness; the real original cover/uncover nil path; stale query and replaced-reader callbacks; and live regained focus. Both Views call the same focus-loss adapters used by these fixtures. All45 R1 methods and155 earlier methods remain byte-exact; current new App inventory is50 (14+13+23), all NOT_RUN. No Swift/App/Native/Mac/CI or mounted UI execution was performed. R1 source and its inert publication plan are preserved and were never published.


## R91 — original TopicDocuments saved-capture review

This continuation lets the user inspect a retained capture from the existing group-document review and return to that same accepted review. Actual source-status and connection-evidence buttons retain the rendered review, exact capture UUID, complete ordered group input and parent visit. A missing retained excerpt remains unavailable; no new edition, provider link query or substitute renderer is introduced.

Original consumers extended:
- Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchTopicDocuments.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchTopicDocumentsView.swift

New genuine fixtures:
- Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicDocumentCaptureReviewTests.swift
- AnytypeTests/PinkhaResearchTopicDocumentCaptureReviewLifetimeTests.swift

Admission and return use the existing original collected-source and complete-group read APIs. The unchanged CollectedSourceReviewView renders the saved text, provenance and original reader action. A hide/retire request does not acknowledge dismissal. Only the matching actual sheet onDismiss, current visible parent and successful complete-group reread allow resumption; query, facet, overlap mode, selected sources, original records and coverage remain in their original accepted review. Failed or stale reads cannot relabel old link results as newly queried.

The real action factories bind the rendered visit before admission. A retained Close, binding setter, dismissal, retry, parent action or renderer validation cannot adopt another capture or review. Renderer retry keeps its sheet identity while rotating the renderer token. Reader handoff consumes the local origin before the unchanged original callback; an embedded R54 entry consumes its native-open permission before the parent retires, preventing Study from resuming behind the native reader.

All 14 protected complete source/configuration/fixture bodies and all 110 methods in six prior fixtures are preserved. The complete original Core prefix and both original View entry/overlap types remain byte-exact. Six original View functions change only for the authorized consumer integration; the remaining 47 named functions are exact. New fixtures contain 29 Core and 40 App methods using production factories, controllers and original hooks, including suspended read boundaries and saved Close A after return and admission B.

This single appendix follows the complete 246,678-byte register prefix on actual base 956ea1d8cb009083ee6676b3708393bd6d4b18c2. Swift, Core, App, mounted UI, Native and device acceptance remain NOT_RUN. Static conservation and independent source/publication review do not establish runtime success. Workspace, SourceStudy, original renderer, native routing, repository, providers and SDK producers are unchanged.


## Original QuestionStudy focused working set — R107

This continuation adds an explicit **Study these matches** action to the existing question-study index. It keeps the complete captured UUID membership, original order and full payload authority. The focus controls Previous/Next only; the original BoardProjection remains the query/kind/state matcher, with the existing availability and raw-UTF8 filter identity. Accepted original refreshes re-evaluate the same filter over the captured IDs. They never add new questions or automatically move away from a current question that stops matching. Counts, active criteria, absent/zero-match state and **Return to full working set** are displayed by the actual original Study wrapper.

The original Core/View consumers and two genuine fixtures are the only four product paths changed. The existing WorkspaceModel, original repository reads, full Action validation, reader, editor, native route, original save ACK and real review/editor onDismiss contracts remain unchanged. Focus admission and all focused native actions validate the complete captured input, including hidden or absent rows.

The existing rendered-card callback finding is corrected at the real Study control factory. A callback captures session/question/snapshot/review/content/focus/card-revision identity before admission, consumes its local intent once and cannot adopt a later card or session. The local card revision preserves the older content-ID/removal continuation contract; it does not grant native authority or acknowledge writes or dismissal. An acknowledged removal is still handled as an acknowledgement, not rewritten as cancellation.

Current original base is R106 92b01f063e32b757eac3e9870750bca252abbb0b, preserving its ordered faa8 + 5f508 ancestry and complete 254449-byte register prefix. The two source preimages and both new fixture absences are joined to its complete current canonical vectors. This is one author appendix; previous R89 and R91 entries are preserved exactly once.

All 23 protected whole bodies and all 132 prior fixture methods (101 Core / 31 App) are retained unchanged. The new meaningful fixtures contain 32 Core and 37 App methods covering the actual Core transitions and production action factories, full hidden-input validation, A→B→A stale callbacks, original editor/ACK/refresh continuation, and suspended read retirement. No fixture count is a runtime result. Swift compilation, Core/App tests, mounted UI, Native and device acceptance remain **NOT_RUN**. Source publication and independent source review do not replace those acceptance gates.


## Pinkha TestFlight without local peer discovery — 2026-12-11

Release base: Pinkha 7e721162456b89bf057a46d27f1ad1b1d3eaea97.
This reapplies the previously reviewed release overlay from
dfed8b31e11e0358d8199032fb2fc2fc14a541ac, whose upstream baseline
was 7f4faf14b1d14274564a182c223d408527ce028f. The Release
configuration supplies the local discovery switch. The two original host
hooks read that switch while assembling global services before account
startup and while constructing the existing Account.Select request.
Account.Create already suppresses automatic discovery. The original
bootstrap and RPC remain responsible for cloud and custom server settings.

The separate Pinkha proxy occupies the existing platform discovery slot
and performs no peer discovery. An entitlement-only change or skipping the
existing Bonjour service would leave Heart free to fall back to zeroconf.
The compiled Heart input's discovery selector and provider match the
published originals byte for byte. Exact Account.Select source was read
from the original carrier at SHA-256
814b9c0a857df43032bf96c3fd1869570db2abfa5b25f0ceca6b798db3ed8dbd.
The source keeps network mode, configured server path, storage root,
credential and preferred-Space arguments intact. The Go framework is reused.

The Release overlay also selects the existing distribution profiles for
the application and its three extensions. Its Info.plist omits the inherited
export-exemption value pending an accurate Apple compliance determination.
Validation evidence belongs to this release checkpoint. Reverting the
operative overlay and this entry restores the previous source and signing
configuration. The original checkout and on-device data are outside this
isolated release workspace.


## R107 internal archive compiler repairs

The ccd94b8f release candidate reached Anytype compilation on Xcode 27.2.
The existing native row lookup now has module scope so the original Pinkha
navigation and table reveal can use the editor’s snapshot. Its lookup,
identity and nil handling are unchanged. Reverting this exception moves
the method back to the private extension.

The release target matches the C++ interoperability of the Hanlin and
Pinkha engine modules it imports. Main actor annotations follow the
isolation of the existing editor and UI state. The remaining repairs
unwrap the original conversion result, compare complete document type
identifiers, and split the existing SwiftUI modifier chain without
changing its order.
The remaining host updates keep existing behavior while using the typed
pasteboard options, the original HomePath equality, and a hash for the
footnote identity. Property rows keep their existing actions and layout.


## R107 physical iPad — original settings-only host chrome (2026-12-11)

Owner instruction and screenshots: Asana 1221413952052883.
Release source 6ac226ffc77bf46097418965706367df25ee847c; upstream develop observed
7f4faf14b1d14274564a182c223d408527ce028f; pinned Hanlin
73ff7415a09fa4884ac7dc7447e9a76a6b5c8548.
Explicit owner request removes always-present engine/AI controls, retains the
live-only SDK strip and uses native SettingsSectionItemView rows for engine
selection and AI connection.

Downstream-owned: PinkhaEngineSceneView, PinkhaEngineHost facade,
PinkhaAnyNative root, PinkhaAnyUI library, PinkhaMigration localization.
Narrow original host exceptions: SpaceHubCoordinatorView replaces topInset
settings chrome with the existing SDK status strip and original settings
routing; SettingsView mounts the SDK's existing settings form from a native row.
No editor, engine, bridge protocol, permission, signing, migration writer,
persistence or account contract changes. Requests are consumed after dismissal
of the originating settings surface with scene/engine and migration source
checks. Any mode reuses the same settings rows without reading the inactive
Heart profile. Existing migration actions remain available.
Rollback: revert the isolated commit including this appendix. Real App/Native
compilation, UI, iPad/iPhone, HE/EN, live/inactive bridge, both engine
directions, migration and TestFlight acceptance remain pending.

## Original Status/Tags selected-value review — R116 (2026-12-11)

- **Original ownership:** agent-e6604d60d24c436c8a635beca4de9641 / run chat-5ffd8605bd054ec092acbe84f5f2d7b9, Root R116 positive product continuation, original Status/Tags task 1221359189976854 and grant 7f0ab251. Own child 1221399243304272 stays OPEN.
- **Exact exception:** extend the original SelectPropertyListViewModel.swift and SelectPropertyListView.swift in Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Select. Add only AnytypeTests/SelectPropertySelectionReviewTests.swift and SelectPropertySelectionReviewLifetimeTests.swift. No selected-options producer, PropertiesService, SearchService, Coordinator, project target or original fixture is replaced.
- **User behavior:** the original Status/Tags sheet can show every current selected ID in publisher order, independently of catalog query results. Original searchRelationOptions(optionIds:spaceId:) supplies optional labels; missing, partial or ambiguous results stay explicit original identifiers. Local query filtering changes only the displayed projection and preserves the full membership witness, user text and original RTL/status/tag rendering.
- **Explicit deselection:** Remove from field invokes only original removeRelationOptionFromSelectedIfNeeded(_:) for the exact captured selected ID. Original global Delete, clear, selection, creation and editing remain distinct original routes. No guessed deletion, toggle retry, rollback, persistence acknowledgement or producer recovery is added.
- **Lifetime:** actual View callbacks capture model/reader/parent, original query generation, full selected membership and review generation. Disabled rendered callbacks cannot acquire mutation authority later; admitted removal consumes its rendered callback. Late label reads and stale membership/query/mode/parent callbacks cannot publish or write. Original retained mutation and shared uncertainty rules remain authoritative, including replacement before API return.
- **Conservation:** all 79 original Status/Tags App methods and all 33 other original protected source/contract/fixture bodies are preserved. New meaningful consumer fixtures use the original VM/workflow and actual rendered-action factory with controlled original protocol completions; no alternate app, renderer or native harness.
- **Parent:** preserve the complete 257,067-byte register at actual R107 final 7e721162456b89bf057a46d27f1ad1b1d3eaea97 (SHA256 edf95bf36487fd46cfa75ff57c26d0751943cff63c39983e8f82377eb707e835), appending this entry once. Current original sources were read at 92b and joined unchanged to that successor.
- **Acceptance:** source and genuine fixture authoring only. Swift compilation, App tests, mounted sheets, native persistence/reopen, RTL/keyboard/device acceptance remain NOT_RUN. The original acceptance baseline is source 7e721162456b89bf057a46d27f1ad1b1d3eaea97, Source529/Native886 and App1313 before R116. This change adds 38 App methods, without claiming their execution or replacing the full original App test plan. The recorded R122 Source attempt returned NO_DISPATCH; it is not a successful freeze or Native run. No Mac/SSH/Swift/Native/CI execution is authorized by this exception.



## Original SourceStudy focused capture navigation — R118

The existing saved-source Study now offers an explicit **Study these matching captures** action in its original searchable index. Matching remains the original BoardProjection query. Only the ordered navigation UUID list is focused; the full original Input, saved offsets, complete ordered group, hidden/link-only captures and original scope/snapshot authority remain intact. The active focus and matching position are visible. **Return to all saved captures** checks the same original capture again. If an ordinary index selection is outside the focus, that capture remains current and the UI explains the state rather than silently moving it.

The two original SourceStudy Core/View consumers and two genuine fixtures are the only four product paths changed. Actual index buttons capture the rendered index visit, raw query bytes and query revision, consume their local intent before admission, and cannot adopt a later visit or query. This includes row selection, focus, return to all, return to origin, clearing search and Close. The existing Session retires the index before its original authorized full-group read. No native action, provider, query implementation, storage layer, editor or renderer is replaced.

Original comparison, source-question and linked-document handoffs preserve the complete original group. Their real child dismissal, visibility and return validation remain authoritative. A new authorized source snapshot generation preserves focus only after the original complete ordered-group and scope validation succeeds. The original reader remains one-use; local callback admission is not a native acknowledgement.

Whole forward/inverse evidence covers eight Core and eleven App edits. All 27 protected complete bodies and all 212 existing fixture methods (124 Core / 88 App) remain exact. The 64 new meaningful methods (32 Core / 32 App) cover original navigation, full hidden-input conservation, raw query and stale-action lifetime, explicit outside-focus state, late completion, and actual original question/document controller return boundaries. Controlled fixture boundaries do not manufacture a Workspace owner or mounted native lifecycle.

The entire latest Root-qualified register prefix is preserved, followed by this one author appendix. Exact publication parent and full byte/tree readback are recorded with the source delivery. Compilation, Core/App tests, Native, mounted UI and device acceptance remain **NOT_RUN**. Source review and publication do not substitute for original runtime acceptance.


## R129 — Original SourceStudy quotation preparation through the existing QuotePlan

- Original author: agent-30674a23edc04dc3b3771c6d255c64dd; own OPEN task 1221400678200387. Exact five-path grant SHA256 35f5a678c6d5b661ad47bf73c61a073e6f15fbba9c13c10a56fbaf31261cb059.
- Current source/document parent: 7cac3b6c802de4b2786cd4c94371c83ae9302938, with original R118 source 8020eaf717613607258ebfc7a4324a6df24efa91. The entire 262,921-byte exception-register prefix is preserved once before this appendix.
- Original consumers: PinkhaResearchSourceStudy.swift, PinkhaResearchSourceStudyView.swift and PinkhaResearchWorkspaceView.swift. New canonical fixtures: PinkhaResearchSourceStudyQuotePreparationTests.swift and PinkhaResearchSourceStudyQuotePreparationLifetimeTests.swift.
- A rendered current-capture or explicitly focused-capture action preserves the complete ordered original group, payloads, raw scope, snapshot, card and Study visit. The parent stages one intent before retiring the card. Only the matching actual outer Study onDismiss may consume that intent and enter the existing QuotePlan preparation path. Nil presentation, a disappearing card and child dismissal confer no replacement authority.
- Workspace modal readiness now requires the original Study object to have been cleared by its matching outer dismissal. The shared original asynchronous full-group read is revalidated before local preparation. The existing QuotePlan/Request decides eligibility, preserves requested eligible order and exposes requested unavailable capture identities. Each insertion still requires the original explicit per-item user action and ACK; no automatic insertion, native block ordering, cursor chaining or uncertain retry is introduced.
- Full forward/inverse chains preserve all changes to the three consumers. All 33 protected bodies and all 331 prior complete fixture methods remain byte-exact. There are 22 new Core and 32 new App methods, using actual production factories, retained presentation identities and controlled original read/write closures.
- Source is frozen pending the distinct source review and actual publication custody. Swift compilation, every new and prior runtime test, mounted UI, original Native and device acceptance remain NOT_RUN. These fixtures do not fabricate an editor, SDK provider, native owner, dismissal ACK or persistence result. Original QuotePlan, insertion, WorkspaceModel, repository, renderer and provider sources are unchanged.

## Original Property selection keyboard navigation — R136

Original author: e660 / 5ffd. OPEN child: 1221401150902432 under
1221014094580415. Isolated source implementation uses actual R118 final
7cac3b6c802de4b2786cd4c94371c83ae9302938, with its complete register prefix.
Only the four original Object/File and Status/Tag list View/ViewModel consumers
and two new AnytypeTests fixture files are changed. Original producers,
services, Coordinators, SearchBar, PropertyListContainerView, SDK and existing
fixture files are preserved.

The actual existing result Buttons bind typed native FocusState identities.
Unmodified Up/Down moves among eligible current rendered actions without
selecting or writing. Return uses the original focused select/open/unlink/remove
callback once, consuming local keyboard state before focus effects or action
dispatch. Recognized Return remains handled when a stale or repeated callback
is refused. Search text, IME, Tab, Escape, Space, Delete and modified commands
retain their original path; no key handler is installed on the SearchBar or
its container and no operating-system keyboard preference is changed.

Each action checks its complete rendered snapshot, raw identifiers/Space where
present, current query/mode/presentation/model, original operation barrier and
live focus. Local focus retirement has a nonoptional context independent of
operation admission, including covered or pending states. Reentrant focus
effects are followed by a current-state check before scroll or action. Selected
reviews retain full original membership and explicit unavailable targets.
Opening and unlinking are separate Object/File focus roles; unlink is not
archive/Delete. Ambiguous duplicate catalog IDs are left in the original list
and receive no ambiguous native keyboard focus binding.

The original write/API-return, optimistic publication, uncertainty, actual
child-dismissal and replacement-VM continuation rules remain authoritative.
Keyboard cleanup neither acknowledges a write nor clears pending/unknown
outcomes. Native keyboard-navigation policy controls Button reachability;
tapping a Button is not claimed to give it native keyboard focus.

Thirty-eight new App-source methods (18 navigation, 20 lifetime) exercise the
same View adapters and original consumer factories, including controlled
pending producer returns. All 243 existing relevant whole methods are retained
without edits. Full source inverses and complete original contracts are retained
for independent review. App38, compiler, mounted keyboard, text/IME, RTL,
iPad/iPhone and Native acceptance are NOT_RUN. No whole-product catalogue or
runtime candidate is retargeted by this source-only change.

### R136 independent review correction — F1

The independent source review found that canonically equivalent Swift String
membership can replace opaque UTF8 identifiers without retiring keyboard state.
The Select consumer now retires its local keyboard token on a raw membership
change before its unchanged canonical membership and label-read guard. Original
selection semantics and producer completion rules remain unchanged.

One new lifetime fixture publishes A → canonically equivalent B → A through
the original selected-options publisher and checks that a retained Return
cannot invoke the producer. The original 38 methods are preserved; the corrected
R136 inventory contains 39 App-source methods (18 navigation, 21 lifetime).
Independent review of R136 and separate review of the F1 delta are source-clear.
Compiler, App39, mounted keyboard, text/IME, RTL, iPad/iPhone and Native
acceptance remain NOT_RUN. This isolated source publication does not retarget
a runtime candidate or satisfy a release gate.

## Yael NEXT recovery source integration — 2026-12-12

This isolated source handoff preserves both published component histories:
R129 e148df2febb718d747ae2be9e33b81a598f0c040 and
R136 f23fc2b75931e7c9d2f1aa98225963cd445a3048, from common base
7cac3b6c802de4b2786cd4c94371c83ae9302938. Component source bytes are
unchanged by integration. Both appendices above and the complete base register
prefix are retained. R139's original source review is clear; R136's independent
review and separate F1 correction review are clear. The historical R129
publication-pending wording above records its earlier freeze, not this status.

At integration, Core22 and App32 for R129 and App39 for R136 remain NOT_RUN.
The previous R138/R137 reviews are preserved as source evidence, without
retargeting their historical native cohorts or claiming runtime acceptance.
The regression owner's PR #5 and original settings, engine host, space hub
and library UI are not changed. This branch is a component handoff for the
active integration owner, not an approved release or TestFlight candidate.


## Shira V3 UI and NEXT source integration - 2026-12-13

This merge preserves UI 0aa686549de73e285c40c1ef8793a58d97b45ab7 and NEXT
e16c4ddffa7b6e594e50a2296b36556398c902c3 as real parents, including the
Sefaria edition qualification fix and the synchronized source layout.
The original Select property container keeps its compiler-required Group
around the complete current selected-value and keyboard content. The
Research workspace keeps the UI compiler chain split and the NEXT source
study quotation handoff. The Object property workflow retains nonisolated
localized text access and the NEXT keyboard lifetime logic. Both complete
exception-register appendices and their common prefix remain unchanged.
Source integration does not imply compilation, native, device or release
acceptance. The original failed Core22 evidence and pending Native52 and
App71 gates remain explicit; physical UI and TestFlight are owned by Shira.


## 2026-12-13 — Retain original Home creation after an unconfirmed homepage update

Original source finding: `HomepagePickerService.createHomepage` discarded the
complete object returned by its original `createObject` call if the following
original workspace `setHomepage` call threw. The original R3 consumer then had
only an unknown outcome, although creation had already returned an identity.

The bounded continuation retains that returned object, exact request Space,
and underlying error in `HomepageCreationFailure`. The original picker keeps
it separate from a successful homepage result. The original coordinator retains
it by the admitted presentation identity through actual dismissal, closing the
completion slot after the first terminal response. Existing retry barriers,
Space qualification, original navigation, services, SDK and Factory defaults
remain in force. No replacement writer, automatic retry, new screen, durable
journal or assertion of native outcome is added.

Product paths:
- `Anytype/Sources/ServiceLayer/HomepagePicker/HomepagePickerService.swift`
- `Anytype/Sources/ServiceLayer/HomepagePicker/HomepagePickerServiceProtocol.swift`
- `Anytype/Sources/PresentationLayer/Modules/HomepagePicker/HomepageCreatePickerViewModel.swift`
- `Anytype/Sources/PresentationLayer/Flows/HomeWidgetsCoordinator/HomeWidgetsCoordinatorViewModel.swift`

Acceptance: all 73 original Home test method bodies are retained and 12 methods
are added across the original App target's service, picker and coordinator
tests. Source preservation and diff checks pass. App compilation, all 85 Home
methods, mounted original UI, Hebrew/RTL, devices and release acceptance remain
NOT_RUN for this continuation. Original producer recovery across application
or coordinator lifetimes remains OPEN; response retention is not native
idempotence, rollback or an authoritative outcome query.

Details: `docs/validation/20261213-v3-homepage-outcome/SOURCE_HANDOFF.md`.


## Shira V3 original Settings acceptance route - 2026-12-13

Authority: AGENTS.md standing owner authorization (2026-11-19), the direct
PINKHA-SHIRA-FULL-EXECUTION-V3-PRO instruction and Shira's delegated request
to repair the original Settings acceptance helper. This is scoped source
work by Ayala; Shira owns Apple execution and release.

Source base: 127cc9b7a883cc26642394d94c4a669249200e88.
Fresh read-only upstream/develop observation:
0279aeecd250132be946f815311cc5dad3a794f6 (git ls-remote, 2026-12-13).

Narrow upstream-owned metadata hooks:
- Anytype/Sources/PresentationLayer/Modules/SpaceHub/Subviews/SpaceHubToolbar.swift:
  the existing Settings Button receives the original localized Settings
  accessibility label and one stable identifier, on both existing OS branches.
- Anytype/Sources/PresentationLayer/Common/SwiftUI/Navigation/PageNavigationBackButton.swift:
  the existing Back Button receives one stable identifier; its label, tap,
  long-press and navigation behavior remain unchanged.

These are five modifier lines in total. A downstream wrapper cannot identify
the anonymous inner native Buttons without copying or replacing their
original composition. No visible control, toolbar, storage, account or
navigation action is added, and no engine switch is moved out of Settings.

The downstream NativeApp/UITests/NativeLaunchTests.swift routing helper now
opens that original Settings route, selects the real Any menu action and
requires sheet dismissal plus a visible original Any native control. A cold
reopen already in Any is observed without a redundant switch. Startup,
readiness, menu and transition retain the original wait budgets. All 28
original test methods, fixtures and the strict empty-Heart Debug disclosure
guard remain byte-exact; the historical Tools snapshot is not rewritten.

Source checks pass. Swift/app/UI execution for this change is NOT_RUN;
the actual compiled app, original disposable preparation and device UI
remain required. A clean Heart onboarding screen has no Settings route;
the helper reports this preparation requirement and does not manufacture
an account, rewrite preferences, skip or turn it into acceptance.

Rollback is the exact inverse of this scoped commit; it leaves the earlier
settings-lifetime fix and all original journeys intact. See
docs/validation/20261213-v3-settings-acceptance/SOURCE_HANDOFF.md and
SOURCE_CHECKS.json for exact checks and the original preparation entry.


## Shira V3 original Hanlin source attachment identity - 2026-12-13

Authority: standing owner authorization and Shira's explicit scoped delegation
to Noga; base e4554f355bd062902f730e4f0b230305b7902f1d. The App build source
remains frozen while this downstream host correction is reviewed separately.

PinkhaHanlinBridgeWindowOwner now supplies its actual editor identity and native
attachment generation to the existing PinkhaHanlinExternalSceneKey. The key adds
two optional fields with nil defaults for existing callers. Reusing the native
owner with a different editor/attachment now enters the original revoke/drain and
remount path instead of returning with a suspended old scene. No original screen,
registry, transport, OAuth configuration, SDK source or account authority changes.
The existing nil-factory guard without configuration/editor/nativeOwner remains.

Thirteen original ownership test bodies remain byte-exact; three new methods
cover editor-only replacement, attachment-only replacement and logout during the
pending drain. Source conservation passes; Swift, the sixteen methods and actual
App/bridge/UI acceptance are NOT_RUN. The missing authenticated configuration
producer remains an explicit deployment/contract P0. See
`docs/validation/20261213-v3-bridge-scope/SOURCE_HANDOFF.md`.


## Pinkha V3 — qualify the returned Home object before setting Home (2026-12-13)

- Owner: Noga under Shira, conversation conv-49d39a71127443fc99200a3cd6820598. Isolated parent 6d0e25e0cb187f8b7f2cca46aa4d48d95dcf63b5.
- Original scope: HomepagePickerService, its protocol comments, and HomepagePickerServiceOutcomeTests. The original createObject/RPC/SDK/permission/Space/navigation contracts are unchanged.
- Concrete source gap: ObjectDetails protobuf conversion validates ID but not the requested Space. createHomepage used the returned ID for a second native Home write before its original consumer validated the result. An incomplete or foreign returned object could therefore reach that write. The native ID parser already rejects missing IDs; the service protocol can also return manually constructed ObjectDetails. No native reproduction is claimed.
- The service now checks nonempty returned ID and request Space plus exact raw UTF8 Space equality before setHomepage. It retains the original returned details and request in HomepageCreationFailure on rejection. Existing consumer unexpectedResult/uncertainty and duplicate suppression apply; no Home success, second write, rollback, automatic retry, navigation, new store or durable recovery is added.
- Three new genuine App methods cover missing ID/Space, foreign/canonically-equivalent Space, and the original service-to-ViewModel path. The prior five service methods and both complete original lifecycle fixture files remain unchanged: Home total is 8 + 36 + 44 = 88 authored methods. Swift/App/native/UI/device execution is NOT_RUN. Source checks and exact contract hashes are in docs/validation/20261213-v3-home-return-scope/.


## Pinkha V3 — original local Hanlin Settings (2026-12-13)

Owner: Noga under Shira, conversation conv-49d39a71127443fc99200a3cd6820598. Isolated base3be47afe643dfcc997013db4bd225c1f2226cbd0.

Two original SettingsSectionItemView rows open the existing Hanlin model and provider panels from the Application section in Heart and embedded Any. Both use the original shared HanlinApplicationContext, its application catalog and original provider Keychain/UI. Chat catalog management reuses the same panel presentation. Model picker behavior, source validation and chat/session authority remain unchanged. ExternalBridge OAuth is a separate configuration contract and is not a prerequisite for the local catalog. No new credential UI, storage, registry, endpoint, grant or transport is introduced.

SettingsView receives only the original rows and their sheet; PinkhaEngineSceneView receives one row-group call. Existing Anytype layout, external connection Settings, engine/account/Space lifetime handling and all historical appendices remain. Semantic accessibility IDs identify the two real destinations, dismissal and retry.

Ayala independently reviewed all four product deltas against3be: SOURCE_CLEAR. Source integrity and diff checks are recorded in docs/validation/20261213-v3-local-hanlin-settings/. Apple compilation, actual native Settings/provider/model behavior, credential-generation behavior, activity strip, RTL/accessibility and TestFlight remain NOT_RUN for this candidate. No source check is product acceptance.


## Pinkha V3 — original local activity and single Settings navigation (2026-12-13)

Noga under Shira; parentbe8f2266e6c24959ffda5f9b192f5fd9f7c65f7d retains the initial Settings handoff. This successor consumes canonical Hanlin SDK58a3ade7353cc083263124730e246560eeb14daa. The application-source contract changes its revision only; all original source/manifest/bootstrap/native-artifact checks and runtimeAcceptance=false remain.

The original ModelsView already has sheet Done/dismiss; the SDK facade now exposes its existing isPresentedInSheet flag with defaultfalse. Pinkha removes its extra Close header and callback. Models retain exactly one original NavigationStack/toolbar; providers/loading/error retain one navigation toolbar and sheet environment dismissal. Settings remains in the original Application section in both engines.

A single original HanlinLocalActivityStrip is placed in normal layout above the local host NavigationStack. It reads the existing agent/currentRunID/streaming/stopping state and validates the exact existing installation; no chat-open/configured state is treated as activity. The original run, Stop/drain, account, Space and editor lifetime code is unchanged. The existing SpaceHub external strip uses indicatorOnly=true, preserving its original live-lease and expiry guard while removing the extra44-point button row. Neither line overlays native controls or creates another Settings route.

Shira and Ayala reviewed these deltas: SOURCE_CLEAR only. All165 Package/lock files and363 PinkhaKit paths remain unchanged. The SDK's26 manifest inputs,643 application source path names, pbx/lock, original generator, root Package and graph are source-bound and unchanged from502. The generator invokes native Swift dump-package and is platform-sensitive; current Apple generation/check is NOT_RUN and must execute through the original installer before BFT. No fake dump or Linux graph was used. See docs/validation/20261213-v3-local-hanlin-activity/ for exact conservation and required native acceptance.


## 2026-12-13 V3: original Set creation settings retain the requested view

- Scope: one read in `Anytype/Sources/PresentationLayer/ObjectCreationSettings/Views/Selection/Dataview/SetObjectCreationSettingsInteractor.swift`, plus four new App tests and source handoff.
- Authority: explicit owner V3 development/publication authorization, reaffirmed by current root AGENTS.md; Shira assigned independent original document/navigation fixes. Historical per-file approval waits are superseded.
- Upstream-owned preimage: official Anytype 7f4faf14b1d14274564a182c223d408527ce028f and current App 3be47afe643dfcc997013db4bd225c1f2226cbd0 are identical, 7790B/SHA256 f5c664fab0ab967cecc2dc0fb318f6333272f0d2c21bd28aa6daf8fad9d73d11. Fresh official develop ref observation 0279aeecd250132be946f815311cc5dad3a794f6 is not a whole-tree comparison/adoption claim.
- Defect: initialization resolved the default object type from the document's mutable active view after capturing a separate requested view. Its initial template reader could therefore use another view's type, whereas the existing update path resolves the captured dataView.
- Narrow fix: call the original defaultObjectTypeForView(dataView) during initialization. No replacement UI, new provider, API, persistence or migration. A downstream wrapper cannot correct this private initializer's provider argument without replacing the original consumer.
- Preserved: Type Set filteredSetOf override, page fallback API, all other source bytes, writes, subscription lifecycle, permissions, original tests/fixtures and Hanlin/SDK pins.
- Verification: literal product inverse and whole register-prefix preservation; four genuine AnytypeTests methods authored, NOT_RUN; Noga source review CLEAR. No compiler, mounted UI, device or persistence acceptance claimed.
- Handoff and rollback: docs/validation/20261213-v3-set-view-scope; normal isolated commit/revert, no user-data transformation.


## 2026-12-13 V3: refresh the original Set type-template default after catalog return

- Scope: one synchronous updateTypeDefaultTemplateId() call after the original objectTypes assignment in SetObjectCreationSettingsInteractor.swift; source successor of 220464251ab7d4cf41bf5e1ed53389852a3ac42e.
- Authority and upstream classification: same original consumer and explicit owner V3 authorization as the preceding captured-view exception. No new provider, SDK/API, renderer, UI, request, writer or migration.
- Defect: provider sync invoked the default projection before the asynchronous type read returned. When previews arrived first, catalog return updated objectTypes but not the separately published typeDefaultTemplateId, leaving its original card state stale until another notification.
- Fix: recompute the existing projection in the same MainActor turn after successful catalog assignment. Existing view-specific default precedence and all original failure/lifecycle behavior remain.
- Verification: literal one-call inverse, complete 284674B register prefix and all four220 test method bodies preserved. Four additional real App methods control the two original read orders, view override and later default change. Noga SOURCE_CLEAR; all eight App methods NOT_RUN, no compiler/mounted/native acceptance.
- Evidence: docs/validation/20261213-v3-set-view-scope/CATALOG_DEFAULT.md and CATALOG_SOURCE_CHECKS.json. Normal separate commit/revert preserves the previous captured-view correction.


## 2026-12-13 V3: original template menu hosting-controller containment

- Scope: retain and contain the existing settings UIHostingController in TemplateEditingViewController.swift; two new App component tests and exact source handoff. Base 153fcbb2 preserves both preceding Set corrections.
- Authority: explicit owner V3 development/publication instruction and Shira's original document/navigation assignment; current root AGENTS.md supersedes historical per-file approval waits.
- Original preimage: all 4,006B are identical in official Anytype 7f4faf14b1d14274564a182c223d408527ce028f and current base 153fcbb2a14245324580f768e23dad255dd2fe05, SHA256 22613437a5a93a16b28feb45c428817e7846004ac2cf1cc7f606a092717b5653.
- Defect: setupView retained only hostingController.view, while setupLayout inserted that view without a child-controller relationship. The original embedded editor was properly contained, but the original settings-menu controller was not. This is source evidence, not a device-observed sheet failure.
- Fix: retain the existing controller, addChild before original view insertion, then didMove(toParent:). Original menu implementation, sheet routes, constraints, editor, selection control and weak output remain unchanged. A wrapper cannot reach this private locally-created controller without replacing the original screen.
- Verification: literal inverse restores every preimage byte; all 286,175B of the prior register remain. Two actual UIKit component methods check child/view relationships, repeated load and the original released-output path. Both NOT_RUN; no native sheet/lifetime-after-dismissal or visual acceptance. Focused peer review requested separately.
- Handoff: docs/validation/20261213-v3-template-menu-containment. No SDK/pins, acceptance controllers, original fixtures, Mac checkout or simulator changes. Revert the isolated commit for rollback; no data transformation.


## 2026-12-13 V3: Any iOS discovery uses the original per-session Bonjour host

Noga under Shira. Explicit owner V3 development/infrastructure authorization and Shira's LAN assignment authorize this isolated source candidate. App base c821f0c60a640cb2f6e8771919edcc700461caa9 and original native base 75d80ae8e6246b8313dbf5f10270a7a621618efe are retained. Fresh official upstream develop observation 0279aeecd250132be946f815311cc5dad3a794f6 is not a whole-tree parity claim.

The complete exact 49d source shows that Heart installs its existing native DNS-SD proxy while Any's SDK factory has no caller and therefore uses raw mDNS. The new native source 16c5d90bd3393dd19eac8e6f1a69875ea12e45d1 connects the SDK's existing SetDriverFactory extension point. A per-session native handle preserves Announce/Browse fields and callback/cancel/drain behavior; two three-line original mobile start hooks reject a missing iOS host. A downstream Go file cannot insert a pre-start error into these existing entry bodies without those hooks. Linux/macOS default behavior and the original SDK source remain unchanged.

App additions are shared-integration adapters: AnyDiscoveryProxyAdapter and AnyBonjourDiscoveryHost. The upstream-owned BonjourDiscoveryService receives only an explicit synchronous stop/drain operation and a queue identity to avoid self-sync; its original engine/resolver/client and Heart consumer are unchanged. A separate host wrapper cannot synchronously drain the service's private queue and remove its private lifecycle observers. GlobalServicesConfiguration adds the original-host registration at bootstrap; Info.plist adds the fixed declared _any._tcp while preserving _anytype._tcp and _pulse._tcp. The original source hooks are limited to those existing integration points; no editor, renderer, database, transport, credential store or UI is replaced.

The native Git bundle, complete 5136 source inventory, exact five-path diff, original producer map and source checks are under docs/validation/20261213-v3-any-bonjour. GCP product-core Go 1.27.4 tests ran 13/13 with race detector and exit0; they do not compile the SDK/mobile or Apple bridge. Four new App lifetime methods remain NOT_RUN. Ayala's focused Go and Swift reviews are SOURCE_CLEAR only.

This candidate requires a new complete simulator+device unified Heart/Any library retaining all 49d APIs, the new Mobile discovery interfaces and the actual SQC ServiceAccountGlobalP2PSet implementation. The historical 49d artifact is not relabeled and the missing SQC source/export is not invented. The original producer's old manifest/request correctly reject this candidate and remain untouched; an explicit reviewed successor is required. App/ABI/device LAN/sync parity, privacy prompts and both-engine lifecycle acceptance remain open. Multicast entitlements and signing gates, the Release local-discovery disable flag, package/SDK pins and live App c821/SDK 58 are unchanged. Revert this isolated source commit for rollback; no persisted-data migration.
