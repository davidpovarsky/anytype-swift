import ast,base64,datetime,difflib,hashlib,json,os,pathlib,stat,time,traceback
P=pathlib.Path
B=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'export-document-filename-core12-full-custody-r1'
N=B/'export-document-filename-core12-native-bound-r1'
PF=N/'postflight-r1'; R=PF/'readback'
C=B/'export-document-filename-core12-launch-copy-r1'; PC=C/'postflight-r1'
ST=B/'export-document-filename-core12-source-stage-bound-r1'
OLD=B/'pdf-hebrew-punctuation-baseline-full-seal-r2'
def sha(b):return hashlib.sha256(b).hexdigest()
def info(path):
 b=path.read_bytes();return {'path':str(path),'bytes':len(b),'sha256':sha(b)}
def exact(path,digest):
 b=path.read_bytes();assert sha(b)==digest,(str(path),sha(b),digest);return b
parent=exact(OLD/'hebrew-punctuation-baseline-full-seal-r2.py','69783d4f4838344a11a108cf819b3b44ebb168a120c5bee1794adb217d1efe06').decode()
parentssh=exact(OLD/'hebrew-punctuation-baseline-full-seal-r2-ssh.py','5abeb191b2a17776bd429b42d2d2f3116c2f8ebe72834ce3d8a37bbd41e75b2b').decode()
observer=exact(PF/'document-filename-core12-native-independent-r1.py','f4e863c2dba9a1a6538377f010b14a95540d69ccd482828625f5fe4ec9de6522').decode()
specraw=exact(R/'spec.json','006fc8a81e93e8673701a17720173683c6c6bda73f5be437c81c1de0ce64b380');spec=json.loads(specraw)
native=json.loads(exact(R/'result-controller.json','8d73537154610b4441a85af26391d91dde9f6e04b020c36963a7086a5736c586'))
actual=json.loads(exact(PF/'actual-core12-full-raw-and-gcp-closure-r1.json','fba9eb74b7c853e3d850d68977083915b6228c7776a9d8271f86427779c66aa6'))
exact(R/'independent-closure.json','b26b786daf3b59ef32370e0dc1c3572689a5a46bf2f19e0c6be56d772d0af614')
exact(PC/'document-filename-core12-launch-copy-r1-raw-receipt.json','b2ab20614dbaa2af89107ab82433607cb1698aeca5d1005954dfb68de9408bfb')
exact(PC/'document-filename-core12-launch-copy-r1-independent-closure.json','da9c7f4659c58ff02caa9db719647c337aec6a0aecdf6b6dceb3ea6f03a1da3a')
assert actual['sourceCount']==300 and actual['dependencyCount']==417 and actual['referenceCount']==71
assert native['nativeAcceptance'] is True and native['artifactFiles']=={}
def defs(s):
 return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
originaldefs=defs(parent);observeddefs=defs(observer)
code=parent;ops=[]
def replace(old,new,label):
 global code
 assert old!=new and code.count(old)==1,(label,code.count(old))
 position=code.index(old);before=sha(code.encode());code=code[:position]+new+code[position+len(old):]
 ops.append({'label':label,'position':position,'old':old,'new':new,'beforeSHA256':before,'afterSHA256':sha(code.encode())})
replace('# Complete actual original punctuation baseline2 failure custody; no native, source, ref or cache mutation.','# Complete actual original whole-PinkhaKit filename Core12 custody; no native, source, ref or cache mutation.','scope comment')
replace("REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/hebrew-punctuation-baseline')","REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/document-filename-core12')",'actual repository')
replace("BRANCH='codex/chatgpt-wave15-next-pdf-hebrew-punctuation-baseline-20261207'","BRANCH='codex/chatgpt-wave15-next-export-document-filename-core12-source-20261207'",'actual branch')
replace("OLD='546644d4984b371a4fe528d1060e59468e67bf81'","OLD='0852e47bc5894c28f8281c649c5c26557c207762'",'actual source')
replace("NEW='cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011'","NEW='83eac610282470663ef9ae493070ee4576f07d49'",'current qualified Root')
replace("OUT=BASE/'coordination/hebrew-punctuation-baseline-r1-full-seal-result.json'","OUT=BASE/'coordination/document-filename-core12-r1-full-seal-result.json'",'new receipt')
replace("WORK=BASE/'hebrew-punctuation-baseline-r1';META=BASE/'hebrew-punctuation-baseline-r1-custody';DELIVERY=BASE/'delivery'","WORK=BASE/'document-filename-core12-r1';META=BASE/'document-filename-core12-r1-custody';DELIVERY=BASE/'delivery'",'current phase and new custody')
replace("PACKET=DELIVERY/'pinkha-pdf-hebrew-punctuation-baseline-r1-20261207.tar.gz'","PACKET=DELIVERY/'pinkha-document-filename-core12-r1-20261207.tar.gz'",'new packet')
replace("MANIFEST=DELIVERY/'pinkha-pdf-hebrew-punctuation-baseline-r1-manifest.json'","MANIFEST=DELIVERY/'pinkha-document-filename-core12-r1-manifest.json'",'new manifest')
replace("LEASE=P('/Users/m1/.local/state/mac-storage/leases/pinkha-next-pdf-255b921a-hebrew-punctuation-baseline-r1-custody.json')","LEASE=P('/Users/m1/.local/state/mac-storage/leases/pinkha-next-pdf-255b921a-document-filename-core12-r1-custody.json')",'new finite custody lease')
replace("'schema':'pinkha-hebrew-punctuation-baseline-full-seal/1'","'schema':'pinkha-document-filename-core12-full-seal/1'",'result schema')
replace("'publicControls':'4d9aed83a542b1348a6dcc49b4dc5738f78c3094'","'publicControls':'c79f840ed52e7baeb160f4f4aa20af30bee52146'",'actual bound controls publication')
replace("'originalReferenceCaptureOnly':False,'baselineObservationOnly':True,'productAcceptance':'NOT_ASSERTED'","'originalReferenceCaptureOnly':False,'baselineObservationOnly':False,'validationScope':'CORE_FILENAME_HELPER12_ONLY','app2Status':'NOT_RUN','adapterAndPayloadAcceptance':'NOT_ASSERTED','productAcceptance':'NOT_ASSERTED'",'narrow current scope')
for name in ['source_binding','snapshots','observed_methods']:
 replace(originaldefs[name],observeddefs[name],'exact executed f4e '+name)
