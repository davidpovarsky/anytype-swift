import ast,base64,copy,datetime,hashlib,json,os,stat
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'anytypecore-four-fixture-cohort-preclaim'
N=A/'native-controller-r3-current-pdf-identity'
O=A/'native-outer-r4-current-pdf-identity'
D=O/'baseline'
R=B/'core40-current-native-admission-r3-root'
PREFIX='docs/validation/20261207-next-anytypecore-four-fixture-cohort/'
INTAKE=json.loads("{\"task\":\"1221258390677659\",\"observedTaskModified\":\"2026-12-08T02:07:27.821Z\",\"git\":{\"ref\":\"refs/heads/codex/chatgpt-wave15-next-anytypecore-cohort40-20261207\",\"node_id\":\"REF_kwDOTOG_cdoAQnJlZnMvaGVhZHMvY29kZXgvY2hhdGdwdC13YXZlMTUtbmV4dC1hbnl0eXBlY29yZS1jb2hvcnQ0MC0yMDI2MTIwNw\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/refs/heads/codex/chatgpt-wave15-next-anytypecore-cohort40-20261207\",\"object\":{\"sha\":\"09854df843e7845878d53ce6cdb85c776a2709c9\",\"type\":\"commit\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/commits/09854df843e7845878d53ce6cdb85c776a2709c9\"}},\"sourceScope\":{\"rootAcceptance\":{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/core40-current-native-admission-r3-root/root-current-held-peer-four-body-acceptance-r1.json\",\"bytes\":3580,\"sha256\":\"771a0ccffc629a441c99077e0694f07032e27e268d85d4164ad79d2cd26c16dd\",\"body\":\"{\\n  \\\"NativeRunByThisReview\\\": false,\\n  \\\"acceptance\\\": \\\"ACCEPTED_EXACT_FOUR_DATA_ONLY_DERIVATIVES\\\",\\n  \\\"actualMacRead\\\": {\\n    \\\"bytes\\\": 649628,\\n    \\\"path\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/core40-current-native-admission-r3-root/actual-root-mac1-ownership-and-capacity-read-r3.json\\\",\\n    \\\"sha256\\\": \\\"441579717cd73579fe801047cb4c5b21d02bd992feb8c2c7bb078a866670365a\\\"\\n  },\\n  \\\"additionalRuntimeFunctionsChanged\\\": false,\\n  \\\"atUTC\\\": \\\"2026-12-08T02:20:51.950146+00:00\\\",\\n  \\\"candidateControlsUnchanged\\\": true,\\n  \\\"currentHead\\\": \\\"09854df843e7845878d53ce6cdb85c776a2709c9\\\",\\n  \\\"delegatedMechanicalEvidenceReused\\\": true,\\n  \\\"fourCompleteFixedPublicBodies\\\": [\\n    {\\n      \\\"bytes\\\": 16194,\\n      \\\"fixedCommit\\\": \\\"fb643e76c7a19a9719bdb389042828b2859057a6\\\",\\n      \\\"fullPublicBytesEqual\\\": true,\\n      \\\"gitBlob\\\": \\\"719b7a73649900e18a2c740bf5c3bfcb3948f591\\\",\\n      \\\"path\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/native-spec.execution-bound.json\\\",\\n      \\\"sha256\\\": \\\"57aabb2479f7d3746c6ac2a216826da12fc6b4c3dc8c293840bbf1535c858dad\\\"\\n    },\\n    {\\n      \\\"bytes\\\": 31334,\\n      \\\"fixedCommit\\\": \\\"fb643e76c7a19a9719bdb389042828b2859057a6\\\",\\n      \\\"fullPublicBytesEqual\\\": true,\\n      \\\"gitBlob\\\": \\\"d0a50556d6ee0c234e7de9d23a878027b9501f96\\\",\\n      \\\"path\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/gcp_launcher.execution-bound.py\\\",\\n      \\\"sha256\\\": \\\"b0427609bbcce473e391e0416e28e4c37a91071e0993871559209d6ffdc709c0\\\"\\n    },\\n    {\\n      \\\"bytes\\\": 1168,\\n      \\\"fixedCommit\\\": \\\"fb643e76c7a19a9719bdb389042828b2859057a6\\\",\\n      \\\"fullPublicBytesEqual\\\": true,\\n      \\\"gitBlob\\\": \\\"34255885ea735354de8da7c8976247656e37b958\\\",\\n      \\\"path\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/root-allocation.execution-bound.template.json\\\",\\n      \\\"sha256\\\": \\\"4f116447d3a6612b4ca0797077f71e5619984c8103ab93de773e6a22fbe289e1\\\"\\n    },\\n    {\\n      \\\"bytes\\\": 12059,\\n      \\\"fixedCommit\\\": \\\"fb643e76c7a19a9719bdb389042828b2859057a6\\\",\\n      \\\"fullPublicBytesEqual\\\": true,\\n      \\\"gitBlob\\\": \\\"583cd50e72f9ebd84504a2446b050ea760ebbb54\\\",\\n      \\\"path\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/launch-spec.execution-bound.template.json\\\",\\n      \\\"sha256\\\": \\\"eca9265c8a751ef05beabe23972242d1b1f6c1653cb8916a881c971c3d36014e\\\"\\n    }\\n  ],\\n  \\\"priorRootWholeSourceAcceptance\\\": {\\n    \\\"bytes\\\": 119771,\\n    \\\"path\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/root-exact-review-bound-source-review-r1/root-complete-exact-bound-source-review-r1.json\\\",\\n    \\\"sha256\\\": \\\"d6bd48ef0b65bf361d107e8c0634564d1138d03fa49c460cd00e2b3f4ec9e09a\\\"\\n  },\\n  \\\"readBoundary\\\": \\\"Actual Mac observation is not a classification of all532 leases and does not substitute for original runtime canonical capacity checks.\\\",\\n  \\\"rootAgent\\\": \\\"agent-47d24eb4e77347f6a89ad79ed46edd17\\\",\\n  \\\"rootIndependentPublicComparisonComplete\\\": true,\\n  \\\"schema\\\": \\\"pinkha-root-core40-current-held-peer-binding-acceptance/1\\\",\\n  \\\"wholeBindingProof\\\": {\\n    \\\"bytes\\\": 168760,\\n    \\\"path\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline-execution-binding-r1.json\\\",\\n    \\\"sha256\\\": \\\"624c4226f1270e63832d1e044933c9619a2969dba058cadf3a572f78d6e27e6b\\\"\\n  }\\n}\\n\"},\"oldProtocolFiles\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/actual-control-payload-r1.json\",\"bytes\":1121170,\"sha256\":\"62e8f066b40fcdf85324edfd2c047c5ded36b05fc7f127eacb97d36e3c2e9bad\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/actual-payload-double-read-r1.json\",\"bytes\":28668,\"sha256\":\"d2c6ceaf63310cf610bd215a4761546ec35bc279fb0cb02ad1b4322652411b80\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/actual-root-binding-inverse-r1.json\",\"bytes\":5003,\"sha256\":\"fbbbb1f1706fb4cff4225542d410a5de4bdd7ef42511d6a95d6bf4c373dcb4a6\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/actual-sentinel-one-use-invoker-r1.py\",\"bytes\":3414,\"sha256\":\"5d2b0f4b069e57e61fc1a5c7e4bd1edbbaa41fc035cf85cecf22418028eee1fb\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/gcp_launcher.review-bound.py\",\"bytes\":31254,\"sha256\":\"5f4cedf36e04d0b07223b679d2840a30c86ba22d88f5249b368076c9d842a644\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/gcp_launcher.review-bound.py.diff\",\"bytes\":15220,\"sha256\":\"116e4541e67a5977fd11e7d3c71190aaa0f3236618bb83c6fe03439412e654fc\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/gcp_launcher.template.py\",\"bytes\":31185,\"sha256\":\"cd48f08327837f7ab4c4b6125bd9d8e61f59b2d9630dbaa90572d38d68a1974b\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/gcp_launcher.template.py.diff\",\"bytes\":22125,\"sha256\":\"eee28eb1bbd3c64d6d2ef74937443c898c73f2a0892c836567c354004490c3dd\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/launch-spec.review-bound.template.json\",\"bytes\":11863,\"sha256\":\"9857de39cb43961779dbd8918b225fa25f244a8f970de5b32243ae26d975020b\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/launch-spec.review-bound.template.json.diff\",\"bytes\":3274,\"sha256\":\"8b2f2e1af28ab559987c081175feb7555d8add960bcba16daf75b6a87f11cef6\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/launch-spec.template.json\",\"bytes\":11767,\"sha256\":\"054e0dff78273f80b7084c10a440c7cd8d925e874532628dba8c22b5b5a2ab17\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/one-use-invocation-intent-r1.json\",\"bytes\":2195,\"sha256\":\"9ebcfaa68ee82113d47baa9dd60d68c5a0e800d9695e1e63880fb4d8317d4e4b\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/root-allocation.json\",\"bytes\":1197,\"sha256\":\"0be0f2f5ffe23c1f8481df88f385999003f9e68734e75ca50547ab5165d8cb07\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/root-allocation.review-bound.template.json\",\"bytes\":1168,\"sha256\":\"ab8916c0b3920ee941ca000fc77a40a25fc8143177a3188ae9a25b031a180d60\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/root-allocation.review-bound.template.json.diff\",\"bytes\":860,\"sha256\":\"112d3cc7ce7ff717c259513747080529b74ef5f0faca62693080c45e695815ab\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/root-allocation.template.json\",\"bytes\":1141,\"sha256\":\"1f3a2dc1d210082a10b9e3e84c8add86171907769beab558b58f22a11c00b53e\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/root-launch-spec.json\",\"bytes\":11892,\"sha256\":\"8543e4034181246537914038f46427381d998e362711167e266ae46d2f64e5b6\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/root-one-original-baseline-native-grant-r1.json\",\"bytes\":9145,\"sha256\":\"22051edfb3df11ca3ff988f7b3693239f193f0e6fd96681fca7ae2d14ac9b5bf\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/gcp_launcher.review-bound.py\",\"bytes\":31436,\"sha256\":\"54952c5cc7594e712a55a301a8e6bb1031e95900cd03a9e005f504e7691d632a\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/gcp_launcher.review-bound.py.diff\",\"bytes\":15287,\"sha256\":\"32070632ef131858bb95c31a82b20bddbba9356fae9d10be9fabb96ca8476514\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/gcp_launcher.template.py\",\"bytes\":31367,\"sha256\":\"813f2ca1183cefc3a0404b9feaa61c78494053a17ca62844cf9c0c49974f926d\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/gcp_launcher.template.py.diff\",\"bytes\":22442,\"sha256\":\"d83547b39d24c61534c5bec6c3a361587d629bbadd0cb647e4597968b8594c46\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/launch-spec.review-bound.template.json\",\"bytes\":11879,\"sha256\":\"b9d1cc6a3211a3aca375c7b2347bb5dfefcbb9cef9d6d4009a061f21a4f7f399\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/launch-spec.review-bound.template.json.diff\",\"bytes\":3279,\"sha256\":\"59180d1725a7cc5d562e2cfd847df392b56b8fd2d78083555947941b97fe805a\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/launch-spec.template.json\",\"bytes\":11783,\"sha256\":\"843e2df3637081e458904c7555cbb0202aca64b1bfb41604699a7c89d3bb6bd9\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/root-allocation.review-bound.template.json\",\"bytes\":1179,\"sha256\":\"6b72180f8776cc89df037de9d1bd9226defec9ea12f8a8ede903bd3d1e4bff3d\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/root-allocation.review-bound.template.json.diff\",\"bytes\":862,\"sha256\":\"1609f54179128066ee162f25250354b9cacfabd944ceade72b901391b4593d62\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/root-allocation.template.json\",\"bytes\":1152,\"sha256\":\"f185caa153d1727704e16c00fef2c793d54c37a5afeb17684e6e0256ee0e2fa4\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/create-root-review-binding-r1.py\",\"bytes\":38188,\"sha256\":\"e524efe9ff3311f3f81a08ca6f417e07c4948b8b61bc6e68e93ea825cdcb1c5a\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-allocation-preparation-path-diagnostic-r1.json\",\"bytes\":2515,\"sha256\":\"b2620b4b00e7d60309f39e802ec3a401236e739f15ca8ad18385408cac9d58c1\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-asana-github-preallocation-evidence-r1.json\",\"bytes\":12251,\"sha256\":\"55a1ca50759d9f07837ccc5b5ad63b4705a6d310882dfd5060c45b49e61bcc6a\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-current-preallocation-owner-read-r1.json\",\"bytes\":11786,\"sha256\":\"136bfde123562533361b7939a3c5d22d2dd994f7134e1a7e34f4584cc2decf8f\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-exact-review-binding-acceptance-r1.json\",\"bytes\":6516,\"sha256\":\"fabc4e13a3c12524902388aef1a233637d83bf4ffb7423e199157ec17fc1b8b8\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-authoring-diagnostics-r1.json\",\"bytes\":12501,\"sha256\":\"fe8b65fde8655fd973cafc9ae4ce0ee150654593d7d1a936ded447c74956ad40\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-original-authoring-r1.py\",\"bytes\":13458,\"sha256\":\"2592494a0617eac4d1b5eb915c8025009b57274e762082b3441c1ad505836bcd\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-public-full-readback-r1.json\",\"bytes\":26990,\"sha256\":\"d2fb77a2ff0b43040ce4f0fda1bcb8049682c28d6eaccb4381afc9ca407789d5\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-publication-input-r1.json\",\"bytes\":12682,\"sha256\":\"0d02901db07f4d52b0e92073d55c966f2f409cb60321718d7e22efd5bd8d504c\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-r1.json\",\"bytes\":57482,\"sha256\":\"bc9d6e3d2730b005c36d09d51bfb550b5ff610db0cec0a2d0b8c77a39f5b3c7d\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-readback-publication-r1.json\",\"bytes\":621,\"sha256\":\"1e0937aa7cbcc0ec6cae87c71fbdb3c51ff212e9c0e898d05effa9589b1ae360\"}],\"newOutputAbsence\":{\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/root-allocation.json\":true,\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/launch-spec.json\":true,\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/root-launch-spec.json\":true,\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/invoke-one-original-baseline-r3.py\":true,\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/one-native-invocation-intent-r3.json\":true,\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-cohort40-native-execution/core40-baseline-r3-20261208\":true},\"heartbeats\":[{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"state\":\"waiting\",\"stage\":\"Core40 baseline held-peer source binding delivered fb643e76/09854df8; awaiting exact Root actual admission\",\"evidence\":\"Proof624c/spec57aabb/launcherb042;30 full public bodies998028B exact,223 protected unchanged; readback4bbd1c24. Source64/256 Native0 Mac0, Research2624/2304 held. Actual grants/paths absent.\",\"at\":1796695790,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796683698},{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"state\":\"working\",\"stage\":\"Heading finite-reader source peer complete: b687b95a; 36 inverses / 93 originals / all 13 public bodies exact. Source160/256 retained; Native0/Mac0.\",\"evidence\":\"E=pdf-heading-current-custody-actual-peer-r1; final b687b95a, mechanical f8291d52, public 059d9867, producer intake 5b8e3c1c. Actual independent archive read NOT_RUN; historical FAILED/UNATTRIBUTED/old PID UNKNOWN; no release.\",\"at\":1796695861,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO / PDF R2\",\"first_at\":1796683685},{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-b7578f4c020e43849da5337f9fd906ab\",\"state\":\"working\",\"stage\":\"Heading independent custody source frozen; exact read grant pending\",\"evidence\":\"Actual aee4 SEALED; e759 full13/482775B readback9547; reader6d3b/launcherfaaca peer+Root review. No independent Mac read yet. HistoryFAILED/causeUNATTRIBUTED/oldsealerUNKNOWN. Mac2624/2304+GCP256/512 HELD; Native0.\",\"at\":1796695722,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-30674a23edc04dc3b3771c6d255c64dd\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"Anytype Pinkha original research workspace\",\"first_at\":1796504342},{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-244d5457ef784b1384cfaa7e4fc4d880\",\"state\":\"working\",\"stage\":\"NEXT107 SENT; actual Core40 baseline and independent Heading read grants issued\",\"evidence\":\"107 SENT1a2536d88e23d0fe02:13:37Z,next02:43:37Z. Core400be85 grant/771accept; Heading60a204 one read PDF8af, Research binder. Actual archive dc7f485963673B/1651; Atomic14e accepted Native0. HeldResearch2624/2304.\",\"at\":1796696509,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-47d24eb4e77347f6a89ad79ed46edd17\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796504269}],\"matchingGCPProcessLines\":[]},\"rootGrantSHA256\":\"0be85a855fe1f075f60dcfb2adb25f2197cabfb03e43d060e5b80cd3748c253d\",\"ownerAgent\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"ownerRun\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\"}")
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



