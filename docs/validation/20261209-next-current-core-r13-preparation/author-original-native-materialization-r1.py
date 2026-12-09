import ast,base64,copy,datetime,hashlib,json,pathlib,resource
resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2))
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'native-capacity-evidence-r3/current-core-original-native-successor-r1'
R=B/'pdf-shared-documents-core18-native-preparation-r1/control-materialization-bound-r1'
S=B/'root-current-core400-source-bound-r1'
T=D/'source-terminal-bound-r1'
N=D/'current-forecast-r1'
O=D/'native-control-materialization-proposal-r1'
SOURCE='45c5465f0ff3292ab1e3f5aaab100981d2825133'
ROOT='agent-47d24eb4e77347f6a89ad79ed46edd17'
VREADER='agent-3a8441596cd949fbb0e97afcb4182284'
GSD='agent-gsd-native-c301f032'
NATIVE_UNBOUND='UNBOUND_ORIGINAL_CURRENT_CORE400_R13_NATIVE_GRANT_R1'
STAGE_UNBOUND='UNBOUND_ORIGINAL_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_GRANT_R1'
OLD_PREFIX='shared-documents-core18-cold-r1-control-inputs'
NEW_PREFIX='research-study-core112-cold-r1-control-inputs'
NATIVE_GRANT_NAME='root-one-research-study-core112-native-allocation-r1.json'
STAGE_GRANT_NAME='root-one-current-core400-r13-control-materialization-allocation-r1.json'
EXPECTED={
 str(R/'materialize-shared-documents-core18-native-controls-r1.py'):(1424828,'920cd453e2ef7d36ab69391f340dc3ae9823dfe1375b256bbf51202bd6de819b'),
 str(R/'launch-materialize-shared-documents-core18-controls-r1.py'):(5635,'d50c82b86cd7f841e9facb8beb77acfdcb9ffe29accc97679e17bef9f2eb7eb2'),
 str(R/'invoke-one-original-shared-documents-core18-control-materialization-r1.py'):(2202,'f5e2255508fa015fbc30899a2a1b9c0409d651f9079b724ba7d64b9088a01244'),
 str(R/'original-control-materialization-plan-r1.json'):(2037,'33fcaad51aee200b74ef202e021e2786f67b96ef3ccc5aa16696293c4071c00c'),
 str(N/'native/run-current-core400-r13-mac1-cold-r1.py'):(159116,'8f44a59abc4350f0fa6ac309005968fd267e8b2552b5c370582715c0c2220c2b'),
 str(N/'native/native-spec-current-core400-r13-cold-r1.json'):(228819,'2f986818ef9fb658b516163604a44e1e3167a27eafc6cd3b52a515091371be77'),
 str(N/'native-transport/current-core400-r13-native-remote-dispatch-r1.py'):(1356,'241f04ebd04bb4ae5155494e49995c5d62720ccf86122ff4a5bb095cdec1c5e4'),
 str(N/'native-transport/launch-current-core400-r13-native-r1.py'):(5070,'a8fd9781af923367ee4906c560754bfa9846b8ff8170c4aa56d7e0489da1edd2'),
 str(S/'source-full-package-freeze-core400-r13-r1.py'):(115561,'35082b37fd5880db0c42bc7ccb04d14740a161af37578853cdbeb31c912aa1ec'),
 str(S/'launch-source-full-package-freeze-core400-r13-r1.py'):(5766,'00667b9e4a68f65789c5086d26480c3003cee70cbe565e274c246057a6f90778'),
 str(S/'ROOT_ONE_USE_SOURCE_GRANT_R1.json'):(12168,'7e1d885ba4fb4092f4de82483fa80cdc277a75a1e187034a6fbe7b0f3bc1bb61'),
 str(S/'native-source-freeze-r1.json'):(272169,'61e1d1e14f3f59eb121c78f7e5942f93b1f4d225c36543ce176483dd6bd0cd1c'),
 str(T/'source-full-package-freeze-core400-r13-r1.json'):(3016963,'cc2582314985927040050393a48397712a12dea8ab239eb2aefa7b46c9861274'),
 str(T/'source-independent-closure-core400-r13-r1.json'):(23120,'6673418bd78510c59925f156d361877e1d28787fa364d219a84b37f8377b94c1'),
 str(T/'source-independent-read-core400-r13-r1-transport.json'):(2880,'7db7426572ecc2a38d61bdf5dd4dc4cc2710617aa7629de4e03b4bf162cd60fe'),
 str(T/'source-independent-read-core400-r13-r1.py'):(7540,'8019580391b8b4d6a408f99e653b8bd70293b9af3e12a70ce29b33da3a693e29'),
 str(T/'launch-source-independent-read-core400-r13-r1.py'):(8560,'7945edc94cffb327482000d76fb19af43fd0c913c800f4480fa9aef62917b932'),
 str(B/'root-space-current-source-review-r1/LATEST_CURRENT_NATIVE_AUTHORITY_INBOX_R1.private.json'):(41112,'41a64cccff662039f8927de80a7b2beb32857c195d2ad918ba4dcceef3b0f7f7'),
 str(B/'root-gsd-package3-ended-phase-resource-review-r1/ROOT_EXACT_GSD_PACKAGE3_PHASE_DISPOSITION_R1.json'):(14059,'ade9275ad3a251ae3729deddd6d2bd9dbb642527c1f6273b3fdf23a4b2f6cb90'),
}
def sha(b):return hashlib.sha256(b).hexdigest()
def info(path,raw=None):
 p=pathlib.Path(path);b=p.read_bytes() if raw is None else raw
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def encode(v):return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()
def snapshot():
 result=[]
 for path,(size,digest) in EXPECTED.items():
  p=pathlib.Path(path);assert p.is_file() and not p.is_symlink()
  d=info(p);assert d['bytes']==size and d['sha256']==digest,(path,d)
  result.append(d)
 return result
