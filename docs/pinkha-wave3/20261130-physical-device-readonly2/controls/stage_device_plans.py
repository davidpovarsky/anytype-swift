import os,sys,stat,time,json,hashlib,base64,zlib,signal
from pathlib import Path
PAYLOAD="eNq9V0tv40YMvudXBD6vN/N+9JYUWLSHIsVuix7qIuC8YnUVyZDkpOli/3s5kiw7jh0kSNKToOEMyflIfuR8Ozk9nRVViP/Mfjj9hj/46+uqa+ryc113uDg7+72NTXt2Q8/cuihDe7Yqqq9LmMNqVcZ5E8sIbf5CqKvyfj6ebueMMEUpJ3N2dgNFNfswaO/qDsqL+y62qJwqJsf1VJT90p/97+noTC9CG9AVt/FX6JbZoxBvCx/bjw16OL9D7+u7j3+39cZEf2Y17n0j78+eY/O66C7K2mWzzjjrnAwxaatAoDLvohDSaKGIxB/nqQmO7R53Iyiaq53VdglMqqwzJeGDAw4KKNE0SM3w41UCqbjwRCXmwMrEmdOacYumkzLJB+W4BKtno9LvH54PMay7Zd0U/8bwvyH8hMkdgIXh1PEYwTrNTdLSW8e0t0oHCWBVskRZ5+0hgI2xhwEWUopgWeSeeeupNYJoFiWxjEcRNCfgQSLIzHHnRNKEes5YItEpLaOcAO6/f52MUM9cHYre8Fhgrw4k+vptUZ2eLmatX8YbWODKYjbi3mfoBvwR9CFh57d0MfswHNyinA93zTo+EAwas6rpBAYtDstjpCZJUd3WHtOnrtq8gY7LY6TL2Hz56RwhHg5b4Z3UhlJJhFOGCwmeRG0sgi5lsEYzYTVzjnhQRFGZcmipkMkkEGx7g7sGL/lQt7Za4zGTrFHgjYvcKpq48gaYx2xjKWTLPjHjNdNRe6UpD04qFojkbtJdr7vVuvvcXz8rfjrHRzy2cG9Te9Lo65sbqMKXiKiEHiZOtsbwGluB3QhKLMhPZV03PV1mEaNCY+YrYTZnHTp222N/Xpb1HVQ+TrsNN0aRzdaqRhtN7C77u+1FPbt92RTXRQXlOWbAnvhrvPdLLNJf1l1vK4sTlO2UNBmHY8IVFM0FQvlz1SL1l/viHtHL5rfYdvui+q6Kzafs08W6CmX8cVkj0Pu7Roo59z6uugzAtGFRfV9MjefV1f1k1Q2ZsBOO+bYqduvueBXl7Ln/VDeXWx17UdgWVBb0vgz4DvFavBkV+2zEd1f9uaudS7UfV/ejw33oNplGjaF6Wh4Y9a3KPWv9PqFXd3/0XPbOCBxr94cun/v1oau/luYfXv3tKekobb+cqbKZSzSzl7CblL7IHj4u20H4pQOknevnV/WLyOEBM/VOk4EVpu4c/ynaDh2YZs/NWPRoKHqyLKZB480Ho2ea3RmOlI0heC419j+cQq3jwUOQTEhFQQZQkhsJVGwPb0ajoZBPHo1Gry3jYTQaJ8/jAK/brg7374vmARs70EmZvOPMO5t4nhZyzxApymgNxZnBWGJYwJn+MXQIijiAnMMKRyLwwhrGVXA4ozIhdOA64XgiGZY/Zc76EKgMxErcw4gNnnGQDoR/JnL1jSuqGK6WEZruqsX2VHWFb69ylYQrLFzcEd87T1/uww7yRgTDudYuMZ4Qvagd8qe0xvmEHJqCpdJSox8jr/hh6DX2cXx8JRVClJiHgCzr8bEQQsDGjiKVEpcqORfxbRZ9iM4KCxqDI02k8Dzo90btbZPup9F3RfwFpneAjphoCZ+hhAaqrML0E9Ryqx2OxMxIj49TkrAZHWAHbhQ/BPQr5+6XAH0du+OP8HdC+GmbuzlMSRTIftFg+jJMK6IlxVFTY2oDEnIAnZwAeAwtPmIPABsAiQfnTwEp4bhAFAlIu9SC4J7yzB0EotMILTHKU2FwWOWAlxBIujhrvBTYY2/vd8T1qMndx74K4Ix0BkuUU8NwZo8hGWeoM9oTpGPKESZ6gJQtOwArlQCB28CiMQLDwx02Kp6ocI5BRHAFcjCGKeGzIDJ8MWDeJk8lhjdhzyMjrCf5kf/95D8VF70W"
EXPECTED_BYTES=4932
EXPECTED_SHA="4d45c3162e42a2bf773f2ab2904030a482d4c5c32117c8e340c6f702f348baa3"
BASE=Path('/Users/m1/builds/pinkha-apple-release-readonly-controls-20261130-2/main')
FLOOR=2147483648
FRESH=2282749952
CAP=1048576
started=time.time();signal.alarm(45)
def need(ok,msg):
 if not ok: raise RuntimeError(msg)
def free():
 s=os.statvfs('/System/Volumes/Data');return s.f_bavail*s.f_frsize
