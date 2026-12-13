# Original local Hanlin Settings

## Source candidate

Base: `3be47afe643dfcc997013db4bd225c1f2226cbd0`; SDK remains `502fa2a2dd14b1921ff59ef586f721f81e09714d`. Noga (`/root/noga_integration`), actual SUBAGENT under Shira / `conv-49d39a71127443fc99200a3cd6820598`.

The Application section now exposes Hanlin's existing models and provider/key panels in both original host Settings surfaces. Each row is an existing Anytype SettingsSectionItemView; the target is the original HanlinApplicationPanelView. Models preserve their own NavigationStack; providers retain the existing chat panel's NavigationStack. Dismissal is local to the presented sheet. Chat catalog settings reuse this presentation, while the original picker, validation and selected model callback remain.

The original PinkhaHanlinApplicationCatalog creates one application-scoped HanlinApplicationContext and its original Keychain service. It grants no account, document, editor or external connection authority. APISettingView at SDK502 uses its existing SecureField and HanlinCredentialEditDraft/HanlinAppProviderCredentials path; no secret fields, logger, credential store or external issuer are added here. The external OAuth deployment contract remains open separately.

## Source verification

Four product files changed. All165 Package/lock files, all363 PinkhaKit paths, the SDK contract, external connection screen and the original catalog-context initializer remain unchanged. The embedded Any Settings difference is one original row-group invocation. Existing upstream exception entries remain byte-exact. Ayala independently read the four deltas and reported SOURCE_CLEAR without a blocker; this is a source review, not compiler execution.

## Required actual acceptance

- Build the affected App/PinkhaHanlinUI against the unchanged original installed SDK502 and all original required native inputs.
- From a real authenticated Heart account and an embedded Any account, open original Settings, enter each model/provider destination, and return without changing the account, engine or mounted document.
- Verify original model/provider selection and original secure credential editing/storage, including the unchanged per-request credential-generation policy and original error path. Use only an authorized existing provider configuration or original acceptance fixture; never fabricate an issuer, key or OAuth subject.
- Verify one instance of each row, accessibility names/IDs, Hebrew/RTL, large type and original navigation behavior.
- Local activity strip integration is a separate SDK/consumer successor. This commit does not claim its positive runtime gate.

Native build, Settings journey, provider credentials, active-only strip, full App and distribution: NOT_RUN for this source candidate. Existing passes retain only their separately recorded source scope.

Rollback: inverse of this scoped commit, preserving all original source and prior appendices.