now=datetime.datetime.now(datetime.timezone.utc).isoformat()
orig=A/'native-outer-r3-module-lock-baseline-r2/create-root-review-binding-r1.py'
assert sha(read(orig))=='676e42b58e2feeac23b332686b20c2f76b7ee6da8fac82d77ed06dc486dcd85a'
helpers=functions(read(orig));current=functions(Path(__file__).read_bytes())
assert len(current)==9 and all(current[k]==helpers[k] for k in current)
gp=R/'root-one-original-baseline40-grant-r3.json';gb=read(gp)
assert len(gb)==5175 and sha(gb)=='0be85a855fe1f075f60dcfb2adb25f2197cabfb03e43d060e5b80cd3748c253d'
g=json.loads(gb)
assert g['authorized'] is True and g['attempts']==1 and g['nativeSSHLaunchesMaximum']==1
assert g['operator_agent_id']==INTAKE['ownerAgent'] and g['operator_run']==INTAKE['ownerRun']
assert g['candidateAuthorized'] is False and g['automaticRetry'] is False
authorities=[]
for k in ['actualMacRead','currentSourceAcceptance','freshOwnership']:
 row=g[k];b=read(row['path'])
 assert len(b)==row['bytes'] and sha(b)==row['sha256'];assert read(row['path'])==b
 authorities.append({'label':k,**info(row['path'],b),'twoReadsExact':True})
