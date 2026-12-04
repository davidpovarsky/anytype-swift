# Research modal save acknowledgment — 2026-12-04

## Source and behavior

Implementation: `c2be4f9da3ea274d43c6227b273c50c2eb6f572d`, based on
`60cccb199849444719aba1267a881090d41c80f7`.

Isolated branch: `codex/pinkha-pro02-research-modal-save-20261204`.

Three original App files were changed. Question editing previously allowed new
typing while an earlier submitted value was being saved; successful completion
then dismissed the newer unsaved draft. Topic editing and source capture also
inferred success from a shared model error, which unrelated reloads could clear.
The nonmodal mutation wrapper suppressed cancellation, allowing these sheets to
dismiss a canceled operation as though it had succeeded.

Each sheet now captures its submitted value and immediately marks its own save
as pending before scheduling asynchronous work. Inputs, cancellation, and
interactive dismissal are disabled for that pending save. A thrown or canceled
save preserves the sheet, draft, and local error and re-enables editing. The
existing stable question identity and uncertain-write retry rules remain intact.

The workspace's throwing save path delegates to the original
`EditorDocumentWriteOwner.performMutation` with the existing permissions and
repository operations, then reloads after acknowledgment. Topic save and
transfer collection return that explicit result to their sole original callers.
Nonmodal actions retain their existing error-reporting behavior.

No native owner, storage engine, repository, source retention policy, identity
model, package pin, or shared producer contract was replaced or changed.

## Exact source inputs

| File | SHA-256 |
| --- | --- |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchEditors.swift` | `101e182f929c0133ce57e7c62fec1ea713e69d024f9fd1a8fd357995d94a4ce9` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSourceCaptureView.swift` | `315facdb62ad7cd1c882799166a1ce49a0f7c4a1316aee6b0517f169f77e052e` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift` | `694f099e12a2d7067ce25df40d533f3c3731d1dbd07f22a2f76202a4e35bdcfc` |

The canonical source commit was published normally and verified remotely before
qualification. Source transfer SHA-256:
`4df05ec786a2d728eb5ff1e091ee9c9065df6fc70f8cdb32162aa7f3dc944e9d`.
All three inputs remained byte-identical during the check and match that commit.

## Checks and limits

**Syntax PASS:** Xcode 27.2's actual Swift compiler parsed the three original
App files using `swiftc -frontend -parse`. The check completed
**2026-12-04 14:47:29 UTC**, exit code 0, with an empty diagnostic log.

Whole-repository call-site inspection found one transfer-collection caller and
one topic-group caller; both were updated. It found no existing unit-test seam
for the App workspace model. No substitute native owner or test-only replacement
was introduced, and no component test result is claimed for these App changes.

Private exact-source receipt SHA-256:
`3a450a350bb42d658b448fb2464359d71e0c529d8be21c8060563c3998b99385`.

Empty syntax log SHA-256:
`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

Raw receipt and source evidence are retained privately on the qualification Mac
and development server. This public receipt contains no private logs or paths.

Syntax parsing does not establish App type checking or mounted behavior.
Pending original-App acceptance includes delayed save with editing attempts,
cancellation and permission failures, repeated submission, uncertain-write
retry, concurrent reload, keyboard/VoiceOver behavior, and cold reopen after a
successful acknowledgment. The research parents remain open.
