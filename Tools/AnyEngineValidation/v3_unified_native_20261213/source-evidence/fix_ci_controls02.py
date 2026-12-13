import ast,hashlib,json,pathlib,shutil,sys,copy,importlib.util,subprocess
sys.dont_write_bytecode=True
root=pathlib.Path('/mnt/development/projects/pinkha-noga-native-lan-49d39a71/evidence/upstream-composition')
prefix='Tools/AnyEngineValidation/v3_unified_native_20261213'
old=root/'ci-producer01';new=root/'ci-producer02'
assert not new.exists()
for p in old.rglob('*'):
 assert not p.is_symlink()
shutil.copytree(old,new)
base=new/prefix;controls=base/'controls'
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
changes={}
def replace_file(p,b):
 before=p.read_bytes();p.write_bytes(b);changes[p.relative_to(new).as_posix()]={'before':{'bytes':len(before),'sha256':sha(before)},'after':{'bytes':len(b),'sha256':sha(b)}}
p=controls/'native_abi.py';before=p.read_bytes();assert sha(before)=='2be90e8609c0e7cb7dbb9bd53d6f6dea4c066a61a706b88c2b73e6bec83b3e1c' and before.endswith(b'\n\n')
after=before[:-1];assert ast.dump(ast.parse(before))==ast.dump(ast.parse(after));replace_file(p,after);abi_sha=sha(after)
p=controls/'run_current_native.py';raw=p.read_text();assert raw.count(sha(before))==1;replace_file(p,raw.replace(sha(before),abi_sha).encode())
p=base/'hosted_native_job.py';oldjob=p.read_bytes();text=oldjob.decode();needle='"deltaIndex","deltaArchive","baseArchive"),"fixed_source_input_field")';assert text.count(needle)==1
newjob=text.replace(needle,'"deltaIndex","deltaArchive","baseArchive","abiContract"),"fixed_source_input_field")').encode();replace_file(p,newjob)
p=base/'CONTROL-CONSERVATION.json';value=json.loads(p.read_bytes())
for row in value['controls']:
 b=(controls/row['name']).read_bytes();row.update(bytes=len(b),sha256=sha(b))
value['jobSHA256']=sha(newjob);replace_file(p,enc(value))
p=base/'request.inactive.json';request=json.loads(p.read_bytes())
for name,row in request['controls'].items():
 b=(controls/name).read_bytes();row.update(bytes=len(b),sha256=sha(b))
request['jobCaller'].update(bytes=len(newjob),sha256=sha(newjob))
request_raw=enc(request);replace_file(p,request_raw)
spec=importlib.util.spec_from_file_location('noga_ci_pure_binding02',base/'hosted_native_job.py');job=importlib.util.module_from_spec(spec);spec.loader.exec_module(job)
total=job.qualified_inputs(request,request['bindingTemplate'])
def selected_loop(body):
 tree=ast.parse(body)
 loops=[n for n in ast.walk(tree) if isinstance(n,ast.For) and ast.unparse(n.target)=='(role, row)' and ast.unparse(n.iter)=='inputs.items()']
 assert len(loops)==1,len(loops)
 return loops[0]
inputs={}
for role,selector in request['inputBindings'].items():
 frozen=request['bindingTemplate']['source'][selector.split('.',1)[1]] if selector.startswith('source.') else request['bindingTemplate'][selector]
 inputs[role]=copy.deepcopy(frozen)
def exercise(body,rows):
 node=selected_loop(body)
 scope={'inputs':rows,'request':request,'bound':copy.deepcopy(request['bindingTemplate']),'require':job.require}
 exec(compile(ast.Module(body=[node],type_ignores=[]),'<actual-hosted-input-binding-loop>','exec'),scope)
try:
 exercise(oldjob,inputs)
 raise AssertionError('original_missing_field_was_not_rejected')
except RuntimeError as error:
 assert str(error)=='fixed_source_input_field'
 original_failure=str(error)
exercise(newjob,inputs)
bad=copy.deepcopy(inputs);bad['abiContract']['sha256']='0'*64
try:
 exercise(newjob,bad)
 raise AssertionError('altered_abi_contract_pin_was_not_rejected')
except RuntimeError as error:
 assert str(error)=='whole_frozen_source_input_equals_staging'
 changed_pin_failure=str(error)
proof={'scope':'Portable actual AST input-binding join; synthetic staged pin records, no download/native/CI',
 'oldJobSHA256':sha(oldjob),'newJobSHA256':sha(newjob),'oldBindingFailure':original_failure,
 'newBindingRolesVerified':sorted(inputs),'alteredABIContractRejected':changed_pin_failure,
 'qualifiedInputBytes':total,'helperOnlyTrailingBlankRemoved':True,'helperASTIdentical':True,
 'priorPortableAndPeerEvidenceRemainOnOriginal2beHelper':True,
 'changes':changes,'originalMaterializationResultSHA256':'d53c5b42176028bd0b425d839705762294baed5827a1be95be3daa52c2c01942',
 'currentMaterializerUnchanged':sha((controls/'hosted_native_inputs.py').read_bytes())=='f9d2c53d103e235e071f262a1027683a11f2b33fcd31b098f12936f7c7887105',
 'failedUnpublishedCommit':'b42e1ac831e76c01cc3d4a74be451dcbaa4d2eef',
 'failedDiffCheck':'controls/native_abi.py:153: new blank line at EOF','requestSHA256':sha(request_raw)}
for n,b in [('source-evidence/ci-controls02-repair.json',enc(proof)),('source-evidence/fix_ci_controls02.py',(root/'fix_ci_controls02.py').read_bytes())]:
 d=base/n
 with d.open('xb') as f:f.write(b)
 d.chmod(0o644)
repo='/mnt/development/projects/pinkha-shira-v3-49d39a71.git'
subprocess.run(['git','--git-dir',repo,'update-ref','refs/noga/native-ci-controls-eof-failure-20261213','b42e1ac831e76c01cc3d4a74be451dcbaa4d2eef','0'*40],check=True)
print(json.dumps({'root':str(new),'files':sum(p.is_file() for p in new.rglob('*')),'helperSHA256':abi_sha,'jobSHA256':sha(newjob),'requestSHA256':sha(request_raw),'requestBytes':len(request_raw),'proofSHA256':sha(enc(proof)),'qualifiedInputBytes':total,'controls':{p.name:sha(p.read_bytes()) for p in controls.glob('*.py')}}))