def assignment(s,name):
 nodes=[n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name]
 assert len(nodes)==1,(name,len(nodes))
 return nodes[0]
def value(s,name):
 n=assignment(s,name).value
 if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='json' and n.func.attr=='loads' and len(n.args)==1 and not n.keywords:
  return json.loads(ast.literal_eval(n.args[0]))
 return ast.literal_eval(n)
def offsets(s,n):
 lines=s.splitlines(keepends=True)
 return (sum(len(x.encode()) for x in lines[:n.lineno-1])+n.col_offset,
         sum(len(x.encode()) for x in lines[:n.end_lineno-1])+n.end_col_offset)
def patch(s,start,end,new,ops,label):
 b=s.encode();old=b[start:end];nb=new.encode()
 assert old!=nb,label
 ops.append({'label':label,'byteOffset':start,'old':old.decode(),'new':new,
 'oldBytes':len(old),'newBytes':len(nb),'oldSHA256':sha(old),'newSHA256':sha(nb)})
 return (b[:start]+nb+b[end:]).decode()
def set_value(s,name,expression,ops,label=None):
 a,z=offsets(s,assignment(s,name).value)
 return patch(s,a,z,expression,ops,label or ('data assignment '+name))
def snippet(s,old,new,ops,label):
 b=s.encode();o=old.encode();assert b.count(o)==1,(label,b.count(o))
 a=b.index(o);return patch(s,a,a+len(o),new,ops,label)