closure=originaldefs['native_closure']
pairs=[
 ("hebrew-punctuation-baseline-r1-outer.json","document-filename-core12-r1-outer.json"),
 ("ea97bddfc83efbfcb996330e5a652bdd048c41b61c737a07adfc54931e7fdb24","a0630749f55ed292d8d657888f31d807c75954aba23e5e07192045453080ff46"),
 ("out['exitCode']==1","out['exitCode']==0"),
 ("hebrew-punctuation-baseline-r1-independent-closure.json","document-filename-core12-r1-independent-closure.json"),
 ("44796e4b21e35be9a97a2ce65e076026016b6296e31b9a40bce7c9d8c87bd1a4","b26b786daf3b59ef32370e0dc1c3572689a5a46bf2f19e0c6be56d772d0af614"),
 ("ACTUAL_BASELINE_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED","ACTUAL_CORE12_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED"),
 ("pinkha-next-pdf-255b921a-hebrew-punctuation-baseline-r1-launch.json","pinkha-next-pdf-255b921a-document-filename-core12-r1-launch.json"),
 ("ba3d8f779a65bd5827139bf39857acd1e75c46c4f8e274914903d992417fffc4","57c154d924c4606f576ebac27c64fee8d4841a0b24a6903288cda1c17ff160a5"),
 ("v['exit']==1","v['exit']==0")]
for old,new in pairs:assert closure.count(old)==1;closure=closure.replace(old,new)
replace(originaldefs['native_closure'],closure,'same owned-closure reader actual Core12 binding')
replace("def punctuation_case_records():","def punctuation_case_records(root):\n WORK=P(root)",'retain exact old punctuation case checker with explicit historical root')
productblock=observer[observer.index(' productSources={}\n'):observer.index(" proof['productSourceBindings']=productSources\n")]
productfn='def product_binding():\n'+productblock+' return productSources'
extra=observeddefs['retain']+'\n\n'+observeddefs['retained_punctuation_binding']+'\n\n'+productfn
replace("\ntry:\n assert fs(P('/Users/m1/AGENTS.md'))",'\n'+extra+"\n\ntry:\n assert fs(P('/Users/m1/AGENTS.md'))",'add exact current retained-history and product bindings')
replace("specpath=BASE/'hebrew-punctuation-baseline-r1-spec.json';spec=j(specpath,'b7226436835e84b2eb395d4ee82a75bf3271fe4d88a9afe0d8dba0b676954517')","specpath=BASE/'document-filename-core12-r1-spec.json';spec=j(specpath,'006fc8a81e93e8673701a17720173683c6c6bda73f5be437c81c1de0ce64b380')",'actual immutable native spec')
replace("'grantSHA256':'0d1244798f883df4ffde0dc83073e9fdd7c3bec74eba8315fe265bb2d281acb0'","'grantSHA256':'10ee3038bcb7e3aad091ef6318f74353ac1030cb5bd63fcbd6b89901b68231b9'",'actual still-held native grant')
replace("'schema':'pinkha-hebrew-punctuation-custody-phase/1'","'schema':'pinkha-document-filename-core12-custody-phase/1'",'new finite phase schema')
replace("native=j(WORK/'result-controller.json','f3b5c9507fcb3758751d7939e2dbab53cc83bf3303f78da6c29c54346c165000')","native=j(WORK/'result-controller.json','8d73537154610b4441a85af26391d91dde9f6e04b020c36963a7086a5736c586')",'actual current receipt')
oldguard=""" assert native['source']==OLD and native['resolveExit']==0 and native['testExit']==native['controllerOutcomeExit']==native['rawOutcomeExit']==1 and native['nativeAcceptance'] is False
 assert native['baselineObservationOnly'] is True and native['punctuationFixtureSHA256']==spec['punctuationFixtureSHA256']=='d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21'
 assert native['cancellationSignal'] is None and native['originalReferenceCaptureOnly'] is False and native['productAcceptance']=='NOT_ASSERTED'
 assert native['expectedMethods']==spec['methods'] and len(spec['methods'])==2 and spec['classes']==['PinkhaPDFHebrewPunctuationTests']"""
