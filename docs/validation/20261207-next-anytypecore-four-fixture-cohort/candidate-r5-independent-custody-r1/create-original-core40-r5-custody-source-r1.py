from pathlib import Path
import ast,json,hashlib,datetime,os,stat,sys,re,base64,shlex
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
C=A/'candidate-r5-independent-custody-r1';P=A/'candidate-r5-actual-outcome-intake-r1'
Q=B/'atomic-storage-release-preclaim/baseline-r4-independent-custody-r1/complete-bootstrap-receipt-selection-r3'
N=A/'native-controller-r6-protoc-extraction-candidate';D=A/'native-outer-r7-protoc-extraction-candidate/candidate'
agent='agent-e5f3e53795564c35a8d9e0db3f7368b4';run='chat-3c33b21eeb3f4aae90058dc1f3074308'
def sha(b):return hashlib.sha256(b).hexdigest()
def rd(p,expected=None):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if expected:assert sha(b)==expected,str(p)
 return b
def row(p,b=None):
 p=Path(p);b=rd(p) if b is None else b
 return {'path':str(p),'bytes':len(b),'sha256':sha(b)}
def wr(p,b):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert rd(p)==b
 return row(p,b)
def js(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def funcs(t):
 ls=t.splitlines(keepends=True)
 return {x.name:''.join(ls[x.lineno-1:x.end_lineno]) for x in ast.parse(t).body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))}

assert not os.path.lexists(C)
matches=[]
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  b=p.read_bytes()
  if str(C).encode() in b:matches.append(int(p.parent.name))
 except (FileNotFoundError,PermissionError,ProcessLookupError):pass
assert not matches,matches
rawproof=P/'actual-complete-raw-readback-r5.json'
rp=json.loads(rd(rawproof,'25d4f77283c790e73516f4657596ab3b3b125cf643fb3502cc598d8eadc27a26'))
r=json.loads(rd(P/'raw-originals/177-receipt.json','4e425e6f55d44ee30c85a518f17d0c8dfcee41d1d175adf4d0cefdcba88742ef'))
s=json.loads(rd(P/'raw-originals/194-core40-candidate-r5-20261208-supervisor.json','f6697d7e1d16fbf4fe1c1181bcec0afc8f4d0835ded733d04e9eea1061ef3bd8'))
m=json.loads(rd(P/'raw-originals/015-complete-manifest.json','19f2fe49c59343d952a87c5554584fc0dd544c7dee71af0e61fd13e492d47227'))
g=json.loads(rd(P/'gcp-original-receipt.json','1a2db5d2496cd60f7c71d5a799fa0e12e3fb5b7c6aeb322d84609c067dcc6995'))
payload=json.loads(rd(D/'actual-control-payload-r5.json','25f08323431db8f2161611b815edebeedc9d6a88dd3dcb76e7a277297581143e'))
files={}
for name,item in payload['files'].items():
 b=base64.b64decode(item['base64'],validate=True)
 assert len(b)==item['bytes'] and sha(b)==item['sha256']
 assert {'bytes':len(b),'sha256':sha(b)}==g['inputIdentities'][name]
 files[name]=b
