import ast,json,sys,os,hashlib,difflib,datetime,subprocess,stat
from pathlib import Path
I=json.loads(sys.argv[1]);B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');D=B/'core40-candidate-r4-extraction-race-source-r1'
p=B/'anytypecore-four-fixture-cohort-preclaim/native-controller-r5-pcm-tmp-candidate/candidate/run_original_anytypecore_cohort.py'
before=p.read_bytes();assert hashlib.sha256(before).hexdigest()=='b6b1148837d4942da791513c45b1b0696a7fd3f3f2122aadddc0caa347a7b263'
def sha(b):return hashlib.sha256(b).hexdigest()
def functions(b):
 t=b.decode();lines=t.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}
def meta(p,b):return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
fs=functions(before);old=fs['allocated_owned_bytes'];assert sha(old.encode())=='a909306ea8700ad258fe536a0330eb5b1384480ae9cc9264d8c6c2b002e40c8d'
ops=[('    derived_module_cache = WORK/"cache/derived-data/ModuleCache.noindex"\n','    derived_module_cache = WORK/"cache/derived-data/ModuleCache.noindex"\n    protoc_extract = WORK/"cache/source-packages/artifacts/extract/swift-protobuf/protoc"\n'),('                    except FileNotFoundError as missing:\n','                    except FileNotFoundError as missing:\n'+I['insertion'])]
child=old;steps=[]
for a,b in ops:
 assert child.count(a)==1
 idx=child.index(a);prior=child;child=child[:idx]+b+child[idx+len(a):]
 steps.append({'beforeSHA256':sha(prior.encode()),'afterSHA256':sha(child.encode()),'offset':idx,'old':a,'new':b})
assert child==I['candidate']
back=child
for s in reversed(steps):
 assert sha(back.encode())==s['afterSHA256'];i=s['offset'];assert back[i:i+len(s['new'])]==s['new']
 back=back[:i]+s['old']+back[i+len(s['new']):];assert sha(back.encode())==s['beforeSHA256']
assert back==old
assert before.decode().count(old)==1
prototype=before.decode().replace(old,child).encode();after=functions(prototype)
assert set(fs)==set(after) and len(fs)==43
unchanged={n:sha(fs[n].encode()) for n in fs if n!='allocated_owned_bytes'}
assert all(fs[n]==after[n] for n in unchanged) and len(unchanged)==42
assert prototype.decode().replace(child,old).encode()==before
assert p.read_bytes()==before
hbpath=Path('/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json')
hb=json.loads(hbpath.read_text());assert hb['agent_id']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and hb['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
ps=subprocess.run(['ps','-eo','pid,args'],capture_output=True,text=True,timeout=5)
matching=[l for l in ps.stdout.splitlines() if 'core40-candidate-r4-extraction-race-source-r1' in l and l.strip().split(None,1)[0]!=str(os.getpid())]
assert not matching,matching
held=B/'current-ended-native-forecast-retirement-20261208-r1/root-current-held-peer-envelopes-20261208-0602-r1.json';heldraw=held.read_bytes()
assert len(heldraw)==4050 and sha(heldraw)=='14998aa0df389de682e91344205c9fe385ba04ced08059973e973a72fa9be673'
outputs=[(D/'allocated_owned_bytes.protoc-extraction-r2.py',child.encode()),(D/'candidate-controller-source-only-prototype-r2.py',prototype)]
proof={'schema':'pinkha.original-protoc-temporary-extraction-sampler-source-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceOnly':True,'ownerAgent':hb['agent_id'],'run':hb['run'],'currentNativeAuthority':False,'sourceBudgetMiB':{'disk':64,'memory':256},'originalController':meta(p,before),'originalFunction':{'bytes':len(old.encode()),'sha256':sha(old.encode()),'body':old},'candidateFunction':{'bytes':len(child.encode()),'sha256':sha(child.encode()),'body':child},'wholeFunctionOperations':steps,'wholeForwardReverseExact':True,'all42OtherFunctionsByteExact':unchanged,'prototype':meta(outputs[1][0],prototype),'same43TopLevelFunctions':True,'actualFailure':I['actual'],'freshAuthority':I['fresh'],'freshHeartbeat':hb,'currentForecastDisposition':meta(held,heldraw),'macActions':0,'swiftTests':0,'nativeRuns':0,'limitsUnchanged':{'maximumSweeps':2,'nodes':150000,'recordedRaces':256,'originalObserveBudgetByteExact':True,'postResolveOutputsAndDependencySnapshotsByteExact':True},'historical36PCMControlsReusedOnly':True,'oldNativeControlsModified':False}
prior_path=D/'allocated_owned_bytes.protoc-extraction-r1.py';prior=prior_path.read_bytes()
assert sha(prior)=='78a9e1d22710c714a8e688f0b751f4416dd1b9bc722c916310ac5e7017ffc193'
refinement='                            if p==P(directory) or retired_ancestors:\n                                ds[:]=[]\n                                event["prunedRetiredWalkDirectory"]=True\n                                break\n'
assert child.count(refinement)==1 and child.replace(refinement,'').encode()==prior
proof['preTestRefinement']={'prior':meta(prior_path,prior),'newInsertion':refinement,'wholeInverseExact':True,'reason':'A revived directory still has stale enumerated children; count its owned node then re-enumerate its current children in the existing second sweep. Prevent stale child cascades without raising the256-event limit.','priorControlsExecuted':False,'priorSourceImmutable':True}
outputs.extend([(D/'source-proposal-and-whole-inverse-r2.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode()),(D/'single-function-protoc-extraction-r2.diff',''.join(difflib.unified_diff(old.splitlines(keepends=True),child.splitlines(keepends=True),fromfile='original-a909-allocated_owned_bytes',tofile='source-only-protoc-extraction-allocated_owned_bytes')).encode()),(D/'create-original-protoc-extraction-source-r2.py',Path(__file__).read_bytes())])
written=[]
for out,b in outputs:
 assert not os.path.lexists(out)
 with out.open('xb') as f:f.write(b)
 assert out.read_bytes()==b;written.append(meta(out,b))
print(json.dumps({'written':written,'all42OtherFunctionsByteExact':True,'sourceOnly':True,'Native':0}))