newguard=""" assert native['source']==OLD and native['resolveExit']==0 and native['testExit']==native['controllerOutcomeExit']==native['rawOutcomeExit']==0 and native['nativeAcceptance'] is True
 assert native['phase']==spec['phase']=='document-filename-core12-r1' and native['repository']==spec['repository']==str(REPO)
 assert native['controllerSHA256']=='e412e3fb156246cb4ce6aa555476d7b8432fd5ce9003ee4298a766d3ba28b4fc'
 assert native['baselineObservationOnly'] is False and native['validationScope']=='CORE_FILENAME_HELPER12_ONLY'
 assert native['app2Status']=='NOT_RUN' and native['adapterAndPayloadAcceptance']=='NOT_ASSERTED'
 assert native['filenameHelperSHA256']==spec['filenameHelperSHA256']=='25eb6d1a9dbf99e17579dabcdcd96db9285978f3af4ef3a36a56b083f2c67fef'
 assert native['filenameFixtureSHA256']==spec['filenameFixtureSHA256']=='9c3ff37f85da400e4aff94315c76e1dfe5284d93bb32a9634ecf69ec83221af8'
 assert native['cancellationSignal'] is None and native['originalReferenceCaptureOnly'] is False and native['productAcceptance']=='NOT_ASSERTED'
 assert native['retainedPunctuationStable'] is True
 assert native['expectedMethods']==spec['methods'] and len(spec['methods'])==12 and spec['classes']==['PinkhaDocumentExportFileNameTests']"""
replace(oldguard,newguard,'actual Core12 success scope and original producer predicates')
replace("retainedProof=j(BASE/'coordination/hebrew-punctuation-baseline-r1-independent-closure.json','44796e4b21e35be9a97a2ce65e076026016b6296e31b9a40bce7c9d8c87bd1a4')","retainedProof=j(BASE/'coordination/document-filename-core12-r1-independent-closure.json','b26b786daf3b59ef32370e0dc1c3572689a5a46bf2f19e0c6be56d772d0af614')",'actual full snapshot proof')
replace("native['inputCount']==len(source)==297","native['inputCount']==len(source)==300",'actual whole package count')
replace("binary=j(WORK/'binary-manifest.json','33ffdaa18d009b2d57c8e3e8460a7176c579e7fb09376c90e2fd9a3c544eb722')","binary=j(WORK/'binary-manifest.json','17edb049f52ff47c7d1111d5e52e0573908b1d9e220e2b930ece807d12f65a54')",'actual current live and sealed38')
oldmethods=parent[parent.index("  assert methods"):] if False else parent[parent.index(" assert methods['allTwoMethodsPassed']"):parent.index(" oracleInput=spec['originalNumberedOracle']")]
newmethods=""" assert methods['allTwelveMethodsPassed'] is True and methods['counts']=={'started':12,'passed':12,'failed':0}
 assert methods['log']['bytes']==10833 and methods['log']['sha256']=='2a148d01fb1c7a6f662e323ff24bc89f6e7ac69c35a20189d9b9c264fd7d72cc'
 assert methods['rawCaseSummaries']==[['12','0','0']]*3 and methods['failureLines']==[]
 retainedPunctuation=retained_punctuation_binding(native)
 cases=punctuation_case_records(P(spec['previous']['receipt']).parent)
 assert retainedPunctuation['actualMethods']==2 and retainedPunctuation['assertionFailures']==20 and retainedPunctuation['artifactCount']==82
 productSources=product_binding()
 artifacts=regular_map(WORK/'artifacts');assert artifacts==native['artifactFiles']=={}
"""
replace(oldmethods,newmethods,'current12 log and zero-artifact helper scope; keep old40/20/82 separate')
replace("for key in ['previous','retainedOriginalReference','retainedOriginalNumberedBaseline']:","for key in ['previous','retainedNumberedCandidate','retainedOriginalReference','retainedOriginalNumberedBaseline']:",'all four preserved historical bundles')
replace("  if key=='previous':\n   assert prior['source']=='dd3724011258f5a8a748fee179ef511d71ecee02'","  if key=='previous':\n   assert prior['source']=='546644d4984b371a4fe528d1060e59468e67bf81' and value['nativeAcceptance'] is False\n   assert value['passedMethods']==[] and len(value['failedMethods'])==2 and value['nativeCaseSummaries']==[['2','20','0']]*3\n   assert regular_map(P(prior['artifacts']))==value['artifactFiles']==retainedPunctuation['artifactFiles'] and len(value['artifactFiles'])==82\n  elif key=='retainedNumberedCandidate':\n   assert prior['source']=='dd3724011258f5a8a748fee179ef511d71ecee02'",'distinguish original punctuation red from numbered candidate pass')
fixedline=next(line for line in parent.splitlines() if line.startswith(' fixed=['))
newfixed=""" fixed=[specpath,BASE/'coordination/document-filename-core12-controller-r1.py',BASE/'coordination/run-document-filename-core12-r1.py',BASE/'coordination/document-filename-core12-r1-remote.py',BASE/'document-filename-core12-r1-admission.json',BASE/'coordination/document-filename-core12-r1-outer.json',BASE/'coordination/document-filename-core12-r1-launch-result.json',BASE/'coordination/document-filename-core12-r1-controller.stdout',BASE/'coordination/document-filename-core12-r1-controller.stderr',BASE/'coordination/document-filename-core12-r1-outer.stdout',BASE/'coordination/document-filename-core12-r1-outer.stderr',BASE/'coordination/document-filename-core12-r1-independent-closure.json',BASE/'coordination/document-filename-core12-launch-copy-r1.py',BASE/'coordination/document-filename-core12-launch-copy-r1.json',BASE/'coordination/document-filename-core12-launch-copy-r1-independent-closure.json',P(spec['sourceFreezeFile']['path']),helper]
 fixedExpected={'coordination/document-filename-core12-controller-r1.py':'e412e3fb156246cb4ce6aa555476d7b8432fd5ce9003ee4298a766d3ba28b4fc','coordination/run-document-filename-core12-r1.py':'912ddd1fa37b41730cf3b4f92bc588b91bf16a5de6f13f50e7727cb4a37ca4ce','coordination/document-filename-core12-r1-remote.py':'cc0f7a643e1cd2e14bfd753838804a89810569dcbe4d0950cad364c3bfdbd205','coordination/document-filename-core12-launch-copy-r1.py':'58dfe4cb6686512095d95ce136d76cc3d71d33b9342a0a01f2a5ce8bd1574e82','coordination/document-filename-core12-launch-copy-r1.json':'b2ab20614dbaa2af89107ab82433607cb1698aeca5d1005954dfb68de9408bfb','coordination/document-filename-core12-launch-copy-r1-independent-closure.json':'da9c7f4659c58ff02caa9db719647c337aec6a0aecdf6b6dceb3ea6f03a1da3a'}
 for name,digest in fixedExpected.items():bytes_checked(BASE/name,digest)"""
