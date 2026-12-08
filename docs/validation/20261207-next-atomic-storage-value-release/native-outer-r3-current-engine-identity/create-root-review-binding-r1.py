import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'atomic-storage-release-preclaim'
N=A/'native-acceptance-source-r3-current-engine-identity'
O=A/'native-outer-r3-current-engine-identity'
PREFIX='docs/validation/20261207-next-atomic-storage-value-release/'
EXPECTED=json.loads("{\"baseline\":{\"launcher\":\"d1d10b2cbd52a4d82a93b2574ac49b7cc3d42a105a8a287f2f9630cb46cf3941\",\"launch\":\"47be1bbfee293f466daca9830660124bb5718bb1f33e6505c2bb5572f6c70587\",\"allocation\":\"6409aab2f33b49721921e67bb1f9a780786c060e6d0aec7d325f5387d82e249d\",\"spec\":\"33782ec14c665088a63f3e6db5af6ddf539c8408b7ab81e789f201ab9652e4a6\",\"controller\":\"933113aaeb21a0146beae8af1b4f8c359f6c1f5b93ead559b5dae3487770a25a\",\"controllerReview\":\"498e11a90572944705041bda027354e0ceea7d50093aa0c785bae628df35b8a4\",\"outerReview\":\"1625878944639a64d85e8cb4c4abfda440f4f90325e3d0b7485505c299bced98\"},\"candidate\":{\"launcher\":\"dbb80ba4046c69475c5725386dfd05956c141ef6107fca42173f8d6c9775c02f\",\"launch\":\"d1240962a8268004c96f7a156f9d4131226476a6cc570eef7ad5c0debc89be70\",\"allocation\":\"94c6e441b67b605713a42930a2319a045af3ed2d21c3c61b0c9c7e8708a389df\",\"spec\":\"abd7fa6ed02530c34a3205d12133a58adfe45b83dae3c03070f24b19392ffd26\",\"controller\":\"d9ba9bbedea22ee5f9e4296291847837dbd1c28b70556430646b95c3ccb9f529\",\"controllerReview\":\"83cadfca0997e9094bb8b0d98ad8cb389d1a0c2419e1ce56572dd59f0290b5d2\",\"outerReview\":\"e3bcb01d2340182efb6506c58c2081085387ea902d421d35553c5f10890f335d\"}}")
ROOT_DOCS=json.loads("[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/root-current-real-engine-source-review-r1/complete-fixed-git-inputs-r1.json\",\"bytes\":601973,\"sha256\":\"3ddf1d5a768a716a9ceb1d8890cdba972df5bd1e8b341f7e410dbc8d810b6fe5\",\"gitBlob\":\"a8e942b6c1f9ae88bca377275838d63b6f16cc3f\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/root-current-real-engine-source-review-r1/root-complete-source-review-r1.json\",\"bytes\":237294,\"sha256\":\"7bfb7850ccbd66e4863b05ad8b75e0acaeeb3e167323e73c7048ec2c488978fc\",\"gitBlob\":\"61d7a62cfddb96a619b13c98297d147204d8dc6f\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/root-current-real-engine-source-review-r1/root-review-atomic-current-engine-r1.py\",\"bytes\":17009,\"sha256\":\"5a177abe9ab8522877716943a94b448ce31236047cb5a7a1f7a8e94497c67cb7\",\"gitBlob\":\"2f395ac7a4060510414edc6e74fd80c67077de40\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/root-current-real-engine-source-review-r1/root-review-atomic-current-engine-r2.py\",\"bytes\":17238,\"sha256\":\"02d58b09e432082c921350e15086787d6252054c07a5878cf9688d93913d08fa\",\"gitBlob\":\"01092d34f04a0b4bf41522687c6bcf9cc37480fc\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/root-current-real-engine-source-review-r1/root-review-diagnostic-20261208T011923.json\",\"bytes\":758,\"sha256\":\"d0eb0806bd06eb885574eb7b4a2a48a58ddc794e179c2eb0852c56bcc0c2b988\",\"gitBlob\":\"42eac46f5894b9816c718386a58acdce06e9e5ae\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-acceptance-source-r3-current-engine-identity/baseline/root-controller-source-review-r1.json\",\"bytes\":2467,\"sha256\":\"498e11a90572944705041bda027354e0ceea7d50093aa0c785bae628df35b8a4\",\"gitBlob\":\"c2e4c2c29d39ab766d9e2202242760fd26272417\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-acceptance-source-r3-current-engine-identity/candidate/root-controller-source-review-r1.json\",\"bytes\":2468,\"sha256\":\"83cadfca0997e9094bb8b0d98ad8cb389d1a0c2419e1ce56572dd59f0290b5d2\",\"gitBlob\":\"fbad6a11a79960dfc21d394c95f4fa6c36881144\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/baseline/root-whole-outer-source-review-r1.json\",\"bytes\":2462,\"sha256\":\"1625878944639a64d85e8cb4c4abfda440f4f90325e3d0b7485505c299bced98\",\"gitBlob\":\"3167a1a12db0bedf77f6210ab40db0cb14038219\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/candidate/root-whole-outer-source-review-r1.json\",\"bytes\":2463,\"sha256\":\"e3bcb01d2340182efb6506c58c2081085387ea902d421d35553c5f10890f335d\",\"gitBlob\":\"a7f11734f517fa72e39f7fb7b8e0ba04e92c6701\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/source-r1/root-whole-product-source-review-r1.json\",\"bytes\":7261,\"sha256\":\"4c9c9878a0f89c6664683814a643b855f5ccd21c5154b048f066f357d0136bdc\",\"gitBlob\":\"b42039d78f371d3ef16cab920d3895fb68db779b\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-acceptance-source-r3-current-engine-identity/root-product-review-binding-completion-r1.json\",\"bytes\":1120,\"sha256\":\"3909f03903ef5267240136f075e145213e356a743edd0465ea98efc09908f15f\",\"gitBlob\":\"cf323fb0f0fac8992bfc9468b62261ca07dd150f\"},{\"bytes\":60152,\"gitBlob\":\"6dc3174c972c53dd448de1799879c52fcac17896\",\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/source-r1/root-complete-fixed-git-product-inputs-r1.json\",\"sha256\":\"61a5754a253bed293d9e599017a0fbe987b912a5463f9895bd96aa3e08ade052\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-acceptance-source-r3-current-engine-identity/root-reviewed-source-binding-allocation-r1.json\",\"bytes\":3779,\"sha256\":\"309f917761d56fac5f2d3b09f025ebb859628e2ba4207140b1bb34f141b8b3f8\"},{\"bytes\":81590,\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-acceptance-source-r3-current-engine-identity/root-review-binding-fresh-intake-r1.json\",\"sha256\":\"64d1a1b65dd0308ed80feb7e35ae6fa2e829c8d1d08dd3f8cf706b20de81e135\"}]")
OWN_INTAKE=json.loads("{\"schema\":\"pinkha.atomic-r3-review-binding-own-intake/1\",\"atUTC\":\"2026-12-08T01:33:07.580772+00:00\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"asana\":{\"task\":\"1221258535194862\",\"preAppendModifiedAt\":\"2026-12-08T00:56:20.170Z\",\"startNoteReceipt\":{\"data\":[{\"gid\":\"1221258535194862\",\"name\":\"[NEXT][AnytypeCore] AtomicStorage — שחרור הערך המוחלף לאחר הנעילה המקורית\"}],\"failed\":[],\"summary\":\"Updated 1 of 1 tasks.\"},\"startNote\":\"[Atomic R3 exact source-review binding — active]\\nRoot grant N3/root-reviewed-source-binding-allocation-r1.json3,779 B SHA309f917761d56fac5f2d3b09f025ebb859628e2ba4207140b1bb34f141b8b3f8 read in full. Actual SOURCE editor remains Engine agent-e5f3e53795564c35a8d9e0db3f7368b4 / chat-3c33b21eeb3f4aae90058dc1f3074308; original Atomic product and Native owner remains PDF agent-8af61d3d52e94198b2d2a0e250635bbb / chat-f4487ab8e6b34c8dabbdda5d676e76ed. Fresh01:32–33UTC task/Gitbca6/canonical HB/GCP checks found no matching writer and all planned .review-bound/actual allocation outputs absent. PDF confirms no concurrent Atomic writes; Core40 remains frozen at ecc2c448/7ddf686f for its focused independent peer.\\n\\nPrepare the accepted original676e binder with all nine pure authoring helpers byte-exact. Read original AtomicStorage700/781B, all ten unchanged fixtures, existing accepted Engine peer826d4a3e and current Root whole review7bfb7850/four profile proofs. Atomic uses actual null review digests and three source review entries per profile: current controller, current outer and atomic-product-fixture. Root is supplying the absent source-r1/root-whole-product-source-review-r1.json after its full product/fixture review. No fabricated approval and no final review-bound outputs before that exact Root hash.\\n\\nFinal authorized source scope: separate original .review-bound derivative filenames; exactly three review entries and strictly dependent hashes, full byte inverses, all18 original launcher helpers unchanged. Preserve all42 frozen current controls and144 old files, original69 package/ten fixtures/3pins1028/80 App pins, native-spec.sourceReview and executionBinding. Actual authorized/nativeAllocation remainfalse; candidate inert template markertrue stays unchanged while native candidateAuthorized staysfalse and actual accepted-baseline disposition remains null/absent. Normal isolated publication and complete full-body readback will include accepted Root/peer evidence. Source64MiB/256MiB, Mac0/Native0; no ownership, cache, metadata or ledger release. Task stays OPEN.\"},\"branch\":{\"ref\":\"refs/heads/codex/chatgpt-wave15-next-atomic-storage-value-release-20261207\",\"node_id\":\"REF_kwDOTOG_cdoASnJlZnMvaGVhZHMvY29kZXgvY2hhdGdwdC13YXZlMTUtbmV4dC1hdG9taWMtc3RvcmFnZS12YWx1ZS1yZWxlYXNlLTIwMjYxMjA3\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/refs/heads/codex/chatgpt-wave15-next-atomic-storage-value-release-20261207\",\"object\":{\"sha\":\"bca6b6ab7a4a4d1880760bdbe106ecf7bca92120\",\"type\":\"commit\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/commits/bca6b6ab7a4a4d1880760bdbe106ecf7bca92120\"}},\"canonicalHeartbeats\":[{\"file\":{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json\",\"bytes\":653,\"sha256\":\"7ea7c69d8801d7c269d3952807cbf919f3ff69b951d340da9ba23fae01be4259\",\"gitBlob\":\"1f5a88d20ca73275d6d815fb764e8bc3ea98a5f7\"},\"value\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"state\":\"waiting\",\"stage\":\"Core40 R3 exact binding delivered ecc2c448/7ddf686f; ready for next Root source allocation\",\"evidence\":\"Proof4385b2e4/readback706aeaf8:35 full bodies1,795,791 B exact;51 current+91 old unchanged. Final Asana note exactly once. Source64/256, Native0 Mac0; no actual grant/release.\",\"at\":1796693253,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796683698}},{\"file\":{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-f4487ab8e6b34c8dabbdda5d676e76ed.json\",\"bytes\":670,\"sha256\":\"d8757902f81e32812c4762ab879a8215d162e4d9aa57eeef5c1296562b32c511\",\"gitBlob\":\"a781987e54e0b4c898d456dfe9c99b14400823fa\"},\"value\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"state\":\"working\",\"stage\":\"Heading current-state source peer7b2f complete; TOC f1f692 App handoff delivered; ready next original product scope\",\"evidence\":\"Heading proofdebf8b4f:17+10 inverse,27+3 helpers,74 inputs,112/9/103 exact ns. FAILED/UNATTRIBUTED retained;70115 closure pending. Source160/256 Native0 Mac0.\",\"at\":1796693430,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO / PDF R2\",\"first_at\":1796683685}},{\"file\":{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-b7578f4c020e43849da5337f9fd906ab.json\",\"bytes\":667,\"sha256\":\"046cace5a2e862731a438d08c2afdc38b7ad69f7a57adfc485fbd8484dc037c1\",\"gitBlob\":\"fc1d78439fb0a4b5a73bedf7ef5524d286596084\"},\"value\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-b7578f4c020e43849da5337f9fd906ab\",\"state\":\"working\",\"stage\":\"Heading metadata235eb PASS; current-state custody R2 SOURCE ONLY\",\"evidence\":\"235eb PASS b33a/01dc;9metadata-only differences. Newcf9f/8727 public5eccec/readback752a all7 exact. OldcontinuityFAILED/causeUNATTRIBUTED; reader70115freshclosurepending. Mac2624/2304+GCP256/512held.\",\"at\":1796692563,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-30674a23edc04dc3b3771c6d255c64dd\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"Anytype Pinkha original research workspace\",\"first_at\":1796504342}},{\"file\":{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-244d5457ef784b1384cfaa7e4fc4d880.json\",\"bytes\":631,\"sha256\":\"8a73942c1cc02411d56c107f7ed34784baeee3f56e1ca15c43763bc669f0d1bf\",\"gitBlob\":\"cf402617edb6f07858f1d8fb69b7929b52b0f673\"},\"value\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-244d5457ef784b1384cfaa7e4fc4d880\",\"state\":\"working\",\"stage\":\"TOC delivered; Core40 exact Root binding; Heading current-state custody peer; Atomic Root review\",\"evidence\":\"NEXT105 SENT1a25339c0a03aed7 01:17:03; TOCf1f692; Core40binding4385; Heading9 metadata differences/cf9f UNBOUND held2624/2304; Root256/256 Native0.\",\"at\":1796692690,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-47d24eb4e77347f6a89ad79ed46edd17\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796504269}}],\"activeHeartbeat\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"state\":\"working\",\"stage\":\"Atomic R3 exact source-review binding309f: original product/peer and null three-review schema intake\",\"evidence\":\"Fresh01:33 Gitbca6/Asana/HB/GCP outputs absent, no matching writer; PDF originalowner retained. Prepare676e ninehelpers; Root product hash pending, no final bound outputs. Source64/256 Native0 Mac0.\",\"at\":1796693617,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796683698},\"plannedAbsence\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/create-root-review-binding-r1.py\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/root-review-binding-r1.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/root-review-binding-ownership-intake-r1.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/root-review-binding-publication-input-r1.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/ROOT_REVIEW_BINDING.md\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/baseline/gcp_launcher.review-bound.py\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/baseline/root-allocation.review-bound.template.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/baseline/launch-spec.review-bound.template.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/baseline/root-allocation.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/baseline/root-launch-spec.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/candidate/gcp_launcher.review-bound.py\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/candidate/root-allocation.review-bound.template.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/candidate/launch-spec.review-bound.template.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/candidate/root-allocation.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/candidate/root-launch-spec.json\",\"absent\":true}],\"matchingProcesses\":[],\"pdfOwnerNoConcurrentAtomicWritesConfirmed\":true,\"Core40RemainsFrozenForSeparatePeer\":{\"source\":\"ecc2c448e55683f8f8a5a947fb38ccc110c18c19\",\"docs\":\"7ddf686f63acc46fdd2ff5928287fb23923b4929\"},\"originalThreeProductBodiesFullyRead\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/source-r1/AtomicStorage.original.swift\",\"bytes\":700,\"sha256\":\"5197893967990bb38bcbc9d6584f4b52eff3e7624ff2a9f6c7ff8e18e6789add\",\"gitBlob\":\"6941aa33ef89055fe7089d0250632881513425c4\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/source-r1/AtomicStorage.candidate.swift\",\"bytes\":781,\"sha256\":\"9f2f32536771c7683d4228007f8693164d7740a542eacefe4e33f311efb961ee\",\"gitBlob\":\"e42946df6117ebe595e1d4dd1dbce894987f7c47\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/source-r1/AtomicStorageReleaseTests.swift\",\"bytes\":27334,\"sha256\":\"a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946\",\"gitBlob\":\"a2ca994e82043b6a4d0114b1c060daa19b6b1d16\"}],\"existingOriginalPeer\":{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/engine-atomic-storage-value-release-full-source-peer-r1.json\",\"bytes\":26078,\"sha256\":\"826d4a3e040b57ebd8b7479b09d98f9502bf52e2dac33cf97893a8c7593acf94\",\"gitBlob\":\"81cb0e55c175b488abe78253a1d1dd2b623f246b\",\"existingPublicPath\":\"docs/validation/20261207-next-atomic-storage-value-release/engine-full-product-fixture-source-peer-r1.json\",\"existingFullPublicBodyReadBackExact\":true},\"sourceDiskMiB\":64,\"sourceMemoryMiB\":256,\"Mac\":0,\"Native\":0}")
PRODUCT_REVIEW='4c9c9878a0f89c6664683814a643b855f5ccd21c5154b048f066f357d0136bdc'
PRODUCT_PEER=B/'engine-atomic-storage-value-release-full-source-peer-r1.json'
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