assert len(files)==20 and sum(map(len,files.values()))==851380
spec=json.loads(files['native-spec.json']);pm=json.loads(files['inputs/original-package-inputs.json'])
assert sha(files['native-spec.json'])==r['specSHA256']=='261fb15736593db29289111f759d1ec908fd508102f273cb248e8c8acc557763'
assert sha(files['run_original_anytypecore_cohort.py'])==r['controllerSHA256']=='bf0eedac2c50d5d75503c46a0ad8836dd8d1df27fd1a1222f9d9d5166cd55db8'
assert r['resolveExit']==r['nativeExit']==r['exit']==0 and r['nativeAcceptance'] is True
assert r['actualCases']['counts']=={'failedTests':0,'passedTests':40,'skippedTests':0,'totalTestCount':40}
assert r['actualCases']['complete40'] is True and r['actualCases']['exportedWitnessContentQualified'] is False
assert r['tests_run']==r['fixtureMethods']==40 and len(r['commands'])==len(r['actualChildClosure'])==88
assert s['exitCode']==g['exitCode']==1 and s['wrapperMemoryBudgetExceeded'] is True and s['wrapperKernelMaxRSSBytes']==34275328
assert s.get('error') is s.get('closureError') is None
OUT=Path(r['completeCustody']['manifest']).parent;OLD=Path(spec['control']);WORK=Path(spec['work']);ATTEMPT=r['attempt']
assert OUT==OLD/'evidence'/ATTEMPT and ATTEMPT=='core40-candidate-r5-20261208'
retained={}
for item in rp['files']:
 b=rd(item['path'],item['sha256']);assert len(b)==item['bytes']
 assert item['originalPath'] not in retained
 retained[item['originalPath']]={'bytes':len(b),'sha256':sha(b),'metadata':[item[k] for k in ('originalMode','originalUID','originalGID','originalMtimeNS')],'role':'retainedRaw'}
assert len(retained)==198 and sum(x['bytes'] for x in retained.values())==14702891
wire={str(OLD/name):{'bytes':len(b),'sha256':sha(b),'metadata':None,'role':'wireControl'} for name,b in files.items()}
witness={}
for name,item in r['actualCases']['attachmentExport'].items():
 if item['type']!='file':continue
 assert m['trees']['raw-evidence']['native-attachments/'+name]==item
 path=str(OUT/'native-attachments'/name)
 witness[path]={'bytes':item['size'],'sha256':item['sha256'],'metadata':None,'role':'wireWitness'}
wire.update(witness)
assert len(witness)==64 and sum(x['bytes'] for x in witness.values())==47239
# Evaluate only the exact original terminal JSON print expression, never main/controller code.
tree0=ast.parse(files['run_original_anytypecore_cohort.py'].decode())
main=next(n for n in tree0.body if isinstance(n,ast.FunctionDef) and n.name=='main')
terminal=next(n.value for n in main.body if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='print')
assert len(terminal.args)==1
expr=ast.Expression(terminal.args[0]);ast.fix_missing_locations(expr)
stdout=(eval(compile(expr,'<original-controller-terminal-json-expression>','eval'),{'json':json,'r':r,'exit_code':0,'phase':OUT})+'\n').encode()
additional=[
 {'path':str(OUT/'executed-controller.py'),'bytes':len(files['run_original_anytypecore_cohort.py']),'sha256':sha(files['run_original_anytypecore_cohort.py']),'previousPhysicalBodyCaptured':False,'basis':'Exact original executed controller payload plus sealed manifest row; not in the prior 198 body capture'},
 {'path':str(OLD/(ATTEMPT+'-supervisor.stdout')),'bytes':len(stdout),'sha256':sha(stdout),'previousPhysicalBodyCaptured':False,'basis':'Expected complete body derived from the exact original terminal JSON print expression and actual native receipt; not a prior physical log observation'},
 {'path':str(OLD/(ATTEMPT+'-supervisor.stderr')),'bytes':0,'sha256':sha(b''),'previousPhysicalBodyCaptured':False,'basis':'Expected empty controller stderr from the actual successful terminal path; actual physical nonempty bytes cause refusal'}
]
execrow=m['trees']['raw-evidence']['executed-controller.py']
assert execrow['sha256']==additional[0]['sha256'] and execrow['size']==additional[0]['bytes']
for item in additional:
 assert item['path'] not in wire and item['path'] not in retained
 wire[item['path']]={'bytes':item['bytes'],'sha256':item['sha256'],'metadata':None,'role':'wireControl'}
