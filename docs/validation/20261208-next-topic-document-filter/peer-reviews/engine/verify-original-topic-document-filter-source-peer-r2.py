import pathlib,json,hashlib,datetime,re,sys
c=json.loads(''.join(sys.argv[1:]));B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a');E=B/'engine-topic-document-filter-source-peer-r1'
assert E.is_dir()
assert sorted(p.name for p in E.iterdir())==['independent-complete-public-response-packet-r1.json','private-fresh-original-owner-intake-r1.json']
def facts(b,path=None):
 if isinstance(b,str):b=b.encode()
 x={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
 if path:x['path']=str(path)
 return x
def put(p,j):
 b=j if isinstance(j,bytes) else j.encode() if isinstance(j,str) else (json.dumps(j,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
 if p.exists():assert p.read_bytes()==b
 else:
  with p.open('xb') as f:f.write(b)
 return facts(b,p)
put(E/'reviewer-length-assumption-diagnostic-r1.json',{'actualFailure':c['diagnostic'],'cause':'Reviewer assumed the unchanged LoadState suffix exceeded5000characters. The fully compared suffix is exactly4429characters and unchanged. Only this reviewer length condition is corrected; no product source or Native changed.'})
put(E/'verify-original-topic-document-filter-source-peer-r1.failed.py',c['failedChecker'])
intake=put(E/'private-fresh-original-owner-intake-r1.json',{'task':c['task'],'freshHBAndSources':c['fresh'],'freshGit':c['freshGit'],'reviewer':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','Native':False})
packet=put(E/'independent-complete-public-response-packet-r1.json',c['packet'])
rows=[]
for item in c['items']:
 r=c['packet'][item['key']];b=r['content'].encode();h=facts(b);assert h['gitBlob']==r['sha'];rows.append({'key':item['key'],'repositoryPath':item['path'],'fixedRef':item['ref'],**h})
pr=c['producerReadback']['body']
for row in pr['files']:
 r=c['packet'][row['repositoryPath']];h=facts(r['content']);assert all(h[k]==row[k] for k in ('bytes','sha256','gitBlob'))
 assert pathlib.Path(row['localPath']).read_bytes()==r['content'].encode()
inverse=json.loads(c['packet']['docs/validation/20261208-next-topic-document-filter/product-whole-inverse-r1.json']['content'])
chains=[]
for index,f in enumerate(inverse['files']):
 oldKey='originalCore' if index==0 else 'originalView'
 old=c['packet'][oldKey]['content'];new=c['packet'][f['repositoryPath']]['content']
 for name,s in [('original',old),('candidate',new)]:
  h=facts(s);assert all(h[k]==f[name][k] for k in ('bytes','sha256','gitBlob'))
  assert pathlib.Path(f[name]['path']).read_bytes()==s.encode()
 s=old;steps=[]
 for op in f['operations']:
  assert facts(s)['sha256']==op['parentSHA256'];assert s.count(op['before'])==1
  start=s.index(op['before']);s=s[:start]+op['after']+s[start+len(op['before']):]
  assert facts(s)['sha256']==op['childSHA256'];steps.append({'parentSHA256':op['parentSHA256'],'childSHA256':op['childSHA256'],'before':op['before'],'after':op['after'],'startCharacter':start})
 assert s==new
 for op in reversed(steps):
  assert s[op['startCharacter']:op['startCharacter']+len(op['after'])]==op['after']
  s=s[:op['startCharacter']]+op['before']+s[op['startCharacter']+len(op['after']):]
 assert s==old
 chains.append({'repositoryPath':f['repositoryPath'],'original':facts(old),'candidate':facts(new),'fullForwardAndReverse':True,'steps':steps})
corePath=inverse['files'][0]['repositoryPath'];newCore=c['packet'][corePath]['content'];oldCore=c['packet']['originalCore']['content']
marker='public struct PinkhaResearchTopicDocumentsLoadState {'
oldLoad=oldCore[oldCore.index(marker):];newLoad=newCore[newCore.index(marker):]
assert oldCore.count(marker)==newCore.count(marker)==1
assert len(oldLoad)>len(marker) and oldLoad==newLoad
appPath=inverse['files'][1]['repositoryPath'];oldApp=c['packet']['originalView']['content'];newApp=c['packet'][appPath]['content']
def section(s,name):
 starts=list(re.finditer(r'^    private func (\w+)\(',s,re.M))
 pos=next(i for i,x in enumerate(starts) if x.group(1)==name)
 end=starts[pos+1].start() if pos+1<len(starts) else len(s)
 value=s[starts[pos].start():end];assert len(value)>50
 return value
appFunctions=[]
for name in ('beginRead','retry','readQueuedSources','open'):
 before=section(oldApp,name);after=section(newApp,name);assert before==after
 appFunctions.append({'name':name,**facts(before),'wholeExact':True,'extraction':'declaration line through next private-function declaration'})
oldTestPath='Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicDocumentsTests.swift'
oldTest=c['packet']['originalOldTests']['content'];assert oldTest==c['packet'][oldTestPath]['content']
fixturePath=inverse['newFixture']['repositoryPath'];fixture=c['packet'][fixturePath]['content'];fh=facts(fixture);assert all(fh[k]==inverse['newFixture'][k] for k in ('bytes','sha256','gitBlob'))
oldMethods=re.findall(r'^    func (test\w+)\(',oldTest,re.M);newMethods=re.findall(r'^    func (test\w+)\(',fixture,re.M);assert len(oldMethods)==len(newMethods)==10
assert not any(x in fixture for x in ('XCTSkip','Task.sleep','Thread.sleep'))
assert pr['Core20']=='NOT_RUN' and pr['App']=='NOT_RUN'
expectedIndices=[i for i in range(1984,2112) if i%7==3]
assert len(expectedIndices)==19 and sum(len(range(i*64,i*64+128)) for i in range(64))==8192
full=put(E/'independent-whole-source-mechanical-review-r1.json',{'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Core/new10 semantic peer; whole public bodies, old10 conservation and App inverse mechanics','ownerTask':'1221282218947635','intake':intake,'publicPacket':packet,'actualGitBodies':rows,'fullGitBodyCount':len(rows),'fullGitBytes':sum(r['bytes'] for r in rows),'allProducerEightBodiesLocalMatch':True,'indexedWholeChains':chains,'originalLoadState':{**facts(oldLoad),'wholeExact':True},'originalAppReadRetryOpen':appFunctions,'oldTenFixture':{**facts(oldTest),'methods':oldMethods,'completeBaselineAndCandidateEqual':True},'newTenFixture':{**fh,'methods':newMethods},'largeFixtureArithmeticOnly':{'captures':64,'uniqueTargets':8192,'uniqueDocuments':4160,'selectedModSevenObjects':expectedIndices,'expectedFilteredCount':19,'notRuntimeExecution':True},'NativeExecuted':False,'SwiftCompiled':False,'AppMounted':False,'performanceMeasured':False,'sourceMutated':False})
print(json.dumps({'mechanical':full,'packet':packet,'intake':intake,'bodies':len(rows),'bytes':sum(r['bytes'] for r in rows),'inverseOperations':sum(len(x['steps']) for x in chains),'oldMethods':len(oldMethods),'newMethods':len(newMethods),'originalLoadStateBytes':len(oldLoad.encode()),'Native':False}))
