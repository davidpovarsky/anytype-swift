import pathlib,json,hashlib,os,sys,datetime
P=pathlib.Path
grantPath=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-root-stream-grant-r2/root-one-read-only-stream-grant-r2.json')
assert hashlib.sha256(grantPath.read_bytes()).hexdigest()=='07cc876ff5ec83361deb937355ed58043ab3522c7f5b76d03e8cfc65748aa1d3'
client=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-root-stream-verifier-r3/verify-original-punctuation-packet-stream-r3.py')
assert hashlib.sha256(client.read_bytes()).hexdigest()=='83be7f384ebdfefacc8ea8449a1d5ad5334734f12af9e7039c0949ea754909ef'
grant=json.loads(grantPath.read_bytes())
assert grant['status']=='AUTHORIZED_ONE_READ_ONLY_STREAM' and grant['oneAttempt'] is True
assert grant['manualHoldReleased'] is False and grant['nativeInvocations']==0
intent=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-root-stream-grant-r2/one-attempt-intent-r2.json')
with intent.open('xb') as f:f.write((json.dumps({'schema':'pinkha-one-stream-attempt-intent/1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'grantSHA256':'07cc876ff5ec83361deb937355ed58043ab3522c7f5b76d03e8cfc65748aa1d3','clientSHA256':'83be7f384ebdfefacc8ea8449a1d5ad5334734f12af9e7039c0949ea754909ef','automaticRetry':False})+'\n').encode())
for n in ['root-stream-r3.stderr','root-stream-r3.stdin','root-stream-r3.receipt.json']:assert not os.path.lexists(client.parent/n)
v=os.statvfs(client.parent);free=v.f_bavail*v.f_frsize
assert free>=grant['freshGCPRequiredBytes'],('pre-dispatch stream capacity',free,grant['freshGCPRequiredBytes'])
os.execv(sys.executable,[sys.executable,str(client),'--grant',str(grantPath),'--sha256','07cc876ff5ec83361deb937355ed58043ab3522c7f5b76d03e8cfc65748aa1d3'])