assert not set(retained)&set(wire)
wire_bytes=sum(x['bytes'] for x in wire.values());bound={**retained,**wire}
assert len(wire)==87 and len(bound)==285
roots=[str(OUT),str(OLD),str(WORK),'/Users/m1/.local/state/mac-storage/leases']
bindings=[]
for path,item in sorted(bound.items()):
 index=next(i for i,root in enumerate(roots) if Path(path).is_relative_to(Path(root)))
 name=str(Path(path).relative_to(roots[index]))
 bindings.append([index,name,item['bytes'],item['sha256'],item['metadata'],item['role']])
types={'.':'directory'}
for prefix,root in (('raw-evidence',OUT),('frozen-controls',OLD/'inputs')):
 for name,item in m['trees'][prefix].items():
  path=root if name=='.' else root/name
  rel=path.relative_to(OLD).as_posix()
  assert rel not in types;types[rel]=item['type']
for name in ['bootstrap-receipt.json',*files,
 *(str(Path('evidence')/ATTEMPT/x) for x in ('receipt.json','complete-manifest.json','complete-phase.tar.gz','seal-readback.json')),
 *(ATTEMPT+'-supervisor'+suffix for suffix in ('.json','.stdout','.stderr'))]:
 if name in types:assert types[name]=='file'
 else:types[name]='file'
for name in list(types):
 for ancestor in Path(name).parents:
  key=ancestor.as_posix()
  if key in types:assert types[key]=='directory'
  else:types[key]='directory'
control_files=sum(v=='file' for v in types.values())
xc={str(OUT/name):item for name,item in m['trees']['raw-evidence'].items() if name.startswith('AnytypeCoreCohort40.xcresult/') and item['type']=='file'}
assert len(xc)==168 and sum(x['size'] for x in xc.values())==493445
predicted_wire={str(OLD/name) for name,v in types.items() if v=='file'}-{str(OUT/'complete-phase.tar.gz'),str(OLD/'bootstrap-receipt.json')}-set(retained)-set(xc)
assert predicted_wire==set(wire),(predicted_wire-set(wire),set(wire)-predicted_wire)
assert len(pm['candidateFiles'])==72 and sum(x['bytes'] for x in pm['candidateFiles'].values())==189552
assert len(spec['inputs'])==16 and sum(x['bytes'] for x in spec['inputs'])==727866
assert pm['candidate']==spec['source']==r['source'] and spec['expectedCases']==pm['expectedCases']==r['actualCases']['expected']
assert r['completeCustody']['members']==10091 and r['completeCustody']['fileBytes']==816420091
bootstrap=rd(D/'control_bootstrap.py','37927748d624311482e0f9e28b89b1179486d56388b92c2776cbe5c8f79c1203')
allocation=json.loads(files['root-allocation.json'])
cfg={'allocation':r['allocationSHA256'],'archive':r['completeCustody'],'controller':r['controllerSHA256'],'readerPID':rp['reader']['pid'],'source':r['source'],'spec':r['specSHA256'],'labels':[x['label'] for x in r['commands']],'processPIDs':[s['wrapperPID'],r['controller_pid']]+[x['pid'] for x in r['commands']],'bindings':bindings,'roots':roots,'expectedCases':spec['expectedCases'],'actualCasesSHA256':sha(json.dumps(r['actualCases'],sort_keys=True,separators=(',',':')).encode()),'additionalExpectedBodies':additional,'additionalPhysicalPaths':[x['path'] for x in additional],'bootstrapPayloadSHA256':sha(rd(D/'actual-control-payload-r5.json')),'bootstrapProducerSHA256':sha(bootstrap),'bootstrapRootAuthorizationReference':allocation['rootAuthorizationReference'],'originalPayloadPaths':sorted(files),'retainedRawBytes':14702891,'retainedRawCount':198,'retainedRawEnvelope':row(P/'actual-failure-mac1-r2.stdout'),'retainedRawReadback':row(rawproof),'wireCount':len(wire),'wireBytes':wire_bytes,'witnessCount':len(witness),'witnessBytes':47239,'wrapperBudgetFailure':{'wrapperMemoryBudgetExceeded':True,'wrapperKernelMaxRSSBytes':34275328,'wrapperAllowanceBytes':25165824,'erasedByCustody':False},'xcresultBytes':493445,'xcresultFiles':168}
assert cfg['readerPID']==74191
protected=[row(x['path']) for x in rp['files']]
protected += [row(p) for root in (N,D) for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink()]
protected += [row(Q/'read-current-originals-r3.py'),row(Q/'launch-current-originals-r3.py'),row(P/'gcp-original-receipt.json'),row(rawproof)]
disposition=B/'current-native-role-dispositions-20261208-0724-r1/root-ended-core40-r5-native-forecast-disposition-r1.json'
rd(disposition,'fe25c8e16e6e414fa5083c7a59424dab07d68d7e8956320138aa0dead2c7e21c')
floor=B/'current-native-role-dispositions-20261208-0724-r1/root-current-held-role-floor-with-atomic-candidate-r5-r1.json'
rd(floor,'53257ff49ea0f1e320da5e7c6873192e8a9c3cff94f099e6e97498ae9794489e')
protected += [row(disposition),row(floor)]
old=rd(Q/'read-current-originals-r3.py','a72791d1474d85f1edce70a3420645b6711e06ec4500e526a0fb06ac6473a1d4').decode();t=old;ops=[]
def rep(a,b,n=1):
 global t
 assert t.count(a)==n,(a[:200],t.count(a),n)
 positions=[m.start() for m in re.finditer(re.escape(a),t)];before=sha(t.encode());t=t.replace(a,b);ops.append({'old':a,'new':b,'count':n,'oldPositions':positions,'newPositions':[x+i*(len(b)-len(a)) for i,x in enumerate(positions)],'beforeSHA256':before,'afterSHA256':sha(t.encode())})