def strings(s,mapping,ops,label):
 nodes=[]
 tree=ast.parse(s);functions=[n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
 for n in ast.walk(tree):
  if isinstance(n,ast.Constant) and type(n.value)is str and n.value in mapping:
   assert not any(f.lineno<=n.lineno<=f.end_lineno for f in functions),(label,'function constant change',n.value)
   a,z=offsets(s,n);nodes.append((a,z,n.value,mapping[n.value]))
 for a,z,old,new in sorted(nodes,reverse=True):
  s=patch(s,a,z,repr(new),ops,label+': '+old)
 assert nodes,(label,'no matching constants')
 return s
def reverse(s,ops):
 b=s.encode()
 for op in reversed(ops):
  a=op['byteOffset'];n=op['new'].encode();old=op['old'].encode()
  assert b[a:a+len(n)]==n,op['label']
  b=b[:a]+old+b[a+len(n):]
 return b.decode()
def functions(s):
 return [{'name':n.name,'bodySHA256':sha(ast.get_source_segment(s,n).encode()),'astSHA256':sha(ast.dump(n,include_attributes=False).encode())}
         for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
def chain(name,old,new,ops,count):
 assert reverse(new,ops)==old,(name,'whole inverse')
 assert functions(old)==functions(new) and len(functions(new))==count,(name,'function preservation')
 ast.parse(new)
 return {'name':name,'before':{'bytes':len(old.encode()),'sha256':sha(old.encode())},
 'after':{'bytes':len(new.encode()),'sha256':sha(new.encode())},'operations':ops,'wholeForwardAndInverseExact':True,
 'allFunctionsByteAndASTExact':True,'functions':functions(new),'functionCount':count,'syntaxOnly':True}
def message_map(v,found):
 if isinstance(v,dict):
  if isinstance(v.get('id'),str) and v['id'].startswith('msg-'):found[v['id']]=v
  for x in v.values():message_map(x,found)
 elif isinstance(v,list):
  for x in v:message_map(x,found)
 elif isinstance(v,str) and v[:1] in ['{','[']:
  try:x=json.loads(v)
  except ValueError:return
  message_map(x,found)
before=snapshot()
assert not O.exists(),'No overwrite or replay of this isolated proposal'
phase=json.loads((T/'source-full-package-freeze-core400-r13-r1.json').read_bytes())
closure=json.loads((T/'source-independent-closure-core400-r13-r1.json').read_bytes())
freeze=json.loads((S/'native-source-freeze-r1.json').read_bytes())
transport=json.loads((T/'source-independent-read-core400-r13-r1-transport.json').read_bytes())
source_grant=json.loads((S/'ROOT_ONE_USE_SOURCE_GRANT_R1.json').read_bytes())
assert phase['status']=='SOURCE_PREPARED' and phase['sourcePrepared'] and phase['allOwnedChildrenClosed']
assert phase['source']==closure['source']==freeze['source']==source_grant['source']==SOURCE
assert phase['controllerPID']==phase['controllerPGID']==70493 and len(phase['steps'])==43
assert all(x['closure']['verified'] and x['closure']['reaped'] and x['closure']['pidState']==x['closure']['groupState']=='ESRCH' for x in phase['steps'])
assert phase['nativeDispatched'] is False and phase['cacheReadOrMutation'] is False
assert closure['schema']=='pinkha-research-study-core112-full-package-independent-closure/1'
assert closure['sourceInputs']==freeze['sourceCount']==405 and closure['originalContracts']==freeze['originalContractsCount']==26
assert closure['sourceBytes']==freeze['sourceBytes']==5616978 and len(freeze['sourceGitBindings'])==405
assert closure['historicalAllSelectedChildrenClosed'] and closure['allSourceAndContractBytesReverified'] and closure['oldPointersUnchanged']
assert len(closure['historicalChildren'])==43 and len(closure['currentNumericObservations'])==44
assert closure['allCurrentNumericObservationsAbsent'] and all(x['pidState']==x['groupState']=='ESRCH' and not x['groupMembers'] for x in closure['currentNumericObservations'])
assert len(closure['locks'])==2 and all(x['free'] for x in closure['locks'])
assert transport['state']=='closed' and transport['exitCode']==0 and transport['transportClosure']['verified']
assert transport['nativeDispatched'] is False
assert source_grant['sourceOnly'] and source_grant['nativeAllocated'] is False and source_grant['operator']==ROOT
source_bindings={
 'freeze':closure['sourceFreeze'],'receipt':closure['receipt'],
 'closure':{'path':'/Users/m1/builds/pinkha-next-255b921a/current-core400-r13-preclaim-r1/source-full-package-freeze-core400-r13-r1-independent-closure.json','bytes':23120,'sha256':EXPECTED[str(T/'source-independent-closure-core400-r13-r1.json')][1]},
 'children':43,'observations':44,'closureChildrenField':'historicalAllSelectedChildrenClosed'}
for name,item in [('receipt',info(T/'source-full-package-freeze-core400-r13-r1.json')),('freeze',info(S/'native-source-freeze-r1.json'))]:
 assert source_bindings[name]['bytes']==item['bytes'] and source_bindings[name]['sha256']==item['sha256']
assert 'UNBOUND' not in json.dumps(source_bindings)
inbox_path=B/'root-space-current-source-review-r1/LATEST_CURRENT_NATIVE_AUTHORITY_INBOX_R1.private.json'
messages={};message_map(json.loads(inbox_path.read_bytes()),messages)
commit_id='msg-affae684343f4306860220594af20eaa';release_id='msg-53d22ba946cf4f1692c7259030b24b52'
assert messages[commit_id]['sender']==VREADER and messages[commit_id]['principal']=='sentinelx'
assert '1.25GiBdisk/.5GiBRAM' in messages[commit_id]['body']
assert messages[release_id]['sender']==VREADER
assert messages['msg-b39f943d6ff14cbb8485719411a4292b']['sender']==GSD
peers=copy.deepcopy(source_grant['sourcePeers'])
assert len(peers)==15 and len({x['agent_id'] for x in peers})==15
vpeer=next(x for x in peers if x['agent_id']==VREADER)
assert vpeer['disk']==128*1024**2 and vpeer['memory']==256*1024**2
vpeer['disk']+=1280*1024**2;vpeer['memory']+=512*1024**2
vpeer['owner']+=' Additionally retain exact new Mac1 wholepack msg-affae684343f4306860220594af20eaa 1.25GiB disk/.5GiB RAM; release53d22 notice alone is not a qualified disposition. Later Mac2 transfer remains distinct.'
gpeer=next(x for x in peers if x['agent_id']==GSD)
assert gpeer['disk']==6526337024 and gpeer['memory']==1342177280
assert 'b39f' in gpeer['owner'] and '4d8f' in gpeer['owner']
gsd_disposition_path=B/'root-gsd-package3-ended-phase-resource-review-r1/ROOT_EXACT_GSD_PACKAGE3_PHASE_DISPOSITION_R1.json'
gsd_disposition=json.loads(gsd_disposition_path.read_bytes())
assert gsd_disposition['root']==ROOT and gsd_disposition['exactCommitment']['id']=='msg-b39f943d6ff14cbb8485719411a4292b'
assert gsd_disposition['exactRelease']['id']=='msg-45990b49df0f4de3b1912b633e1581ca'
assert gsd_disposition['futureDisposition']['eligible'] and gsd_disposition['futureDisposition']['diskBytes']==3*1024**3 and gsd_disposition['futureDisposition']['RAMBytesRetired']==0
gpeer['disk']-=3*1024**3
assert gpeer['disk']==3305111552 and gpeer['memory']==1342177280
gpeer['owner']='Standing64MiB/256MiB Root metadata plus distinct held source65f8/54b5 and explicitly provisional unidentified1GiB disk. Current audit4d8f16MiB remains held. Only exact packageb39f3GiB disk retired once under Rootade927; RAM retired0. Earlier signedBFT4/freeze2 exact dispositions unchanged. Root combined unknownRAM1GiB remains; no owner-wide/current canonical or later-phase release.'
native_peers=copy.deepcopy(peers);rootpeer=next(x for x in native_peers if x['agent_id']==ROOT)
assert rootpeer['disk']==192*1024**2 and rootpeer['memory']==0
rootpeer.update(disk=256*1024**2,memory=256*1024**2,owner='Root continuing source256MiB/256MiB remains separate from proposed original Native2560MiB/2048MiB; Native grant UNBOUND.')
materializer_peers=copy.deepcopy(peers);rootpeer=next(x for x in materializer_peers if x['agent_id']==ROOT)
rootpeer.update(disk=2752*1024**2,memory=2048*1024**2,owner='Root proposed remainder2752MiB/2048MiB: original control stage64MiB/256MiB is inside continuing source256MiB/256MiB once; full separate Native2560MiB/2048MiB preallocation remains required. Both new grants UNBOUND.')
assert sum(x['disk'] for x in materializer_peers)+64*1024**2==sum(x['disk'] for x in native_peers)+2560*1024**2
assert sum(x['memory'] for x in materializer_peers)+256*1024**2==sum(x['memory'] for x in native_peers)+2048*1024**2
inputs={
 'schema':'pinkha-current-core400-original-native-materialization-inputs/1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':SOURCE,'sourceBindings':source_bindings,
 'actualFullSourceReceipt':info(T/'source-full-package-freeze-core400-r13-r1.json'),'actualIndependentClosure':info(T/'source-independent-closure-core400-r13-r1.json'),
 'actualSourceFreeze':info(S/'native-source-freeze-r1.json'),'actualTerminalTransport':info(T/'source-independent-read-core400-r13-r1-transport.json'),
 'actualSourceGrantProvenanceConsumed':info(S/'ROOT_ONE_USE_SOURCE_GRANT_R1.json'),
 'currentAuthenticInbox':info(inbox_path),'additionalKnownHeldCommitment':{'id':commit_id,'sender':VREADER,'diskBytes':1280*1024**2,'RAMBytes':512*1024**2,'releaseNotice':release_id,'qualification':'HELD_PENDING_ROOT_BOUNDED_ORIGINAL_DISPOSITION'},
 'retainedNewGSDCommitments':['msg-4d8f2638d11f469d83557bf787f72bbb'],
 'qualifiedExactGSDPackage3':{'proof':info(gsd_disposition_path),'commitment':'msg-b39f943d6ff14cbb8485719411a4292b','release':'msg-45990b49df0f4de3b1912b633e1581ca','diskBytesRetiredOnce':3*1024**3,'RAMBytesRetired':0,'boundedResourceOnly':True},
 'nativePeers':native_peers,'materializerPeers':materializer_peers,
 'nativePeerDiskBytes':sum(x['disk'] for x in native_peers),'nativePeerRAMBytes':sum(x['memory'] for x in native_peers),
 'materializerPeerDiskBytes':sum(x['disk'] for x in materializer_peers),'materializerPeerRAMBytes':sum(x['memory'] for x in materializer_peers),
 'RootUnknownRAMCushionsRetainedBytes':{'GSD':1024**3,'NativeOwner':1024**3},
 'sourceStageMiB':[64,256],'RootContinuingSourceMiB':[256,256],'proposedSeparateNativeMiB':[2560,2048],
 'RootMaterializerRemainderMiB':[2752,2048],'RootTotalProposedMiB':[2816,2304],'teamTotalProposedMiB':[3104,3072],
 'currentNativeGrant':NATIVE_UNBOUND,'currentMaterializerGrant':STAGE_UNBOUND,'currentNativeAllocation':[0,0],
 'nativeAdmission':'NOT_PERFORMED; original live canonical and capacity guards remain authoritative',
 'MacCallsByAuthor':0,'NativeRunsByAuthor':0,'allForeignPhysicalCustodyAndNewerPhasesRetained':True,
}
outputs={};outputs['CURRENT_NATIVE_MATERIALIZATION_INPUTS_R1.json']=encode(inputs)
inputs_desc=info(O/'CURRENT_NATIVE_MATERIALIZATION_INPUTS_R1.json',outputs['CURRENT_NATIVE_MATERIALIZATION_INPUTS_R1.json'])
native_old=(N/'native/run-current-core400-r13-mac1-cold-r1.py').read_text()
native=native_old;native_ops=[]
old_binding=value(native,'SOURCE_STAGE_BINDINGS')
assert sum(1 for item in old_binding.values() for x in (item.values() if isinstance(item,dict) else [item]) if x=='UNBOUND')==9
native=set_value(native,'SOURCE_STAGE_BINDINGS',repr(source_bindings),native_ops,'nine actual original source scalar bindings only')
an=assignment(native,'announced').value
old_announced=ast.get_source_segment(native,an);announced=old_announced
peer_by_id={x['agent_id']:x for x in native_peers}
items=[]
for row in an.elts:
 assert isinstance(row,ast.Dict)
 vals={ast.literal_eval(k):v for k,v in zip(row.keys,row.values)}
 call=vals['matches'];assert isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=='peer_matches' and len(call.args)==1
 agent=ast.literal_eval(call.args[0]);target=peer_by_id[agent]
 item=ast.get_source_segment(native,row)
 old_disk=ast.literal_eval(vals['disk']);old_ram=ast.literal_eval(vals['memory'])
 if agent not in [GSD,VREADER]:
  assert old_disk==target['disk'] and old_ram==target['memory'],agent
  items.append(item);continue
 repl={'owner':target['owner'],'disk':target['disk'],'memory':target['memory'],'processes':ast.literal_eval(vals['processes'])}
 # Preserve the original matching call and the exact original process row.
 items.append(repr(repl)[:-1]+', "matches":'+ast.get_source_segment(native,call)+'}')
native=set_value(native,'announced','[\n '+',\n '.join(items)+'\n]',native_ops,'current exact GSD and new VReader future data; same matching calls and process budgets')
native_chain=chain('native/run-current-core400-r13-mac1-cold-r1.py',native_old,native,native_ops,35)
assert value(native,'COLD_GRANT_SHA256')==NATIVE_UNBOUND
outputs['native/run-current-core400-r13-mac1-cold-r1.py']=native.encode()
native_desc=info(O/'native/run-current-core400-r13-mac1-cold-r1.py',native.encode())
spec_old_raw=(N/'native/native-spec-current-core400-r13-cold-r1.json').read_bytes()
spec_old=json.loads(spec_old_raw);spec=copy.deepcopy(spec_old)
spec.update(atUTC=inputs['atUTC'],actualSourceStage=source_bindings,currentForecast=inputs_desc,
 runner=native_desc,sourceStage=info(S/'source-full-package-freeze-core400-r13-r1.py'),
 stageLauncher=info(S/'launch-source-full-package-freeze-core400-r13-r1.py'),sourceStageGrant=info(S/'ROOT_ONE_USE_SOURCE_GRANT_R1.json'),
 freshMacOwnershipAndCapacity='ACTUAL_SOURCE_AND_TERMINAL_COMPLETE_ONLY; no Native admission or grant. New phase data held; original live Native guards still required.',
 orderedNext=['Root independent full original source-control review','Fresh exact materializer and Native grants with all later commitments','Original control-only materialization with full Native preallocation and independent closure','One original Native invocation and complete original result qualification'])
allowed_spec={'atUTC','actualSourceStage','currentForecast','runner','sourceStage','stageLauncher','sourceStageGrant','freshMacOwnershipAndCapacity','orderedNext'}
assert {k:spec[k] for k in spec if k not in allowed_spec}=={k:spec_old[k] for k in spec_old if k not in allowed_spec}
assert spec['nativeGrant']=='UNBOUND' and spec['executionAllowed'] is False and spec['nativeFutureCurrentlyAllocatedMiB']==[0,0]
spec_raw=encode(spec);outputs['native/native-spec-current-core400-r13-cold-r1.json']=spec_raw
spec_desc=info(O/'native/native-spec-current-core400-r13-cold-r1.json',spec_raw)
spec_inverse={'name':'native/native-spec-current-core400-r13-cold-r1.json','before':info(N/'native/native-spec-current-core400-r13-cold-r1.json'),
 'after':spec_desc,'oldWholeUTF8':spec_old_raw.decode(),'newWholeUTF8':spec_raw.decode(),'changedKeys':sorted(allowed_spec),
 'allOtherDataDeepExact':True,'allHistoricalMethodsLimitsAndContractsUnchanged':True}
materializer_old=(R/'materialize-shared-documents-core18-native-controls-r1.py').read_text()
materializer=materializer_old;materializer_ops=[]
cfg=value((S/'source-full-package-freeze-core400-r13-r1.py').read_text(),'CFG')
cfg=copy.deepcopy(cfg);cfg['allocationSHA']=STAGE_UNBOUND
assert len(cfg['trackedInputs'])==405 and len(cfg['contracts'])==26 and len(cfg['apps'])==79 and cfg['source']==SOURCE
assert cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2
materializer=set_value(materializer,'CFG','json.loads('+repr(json.dumps(cfg,sort_keys=True))+')',materializer_ops,'current original CFG metadata 405 inputs26 contracts79 grammar; only separate stage grant UNBOUND')
old_files=value(materializer_old,'CONTROL_FILES');assert len(old_files)==21
historical=[]
for item in old_files:
 raw=base64.b64decode(item['contentBase64'],validate=True)
 assert len(raw)==item['bytes'] and sha(raw)==item['sha256'] and item['mode']==0o644
 assert info('unused',raw)['gitBlob']==item['gitBlob']
native_grant_raw=encode({'schema':'pinkha-current-core400-original-native-unbound-grant/1','grant':NATIVE_UNBOUND,'source':SOURCE,'executionAllowed':False,'NativeAllocated':False,'operator':ROOT})
stage_grant_raw=encode({'schema':'pinkha-current-core400-original-materializer-unbound-grant/1','grant':STAGE_UNBOUND,'source':SOURCE,'executionAllowed':False,'operator':ROOT,'fullNativePreallocationMiB':[2560,2048]})
outputs['materializer/'+NATIVE_GRANT_NAME]=native_grant_raw
outputs['materializer/'+STAGE_GRANT_NAME]=stage_grant_raw
def payload(name,raw):
 x=info(name,raw)
 return {'name':name,'bytes':x['bytes'],'sha256':x['sha256'],'gitBlob':x['gitBlob'],'mode':0o644,'contentBase64':base64.b64encode(raw).decode()}
new_files=[]
for i,item in enumerate(old_files):
 p=pathlib.PurePosixPath(item['name'])
 if i<18:
  assert p.parent==pathlib.PurePosixPath(OLD_PREFIX)
  x=copy.deepcopy(item);x['name']=NEW_PREFIX+'/'+p.name
  assert {k:v for k,v in x.items() if k!='name'}=={k:v for k,v in item.items() if k!='name'}
  historical.append({'oldName':item['name'],'newName':x['name'],'bytes':item['bytes'],'sha256':item['sha256'],'gitBlob':item['gitBlob'],'mode':item['mode'],'literalPayloadExact':True})
 elif p.name=='run-shared-documents-core18-mac1-cold-r1.py':
  x=payload('run-current-core400-r13-mac1-cold-r1.py',native.encode())
 elif p.name=='native-spec-shared-documents-core18-cold-r1.json':
  x=payload('native-spec-current-core400-r13-cold-r1.json',spec_raw)
 else:
  assert p.name=='root-one-shared-documents-core18-native-allocation-r1.json'
  x=payload(NEW_PREFIX+'/'+NATIVE_GRANT_NAME,native_grant_raw)
 new_files.append(x)
assert len(new_files)==21 and len(historical)==18
assert sum(x['bytes'] for x in new_files)<cfg['sourceBudget']//4
materializer=set_value(materializer,'CONTROL_FILES','json.loads('+repr(json.dumps(new_files,sort_keys=True))+')',materializer_ops,'18 historical payload bytes exact; current runner/spec and UNBOUND grant payload')
materializer=set_value(materializer,'ROOT_STAGE_GRANT_SHA256',repr(STAGE_UNBOUND),materializer_ops,'separate materializer grant stays UNBOUND')
materializer=set_value(materializer,'COLD_NATIVE_GRANT_SHA256',repr(NATIVE_UNBOUND),materializer_ops,'separate Native grant stays UNBOUND')
memory_keys=value(materializer,'memoryKeys');assert 'estimate_ram_bytes' not in memory_keys
materializer=set_value(materializer,'memoryKeys',repr(memory_keys+['estimate_ram_bytes']),materializer_ops,'approved stricter original canonical RAM alias')
materializer=set_value(materializer,'peers',repr(materializer_peers),materializer_ops,'current complete peer data including full Native preallocation and continuing Root source')
phase_bindings={'sourcePhase':source_bindings['receipt'],'sourceClosure':source_bindings['closure'],'sourceFreeze':source_bindings['freeze']}
materializer=set_value(materializer,'phaseBindings',repr(phase_bindings),materializer_ops,'three complete actual original source/closure/freeze identities')
materializer=set_value(materializer,'pins',repr({'parent':closure['parentStoragePin'],'workspace':closure['storagePin']}),materializer_ops,'exact original433B parent pin and actual460B current source pin')
name_map={
 'shared-documents-core18':'current-core400-r13',
 'shared-documents-core18-preclaim':'current-core400-r13-preclaim-r1',
 'shared-documents-core18-native':'current-core400-r13-native',
 OLD_PREFIX:NEW_PREFIX,
 'run-shared-documents-core18-mac1-cold-r1.py':'run-current-core400-r13-mac1-cold-r1.py',
 'native-spec-shared-documents-core18-cold-r1.json':'native-spec-current-core400-r13-cold-r1.json',
 'root-one-shared-documents-core18-native-allocation-r1.json':NATIVE_GRANT_NAME,
 '.shared-documents-core18-source-stage.lock':'.research-study-core112-source-stage.lock',
 'pinkha-shared-documents-core18-full-package-independent-closure/1':'pinkha-research-study-core112-full-package-independent-closure/1',
 'pinkha-shared-documents-core18-native-source-freeze/1':'pinkha-research-study-core112-native-source-freeze/1',
 'historicalAll23ChildrenClosed':'historicalAllSelectedChildrenClosed',
 'pinkha-shared-documents-core18-final-controller-stage/1':'pinkha-current-core400-r13-final-controller-stage/1',
}
for item in old_files:
 name_map[item['name']]=new_files[old_files.index(item)]['name']
r_data=assignment(materializer,'r').value
agent_nodes=[v for k,v in zip(r_data.keys,r_data.values) if isinstance(k,ast.Constant) and k.value=='agent_id']
assert len(agent_nodes)==1 and ast.literal_eval(agent_nodes[0])=='agent-8af61d3d52e94198b2d2a0e250635bbb'
a,z=offsets(materializer,agent_nodes[0]);materializer=patch(materializer,a,z,repr(ROOT),materializer_ops,'only actual materializer operator identity; original PDF peer identity preserved')
materializer=strings(materializer,name_map,materializer_ops,'current namespace/schema/identity data only')
for old,new,label in [
 ("len(priorPhase['steps'])==23 and priorPhase['sourceCount']==302","len(priorPhase['steps'])==43 and priorPhase['sourceCount']==405",'actual original step count43 and source405'),
 ("priorClosure['sourceInputs']==302 and priorClosure['originalContracts']==6","priorClosure['sourceInputs']==405 and priorClosure['originalContracts']==26",'actual closure405 and26'),
 ("frozen['sourceCount']==302","frozen['sourceCount']==405",'actual frozen source405'),
 ("len(frozen['sourceManifest'])==len(frozen['sourceGitBindings'])==302 and frozen['sourceBytes']==3670768","len(frozen['sourceManifest'])==len(frozen['sourceGitBindings'])==405 and frozen['sourceBytes']==5616978",'complete frozen405 and5616978'),
 ("frozen['originalContractsCount']==len(frozen['originalContracts'])==6","frozen['originalContractsCount']==len(frozen['originalContracts'])==26",'all26 original contracts'),
 ("{'sourceCount':302,'originalContractsCount':6,'priorExcerptFindPointers':4","{'sourceCount':405,'originalContractsCount':26,'priorExcerptFindPointers':4",'before and after custody output counts'),
 ("sourceCount=302,sourceBytes=frozen['sourceBytes']","sourceCount=405,sourceBytes=frozen['sourceBytes']",'final current source count'),
 ("originalContractsCount=6,oldPointersUnchanged","originalContractsCount=26,oldPointersUnchanged",'final original contract count')]:
 materializer=snippet(materializer,old,new,materializer_ops,label)
assert value(materializer,'expectedNames')=={x['name'] for x in new_files}
assert value(materializer,'ROOT_STAGE_GRANT_SHA256')==STAGE_UNBOUND and value(materializer,'COLD_NATIVE_GRANT_SHA256')==NATIVE_UNBOUND
assert value(materializer,'CFG')['allocationSHA']==STAGE_UNBOUND
materializer_chain=chain('materializer/materialize-current-core400-r13-native-controls-r1.py',materializer_old,materializer,materializer_ops,8)
outputs['materializer/materialize-current-core400-r13-native-controls-r1.py']=materializer.encode()
mat_desc=info(O/'materializer/materialize-current-core400-r13-native-controls-r1.py',materializer.encode())
outer_old=(R/'launch-materialize-shared-documents-core18-controls-r1.py').read_text();outer=outer_old;outer_ops=[]
outer=strings(outer,{str(R):str(O/'materializer'),'materialize-shared-documents-core18-native-controls-r1.py':'materialize-current-core400-r13-native-controls-r1.py',
 EXPECTED[str(R/'materialize-shared-documents-core18-native-controls-r1.py')][1]:mat_desc['sha256'],
 '9585573de71ff804c0f8ac39e442761c23e2340a':SOURCE,
 '/Users/m1/builds/pinkha-next-255b921a/shared-documents-core18-native':'/Users/m1/builds/pinkha-next-255b921a/current-core400-r13-native',
 'pinkha-shared-documents-core18-control-stage-transport/1':'pinkha-current-core400-r13-control-stage-transport/1'},outer_ops,'only current materializer namespace/source/hash data')
outer=snippet(outer,'summary["sourceCount"]==302 and summary["sourceBytes"]==3670768','summary["sourceCount"]==405 and summary["sourceBytes"]==5616978',outer_ops,'current full source summary counts')
outer_chain=chain('materializer/launch-materialize-current-core400-r13-controls-r1.py',outer_old,outer,outer_ops,4)
outputs['materializer/launch-materialize-current-core400-r13-controls-r1.py']=outer.encode()
outer_desc=info(O/'materializer/launch-materialize-current-core400-r13-controls-r1.py',outer.encode())
remote_old=(N/'native-transport/current-core400-r13-native-remote-dispatch-r1.py').read_text();remote=remote_old;remote_ops=[]
remote=strings(remote,{EXPECTED[str(N/'native/run-current-core400-r13-mac1-cold-r1.py')][1]:native_desc['sha256'],
 EXPECTED[str(N/'native/native-spec-current-core400-r13-cold-r1.json')][1]:spec_desc['sha256']},remote_ops,'only exact current runner and spec SHA256 coupling')
remote_chain=chain('native-transport/current-core400-r13-native-remote-dispatch-r1.py',remote_old,remote,remote_ops,0)
assert value(remote,'ROOT_REVIEW_SHA256')==NATIVE_UNBOUND
outputs['native-transport/current-core400-r13-native-remote-dispatch-r1.py']=remote.encode()
remote_desc=info(O/'native-transport/current-core400-r13-native-remote-dispatch-r1.py',remote.encode())
native_outer_old=(N/'native-transport/launch-current-core400-r13-native-r1.py').read_text();native_outer=native_outer_old;native_outer_ops=[]
native_outer=strings(native_outer,{str(N/'native-transport'):str(O/'native-transport'),
 EXPECTED[str(N/'native-transport/current-core400-r13-native-remote-dispatch-r1.py')][1]:remote_desc['sha256']},native_outer_ops,'only current original outer BASE and dispatcher hash')
native_outer_chain=chain('native-transport/launch-current-core400-r13-native-r1.py',native_outer_old,native_outer,native_outer_ops,4)
assert value(native_outer,'ROOT_COLD_GRANT_SHA256')==NATIVE_UNBOUND
outputs['native-transport/launch-current-core400-r13-native-r1.py']=native_outer.encode()
invoker_old=(R/'invoke-one-original-shared-documents-core18-control-materialization-r1.py').read_text();invoker=invoker_old;invoker_ops=[]
invoker=strings(invoker,{str(R):str(O/'materializer'),
 'root-one-shared-documents-core18-native-allocation-r1.json':STAGE_GRANT_NAME,
 'launch-materialize-shared-documents-core18-controls-r1.py':'launch-materialize-current-core400-r13-controls-r1.py',
 'pinkha-shared-documents-core18-one-authorized-control-stage-invocation/1':'pinkha-current-core400-r13-one-authorized-control-stage-invocation/1',
 'e0faef382714b76724eb21566033ff842a60e925':'UNBOUND_CURRENT_CORE400_CONTROL_PUBLICATION_R1'},invoker_ops,'only current invocation namespace/authority identity literals')
expected_invoker={
 'materialize-current-core400-r13-native-controls-r1.py':(mat_desc['bytes'],mat_desc['sha256']),
 'launch-materialize-current-core400-r13-controls-r1.py':(outer_desc['bytes'],outer_desc['sha256']),
 STAGE_GRANT_NAME:('UNBOUND','UNBOUND'),NATIVE_GRANT_NAME:('UNBOUND','UNBOUND'),
 'full-safe-control-public-readback-r1.json':('UNBOUND','UNBOUND'),
 'exclusive-source-stage-intent-r1.json':('UNBOUND','UNBOUND')}
invoker=set_value(invoker,'expected',repr(expected_invoker),invoker_ops,'complete original artifact table; two distinct new grants and publication/intent remain UNBOUND')
invoker_chain=chain('materializer/invoke-one-original-current-core400-r13-control-materialization-r1.py',invoker_old,invoker,invoker_ops,0)
outputs['materializer/invoke-one-original-current-core400-r13-control-materialization-r1.py']=invoker.encode()
plan_old=json.loads((R/'original-control-materialization-plan-r1.json').read_bytes())
plan=copy.deepcopy(plan_old)
plan.update(schema='pinkha-original-current-core400-control-materialization-proposal/1',source=SOURCE,sourceFiles=405,sourceBytes=5616978,contracts=26,
 sourceAcceptance=info(T/'source-independent-closure-core400-r13-r1.json'),
 currentRole=inputs_desc,grant={'materializer':STAGE_UNBOUND,'Native':NATIVE_UNBOUND},
 ownRemainderMiB=[2752,2048],ownTotalMiB=[2816,2304])
plan['RootContinuingSourceMiB']=[256,256];plan['PDFSourceMiB']=[160,256];plan['researchSourceMiB']=[64,256]
plan['nativeGrantNotAllocated']=True;plan['all18HistoricalBodiesExact']=True
plan['sourceBindings']=source_bindings;plan['currentInputs']=inputs_desc
plan['newInvokerExpectedTable']='Original fail-closed data table now additionally requires the separate materializer grant and separate Native grant; both UNBOUND.'
plan['fourCanonicalCopiesUnchanged']=True;plan['stricterRAMAliasOnly']='estimate_ram_bytes'
plan['authorMacCalls']=0;plan['authorNativeRuns']=0
outputs['ORIGINAL_NATIVE_MATERIALIZATION_PLAN_R1.json']=encode(plan)
chains=[native_chain,materializer_chain,outer_chain,remote_chain,native_outer_chain,invoker_chain]
assert [x['functionCount'] for x in chains]==[35,8,4,0,4,0]
assert snapshot()==before
private_proof={
 'schema':'pinkha-current-core400-original-native-materializer-whole-inverse/1',
 'atUTC':inputs['atUTC'],'source':SOURCE,'authorAgent':'agent-0db136745c644c7385a477fb533ca4a9',
 'run':'chat-cafe66b7766647a3a98bc61fd1bfee0d','conversation':'conv-255b921ab603498188a57fe1ea49dfdb',
 'task':'1221310996515406','RootSoleOperator':True,'originalNativeGrant':NATIVE_UNBOUND,'originalMaterializerGrant':STAGE_UNBOUND,
 'chains':chains,'specWholeOriginalAndNew':spec_inverse,'originalPlan':plan_old,'newPlan':plan,
 'historicalPayloadDescriptors':historical,'privatePayloadsNotPublic':True,
 'protectedOriginalsBefore':before,'protectedOriginalsAfter':snapshot(),'actualSourceBindings':source_bindings,
 'completeSourceAndClosureFilesRead':True,'strictOriginal405Inputs26Contracts400Methods37Classes':True,
 'authorExecutedOn':'GCP source only','MacCalls':0,'SwiftRuns':0,'NativeRuns':0,'originalControllersExecuted':False,
 'rawForeignPhaseEvidenceUnmodified':True,'originalCanonicalClassifierUnmodified':True,
 'allOriginalLimitsAndLifecycleFunctionsPreserved':True,'noAdmissionOrNativePASSClaim':True}
outputs['private/WHOLE_ORIGINAL_NATIVE_MATERIALIZATION_INVERSE_R1.private.json']=encode(private_proof)
private_desc=info(O/'private/WHOLE_ORIGINAL_NATIVE_MATERIALIZATION_INVERSE_R1.private.json',outputs['private/WHOLE_ORIGINAL_NATIVE_MATERIALIZATION_INVERSE_R1.private.json'])
safe_chains=[]
for x in chains:
 y={k:v for k,v in x.items() if k!='operations'}
 y['operations']=[{k:v for k,v in op.items() if k not in ['old','new']} for op in x['operations']]
 y['operationCount']=len(x['operations']);safe_chains.append(y)
safe={
 'schema':'pinkha-current-core400-safe-original-native-materialization-source-proof/1','atUTC':inputs['atUTC'],
 'source':SOURCE,'sourceBindings':source_bindings,'currentInputs':inputs_desc,'privateWholeInverse':private_desc,
 'chains':safe_chains,'specChangedKeys':sorted(allowed_spec),'historicalPayloadDescriptors':historical,
 'protectedOriginalsBefore':before,'protectedOriginalsAfter':snapshot(),
 'original18PayloadBodiesExact':True,'originalCanonicalCopies':4,'stagedFiles':25,'stagedNodes':28,
 'functions':[35,8,4,0,4,0],'allWholeInversesExact':True,'allFunctionsByteAndASTExact':True,
 'NativeLimitsMiB':[2560,2048],'activeBuildLogicalAndAllocatedLimitMiB':2048,'wholeNativeLimitMiB':2560,
 'sourceStageMiB':[64,256],'materializerReserveIncludesFullNative':True,'RootContinuingSourceMiB':[256,256],
 'materializerSourceSeconds':[150,180,210,240],'nativeSeconds':[1200,1500,1530,1560],'nativeResolveSeconds':180,'nativeTestSeconds':600,
 'OSFloorDiskMiB':4096,'OSFloorRAMMiB':1536,'stricterAdditionalMemoryKey':'estimate_ram_bytes',
 'originalCanonicalAndLivePeerMaxMatchingUnchanged':True,'newGrants':{'materializer':STAGE_UNBOUND,'Native':NATIVE_UNBOUND},
 'sourceAndTerminalConsumedNoReplay':True,'oldNativeConsumedGrantNeverReused':True,
 'SourceOnlyAuthor':True,'MacCalls':0,'NativeRuns':0,'RootIndependentReviewRequired':True,
 'limitations':'Original materializer contains private historical payload bodies and must stay private; safe source proof is not an admission, runtime result or Native/product acceptance.'}
outputs['SAFE_ORIGINAL_NATIVE_MATERIALIZATION_SOURCE_PROOF_R1.json']=encode(safe)
# Create only the one new isolated namespace after every derivation, whole inverse and function check passed.
O.mkdir(mode=0o700)
for rel,raw in outputs.items():
 p=O/rel;p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
 with p.open('xb') as f:f.write(raw)
 p.chmod(0o600)
 assert p.read_bytes()==raw
assert snapshot()==before
receipt={
 'schema':'pinkha-current-core400-original-native-materialization-author-receipt/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'source':SOURCE,'outputs':[info(O/rel) for rel in outputs],'functionCounts':[35,8,4,0,4,0],
 'operationCounts':[len(x['operations']) for x in chains],'protectedOriginalCount':len(before),
 'fullBodiesReadBack':True,'allWholeInversesExact':True,'allFunctionBodiesByteAndASTExact':True,
 'sourceBindings':source_bindings,'materializerAndNativeGrantsRemainUNBOUND':True,
 'authorGCPOnly':True,'MacCalls':0,'SwiftRuns':0,'NativeRuns':0,'originalControllersExecuted':False,
 'RootSoleBinderAndOperator':True,'RootIndependentReviewRequired':True}
p=O/'ACTUAL_ORIGINAL_NATIVE_MATERIALIZATION_AUTHOR_RECEIPT_R1.json';raw=encode(receipt)
with p.open('xb') as f:f.write(raw)
p.chmod(0o600);receipt_desc=info(p)
readback={'schema':'pinkha-current-core400-original-native-materialization-complete-readback/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'files':receipt['outputs']+[receipt_desc],'allCompleteBodiesExact':True,'MacCalls':0,'NativeRuns':0}
for x in readback['files']:assert info(pathlib.Path(x['path']))==x
p=O/'COMPLETE_ORIGINAL_NATIVE_MATERIALIZATION_SOURCE_READBACK_R1.json';raw=encode(readback)
with p.open('xb') as f:f.write(raw)
p.chmod(0o600)
print(json.dumps({'namespace':str(O),'receipt':receipt_desc,'readback':info(p),'safeProof':info(O/'SAFE_ORIGINAL_NATIVE_MATERIALIZATION_SOURCE_PROOF_R1.json'),
 'privateWholeInverse':private_desc,'controls':[info(O/x) for x in outputs if x.endswith('.py') or x.startswith('native/')],
 'functionCounts':receipt['functionCounts'],'operationCounts':receipt['operationCounts'],'sourceBindings':source_bindings,
 'peerSums':{k:inputs[k] for k in ['nativePeerDiskBytes','nativePeerRAMBytes','materializerPeerDiskBytes','materializerPeerRAMBytes']},
 'grants':'UNBOUND','MacCalls':0,'NativeRuns':0}))