accept=json.loads(read(g['currentSourceAcceptance']['path']))
assert accept['acceptance']=='ACCEPTED_EXACT_FOUR_DATA_ONLY_DERIVATIVES'
for row in accept['fourCompleteFixedPublicBodies']:
 b=read(row['path']);assert len(b)==row['bytes'] and sha(b)==row['sha256']
assert not os.path.lexists(g['gcpExecutionDirectory'])
for p in [D/'root-allocation.json',D/'launch-spec.json',D/'one-use-invocation-intent-r3.json',D/'one-use-dispatch-start-r3.json',D/'actual-sentinel-one-use-invoker-r3.py']:
 assert not os.path.lexists(p),str(p)
baseline=json.loads(read(D/'native-spec.execution-bound.json'))
assert sha(read(D/'native-spec.execution-bound.json'))==g['nativeSpecSHA256']
assert sha(read(D/'gcp_launcher.execution-bound.py'))==g['launcherSHA256']
assert sha(read(N/'baseline/run_original_anytypecore_cohort.py'))==g['controllerSHA256']
assert baseline['executionBinding']['NativeAuthorized'] is False
oldA=read(D/'root-allocation.execution-bound.template.json')
oldL=read(D/'launch-spec.execution-bound.template.json')
assert sha(oldA)==g['bindingTemplates'][0]['sha256'] and sha(oldL)==g['bindingTemplates'][1]['sha256']
newA,ap=transform(D/'root-allocation.execution-bound.template.json',oldA,[
 ('"authorized": false','"authorized": true',1),
 ('UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',sha(gb),1)])