line=next(x for x in t.splitlines() if x.startswith('CFG=json.loads('))
rep(line,'CFG=json.loads('+repr(json.dumps(cfg,separators=(',',':'),sort_keys=True))+')')
for a,b in [
 ('/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/evidence/baseline-r4-pcm-tmp-20261208-f4487ab8',str(OUT)),
 ('/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp',str(OLD)),
 ('/Users/m1/builds/pinkha-next-atomic-storage-baseline-r4-pcm-tmp-255b921a-f4487ab8',str(WORK)),
 ('baseline-r4-pcm-tmp-20261208-f4487ab8',ATTEMPT),
 ('agent-8af61d3d52e94198b2d2a0e250635bbb',agent),
 ('chat-f4487ab8e6b34c8dabbdda5d676e76ed',run),
 ('pinkha-next-atomic-storage-255b921a-','pinkha-next-anytypecore-cohort40-255b921a-'),
 ('pinkha-atomic-storage-255b921a-','pinkha-anytypecore-cohort40-255b921a-'),
 ('.atomic-storage-owner.json','.anytypecore-cohort40-owner.json'),
 ('pinkha.atomic-storage','pinkha.anytypecore-cohort40'),
 ('original-native10','original-native40'),
 ('AtomicStorageRelease.xcresult','AnytypeCoreCohort40.xcresult'),
 ('original69Files','original72Files'),
 ('declared10Inputs','declared16Inputs'),
 ('captured22Witnesses','captured64Witnesses'),
 ('all237OriginalBodiesReverified','all285OriginalBodiesReverified'),
 ('all11888MembersIndependentlyReadAndMatched','all10091MembersIndependentlyReadAndMatched'),
 ('all11888ManifestNodesCurrentlyExact','all10091ManifestNodesCurrentlyExact'),
 ('bootstrapOriginalIdentityAndPayload14Matched','bootstrapOriginalIdentityAndPayload20Matched'),
 ('originalSource69Materialized','originalSource72Materialized'),
 ('complete-baseline-independent-closure','complete-candidate-independent-closure')]:
 rep(a,b,t.count(a))