replace(fixedline,newfixed,'exact actual native and copy paths plus explicit full source hashes')
oldhistorycopy="""  for name,key in [('result-controller.json','receipt'),('binary-manifest.json','manifest'),('independent-closure.json','independentClosure'),('archive-manifest.json','archiveManifest'),('seal-result.json','sealResult')]:
   path=P(prior[key]);digest=prior[{'receipt':'receiptSHA256','manifest':'manifestSHA256','independentClosure':'independentClosureSHA256','archiveManifest':'archiveManifestSHA256','sealResult':'sealResultSHA256'}[key]]
   copied.append(put(META/'historical'/history['key']/name,bytes_checked(path,digest)))"""
newhistorycopy="""  fields=[('result-controller.json','receipt'),('binary-manifest.json','manifest'),('independent-closure.json','independentClosure'),('archive-manifest.json','archiveManifest'),('seal-result.json','sealResult')]
  if history['key']=='previous':fields=[('result-controller.json','receipt'),('binary-manifest.json','manifest'),('native-independent-closure.json','nativeIndependentClosure'),('archive-manifest.json','archiveManifest'),('outer.json','reconciliation'),('native-test.log','nativeLog')]
  for name,key in fields:
   path=P(prior[key]);digest=prior[key+'SHA256']
   copied.append(put(META/'historical'/history['key']/name,bytes_checked(path,digest)))
  if history['key']=='previous':
   for value in prior['finishedLeases']:copied.append(put(META/'historical'/history['key']/'leases'/P(value['path']).name,bytes_checked(value['path'],value['sha256'],value['bytes'])))
 for name,value in productSources.items():copied.append(put(META/'product-source'/safe_rel(name),bytes_checked(REPO/name,value['sha256'],value['bytes'])))"""
replace(oldhistorycopy,newhistorycopy,'preserve exact producer-specific historical schema and all four product bodies')
recline=next(line for line in parent.splitlines() if line.startswith(' reconciliation={'))
newrec=""" reconciliation={'schema':'pinkha-document-filename-core12-reconciliation/1','source':OLD,'componentNativeAcceptance':True,'productAcceptance':'NOT_ASSERTED','baselineObservationOnly':False,'validationScope':'CORE_FILENAME_HELPER12_ONLY','app2Status':'NOT_RUN','adapterAndPayloadAcceptance':'NOT_ASSERTED','executedMethods':12,'passedMethods':12,'failedMethods':0,'assertionFailures':0,'unexpectedFailures':0,'methods':methods,'sourceCount':300,'dependencyCount':417,'executedBundleMembers':38,'originalReferenceCount':71,'originalReferenceBytes':239563156,'originalNumberedOracle':oracleInput,'retainedOriginalCases':4,'retainedOriginalNumberedBitmapInputs':32,'retainedOriginalStyledBitmapInputs':23,'artifactFiles':artifacts,'retainedPunctuation':retainedPunctuation,'retainedPunctuationCases':cases,'productSourceBindings':productSources,'nativePhases':native['phases'],'copy804':'OPEN','color69':'OPEN','dynamicFirstNoteAndFullPDFAndApp':'NOT_ASSERTED','historicalPhases':historical,'preservedSourceStage':spec['sourceFreeze'],'closure':result['closureBefore'],'nativeManualHoldReleased':False}"""
replace(recline,newrec,'honest Core12 reconciliation and explicit historical red boundary')
replace("'nativeOutcome':'ORIGINAL_BASELINE_2_FAIL_20_ASSERTIONS_0_UNEXPECTED'","'nativeOutcome':'ORIGINAL_CORE12_12_PASS_0_ASSERTIONS_0_UNEXPECTED'",'current manifest outcome')
replace(" assert snapshots()==result['rootAndSourceBefore']\n"," assert snapshots()==result['rootAndSourceBefore']\n assert retained_punctuation_binding(native)==retainedPunctuation and punctuation_case_records(P(spec['previous']['receipt']).parent)==cases\n assert product_binding()==productSources\n",'repeat current and historical identity after complete archive readback')
resultline=next(line for line in parent.splitlines() if line.startswith(" result.update(status='BASELINE_FULL_PACKET_SEALED'"))
newresult=""" result.update(status='CORE12_FULL_PACKET_SEALED',componentNativeAcceptance=True,productAcceptance='NOT_ASSERTED',baselineObservationOnly=False,validationScope='CORE_FILENAME_HELPER12_ONLY',app2Status='NOT_RUN',adapterAndPayloadAcceptance='NOT_ASSERTED',sourceInputs=300,dependencyInputs=417,originalReferenceInputs=71,originalReferenceBytes=239563156,executedBundleMembers=38,actualMethods=12,passedMethods=12,failedMethods=0,assertionFailures=0,unexpectedFailures=0,retainedOriginalNumberedCases=4,retainedOriginalNumberedBitmapInputs=32,retainedOriginalStyledBitmapInputs=23,artifactFiles=0,artifactBytes=0,retainedPunctuation=retainedPunctuation,retainedPunctuationCases=cases,productSourceBindings=productSources,nativeManualHoldReleased=False,closureAfter=native_closure(),packet={'path':str(PACKET),'bytes':PACKET.stat().st_size,'sha256':fs(PACKET)},manifest={'path':str(MANIFEST),'bytes':MANIFEST.stat().st_size,'sha256':fs(MANIFEST),'nodeCount':len(members),'regularFiles':manifest['regularFiles'],'regularBytes':total},fullMemberReadback=True)"""
replace(resultline,newresult,'current full custody status and preserved open gates')
ast.parse(code)
recovered=code
for op in reversed(ops):
 assert sha(recovered.encode())==op['afterSHA256']
 p=op['position'];assert recovered[p:p+len(op['new'])]==op['new'];recovered=recovered[:p]+op['old']+recovered[p+len(op['new']):]
 assert sha(recovered.encode())==op['beforeSHA256']
