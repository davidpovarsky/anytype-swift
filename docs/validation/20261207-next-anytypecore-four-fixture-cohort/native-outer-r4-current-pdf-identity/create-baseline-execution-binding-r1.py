import ast,base64,copy,datetime,difflib,hashlib,json,os,stat,subprocess
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'anytypecore-four-fixture-cohort-preclaim'
N=A/'native-controller-r3-current-pdf-identity'
O=A/'native-outer-r4-current-pdf-identity'
D=O/'baseline'
PREFIX='docs/validation/20261207-next-anytypecore-four-fixture-cohort/'
OWN_INTAKE=json.loads("{\"schema\":\"pinkha.core40-baseline-held-peer-source-intake/1\",\"agentId\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"runId\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"conversationId\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"asana\":{\"task\":\"1221258390677659\",\"modified_at\":\"2026-12-08T01:54:44.740Z\",\"completed\":false,\"notesBytes\":36682,\"notesSHA256\":\"5297d19abd9e6a3e333899052f164b77086aca4c900bae69b6780e5779bbf536\",\"startNote\":\"[Core40 baseline current held-peer source binding — active]\\nActual Engine agent-e5f3e53795564c35a8d9e0db3f7368b4 / run chat-3c33b21eeb3f4aae90058dc1f3074308 has read Root grant1d06355b41b8cc491680be38f05b37c0b93974d6ab00b0b4da29209f3869ee60 in full. Root exact binding acceptance d6bd48ef and independent PDF peer c2659831 are retained. Fresh01:54UTC GCP scope/HB, task and Git7ddf686f confirm all four new execution-bound paths absent and no matching source writer.\\nOnly a separate baseline native-spec.execution-bound.json, gcp_launcher.execution-bound.py and inert allocation/launch templates will be created. Bind actual held Research2624MiB/2304MiB with bacc custody/d73 recovery evidence; retain Root256/256 and conservative actual PDF8af6 floor1184/1792. Original controller6d13, both original native specs, candidate files, all188 protected bodies, original72/40/15inputs/3pins1028 and all18 launcher helpers stay exact. Reuse the original676e nine pure author helpers and complete byte inverses. All actual grants/statuses remain false/UNBOUND; source64MiB/256MiB, Native0/Mac0. Fresh actual admission and separate one-use Root authority remain required. Research sealed producer custody still awaits independent full read and disposition; no hold release is inferred.\",\"startMarkerCount\":1},\"git\":{\"ref\":\"refs/heads/codex/chatgpt-wave15-next-anytypecore-cohort40-20261207\",\"node_id\":\"REF_kwDOTOG_cdoAQnJlZnMvaGVhZHMvY29kZXgvY2hhdGdwdC13YXZlMTUtbmV4dC1hbnl0eXBlY29yZS1jb2hvcnQ0MC0yMDI2MTIwNw\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/refs/heads/codex/chatgpt-wave15-next-anytypecore-cohort40-20261207\",\"object\":{\"sha\":\"7ddf686f63acc46fdd2ff5928287fb23923b4929\",\"type\":\"commit\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/commits/7ddf686f63acc46fdd2ff5928287fb23923b4929\"}},\"gcpFreshScope\":{\"atUTC\":\"2026-12-08T01:54:00.712646+00:00\",\"host\":\"development-server\",\"uid\":0,\"outputs\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/native-spec.execution-bound.json\",\"exists\":false,\"lexists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/gcp_launcher.execution-bound.py\",\"exists\":false,\"lexists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/root-allocation.execution-bound.template.json\",\"exists\":false,\"lexists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/launch-spec.execution-bound.template.json\",\"exists\":false,\"lexists\":false}],\"heartbeat\":{\"chat-3c33b21eeb3f4aae90058dc1f3074308\":[{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json\",\"record\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"state\":\"waiting\",\"stage\":\"Atomic exact binding delivered cff5b100/2c5e6683; ready for next Root Core40 source-only allocation\",\"evidence\":\"Proofc6324d11/readback518dbfd8;32 full bodies1,357,408 B exact,42 current/144 old preserved. Atomic final Asana note once; PDF focused peer has fixed refs. Source64/256 Native0 Mac0.\",\"at\":1796694564,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796683698}}],\"chat-244d5457ef784b1384cfaa7e4fc4d880\":[{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-244d5457ef784b1384cfaa7e4fc4d880.json\",\"record\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-244d5457ef784b1384cfaa7e4fc4d880\",\"state\":\"working\",\"stage\":\"NEXT106 SENT; Atomic binding peer active, Core40 exact peer clear, Heading one custody grant active\",\"evidence\":\"106 SENT1a25351c05db68f7 01:43:16Z; next02:13:16Z. Atomic4c9+7bfb/bindc632; Core40public7dd/peerc265. Headingactorc828 Root88b3; onecustodygrantbacc, held2624/2304. Native0.\",\"at\":1796694225,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-47d24eb4e77347f6a89ad79ed46edd17\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796504269}}],\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\":[{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-f4487ab8e6b34c8dabbdda5d676e76ed.json\",\"record\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"state\":\"working\",\"stage\":\"Atomic exact binding peer ceb90dc2 complete; original69/10 intact, fixed public16 bodies exact; ready next authorized product/acceptance task\",\"evidence\":\"Atomic ceb90dc2/mechanical907acad5/public3a90d052;16 Git bodies556345B,214 protected,235 stable reads; fresh2c5. Core40 c2659831 complete. Source160/256 Native0 Mac0, no release.\",\"at\":1796694666,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO / PDF R2\",\"first_at\":1796683685}}],\"chat-b7578f4c020e43849da5337f9fd906ab\":[{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-b7578f4c020e43849da5337f9fd906ab.json\",\"record\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-b7578f4c020e43849da5337f9fd906ab\",\"state\":\"working\",\"stage\":\"Heading current-state custody actual sealed; independent read pending\",\"evidence\":\"aee4 PASS01:51:26;dc7f archive485963673B/1651/40117252348logical. Producer complete; independent Mac verification pending. HistoryFAILED/causeUNATTRIBUTED. Mac2624/2304+GCP256/512 held; no Native/release.\",\"at\":1796694787,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-30674a23edc04dc3b3771c6d255c64dd\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"Anytype Pinkha original research workspace\",\"first_at\":1796504342}},{\"path\":\"/var/lib/project-heartbeat/sessions/3194dbe797fdfeb8ff52ebb764a6ebc0--chat-b7578f4c020e43849da5337f9fd906ab.json\",\"record\":{\"project\":\"Anytype/Pinkha\",\"project_id\":\"3194dbe797fdfeb8ff52ebb764a6ebc0\",\"run\":\"chat-b7578f4c020e43849da5337f9fd906ab\",\"state\":\"stopped\",\"stage\":\"Reporting spelling correction only; actual run continues under canonical Anytype / Pinkha\",\"evidence\":\"The single05:40 report used a noncanonical project spelling. No separate project work or worker; same verified conversation/agent/run continues under Anytype / Pinkha.\",\"at\":1796622185,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-30674a23edc04dc3b3771c6d255c64dd\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"Anytype Pinkha original research workspace\",\"first_at\":1796622000}}]},\"sourceFiles\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-controller-r3-current-pdf-identity/baseline/native-spec.json\",\"bytes\":13898,\"sha256\":\"bcca4ae12badeae98a6a124060689e296883a15e38a0e3c56a01e461efa715b5\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-controller-r3-current-pdf-identity/baseline/root-allocation.template.json\",\"bytes\":1141,\"sha256\":\"14b90487f16987452b6a6b2a334fcb49e18addc3ba5e44e7b267f4563d2ba9ff\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-controller-r3-current-pdf-identity/baseline/run_original_anytypecore_cohort.py\",\"bytes\":81890,\"sha256\":\"6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-controller-r3-current-pdf-identity/baseline/run_original_anytypecore_cohort.py.diff\",\"bytes\":1765,\"sha256\":\"b7e5dc7c990e5f4ee55c3a491c4a1cd1610f57b0b0afe1b6ea6b4e1b4c3b1f18\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/cancel_native.py\",\"bytes\":2774,\"sha256\":\"5464c7289931b2244c49a20f19278ca9097386d3fa04f6efe424c54d158958da\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/cancel_native.py.diff\",\"bytes\":988,\"sha256\":\"c16a8402cb1d8c95d5e6c4e78e1a67ffdac0675719bba462217fac1847f74932\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/control_bootstrap.py\",\"bytes\":12742,\"sha256\":\"a89639ef11210c15c19a9ff6d8729104093db7c2fe1aaecaea6cf04822e04cc6\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/control_bootstrap.py.diff\",\"bytes\":2217,\"sha256\":\"973525f73900c0488b456358962b018dcd7ce33afcb6faf80d2739b949418a1a\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/existing-ubuntu-mac1-route-r3.json\",\"bytes\":2401,\"sha256\":\"5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/gcp_launcher.review-bound.py\",\"bytes\":31302,\"sha256\":\"d5f4d8bbd283fc6d5ed930ca8c13f248a9eaa40d887eb608af36b06428066aba\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/gcp_launcher.review-bound.py.diff\",\"bytes\":15284,\"sha256\":\"8a7186e4f1b17d8151cbd3b4b89225b954b7e3090876a0af9b3db1de3d46c7ec\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/gcp_launcher.template.py\",\"bytes\":31243,\"sha256\":\"085b8820b4743689127713a1cc9c63481913c4c4e35b99d7d6bdd61ecad5d159\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/gcp_launcher.template.py.diff\",\"bytes\":18276,\"sha256\":\"a773bf0125093759b81dda33d8f4b8c169fadfb2f2bb82890cc1ebc8ef8d8982\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/launch-spec.review-bound.template.json\",\"bytes\":11890,\"sha256\":\"04d3751475bfa9dc7446faf6f8ec8922955c6c538e16d1c85b69416514e8fbb2\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/launch-spec.review-bound.template.json.diff\",\"bytes\":3137,\"sha256\":\"8122128c9137576a96997486799eaf3ee003d722bdaf9e1d3e9c9cd1de5db4e0\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/launch-spec.template.json\",\"bytes\":11804,\"sha256\":\"bb00f594bcfc74a6fc850568525a4094567e32556af2570c2040d783027b61db\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/native-spec.json\",\"bytes\":13898,\"sha256\":\"bcca4ae12badeae98a6a124060689e296883a15e38a0e3c56a01e461efa715b5\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/read_native_closure.py\",\"bytes\":10552,\"sha256\":\"6cb42a34bf5eaecb75acb2ceca386b64ac55d6ef30640dd2bc4070ad9ec90a3e\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/read_native_closure.py.diff\",\"bytes\":1312,\"sha256\":\"3c40c67e304b8d60e4cec8ba5a16e9e357d5a3ffaca867cd01ea47789f859018\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/remote_supervisor.py\",\"bytes\":19775,\"sha256\":\"7205c1a073db9792fdd8276da0a792b714a09b1024add10d4b6021647690b792\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/remote_supervisor.py.diff\",\"bytes\":1881,\"sha256\":\"a24a499f9164bdafb8455b202e3f4c3e0bd5d5aa92a87122708a80ddb65a00c7\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/root-allocation.review-bound.template.json\",\"bytes\":1168,\"sha256\":\"9506856bd2f68c189d2073da6242f688306b04155823816114038870cc3e07ff\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/root-allocation.review-bound.template.json.diff\",\"bytes\":876,\"sha256\":\"6752363c824521d7f2d06fce1e29861d02067633d011601f9c32acca716dce0c\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/root-allocation.template.json\",\"bytes\":1141,\"sha256\":\"14b90487f16987452b6a6b2a334fcb49e18addc3ba5e44e7b267f4563d2ba9ff\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/cancel_native.py\",\"bytes\":2775,\"sha256\":\"5a6ef90e2a4b1d02029fc63cd4f4ef8fc4fa39f5a44f5a15bd4ab03bfe3e125a\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/cancel_native.py.diff\",\"bytes\":994,\"sha256\":\"e6a13726f41e6eeaab5ce1b78322dca34624dcd289a4ce5b2cf96a132a83dd87\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/control_bootstrap.py\",\"bytes\":12745,\"sha256\":\"8ba30dbc73f8b8a9a1e2c0baae715d1829f99bb0d9ca39b4524d2874db5241e8\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/control_bootstrap.py.diff\",\"bytes\":2225,\"sha256\":\"6554353fe71081cc6c8989c7db6677cb96284f5134b6def474611f8e0005f229\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/existing-ubuntu-mac1-route-r3.json\",\"bytes\":2401,\"sha256\":\"5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/gcp_launcher.review-bound.py\",\"bytes\":31484,\"sha256\":\"ab9e68a3e8f79320aa98ffabaff6cf33710dd079eedabb9801da64dc8ce703e1\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/gcp_launcher.review-bound.py.diff\",\"bytes\":15351,\"sha256\":\"10a3a97c908d4eb14cbfb7e154ffeb112dbb66b40306addb8ff718f5d260c344\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/gcp_launcher.template.py\",\"bytes\":31425,\"sha256\":\"bb150ba0a9e7c16bb425d266f97f0aa14b1636ca92f32310e37c2704c4ad15b1\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/gcp_launcher.template.py.diff\",\"bytes\":18350,\"sha256\":\"ed939c89feee1717c7c9e44d5aab091e9c1b3b6757059a8b01646c4df99ddb9b\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/launch-spec.review-bound.template.json\",\"bytes\":11906,\"sha256\":\"17caa9b7461520b9d3df0a1e70d479060c852bdfb2b23b94ac265cfec7655264\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/launch-spec.review-bound.template.json.diff\",\"bytes\":3142,\"sha256\":\"93d7a4a99be5832ed7a34483a102d87767db81cdfb4046a286f49265d6ac7d72\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/launch-spec.template.json\",\"bytes\":11820,\"sha256\":\"f94791784150dec98868c313199d5f5851d0253312a2ddbc0b9eb09283359222\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/native-spec.json\",\"bytes\":13912,\"sha256\":\"698c6af3dba855fcf265ffaa44c9cadf99683b823b95fca48d154b0ca569fdb1\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/read_native_closure.py\",\"bytes\":10556,\"sha256\":\"c04a572a6af10f857cd903ebacf16d87a6941fdaa89514616443566f53b9e4cb\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/read_native_closure.py.diff\",\"bytes\":1320,\"sha256\":\"09a1d61ba379d00e19755b6bdf37e46fa649c37fdeff84b94a33e8352a5b65f7\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/remote_supervisor.py\",\"bytes\":19782,\"sha256\":\"c1b9772e35559039a320766f0a67479eaf1c6b88250e86adddacee5b9aeb75e4\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/remote_supervisor.py.diff\",\"bytes\":1889,\"sha256\":\"4babaca9ac0ea50313bc21ccf83ea16fb27390eb6b20fca1d00322bcbfcce860\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/root-allocation.review-bound.template.json\",\"bytes\":1179,\"sha256\":\"c64443948b492342d37f973c3b20f1e40def84e7ba5a379467f5ce2a0d4df866\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/root-allocation.review-bound.template.json.diff\",\"bytes\":878,\"sha256\":\"b9bf219cc6ab609ea87bb20858eb798d19cfe2fadadc228c4baa06ee515d725d\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/root-allocation.template.json\",\"bytes\":1152,\"sha256\":\"3efe1b3fec0e4ab6c76a86e57437e731836505c586b2beefd740ac4c8ab16d8a\"}],\"readerCandidates\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r1-actual-failure-observation-r1/local-reader-preparation-js-parse-diagnostic-r1.json\",\"bytes\":155},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r1-actual-failure-observation-r1/whole-reader-source-inverse-r1.json\",\"bytes\":6655},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r1-independent-custody-r1/actual-final-reader-closure-job-r1.json\",\"bytes\":1936},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r1-independent-custody-r1/authorized-final-reader-closure-invocation-r1.py\",\"bytes\":12969},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r1-independent-custody-r1/final-reader-closure-whole-inverse-r1.json\",\"bytes\":17251},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r1-independent-custody-r1/launch-own-observer-closure-r1.py\",\"bytes\":7057},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r1-independent-custody-r1/read-own-observer-closure-r1.py\",\"bytes\":795},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r1-independent-custody-r1/reader.diff\",\"bytes\":37182},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-fresh-original-canonical-admission-r1.json\",\"bytes\":1500833}],\"matchingGCPProcesses\":[]},\"readOnlyConnectorDiagnostics\":[{\"stage\":\"parallel fresh GCP scope and original JSON reads\",\"error\":\"MCP -32603 Internal error for both read-only requests; no mutation requested\"}],\"sourceOnlyMiB\":[64,256],\"NativeMiB\":[0,0]}")
ACCEPTED_DOCS=json.loads("[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/root-exact-review-bound-source-review-r1/complete-six-fixed-public-bodies-r1.json\",\"bytes\":101658,\"sha256\":\"93e0c290278fede05081e9ca6be04760dcb74f51549e6fdaeea12fb609792d43\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/root-exact-review-bound-source-review-r1/fresh-baseline-binding-ownership-r1.json\",\"bytes\":48468,\"sha256\":\"c7541bb8e48877bbb1dd25bfc1d4a4d02623246ed91290be6d2cf1bc86900b6e\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/root-exact-review-bound-source-review-r1/root-complete-exact-bound-source-review-r1.json\",\"bytes\":119771,\"sha256\":\"d6bd48ef0b65bf361d107e8c0634564d1138d03fa49c460cd00e2b3f4ec9e09a\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/REVIEW.md\",\"bytes\":2909,\"sha256\":\"91819e004f14e36a2f7522ea756fb40157c96e05e4b1b7e60c2d087b69a5b90e\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/fresh-branch-and-source-closure-r1.json\",\"bytes\":2589,\"sha256\":\"1fe688019dafba400c56afa84c0a509523d1275df1023cdc75b2de9a73df6e16\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/heartbeat-and-root-inbox-delivery-r1.json\",\"bytes\":1409,\"sha256\":\"c0ad26daa7382a293e45d542089b0be482437b7b2e5f93875331d67e1c27a84b\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/independent-mechanical-source-review-r1.json\",\"bytes\":320024,\"sha256\":\"2d613b0728b2ca6da0c9e1cbc1abe3f38825da2aed0faf6e7ba59416e37e2b7e\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/independent-source-checker-r1.py\",\"bytes\":18903,\"sha256\":\"b66b3ee7c6b9d0db9e2837c2950e2cc2e7cf37c3affc6f1edee6e3656328e741\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/independent-source-review-r1.json\",\"bytes\":18334,\"sha256\":\"c26598318dea2b12c9c27ed014254b46cd4ccdbbed5e77cf065c64ef9caa8310\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/preliminary-schema-reporter-diagnostic-r1.json\",\"bytes\":1906,\"sha256\":\"ee3cd5a7061cf8e24dc7e138e3169958d20096eaa22931534e17d54f2e41396e\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/public-readback-batch-0-r1.json\",\"bytes\":4107,\"sha256\":\"d9e1fa98d5cea361bb2b7b9055342ba3841ca1e835aca255a3dde9c4c87c92f1\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/public-readback-batch-1-r1.json\",\"bytes\":1491,\"sha256\":\"ecd7e2ce3330a77a7a5d60fd16b5fe218d1246c4af50947952635faca13fb942\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/public-readback-batch-2-r1.json\",\"bytes\":2119,\"sha256\":\"d3078ecb8592329be449ef63e862424da1607bde9f3ef3e2dd92b34bafb095fd\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-exact-root-binding-peer-r1/root-exact-binding-peer-allocation-r1.json\",\"bytes\":2158,\"sha256\":\"4eeed8d6d999b5940c9b2a4b774cd2f8158d868c371f0015be0af6a2918096c2\"}]")
CUSTODY_INPUTS=json.loads("[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/root-one-heading-cold-r2-current-state-custody-grant-r2.json\",\"bytes\":6655,\"sha256\":\"bacc032b715795a4470946a11fd2d52f529cea11e1368dcfe2299702b8df04bf\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/root-one-idempotent-current-state-custody-recovery-r1.json\",\"bytes\":2534,\"sha256\":\"d73b803e7b0ea39fc6b29d63519919e36dc0d8e46a48cb506550de61d94b8f50\"}]")
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def ident(s): return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(p):
 p=Path(p); s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes()
 assert len(b)==s.st_size and ident(s)==ident(p.lstat()),str(p)
 return b
