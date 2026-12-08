import pathlib,json,ast,hashlib,tempfile,re,datetime
P=pathlib.Path
N=P('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1')
proof=json.loads((N/'complete-original-retained-bookmark15-source-freeze-r1.json').read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def fs(s):
 ls=s.splitlines(keepends=True)
 return {n.name:''.join(ls[n.lineno-1:n.end_lineno]) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
for x in proof['allProtectedOriginalBodies']+proof['outputs']:
 b=P(x['path']).read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256']
checks=[]
for profile in proof['profiles']:
 d=P(profile['sourceRoot']);o=P(profile['outerRoot'])
 spec=json.loads((d/'native-spec.json').read_bytes());alloc=json.loads((o/'root-allocation.template.json').read_bytes());launch=json.loads((o/'launch-spec.template.json').read_bytes())
 controller=(d/'run_original_revision_bookmarks.py').read_text(); funcs=fs(controller)
 assert spec['controllerSHA256']==sha(controller.encode())==alloc['controllerSHA256']==launch['controllerSHA256']
 assert (o/'native-spec.json').read_bytes()==(d/'native-spec.json').read_bytes()
 for key,name in [('supervisorSHA256','remote_supervisor.py'),('bootstrapSHA256','control_bootstrap.py'),('cancelReaderSHA256','cancel_native.py'),('closureReaderSHA256','read_native_closure.py'),('launcherSHA256','gcp_launcher.template.py')]:
  assert launch[key]==sha((o/name).read_bytes())
 for name in ['remote_supervisor.py','control_bootstrap.py','gcp_launcher.template.py']:
  body=(o/name).read_text();assert spec['controllerSHA256'] in body
 assert not alloc['authorized'] and launch['status']=='SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT'
 assert not (o/'root-allocation.json').exists() and not (o/'launch-spec.json').exists()
 assert all(x in funcs for x in ['stop_owned','reap_owned','command','capacity','protected_original_route_snapshot'])
 assert 'p.wait(' not in controller and 'p.poll(' not in controller
 assert 'command("original-native15",native_args,180)' in funcs['execute_baseline']
 assert '--jobs","2","--filter","PinkhaRevisionBookmarksTests"' in funcs['execute_baseline']
 assert '"--skip"' not in controller
 assert spec['methods']==15 and spec['wholeComponentFiles']==5
 manifest=json.loads((d/'inputs/original-component.json').read_bytes())
 assert spec['componentManifestSHA256']==sha((d/'inputs/original-component.json').read_bytes())
 assert len(manifest['files'])==5 and len(spec['inputs'])==23
 fixture_row=next(x for x in manifest['files'] if x['relative'].startswith('Tests/'))
 fixture=(d/'inputs/original-blobs'/fixture_row['sha']).read_bytes()
 assert sha(fixture)=='e0534d54b4df839cbbdaa00e79d7b2c1f3e1387cc58f9c5dcca07a8f960f4f2f'
 names=re.findall(r'(?m)^\s*func (test[A-Za-z0-9_]+)\(',fixture.decode());assert len(names)==len(set(names))==15
 # Only the result parser is evaluated with retained whole fixture/raw text.
 # No controller top level, process helper, Swift or Mac function is executed.
 with tempfile.TemporaryDirectory(prefix='bookmark15-parser-') as td:
  tmp=P(td);results={}
  ns={'MIB':1024**2,'re':re,'regular':lambda p:fixture,'package':tmp,'phase':tmp,'r':{},'put':lambda p,v:results.update({str(p):v}),'save':lambda:None}
  exec(compile(funcs['actual_cases'],'original-bookmark15-actual-cases-function','exec'),ns)
  def text_for(selected,fail=(),skip=()):
   lines=["Test Suite 'PinkhaRevisionBookmarksTests' started at retained-control."]
   for name in selected:
    lines.append("Test Case '-[PinkhaKitTests.PinkhaRevisionBookmarksTests "+name+"]' started.")
    state='failed' if name in fail else 'skipped' if name in skip else 'passed'
    lines.append("Test Case '-[PinkhaKitTests.PinkhaRevisionBookmarksTests "+name+"]' "+state+" (0.001 seconds).")
   lines.append(" Executed "+str(len(selected))+" tests, with "+str(len(fail))+" failures (0 unexpected) in 0.001 (0.002) seconds")
   return '\n'.join(lines)+'\n'
  complete=text_for(names); cases=[
   ('full15pass',complete,0,True,True),
   ('full15actual-failure-shape',text_for(names,fail=[names[0]]),1,False,True),
   ('skipped-original-method',text_for(names,skip=[names[0]]),0,False,True),
   ('missing-original-method',text_for(names[1:]),0,False,False),
   ('duplicate-terminal',complete+"Test Case '-[PinkhaKitTests.PinkhaRevisionBookmarksTests "+names[0]+"]' passed (0.001 seconds).\n",0,False,False),
   ('unexpected-method',complete+"Test Case '-[PinkhaKitTests.PinkhaRevisionBookmarksTests testUnselected]' started.\n",0,False,False),
   ('missing-suite-summary','\n'.join(complete.splitlines()[:-1]),0,False,False),
   ('nonzero-exit-with-passing-events',complete,65,False,True)]
  old=N.parent/'native-component-source-r1/original-aa2bc66d'
  cases += [('actual-historical-baseline2', (old/'baseline.log').read_text(),1,False,False),('actual-historical-final2',(old/'final.log').read_text(),0,False,False)]
  rows=[]
  for i,(label,text,code,expect_pass,expect_complete) in enumerate(cases):
   out=tmp/(str(i)+'.stdout');err=tmp/(str(i)+'.stderr');out.write_text(text);err.write_bytes(b'')
   value=ns['actual_cases'](out,err,code)
   assert value['nativeAcceptance']==expect_pass,(label,value)
   assert value['complete15']==expect_complete,(label,value)
   rows.append({'label':label,'inputBytes':len(text.encode()),'inputSHA256':sha(text.encode()),'rawExit':code,'nativeAcceptance':value['nativeAcceptance'],'complete15':value['complete15'],'started':value['started'],'passed':value['passed'],'failed':value['failed'],'skipped':value['skipped'],'origin':'actual retained historical output' if label.startswith('actual-historical') else 'GCP synthetic parser control, not Native'})
 checks.append({'profile':profile['cohort'],'bindingsExact':True,'allActualOutputsAbsent':True,'parserFunctionSHA256':sha(funcs['actual_cases'].encode()),'parserControls':rows})
p=N/'gcp-complete-source-binding-and-parser-controls-r1.json';assert not p.exists()
v={'schema':'pinkha.bookmark15-source-binding-and-parser-controls/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'freezeSHA256':sha((N/'complete-original-retained-bookmark15-source-freeze-r1.json').read_bytes()),'profiles':checks,'protectedBodiesStable':len(proof['allProtectedOriginalBodies']),'outputBodiesStable':len(proof['outputs']),'actualNativeRuns':0,'actualMacActions':0,'syntheticResultsAreNotProductTestResults':True}
p.write_text(json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print(json.dumps({'proof':{'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())},'profiles':[{ 'cohort':x['profile'],'controls':len(x['parserControls']),'allExpected':True} for x in checks],'nativeRuns':0}))
