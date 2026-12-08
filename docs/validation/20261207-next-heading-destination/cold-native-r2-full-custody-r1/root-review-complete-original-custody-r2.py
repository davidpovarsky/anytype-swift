import pathlib,json,hashlib,ast,base64,shlex,datetime,stat
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a');D=B/'heading-destination-preclaim/cold-native-r2-full-custody-r1'
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
v=json.loads((D/'whole-source-and-launcher-inverse-r1.json').read_bytes())
assert sha((D/'whole-source-and-launcher-inverse-r1.json').read_bytes())=='953db5d60291c0ab40f075e8ab10e1ee5dc78ab8a851da787d913bf5361c14fd'
public=json.loads((D/'root-full-public-source-inputs-r1.json').read_bytes())
full=[]
for item in public:
 b=(D/item['name']).read_bytes();assert b==item['content'].encode() and git(b)==item['gitBlob']
 full.append({'path':str(D/item['name']),'bytes':len(b),'sha256':sha(b),'gitBlob':git(b),'fixedPublicCommit':item['commit']})
chains=[]
for parentKey,childKey,opsKey in [('parent','child','sourceOperations'),('launcherParent','launcherChild','launcherOperations')]:
 p=v[parentKey];c=v[childKey];a=pathlib.Path(p['path']).read_bytes();b=(D/c['filename']).read_bytes()
 assert len(a)==p['bytes'] and sha(a)==p['sha256'] and len(b)==c['bytes'] and sha(b)==c['sha256']
 text=a.decode()
 for op in v[opsKey]:
  assert sha(text.encode())==op['beforeSHA256']
  assert text.count(op['before'])==op['count']
  text=text.replace(op['before'],op['after'])
  assert sha(text.encode())==op['afterSHA256']
 assert text.encode()==b
 for op in reversed(v[opsKey]):
  assert sha(text.encode())==op['afterSHA256']
  assert text.count(op['after'])==op['count']
  text=text.replace(op['after'],op['before'])
  assert sha(text.encode())==op['beforeSHA256']
 assert text.encode()==a
 compile(b,c['filename'],'exec')
 def funcs(raw):
  s=raw.decode();nodes=[n for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
  lines=s.splitlines(keepends=True);d={n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in nodes};assert len(d)==len(nodes);return d
 af,bf=funcs(a),funcs(b);assert af.keys()==bf.keys()
 changed=[n for n in af if af[n]!=bf[n]]
 if parentKey=='parent':
  assert len(af)==31 and set(changed)==set(v['changedFunctions'])=={'original_bindings','admission','original_package','inventory','snapshot','native_path','main','visit'}
  assert len(v['unchangedFunctionHashes'])==23
  for name,h in v['unchangedFunctionHashes'].items():assert af[name]==bf[name] and sha(bf[name].encode())==h
 else:
  assert not changed and len(af)==3
  for name,h in v['allLauncherFunctionHashes'].items():assert af[name]==bf[name] and sha(bf[name].encode())==h
 chains.append({'parent':p,'child':c,'wholeForwardReverseExact':True,'operations':len(v[opsKey]),'allFunctionNamesExact':True,'functions':len(af),'changedFunctions':changed,'unchangedFunctions':len(af)-len(changed)})
source=(D/v['child']['filename']).read_bytes();launcher=(D/v['launcherChild']['filename']).read_bytes()
def jsonconstants(raw,names):
 result={}
 for node in ast.parse(raw.decode()).body:
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in names:
   assert isinstance(node.value,ast.Call) and ast.unparse(node.value.func)=='json.loads'
   result[node.targets[0].id]=json.loads(ast.literal_eval(node.value.args[0]))
 assert set(result)==set(names)
 return result
sc=jsonconstants(source,{'ACTUAL_DIRECT','EXTRA_FILES','HISTORY_PACKETS','ORIGINAL_LOCKS','CUSTODY_PEERS','ORIGINAL_PIDS','APP_PATHS'})
lc=jsonconstants(launcher,{'GCP_INPUTS'})
assert len(sc['ACTUAL_DIRECT'])==21 and len(sc['HISTORY_PACKETS'])==4 and len(sc['ORIGINAL_LOCKS'])==3 and len(sc['ORIGINAL_PIDS'])==20
assert len(sc['APP_PATHS'])==3 and len(lc['GCP_INPUTS'])==52 and sum(x['bytes'] for x in lc['GCP_INPUTS'])==8278075
inputRows=[]
for row in lc['GCP_INPUTS']:
 p=pathlib.Path(row['path']);st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and st.st_uid==0
 b=p.read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
 after=p.lstat();assert (st.st_ino,st.st_mtime_ns,st.st_size)==(after.st_ino,after.st_mtime_ns,after.st_size)
 inputRows.append({**row,'gitBlob':git(b)})
actual=D.parent/'cold-native-r2-failure-diagnostic-r1'
for name,row in sc['ACTUAL_DIRECT'].items():
 b=(actual/'actual-selected-originals'/name).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
stage=json.loads((B/'heading-destination-preclaim/cold-control-materialization-r2-final/independent-r1/cold-controller-stage-r2.json').read_bytes())
assert len(stage['stagedControls'])==21 and sum(x['bytes'] for x in stage['stagedControls'].values())==927190
assert len(stage['existingNativeControlNodesAfter'])==112
assert stage['existingNativeControlNodesAfter']['canonical-phase-accounting-r2.py']['sha256']=='77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6'
assert all('canonical-phase-proof-inputs/'+n in stage['existingNativeControlNodesAfter'] for n in ['legacy-native03-current-closure.json','legacy-primary.json','root-cold-r4-receipt.json'])
assert {x['agent_id']:(x['diskBytes'],x['memoryBytes']) for x in sc['CUSTODY_PEERS']}=={'agent-47d24eb4e77347f6a89ad79ed46edd17':(268435456,268435456),'agent-e5f3e53795564c35a8d9e0db3f7368b4':(67108864,268435456),'agent-8af61d3d52e94198b2d2a0e250635bbb':(167772160,268435456)}
remote="import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(source).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-heading-cold-r2-failure-custody>','exec'))"
arg=shlex.join(['/usr/bin/python3','-c',remote]).encode()
assert len(arg)==v['exactRemoteArgBytes']==74777 and len(arg)<98304
plan=json.loads((D/'custody-source-proposal-r1.json').read_bytes())
assert sha((D/'custody-source-proposal-r1.json').read_bytes())=='592d815ecb664f3bd998eba15b51bac666e95d68df50d90b32bec031f18aea92'
assert plan['sourceOnly'] and not plan['executionAuthorized']
parentDir=pathlib.Path(v['parent']['path']).parent
parentActual=json.loads((parentDir/'execution/stdout.txt').read_bytes())
parentReceipt=json.loads((parentDir/'execution/receipt.json').read_bytes())
assert parentActual['exit']==0
for row in inputRows:
 b=pathlib.Path(row['path']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
report={'schema':'pinkha-root-heading-cold-r2-full-custody-source-review/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'agent-47d24eb4e77347f6a89ad79ed46edd17','conversation':'conv-255b921ab603498188a57fe1ea49dfdb','state':'SOURCE_CLEAR_PENDING_INDEPENDENT_PEER_AND_EXACT_GRANT','completeSourcesReadByRoot':True,'fullDirectPublicBodies':full,'wholeInverseChains':chains,'all52GCPOriginalsBeforeAfter':inputRows,'originalInputBytes':8278075,'remoteArgumentBytes':len(arg),'retainedActualDictionaryResult':parentActual,'retainedActualDictionaryTransportStarted':parentReceipt.get('started'),'retainedActualDictionaryTransportFinished':parentReceipt.get('finished'),'plan':plan,'semanticFindings':['Every altered top-level scope and eight changed function bodies, including nested visit, were read in full. Other23 native and3launcher helper bodies are exact to actual7b1e/68ef.','Inventory includes whole owned native root with original R1/R2/private cache, all301source,13contracts,298copiedsource/417dependency validation,21currentcontrols/112historicalnodes,16pointers and four complete historical archives.','Explicit64GiB per-file and aggregate logical bounds coexist with separately recorded st_blocks allocation and original1GiB output/256MiB forecast/232MiB highwater stop. No inferred sparse filename or denseGCPcopy.','Unchanged1MiB streaming SHA/archive/member readback and second full original snapshot; original Darwin raw xattrs, POSIX metadata, flags/birthtime/hardlink identity in complete manifest and nanosecond PAXmtime. Hardlink/sparse-layout restoration and deletion are not qualified.','Actual19oldchildren+controller absence plus libproc and three original read-only locks are required; only retained newly created children can be signalled, and no numeric readback revives signal authority.','New custody peer identities are actual current Root/Engine/PDF; old live/unknown leases remain classified and counted. Own original2624/2304 manualhold remains despite oldinnerfinished. New1GiB/256MiB custody sits inside that hold.','Fresh capacity, exact original policy hashes and route authentication remain mandatory. No Native/resolver/test replay; new own custody output/lease only, originalfiles/leases unchanged.','Actual full archive/receipt/manifest and current independent sealer/transport closure still must be accepted before ended-only forecast disposition.'], 'reviewerCorrection':{'originalCheckerSHA256':'4f5859b4dcd2969774d2723574d6712be54e34d91281ad78d7b978784a5ed617','diagnosticSHA256':'fd6ed4f067f630a2de76592690f746534e1d829c2d775c13b383e017411dd960','reason':'Producer hashes preserve complete function source lines including indentation and final newline; full original and child bodies remain exactly equal.'}, 'sourceOnlyChecks':True,'MacInvocationByRoot':False,'runtimeSourceExecuted':False,'nativeReplay':False,'resourceRelease':False}
out=D/'root-complete-full-custody-source-review-r1.json'
b=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()
with out.open('xb') as h:h.write(b)
print(json.dumps({'path':str(out),'bytes':len(b),'sha256':sha(b),'gitBlob':git(b),'sourceOnly':True,'wholeChains':[x['operations'] for x in chains],'unchangedFunctions':[x['unchangedFunctions'] for x in chains],'fullGCPFiles':len(inputRows),'fullGCPBytes':sum(x['bytes'] for x in inputRows)}))
