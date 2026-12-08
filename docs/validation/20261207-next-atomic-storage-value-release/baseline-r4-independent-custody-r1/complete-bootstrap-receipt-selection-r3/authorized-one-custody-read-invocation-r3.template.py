import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/baseline-r4-independent-custody-r1/complete-bootstrap-receipt-selection-r3")
SELF=P/"authorized-one-custody-read-invocation-r3.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("read-current-originals-r3.py","a72791d1474d85f1edce70a3420645b6711e06ec4500e526a0fb06ac6473a1d4"),("launch-current-originals-r3.py","37a640d2fe5cb1cb68e997f9a41684df0be5016c401442addc8c9b13275ffae3"),("whole-original-bootstrap-receipt-inverse-r3.json","3b2dc36a36c9455d59f3dd7c79acf06dd6ba00b38b3446882d416cf0d57e471b"),("root-one-original-atomic-r4-custody-read-r3.json","fe901fb67e5fe2c89825434bec8ce62fdb38f30410ae3c6b21f81db7fc2e57d2")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("execution/stdout.txt","execution/stderr.txt","execution","execution/receipt.json","root-one-read-invocation-intent-r3.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_ATOMIC_FULL_CUSTODY_READ_ONLY","originalNativeJob":"job_ca713065e43d","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root fe901fb67e5fe2c89825434bec8ce62fdb38f30410ae3c6b21f81db7fc2e57d2 one original full archive and witness read; no native replay"}
record.update(agent_id="agent-8af61d3d52e94198b2d2a0e250635bbb",run="chat-f4487ab8e6b34c8dabbdda5d676e76ed",grantSHA256="fe901fb67e5fe2c89825434bec8ce62fdb38f30410ae3c6b21f81db7fc2e57d2",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r3.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-current-originals-r3.py")])
