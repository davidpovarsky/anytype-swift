import ast,collections,datetime,hashlib,json,pathlib,re,resource,sys,time,textwrap
resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
E=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/research-root-core112-original-source-peer-r1")
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/root-research-study-original-core112-preparation-r1")
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def meta(path,raw):return {'path':str(path),'bytes':len(raw),'sha256':sha(raw),'gitBlob':blob(raw)}
seen={}
def read(path):
 p=pathlib.Path(path);raw=p.read_bytes()
 if str(p) in seen:assert seen[str(p)]==raw,('source changed during independent read',str(p))
 else:seen[str(p)]=raw
 return raw
def bound(row):
 raw=read(row['path'])
 assert len(raw)==row['bytes'] and sha(raw)==row['sha256'],row['path']
 if 'gitBlob' in row:assert blob(raw)==row['gitBlob'],row['path']
 return raw
def functions(text):
 lines=text.splitlines(keepends=True);out={}
 for n in ast.walk(ast.parse(textwrap.dedent(text))):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   assert n.name not in out,('duplicate function name requires qualified analysis',n.name)
   out[n.name]=''.join(lines[n.lineno-1:n.end_lineno])
 return out
packet=json.loads(read(E/'private-complete-fixed-source-inputs-r1.json'))
entry=packet['entry']
inv=json.loads(bound(entry['fullInverse']))
tinv=json.loads(bound(entry['sourceTerminal']['wholeInverse']))
fixed=[]
for item in packet['controlBodies']+packet['contractBodies']:
 expected=item['expected'];raw=item['body'].encode()
 assert item['encoding']=='utf-8'
 assert len(raw)==expected['bytes'] and sha(raw)==expected['sha256'],item['path']
 assert blob(raw)==expected['gitBlob']==item['gitBlob'],item['path']
 assert read(item['gcpPath'])==raw,item['path']
 fixed.append({'ref':item['ref'],'path':item['path'],'bytes':len(raw),'sha256':sha(raw),'gitBlob':blob(raw),'fullBodyEqual':True})
chains=[]
for ix,c in enumerate(inv['chains']+tinv['chains']):
 old=bound(c['original']).decode();new=bound(c['candidate']).decode();text=old;stepProof=[]
 for op in c['operations']:
  assert sha(text.encode())==op['beforeSHA256'],(ix,op['label'],'before')
  assert len(op['edits'])==op['count']
  priorEnd=-1;delta=0
  for edit in op['edits']:
   start=edit['beforeOffset'];assert start>=priorEnd
   assert text[start:start+len(edit['old'])]==edit['old'],(ix,op['label'],'old slice')
   assert edit['afterOffset']==start+delta
   priorEnd=start+len(edit['old']);delta+=len(edit['new'])-len(edit['old'])
  for edit in reversed(op['edits']):
   start=edit['beforeOffset'];text=text[:start]+edit['new']+text[start+len(edit['old']):]
  assert sha(text.encode())==op['afterSHA256'],(ix,op['label'],'after')
  stepProof.append({'label':op['label'],'edits':len(op['edits']),'beforeSHA256':op['beforeSHA256'],'afterSHA256':op['afterSHA256']})
 assert text==new,(ix,'complete forward')
 text=new
 for op in reversed(c['operations']):
  assert sha(text.encode())==op['afterSHA256']
  for edit in reversed(op['edits']):
   start=edit['afterOffset'];assert text[start:start+len(edit['new'])]==edit['new']
   text=text[:start]+edit['old']+text[start+len(edit['new']):]
  assert sha(text.encode())==op['beforeSHA256']
 assert text==old,(ix,'complete inverse')
 of,nf=functions(old),functions(new);assert set(of)==set(nf)
 changed=[k for k in of if of[k]!=nf[k]]
 if ix==3:
  assert len(of)==35 and set(changed)=={'exception_hook','launch_owned','cold_materialize_original_package','cold_allocated_snapshot'}
 else:assert not changed,(ix,changed)
 chains.append({'original':c['original'],'candidate':c['candidate'],'operations':stepProof,'fullForwardAndReverseEqual':True,'functions':[{'name':k,'originalSHA256':sha(of[k].encode()),'candidateSHA256':sha(nf[k].encode()),'byteExact':of[k]==nf[k]} for k in of],'changedFunctions':changed})
