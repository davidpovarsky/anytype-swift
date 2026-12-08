import ast,datetime,difflib,hashlib,json,os,stat,subprocess
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'anytypecore-four-fixture-cohort-preclaim'
N=A/'native-controller-r3-current-pdf-identity'
O=A/'native-outer-r4-current-pdf-identity'
PREFIX='docs/validation/20261207-next-anytypecore-four-fixture-cohort/'
EXPECTED=json.loads("{\"baseline\":{\"launcher\":\"085b8820b4743689127713a1cc9c63481913c4c4e35b99d7d6bdd61ecad5d159\",\"allocation\":\"14b90487f16987452b6a6b2a334fcb49e18addc3ba5e44e7b267f4563d2ba9ff\",\"launch\":\"bb00f594bcfc74a6fc850568525a4094567e32556af2570c2040d783027b61db\",\"controller\":\"6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5\",\"spec\":\"bcca4ae12badeae98a6a124060689e296883a15e38a0e3c56a01e461efa715b5\"},\"candidate\":{\"launcher\":\"bb150ba0a9e7c16bb425d266f97f0aa14b1636ca92f32310e37c2704c4ad15b1\",\"allocation\":\"3efe1b3fec0e4ab6c76a86e57437e731836505c586b2beefd740ac4c8ab16d8a\",\"launch\":\"f94791784150dec98868c313199d5f5851d0253312a2ddbc0b9eb09283359222\",\"controller\":\"eb3b73f406e95f1edb3b368e4c4e4a1d3bf5b1a520423700dcb1c3f42a946dc7\",\"spec\":\"698c6af3dba855fcf265ffaa44c9cadf99683b823b95fca48d154b0ca569fdb1\"}}")
INNER='bee8b7de6b43ba60cf8fa8803877078b4514a461c88375522fc32628f1bd5556'
OUTER='be14ff0037c8644bbd4ddcbac2703168e3bb64afb6cc194a1e2c6b428141c883'
NEW_PATH=str(N/'root-controller-source-review-r1.json')
OWN_INTAKE=json.loads("{\"schema\":\"pinkha.core40-r3-review-binding-ownership-intake/1\",\"atUTC\":\"2026-12-08T01:13:58.101760+00:00\",\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"asana\":{\"task\":\"1221258390677659\",\"modified_at\":\"2026-12-08T01:10:59.407Z\",\"completed\":false,\"fullNotesBytes\":32724,\"fullNotesSHA256\":\"d770e36f6d682d60c04118402c6608b6575f45a3977962431fa002f3852a7a08\",\"startMarkerCount\":1,\"exactStartNote\":\"\\n\\n[Core40 R3 exact accepted source-review binding — active]\\nAfter completing Atomic final publication and verifying both final notes occur exactly once, actual Engine agent-e5f3e53795564c35a8d9e0db3f7368b4 / chat-3c33b21eeb3f4aae90058dc1f3074308 has read Root allocation N3/root-reviewed-source-binding-allocation-r1.json36,333 B SHA5a5af58b938206aa9c59639f1041de8a3ff74726ed2db62e7effb5c27db513d5. Fresh01:08:20UTC task/Git9665a889/canonical HB/GCP checks found no matching writer and all planned bound outputs absent. Root accepted full current review9c67d428, exact controllerbee8b7de/outerbe14ff00 and independent PDF3e2c5798/d94ac7f6.\\nReuse original accepted binder676e42b5 and its nine pure authoring helpers byte-for-byte. Create only separate gcp_launcher.review-bound.py, root-allocation.review-bound.template.json and launch-spec.review-bound.template.json per profile, with full inverses. Root explicitly confirmed these original names after the grant; actual root-allocation.json and execution directories stay absent. Exactly two current review hash literals and strictly dependent hashes may change; all51 frozen source files/91 old files, Native controllers/specs, original81807 and15 inputs72/40/3pins1028 remain unchanged. Publish complete Root/PDF proof documents and source-bound derivatives by normal9665 descendants/full readback. authorized/nativeAllocation/candidateAuthorized stayfalse, actual Native grant and candidate qualified baseline remainUNBOUND/absent. Source64MiB/256MiB, Mac0/Native0, Heading2624/2304 held. Task remains OPEN.\",\"atomicFinalNoteAlreadyVerifiedExactlyOnce\":true},\"git\":{\"ref\":\"refs/heads/codex/chatgpt-wave15-next-anytypecore-cohort40-20261207\",\"node_id\":\"REF_kwDOTOG_cdoAQnJlZnMvaGVhZHMvY29kZXgvY2hhdGdwdC13YXZlMTUtbmV4dC1hbnl0eXBlY29yZS1jb2hvcnQ0MC0yMDI2MTIwNw\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/refs/heads/codex/chatgpt-wave15-next-anytypecore-cohort40-20261207\",\"object\":{\"sha\":\"9665a88981ed1e5f440c8b86a9191d76fa9ab4f5\",\"type\":\"commit\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/commits/9665a88981ed1e5f440c8b86a9191d76fa9ab4f5\"}},\"priorServer\":{\"atUTC\":\"2026-12-08T01:08:20Z\",\"outputs\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/create-root-review-binding-r1.py\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/root-review-binding-r1.json\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/root-review-binding-publication-input-r1.json\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/ROOT_REVIEW_BINDING.md\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/root-review-binding-ownership-intake-r1.json\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/gcp_launcher.review-bound.py\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/root-allocation.review-bound.template.json\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/launch-spec.review-bound.template.json\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/root-allocation.json\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline/root-launch-spec.json\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/gcp_launcher.review-bound.py\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/root-allocation.review-bound.template.json\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/launch-spec.review-bound.template.json\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/root-allocation.json\",\"exists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate/root-launch-spec.json\",\"exists\":false}],\"matchingProcesses\":[]},\"canonicalHeartbeats\":[{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json\",\"value\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"state\":\"working\",\"stage\":\"Atomic R3 delivered b07/bca6 with75 full bodies exact; now Root-authorized Core40 R3 review binding5a5af58b\",\"evidence\":\"Atomic freeze6077/readback189304; both Asana final notes exactly once. Core40 grant5a5af58b read, accepted bee8/be14 and PDF3e2c. Source64/256 Native0; no Mac; Heading2624/2304 held.\",\"at\":1796692025,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796683698}},{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-f4487ab8e6b34c8dabbdda5d676e76ed.json\",\"value\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"state\":\"working\",\"stage\":\"TOC source accepted: Root review7294667 and original App admission handoff f1f692b3 published; next product scope\",\"evidence\":\"TOC Root404cdbef public; final readback244fbaf6; 14 cases NOT_RUN, original host preserved. Core40 peer3e2c/d94a delivered. Source160/256 Native0 Mac0.\",\"at\":1796692324,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO / PDF R2\",\"first_at\":1796683685}},{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-b7578f4c020e43849da5337f9fd906ab.json\",\"value\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-b7578f4c020e43849da5337f9fd906ab\",\"state\":\"working\",\"stage\":\"Heading metadata read job235eb submitted once; result pending\",\"evidence\":\"ONE job235eb under2547; fullpublic700eddf/readback55fd. Original Native3d05/custodyb54f consumed. Mac2624/2304 + GCP256/512 held; diagnostic only, no metadata waiver/replay/release.\",\"at\":1796691203,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-30674a23edc04dc3b3771c6d255c64dd\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"Anytype Pinkha original research workspace\",\"first_at\":1796504342}},{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-244d5457ef784b1384cfaa7e4fc4d880.json\",\"value\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-244d5457ef784b1384cfaa7e4fc4d880\",\"state\":\"working\",\"stage\":\"Core40 Root source clear; Atomic R3 coded; Heading metadata diagnosis authorized; TOC source reviewed\",\"evidence\":\"NEXT104 SENT1a25321d5693bae6 00:50:55; Core40Root9c67 peer d94a; TOCRoot404c; Atomic6077 source; Heading2547 read pending2624/2304 held. Root256/256 Native0.\",\"at\":1796691083,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-47d24eb4e77347f6a89ad79ed46edd17\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796504269}}],\"sourceDiskMiB\":64,\"sourceMemoryMiB\":256,\"Native\":0,\"Mac\":0}")
ACCEPTED_DOCS=json.loads("[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/root-current-real-pdf-source-review-r1/complete-fixed-git-inputs-r1.json\",\"bytes\":737322,\"sha256\":\"eed0ee5f02e6a3bdb96b78da36c6887c705e8a64b01d488303a0a5240ea2c5e5\",\"gitBlob\":\"212e4b1c854bdfdb72d38eff36ae38fc2fec3c34\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/root-current-real-pdf-source-review-r1/root-complete-source-review-r1.json\",\"bytes\":206200,\"sha256\":\"9c67d428ae957d176c717b50bb11d3425a486b45ead20a9751b491d7a2b7af61\",\"gitBlob\":\"d0f4dd5efe84b9ef998bb1e2a29af2a2837b3e93\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/root-current-real-pdf-source-review-r1/root-review-current-r3-r1.py\",\"bytes\":12157,\"sha256\":\"09efcc5fa47ad27eef43c3d39ceebf832adc233527974196d53d17988d90aa12\",\"gitBlob\":\"bea1b1581d28f06df11a73a68b3075f26e803408\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/REVIEW.md\",\"bytes\":3862,\"sha256\":\"51342f88d48c7883755fded71d01fe26147e5f31932e6a5f753105b3b5074fa9\",\"gitBlob\":\"851ad9b03c45a7b59ddf02df485aad5df48cbeb2\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/fresh-end-branch-and-source-closure-r1.json\",\"bytes\":1376,\"sha256\":\"a20d13df3298076aad1cd8f578ce7812268df5f6043358da979dcf1641cc5f17\",\"gitBlob\":\"53be51c429290d81d9b880dc37f90b722fc9e4d4\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/fresh-original-owner-and-scope-intake-r1.json\",\"bytes\":32167,\"sha256\":\"64ee695f9df3a99a1b54fcf3f17d9ad8268f598572b07720abf89fb0fe7e300a\",\"gitBlob\":\"fcba7b674d8596352ef6b8308e9c1ca9e37e432f\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/full-current-validate-controls-context-r1.json\",\"bytes\":13461,\"sha256\":\"bcfc5ddfb7d5b1d7ef99f712f70e07a9f8063a1a28ee9f8b9bc59070332ef109\",\"gitBlob\":\"f94567b2430762bf9e628d48b1455a0f08f99b4b\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/heartbeat-and-root-inbox-delivery-r1.json\",\"bytes\":1298,\"sha256\":\"d89fadad79d300c2c9536cc1fd4754defbfe0c285b34e7ce9afdc76170b856cf\",\"gitBlob\":\"0531e610cf6ba1864454648c02624528b9e77217\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/independent-mechanical-source-review-r2.json\",\"bytes\":346298,\"sha256\":\"d94ac7f6481d3abbed4374f31983768147d504ce6519591963a8c41fa2bcfce0\",\"gitBlob\":\"a5722beff7881deb8bbf1a3987903764de104946\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/independent-source-checker-r1.py\",\"bytes\":16321,\"sha256\":\"f6a9007700cd2167f6a7a9674ceb788305dad282bb08306a41176934cd3cab8a\",\"gitBlob\":\"b90dd227384e80f7c7abca58abab8c8f9712e4a4\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/independent-source-checker-r2.py\",\"bytes\":16502,\"sha256\":\"2024a150c64de4f0ec616706e590a647d4a39672d1ba401a34ec7c776bd9f614\",\"gitBlob\":\"f5227a3175011044bc35a7f6ace3def5670c5cee\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/independent-source-review-r1.json\",\"bytes\":15424,\"sha256\":\"3e2c5798c240cf2b482dfc80592a2f7737a2b2e3c5fe1526e782624938031c94\",\"gitBlob\":\"d9052590e4e05e618f78275fd1343b295a09fe49\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/intake-reporter-original-diagnostic-r1.json\",\"bytes\":2057,\"sha256\":\"f39bb30e8e1ab135a1956de2557d1a1488bae409618ad0c52e5de60746a02536\",\"gitBlob\":\"75a7caab71346f0e464244e170a0d8c935f7ffca\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-core40-r3-current-peer-source-review-r1/mechanical-reviewer-original-diagnostic-r1.json\",\"bytes\":1671,\"sha256\":\"53944310fc13db4bbd1bca1d50d600710e53e10c295bd4da6620c5a7d2965652\",\"gitBlob\":\"f7ae8121a2175573365017c54cd3d9586693a00c\"}]")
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