def meta(s):
 return {k:str(getattr(s,k)) if k.endswith('_ns') else getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_blocks','st_mtime_ns','st_ctime_ns')}
record={'schema':'pinkha-existing-apple-readonly-device-plan-stage-v1','startedAt':started,'status':'NOT_ADMITTED','children':0,'AppleGETs':0,'builds':0,'keychainMutations':0,'requiredAdmissionBytes':FRESH,'liveFloorBytes':FLOOR,'ownedCapBytes':CAP,'files':[]}
created=False
try:
 need(sys.platform=='darwin' and os.uname().machine=='arm64' and (os.geteuid(),os.getegid())==(501,20),'Exact original Mac identity')
 record['freeBefore']=free();need(record['freeBefore']>=FRESH,'Unchanged original source admission')
 raw=zlib.decompress(base64.b64decode(PAYLOAD));need(len(raw)==EXPECTED_BYTES and hashlib.sha256(raw).hexdigest()==EXPECTED_SHA,'Frozen source envelope')
 d=json.loads(raw);idx=d['index'];need(idx['controlRoot']==str(BASE) and idx['totalBytes']<=CAP and len(idx['files'])==2,'Exact finite source index')
 need(BASE.resolve(strict=True)==BASE and stat.S_ISDIR(BASE.lstat().st_mode) and not BASE.is_symlink() and (BASE.lstat().st_uid,BASE.lstat().st_gid)==(501,20) and stat.S_IMODE(BASE.lstat().st_mode)==0o700,'Exact previously staged private controls directory')
 need({p.name for p in BASE.iterdir()}=={r['relativePath'] for r in d['existing']} and len(d['existing'])==6,'Exact existing six files; no previously staged device invocation')
 q=Path('/Users/m1/builds/pinkha-apple-devices-readonly-20261130-2');need(not q.exists() and not q.is_symlink(),'Fresh devices-only output')
 need({r['relativePath'] for r in idx['files']}=={'devices.root-window.json','devices.authorized.json'},'Exactly two new role data files')
 record['existingSourceReadbacks']=[]
 for row in d['existing']:
  path=BASE/row['relativePath'];need(row['path']==str(path),'Exact existing source path')
  old=meta(path.lstat());need(stat.S_ISREG(old['st_mode']) and (old['st_uid'],old['st_gid'],old['st_nlink'])==(501,20,1) and old['st_size']==row['bytes'],'Original existing file metadata')
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   need(meta(os.fstat(fd))==old,'Existing source descriptor before');bb=b''
   while len(bb)<=row['bytes']:
    x=os.read(fd,min(65536,row['bytes']+1-len(bb)))
    if not x:break
    bb+=x
   need(len(bb)==row['bytes'] and hashlib.sha256(bb).hexdigest()==row['sha256'] and meta(os.fstat(fd))==old and meta(path.lstat())==old,'Whole existing source bytes/stat')
  finally:os.close(fd)
  record['existingSourceReadbacks'].append({'path':str(path),'bytes':row['bytes'],'sha256':row['sha256'],'metadata':old})
 for row in idx['files']:
  rel=Path(row['relativePath']);need(not rel.is_absolute() and '..' not in rel.parts and row['path']==str(BASE/rel),'Exact fixed child path')
  b=d['bodies'][row['sha256']].encode();need(len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],'Whole staged body before')
 os.umask(0o077);created=True
 allocated=BASE.lstat().st_blocks*512+sum((BASE/r['relativePath']).lstat().st_blocks*512 for r in d['existing'])
 for row in idx['files']:
  need(time.time()-started<45 and free()>=FLOOR,'Original source live floor/deadline')
  path=BASE/row['relativePath'];b=d['bodies'][row['sha256']].encode()
  fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
  try:
   n=0
   while n<len(b):n+=os.write(fd,b[n:])
   os.fsync(fd)
  finally:os.close(fd)
  old=meta(path.lstat());fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
  try:
   need(meta(os.fstat(fd))==old,'Staged descriptor before');bb=b''
   while len(bb)<=len(b):
    x=os.read(fd,min(65536,len(b)+1-len(bb)))
    if not x:break
    bb+=x
   need(bb==b and meta(os.fstat(fd))==old and meta(path.lstat())==old,'Whole staged bytes/stat after')
  finally:os.close(fd)
  allocated+=old['st_blocks']*512;need(allocated+65536<=CAP,'Original owned source cap with receipt allowance')
  record['files'].append({'path':str(path),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'metadata':old,'wholeReadback':True})
 record['ownedAllocatedBytesBeforeReceipt']=allocated;record['status']='PASS_SOURCE_STAGE_ONLY'
except BaseException as e:
 record['failure']={'type':type(e).__name__,'message':str(e)}
 if created:record['status']='FAIL_PARTIAL_STAGE_PRESERVED'
finally:
 record['freeAfter']=free();record['finishedAt']=time.time();record['durationSeconds']=record['finishedAt']-started
 if created:
  b=(json.dumps(record,indent=2,sort_keys=True)+'\n').encode();need(len(b)<=65536,'Finite staging receipt')
  path=BASE/'devices.staging-receipt.json';fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  try:
   n=0
   while n<len(b):n+=os.write(fd,b[n:])
   os.fsync(fd)
  finally:os.close(fd)
  record['receipt']={'path':str(path),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
 print(json.dumps(record,sort_keys=True),flush=True);signal.alarm(0)
raise SystemExit(0 if record['status']=='PASS_SOURCE_STAGE_ONLY' else 1)
