# Original Hanlin editor attachment identity

Source base: `e4554f355bd062902f730e4f0b230305b7902f1d`.
Owner: Noga under Shira, conversation
`conv-49d39a71127443fc99200a3cd6820598`.
The App build source remains frozen at the base during this isolated change.

## Product defect and change

`TorahEditorNativeHanlinOwner.attach` retains its native owner object while
changing `attachmentID` when its editor, session or route changes. The original
`PinkhaHanlinBridgeWindowOwner.attachSource` correctly observes changed editor
identity or attachment, suspends the previous scene and calls `refresh`.
However, the previous scene key included only the native owner object,
account, window and configuration generation. Reusing the owner therefore
produced the same key, so `refresh` returned before a replacement could join
the original retirement and restore the new source's scene.

The existing `PinkhaHanlinExternalSceneKey` now also includes the actual editor
object identity and the native owner's attachment generation. The host supplies
those two values from its already retained source witnesses. Both initializer
arguments default to `nil` for existing callers. No identity is manufactured
from a document label, OAuth subject or session grant.

The existing replacement path still revokes before awaiting, joins the original
scene/native drain, registers with the original account owner and mounts the
successor only after those checks succeed. The factory remains `nil` without an
authenticated configuration, native owner and editor. Remount and foreground
events do not connect or log in. Logout/engine retirement behavior is unchanged.

Product paths:

- `Anytype/Sources/Pinkha/AI/Bridge/PinkhaHanlinBridgeWindowOwner.swift`
- `Modules/PinkhaAnyHanlin/Sources/PinkhaHanlinUI/PinkhaHanlinExternalSceneOwner.swift`

## Acceptance required

The original `PinkhaHanlinExternalOwnershipTests` target keeps all thirteen
existing methods and their bodies unchanged. Three new methods use its actual
scene owner, original P3 client and original deterministic retirement fixtures:

- `testChangingEditorWithinSameSourceOwnerDrainsPreviousScene`
- `testChangingAttachmentWithinSameEditorDrainsPreviousScene`
- `testAttachmentReplacementCannotPublishAfterOriginalAccountClose`

The first two independently change one source identity dimension while retaining
the account, window, native owner and configuration. They require the old scene
to lose Connect immediately, the new scene to wait for original native drain,
and no new factory to run before an explicit action. The third closes the real
account owner during that drain and requires the pending replacement to fail
without reopening authority, even after a later foreground observation.

Source preservation and diff checks are recorded in `SOURCE_CHECKS.json`.
Swift compilation and all sixteen component methods are **NOT_RUN** here.
Shira owns Apple execution. Mounted editor replacement, actual authenticated
OAuth connection, active-only status strip, Settings navigation and device
acceptance remain separate runtime gates.

## Authenticated producer remains an explicit P0

The reviewed base has no caller of
`PinkhaHanlinBridgeConfigurationOwner.installAuthenticated`. The configuration
owner already preserves account publication, credential revocation and retained
drain; this change does not bypass it or invent a configuration.

SDK `502fa2a2dd14b1921ff59ef586f721f81e09714d` documents the original contract in
`docs/unified-ai-torah-20261201/PRO-03-INTEGRATION.md` section 5 and
`Services/HanlinExternalGateway/README.md`: deployment-validated HTTPS endpoints,
registered HTTPS callback, client/resource, trusted issuer-subject verification,
native account/workspace to gateway account/tenant/subject binding and actual
signed app/device identity. The gateway is a resource server, not an issuer.
Those documents record deployment/account-linking gates; they do not prove
that current production infrastructure lacks a later handoff.

The original scene browser adapter exists at
`AI_HLY/Downstream/MCP/UI/Settings/HanlinMCPWebAuthentication.swift`, used by the
original MCP Settings view. It supplies system browser presentation, not an
authenticated External Bridge configuration or canonical account link.
The live Hanlin owner was asked for the current original producer/registration
contract in shared task `1220548022593831`, story `1221446328480773`. No secret
value was requested in that task. No endpoint, identity mapping, transport,
registry, credential entry screen or token store is added by this correction.

Rollback is the exact inverse of this scoped commit. All SDK inputs, original
OAuth/lifetime mechanisms, SwiftPM locks and PinkhaKit source remain unchanged.
