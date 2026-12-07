import pathlib,json,hashlib,os,sys,datetime
P=pathlib.Path
grantPath=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-root-stream-grant-r1/root-one-read-only-stream-grant-r1.json')
assert hashlib.sha256(grantPath.read_bytes()).hexdigest()=='56a14ad7932a00d207d79b219f610377b61e9f24846b89973660c05bc7a30e60'
client=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-root-stream-verifier-r2/verify-original-punctuation-packet-stream-r2.py')
assert hashlib.sha256(client.read_bytes()).hexdigest()=='b630add157984303f6a35771d7cc2762bf22c6cfd85f0ff21cbb9557940da2f8'
grant=json.loads(grantPath.read_bytes())
assert grant['status']=='AUTHORIZED_ONE_READ_ONLY_STREAM' and grant['oneAttempt'] is True
assert grant['manualHoldReleased'] is False and grant['nativeInvocations']==0
intent=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-root-stream-grant-r1/one-attempt-intent-r1.json')
with intent.open('xb') as f:f.write((json.dumps({'schema':'pinkha-one-stream-attempt-intent/1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'grantSHA256':'56a14ad7932a00d207d79b219f610377b61e9f24846b89973660c05bc7a30e60','clientSHA256':'b630add157984303f6a35771d7cc2762bf22c6cfd85f0ff21cbb9557940da2f8','automaticRetry':False})+'\n').encode())
for n in ['root-stream-r2.stderr','root-stream-r2.stdin','root-stream-r2.receipt.json']:assert not os.path.lexists(client.parent/n)
v=os.statvfs(client.parent);free=v.f_bavail*v.f_frsize
assert free>=grant['freshGCPRequiredBytes'],('pre-dispatch stream capacity',free,grant['freshGCPRequiredBytes'])
os.execv(sys.executable,[sys.executable,str(client),'--grant',str(grantPath),'--sha256','56a14ad7932a00d207d79b219f610377b61e9f24846b89973660c05bc7a30e60'])