# Reuse the accepted original create-only review-binding mechanism and nine helpers.
# This author writes source derivatives only; it never executes any runtime controller.
ORIGINAL=A/'native-outer-r3-module-lock-baseline-r2/create-root-review-binding-r1.py'
original=read(ORIGINAL);assert len(original)==23742 and sha(original)=='676e42b58e2feeac23b332686b20c2f76b7ee6da8fac82d77ed06dc486dcd85a'
originalHelpers=functions(original);currentHelpers=functions(Path(__file__).read_bytes())
assert len(originalHelpers)==len(currentHelpers)==9 and originalHelpers==currentHelpers
PARENT_ORIGINAL=A/'native-outer-r2-control-path/create-root-review-binding-r1.py'
assert sha(read(PARENT_ORIGINAL))=='e524efe9ff3311f3f81a08ca6f417e07c4948b8b61bc6e68e93ea825cdcb1c5a'
assert functions(read(PARENT_ORIGINAL))==originalHelpers
grantPath=N/'root-reviewed-source-binding-allocation-r1.json'
grantBytes=read(grantPath);assert len(grantBytes)==36333 and sha(grantBytes)=='5a5af58b938206aa9c59639f1041de8a3ff74726ed2db62e7effb5c27db513d5'
grant=json.loads(grantBytes)
assert grant['schema']=='pinkha.root-exact-core40-r3-reviewed-source-binding-allocation/1'
assert grant['authorizedSourceAgent']==OWN_INTAKE['agent_id']=='agent-e5f3e53795564c35a8d9e0db3f7368b4'
assert grant['authorizedSourceRun']==OWN_INTAKE['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
assert grant['NativeAuthorized'] is False and grant['MacActionsAuthorized']==0
assert grant['sourceDiskMiB']==64 and grant['sourceMemoryMiB']==256
assert grant['oldLedgerReleased'] is False and grant['physicalDeletion'] is False
clarificationPath=N/'root-source-binding-original-filenames-clarification-r1.json'
clarificationBytes=read(clarificationPath)
assert len(clarificationBytes)==835 and sha(clarificationBytes)=='59e2d8a4d9ee9c21f08c76d38e78a1813ee1f59ce0112e589eede0eed86ab585'
clarification=json.loads(clarificationBytes)
assert clarification['parentGrantSHA256']==sha(grantBytes)
assert clarification['sourceOwner']==grant['authorizedSourceAgent'] and clarification['NativeAuthorized'] is False
assert clarification['actualAllocationAndExecutionPathsMustRemainAbsent'] is True and clarification['allOtherParentGrantRulesUnchanged'] is True
assert clarification['authorizedDerivativeNames']==['gcp_launcher.review-bound.py','root-allocation.review-bound.template.json','launch-spec.review-bound.template.json']
innerBytes=read(NEW_PATH);outerBytes=read(O/'root-whole-outer-source-review-r1.json')
assert len(innerBytes)==17801 and sha(innerBytes)==INNER
assert len(outerBytes)==17811 and sha(outerBytes)==OUTER
innerReview=json.loads(innerBytes);outerReview=json.loads(outerBytes)
for review in [innerReview,outerReview]:
 assert review['schema']=='pinkha.root-core40-current-pdf-source-scope-review/1'
 assert review['verdict']=='SOURCE_CLEAR_PENDING_INDEPENDENT_PDF_PEER_AND_EXACT_SOURCE_BINDING_NO_NATIVE'
 assert review['authorization']=={'Mac':False,'Native':False,'candidate':False,'cleanup':False,'oldLedgerRelease':False,'retry':False}
 assert review['currentHeadingHold']=={'diskMiB':2624,'endedDisposition':None,'memoryMiB':2304,'newNativeBlocked':True}
 assert review['preservedSampler']['sha256']=='81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb'
 assert review['completeSourceReview']['sha256']=='9c67d428ae957d176c717b50bb11d3425a486b45ead20a9751b491d7a2b7af61'
 for cohort,profile in review['profiles'].items():
  assert profile['agent_id']==grant['authorizedSourceAgent'] and profile['run']==grant['authorizedSourceRun']
  assert profile['actualNativeRun'] is False and profile['currentReviewAndAuthorizationUNBOUND'] is True
  assert profile['fifteenInputsUnchanged'] is True and profile['fortyMethodsUnchanged'] is True
innerSame=dict(innerReview);outerSame=dict(outerReview)
assert innerSame.pop('scope')=='Native controller and exact fixtures'
assert outerSame.pop('scope')=='Full outer lifecycle and inert launch controls'
assert innerSame==outerSame
freezePath=N/'whole-source-inverse-and-control-freeze-r1.json'
freezeBytes=read(freezePath)
assert len(freezeBytes)==416149 and sha(freezeBytes)=='dea91f559786babb4dd73f579de5f58742ee98a2a4fcfdd48a5e26109455187f'
freeze=json.loads(freezeBytes)
assert freeze['agent_id']==grant['authorizedSourceAgent'] and freeze['run']==grant['authorizedSourceRun']
assert len(freeze['allNewFiles'])==51 and sum(x['bytes'] for x in freeze['allNewFiles'])==1182542
assert len(freeze['oldR2FullInventory'])==91 and freeze['allOriginalR2AndReviewBoundFilesUntouched'] is True
assert freeze['nativeInvocations']==freeze['MacInvocations']==0 and freeze['oldLedgerObligationsReleased'] is False
protected={}
for row in freeze['allNewFiles']+freeze['oldR2FullInventory']+grant['acceptedReviews']+ACCEPTED_DOCS:
 p=Path(row['path']);b=read(p)
 assert len(b)==row['bytes'] and sha(b)==row['sha256'] and blob(b)==row['gitBlob'],str(p)
 protected[str(p)]=info(p,b)
for p in [Path(NEW_PATH),O/'root-whole-outer-source-review-r1.json',grantPath,clarificationPath,ORIGINAL,PARENT_ORIGINAL,freezePath,N/'source-owner.json',O/'source-owner.json']:
 protected[str(p)]=info(p)
# Fresh local process and heartbeat checks; no remote host query is performed.
ancestors={os.getpid()};cur=os.getppid()
while cur>1 and cur not in ancestors:
 ancestors.add(cur)
 try:cur=int(Path('/proc/'+str(cur)+'/stat').read_text().split(') ',1)[1].split()[1])
 except (OSError,ValueError,IndexError):break
ps=subprocess.run(['ps','-eo','pid=,ppid=,args='],capture_output=True,text=True,check=True,timeout=5).stdout
matching=[]
for line in ps.splitlines():
 parts=line.strip().split(None,2)
 if len(parts)==3 and int(parts[0]) not in ancestors and any(str(p) in parts[2] for p in [N,O]):
  matching.append({'pid':int(parts[0]),'ppid':int(parts[1]),'args':parts[2]})
assert not matching,matching
OWN_INTAKE['prewriteAtUTC']=datetime.datetime.now(datetime.timezone.utc).isoformat()
OWN_INTAKE['prewriteMatchingProcesses']=matching
OWN_INTAKE['prewriteCanonicalHeartbeats']=[]
for run in ['chat-3c33b21eeb3f4aae90058dc1f3074308','chat-f4487ab8e6b34c8dabbdda5d676e76ed','chat-b7578f4c020e43849da5337f9fd906ab','chat-244d5457ef784b1384cfaa7e4fc4d880']:
 p=Path('/var/lib/project-heartbeat/sessions')/('7853a1da0910baa288f733d9bac9188b--'+run+'.json')
 hb=read(p);OWN_INTAKE['prewriteCanonicalHeartbeats'].append({'file':info(p,hb),'body':json.loads(hb)})
for cohort,e in EXPECTED.items():
 for p,h in [(O/cohort/'gcp_launcher.template.py',e['launcher']),(O/cohort/'root-allocation.template.json',e['allocation']),(O/cohort/'launch-spec.template.json',e['launch']),(N/cohort/'run_original_anytypecore_cohort.py',e['controller']),(N/cohort/'native-spec.json',e['spec']),(O/cohort/'native-spec.json',e['spec'])]:
  b=read(p);assert sha(b)==h,(p,sha(b),h);assert str(p) in protected
 for p in (O/cohort/'root-allocation.json',O/cohort/'root-launch-spec.json'):
  assert not os.path.lexists(p),str(p)
declared=json.loads(read(N/'baseline/native-spec.json'))['inputs']
assert len(declared)==15 and declared==json.loads(read(N/'candidate/native-spec.json'))['inputs']
inputs=[]
for entry in declared:
 p=N/'inputs'/entry['path'];b=read(p)
 assert len(b)==entry['bytes'] and sha(b)==entry['sha256'],entry
 inputs.append(p);assert str(p) in protected
actual=[]
for p in sorted((N/'inputs').rglob('*')):
 s=p.lstat();assert not stat.S_ISLNK(s.st_mode),str(p)
 if stat.S_ISDIR(s.st_mode):continue
 assert stat.S_ISREG(s.st_mode),str(p);actual.append(p)
assert sorted(inputs)==actual and sum(protected[str(p)]['bytes'] for p in inputs)==722766
outputs={};profiles={}
common=[('UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW',INNER,1),('UNBOUND_ROOT_CORE40_OUTER_REVIEW',OUTER,1)]
for cohort,e in EXPECTED.items():
 D=O/cohort
 source=read(D/'gcp_launcher.template.py')
 bound,sp=transform(D/'gcp_launcher.template.py',source,common)
 beforefunc=functions(source);afterfunc=functions(bound)
 assert len(beforefunc)==18 and beforefunc==afterfunc
 rv=reviews(bound);assert len(rv)==26
 expected_reviews=reviews(source)
 assert expected_reviews['controller']['path']==NEW_PATH
 assert expected_reviews['whole-new-outer-review']['path']==str(O/'root-whole-outer-source-review-r1.json')
 expected_reviews['controller']['sha256']=INNER
 expected_reviews['whole-new-outer-review']['sha256']=OUTER
 assert rv==expected_reviews
 rb=[]
 for name,v in sorted(rv.items()):
  b=read(v['path']);assert sha(b)==v['sha256'],(name,v)
  row=info(v['path'],b);rb.append({'label':name,**row});protected[str(v['path'])]=row
 oldalloc=read(D/'root-allocation.template.json')
 alloc,ap=transform(D/'root-allocation.template.json',oldalloc,[('UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW',INNER,1)])
 av=json.loads(alloc);ao=json.loads(oldalloc)
 ao['rootSourceReviewSHA256']=INNER;assert av==ao
 assert av['authorized'] is False and av['candidateAuthorized'] is False and av['otherCohortAuthorized'] is False
 assert av['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
 oldlaunch=read(D/'launch-spec.template.json')
 launch,lp=transform(D/'launch-spec.template.json',oldlaunch,[('UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW',INNER,2),('UNBOUND_ROOT_CORE40_OUTER_REVIEW',OUTER,1),(e['launcher'],sha(bound),1),(e['allocation'],sha(alloc),1)])
 lv=json.loads(launch);lo=json.loads(oldlaunch)
 lo['reviewInputs']=rv;lo['rootSourceReviewSHA256']=INNER;lo['launcherSHA256']=sha(bound);lo['allocationSHA256']=sha(alloc)
 assert lv==lo
 assert lv['nativeAllocation'] is False and lv['candidateAuthorized'] is False and lv['automaticRetry'] is False
 assert lv['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
 assert lv['status']=='SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION'
 assert not os.path.lexists(lv['gcpExecutionDirectory']),lv['gcpExecutionDirectory']
 assert not os.path.lexists(lv['allocationGCPPath']),lv['allocationGCPPath']
 if cohort=='candidate':
  assert lv['baselineOutcomeDispositionSHA256']=='UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION'
  assert not os.path.lexists(N/'inputs'/'qualified-baseline-disposition.json')
 else:assert lv['baselineOutcomeDispositionSHA256']=='NOT_REQUIRED_FOR_FIRST_BASELINE'
 for name,b,parent in [('gcp_launcher.review-bound.py',bound,source),('root-allocation.review-bound.template.json',alloc,oldalloc),('launch-spec.review-bound.template.json',launch,oldlaunch)]:
  p=D/name;outputs[p]=b
  parentName={'gcp_launcher.review-bound.py':'gcp_launcher.template.py','root-allocation.review-bound.template.json':'root-allocation.template.json','launch-spec.review-bound.template.json':'launch-spec.template.json'}[name]
  outputs[D/(name+'.diff')]=''.join(difflib.unified_diff(parent.decode().splitlines(True),b.decode().splitlines(True),fromfile=str(D/parentName),tofile=str(p))).encode()
 sp['childPath']=str(D/'gcp_launcher.review-bound.py');ap['childPath']=str(D/'root-allocation.review-bound.template.json');lp['childPath']=str(D/'launch-spec.review-bound.template.json')
 profiles[cohort]={'launcher':sp,'allocation':ap,'launch':lp,
  'unchanged18Functions':{k:sha(v) for k,v in beforefunc.items()},'complete26ReviewInputs':rb,
  'nativeAuthorization':False,'actualAllocationAbsent':True,'gcpAttemptAbsent':True,
  'controllerUnchanged':e['controller'],'nativeSpecUnchanged':e['spec'],
  'onlyChangedJSONLeafPaths':['allocation.rootSourceReviewSHA256','launch.reviewInputs.controller.sha256','launch.reviewInputs.whole-new-outer-review.sha256','launch.rootSourceReviewSHA256','launch.launcherSHA256','launch.allocationSHA256'],
  'reviewPathsUnchanged':True,'candidateActualDispositionPresent':False if cohort=='candidate' else None}
for p,row in protected.items():assert info(p)==row,('protected_changed',p)

proof={'schema':'pinkha.core40-r3-exact-root-review-binding/1','status':'SOURCE_REVIEW_BOUND_NATIVE_UNALLOCATED',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parentCommit':'9665a88981ed1e5f440c8b86a9191d76fa9ab4f5',
 'agentId':grant['authorizedSourceAgent'],'runId':grant['authorizedSourceRun'],'conversationId':grant['conversation_id'],
 'sourceBindingGrant':info(grantPath),'sourceFilenameClarification':info(clarificationPath),
 'rootInnerReview':info(NEW_PATH),'rootOuterReview':info(O/'root-whole-outer-source-review-r1.json'),
 'acceptedCompleteRootAndPDFReviews':grant['acceptedReviews'],'completeReviewPublicationBodies':[info(row['path']) for row in ACCEPTED_DOCS],
 'originalBindingMechanism':info(ORIGINAL),'originalMechanismParent':info(PARENT_ORIGINAL),
 'originalNinePureAuthoringFunctionsExact':True,'nineAuthoringHelperHashes':{k:sha(v) for k,v in originalHelpers.items()},
 'scope':'Exactly the two current Root review hash literals and strictly dependent launcher/allocation hashes; existing review paths already correct.',
 'profiles':profiles,'protectedBeforeAfterExact':list(protected.values()),
 'frozenRuntimeFiles':51,'frozenRuntimeBytes':1182542,'oldR2AndReviewBoundFilesPreserved':91,
 'nativeInputs':{'count':15,'bytes':722766,'unchanged':True},
 'originalSourceInputs':'72 source files; four unchanged ten-method fixtures (40 total); three pins and1028 dependency-map rows remain unchanged.',
 'nativeInvocations':0,'MacActions':0,'sourceOnlyDiskBytes':67108864,'sourceOnlyMemoryBytes':268435456,
 'currentHeadingHoldMiB':{'disk':2624,'memory':2304},'runtimeOutcomesClaimed':False,
 'immutableTemplatesPreserved':True,'actualNativeGrant':'UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',
 'candidateActualBaselineDisposition':'UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION',
 'oldLedgerReleased':False,'physicalDeletion':False}
outputs[O/'root-review-binding-r1.json']=encoded(proof)
outputs[O/'ROOT_REVIEW_BINDING.md']=("""# Core40 R3 exact Root source review binding

The completed current Root controller review bee8b7de and outer review be14ff00 are bound in separate baseline and candidate source outputs. The complete Root review9c67d428 and independent PDF review3e2c5798 with mechanical proofd94ac7f6 are retained and published in full. Only two current review hash literals and strictly dependent launcher/allocation hashes change; existing paths already name the current R3 source.

Root source allocation5a5af58b and filename clarification59e2d8a4 authorize the original separate .review-bound filenames. Actual root-allocation.json, actual launch inputs and GCP execution directories remain absent. All authorization flags remain false. Candidate still requires a separately accepted actual qualified baseline disposition and a distinct one-attempt grant.

The accepted original binder676e42b5 is reused with its nine pure authoring helper functions byte-exact, retaining e524efe9 provenance. Full forward/reverse proofs for all six bound files, eighteen unchanged launcher helper bodies per profile, and all twenty-six complete review inputs per profile are recorded in root-review-binding-r1.json.

All51 frozen current source/control/diff files (1,182,542 bytes) and91 old R2/review-bound files are rechecked unchanged. Native controllers, native specs, sampler81807, all15 original input files (722,766 bytes),72 source files, four40-method fixtures and3 pins/1028 dependency-map entries retain their exact bodies. Current Enginee5f3/3c33 ownership and truthful PDF8af6 identity are preserved; conservative numerical floors remain unchanged.

This is GCP source work under64 MiB disk/256 MiB memory. No Mac query, staging, SSH, Swift/Xcode, Native invocation, cleanup or resource release occurred. The separately held Heading2624 MiB/2304 MiB allocation remains until Root's independent actual custody disposition. These source artifacts contain no actual Native result or authorization.
""").encode()
outputs[O/'create-root-review-binding-r1.py']=Path(__file__).read_bytes()
outputs[O/'root-review-binding-ownership-intake-r1.json']=encoded(OWN_INTAKE)
for p in outputs:assert not os.path.lexists(p),('already_exists',str(p))
indexp=O/'root-review-binding-publication-input-r1.json';assert not os.path.lexists(indexp),str(indexp)
rows=[{'publicPath':PREFIX+str(p.relative_to(A)),**info(p,b)} for p,b in outputs.items()]
publishProofs=[Path(NEW_PATH),O/'root-whole-outer-source-review-r1.json',grantPath,clarificationPath]+[Path(x['path']) for x in ACCEPTED_DOCS]
for p in publishProofs:
 rel=p.relative_to(A) if p.is_relative_to(A) else p.relative_to(B)
 rows.append({'publicPath':PREFIX+str(rel),**info(p)})
assert len({r['publicPath'] for r in rows})==len(rows)
index={'schema':'pinkha.core40-r3-review-binding-publication-input/1','parentCommit':proof['parentCommit'],
 'rows':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes'] for x in rows),'nativeAuthority':False}
ib=encoded(index)
assert index['totalBytes']<4*1024**2
for p,row in protected.items():assert info(p)==row,('prewrite_protected_changed',p)
for p,b in outputs.items():
 with open(p,'xb') as f:f.write(b)
 assert read(p)==b
with open(indexp,'xb') as f:f.write(ib)
assert read(indexp)==ib
for p,row in protected.items():assert info(p)==row,('final_protected_changed',p)
print(json.dumps({'status':proof['status'],'proof':info(O/'root-review-binding-r1.json'),'publicationIndex':info(indexp),
 'files':len(rows),'bytes':index['totalBytes'],'all51FrozenControlsUnchanged':True,'all91OldFilesUnchanged':True,
 'protectedFileCount':len(protected),'profiles':{c:{'launcher':info(O/c/'gcp_launcher.review-bound.py'),'allocation':info(O/c/'root-allocation.review-bound.template.json'),
 'launch':info(O/c/'launch-spec.review-bound.template.json'),'unchangedFunctions':18,'reviewInputs':26,'authorized':False} for c in EXPECTED}},sort_keys=True))
