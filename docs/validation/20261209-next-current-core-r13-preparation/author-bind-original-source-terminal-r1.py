import ast,datetime,hashlib,json,pathlib,resource
resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2))
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'native-capacity-evidence-r3/current-core-original-native-successor-r1'
S=D/'cohort-base/source-terminal'
R=B/'root-current-core400-source-bound-r1'
O=D/'source-terminal-bound-r1'
SOURCE='45c5465f0ff3292ab1e3f5aaab100981d2825133'
EXPECTED={
 str(S/'source-independent-read-core400-r13-r1.py'):(7393,'3b64b956f5d138f6051a77cf3bf25be66a85879a86574eb911ec49f1e88e3f60'),
 str(S/'launch-source-independent-read-core400-r13-r1.py'):(8416,'6dd16c084db8a3b51ce838406a1f984e734e32b7037f76a5c195f4b7f5f919de'),
 str(R/'source-full-package-freeze-core400-r13-r1-transport.json'):(2738,'031ad4b119954cf9cc06f33572c6554ae027e375104e9f2ac69cf521c9085f17'),
 str(R/'native-source-freeze-r1.json'):(272169,'61e1d1e14f3f59eb121c78f7e5942f93b1f4d225c36543ce176483dd6bd0cd1c'),
 str(R/'ROOT_ONE_USE_SOURCE_GRANT_R1.json'):(12168,'7e1d885ba4fb4092f4de82483fa80cdc277a75a1e187034a6fbe7b0f3bc1bb61'),
 str(R/'source-full-package-freeze-core400-r13-r1.py'):(115561,'35082b37fd5880db0c42bc7ccb04d14740a161af37578853cdbeb31c912aa1ec'),
 str(R/'launch-source-full-package-freeze-core400-r13-r1.py'):(5766,'00667b9e4a68f65789c5086d26480c3003cee70cbe565e274c246057a6f90778'),
 str(R/'source-full-package-freeze-core400-r13-r1-stdout.bin'):(363785,'d7f5bf19f994c600bb29d641cbbb47f84721b49ea2e0966e6c1398293aa0ecbd'),
 str(D/'current-forecast-r1/native/run-current-core400-r13-mac1-cold-r1.py'):(159116,'8f44a59abc4350f0fa6ac309005968fd267e8b2552b5c370582715c0c2220c2b'),
 str(D/'current-forecast-r1/native/native-spec-current-core400-r13-cold-r1.json'):(228819,'2f986818ef9fb658b516163604a44e1e3167a27eafc6cd3b52a515091371be77'),
}
def digest(raw):return hashlib.sha256(raw).hexdigest()
def descriptor(p):
 raw=p.read_bytes()
 return {'path':str(p),'bytes':len(raw),'sha256':digest(raw),'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def snapshot():
 result=[]
 for path,(size,sha) in EXPECTED.items():
  p=pathlib.Path(path);assert p.is_file() and not p.is_symlink()
  x=descriptor(p);assert x['bytes']==size and x['sha256']==sha,(path,x)
  result.append(x)
 return result
def assignment(text,name):
 nodes=[n for n in ast.parse(text).body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name]
 assert len(nodes)==1
 return nodes[0]
def function_bodies(text):
 tree=ast.parse(text)
 return [{'name':n.name,'source':ast.get_source_segment(text,n),'ast':ast.dump(n,include_attributes=False)} for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
def replace_one(text,old,new,operations,label):
 assert old!=new and text.count(old)==1,(label,text.count(old))
 operations.append({'label':label,'old':old,'new':new,'count':1})
 return text.replace(old,new,1)
def reverse_chain(text,operations):
 for op in reversed(operations):
  assert text.count(op['new'])==1,op['label']
  text=text.replace(op['new'],op['old'],1)
 return text
def write_json(path,value):
 raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
 with path.open('xb') as f:f.write(raw)
 return descriptor(path)
before=snapshot()
assert not O.exists(),'Owned new namespace must be absent; no replay'
t=json.loads((R/'source-full-package-freeze-core400-r13-r1-transport.json').read_bytes())
g=json.loads((R/'ROOT_ONE_USE_SOURCE_GRANT_R1.json').read_bytes())
f=json.loads((R/'native-source-freeze-r1.json').read_bytes())
assert t['state']=='closed' and t['exitCode']==0 and t['transportClosure']['verified']
assert t['transportClosure']['reaped'] and t['transportClosure']['pidState']==t['transportClosure']['groupState']=='ESRCH'
assert t['source']==g['source']==f['source']==SOURCE
assert g['operator']=='agent-47d24eb4e77347f6a89ad79ed46edd17' and g['task']=='1221310996515406'
assert g['sourceOnly'] is True and g['nativeAllocated'] is False
q=t['remoteSummary']
assert q['status']=='SOURCE_PREPARED' and q['sourcePrepared'] and q['allOwnedChildrenClosed']
assert q['nativeDispatched'] is False and q['cacheReadOrMutation'] is False and q['error'] is None
assert q['controllerPID']==q['controllerPGID']==70493 and q['children']==43
assert q['receiptBytes']==3016963 and q['receiptSHA256']=='cc2582314985927040050393a48397712a12dea8ab239eb2aefa7b46c9861274'
assert q['sourceCount']==f['sourceCount']==405 and q['sourceBytes']==f['sourceBytes']==5616978
assert f['originalContractsCount']==len(f['originalContracts'])==26 and len(f['sourceGitBindings'])==405
assert f['native']==0 and f['sourceOnly'] is True
assert t['frozenSource']['sha256']==EXPECTED[str(R/'native-source-freeze-r1.json')][1]
bindings={
 'sourceReceiptSHA256':q['receiptSHA256'],'sourceReceiptBytes':q['receiptBytes'],
 'sourceFreezeSHA256':t['frozenSource']['sha256'],
 'sourceControllerPID':q['controllerPID'],'sourceControllerPGID':q['controllerPGID'],
 'children':q['children'],'numericObservations':q['children']+1,
 'sourceStageGrantSHA256':EXPECTED[str(R/'ROOT_ONE_USE_SOURCE_GRANT_R1.json')][1],
}
assert len(bindings)==8 and bindings['numericObservations']==44
old_reader=(S/'source-independent-read-core400-r13-r1.py').read_text()
old_outer=(S/'launch-source-independent-read-core400-r13-r1.py').read_text()
reader_ops=[];outer_ops=[]
for old in [old_reader,old_outer]:
 v=ast.literal_eval(assignment(old,'SOURCE_READ_BINDINGS').value)
 assert set(v)==set(bindings) and all(x=='UNBOUND' for x in v.values())
old_value=ast.get_source_segment(old_reader,assignment(old_reader,'SOURCE_READ_BINDINGS').value)
reader=replace_one(old_reader,old_value,repr(bindings),reader_ops,'only eight original reader data bindings')
reader_sha=digest(reader.encode())
old_value=ast.get_source_segment(old_outer,assignment(old_outer,'SOURCE_READ_BINDINGS').value)
outer=replace_one(old_outer,old_value,repr(bindings),outer_ops,'same eight original outer data bindings')
outer=replace_one(outer,repr(str(S)),repr(str(O)),outer_ops,'only owned outer BASE namespace')
outer=replace_one(outer,EXPECTED[str(S/'source-independent-read-core400-r13-r1.py')][1],reader_sha,outer_ops,'only complete reader SHA256 coupling')
chains=[]
for name,old,new,ops,expected_functions in [
 ('source-independent-read-core400-r13-r1.py',old_reader,reader,reader_ops,2),
 ('launch-source-independent-read-core400-r13-r1.py',old_outer,outer,outer_ops,4)]:
 assert reverse_chain(new,ops)==old
 assert function_bodies(old)==function_bodies(new)
 assert len(function_bodies(new))==expected_functions
 old_tree=ast.parse(old);new_tree=ast.parse(new)
 assignment_node=assignment(new,'SOURCE_READ_BINDINGS')
 assert ast.literal_eval(assignment_node.value)==bindings
 assert 'UNBOUND' not in json.dumps(bindings)
 chains.append({'name':name,'before':{'bytes':len(old.encode()),'sha256':digest(old.encode())},
 'after':{'bytes':len(new.encode()),'sha256':digest(new.encode())},'operations':ops,
 'wholeInverseExact':True,'allFunctionBodiesAndASTExact':True,'functions':expected_functions,
 'otherBytesChanged':False,'syntaxParsedOnly':True})
# This process authors source; neither original remote reader nor launcher is imported/executed.
O.mkdir(mode=0o700)
for name,body in [('source-independent-read-core400-r13-r1.py',reader),('launch-source-independent-read-core400-r13-r1.py',outer)]:
 with (O/name).open('xb') as h:h.write(body.encode())
assert snapshot()==before
proof={
 'schema':'pinkha-current-core400-original-terminal-eight-binding-inverse/1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'authorAgent':'agent-0db136745c644c7385a477fb533ca4a9',
 'run':'chat-cafe66b7766647a3a98bc61fd1bfee0d','conversation':'conv-255b921ab603498188a57fe1ea49dfdb',
 'task':'1221310996515406','source':SOURCE,'sourcePublication':'2fc54ade41d28cb3702465545803c7be5affca03',
 'operator':'agent-47d24eb4e77347f6a89ad79ed46edd17',
 'authorization':'Root positive delegation after actual original Source400 preparation: bind original terminal exact eight actual values and original launcher only; Root independently reviews and invokes once.',
 'actualBindings':bindings,'chains':chains,'protectedOriginalsBefore':before,'protectedOriginalsAfter':snapshot(),
 'actualOriginalTransport':t,
 'actualReceiptCustody':'Receipt identity/size/controller/count are bound from complete original natural-zero source transport. Full original receipt remains on Mac and must be read and copied by this unchanged original terminal; no current physical-absence claim is made by this GCP author.',
 'grantSemantics':'sourceStageGrantSHA256 is provenance for the already-consumed source invocation, not a new Source or Native grant. Root positive terminal delegation is separate. Original receipt exclusive creation prevents a terminal replay.',
 'preserved':{'sourceInputs':405,'sourceBytes':5616978,'originalContracts':26,'methods':400,'classes':37,
 'remoteSeconds':150,'outerWaitSeconds':180,'outerAlarmSeconds':210,'sourceBudgetDiskBytes':67108864,'sourceBudgetRAMBytes':268435456,
 'losslessReceiptBoundedGzip':True,'allAssertionsAndSourceCustodyChecks':True,'allNumericObservationsStillRequired':44,
 'locks':['.research-native.lock','.research-study-core112-source-stage.lock'],'everyNativeBindingStillUNBOUND':True},
 'MacCalls':0,'SwiftRuns':0,'NativeRuns':0,'originalReaderExecuted':False,'originalLauncherExecuted':False,
 'RootReviewRequired':True,'proofIsNotNativeOrProductAcceptance':True,
}
pr=write_json(O/'WHOLE_ORIGINAL_TERMINAL_BINDING_INVERSE_R1.json',proof)
receipt={
 'schema':'pinkha-current-core400-original-terminal-author-receipt/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'source':SOURCE,'outputs':[descriptor(O/x) for x in ['source-independent-read-core400-r13-r1.py','launch-source-independent-read-core400-r13-r1.py']]+[pr],
 'actualBindings':bindings,'functionCounts':[2,4],'operationCounts':[1,3],'protectedOriginalCount':len(before),
 'wholeInverseExact':True,'protectedOriginalsUnchanged':True,'authorExecutedOn':'authorized GCP only',
 'RootOperatorCommandAfterIndependentReview':'sudo -n python3 '+str(O/'launch-source-independent-read-core400-r13-r1.py'),
 'RootSoleOperator':True,'originalControllersExecuted':False,'MacCalls':0,'SwiftRuns':0,'NativeRuns':0,
}
rr=write_json(O/'ACTUAL_ORIGINAL_TERMINAL_AUTHOR_RECEIPT_R1.json',receipt)
readback=[]
for x in receipt['outputs']+[rr]:
 p=pathlib.Path(x['path']);assert descriptor(p)==x;readback.append(x)
fr=write_json(O/'COMPLETE_TERMINAL_SOURCE_READBACK_R1.json',{'schema':'pinkha-terminal-complete-source-readback/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':readback,'fullBodiesRead':True,'allExact':True,'MacCalls':0,'NativeRuns':0})
assert snapshot()==before
print(json.dumps({'outputs':receipt['outputs'],'receipt':rr,'readback':fr,'bindings':bindings,'operationCounts':[1,3],'functions':[2,4],'MacCalls':0,'NativeRuns':0}))
