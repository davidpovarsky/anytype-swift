# Native App pairing for a8fed

App source: `a8fed5eafe7cf4095d087ed4ef913debdba51c3f`. UI base: `c34cde781f0d0d548450fb801d646d6d2bfc7c94`.

The normal merge keeps both parents: the prior Native runner and the current UI/App pair. This successor changes only the explicit App/UI pairing and adopts the exact current SDK source-transition helper published at `c4d0dd3cf46d639d5fb5752c47f4271fa807c58c`. Its path is `Tools/PinkhaV3FootnoteAcceptance/a8fed/sdk_source_transition.py`; its SHA-256 is `902582278d2f10a1901cd14a66ce1bad8829ac891ef1ab73f9691313313b7d18`.

The helper separately verifies the original c821 installer, e1f2 consumer check, and actual a8fed consumer check and return. The 134 pins preserve all 128 earlier inputs. This does not relabel the original installer as an a8fed execution.

The original 28 NativeLaunch methods, History method, Settings scope, completion/cancel scopes, TLS fixtures, method map, and current_ui b7c bodies remain unchanged. The successor therefore has 31 NativeLaunch declarations plus one History declaration. Thirty-three existing portable admission controls passed. A broad initial discovery additionally tried the separate activity fixture suite without its required fixture-root environment and failed at import; that setup failure is retained separately, and the unrelated fixture suite was not claimed as rerun acceptance.

No Apple build, simulator, native test, or product acceptance was performed for this tooling successor. Actual App build and matching Native runner build, provenance, signatures, resource admission, and owned process return remain required. The current UI c34 build is not a build of this separate NativeApp runner.