for x in inv['allOriginalInputs']+inv['allDerivedFiles']:bound(x)
spec=json.loads(bound(entry['nativeSpec']))
historic=bound(inv['historicalOriginalSpecByteSource'])
assert spec['historicalOriginalSpecification']==json.loads(historic)
native=bound(entry['nativeController']).decode()
parser=bound(entry['originalStrictParser']).decode()
assert native.count(parser)==1
stage=bound(entry['sourceStage']).decode()
stageBody=bound(entry['stageBody']).decode()
assert stage.count(stageBody)==1
nodes=ast.parse(stage)
cfgNode=next(n for n in nodes.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CFG' for t in n.targets))
assert isinstance(cfgNode.value,ast.Call) and isinstance(cfgNode.value.func,ast.Attribute) and cfgNode.value.func.attr=='loads'
cfg=json.loads(ast.literal_eval(cfgNode.value.args[0]))
package=json.loads(bound(entry['packageMap']))
scope=json.loads(bound(entry['scope']))
methods=json.loads(bound(entry['methodMap']))
assert cfg['source']==scope['source']==package['source']==methods['source']==entry['source']
assert cfg['trackedInputs']==package['trackedInputs'] and cfg['expected']==scope['expected'] and cfg['contracts']==scope['contracts'] and cfg['apps']==scope['apps']
tracked={r['path']:r for r in package['trackedInputs']}
assert len(tracked)==len(package['trackedInputs'])==313
assert sum(r['bytes'] for r in tracked.values())==3917396
tree=packet['packageTree'];assert tree['sha']==package['packageTree'] and tree['truncated'] is False
treeRows={'Modules/PinkhaKit/'+r['path']:{'path':'Modules/PinkhaKit/'+r['path'],'bytes':r['size'],'mode':r['mode'],'oid':r['sha']} for r in tree['tree'] if r['type']=='blob'}
assert len(treeRows)==306 and treeRows=={k:v for k,v in tracked.items() if k.startswith('Modules/PinkhaKit/')}
assert set(tracked)-set(treeRows)==set(scope['apps']) and len(scope['apps'])==7
for item in packet['contractBodies']:
 row=tracked[item['path']];assert row['oid']==item['gitBlob'] and row['bytes']==len(item['body'].encode())
assert len(scope['contracts'])==26 and scope['expected']=={k:{a:v[a] for a in ['bytes','sha256','gitBlob']} for k,v in scope['contracts'].items()}
allMethods=[];fixtureProof=[]
for cls,rel,count in methods['fixtureFiles']:
 full='Modules/PinkhaKit/'+rel;raw=read(D/'git-inputs-r1/original-blobs'/tracked[full]['oid']);text=raw.decode()
 assert re.search(r'\b(?:final\s+)?class\s+'+re.escape(cls)+r'\s*:\s*XCTestCase\b',text)
 names=re.findall(r'\bfunc\s+(test\w+)\s*\(',text)
 assert len(names)==len(set(names))==count,(cls,len(names),count)
 assert text.count('XCTAssert')>count,(cls,'actual assertions')
 allMethods += [cls+'.'+name for name in names]
 fixtureProof.append({'class':cls,'path':full,'bytes':len(raw),'sha256':sha(raw),'gitBlob':blob(raw),'methodCount':len(names),'methods':names})
assert len(fixtureProof)==12 and len(allMethods)==len(set(allMethods))==112
assert sorted(allMethods)==methods['expectedMethods']==spec['expectedMethods']
testFilesNode=next(n for n in ast.parse(native).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='testFiles' for t in n.targets))
assert [list(x) for x in ast.literal_eval(testFilesNode.value)]==methods['fixtureFiles']
assert spec['packageFiles']==306 and spec['sourceCount']==313 and spec['sourceBytes']==3917396 and spec['supplementalContracts']==26
assert spec['executionAllowed'] is False and spec['nativeGrant']==spec['sourceStageGrant']=='UNBOUND'
assert spec['currentRootSourceMiB']==[256,256] and spec['sourceStageWithinRootMiB']==[64,256] and spec['rootContinuingSourceRemainderMiB']==[192,0]
assert spec['nativeFutureCurrentlyAllocatedMiB']==[0,0] and spec['proposedNativeMiB']==[2560,2048]
assert [a+b for a,b in zip(spec['sourceStageWithinRootMiB'],spec['rootContinuingSourceRemainderMiB'])]==spec['currentRootSourceMiB']
assert cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2
assert 'UNBOUND' in cfg['allocationSHA'] and cfg['gitOnlyMapSHA256']==entry['packageMap']['sha256']
constants={}
for n in ast.parse(native).body:
 if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
  try:constants[n.targets[0].id]=ast.literal_eval(n.value)
  except (ValueError,TypeError):pass