a=json.loads(newA);expected=json.loads(oldA);expected['authorized']=True;expected['rootAuthorizationReference']=sha(gb)
assert a==expected
newL,lp=transform(D/'launch-spec.execution-bound.template.json',oldL,[
 ('"nativeAllocation": false','"nativeAllocation": true',1),
 ('UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',sha(gb),1),
 (sha(oldA),sha(newA),1),
 ('SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION','ROOT_ALLOCATED_ONE_ORIGINAL_CORE40_BASELINE',1)])
l=json.loads(newL);expected=json.loads(oldL)
expected.update(nativeAllocation=True,rootAuthorizationReference=sha(gb),allocationSHA256=sha(newA),status='ROOT_ALLOCATED_ONE_ORIGINAL_CORE40_BASELINE')
assert l==expected and a['candidateAuthorized'] is False and l['candidateAuthorized'] is False
assert l['allocationGCPPath']==str(D/'root-allocation.json')
assert l['source']==g['source'] and l['attempt']==g['attempt'] and l['peers']==baseline['peers']
assert baseline['resultPolicy']['candidateAuthorized'] is False
assert not os.path.lexists(N/'inputs/qualified-baseline-disposition.json')
files={
 'run_original_anytypecore_cohort.py':(N/'baseline/run_original_anytypecore_cohort.py',g['controllerSHA256']),
 'native-spec.json':(D/'native-spec.execution-bound.json',g['nativeSpecSHA256']),
 'remote_supervisor.py':(D/'remote_supervisor.py',l['supervisorSHA256'])}