assert recovered==parent
newdefs=defs(code)
changed=['source_binding','snapshots','observed_methods','native_closure','punctuation_case_records']
unchanged=[name for name in originaldefs if name not in changed]
assert all(newdefs[name]==originaldefs[name] for name in unchanged)
for name in ['source_binding','snapshots','observed_methods','retain','retained_punctuation_binding']:assert newdefs[name]==observeddefs[name],name
assert newdefs['punctuation_case_records'].replace('def punctuation_case_records(root):\n WORK=P(root)','def punctuation_case_records():')==originaldefs['punctuation_case_records']
assert newdefs['product_binding']==productfn
# The generator performs no Mac invocation and never executes the custody source.

payloadFiles={};payloadRows=[]
def add(label,path,digest=None):
 path=P(path);s=path.lstat();assert stat.S_ISREG(s.st_mode) and not path.is_symlink()
 assert path.is_relative_to(B) and s.st_size<=8*1024**2,(str(path),s.st_size)
 raw=path.read_bytes();value={'bytes':len(raw),'sha256':sha(raw),'base64':base64.b64encode(raw).decode()}
 if digest is not None:assert value['sha256']==digest,(str(path),value['sha256'],digest)
 assert label not in payloadFiles and not P(label).is_absolute() and '..' not in P(label).parts
 payloadFiles[label]=value;payloadRows.append({'name':label,**info(path)})
for path in sorted(R.iterdir()):
 assert path.is_file() and path.suffix in ('.json','.log'),str(path)
 add('actual-readback/'+path.name,path)
assert len(payloadFiles)==21
for name in ['document-filename-core12-controller-r1.py','document-filename-core12-r1-spec.json','run-document-filename-core12-r1.py','document-filename-core12-r1-remote.py','document-filename-core12-r1-strict-ssh.py','full-actual-binding-and-inverse-r1.json','document-filename-core12-r1-transport.json']:
 add('native-controls/'+name,N/name)
add('native-controls/root-one-original-core12-native-grant-r1.json',N/'root-native-grant-r1/root-one-original-core12-native-grant-r1.json','10ee3038bcb7e3aad091ef6318f74353ac1030cb5bd63fcbd6b89901b68231b9')
for name in ['document-filename-core12-native-independent-r1.py','document-filename-core12-native-independent-r1-ssh.py','full-actual-binding-and-inverse-r1.json','actual-terminal-binding-r1.json','invoke-one-independent-native-postflight-r1.py','actual-native-job-r1.json','publication-chunk-read-diagnostic-r1.json','actual-core12-full-raw-and-gcp-closure-r1.json','document-filename-core12-r1-independent.transport.json','one-independent-native-postflight-intent-r1.json','root-one-replacement-observer-request-r1.json','root-observer-replacement-authority-r1.json','replacement-request-public-readback-r1.json','actual-readback-preparation-r1.py','actual-readback-preparation-r2.py','actual-readback-preparation-r3.py','actual-readback-preparation-failure-r1.json','actual-readback-preparation-failure-r2.json']:
 add('native-postflight/'+name,PF/name)
for field in ['wholeStdout']:
 item=actual[field];add('native-postflight/'+P(item['path']).name,item['path'],item['sha256'])
add('native-postflight/dispatch-reconciliation-r1.json',PF/'dispatch-reconciliation-r1/reconciliation-r1.json','41a07c04978ddf74e26ff2d2ad2debd839f89dd5ad2d843a988f802ea3285cfb')
# The exact whole unrelated notification snapshot remains immutable in GCP and is hash-bound by reconciliation.
# Only lane-specific evidence is copied into this custody packet.
for path in sorted((PF/'dispatch-reconciliation-r1').iterdir()):
 if path.name=='reconciliation-r1.json' or 'notifications' in path.name:continue
 if path.is_file():add('native-postflight/dispatch-reconciliation/'+path.name,path)
