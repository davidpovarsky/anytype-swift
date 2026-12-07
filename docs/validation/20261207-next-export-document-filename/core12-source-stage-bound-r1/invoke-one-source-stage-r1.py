#!/usr/bin/env python3
"""Consume the one Root-granted filename Core12 source stage after exact full readback."""
from pathlib import Path
import hashlib,json,os,datetime
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-source-stage-bound-r1')
G=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-source-stage-grant-r1/root-one-source-stage-grant-r1.json')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert os.geteuid()==0
assert G.is_file() and not G.is_symlink() and G.stat().st_size==5246 and digest(G)=='bcc08345f0b00ccf409ebab14f31f9f3ff16ef21803eb932aac339ed5aadeac6'
grant=json.loads(G.read_bytes());assert grant['maxInvocations']==1 and grant['newGCPDirectory']==str(D)
proof=json.loads((D/'full-public-readback-r1.json').read_bytes())
assert proof['commit']=='a19c95144d9d16adb694aea5082730bfc4b94bfe'
assert proof['grantSHA256']==digest(G) and proof['fileCount']==11 and proof['totalBytes']==595504
assert len(proof['files'])==11
for row in proof['files']:
 p=Path(row['localPath']);assert p.parent==D and p.is_file() and not p.is_symlink()
 data=p.read_bytes()
 assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256']
 assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==row['gitBlob']==row['publicGitBlob']
 assert row['fullPublicContentEqualGCPVerifiedContent'] is True
stage=D/'document-filename-core12-source-stage-r1.py';spec=D/'document-filename-core12-source-stage-r1-spec.json';ssh=D/'document-filename-core12-source-stage-r1-ssh.py'
assert digest(stage)=='942431577b3d5a167bf4c96a4db32a17a01ba1127eaae56d3066f86b4767014c'
assert digest(spec)=='816d48693f6dc30f2403d10ca5544e800c640e3df0febdd4d9e3f8c8dc913b76'
assert digest(ssh)=='c9e3790f615f6f42d9d2c1f773abe6c7a10058d535576317e563f71239160e82'
value=json.loads(spec.read_bytes());assert value['sourceAllocated'] is True and value['nativeAllocated'] is False
assert value['executionBinding']['status']=='BOUND_CURRENT_PEERS_AFTER_QUEUE_BOUNDARY'
assert value['executionBinding']['exactRootStageGrant']=={'path':str(G),'bytes':5246,'sha256':digest(G)}
assert value['candidateCommit']==grant['source'] and value['qualifiedRoot']==grant['qualifiedRoot']
intent=D/'one-source-stage-invocation-intent-r1.json'
for p in [intent,*[D/('document-filename-core12-source-stage-r1-transport.'+suffix) for suffix in ['stdout','stderr','json','stdin']]]:assert not os.path.lexists(p),str(p)
record={'schema':'pinkha-one-granted-source-stage-invocation/1','UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'grantSHA256':digest(G),'source':grant['source'],'sourceStageSHA256':digest(stage),'specSHA256':digest(spec),'sshSHA256':digest(ssh),'publication':proof['commit'],'nativeInvocations':0,'oneSourceStageAttemptConsumed':True}
with intent.open('xb') as f:f.write((json.dumps(record,indent=2,sort_keys=True)+'\n').encode())
os.execv('/usr/bin/python3',['/usr/bin/python3',str(ssh)])