# Original nine helper definitions are reused verbatim. All Atomic schema
# adaptation stays in this create-only author; no generated runtime is invoked.
ORIGINAL=B/'anytypecore-four-fixture-cohort-preclaim/native-outer-r3-module-lock-baseline-r2/create-root-review-binding-r1.py'
original=read(ORIGINAL);assert len(original)==23742 and sha(original)=='676e42b58e2feeac23b332686b20c2f76b7ee6da8fac82d77ed06dc486dcd85a'
originalHelpers=functions(original);currentHelpers=functions(Path(__file__).read_bytes())
assert len(originalHelpers)==len(currentHelpers)==9 and originalHelpers==currentHelpers
grantPath=N/'root-reviewed-source-binding-allocation-r1.json';gb=read(grantPath)
assert len(gb)==3779 and sha(gb)=='309f917761d56fac5f2d3b09f025ebb859628e2ba4207140b1bb34f141b8b3f8'
grant=json.loads(gb)
assert grant['authorized']=='SOURCE_ONLY_EXACT_REVIEW_BINDING' and grant['assigneeAgent']=='agent-e5f3e53795564c35a8d9e0db3f7368b4'
assert grant['assigneeRun']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
assert grant['nativeOwner']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and grant['nativeOwnerRun']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
assert grant['nativeDiskMiB']==grant['nativeMemoryMiB']==0 and grant['sourceDiskMiB']==64 and grant['sourceMemoryMiB']==256
completionPath=N/'root-product-review-binding-completion-r1.json';cb=read(completionPath)
assert len(cb)==1120 and sha(cb)=='3909f03903ef5267240136f075e145213e356a743edd0465ea98efc09908f15f'
completion=json.loads(cb)
assert completion['parentGrantSHA256']==sha(gb) and completion['productReviewDependency']=='SATISFIED_SOURCE_ONLY'
assert completion['assigneeAgent']==grant['assigneeAgent'] and completion['assigneeRun']==grant['assigneeRun']
assert completion['Native']==0 and completion['currentNativeAuthorization'] is False
productReviewPath=A/'source-r1/root-whole-product-source-review-r1.json';pb=read(productReviewPath)
assert len(pb)==7261 and sha(pb)==PRODUCT_REVIEW==completion['productRootReview']['sha256']
productReview=json.loads(pb);assert productReview['status']=='SOURCE_CLEAR_NOT_NATIVE'
assert productReview['currentOriginalProductAndNativeOwner']==grant['nativeOwner'] and productReview['currentOriginalNativeRun']==grant['nativeOwnerRun']
assert productReview['actualVerification']['NativeMethods']==0 and productReview['actualVerification']['MacActions']==0
peerBytes=read(PRODUCT_PEER);assert len(peerBytes)==26078 and sha(peerBytes)=='826d4a3e040b57ebd8b7479b09d98f9502bf52e2dac33cf97893a8c7593acf94'
peer=json.loads(peerBytes);assert peer['verdict']=='SOURCE_CLEAR_NO_NATIVE_ACCEPTANCE'
assert peer['reviewer']['agent']=='agent-3f0aa566e5f5467cb3a39b8f30884658' and peer['scope']['ownerAgent']=='agent-ebb7b5e133444fe2b05edab1e3730b6d'
assert peer['scope']['baseline']==productReview['baseline'] and peer['scope']['candidate']==productReview['candidate']
freezePath=N/'whole-source-inverse-and-control-freeze-r1.json';fb=read(freezePath)
assert len(fb)==282710 and sha(fb)=='6077ff41aaebed9ac9258a4b519a01ca3e4042ac91d8bf77cc69a2d718fa5da2'
freeze=json.loads(fb)
assert freeze['frozenControlCount']==len(freeze['allFrozenControls'])==42
assert freeze['frozenControlBytes']==sum(x['bytes'] for x in freeze['allFrozenControls'])==1368275
assert len(freeze['oldOriginalInventory'])==144 and freeze['originalR1R2AllFilesRemainExact'] is True
assert freeze['sourceEditor']=={'agent':grant['assigneeAgent'],'run':grant['assigneeRun']}
assert freeze['originalAtomicProductAndNativeOwnerRetained']['agent']==grant['nativeOwner'] and freeze['originalAtomicProductAndNativeOwnerRetained']['run']==grant['nativeOwnerRun']
protected={}
for row in freeze['allFrozenControls']+freeze['oldOriginalInventory']+ROOT_DOCS:
 p=Path(row['path']);b=read(p)
 assert len(b)==row['bytes'] and sha(b)==row['sha256'],str(p)
 if 'gitBlob' in row:assert blob(b)==row['gitBlob'],str(p)
 protected[str(p)]=info(p,b)