assert constants['COLD_PHASE_SECONDS']==1200 and constants['COLD_RESOLVE_SECONDS']==180 and constants['COLD_TEST_SECONDS']==600
assert 'UNBOUND' in constants['COLD_GRANT_SHA256']
assert constants['SOURCE_STAGE_BINDINGS']==spec['actualSourceStage']
assert 'COLD_DISK=2560*1024**2' in native and 'COLD_BUILD_DISK_STOP=2048*1024**2' in native and 'COLD_MEMORY=2048*1024**2' in native
assert 'assert len(expectedNames)==len(set(expectedNames))==112' in native
assert 'Executed 112 tests, with 0 failures' in native
assert 'collections.Counter(passedNames)==collections.Counter(expectedNames)' in native
originalFunction=functions(native)['cold_materialize_original_package']
receiptAssignment=next(n for n in ast.walk(ast.parse(originalFunction)) if isinstance(n,ast.Assign) and isinstance(n.value,ast.Dict) and any(isinstance(k,ast.Constant) and k.value=='originalInputs' for k in n.value.keys))
observed={ast.literal_eval(k):ast.literal_eval(v) for k,v in zip(receiptAssignment.value.keys,receiptAssignment.value.values) if isinstance(k,ast.Constant) and k.value in ('originalInputs','AppGrammarOriginalInputs','contracts')}
findings=[]
if observed!={'originalInputs':306,'AppGrammarOriginalInputs':7,'contracts':26}:
 findings.append({'severity':'CORRECTION_REQUIRED_BEFORE_BINDING','function':'cold_materialize_original_package','line':1083,'field':'receipt.coldOriginalPackage','observed':observed,'expected':{'originalInputs':306,'AppGrammarOriginalInputs':7,'contracts':26},'reason':'Emitted current receipt cardinalities retain original Core18 values despite correct current source guards.'})
before=[meta(p,b) for p,b in sorted(seen.items())]
for p,b in list(seen.items()):assert pathlib.Path(p).read_bytes()==b,('input changed',p)
out={'schema':'pinkha.research.independent-original-core112-complete-source-mechanics/1','reviewer':'agent-30674a23edc04dc3b3771c6d255c64dd','run':'chat-b7578f4c020e43849da5337f9fd906ab','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'fixedControlRef':'88e3a60b41ebca9a8339d7d1552433dd18be15a8','fullFixedGitBodies':fixed,'fullFixedGitCount':len(fixed),'fullFixedGitBytes':sum(x['bytes'] for x in fixed),'chains':chains,'allEightWholeChainsForwardAndReverse':True,'exactDb0ParserIntegrated':True,'historicalSpecificationObjectExact':True,'stageBodyIncludedExactlyOnce':True,'completePackageTree':{'sha':tree['sha'],'rows':len(tree['tree']),'blobs':306,'nonTruncated':True,'allBlobNamesModesSizesAndIDsEqual':True},'trackedInputs':313,'sourceBytes':3917396,'appGrammarFiles':scope['apps'],'contracts':26,'fixtures':fixtureProof,'genuineMethods':112,'allExpectedMethodsExact':True,'rootStageResourceDecomposition':{'current':[256,256],'stage':[64,256],'remainder':[192,0]},'nativeFutureCurrentlyAllocated':[0,0],'proposedNative':[2560,2048],'findings':findings,'allStableFullInputs':before,'allInputsByteStableAfter':True,'producerSourceEdits':0,'MacInvocations':0,'SwiftInvocations':0,'NativeInvocations':0,'wholeAppAccepted':False}
target=E/'independent-complete-original-core112-source-mechanical-review-r1.json'
with target.open('xb') as f:f.write((json.dumps(out,indent=2,sort_keys=True)+'\n').encode())
print(json.dumps({'output':meta(target,target.read_bytes()),'fullFixedGitCount':len(fixed),'fullFixedGitBytes':sum(x['bytes'] for x in fixed),'chains':len(chains),'operations':[len(c['operations']) for c in chains],'functions':[len(c['functions']) for c in chains],'inputs':len(before),'findings':findings}))