for x in baseline['inputs']:files['inputs/'+x['path']]=(N/'inputs'/x['path'],x['sha256'])
assert len(files)==18
pf={};rows=[]
for name,(p,h) in files.items():
 b=read(p);s=ident(p.lstat());assert sha(b)==h and read(p)==b and ident(p.lstat())==s
 pf[name]={'bytes':len(b),'sha256':h,'base64':base64.b64encode(b).decode()}
 rows.append({'member':name,**info(p,b),'stableIdentity':s,'twoReadsExact':True})
pf['root-allocation.json']={'bytes':len(newA),'sha256':sha(newA),'base64':base64.b64encode(newA).decode()}
rows.append({'member':'root-allocation.json',**info(D/'root-allocation.json',newA),'twoReadsExact':'CREATE_ONLY_THEN_DOUBLE_READ_BEFORE_DISPATCH'})
payload={'schema':'pinkha.anytypecore-cohort40-native-control-payload/1','agent_id':g['operator_agent_id'],
 'conversation_id':g['conversation_id'],'run':g['operator_run'],'source':g['source'],'attempt':g['attempt'],'files':pf}
pb=(json.dumps(payload,sort_keys=True)+'\n').encode()
assert len(pf)==19 and sum(x['bytes'] for x in pf.values())<=1024**2 and len(pb)<=2*1024**2
reviewRows=[]
rv=reviews(read(D/'gcp_launcher.execution-bound.py'))
assert rv==l['reviewInputs'] and len(rv)==26
for name,row in rv.items():
 b=read(row['path']);assert sha(b)==row['sha256'] and read(row['path'])==b
 reviewRows.append({'name':name,**info(row['path'],b),'twoReadsExact':True})