for p in [ORIGINAL,PRODUCT_PEER,freezePath,N/'source-owner.json',O/'source-owner.json',N/'author-current-engine-identity-r1.py',N/'complete-public-source-readback-r1.json']:
 protected[str(p)]=info(p)
rootFull=json.loads(read(A/'root-current-real-engine-source-review-r1/root-complete-source-review-r1.json'))
assert rootFull['status']=='SOURCE_CLEAR_NOT_NATIVE'
assert sha(read(A/'root-current-real-engine-source-review-r1/root-complete-source-review-r1.json'))==grant['rootWholeReviewSHA256']=='7bfb7850ccbd66e4863b05ad8b75e0acaeeb3e167323e73c7048ec2c488978fc'
productFiles={}
for name in ['AtomicStorage.original.swift','AtomicStorage.candidate.swift','AtomicStorageReleaseTests.swift']:
 p=A/'source-r1'/name;b=read(p);productFiles[name]=b;protected[str(p)]=info(p,b)
assert len(productFiles['AtomicStorage.original.swift'])==700 and sha(productFiles['AtomicStorage.original.swift'])=='5197893967990bb38bcbc9d6584f4b52eff3e7624ff2a9f6c7ff8e18e6789add'
assert len(productFiles['AtomicStorage.candidate.swift'])==781 and sha(productFiles['AtomicStorage.candidate.swift'])=='9f2f32536771c7683d4228007f8693164d7740a542eacefe4e33f311efb961ee'
fixture=productFiles['AtomicStorageReleaseTests.swift']
assert len(fixture)==27334 and sha(fixture)=='a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946'
assert sorted(re.findall(r'^    func (test\w+)\(',fixture.decode(),re.M))==sorted(productReview['methods'])==sorted(peer['fixture']['methods'])
assert len(productReview['methods'])==10
productCandidate,productInverse=transform(A/'source-r1/AtomicStorage.original.swift',productFiles['AtomicStorage.original.swift'],[(productReview['wholeProductInverse']['originalBlock'],productReview['wholeProductInverse']['candidateBlock'],1)])
assert productCandidate==productFiles['AtomicStorage.candidate.swift']
# Fresh GCP-only process and canonical Heartbeat observation, without Mac access.
ancestors={os.getpid()};cur=os.getppid()
while cur>1 and cur not in ancestors:
 ancestors.add(cur)
 try:cur=int(Path('/proc/'+str(cur)+'/stat').read_text().split(') ',1)[1].split()[1])
 except (OSError,ValueError,IndexError):break