for name,digest in [
 ('document-filename-core12-launch-copy-r1-raw-receipt.json','b2ab20614dbaa2af89107ab82433607cb1698aeca5d1005954dfb68de9408bfb'),
 ('document-filename-core12-launch-copy-r1-independent-closure.json','da9c7f4659c58ff02caa9db719647c337aec6a0aecdf6b6dceb3ea6f03a1da3a'),
 ('document-filename-core12-launch-copy-independent-closure-r1.stdout','33e0c4b62ad0deb1dabbdf9b21c3521723fb0e7c534af971fa92ff249b77a6b1'),
 ('document-filename-core12-launch-copy-independent-closure-r1.transport.json','31745cb44248cf80ee4b3bbec95ce35d56f42b12c18116f151f8126b3a4905d0')]:
 add('launch-copy/'+name,PC/name,digest)
add('launch-copy/launch-copy-r1-transport.json',C/'launch-copy-r1-transport.json','7ecb1a00bdf97ee15fae63d2321eaf8377370b3535794ba7296eaa75eb2cf2fc')
add('launch-copy/root-actual-control-copy-acceptance-r1.json',C/'root-actual-acceptance-r1/root-actual-control-copy-acceptance-r1.json','d224a85f08bfc78842bd84347b3325da7acb9275cbcde506939ad4c380004019')
for name in ['publication-readback-preparation-r1.py','publication-readback-preparation-r2.py','publication-readback-preparation-failure-r1.json','publication-retention-checker-r1.py','publication-retention-checker-diagnostic-r1.json']:
 add('launch-copy/retained-preparation/'+name,C/'root-review-and-grant-r1'/name)
for name,digest in [
 ('document-filename-core12-source-stage-r1-raw-receipt.json','f317dbf80dab715fc06dfbff778b84423b51ada8291f3ac9dd92a1adc8cd6c9d'),
 ('document-filename-core12-source-stage-r1-independent-closure.json','06b79024ecdcf5016c21839399de53da036106e86f898feff9b8abc8b61d3c27')]:
 add('source-stage/'+name,ST/'postflight-r1'/name,digest)
for name,digest in [('root-actual-source-stage-review-r1.json','58c128fb9923dbbce246984d6b8370742f56ff354d425f068f7e5e7bb381518b'),('root-ended-source-stage-disposition-r1.json','4b6d501c830ec8c8ff959a341bec806d56671322bddffe74784fd06929805cf7')]:
 add('source-stage/'+name,ST/'root-disposition-r1'/name,digest)
for path,expected in spec['sourceProductFiles'].items():
 add('product-source/'+path,B/'export-document-filename-source-r1/files'/path,expected['sha256'])
payload={'files':payloadFiles,'gcpPriorSSHObservation':{'proof':info(PF/'actual-core12-full-raw-and-gcp-closure-r1.json'),'at':actual['atUTC'],'observations':actual['freshGCPAbsence'],'firstIDLessRequest':actual['firstIDLessRequest'],'remoteObserverSelfClosure':actual['remoteObserverSelfClosure'],'resourceRelease':False}}
payloadraw=(json.dumps(payload,sort_keys=True,indent=2)+'\n').encode()
assert len(payloadraw)<=32*1024**2
for label,v in payloadFiles.items():
 raw=base64.b64decode(v['base64'],validate=True);assert len(raw)==v['bytes'] and sha(raw)==v['sha256']
ssh=parentssh;sshops=[]
def sshreplace(old,new,label):
 global ssh
 assert old!=new and ssh.count(old)==1,(label,ssh.count(old))
 p=ssh.index(old);before=sha(ssh.encode());ssh=ssh[:p]+new+ssh[p+len(old):]
 sshops.append({'label':label,'position':p,'old':old,'new':new,'beforeSHA256':before,'afterSHA256':sha(ssh.encode())})
