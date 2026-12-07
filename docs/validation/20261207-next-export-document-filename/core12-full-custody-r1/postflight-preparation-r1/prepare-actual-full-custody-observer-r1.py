import ast,base64,datetime,difflib,hashlib,json,os,pathlib
P=pathlib.Path
D=P("/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1");T=P("/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-independent-template-r1");O=D/'postflight-r1'
def digest(b):return hashlib.sha256(b).hexdigest()
def bind_record(p):
 b=p.read_bytes();return {'path':str(p),'name':p.name,'bytes':len(b),'sha256':digest(b),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def exact(p,size,sha):
 b=p.read_bytes();assert len(b)==size and digest(b)==sha;return b
transport_path=D/'full-seal-r1-transport.json'
tb=exact(transport_path,3319,'a11899161b3cd5621579401404ae30093cbbe53cc871882ccc25d71fae726940');transport=json.loads(tb)
assert transport['status']=='SOURCE_RESULT_RETAINED' and transport['exitCode']==0 and transport['allOwnedTransportProcessesClosed'] and transport['activePIDs']==[]
actual=transport['remoteSourceResult']
assert actual['status']=='CORE12_FULL_PACKET_SEALED' and actual['active']==0 and actual['allOwnChildGroupsClosed'] and actual['nativeExecuted'] is False
assert actual['sourceControllerPID']==actual['sourceControllerPGID']==1801 and actual['retired']==46
assert actual['bytes']==1693245 and actual['sha256']=='9b3d990e0bf47012a4c7c1185cce0da623c742ff589a3f3f3b9e700bbbe8308b'
assert actual['manifest']['nodeCount']==1177 and actual['manifest']['regularFiles']==987 and actual['manifest']['regularBytes']==313910955
assert actual['packet']['bytes']==34225505 and actual['packet']['sha256']=='3b7316b8c5c9873d3468beb40492170e628c1c62f996733724dd30d9d11da474'
assert actual['manifest']['bytes']==333616 and actual['manifest']['sha256']=='bf3347df5ec370c3412dec22ffe726834e55e9567359a5ff8794f47bca3f48b8'
for key in ('stdout','stderr'):
 r=transport[key];exact(P(r['path']),r['bytes'],r['sha256'])
assert json.loads(P(transport['stdout']['path']).read_bytes())==actual
intent=json.loads((D/'one-full-custody-intent-r1.json').read_bytes())
ids=[intent['pid'],transport['sshPID']]
observations=[]
for pid in ids:
 row={'numericPID':pid,'numericPGID':pid,'groupMembers':[]}
 for key,fn in [('pidProbe',os.kill),('groupProbe',os.killpg)]:
  try:fn(pid,0);row[key]='PRESENT'
  except ProcessLookupError:row[key]='ESRCH'
  except PermissionError:row[key]='EPERM'
 for proc in P('/proc').iterdir():
  if not proc.name.isdigit():continue
  try:s=(proc/'stat').read_text()
  except (FileNotFoundError,ProcessLookupError):continue
  f=s[s.rfind(')')+2:].split()
  if len(f)>2 and int(f[2])==pid:row['groupMembers'].append(int(proc.name))
 row['groupMembers'].sort();observations.append(row)
assert all(x['pidProbe']=='ESRCH' and x['groupProbe']=='ESRCH' and not x['groupMembers'] for x in observations)
observer_name='document-filename-core12-full-custody-independent-template-r1.py'
ssh_name='document-filename-core12-full-custody-independent-template-r1-ssh.py'
ob=exact(T/observer_name,59844,'2038791c7ca5e17fde15df11b2ba700cef8381347a8665f204f6e349b0a0592d').decode()
sh=exact(T/ssh_name,87635,'6fe7eea332a165a3917d4fd4be7aeb5490c5c4e517176be6452214895065233a').decode()
ops={'observer':[],'ssh':[]}
def change(s,old,new,records):
 assert s.count(old)==1,(old[:100],s.count(old))
 i=s.index(old);after=s[:i]+new+s[i+len(old):]
 records.append({'offset':i,'old':old,'new':new,'beforeSHA256':digest(s.encode()),'afterSHA256':digest(after.encode())})
 return after
bound=change(ob,'SEAL_EXPECTED=None','SEAL_EXPECTED='+repr(actual),ops['observer'])
ssh=change(sh,"BASE=P("+repr(str(T))+")","BASE=P("+repr(str(O))+")",ops['ssh'])
old_b64=next(ast.literal_eval(n.value) for n in ast.parse(sh).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='REMOTE_B64' for t in n.targets))
assert base64.b64decode(old_b64,validate=True).decode()==ob
ssh=change(ssh,'REMOTE_B64='+repr(old_b64),'REMOTE_B64='+repr(base64.b64encode(bound.encode()).decode()),ops['ssh'])
ssh=change(ssh,"REMOTE_SHA='2038791c7ca5e17fde15df11b2ba700cef8381347a8665f204f6e349b0a0592d'","REMOTE_SHA="+repr(digest(bound.encode())),ops['ssh'])
def definitions(s):
 tree=ast.parse(s)
 return {n.name:ast.get_source_segment(s,n) for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
assert definitions(bound)==definitions(ob) and len(definitions(bound))==32
assert definitions(ssh)==definitions(sh) and len(definitions(ssh))==9
for original,candidate,records in [(ob,bound,ops['observer']),(sh,ssh,ops['ssh'])]:
 v=candidate
 for r in reversed(records):
  assert digest(v.encode())==r['afterSHA256'];i=r['offset'];assert v[i:i+len(r['new'])]==r['new']
  v=v[:i]+r['old']+v[i+len(r['new']):];assert digest(v.encode())==r['beforeSHA256']
 assert v==original
assert not O.exists();O.mkdir()
outputs={
 'document-filename-core12-full-custody-independent-r1.py':bound.encode(),
 'document-filename-core12-full-custody-independent-r1-ssh.py':ssh.encode(),
 'actual-seal-binding-r1.json':(json.dumps({'schema':'pinkha-filename-core12-full-custody-actual-binding/1','transport':bind_record(transport_path),'expected':actual,'freshGCPObservations':observations,'manualTotalMiB':[1184,1792],'manualHoldReleased':False,'nativeInvocations':0,'observerInvocations':0,'actualFullRawSealNotYetRead':True},sort_keys=True,indent=2)+'\n').encode(),
 'whole-actual-binding-inverse-r1.json':(json.dumps({'schema':'pinkha-filename-core12-full-custody-exact-binding-inverse/1','parents':[bind_record(T/observer_name),bind_record(T/ssh_name)],'operations':ops,'observerDefinitionsExact':32,'sshDefinitionsExact':9,'observerInvocation':False},sort_keys=True,indent=2)+'\n').encode(),
 'observer-binding.diff':''.join(difflib.unified_diff(ob.splitlines(True),bound.splitlines(True),fromfile=observer_name,tofile='document-filename-core12-full-custody-independent-r1.py')).encode(),
 'ssh-binding.diff':''.join(difflib.unified_diff(sh.splitlines(True),ssh.splitlines(True),fromfile=ssh_name,tofile='document-filename-core12-full-custody-independent-r1-ssh.py')).encode()
}
rows=[]
for name,b in outputs.items():
 p=O/name
 with p.open('xb') as f:f.write(b)
 rows.append(bind_record(p))
job=json.loads("{\"id\":\"job_72ab3708c4e1\",\"type\":\"job_result\",\"source\":\"script_run@host_d9371d7904a92eba\",\"severity\":\"info\",\"tool\":\"script_run\",\"host\":\"host_d9371d7904a92eba\",\"status\":\"succeeded\",\"exit_code\":0,\"created_at\":1796670958.6365485,\"started_at\":\"2026-12-07T19:15:58.670512+00:00\",\"finished_at\":\"2026-12-07T19:16:12.035818+00:00\",\"duration_s\":13.37,\"error\":null,\"output_truncated\":false,\"timeout_s\":370,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"status\\\": \\\"SOURCE_RESULT_RETAINED\\\", \\\"exitCode\\\": 0, \\\"receipt\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/full-seal-r1-transport.json\\\", \\\"sha256\\\": \\\"a11899161b3cd5621579401404ae30093cbbe53cc871882ccc25d71fae726940\\\", \\\"allOwnedTransportProcessesClosed\\\": true, \\\"remoteSourceResult\\\": {\\\"status\\\": \\\"CORE12_FULL_PACKET_SEALED\\\", \\\"receipt\\\": \\\"/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-r1-full-seal-result.json\\\", \\\"bytes\\\": 1693245, \\\"sha256\\\": \\\"9b3d990e0bf47012a4c7c1185cce0da623c742ff589a3f3f3b9e700bbbe8308b\\\", \\\"sourceControllerPID\\\": 1801, \\\"sourceControllerPGID\\\": 1801, \\\"active\\\": 0, \\\"retired\\\": 46, \\\"allOwnChildGroupsClosed\\\": true, \\\"nativeExecuted\\\": false, \\\"packet\\\": {\\\"path\\\": \\\"/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/delivery/pinkha-document-filename-core12-r1-20261207.tar.gz\\\", \\\"bytes\\\": 34225505, \\\"sha256\\\": \\\"3b7316b8c5c9873d3468beb40492170e628c1c62f996733724dd30d9d11da474\\\"}, \\\"manifest\\\": {\\\"path\\\": \\\"/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/delivery/pinkha-document-filename-core12-r1-manifest.json\\\", \\\"bytes\\\": 333616, \\\"sha256\\\": \\\"bf3347df5ec370c3412dec22ffe726834e55e9567359a5ff8794f47bca3f48b8\\\", \\\"nodeCount\\\": 1177, \\\"regularFiles\\\": 987, \\\"regularBytes\\\": 313910955}, \\\"error\\\": null}, \\\"error\\\": null, \\\"closureError\\\": null}\"}")
jobproof={'schema':'pinkha-filename-core12-full-custody-job/1','job':job,'transport':bind_record(transport_path),'freshGCPObservations':observations,'manualTotalMiB':[1184,1792],'manualHoldReleased':False,'noNativeReplay':True,'noIndependentMacObservationYet':True}
jp=D/'actual-full-custody-job-r1.json';jb=(json.dumps(jobproof,sort_keys=True,indent=2)+'\n').encode()
with jp.open('xb') as f:f.write(jb)
print(json.dumps({'status':'BOUND_SOURCE_ONLY_NOT_EXECUTED','rows':rows,'jobRecord':bind_record(jp),'actual':actual,'freshGCPObservations':observations,'observerOperations':len(ops['observer']),'sshOperations':len(ops['ssh'])}))
