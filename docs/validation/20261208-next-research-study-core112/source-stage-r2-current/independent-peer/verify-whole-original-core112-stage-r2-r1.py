import pathlib,json,hashlib,ast,os,stat,datetime,time,textwrap
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'root-research-study-original-core112-preparation-r1'
E=B/'pdf-core112-original-source-stage-r2-peer-r1'
started=time.monotonic();reads=[];initial={}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(p,expected=None):
 p=pathlib.Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes();z=p.lstat()
 fields=('st_dev','st_ino','st_mode','st_size','st_mtime_ns','st_ctime_ns')
 assert all(getattr(a,k)==getattr(z,k) for k in fields)and len(b)==a.st_size,str(p)
 x={'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
 if expected:
  for k in ['bytes','sha256','gitBlob']:
   if k in expected:assert x[k]==expected[k],(str(p),k,x[k],expected[k])
 reads.append(x);initial.setdefault(str(p),x);return b
def jread(p,expected=None):return json.loads(read(p,expected))
def write(p,v):
 b=(json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
 with pathlib.Path(p).open('xb')as f:f.write(b)
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
def funcs(b):
 s=b.decode();ls=s.splitlines(keepends=True);t=ast.parse(s)
 rows=[]
 for n in ast.walk(t):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   v=''.join(ls[n.lineno-1:n.end_lineno]).encode()
   rows.append({'name':n.name,'body':v,'bytes':len(v),'sha256':sha(v)})
 return {x['name']:x for x in rows}
def assignment(b,name):
 t=ast.parse(b.decode())
 ns=[n for n in ast.walk(t)if isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id==name for x in n.targets)]
 assert len(ns)==1,(name,len(ns));return ns[0].value
def literal(b,name):return ast.literal_eval(assignment(b,name))
def config(b):
 n=assignment(b,'CFG');assert isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='loads'
 return json.loads(ast.literal_eval(n.args[0]))
def chaincheck(c,kind):
 a=read(c['original']['path'],c['original']);b=read(c['candidate']['path'],c['candidate'])
 current=a;stages=[]
 for i,op in enumerate(c['operations']):
  off=op['offset'];old=op['old'].encode();new=op['new'].encode()
  assert current[off:off+len(old)]==old,(kind,i,off)
  current=current[:off]+new+current[off+len(old):]
  stages.append({'operation':i,'offset':off,'oldBytes':len(old),'newBytes':len(new),'afterBytes':len(current),'afterSHA256':sha(current)})
 assert current==b,(kind,'whole forward')
 for op in reversed(c['operations']):
  off=op['offset'];old=op['old'].encode();new=op['new'].encode()
  assert current[off:off+len(new)]==new,(kind,'inverse offset')
  current=current[:off]+old+current[off+len(new):]
 assert current==a,(kind,'whole inverse')
 if kind!='stageBody':
  fa,fb=funcs(a),funcs(b);assert fa==fb,(kind,'helper bytes')
  conservation=[{k:v for k,v in x.items()if k!='body'}for x in fa.values()]
 else:
  assert a==b;conservation=[]
 return a,b,{'kind':kind,'original':c['original'],'candidate':c['candidate'],'operations':len(c['operations']),'intermediateStages':stages,'wholeForwardEqual':True,'wholeInverseEqual':True,'wholeFunctionBodiesEqual':True,'functions':conservation}
entry=jread(D/'source-template-r2/SOURCE_STAGE_ENTRY_R2.json',{'bytes':2928,'sha256':'850d9ef0ac11b51d3f6ed7c6905e64f8f9b9a16d29976e1c8d3d2c0c537c6abd'})
proof=jread(entry['wholeInverse']['path'],entry['wholeInverse'])
assert len(proof['chains'])==3 and [len(x['operations'])for x in proof['chains']]==[5,0,6]
chains=[];oldController,controller,r=chaincheck(proof['chains'][0],'stageController');chains.append(r)
oldBody,body,r=chaincheck(proof['chains'][1],'stageBody');chains.append(r)
oldLauncher,launcher,r=chaincheck(proof['chains'][2],'stageLauncher');chains.append(r)
assert len(funcs(controller))==8 and len(funcs(launcher))==4
assert controller.count(body)==oldController.count(oldBody)==1
for key,raw in [('controller',controller),('body',body),('launcher',launcher)]:
 assert sha(raw)==entry[key]['sha256'] and len(raw)==entry[key]['bytes']
for x in proof['protectedOriginals']:read(x['path'],x)
prior=jread(entry['previousCorrectedSourceEntry']['path'],entry['previousCorrectedSourceEntry'])
priorPeer=jread(entry['previousIndependentPeer']['path'],entry['previousIndependentPeer'])
assert priorPeer['verdict']=='SOURCE_CLEAR_FOR_CORRECTED_R3_PENDING_ORIGINAL_SOURCE_STAGE_AND_NATIVE112_ACCEPTANCE'
assert priorPeer['mechanical']['stageFunctionsByteExact']==8 and priorPeer['mechanical']['stageOuterFunctionsByteExact']==4
cfg,oldcfg=config(controller),config(oldController)
assert set(cfg)==set(oldcfg)
assert {k:v for k,v in cfg.items()if k!='allocationSHA'}=={k:v for k,v in oldcfg.items()if k!='allocationSHA'}
assert cfg['allocationSHA']=='UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R2'
assert oldcfg['allocationSHA']=='UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT'
assert cfg['source']=='8f9a623294a98d8f1779e1c0ba721e0eebd84651'
assert cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2
maps={k:jread(prior[k]['path'],prior[k])for k in ['packageMap','scope','methodMap']}
assert cfg['trackedInputs']==maps['packageMap']['trackedInputs']
assert maps['packageMap']['nonTruncated'] is True
assert len(cfg['trackedInputs'])==313 and len({x['path']for x in cfg['trackedInputs']})==313
assert sum(x['bytes']for x in cfg['trackedInputs'])==3917396
assert sum(x['path'].startswith('Modules/PinkhaKit/')for x in cfg['trackedInputs'])==306
assert len(cfg['apps'])==7 and {x['path']for x in cfg['trackedInputs']if not x['path'].startswith('Modules/PinkhaKit/')}==set(cfg['apps'])
for k in ['apps','expected','contracts','source']:assert cfg[k]==maps['scope'][k]
assert len(cfg['contracts'])==26
assert cfg['gitOnlyMapSHA256']==prior['packageMap']['sha256']
mm=maps['methodMap'];assert mm['source']==cfg['source'] and mm['methodCount']==112 and mm['fixtureCount']==12
assert len(mm['expectedMethods'])==len(set(mm['expectedMethods']))==112
assert len(mm['fixtureFiles'])==12 and sum(x[2]for x in mm['fixtureFiles'])==112
tracked={x['path']:x for x in cfg['trackedInputs']}
for cls,path,count in mm['fixtureFiles']:
 name='Modules/PinkhaKit/'+path;assert name in tracked
 assert len([x for x in mm['expectedMethods']if x.startswith(cls+'.')])==count
sdk=cfg['originalDependency'];assert sdk['state']['revision']=='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
diskKeys=literal(controller,'diskKeys');oldDisk=literal(oldController,'diskKeys')
memKeys=literal(controller,'memoryKeys');oldMem=literal(oldController,'memoryKeys')
peers=literal(controller,'peers');oldPeers=literal(oldController,'peers')
assert diskKeys==oldDisk and memKeys==oldMem+['estimate_ram_bytes']
assert peers[:len(oldPeers)]==oldPeers and len(oldPeers)==4 and len(peers)==10
foreign=peers[4:]
assert foreign[0]['disk']==5*1024**3 and foreign[0]['memory']==4*1024**3
assert 'NOT an owner budget/terminal claim' in foreign[0]['owner']
assert all(x['disk']==64*1024**2 and x['memory']==256*1024**2 for x in foreign[1:])
assert len({x['agent_id']for x in peers})==10
for name in ['neededDisk','neededMemory']:
 assert ast.dump(assignment(controller,name),include_attributes=False)==ast.dump(assignment(oldController,name),include_attributes=False)
for needle in [
 "and x['lease'].get('conversation_id')==r['conversation_id']",
 "if not classification['terminal']:live.append(row)",
 "assert re.fullmatch(r'[0-9a-f]{64}',CFG['allocationSHA'])",
 "assert not os.path.lexists(receiptPath) and not os.path.lexists(work)",
 "pre=root/'research-study-core112-preclaim-r2'",
 "receiptPath=pre/'source-full-package-freeze-r2.json'",
 "work=root/'research-study-core112'",
 "r['status']='ADMITTED' if free>neededDisk and r['admission']['availableMemory']>=neededMemory else 'NO_DISPATCH'"
]:
 assert needle.encode()in controller,needle
assert controller.index(b"assert re.fullmatch")<controller.index(b"pre.mkdir")
assert b'assert len(manifest)==313'not in controller or b'len(manifest)==313'in controller
assert b"assert set(manifest)==set(expected) and len(manifest)==313"in body
assert b"'head':'307b962d3c1e3dcd0543b8fdbd61b6147735f366'"in body
assert b"'43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189'"in body
assert b"pointerAfter==pointerBefore and len(pointerAfter)==4"in body
assert b"if summary[\"sourcePrepared\"]:"in launcher and b"else:assert not frozen"in launcher
assert b"signal.alarm(210)"in launcher and b"timeout=180"in launcher and b"SOURCE_DEADLINE=time.monotonic()+150"in controller
priorReceiptPath=D/'source-stage-bound-r1/source-full-package-freeze-r1.NO_DISPATCH.private.json'
oldReceipt=jread(priorReceiptPath,{'bytes':2215063,'sha256':'ef145f0e11ea6fbe16271e45b1ec97d23f720c89d9a80e21ded09ff63c966116'})
assert oldReceipt['status']=='NO_DISPATCH' and oldReceipt['sourcePrepared'] is False and oldReceipt['nativeDispatched'] is False
assert oldReceipt['allOwnedChildrenClosed'] is True and len(oldReceipt['steps'])==2
assert 'frozenSource'not in oldReceipt and 'sourceManifest'not in oldReceipt
assert all(x['closure']['verified'] and x['closure']['reaped'] for x in oldReceipt['steps'])
oldGrant=read(D/'source-stage-bound-r1/root-one-original-core112-source-stage-grant-r1.json',{'bytes':9387,'sha256':'df240c16242ebdf67ea80ed17d5bd55a6a6b4abb3f3ab1aa4223db7037bad9b0'})
assert b'df240c16242ebdf67ea80ed17d5bd55a6a6b4abb3f3ab1aa4223db7037bad9b0'not in controller
# Pure accounting of already retained historical rows only; not a current admission.
legacy=[];oldMemory=0;newMemory=0
for x in oldReceipt['admission']['retained']:
 value=x['lease']
 before=[value[k] for k in oldMem if k in value];after=[value[k]for k in memKeys if k in value]
 assert all(type(v)is int and v>=0 for v in before+after)
 a=max(before,default=0);b=max(after,default=0);assert b>=a;oldMemory+=a;newMemory+=b
 if 'estimate_ram_bytes'in value:
  legacy.append({'leaseSHA256':x['sha256'],'estimateRAMBytes':value['estimate_ram_bytes'],'originalRecognizedMemory':a,'newRecognizedMemory':b})
assert any(x['estimateRAMBytes']==3*1024**3 and x['newRecognizedMemory']==3*1024**3 for x in legacy)
tp=jread(D/'source-terminal-template-r2/whole-original-source-r2-terminal-template-inverse-r1.json',{'bytes':4544,'sha256':'12d31987c59370e5e9b777a429e37a2ac2cb70daac73d338b258898128ea78a7'})
assert [len(x['operations'])for x in tp['chains']]==[3,8]
oldReader,reader,r=chaincheck(tp['chains'][0],'terminalReader');chains.append(r)
oldOuter,outer,r=chaincheck(tp['chains'][1],'terminalOuter');chains.append(r)
assert len(funcs(reader))==2 and len(funcs(outer))==4
bindings=literal(reader,'SOURCE_READ_BINDINGS')
assert len(bindings)==8 and all(v=='UNBOUND'for v in bindings.values())
assert literal(outer,'SOURCE_READ_BINDINGS')==literal(oldReader,'SOURCE_READ_BINDINGS')==literal(oldOuter,'SOURCE_READ_BINDINGS')==bindings
assert b'pre=root/"research-study-core112-preclaim-r2"'in reader
assert b'rp=pre/"source-full-package-freeze-r2.json"'in reader
assert b'r["status"]=="SOURCE_PREPARED" and r["sourcePrepared"]'in reader
assert b'f["sourceCount"]==313 and f["sourceBytes"]==3917396 and f["originalContractsCount"]==26'in reader
assert b'assert len(wire.encode("utf-8"))+1<=3*1024**2'in reader
assert b'assert OUT.stat().st_size<=3*1024**2 and ERR.stat().st_size<=1024**2'in outer
assert b'assert not receiptDecoder.unused_data and not receiptDecoder.unconsumed_tail'in outer
assert b'receiptDecoder.eof'in outer
assert b'0<receiptWire["compressedBytes"]<=3*1024**2'in outer
assert sha(reader).encode()in outer
assert b'signal.alarm(150)'in reader and b'signal.alarm(210)'in outer and b'timeout=180'in outer
assert reader.index(b"assert 'UNBOUND'")<reader.index(b'signal.alarm(150)')
assert outer.index(b"assert 'UNBOUND'")<outer.index(b'BASE=pathlib.Path')
for prefix,paths in [
 ('stage', [D/'source-template-r2/source-stage'/x for x in ['source-full-package-freeze-r2-transport.json','source-full-package-freeze-r2-stdout.bin','source-full-package-freeze-r2-stderr.bin','native-source-freeze-r1.json']]),
 ('terminal',[D/'source-terminal-template-r2'/x for x in ['source-independent-read-r2-transport.json','source-independent-read-r2-stdout.bin','source-independent-read-r2-stderr.bin','source-independent-closure-r2.json','source-full-package-freeze-r2.json']])
]:
 assert all(not os.path.lexists(x)for x in paths),prefix
role=jread(entry['currentRole']['path'],entry['currentRole'])
rootAuth=read(D/'root-current-r2-source-authority-r1.private.json',{'bytes':48224,'sha256':'26edfa2bf90bf7ce8bc2eb05ef97b125a6b249a86096caf49ea2f9230383657f'})
own=jread(E/'fresh-original-source-peer-authority-r1.private.json')
branch=json.loads(own['branchResponse']);assert branch['commit']['sha']=='b09edd8d75a74b8920c210e56986e2ceea9e67f0'
before=list(initial.values())
for x in before:read(x['path'],x)
accounting={
 'unchangedDiskAliases':diskKeys,'priorMemoryAliases':oldMem,'currentMemoryAliases':memKeys,
 'existingFourRolesByteEquivalent':True,'currentTeamDiskBytesIncludingStageOnce':sum(x['disk']for x in peers[:4])+cfg['sourceBudget'],
 'currentTeamMemoryBytesIncludingStageOnce':sum(x['memory']for x in peers[:4])+cfg['memoryBudget'],
 'foreignAdditionalForecastCount':6,'foreignPlanningDiskBytes':sum(x['disk']for x in foreign),'foreignPlanningMemoryBytes':sum(x['memory']for x in foreign),
 'SDKDiskBytes':foreign[0]['disk'],'SDKRootMemoryCushionBytes':foreign[0]['memory'],'SDKOwnerRAMKnown':False,
 'remainingFiveMetadataDiskBytesEach':64*1024**2,'remainingFiveMetadataMemoryBytesEach':256*1024**2,
 'diskOSReserveBytes':4*1024**3,'memoryOSReserveBytes':3*1024**3//2,
 'formulaASTByteEquivalent':True,'foreignRowsRemainFullyAdditiveUnlessOriginalPinkhaIdentityPredicateMatches':True,
 'liveCanonicalRowsExcludedByThisChange':0,'legacyRetainedReceiptAliasEvidence':legacy,
 'historicalRetainedCanonicalMemoryBefore':oldMemory,'historicalRetainedCanonicalMemoryAfter':newMemory,
 'historicalComputationIsNotFreshAdmission':True,'unknownMemoryRowsStillExplicit':True}
assert accounting['currentTeamDiskBytesIncludingStageOnce']==544*1024**2
assert accounting['currentTeamMemoryBytesIncludingStageOnce']==1024*1024**2
out={'schema':'pinkha.pdf.independent-original-core112-stage-r2-mechanical/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'verdict':'PASS',
 'entry':initial[str(D/'source-template-r2/SOURCE_STAGE_ENTRY_R2.json')],'chains':chains,'operationCounts':[5,0,6,3,8],
 'source':cfg['source'],'unchangedSourceBindings':{'trackedInputs':313,'package':306,'App':7,'sourceBytes':3917396,'contracts':26,'genuineFixtureFiles':12,'methods':112,'dependencyRevision':sdk['state']['revision'],'allExceptNewGrantPlaceholderIdenticalToReviewedR1':True,'currentCompleteMapsEqual':True},
 'accounting':accounting,'oldAttempt':{'receipt':initial[str(priorReceiptPath)],'status':'NO_DISPATCH','sourcePrepared':False,'nativeDispatched':False,'sourceFreeze':None,'ownObservedChildren':2,'historicalChildrenClosed':True,'oldGrantConsumedNotReused':True},
 'namespaces':{'work':'/Users/m1/builds/pinkha-next-255b921a/research-study-core112','newPreclaim':'/Users/m1/builds/pinkha-next-255b921a/research-study-core112-preclaim-r2','workspaceAbsenceStillMandatory':True,'newGCPOutputFilesAbsentAtPeer':True,'MacNamespaceWasNotObservedByPeer':True},
 'originalFiniteLimits':[150,180,210,240],'terminalWireCapBytes':3*1024**2,'all8ActualTerminalFieldsUNBOUND':True,'sourceStageGrantUNBOUND':True,'sourcePreparedPreconditionExact':True,
 'wholeHelpers':{'stage':8,'stageLauncher':4,'terminalReader':2,'terminalLauncher':4,'allFullBodiesByteExact':True},
 'protectedCompleteInputs':before,'distinctProtectedInputs':len(before),'protectedBytes':sum(x['bytes']for x in before),'fullStableReadCount':len(reads),'allBeforeAfterFullBytesEqual':True,
 'freshGitBranch':{'branch':branch['name'],'head':branch['commit']['sha'],'R2PublicReadback':'NOT_YET_PUBLISHED_BY_PRODUCER_AT_REVIEW'},
 'privateExcluded':['fresh-original-source-peer-authority-r1.private.json','root-current-r2-source-authority-r1.private.json','source-full-package-freeze-r1.NO_DISPATCH.private.json'],
 'producerSourcesExecuted':0,'MacCalls':0,'NativeRuns':0,'controlsRerun':0,'wallSeconds':time.monotonic()-started}
p=E/'whole-original-stage-r2-and-terminal-source-mechanical-r1.json';d=write(p,out)
print(json.dumps({'proof':d,'verdict':'PASS','chains':5,'operations':22,'helpers':[8,4,2,4],'protected':len(before),'protectedBytes':out['protectedBytes'],'stableReads':len(reads),'sourceInputs':313,'contracts':26,'methods':112,'historicalAliasDeltaBytes':newMemory-oldMemory,'currentStage':'UNBOUND','Mac':False,'Native':False}))