matches=[]
ps=subprocess.run(['ps','-eo','pid=,ppid=,args='],capture_output=True,text=True,check=True,timeout=5).stdout
for line in ps.splitlines():
 z=line.strip().split(None,2)
 if len(z)==3 and int(z[0]) not in ancestors and any(str(p) in z[2] for p in [N,O]):matches.append({'pid':int(z[0]),'ppid':int(z[1]),'args':z[2]})
assert not matches,matches
OWN_INTAKE['prewriteAtUTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();OWN_INTAKE['prewriteMatchingProcesses']=matches
OWN_INTAKE['prewriteCanonicalHeartbeats']=[]
for run in [grant['assigneeRun'],grant['nativeOwnerRun'],'chat-b7578f4c020e43849da5337f9fd906ab','chat-244d5457ef784b1384cfaa7e4fc4d880']:
 p=Path('/var/lib/project-heartbeat/sessions')/('7853a1da0910baa288f733d9bac9188b--'+run+'.json');b=read(p)
 OWN_INTAKE['prewriteCanonicalHeartbeats'].append({'file':info(p,b),'body':json.loads(b)})
outputs={};profiles={};packageProofs=[]
for cohort,e in EXPECTED.items():
 D=O/cohort;S=N/cohort
 for p,h in [(D/'gcp_launcher.py',e['launcher']),(D/'root-allocation.template.json',e['allocation']),(D/'launch-spec.template.json',e['launch']),(S/'run_original_anytypecore_baseline.py',e['controller']),(S/'native-spec.json',e['spec']),(D/'native-spec.json',e['spec'])]:
  b=read(p);assert sha(b)==h and str(p) in protected,(str(p),h)
 nr=json.loads(read(S/'native-spec.json'))
 assert nr['executionBinding'] is None and all(v is None for v in nr['sourceReview'].values())
 assert nr['resultPolicy']['candidateAuthorized'] is False and nr['methods']==10
 currentInputRows=[];nullInputRows=[]
 for row in nr['inputs']:
  p=S/'inputs'/row['path']
  if row['sha256'] is None:
   assert cohort=='candidate' and row=={'bytes':None,'mode':'100644','path':'accepted-baseline-disposition.json','sha256':None}
   assert not os.path.lexists(p);nullInputRows.append(row);continue
  b=read(p);assert len(b)==row['bytes'] and sha(b)==row['sha256'] and str(p) in protected
  currentInputRows.append(info(p,b))
 actualInputs=[]
 for p in sorted((S/'inputs').rglob('*')):
  st=p.lstat();assert not stat.S_ISLNK(st.st_mode)
  if stat.S_ISDIR(st.st_mode):continue
  assert stat.S_ISREG(st.st_mode);actualInputs.append(str(p))
 assert sorted(x['path'] for x in currentInputRows)==actualInputs and len(currentInputRows)==10
 assert sum(x['bytes'] for x in currentInputRows)==507411 and len(nullInputRows)==(1 if cohort=='candidate' else 0)
 sourceMap=json.loads(read(S/'inputs/original-package-inputs.json'))
 bodies={x['path']:x['content'].encode() for x in sourceMap['originalBodies']}
 assert len(bodies)==68
 fixtureRow=sourceMap['newIdenticalFixture'];assert fixtureRow['content'].encode()==fixture
 bodies[fixtureRow['path']]=fixture
 if cohort=='candidate':
  replacement=sourceMap['candidateOnlyReplacement'];assert replacement['content'].encode()==productCandidate;bodies[replacement['path']]=productCandidate
 assert len(bodies)==69 and set(bodies)==set(sourceMap[cohort+'Files'])
 for path,data in bodies.items():
  row=sourceMap[cohort+'Files'][path]
  assert len(data)==row['bytes'] and sha(data)==row['sha256'] and blob(data)==row['gitBlob'] and row['gitMode']=='100644',path
 assert sum(len(x) for x in bodies.values())==(150664 if cohort=='baseline' else 150745)
 deps=json.loads(read(S/'inputs/original-dependency-git-map.json'));app=json.loads(read(S/'inputs/original-App-Package.resolved'))
 assert deps['trackedEntries']==1028 and deps['regularFiles']==1026 and deps['literalSymlinks']==2 and len(deps['consumedPins'])==3
 assert deps['originalAppPinEntries']==len(app['pins'])==80
 packageProofs.append({'profile':cohort,'files':69,'bytes':sum(len(x) for x in bodies.values()),'allEmbeddedFullSourceBodiesHashAndGitBlobExact':True,'fixtureSHA256':sha(fixture),'methods':10,'inputFiles':10,'inputBytes':507411,'futureInputNullAbsent':bool(nullInputRows),'pins':3,'dependencyEntries':1028,'AppPins':80})
 reviewHashes={'controller':e['controllerReview'],'whole-new-outer-review':e['outerReview'],'atomic-product-fixture':PRODUCT_REVIEW}
 source=read(D/'gcp_launcher.py');sourceReviews=reviews(source);rv=json.loads(json.dumps(sourceReviews))
 assert len(sourceReviews)==(8 if cohort=='baseline' else 9)
 ops=[]
 for label,h in reviewHashes.items():
  before=sourceReviews[label];assert before['sha256'] is None and isinstance(before['path'],str)
  after={**before,'sha256':h};rv[label]=after
  ops.append((repr(before),repr(after),1))
 bound,sp=transform(D/'gcp_launcher.py',source,ops)
 assert reviews(bound)==rv
 beforefunc=functions(source);afterfunc=functions(bound);assert len(beforefunc)==18 and beforefunc==afterfunc
 reviewRows=[];nullReviewRows=[]
 for label,row in sorted(rv.items()):
  if row['sha256'] is None:
   assert cohort=='candidate' and label=='actual-baseline-disposition' and row=={'path':None,'sha256':None}
   nullReviewRows.append({'label':label,**row});continue
  b=read(row['path']);assert sha(b)==row['sha256']
  item=info(row['path'],b);reviewRows.append({'label':label,**item});protected[str(row['path'])]=item
 assert len(reviewRows)==8 and len(nullReviewRows)==(1 if cohort=='candidate' else 0)
 for label,kind in [('controller','controller'),('whole-new-outer-review','outer')]:
  value=json.loads(read(rv[label]['path']))
  assert value['schema']=='pinkha-root-atomic-exact-source-review-binding/2' and value['state']=='SOURCE_CLEAR_NOT_NATIVE'
  assert value['profile']==cohort and value['kind']==kind
  assert value['currentEnginePeer']==grant['assigneeAgent'] and value['currentNativeAuthorization'] is False
  assert value['reviewOnlyNotMac'] is True and value['noAllocationRelease'] is True
  assert value['wholeSourceReview']['sha256']==grant['rootWholeReviewSHA256'] and value['sourceFreezeSHA256']==sha(fb)
  assert value['controller']['sha256']==e['controller'] and value['nativeSpec']['sha256']==e['spec']
  assert value['adaptedSamplerSHA256']=='c6761ff7a9474acf2219df40361779907eecb303ead595ed9663e58710e27d30'
 oldalloc=read(D/'root-allocation.template.json')
 alloc,ap=transform(D/'root-allocation.template.json',oldalloc,[('"rootSourceReviewSHA256": null','"rootSourceReviewSHA256": '+json.dumps(e['controllerReview']),1)])
 av=json.loads(alloc);ao=json.loads(oldalloc);assert ao['rootSourceReviewSHA256'] is None
 ao['rootSourceReviewSHA256']=e['controllerReview'];assert av==ao
 assert av['authorized'] is False and av['candidateAuthorized'] is (cohort=='candidate')
 assert av['rootAuthorizationReference'] is None and av['agent_id']==grant['nativeOwner'] and av['run']==grant['nativeOwnerRun']
 oldlaunch=read(D/'launch-spec.template.json');lo=json.loads(oldlaunch)
 assert lo['reviewInputs']==sourceReviews and lo['rootSourceReviewSHA256'] is None and lo['allocationSHA256'] is None
 launchOps=[]
 for label,h in reviewHashes.items():
  before=json.dumps(sourceReviews[label],sort_keys=True,indent=2).replace('\n','\n    ')
  after=json.dumps(rv[label],sort_keys=True,indent=2).replace('\n','\n    ')
  launchOps.append((json.dumps(label)+': '+before,json.dumps(label)+': '+after,1))
 launchOps += [('"rootSourceReviewSHA256": null','"rootSourceReviewSHA256": '+json.dumps(e['controllerReview']),1),(e['launcher'],sha(bound),1),('"allocationSHA256": null','"allocationSHA256": '+json.dumps(sha(alloc)),1)]
 launch,lp=transform(D/'launch-spec.template.json',oldlaunch,launchOps)
 lv=json.loads(launch);lo['reviewInputs']=rv;lo['rootSourceReviewSHA256']=e['controllerReview'];lo['launcherSHA256']=sha(bound);lo['allocationSHA256']=sha(alloc)
 assert lv==lo
 assert lv['nativeAllocation'] is False and lv['automaticRetry'] is False and lv['candidateAuthorized'] is (cohort=='candidate')
 assert lv['rootAuthorizationReference'] is None and lv['executionBinding'] is None and lv['status']=='SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION'
 assert lv['agent_id']==grant['nativeOwner'] and lv['run']==grant['nativeOwnerRun']
 absentPaths=[D/'root-allocation.json',D/'root-launch-spec.json',Path(lv['allocationGCPPath']),Path(lv['gcpExecutionDirectory'])]
 if cohort=='candidate':
  assert lv['baselinePrerequisite'] is None and av['baselineActualMethods'] is None and av['baselineDispositionSHA256'] is None and nr['baselinePrerequisite'] is None
  assert lv['reviewInputs']['actual-baseline-disposition']=={'path':None,'sha256':None}
  absentPaths.append(S/'inputs/accepted-baseline-disposition.json')
 for p in absentPaths:assert not os.path.lexists(p),str(p)
 for name,b,parent,parentName in [('gcp_launcher.review-bound.py',bound,source,'gcp_launcher.py'),('root-allocation.review-bound.template.json',alloc,oldalloc,'root-allocation.template.json'),('launch-spec.review-bound.template.json',launch,oldlaunch,'launch-spec.template.json')]:
  p=D/name;outputs[p]=b
  outputs[D/(name+'.diff')]=''.join(difflib.unified_diff(parent.decode().splitlines(True),b.decode().splitlines(True),fromfile=str(D/parentName),tofile=str(p))).encode()
 sp['childPath']=str(D/'gcp_launcher.review-bound.py');ap['childPath']=str(D/'root-allocation.review-bound.template.json');lp['childPath']=str(D/'launch-spec.review-bound.template.json')
 profiles[cohort]={'launcher':sp,'allocation':ap,'launch':lp,'unchanged18Functions':{k:sha(v) for k,v in beforefunc.items()},'complete8SourceReviewInputs':reviewRows,'futureActualBaselineReviewUnbound':nullReviewRows,'controllerUnchanged':e['controller'],'nativeSpecUnchanged':e['spec'],'nativeSpecSourceReviewAndExecutionBindingUntouched':True,'nativeAuthorization':False,'originalCandidateInertMarker':cohort=='candidate','actualAllocationAndExecutionPathsAbsent':[str(p) for p in absentPaths],'reviewPathsUnchanged':True,'onlyChangedJSONLeaves':['allocation.rootSourceReviewSHA256','launch.reviewInputs.controller.sha256','launch.reviewInputs.whole-new-outer-review.sha256','launch.reviewInputs.atomic-product-fixture.sha256','launch.rootSourceReviewSHA256','launch.launcherSHA256','launch.allocationSHA256']}
for p,row in protected.items():assert info(p)==row,('protected_changed',p)
proof={'schema':'pinkha.atomic-r3-exact-root-review-binding/1','status':'SOURCE_REVIEW_BOUND_NATIVE_UNALLOCATED','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parentCommit':grant['expectedBranchParent'],'agentId':grant['assigneeAgent'],'runId':grant['assigneeRun'],'conversationId':grant['conversation'],'originalAtomicProductAndNativeOwner':{'agent':grant['nativeOwner'],'run':grant['nativeOwnerRun']},'sourceBindingGrant':info(grantPath),'productReviewCompletion':info(completionPath),'rootProductReview':info(productReviewPath),'acceptedExistingEngineProductPeer':info(PRODUCT_PEER),'existingPeerPublicPath':PREFIX+'engine-full-product-fixture-source-peer-r1.json','existingHistoricalPeerReviewerPreserved':peer['reviewer'],'rootProfileReviews':[info(N/c/'root-controller-source-review-r1.json') for c in EXPECTED]+[info(O/c/'root-whole-outer-source-review-r1.json') for c in EXPECTED],'completeRootEvidence':[info(x['path']) for x in ROOT_DOCS],'originalBindingMechanism':info(ORIGINAL),'originalNinePureAuthoringFunctionsExact':True,'nineHelperHashes':{k:sha(v) for k,v in originalHelpers.items()},'scope':'Exactly three current source-review hashes per profile and strictly dependent allocation/launcher hashes; all runtime function bodies and paths remain unchanged.','AtomicSchemaAdaptation':{'originalPlaceholders':'Python None / JSON null','sourceReviewCounts':{'baseline':8,'candidate':9},'candidateNinthReview':{'label':'actual-baseline-disposition','path':None,'sha256':None},'sourceMarkerSubstitution':'Whole exact path-anchored review subobjects; only each sha256 null leaf changes.','allocationHashWasNull':True,'actualGrantRemainsNull':True,'nativeSpecSourceReviewRemainsNull':True,'executionBindingRemainsNull':True},'profiles':profiles,'protectedBeforeAfterExact':list(protected.values()),'all42FrozenControlsUnchanged':True,'frozenControlBytes':1368275,'all144OldFilesUnchanged':True,'originalProductInverse':productInverse,'original69PackageProofs':packageProofs,'originalSampler':freeze['sampler'],'nativeInvocations':0,'MacActions':0,'generatedRuntimeProgramsExecuted':0,'sourceOnlyDiskBytes':67108864,'sourceOnlyMemoryBytes':268435456,'currentHeadingHoldMiB':{'disk':2624,'memory':2304},'immutableTemplatesPreserved':True,'actualNativeGrant':None,'candidateActualBaselineDisposition':None,'oldLedgerReleased':False,'physicalDeletion':False}
outputs[O/'root-review-binding-r1.json']=encoded(proof)
outputs[O/'ROOT_REVIEW_BINDING.md']=("""# Atomic R3 exact source review binding

Root allocation309f9177 and product completion3909f039 authorize these separate source-only .review-bound files. Each profile binds exactly its current controller review, current outer review and canonical product/ten-fixture review4c9c9878. Full Root review7bfb7850, all four profile proofs, checkers, retained diagnostic and fixed Git input evidence are published. The original Engine product peer826d4a3e is retained at its already published canonical path; its historical reviewer and owner identities are preserved.

The accepted676e binder's nine pure helper definitions remain byte-exact. Atomic-specific authoring handles its original Python None/JSON null placeholders and changes only three review digest leaves plus strictly dependent launcher/allocation digests. All six complete forward/reverse byte chains and eighteen unchanged launcher functions per profile are recorded in root-review-binding-r1.json.

Baseline has eight fully bound source review files. Candidate has the same eight source files plus its unchanged ninth actual-baseline-disposition entry with both path and digest null. Its original true candidate profile markers stay inert in both allocation and launch templates; actual authorized/nativeAllocation remain false, native resultPolicy.candidateAuthorized remains false, and the actual accepted-baseline input remains null and physically absent. Current executionBinding, actual Root authority and native-spec.sourceReview remain null. No actual allocation or execution directory is created.

All42 current frozen controls (1,368,275 bytes),144 old R1/R2 files, original69-package full bodies, identical ten-method fixture,3 pins/1028 dependency entries and80 App pins remain exact. The original product and Native owner is PDF8af6/f4487; the source editor is Enginee5f3/3c33. Budgets, guards, sampler and original caller behavior are unchanged.

Only GCP source authoring and byte/AST verification occurred, under64 MiB disk/256 MiB memory. No generated runtime program, Mac action, SSH, Swift/Xcode, Native test, cleanup, cache reuse or resource release occurred. Actual baseline/candidate and wider App/device acceptance remain open. Future dispatch requires fresh current ownership/budget admission and separate one-attempt Root authority; candidate additionally requires qualified actual baseline evidence.
""").encode()
outputs[O/'create-root-review-binding-r1.py']=Path(__file__).read_bytes()
outputs[O/'root-review-binding-ownership-intake-r1.json']=encoded(OWN_INTAKE)
for p in outputs:assert not os.path.lexists(p),('already_exists',str(p))
indexp=O/'root-review-binding-publication-input-r1.json';assert not os.path.lexists(indexp)
rows=[{'publicPath':PREFIX+str(p.relative_to(A)),'publicDisposition':'add',**info(p,b)} for p,b in outputs.items()]
for row in ROOT_DOCS:
 p=Path(row['path']);rows.append({'publicPath':PREFIX+str(p.relative_to(A)),'publicDisposition':'add',**info(p)})
rows.append({'publicPath':PREFIX+'engine-full-product-fixture-source-peer-r1.json','publicDisposition':'preserve-existing-exact',**info(PRODUCT_PEER)})
assert len({x['publicPath'] for x in rows})==len(rows)
index={'schema':'pinkha.atomic-r3-review-binding-publication-input/1','parentCommit':grant['expectedBranchParent'],'rows':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes'] for x in rows),'nativeAuthority':False,'existingPeerPreservedAtCanonicalPublicPath':True}
ib=encoded(index);assert index['totalBytes']<4*1024**2
for p,row in protected.items():assert info(p)==row,('prewrite_protected_changed',p)
for p,b in outputs.items():
 assert p.is_relative_to(O)
 with open(p,'xb') as f:f.write(b)
 assert read(p)==b
with open(indexp,'xb') as f:f.write(ib)
assert read(indexp)==ib
for p,row in protected.items():assert info(p)==row,('final_protected_changed',p)
print(json.dumps({'status':proof['status'],'proof':info(O/'root-review-binding-r1.json'),'publicationIndex':info(indexp),'files':len(rows),'bytes':index['totalBytes'],'all42CurrentAnd144OldFilesUnchanged':True,'protectedFileCount':len(protected),'profiles':{c:{'launcher':info(O/c/'gcp_launcher.review-bound.py'),'allocation':info(O/c/'root-allocation.review-bound.template.json'),'launch':info(O/c/'launch-spec.review-bound.template.json'),'unchangedFunctions':18,'boundSourceReviewFiles':8,'candidateActualBaselineNullAbsent':c=='candidate','authorized':False,'originalCandidateInertMarker':c=='candidate'} for c in EXPECTED}},sort_keys=True))