rep('actual ended Atomic baseline10 result','actual ended Core40 candidate result, including its separate supervisor budget failure')
rep('len(bound)==237','len(bound)==285')
rep('==14475093','==14702891',t.count('==14475093'))
rep('==39 and sum(x["bytes"] for x in wire_expected.values())==718799','==87 and sum(x["bytes"] for x in wire_expected.values())=='+str(wire_bytes))
rep('len(witness_expected)==22 and sum(x["bytes"] for x in witness_expected.values())==23032','len(witness_expected)==64 and sum(x["bytes"] for x in witness_expected.values())==47239')
rep('r["status"]=="ACTUAL_BASELINE_RESULT_RETAINED_ALL_CUSTODY_CLOSED" and r["exit"]==65','r["status"]=="ACTUAL_CORE40_CANDIDATE_PASS_ALL_CUSTODY_CLOSED" and r["exit"]==0')
rep('r.get("nativeExit")==65','r.get("nativeExit")==0')
rep('r["tests_run"]==10 and r["fixtureMethods"]==10 and r["nativeAcceptance"] is False','r["tests_run"]==40 and r["fixtureMethods"]==40 and r["nativeAcceptance"] is True')
rep('cases["actualNativeCaseNodes"]==10','cases["actualNativeCaseNodes"]==40')
rep('cases["complete10"]','cases["complete40"]')
rep('{"failedTests":7,"passedTests":3,"skippedTests":0,"totalTestCount":10}','{"failedTests":0,"passedTests":40,"skippedTests":0,"totalTestCount":40}')
rep('cases["rawNativeExit"]==65 and cases["baselineFailureAssumed"] is False and cases["nativeAcceptance"] is False','cases["rawNativeExit"]==0 and cases["baselineFailureAssumed"] is False and cases["nativeAcceptance"] is True')
rep('r["futureCandidateAuthorized"] is False','r["otherCohortAuthorized"] is False')
rep('s["exitCode"]==65','s["exitCode"]==1')
for a,b in [('90598','83340'),('90585','83333'),('33161216','34275328')]:rep(a,b,t.count(a))
rep('l["exit"]==sl["exit_code"]==65','l["exit"]==0 and sl["exit_code"]==1')
rep('native["exit"]==65','native["exit"]==0')
rep('manifest["members"]==11888','manifest["members"]==10091')
rep('manifest["nativeExit"]==65','manifest["nativeExit"]==0')
rep('{"original-source":107,"original-private-cache":9511,"frozen-controls":12,"raw-evidence":2258}','{"original-source":110,"original-private-cache":9535,"frozen-controls":18,"raw-evidence":428}')
rep('len(rows)==11888','len(rows)==10091')
rep('archive.stat().st_size==538324203','archive.stat().st_size==423655280')
rep('total==929708641','total==816420091')
rep('spec["cohort"]=="baseline"','spec["cohort"]=="candidate"')
rep('len(inputs)==10 and sum(x["bytes"] for x in inputs)==507411','len(inputs)==16 and sum(x["bytes"] for x in inputs)==727866')
rep('86f43397c34d506540dbe14cabe2e3ba8e692c91307ef4586a799e4b5bac0c30','2e97c6a08e0972403c8235dddea36965a05573b8d55125c1f6ad09665917a397')
rep('pm["baseline"]==CFG["source"]','pm["candidate"]==CFG["source"]')
rep('pm["phaseFileCount"]==69','pm["phaseFileCount"]==72')
rep('pm["baselineFiles"]','pm["candidateFiles"]',t.count('pm["baselineFiles"]'))
rep('len(pm["candidateFiles"])==69 and len(spec["expectedCases"])==10','len(pm["candidateFiles"])==72 and len(spec["expectedCases"])==40')
rep('len(package)==69 and sum(x["bytes"] for x in package)==150664','len(package)==72 and sum(x["bytes"] for x in package)==189552')
rep('22 exported witnesses, 14 staged controls','64 exported witnesses, 20 staged controls')
rep('718799',str(wire_bytes),t.count('718799'))
rep('len(bootstrap_files)==14','len(bootstrap_files)==20')
rep('==2276','=='+str(control_files),t.count('==2276'))
rep('==116258573','==493445')
rep('len(captured)==39','len(captured)==87')
rep('len(witness_expected)==22','len(witness_expected)==64')
rep('"actualNativeExit":65','"actualNativeExit":0')
rep('"actualTests":10,"actualCases":cases,"nativeAcceptance":False','"actualTests":40,"actualCases":cases,"nativeAcceptance":True')
rep('"retainedRawBytes":14475093','"retainedRawBytes":14702891')
rep('"completeControlRegularFiles":2276','"completeControlRegularFiles":'+str(control_files))
rep('"totalCapturedFilesIncludingBootstrap":40','"totalCapturedFilesIncludingBootstrap":88')
rep('"suppressedXCResultWireBytes":116258573','"suppressedXCResultWireBytes":493445')
reader=t;readerops=ops
assert funcs(reader)==funcs(old),'All eight original reader helpers must remain exact'
ast.parse(reader);back=reader
for op in reversed(readerops):
 assert sha(back.encode())==op['afterSHA256']
 for position in reversed(op['newPositions']):
  assert back[position:position+len(op['new'])]==op['new'];back=back[:position]+op['old']+back[position+len(op['new']):]
 assert sha(back.encode())==op['beforeSHA256']