sshreplace('One finite immutable original punctuation baseline failure custody seal; no native, cache or Git mutation.','One finite immutable original filename Core12 custody seal; no native, cache or Git mutation.','current scope')
sshreplace("DIRECTORY=BASE/'pdf-hebrew-punctuation-baseline-full-seal-r2'","DIRECTORY=BASE/'export-document-filename-core12-full-custody-r1'",'new GCP directory')
sshreplace("REFERENCE=DIRECTORY/'hebrew-punctuation-baseline-full-seal-r2.py'","REFERENCE=DIRECTORY/'document-filename-core12-full-seal-r1.py'",'new controller')
sshreplace("PAYLOAD=BASE/'pdf-hebrew-punctuation-baseline-full-seal-r1/hebrew-punctuation-baseline-full-seal-r1-payload.json'","PAYLOAD=DIRECTORY/'document-filename-core12-full-seal-r1-payload.json'",'new exact payload')
sshreplace("STAGE_SHA='69783d4f4838344a11a108cf819b3b44ebb168a120c5bee1794adb217d1efe06'","STAGE_SHA="+repr(sha(code.encode())),'new controller hash')
sshreplace("PAYLOAD_SHA='0f32e906779a585dfe1a961cd3fe60eecdb360c18bed5835564fc9a25d8f73aa'","PAYLOAD_SHA="+repr(sha(payloadraw)),'new payload hash')
sshreplace("REMOTE='/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/hebrew-punctuation-baseline-full-seal-r2.py'","REMOTE='/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-full-seal-r1.py'",'new virtual remote source filename')
sshreplace("'schema':'pinkha-hebrew-punctuation-baseline-full-seal-ssh/1'","'schema':'pinkha-document-filename-core12-full-seal-ssh/1'",'new transport schema')
sshreplace("'baselineSource':'546644d4984b371a4fe528d1060e59468e67bf81'","'core12Source':'0852e47bc5894c28f8281c649c5c26557c207762'",'actual current source')
sshreplace("REFERENCE.stat().st_size==50593","REFERENCE.stat().st_size=="+str(len(code.encode())),'exact source bytes')
sshreplace("PAYLOAD.stat().st_size==4863232","PAYLOAD.stat().st_size=="+str(len(payloadraw)),'exact payload bytes')
sshreplace("['BASELINE_FULL_PACKET_SEALED','CUSTODY_FAILED_RETAINED']","['CORE12_FULL_PACKET_SEALED','CUSTODY_FAILED_RETAINED']",'current result schema')
sshreplace("(result['status']=='BASELINE_FULL_PACKET_SEALED')","(result['status']=='CORE12_FULL_PACKET_SEALED')",'actual returncode conjunction')
ast.parse(ssh);recoveredssh=ssh
for op in reversed(sshops):
 assert sha(recoveredssh.encode())==op['afterSHA256']
 p=op['position'];assert recoveredssh[p:p+len(op['new'])]==op['new'];recoveredssh=recoveredssh[:p]+op['old']+recoveredssh[p+len(op['new']):]
 assert sha(recoveredssh.encode())==op['beforeSHA256']