previous=json.loads(read(O/'baseline-execution-binding-r1.json'))
protected={}
for row in previous['protectedBeforeAfterExact']:
 assert info(row['path'])==row;protected[row['path']]=row
for p in [D/'native-spec.execution-bound.json',D/'gcp_launcher.execution-bound.py',D/'root-allocation.execution-bound.template.json',D/'launch-spec.execution-bound.template.json']:
 protected[str(p)]=info(p)
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),
 '--launch-spec-sha256',sha(newL),'--expected-launcher-sha256',g['launcherSHA256']]
intent={'schema':'pinkha.core40-one-use-invocation-intent/1','atUTC':now,'status':'ROOT_AUTHORIZED_ONE_BASELINE_INTENT_NOT_DISPATCHED',
 'attempt':g['attempt'],'source':g['source'],'cohort':'baseline','methods':40,'argv':argv,
 'allocationSHA256':sha(newA),'launchSpecSHA256':sha(newL),'launcherSHA256':g['launcherSHA256'],'grantSHA256':sha(gb),
 'payloadSHA256':sha(pb),'payloadBytes':len(pb),'payloadDecodedBytes':sum(x['bytes'] for x in pf.values()),'payloadMemberCount':19,
 'maximumInvocations':1,'automaticRetry':False,'candidateAuthorized':False,
 'gcpExecutionDirectory':g['gcpExecutionDirectory'],'createOnlyDispatchMarker':str(D/'one-use-dispatch-start-r3.json'),
 'publicFullReadbackRequired':True,'remoteProcessIdentityNotYetObserved':True,
 'outerSeconds':2640,'sentinelBackgroundTimeoutSeconds':2700,
 'resourceHoldMiB':{'native':[2560,2048],'source':[64,256],'total':[2624,2304]}}