assert back==old
oldlaunch=rd(Q/'launch-current-originals-r3.py','37a640d2fe5cb1cb68e997f9a41684df0be5016c401442addc8c9b13275ffae3').decode();t=oldlaunch;ops=[]
rep(str(Q),str(C),t.count(str(Q)))
rep('read-current-originals-r3.py','read-current-originals-r1.py')
rep('a72791d1474d85f1edce70a3420645b6711e06ec4500e526a0fb06ac6473a1d4',sha(reader.encode()))
rep('fe901fb67e5fe2c89825434bec8ce62fdb38f30410ae3c6b21f81db7fc2e57d2','UNBOUND_SEPARATE_ROOT_CORE40_R5_CUSTODY_READ_GRANT')
rep('root-one-original-atomic-r4-custody-read-r3.json','root-one-original-core40-r5-custody-read-r1.json')
for a,b in [
 ('<exact-atomic-ended-r4-native-custody-read>','<exact-core40-ended-r5-native-custody-read>'),
 ('pinkha.atomic-storage','pinkha.anytypecore-cohort40'),
 ('complete-baseline-independent-closure','complete-candidate-independent-closure'),
 ('all11888MembersIndependentlyReadAndMatched','all10091MembersIndependentlyReadAndMatched'),
 ('all11888ManifestNodesCurrentlyExact','all10091ManifestNodesCurrentlyExact'),
 ('original69Files','original72Files'),('declared10Inputs','declared16Inputs'),
 ('captured22Witnesses','captured64Witnesses'),('all237OriginalBodiesReverified','all285OriginalBodiesReverified'),
 ('bootstrapOriginalIdentityAndPayload14Matched','bootstrapOriginalIdentityAndPayload20Matched'),
 ('682918412cb143080a1e8b74f712b4aa20ecd977f505d81eea61c541bd19219f',r['completeCustody']['sha256']),
 ('538324203','423655280'),('929708641','816420091'),('==11888','==10091'),
 ('==150664','==189552'),('==507411','==727866'),('==14475093','==14702891')]:
 assert t.count(a)>0,a
 rep(a,b,t.count(a))
