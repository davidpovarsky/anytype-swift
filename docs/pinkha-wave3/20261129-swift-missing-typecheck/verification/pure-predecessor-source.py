import json,zipfile,hashlib,time,copy,os,stat,sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path('/var/lib/pinkha-swift-completed-generation-continuation-20261129-prepared1')
B=Path('/var/lib/pinkha-current-swift-run-46315551150-20261129-1')
T=time.monotonic()
def need(x,y):
 if not x:raise ValueError(y)
def sha(b):return hashlib.sha256(b).hexdigest()
def ref(path,b):return {'path':str(path),'bytes':len(b),'sha256':sha(b)}
def J(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
need(os.statvfs(P).f_bavail*os.statvfs(P).f_frsize>=688*1024**2,'source fixture admission')
specraw=(P/'after/inputs/completed-generation.json').read_bytes();spec=json.loads(specraw)
helper=P/'after/controls/completed_swift_generation.py';hb=helper.read_bytes()
need(sha(hb)=='6f800c93a99abaf697dd493c5e6574d309ad34bc0fd92d7945f7292f34b145b1','frozen source helper')
ns={'__name__':'read_only_source_fixture','__file__':str(helper)}
exec(compile(hb,str(helper),'exec'),ns)
Z={k:zipfile.ZipFile(B/(k+'.evidence.original.zip')) for k in ('owner','swift')}
prefix=spec['prefix'];phase='phases/swift-generation/'
oldroot=spec['root'];newroot='/source-only-fixture/same-authenticated-inputs'
oldout=oldroot+'/'+phase.rstrip('/');newout=newroot+'/'+phase.rstrip('/')
def rebase(v):
 if isinstance(v,dict):return {k:rebase(x) for k,x in v.items()}
 if isinstance(v,list):return [rebase(x) for x in v]
 return v.replace(oldroot,newroot) if isinstance(v,str) else v
def old(name):return Z['swift'].read(prefix+name)
prior=json.loads(old(spec['phaseReceipt']['member']))
projection=json.loads(old(phase+'hosted-input-projection.json'))
inputs=rebase(projection)
def prior_json(key):return json.loads(old(prior[key]['path'][len(oldroot)+1:]))
current=rebase(prior_json('currentConsumerBefore'))
heart=rebase(prior_json('selectedHeartInputsBefore'))
staged=rebase(prior_json('stagedGeneratorInputsBefore'))
tools=rebase(prior_json('copiedToolsBefore'))
M={str(helper):hb,newroot+'/inputs/swift-completed/completed-generation.json':specraw};modes={}
plan={'completedGeneration':{'spec':ref(newroot+'/inputs/swift-completed/completed-generation.json',specraw),'archives':{}},'originalInputs':ref(newroot+'/inputs/swift23/source-inputs.json',old('inputs/swift23/source-inputs.json'))}
for role in ('owner','swift'):
 b=(B/(role+'.evidence.original.zip')).read_bytes();p=newroot+'/inputs/'+spec['archives'][role]['relativePath']
 need(len(b)==spec['archives'][role]['artifact']['bytes'] and sha(b)==spec['archives'][role]['artifact']['sha256'],'exact archive')
 M[p]=b;plan['completedGeneration']['archives'][role]=ref(p,b)
for x in staged:
 if x['relativePath'].endswith('sourcery.yml'):
  name=phase+'candidate-swift/'+x['relativePath'];b=old(name)
  need(b.count((oldout+'/sourcery-cache').encode())==1,'actual one source cache path')
  b=b.replace((oldout+'/sourcery-cache').encode(),(newout+'/sourcery-cache').encode())
  M[x['copy']['path']]=b;x['copy']=ref(x['copy']['path'],b)
def read(path,maximum=16*1024**2):
 p=str(path)
 if p in M:b=M[p]
 else:
  need(p.startswith(newroot+'/'),'fixture virtual read scope '+p)
  member=prefix+p[len(newroot)+1:];matches=[z for z in Z.values() if member in z.namelist()]
  need(len(matches)==1,'one retained original role '+member);b=matches[0].read(member)
 need(len(b)<=maximum,'bounded fixture read');return b
def put(path,b,mode=0o600):
 p=str(path);need(p not in M,'source-fixture output duplication '+p);M[p]=bytes(b);modes[p]=mode;return ref(p,b)
def write_json(path,obj):return put(path,J(obj))
def fact(reference,budget=None,maximum=128*1024**2):
 b=read(reference['path'],maximum);need(len(b)==reference['bytes'] and sha(b)==reference['sha256'],'whole original source-fixture reference')
 return b,{'reference':reference,'sourceFixtureOnly':True}
def rows(root,budget,maximum=10000):
 p=str(root)+'/';found=[{'relativePath':x[len(p):],**ref(x,b),'mode':modes[x],'metadata':{'sourceFixtureOnly':True}} for x,b in M.items() if x.startswith(p)]
 need(len(found)<=maximum,'fixture rows bound');return sorted(found,key=lambda x:x['relativePath'])
class Budget:
 def pulse(self):
  need(time.monotonic()-T<45,'source fixture deadline')
  need(os.statvfs(P).f_bavail*os.statvfs(P).f_frsize>=640*1024**2,'source fixture live')
api={'authenticated_reference':fact,'write_json':write_json,'put':put,'sha':sha,'read':read,'state':lambda p:{'sourceFixtureOnly':True},'bounded_output_files':rows,'COMPLETED_GENERATION_SHA':sha(hb)}
host={'root':Path(newroot),'output':Path(newout),'context':{'sourceManifestSHA256':spec['sourceManifestSHA256']},'binding':{'source':{'heartTree':spec['heartTree']}}}
reuse=ns['admit'](host,plan,inputs,current,heart,staged,tools,api,Budget())
raws,copies=ns['import_completed_outputs'](reuse,inputs,host,api,Budget())
formatting=[]
for row in spec['formatting']:
 before=old(phase+'before-current/'+row['path']);after=old(phase+'candidate-swift/'+row['path'])
 formatting.append({'path':row['path'],'result':ns['compare_protected'](row['path'],before,after,spec)})
custody=json.loads(M[reuse['proof']['path']])
copyrows=json.loads(M[copies['path']])
report={'status':'PASS_PURE_HELPER_WITH_LITERAL_PREDECESSOR_ORIGINALS_NOT_HOSTED_ADMISSION','helper':ref(helper,hb),'phaseReceipt':spec['phaseReceipt'],'rawOutputsReused':len(raws),'outputCopies':len(copyrows),'outputCopyBytes':sum(x['copy']['bytes'] for x in copyrows),'originalCommandsQualified':len(custody['originalCommandOutcomes']),'protectedFormatting':formatting,'currentBeforeimages':custody['currentBeforeimagesRequalified'],'HeartInputs':custody['HeartInputsRequalified'],'stagedInputs':len(custody['stagedInputJoins']),'oldPostPhysicalMetadataNotInvented':True,'sourceOnlyVirtualWrites':True,'hostedAdmissionOrRuntimeClaimed':False,'childrenStarted':0,'compilerOrGeneratorInvocations':0,'elapsedSeconds':time.monotonic()-T}
b=J(report);p=P/'static-predecessor-proof.json';fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
need(p.read_bytes()==b,'proof readback')
print(json.dumps({'proof':ref(p,b),'report':report},sort_keys=True))