def info(p,b=None):
 if b is None:b=read(p)
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':blob(b)}
def encoded(j):return (json.dumps(j,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
def transform(p,b,ops):
 initial=b; records=[]
 for old,new,count in ops:
  x=old.encode(); y=new.encode()
  assert b.count(x)==count,(str(p),old,b.count(x),count)
  offsets=[]; start=0
  while True:
   i=b.find(x,start)
   if i<0:break
   offsets.append(i);start=i+len(x)
  before=sha(b);b=b.replace(x,y)
  records.append({'old':old,'new':new,'occurrences':count,'byteOffsetsBefore':offsets,'sha256Before':before,'sha256After':sha(b)})
 back=b
 for r in reversed(records):
  assert sha(back)==r['sha256After']
  assert back.count(r['new'].encode())==r['occurrences']
  back=back.replace(r['new'].encode(),r['old'].encode())
  assert sha(back)==r['sha256Before']
 assert back==initial
 return b,{'parent':info(p,initial),'childBytes':len(b),'childSHA256':sha(b),'operations':records,'wholeForwardAndReverseExact':True}
def functions(b):
 s=b.decode();t=ast.parse(s)
 return {n.name:ast.get_source_segment(s,n).encode() for n in t.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def reviews(b):
 t=ast.parse(b); v=[n.value for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='expected_reviews' for x in n.targets)]
 assert len(v)==1
 return ast.literal_eval(v[0])



# Reuse the accepted pure author helpers; do not import or run any generated runtime.
ORIGINAL=A/'native-outer-r3-module-lock-baseline-r2/create-root-review-binding-r1.py'
original=read(ORIGINAL)
assert len(original)==23742 and sha(original)=='676e42b58e2feeac23b332686b20c2f76b7ee6da8fac82d77ed06dc486dcd85a'
selfraw=Path(__file__).read_bytes()
helperNames=['sha','blob','ident','read','info','encoded','transform','functions','reviews']
oldFunctions=functions(original);newFunctions=functions(selfraw)
assert set(newFunctions)==set(helperNames)
for name in helperNames:assert oldFunctions[name]==newFunctions[name],name

grantPath=O/'root-baseline-current-held-peer-binding-allocation-r1.json'
grantRaw=read(grantPath)
assert len(grantRaw)==5734 and sha(grantRaw)=='1d06355b41b8cc491680be38f05b37c0b93974d6ab00b0b4da29209f3869ee60'
grant=json.loads(grantRaw)
assert grant['ownerAgent']==OWN_INTAKE['agentId'] and grant['ownerRun']==OWN_INTAKE['runId']
assert grant['sourceAllowanceMiB']==[64,256] and grant['NativeAllowanceMiB']==[0,0]
assert grant['MacActionsAuthorized'] is False and grant['resourceReleaseAuthorized'] is False
assert grant['heldResearchMiB']==[2624,2304]
rootReviewPath=Path(grant['acceptedExactBinding']['path'])
assert info(rootReviewPath)['sha256']=='d6bd48ef0b65bf361d107e8c0634564d1138d03fa49c460cd00e2b3f4ec9e09a'
priorProofPath=O/'root-review-binding-r1.json'
priorProofRaw=read(priorProofPath)
assert len(priorProofRaw)==119510 and sha(priorProofRaw)=='4385b2e441050cb0685d7437cbf8ba7eafeaf78a24b147c94a3906de57c043cb'
priorProof=json.loads(priorProofRaw)
assert len(priorProof['protectedBeforeAfterExact'])==188
protected={}
physical={}
for row in priorProof['protectedBeforeAfterExact']:
 p=Path(row['path']);b=read(p)
 assert info(p,b)==row,(str(p),'prior188')
 protected[str(p)]=row;physical[str(p)]=ident(p.lstat())
priorIndexPath=O/'root-review-binding-publication-input-r1.json'
priorIndex=json.loads(read(priorIndexPath))
for row in priorIndex['rows']:
 p=Path(row['path']);b=read(p)
 assert len(b)==row['bytes'] and sha(b)==row['sha256'] and blob(b)==row['gitBlobSHA'],str(p)
 protected[str(p)]=info(p,b);physical[str(p)]=ident(p.lstat())
for row in ACCEPTED_DOCS+CUSTODY_INPUTS:
 p=Path(row['path']);b=read(p)
 assert len(b)==row['bytes'] and sha(b)==row['sha256'],str(p)
 protected[str(p)]=info(p,b);physical[str(p)]=ident(p.lstat())
for p in [grantPath,priorProofPath,priorIndexPath,O/'root-review-binding-public-full-readback-r1.json',ORIGINAL]:
 protected[str(p)]=info(p);physical[str(p)]=ident(p.lstat())
assert len(CUSTODY_INPUTS)==2
custodyGrantRow=next(x for x in CUSTODY_INPUTS if x['sha256'].startswith('bacc032b'))
recoveryRow=next(x for x in CUSTODY_INPUTS if x['sha256'].startswith('d73b803e'))
custodyGrant=json.loads(read(custodyGrantRow['path']));recovery=json.loads(read(recoveryRow['path']))
assert custodyGrant['heldMacMiB']==recovery['heldMacMiB']==[2624,2304]
assert custodyGrant['nativeInvocationsAuthorized']==0 and recovery['NativeAuthorized'] is False
assert custodyGrant['resourceReleaseAuthorized'] is False and recovery['resourceReleaseAuthorized'] is False
assert recovery['originalGrantSHA256']==custodyGrantRow['sha256']

# Refresh only local source ownership, direct heartbeat files and create-only output absence.
ancestors={os.getpid()};cur=os.getppid()
while cur>1 and cur not in ancestors:
 ancestors.add(cur)
 try:cur=int(Path('/proc/'+str(cur)+'/stat').read_text().split(') ',1)[1].split()[1])
 except (OSError,ValueError,IndexError):break
ps=subprocess.run(['ps','-eo','pid=,ppid=,args='],capture_output=True,text=True,check=True,timeout=5).stdout
tokens=['native-spec.execution-bound.json','gcp_launcher.execution-bound.py','create-baseline-execution-binding-r1.py','root-allocation.execution-bound.template.json','launch-spec.execution-bound.template.json']
matches=[]
for line in ps.splitlines():
 parts=line.strip().split(None,2)
 if len(parts)==3 and int(parts[0]) not in ancestors and any(token in parts[2] for token in tokens):
  matches.append({'pid':int(parts[0]),'ppid':int(parts[1]),'args':parts[2]})
assert not matches,matches
OWN_INTAKE['prewriteAtUTC']=datetime.datetime.now(datetime.timezone.utc).isoformat()
OWN_INTAKE['prewriteMatchingGCPProcesses']=matches
OWN_INTAKE['prewriteCanonicalHeartbeats']=[]
for run in ['chat-3c33b21eeb3f4aae90058dc1f3074308','chat-f4487ab8e6b34c8dabbdda5d676e76ed','chat-b7578f4c020e43849da5337f9fd906ab','chat-244d5457ef784b1384cfaa7e4fc4d880']:
 p=Path('/var/lib/project-heartbeat/sessions')/('7853a1da0910baa288f733d9bac9188b--'+run+'.json')
 b=read(p);OWN_INTAKE['prewriteCanonicalHeartbeats'].append({'file':info(p,b),'body':json.loads(b)})
for path in grant['newFiles']:assert not os.path.lexists(path),path

oldSpecPath=N/'baseline/native-spec.json'
oldSpec=read(oldSpecPath)
assert oldSpec==read(D/'native-spec.json')
assert sha(oldSpec)=='bcca4ae12badeae98a6a124060689e296883a15e38a0e3c56a01e461efa715b5'
controllerPath=N/'baseline/run_original_anytypecore_cohort.py'
assert sha(read(controllerPath))==grant['nativeControllerUnchanged']=='6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5'
so=json.loads(oldSpec);sn=copy.deepcopy(so)
assert so['source']==grant['baselineSource']=='b766e38a3f84b359d59e992eb513fbce54ee0e54'
assert 'executionBinding' not in so
assert len(so['peers'])==3
researchOld=next(x for x in so['peers'] if x['label']=='research')
assert researchOld['agent_id']=='agent-30674a23edc04dc3b3771c6d255c64dd'
assert (researchOld['diskBytes'],researchOld['memoryBytes'])==(64*1024**2,256*1024**2)
researchNew=copy.deepcopy(researchOld)
researchNew['diskBytes']=2624*1024**2
researchNew['memoryBytes']=2304*1024**2
researchNew['note']=('Research Mac source64/256 plus original Native2560/2048 remains held as2624/2304 through actual current-state custody and independent Root disposition. Custody grant '+custodyGrantRow['sha256']+' and recovery '+recoveryRow['sha256']+' authorize no new Native or resource release. Separate GCP256/512 is not a Mac allocation.')
sn['peers']=[researchNew if x['label']=='research' else copy.deepcopy(x) for x in so['peers']]
assert sn['peers'][0]==so['peers'][0] and sn['peers'][2]==so['peers'][2]
assert (sn['peers'][0]['diskBytes'],sn['peers'][0]['memoryBytes'])==(256*1024**2,256*1024**2)
assert (sn['peers'][2]['diskBytes'],sn['peers'][2]['memoryBytes'])==(1184*1024**2,1792*1024**2)
assert sn['sourceReview']['newControllerReview']=='UNBOUND_SEPARATE_ROOT_REVIEW_REQUIRED'
sn['sourceReview']['newControllerReview']='bee8b7de6b43ba60cf8fa8803877078b4514a461c88375522fc32628f1bd5556'
sn['executionBinding']={
 'schema':'pinkha.core40-baseline-current-held-peer-source-binding/1',
 'sourceAllocation':info(grantPath),
 'sourceEditorAgent':OWN_INTAKE['agentId'],'sourceEditorRun':OWN_INTAKE['runId'],
 'currentHeldPeer':{'agent_id':researchNew['agent_id'],'conversation_id':researchNew['conversation_id'],
   'diskBytes':researchNew['diskBytes'],'memoryBytes':researchNew['memoryBytes'],
   'custodyGrant':info(custodyGrantRow['path']),'idempotentRecovery':info(recoveryRow['path']),
   'independentActualCustodyDisposition':'PENDING_SEPARATE_ROOT_ACCEPTANCE_NO_RELEASE_INFERRED'},
 'NativeAuthorized':False,'MacActionsAuthorized':False,'resourceReleaseAuthorized':False,
 'actualNativeGrant':'UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',
 'freshActualCapacityAndOwnershipRequired':True,
 'sourceOnlyDiskBytes':64*1024**2,'sourceOnlyMemoryBytes':256*1024**2}
newSpec=encoded(sn)
newSpec,specInverse=transform(oldSpecPath,oldSpec,[(oldSpec.decode(),newSpec.decode(),1)])
specUndo=copy.deepcopy(json.loads(newSpec))
specUndo['peers']=so['peers'];specUndo['sourceReview']['newControllerReview']=so['sourceReview']['newControllerReview'];del specUndo['executionBinding']
assert specUndo==so
assert sn['status']=='SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT'
assert sn['resultPolicy']==so['resultPolicy'] and sn['resultPolicy']['candidateAuthorized'] is False
assert len(sn['inputs'])==15 and sum(x['bytes'] for x in sn['inputs'])==722766
assert sn['inputs']==json.loads(read(N/'candidate/native-spec.json'))['inputs']
assert sn['originalPackage']['phaseFiles']==72 and sn['methods']==40 and len(sn['expectedCases'])==40
assert sn['dependencies']['pins']==3 and sn['dependencies']['trackedEntries']==1028
inputRows=[]
for x in sn['inputs']:
 p=N/'inputs'/x['path'];b=read(p)
 assert len(b)==x['bytes'] and sha(b)==x['sha256'] and str(p) in protected
 inputRows.append(info(p,b))
actualInputFiles=[p for p in sorted((N/'inputs').rglob('*')) if p.is_file()]
assert sorted(str(p) for p in actualInputFiles)==sorted(x['path'] for x in inputRows)
assert not os.path.lexists(N/'inputs/qualified-baseline-disposition.json')

oldLauncherPath=D/'gcp_launcher.review-bound.py'
oldLauncher=read(oldLauncherPath)
assert sha(oldLauncher)=='d5f4d8bbd283fc6d5ed930ca8c13f248a9eaa40d887eb608af36b06428066aba'
newLauncher,launcherInverse=transform(oldLauncherPath,oldLauncher,[
 ('NATIVE_SPEC_SHA="'+sha(oldSpec)+'"','NATIVE_SPEC_SHA="'+sha(newSpec)+'"',1),
 ('TRANSPORT_ROOT/"native-spec.json"','TRANSPORT_ROOT/"native-spec.execution-bound.json"',2)])
oldRuntimeFunctions=functions(oldLauncher);newRuntimeFunctions=functions(newLauncher)
assert len(oldRuntimeFunctions)==18 and oldRuntimeFunctions==newRuntimeFunctions
assert reviews(oldLauncher)==reviews(newLauncher)
assert newLauncher.count(b'"native-spec.json":(TRANSPORT_ROOT/"native-spec.execution-bound.json",NATIVE_SPEC_SHA)')==1
reviewRows=[]
for name,row in reviews(newLauncher).items():
 b=read(row['path']);assert sha(b)==row['sha256']
 reviewRows.append({'name':name,**info(row['path'],b)})
assert len(reviewRows)==26

oldAllocationPath=D/'root-allocation.review-bound.template.json'
oldAllocation=read(oldAllocationPath)
assert sha(oldAllocation)=='9506856bd2f68c189d2073da6242f688306b04155823816114038870cc3e07ff'
newAllocation,allocationInverse=transform(oldAllocationPath,oldAllocation,[(sha(oldSpec),sha(newSpec),1)])
ao=json.loads(oldAllocation);an=json.loads(newAllocation)
expectedAllocation=copy.deepcopy(ao);expectedAllocation['specSHA256']=sha(newSpec)
assert an==expectedAllocation
assert an['authorized'] is False and an['candidateAuthorized'] is False and an['otherCohortAuthorized'] is False
assert an['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'

oldLaunchPath=D/'launch-spec.review-bound.template.json'
oldLaunch=read(oldLaunchPath)
assert sha(oldLaunch)=='04d3751475bfa9dc7446faf6f8ec8922955c6c538e16d1c85b69416514e8fbb2'
lo=json.loads(oldLaunch);ln=copy.deepcopy(lo)
assert lo['peers']==so['peers']
ln['peers']=sn['peers']
ln['nativeSpecSHA256']=sha(newSpec);ln['launcherSHA256']=sha(newLauncher);ln['allocationSHA256']=sha(newAllocation)
newLaunch=encoded(ln)
newLaunch,launchInverse=transform(oldLaunchPath,oldLaunch,[(oldLaunch.decode(),newLaunch.decode(),1)])
launchUndo=copy.deepcopy(json.loads(newLaunch))
for key in ['peers','nativeSpecSHA256','launcherSHA256','allocationSHA256']:launchUndo[key]=lo[key]
assert launchUndo==lo
assert ln['nativeAllocation'] is False and ln['candidateAuthorized'] is False and ln['automaticRetry'] is False
assert ln['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
assert ln['status']=='SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION'
assert ln['reviewInputs']==reviews(newLauncher)
for cohort in ['baseline','candidate']:
 D2=O/cohort
 l=json.loads(read(D2/'launch-spec.review-bound.template.json'))
 assert not os.path.lexists(l['allocationGCPPath']) and not os.path.lexists(l['gcpExecutionDirectory'])
 assert not os.path.lexists(D2/'root-launch-spec.json')
assert ln['baselineOutcomeDispositionSHA256']=='NOT_REQUIRED_FOR_FIRST_BASELINE'

# Model the unchanged original payload only as source data, without invoking any launcher.
payloadFiles={
 'run_original_anytypecore_cohort.py':read(controllerPath),
 'native-spec.json':newSpec,
 'remote_supervisor.py':read(D/'remote_supervisor.py'),
 'root-allocation.json':newAllocation}
for x in sn['inputs']:payloadFiles['inputs/'+x['path']]=read(N/'inputs'/x['path'])
assert len(payloadFiles)==19
payloadData={name:{'bytes':len(b),'sha256':sha(b),'base64':base64.b64encode(b).decode()} for name,b in payloadFiles.items()}
payload={'schema':'pinkha.anytypecore-cohort40-native-control-payload/1','agent_id':OWN_INTAKE['agentId'],
 'conversation_id':OWN_INTAKE['conversationId'],'run':OWN_INTAKE['runId'],'source':sn['source'],
 'attempt':sn['attempt'],'files':payloadData}
payloadRaw=(json.dumps(payload,sort_keys=True)+'\n').encode()
assert sum(len(b) for b in payloadFiles.values())<=1024**2 and len(payloadRaw)<=2*1024**2
outputs={}
inverses={}
for label,filename,child,parentPath,parent,proof in [
 ('nativeSpec','native-spec.execution-bound.json',newSpec,oldSpecPath,oldSpec,specInverse),
 ('launcher','gcp_launcher.execution-bound.py',newLauncher,oldLauncherPath,oldLauncher,launcherInverse),
 ('allocation','root-allocation.execution-bound.template.json',newAllocation,oldAllocationPath,oldAllocation,allocationInverse),
 ('launch','launch-spec.execution-bound.template.json',newLaunch,oldLaunchPath,oldLaunch,launchInverse)]:
 p=D/filename;outputs[p]=child
 proof['childPath']=str(p);inverses[label]=proof
 outputs[D/(filename+'.diff')]=''.join(difflib.unified_diff(parent.decode().splitlines(True),child.decode().splitlines(True),fromfile=str(parentPath),tofile=str(p))).encode()
assert sorted(str(p) for p in outputs if not p.name.endswith('.diff'))==sorted(grant['newFiles'])
for p,row in protected.items():
 assert info(p)==row and ident(Path(p).lstat())==physical[p],('changed_before_write',p)

proof={
 'schema':'pinkha.core40-baseline-current-held-peer-source-binding-proof/1',
 'status':'SOURCE_DATA_BOUND_NATIVE_UNALLOCATED',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parentCommit':grant['knownGitHead'],'agentId':OWN_INTAKE['agentId'],'runId':OWN_INTAKE['runId'],'conversationId':OWN_INTAKE['conversationId'],
 'grant':info(grantPath),'acceptedExactBoundRootReview':info(rootReviewPath),
 'independentExactBoundPeer':info(B/'pdf-core40-exact-root-binding-peer-r1/independent-source-review-r1.json'),
 'originalBindingMechanism':info(ORIGINAL),'ninePureAuthorHelpersByteExact':True,
 'nineAuthorHelperHashes':{name:sha(newFunctions[name]) for name in helperNames},
 'wholeSourceInverses':inverses,
 'semanticDeltas':{
  'nativeSpec':['peers[label=research].diskBytes','peers[label=research].memoryBytes','peers[label=research].note','sourceReview.newControllerReview','executionBinding (new source-only evidence)'],
  'launcher':['NATIVE_SPEC_SHA constant','two local TRANSPORT_ROOT native-spec path literals; remote payload key unchanged'],
  'allocation':['specSHA256'],
  'launch':['peers[label=research].diskBytes','peers[label=research].memoryBytes','peers[label=research].note','nativeSpecSHA256','launcherSHA256','allocationSHA256']},
 'unchanged18RuntimeFunctions':{name:sha(b) for name,b in oldRuntimeFunctions.items()},
 'unchanged26WholeReviewInputs':reviewRows,
 'nativeControllerUnchanged':info(controllerPath),
 'originalNativeSpecUnchanged':info(oldSpecPath),
 'protectedBeforeAfterExact':list(protected.values()),
 'prior188ProtectedBodiesUnchanged':True,'allPriorSourcePublicationBodiesUnchanged':True,
 'candidateControlsAndFutureBaselineUntouched':True,
 'original15Inputs':inputRows,'original72FilesAnd40MethodsUnchanged':True,
 'original3Pins1028DependencyEntriesUnchanged':True,
 'heldPeersMiB':{'research':[2624,2304],'root':[256,256],'pdfConservativeFloor':[1184,1792]},
 'custodyGrantAndRecovery':[info(row['path']) for row in CUSTODY_INPUTS],
 'prospectiveSourcePayload':{'members':19,'decodedBytes':sum(len(b) for b in payloadFiles.values()),'jsonBytes':len(payloadRaw),'sha256':sha(payloadRaw),'containsOnlyInertAllocation':True,'actualPayloadWritten':False,'remoteNativeSpecKey':'native-spec.json'},
 'actualNativeAuthorization':'UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',
 'actualNativeAllocation':False,'candidateAuthorized':False,'NativeInvocations':0,'MacActions':0,
 'actualAllocationAndExecutionPathsAbsent':True,'resourceReleaseAuthorized':False,
 'sourceOnlyMiB':[64,256],'NativeMiB':[0,0],
 'freshActualCapacityAndOwnershipStillRequired':True,
 'runtimeResultClaimed':False}
outputs[O/'baseline-execution-binding-r1.json']=encoded(proof)
outputs[O/'create-baseline-execution-binding-r1.py']=selfraw
outputs[O/'baseline-execution-binding-ownership-intake-r1.json']=encoded(OWN_INTAKE)
outputs[O/'BASELINE_EXECUTION_BINDING.md']=("""# Core40 baseline current held-peer source binding

Root source grant1d06355b authorizes four separate baseline-only data derivatives. The original controller6d13, both original native specs, every candidate body and all prior review-bound files remain unchanged.

The new native-spec.execution-bound.json records the complete held Research2624 MiB/2304 MiB forecast using the actual bacc032b custody grant and d73b803e idempotent recovery. It retains Root256/256 and the conservative current PDF1184/1792 floor. Its sourceReview.newControllerReview binds accepted bee8b7de. New executionBinding evidence explicitly declares NativeAuthorized false, MacActionsAuthorized false, no resource release and the need for fresh actual capacity/ownership and a separate Root execution grant.

The separate launcher changes only NATIVE_SPEC_SHA and two local source filename literals. Its nineteen-member remote payload still uses native-spec.json. All eighteen helper bodies, all twenty-six source-review dependencies, supervisor/bootstrap/cancellation/closure code, route and native controller are identical. The inert allocation changes only its spec digest; the inert launch template changes the three dependent digests and the same Research peer row.

Complete semantic deltas and whole forward/reverse proofs are in baseline-execution-binding-r1.json. The original676e authoring mechanism and its nine pure helpers are reused byte-for-byte. All188 original protected bodies, all previous source publication bodies, fifteen complete inputs722766 B, original72 source files/40 methods and3 pins/1028 dependency entries are preserved.

Root complete exact-bound acceptance d6bd48ef and independent PDF review c2659831, with their complete evidence/checker/diagnostic files, are published unchanged alongside this source preparation.

This is source work only under64 MiB disk/256 MiB memory. No Mac query, SSH, staging, Swift/Xcode, generated runtime, Native test, cache reuse, physical deletion or resource release was performed. Actual root allocations and execution directories remain absent; all actual authorization flags remain false/UNBOUND. The separate Heading custody and its independent acceptance do not imply a released forecast.
""").encode()
publish=[grantPath]+[Path(x['path']) for x in ACCEPTED_DOCS]+[Path(x['path']) for x in CUSTODY_INPUTS]
rows=[{'publicPath':PREFIX+str(p.relative_to(A)),**info(p,b)} for p,b in outputs.items()]
for p in publish:
 rel=p.relative_to(A) if p.is_relative_to(A) else p.relative_to(B)
 rows.append({'publicPath':PREFIX+str(rel),**info(p)})
assert len({r['publicPath'] for r in rows})==len(rows)
indexPath=O/'baseline-execution-binding-publication-input-r1.json'
index={'schema':'pinkha.core40-baseline-held-peer-source-publication-input/1','parentCommit':grant['knownGitHead'],
 'rows':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes'] for x in rows),'NativeAuthorized':False}
assert index['totalBytes']<4*1024**2
for p in list(outputs)+[indexPath]:assert not os.path.lexists(p),str(p)
for p,row in protected.items():
 assert info(p)==row and ident(Path(p).lstat())==physical[p],('prewrite_change',p)
for p,b in outputs.items():
 with p.open('xb') as f:f.write(b)
 assert read(p)==b
ib=encoded(index)
with indexPath.open('xb') as f:f.write(ib)
assert read(indexPath)==ib
for p,row in protected.items():
 assert info(p)==row and ident(Path(p).lstat())==physical[p],('final_change',p)
print(json.dumps({'status':proof['status'],'proof':info(O/'baseline-execution-binding-r1.json'),
 'author':info(O/'create-baseline-execution-binding-r1.py'),'publicationIndex':info(indexPath),
 'protectedFiles':len(protected),'allPrior188Exact':True,'controls':[info(p) for p in map(Path,grant['newFiles'])],
 'runtimeHelpersUnchanged':18,'authorHelpersUnchanged':9,'actualAllocationsAbsent':True,
 'publicationFilesExcludingIndex':len(rows),'publicationBytesExcludingIndex':index['totalBytes'],
 'prospectiveSourcePayload':proof['prospectiveSourcePayload'],'NativeInvocations':0,'MacActions':0},sort_keys=True))