rep('len(v["original72Files"])==69','len(v["original72Files"])==72')
rep('len(v["declared16Inputs"])==10','len(v["declared16Inputs"])==16')
rep('len(v["originalBindings"])==237','len(v["originalBindings"])==285')
rep('v["actualNativeExit"]==65 and v["actualTests"]==10','v["actualNativeExit"]==0 and v["actualTests"]==40')
rep('{"failedTests":7,"passedTests":3,"skippedTests":0,"totalTestCount":10}','{"failedTests":0,"passedTests":40,"skippedTests":0,"totalTestCount":40}')
rep('ad9c659274ce6c7a84ca5ce830ac4257ecee80a279c5fe79af3159e84b879deb','c47bff315fccd5c7f63fdda83c66c1f25ef6b5e7c372c70bdd7215653b6fd971')
rep('dcb5efdd101bfb66de6ef655edb21a7f859bf5fe6807ee556f32c2dbb62c6caa','25d4f77283c790e73516f4657596ab3b3b125cf643fb3502cc598d8eadc27a26')
rep('len(v["rawFiles"])==39','len(v["rawFiles"])==87')
rep('718799',str(wire_bytes),t.count('718799'))
rep('len(v["captured64Witnesses"])==22','len(v["captured64Witnesses"])==64')
rep('==2276','=='+str(control_files),t.count('==2276'))
rep('==23032','==47239')
rep('/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/bootstrap-receipt.json',str(OLD/'bootstrap-receipt.json'))
rep('2af89afe4452788bdb3f3434c3dc05f156d7eb91fa7e454488d1a532cbae3417',sha(bootstrap))
rep('v["totalCapturedFilesIncludingBootstrap"]==40','v["totalCapturedFilesIncludingBootstrap"]==88')
rep('==116258573','==493445')
rep('33161216','34275328')
rep('v["nativeAcceptance"] is False','v["nativeAcceptance"] is True')
rep('d9fe2ec4142b139cac6574717dc3a7c0522d5ee828f1db8e948321bc4ed6357c',r['controllerSHA256'])
rep('ae65e483a970ca5fb9d0b5e4b125f4669bf591689399b4c55b4b5ca4853a62fa',r['specSHA256'])
rep('originalSourceCount=69,originalBindingsCount=237','originalSourceCount=72,originalBindingsCount=285')
rep('totalCapturedFilesIncludingBootstrap=40','totalCapturedFilesIncludingBootstrap=88')
launcher=t
assert funcs(launcher)==funcs(oldlaunch),'All three original launcher helpers must remain exact'
ast.parse(launcher);back=launcher
for op in reversed(ops):
 assert sha(back.encode())==op['afterSHA256']
 for position in reversed(op['newPositions']):
  assert back[position:position+len(op['new'])]==op['new'];back=back[:position]+op['old']+back[position+len(op['new']):]
 assert sha(back.encode())==op['beforeSHA256']
assert back==oldlaunch
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(reader.encode()).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-core40-ended-r5-native-custody-read>','exec'))")
remote_arg=shlex.join(['/usr/bin/python3','-c',remote])
facts={'readerBytes':len(reader.encode()),'readerSHA256':sha(reader.encode()),'launcherBytes':len(launcher.encode()),'launcherSHA256':sha(launcher.encode()),'readerOperations':len(readerops),'launcherOperations':len(ops),'readerHelpers':len(funcs(reader)),'launcherHelpers':len(funcs(launcher)),'remoteArgumentBytes':len(remote_arg.encode()),'originalRemoteArgumentBoundBytes':96*1024,'wireBytes':wire_bytes,'wireCount':len(wire),'witnessCount':len(witness),'witnessBytes':47239,'controlFiles':control_files,'archiveNodes':10091,'archiveBytes':423655280,'archiveRegularBytes':816420091,'priorRawBodies':198,'priorRawBytes':14702891,'originalSourceFiles':72,'sourceBytes':189552,'originalInputs':16,'originalInputBytes':727866,'xcresultFiles':168,'xcresultBytes':493445,'protectedCount':len(protected),'originalNativePass40Retained':True,'originalSupervisorExit1Retained':True,'currentSourceOnlyMiB':[64,256],'actualMacActions':0,'actualNativeActions':0}
if '--assess' in sys.argv:
 print(json.dumps(facts));raise SystemExit(0)
