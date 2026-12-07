import datetime,hashlib,json,os,pathlib,sys
P=pathlib.Path
D=P('/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-source-stage-bound-r1/postflight-r1')
grant=P('/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-source-stage-grant-r1/root-one-source-stage-grant-r1.json')
assert hashlib.sha256(grant.read_bytes()).hexdigest()=='bcc08345f0b00ccf409ebab14f31f9f3ff16ef21803eb932aac339ed5aadeac6'
proof=json.loads((D/'full-public-readback-r1.json').read_bytes())
assert proof['public']=='898ffff405da9707ed814d8ba20e55901bac3c0c' and proof['allFullBytesAndGitBlobsEqual']
for row in proof['files']:
 b=P(row['localPath']).read_bytes()
 assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
 assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==row['gitBlob']==row['publicGitBlob']
launcher=D/'source-success-readback-ssh.py'
assert hashlib.sha256(launcher.read_bytes()).hexdigest()=='df1999bdd2647d488bc69ac37ae573b10e856d03188ba200665f9d3ddf0eaca6'
intent=D/'one-independent-source-observer-invocation-r1.json'
for p in [intent,D/'source-success-readback-r1.stdout',D/'source-success-readback-r1.stderr',D/'source-success-readback-r1.stdin',D/'source-success-readback-r1.transport.json']:
 assert not os.path.lexists(p),str(p)
with intent.open('x') as f:
 json.dump({'schema':'pinkha-one-source-postflight-invocation/1','UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'actualSourceJob':'job_e3a197ca3fd7','grantSHA256':'bcc08345f0b00ccf409ebab14f31f9f3ff16ef21803eb932aac339ed5aadeac6','sourceSHA256':'1d5654d284332546d87ff882e66957ce1aa1f12230cddb9b92c2b902c775e65a','sshSHA256':'df1999bdd2647d488bc69ac37ae573b10e856d03188ba200665f9d3ddf0eaca6','oneReadOnlyObserverAttemptConsumed':True,'nativeInvocations':0},f,sort_keys=True,indent=2);f.write('\n')
os.execv(sys.executable,[sys.executable,str(launcher)])