binding={'schema':'pinkha.core40-root-actual-allocation-launch-inverse/1','atUTC':now,
 'allocation':{**ap,'actual':info(D/'root-allocation.json',newA)},
 'launch':{**lp,'actual':info(D/'launch-spec.json',newL)},
 'launcherUnchanged':info(D/'gcp_launcher.execution-bound.py'),'nativeSpecUnchanged':info(D/'native-spec.execution-bound.json'),
 'nativeControllerUnchanged':info(N/'baseline/run_original_anytypecore_cohort.py'),
 'original676eAuthorHelpersExact':True,'grant':info(gp),'candidateUntouched':True}
double={'schema':'pinkha.core40-actual-native-payload-double-read/1','atUTC':now,'payloadFiles':19,'decodedBytes':sum(x['bytes'] for x in pf.values()),
 'inputs':rows,'exact26RuntimeReviews':reviewRows,'rootGrantReviewBindings':authorities,
 'payload':info(D/'actual-control-payload-r3.json',pb),'grant':info(gp),
 'allocation':info(D/'root-allocation.json',newA),'launch':info(D/'launch-spec.json',newL),
 'launcher':info(D/'gcp_launcher.execution-bound.py'),'gcpAttemptAbsent':True,
 'serialization':'Exact original launcher json.dumps(payload,sort_keys=True)+newline; no altered runtime source.',
 'frozenProtectedBeforeAfter':list(protected.values()),
 'actualNativeInvocationsAtPreparation':0,'MacActionsAtPreparation':0}
outputs={D/'root-allocation.json':newA,D/'launch-spec.json':newL,D/'actual-control-payload-r3.json':pb,
 D/'root-one-original-baseline40-grant-r3.json':gb,
 D/'one-use-invocation-intent-r3.json':encoded(intent),
 D/'actual-root-binding-inverse-r3.json':encoded(binding),
 D/'actual-payload-double-read-r3.json':encoded(double),
 D/'actual-preparation-ownership-r3.json':encoded(INTAKE),
 D/'create-actual-one-baseline-binding-r3.py':Path(__file__).read_bytes()}
for p in outputs:assert not os.path.lexists(p),str(p)
for p,b in outputs.items():
 with p.open('xb') as f:f.write(b)
 assert read(p)==b and read(p)==b
for p,row in protected.items():assert info(p)==row
pub=[{'publicPath':PREFIX+str(p.relative_to(A)),**info(p)} for p in outputs]
for row in authorities:
 p=Path(row['path']);pub.append({'publicPath':PREFIX+'current-native-admission-r3-root/'+p.name,**info(p)})
# Frozen runtime inputs already public are reread at this publication commit as well.
for p in [D/'gcp_launcher.execution-bound.py',D/'native-spec.execution-bound.json',N/'baseline/run_original_anytypecore_cohort.py',D/'remote_supervisor.py',D/'control_bootstrap.py',D/'cancel_native.py',D/'read_native_closure.py',D/'existing-ubuntu-mac1-route-r3.json']:
 pub.append({'publicPath':PREFIX+str(p.relative_to(A)),**info(p),'preserveExistingExact':True})
index={'schema':'pinkha.core40-actual-baseline-native-publication-input/1','atUTC':now,
 'parentCommit':'09854df843e7845878d53ce6cdb85c776a2709c9','rows':pub,'fileCount':len(pub),
 'bytes':sum(x['bytes'] for x in pub),'runtimeGrantSHA256':sha(gb),'nativeInvocations':0}
ip=D/'actual-native-publication-input-r3.json';ib=encoded(index)
assert not os.path.lexists(ip)
with ip.open('xb')as f:f.write(ib)
print(json.dumps({'grant':info(gp),'allocation':info(D/'root-allocation.json'),'launch':info(D/'launch-spec.json'),
 'intent':info(D/'one-use-invocation-intent-r3.json'),'payload':info(D/'actual-control-payload-r3.json'),
 'payloadDecodedBytes':sum(x['bytes'] for x in pf.values()),'binding':info(D/'actual-root-binding-inverse-r3.json'),
 'doubleRead':info(D/'actual-payload-double-read-r3.json'),'index':info(ip),
 'protectedUnchanged':len(protected),'fullPublicationRows':len(pub),'sourceInvocationsOnly':True,'NativeDispatched':False},sort_keys=True))