assert len(remote_arg.encode())==108817, facts
facts.update(originalTransportArgumentEnvelopeFits=False,requestedArgumentBoundBytes=112*1024,dispatchBlockedByOriginalArgumentBound=True)
assert wire_bytes<12*1024**2 and max(x['bytes'] for x in bound.values())<8*1024**2
for x in protected:assert row(x['path'])==x,x['path']
C.mkdir(mode=0o700)
sources=[wr(C/'read-current-originals-r1.py',reader.encode()),wr(C/'launch-current-originals-r1.template.py',launcher.encode())]
proof={'schema':'pinkha.core40.original-r5-candidate-custody-source-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':agent,'run':run,'sourceOnly':True,'originals':[row(Q/'read-current-originals-r3.py'),row(Q/'launch-current-originals-r3.py')],'outputs':sources,'forwardReverseExact':True,'readerOperations':readerops,'launcherOperations':ops,'readerFunctionHashes':{k:sha(v.encode()) for k,v in funcs(reader).items()},'launcherFunctionHashes':{k:sha(v.encode()) for k,v in funcs(launcher).items()},'protected':protected,'actualBindings':cfg,'bindingSourceRawReadback':row(rawproof),'wholeOriginalNativePrintExpression':ast.get_source_segment(files['run_original_anytypecore_cohort.py'].decode(),terminal),'facts':facts,'rawBoundBytes':12*1024**2,'perFileBoundBytes':8*1024**2,'outputBoundBytes':32*1024**2,'remoteSourceArgumentBoundBytes':96*1024,'deadlinesSeconds':[450,480,510,540],'memoryBoundBytes':232*1024**2,'gcpBudgetsBytes':[64*1024**2,256*1024**2],'archiveRead':{'streamAllMembers':True,'extract':False,'copyToGCP':False,'expected':r['completeCustody']},'knownOriginalAndPriorReaderIdentities':91,'locks':3,'metadataBoundary':'Original producer POSIX/PAX metadata comparison unchanged, including only the original archived raw-evidence root historical mtime exception. Original native_xattrs helper is byte-exact but is not invoked by this reader; no independent xattr or restoration qualification is claimed.','actualRootReadGrant':'UNBOUND','requestedArgumentEnvelopeBinding':{'actualBytes':108817,'originalBoundBytes':96*1024,'proposedBoundBytes':112*1024,'sourceOnlyNoRuntimeRelaxationApplied':True,'dispatchBlocked':True},'nativeAcceptanceBoundary':'Actual producer nativeAcceptance=true/40PASS retained; original supervisor/outer exit1 and32.6875MiB versus24MiB remain. This read alone does not qualify witness contents, approve cache reuse, comparative baseline, product release or new Native.','currentEndedForecastDisposition':row(disposition),'currentRoleFloor':row(floor),'sourceAuthority':'Root continuation message: Continue original Core custody source/TaskStream source; source64/256 only, no new Native or Mac invocation.'}
inverse=wr(C/'whole-source-inverse-r1.json',js(proof))
proposal={k:proof[k] for k in ('schema','atUTC','agent','run','sourceOnly','outputs','facts','rawBoundBytes','perFileBoundBytes','outputBoundBytes','remoteSourceArgumentBoundBytes','deadlinesSeconds','memoryBoundBytes','gcpBudgetsBytes','archiveRead','knownOriginalAndPriorReaderIdentities','locks','metadataBoundary','actualRootReadGrant','requestedArgumentEnvelopeBinding','nativeAcceptanceBoundary','currentEndedForecastDisposition','currentRoleFloor','sourceAuthority')}
proposal['inverse']=inverse
pr=wr(C/'source-proposal-r1.json',js(proposal))
author=wr(C/'create-original-core40-r5-custody-source-r1.py',Path(__file__).read_bytes())
print(json.dumps({'sources':sources,'inverse':inverse,'proposal':pr,'author':author,'facts':facts}))