assert recoveredssh==parentssh and defs(ssh)==defs(parentssh)
sourcebytes=code.encode();sshbytes=ssh.encode()
minimum=actual['minimumPhasePayloadBytes']
assert minimum==288265126 and sum(v['bytes'] for v in payloadFiles.values())+minimum+4*1024**2<768*1024**2//2
scope={'current':{'source':spec['source'],'nativeMethods':12,'passed':12,'failed':0,'assertions':0,'sourceInputs':300,'dependencyInputs':417,'references':71,'referenceBytes':239563156,'bundleMembers':38,'artifactCount':0,'App2':'NOT_RUN','adapterAndPayloadAcceptance':'NOT_ASSERTED'},'history':[{'key':k,'source':spec[k]['source'],'methods':spec[k]['actualMethods'],'passed':spec[k]['passedMethods'],'failed':spec[k]['failedMethods'],'assertions':spec[k]['assertionFailures'],'bundleMembers':38,'scope':'SEALED_ONLY'} for k in ['previous','retainedNumberedCandidate','retainedOriginalReference','retainedOriginalNumberedBaseline']]}
sourceproof={'schema':'pinkha-document-filename-core12-full-custody-source-proposal/1','status':'SOURCE_ONLY_NOT_EXECUTED_NOT_ALLOCATED','parentSource':info(OLD/'hebrew-punctuation-baseline-full-seal-r2.py'),'parentSSH':info(OLD/'hebrew-punctuation-baseline-full-seal-r2-ssh.py'),'actualObserver':info(PF/'document-filename-core12-native-independent-r1.py'),'source':{'bytes':len(sourcebytes),'sha256':sha(sourcebytes)},'ssh':{'bytes':len(sshbytes),'sha256':sha(sshbytes)},'payload':{'bytes':len(payloadraw),'sha256':sha(payloadraw),'files':len(payloadFiles),'decodedBytes':sum(v['bytes'] for v in payloadFiles.values())},'sourceOperations':len(ops),'sshOperations':len(sshops),'allWholeInverses':True,'unchangedParentDefinitions':{n:sha(originaldefs[n].encode()) for n in unchanged},'changedParentDefinitions':changed,'exactExecutedObserverDefinitions':{n:sha(observeddefs[n].encode()) for n in ['source_binding','snapshots','observed_methods','retain','retained_punctuation_binding']},'oldPunctuationCheckerOnlyHistoricalRootParameter':True,'productBindingExactExecutedObserverMainBlock':True,'sourceDefinitionCount':len(newdefs),'sshDefinitionCount':len(defs(ssh)),'allOriginalSSHDefinitionsExact':True,'scope':scope,'actualFullRawProof':info(PF/'actual-core12-full-raw-and-gcp-closure-r1.json'),'minimumPhasePayloadBytes':minimum,'minimumPlusDecodedPayloadBytes':minimum+sum(v['bytes'] for v in payloadFiles.values()),'resourceProposal':{'ownCustodyDiskMiB':768,'ownCustodyRAMMiB':256,'insideExistingManual1024MiB1536MiB':True,'additionalReservation':0,'ownSourceDiskMiB':160,'ownSourceRAMMiB':256,'conservativeExistingOwnSourcePeerRowAlsoUnchanged':True,'EngineHeldDiskMiB':2624,'EngineHeldRAMMiB':2304,'RootMiB':[256,256],'ResearchMiB':[64,256],'remoteSeconds':300,'sshSeconds':340,'halfBudgetBeforeArchiveUnchanged':True,'archivePlusLogicalBytesBoundUnchanged':True},'retainedPreparationFailure':{'path':str(B/'export-document-filename-core12-full-custody-preparation-r1/preparation-failure-r1.json'),'bytes':1848,'sha256':'4a0ebffd04632343914eb3adf75b6f03e15a26cb7ba16521609364a9fff8d426','cause':'GCP-only replacement selector used three indentation spaces where original main has two; no proposal or Mac execution'},'originalUnknownDispatchPreserved':True,'nativeReplay':False,'physicalCustodyComplete':False,'resourceRelease':False}
inverse={'schema':'indexed-complete-source-inverse/1','source':ops,'ssh':sshops,'sourceParentSHA256':sha(parent.encode()),'sourceResultSHA256':sha(sourcebytes),'sshParentSHA256':sha(parentssh.encode()),'sshResultSHA256':sha(sshbytes),'allForwardAndReverseStepsVerified':True}
plan="""# Original filename Core12 full custody proposal

This source proposal preserves the actual 12/12 Core helper result without rerunning any native method. The original AnytypeTests App2, adapter/payload acceptance, copy804, color69 and full PDF/App gates remain open.

The source is derived from the actually accepted original punctuation sealer 69783 and strict SSH 5abe. All 13 SSH binding edits preserve every original function. The owned process lifecycle, cancellation, four locks, canonical classification, 4 GiB Mac disk margin, 1.5 GiB memory reserve, 300/340 second bounds, 256 MiB RAM bound, half-budget and full tar readback remain unchanged.

Custody768 MiB/256 MiB fits inside the still-held original native1024 MiB/1536 MiB; additional allocation is zero. Existing source160 MiB/256 MiB remains separate. The original spec's explicit own-source peer row is also retained, so the inherited equation is conservative. Engine2624/2304 remains fully counted. No ended lease is interpreted as manual release.

The complete current phase contains whole source300, dependency417, original references71/239,563,156 bytes, current sealed38 and raw runtime records. Minimum measured payload is288,265,126 bytes, before copied controls and metadata. The original source, current live binary and immutable reference copies are read again before and after archive creation. All four product source files are hash/Git-bound and included without claiming App execution.

All four older bundles are compared only to their sealed manifests. The original punctuation297 source, actual2FAIL/20 assertions,82 artifacts and40 ordered short/long cases are checked separately using the original checker body with an explicit historical root. The original dd37210PASS,043 capture1PASS and2772FAIL/8 remain distinct. Existing full archive hashes and producer-specific receipt fields are preserved; no fictional common historical schema is imposed.

The first ID-less observer transport request remains historically UNKNOWN. Its full reconciliation and the Root single-replacement authority are retained; the identical create-only intent permitted exactly one actual observer exec. The actual replacement completed with full raw receipt,22 child closures and fresh GCP observations. No retry is authorized by this proposal.

No Mac execution, cold copy, source/cache/Root-ref mutation, physical deletion or manual resource release occurs during this source preparation. A separate exact Root grant and fresh original admission are required.
"""
outputs={'document-filename-core12-full-seal-r1.py':sourcebytes,'document-filename-core12-full-seal-r1-ssh.py':sshbytes,'document-filename-core12-full-seal-r1-payload.json':payloadraw,'source.diff':''.join(difflib.unified_diff(parent.splitlines(True),code.splitlines(True),fromfile='actual-69783.py',tofile='proposed-core12-full-seal-r1.py')).encode(),'ssh.diff':''.join(difflib.unified_diff(parentssh.splitlines(True),ssh.splitlines(True),fromfile='actual-5abe.py',tofile='proposed-core12-full-seal-r1-ssh.py')).encode(),'full-inverse-and-source-bindings-r1.json':(json.dumps(inverse,sort_keys=True,indent=2)+'\n').encode(),'source-derivation-and-resource-proposal-r1.json':(json.dumps(sourceproof,sort_keys=True,indent=2)+'\n').encode(),'payload-full-file-bindings-r1.json':(json.dumps({'schema':'immutable-full-payload-inputs/1','payloadBytes':len(payloadraw),'payloadSHA256':sha(payloadraw),'files':payloadRows,'decodedFiles':len(payloadRows),'decodedBytes':sum(v['bytes'] for v in payloadRows)},sort_keys=True,indent=2)+'\n').encode(),'PLAN.md':plan.encode()}
assert not D.exists(),str(D)
D.mkdir()
for name,raw in outputs.items():
 with (D/name).open('xb') as f:f.write(raw)
 assert (D/name).read_bytes()==raw
rows=[{'name':name,**info(D/name),'gitBlob':hashlib.sha1(('blob '+str(len(raw))+'\0').encode()+raw).hexdigest()} for name,raw in outputs.items()]
with (D/'source-output-manifest-r1.json').open('x') as f:json.dump({'files':rows,'sourceExecuted':False,'nativeExecuted':False},f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps({'status':'SOURCE_PROPOSAL_FROZEN_NOT_EXECUTED','directory':str(D),'files':rows,'sourceOperations':len(ops),'sshOperations':len(sshops),'unchangedDefinitions':len(unchanged),'exactObserverDefinitions':5,'payloadFiles':len(payloadRows),'decodedPayloadBytes':sum(v['bytes'] for v in payloadRows),'minimumPlusPayloadBytes':sourceproof['minimumPlusDecodedPayloadBytes'],'sourceDefinitionCount':len(newdefs),'sshDefinitionCount':len(defs(ssh))},sort_keys=True))
