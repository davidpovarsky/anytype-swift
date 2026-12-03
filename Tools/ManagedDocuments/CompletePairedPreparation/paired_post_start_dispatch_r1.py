#!/usr/bin/env python3
"""One root-authorized DATA delivery, frozen POST, and exec of original b593."""
import argparse
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shlex
import stat
import subprocess
import sys
import time

B = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
I, C = B/'complete-direct-mac-r2-input', B/'complete-direct-mac-r1-control'
G = '/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202'
PY = '/opt/homebrew/Cellar/python@3.12/3.12.16/Frameworks/Python.framework/Versions/3.12/bin/python3.12'
POST = C/'materialize_post_start_admissions_r2.py'
POST_PIN = (19938, '2c9f7fff0df6610e8c65cdfb3489001493e8c678baa871c136f54f964a86fed6')
RELAY = C/'relay_darwin_one_hop_r2.py'
RELAY_PIN = (44693, '00c1196a6a2ac9700562e86558ae222013c9a3e7153077264d4e339093d17aa3')
SSH = ['/usr/bin/ssh', '-T', '-oBatchMode=yes', '-oStrictHostKeyChecking=yes',
       '-oUpdateHostKeys=no', '-oExitOnForwardFailure=yes', '-oConnectTimeout=10',
       '-oConnectionAttempts=1', '-oServerAliveInterval=5', '-oServerAliveCountMax=2',
       '-oControlMaster=no', '-oControlPersist=no', '-oForkAfterAuthentication=no',
       '-oStdinNull=no', '-S', 'none', '-oForwardAgent=no', '-oForwardX11=no',
       '-oPermitLocalCommand=no']
MAX = 128 << 10
STOP = None


def need(ok, code):
    if not ok:
        raise RuntimeError(code)


def budget():
    need(STOP is None or time.monotonic() < STOP, 'outer-preparation-deadline')


def data(v):
    return (json.dumps(v, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def decode(raw):
    def pairs(rows):
        value = {}
        for k, v in rows:
            need(k not in value, 'duplicate-json-key')
            value[k] = v
        return value
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(RuntimeError('nonfinite-json')))


def utc(s):
    v = datetime.fromisoformat(s)
    need(v.tzinfo is not None and v.utcoffset() == timedelta(0), 'UTC-required')
    return v


def pin(p, raw):
    return {'path': str(p), 'bytes': len(raw), 'sha256': sha(raw)}


def read(row, owner=501, maximum=MAX, private=True):
    budget()
    need(set(row) == {'path', 'bytes', 'sha256'}, 'closed-file-pin')
    p = Path(row['path'])
    need(p.is_absolute() and p.resolve() == p, 'canonical-file')
    parent = p.parent.lstat()
    need(stat.S_ISDIR(parent.st_mode) and (not private or parent.st_uid == 501) and
         not parent.st_mode & (0o077 if private else 0o022), 'protected-parent')
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        s = os.fstat(fd)
        need(stat.S_ISREG(s.st_mode) and s.st_uid == owner and s.st_nlink == 1 and
             not s.st_mode & (0o077 if private else 0o022) and
             0 < s.st_size == row['bytes'] <= maximum, 'protected-bounded-file')
        with os.fdopen(os.dup(fd), 'rb') as f:
            raw = f.read(maximum+1)
        t = os.fstat(fd)
        need(all(getattr(s,k) == getattr(t,k) for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','st_nlink','st_mode','st_uid')) and
             len(raw) == row['bytes'] and sha(raw) == row['sha256'], 'exact-file-custody')
        budget()
        return raw
    finally:
        os.close(fd)


def write(p, raw):
    budget()
    need(0 < len(raw) <= MAX and p.parent.resolve() == p.parent and
         p.parent.stat().st_uid == 501 and not p.parent.stat().st_mode & 0o077,
         'private-output-parent')
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    row = pin(p, raw)
    need(read(row) == raw, 'output-readback')
    dfd = os.open(p.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
    budget()
    return row


def call(argv, seconds, body=None, limit=512 << 10):
    remaining = STOP-time.monotonic()
    need(remaining > 0, 'outer-preparation-deadline')
    r = subprocess.run(argv, input=body, capture_output=True, timeout=min(seconds, remaining), check=False)
    need(len(r.stdout) <= limit and len(r.stderr) <= 64 << 10, 'bounded-controlled-output')
    need(r.returncode == 0, 'owned-preparation-child-failed')
    return r.stdout


def remote(code, seconds=15, body=None):
    command = 'sudo -n -u ubuntu -H /usr/bin/python3 -I -c '+shlex.quote(code)
    return call(SSH+['development-server', command], seconds, body)


def useful(start, end):
    now = datetime.now(timezone.utc)
    age = (now-utc(start['startedUTC'])).total_seconds()
    left = (utc(end)-now).total_seconds()
    need(0 <= age <= 60 and left > 295, 'original-strict-window-lost')
    return age, left


def main():
    global STOP
    a = argparse.ArgumentParser()
    a.add_argument('--request', required=True)
    a.add_argument('--request-sha256', required=True)
    a.add_argument('--self-sha256', required=True)
    args = a.parse_args()
    need(sys.platform == 'darwin' and os.getuid() == os.geteuid() == 501 and
         str(Path(sys.executable).resolve()) == PY, 'normal-pinned-m1-python-required')
    os.umask(0o077)
    sys.dont_write_bytecode = True
    STOP = time.monotonic()+75
    self_pin = {'path': str(Path(__file__).resolve()), 'bytes': Path(__file__).stat().st_size, 'sha256': args.self_sha256}
    read(self_pin)
    request_pin = {'path': args.request, 'bytes': Path(args.request).lstat().st_size, 'sha256': args.request_sha256}
    q = decode(read(request_pin))
    need(set(q) == {'contract','state','controlSHA256','issuedUTC','preparationDeadlineUTC','sourceReview',
         'preNativePreparationReceipt','ownerCoordinationReceipt','rootMacWindowReceipt',
         'incrementalDiskBytes','systemMarginBytes','remainingPeerGrowthBytes','transportAllowanceBytes'}, 'closed-root-request')
    need(q['contract'] == 'pro02-root-paired-post-start-dispatch-v1' and
         q['state'] == 'ROOT_AUTHORIZED_ONE_POST_AND_ORIGINAL_RELAY' and q['controlSHA256'] == args.self_sha256,
         'root-single-dispatch-authorization')
    now = datetime.now(timezone.utc)
    need(utc(q['issuedUTC']) <= now < utc(q['preparationDeadlineUTC']) <= utc(q['issuedUTC'])+timedelta(seconds=300), 'fresh-root-request')
    STOP = min(STOP, time.monotonic()+(utc(q['preparationDeadlineUTC'])-now).total_seconds())
    need(q['incrementalDiskBytes'] == 512 << 20 and q['systemMarginBytes'] == 5 << 30 and
         q['remainingPeerGrowthBytes'] == 2 << 30 and q['transportAllowanceBytes'] == 64 << 20,
         'exact-short-window-root-resource-plan')
    for key in ('sourceReview','ownerCoordinationReceipt','rootMacWindowReceipt','preNativePreparationReceipt'):
        need(type(decode(read(q[key]))) is dict, 'exact-root-proof')
    read({'path': str(POST), 'bytes': POST_PIN[0], 'sha256': POST_PIN[1]})
    read({'path': str(RELAY), 'bytes': RELAY_PIN[0], 'sha256': RELAY_PIN[1]})
    stage = decode(read({'path': str(B/'complete-direct-mac-r1-input/static-stage-receipt.json'), 'bytes': 23624,
                        'sha256': '739ea5a5e3cbb186835d702f8f471482af1857b695077abe89c5a144f3e91c36'}))
    for key in ('python','ssh'):
        s = stage[key]
        read({k:s[k] for k in ('path','bytes','sha256')}, owner=s['uid'], maximum=512<<20, private=False)
    effective = {}
    for line in call(SSH+['-G','development-server'],5).decode().splitlines():
        key, _, value = line.partition(' ')
        effective.setdefault(key.lower(),[]).append(value.strip())
    for key in ('localforward','remoteforward','dynamicforward','proxycommand','proxyjump','localcommand','remotecommand','setenv'):
        need(all(v in ('','none') for v in effective.get(key,[])), 'inherited-ssh-action-refused')
    need(effective.get('clearallforwardings',['no'])[0] in ('no','false') and
         effective.get('sessiontype',['default'])[0] == 'default', 'original-ssh-session-policy')
    need({k:effective.get(k,['none'])[0] for k in stage['aliasMetadata']} == stage['aliasMetadata'] and
         all(len(effective.get(k,['none'])) == 1 for k in stage['aliasMetadata']), 'same-original-ssh-alias')
    # This finite read waits only for the separately dispatched original native start; no native launch here.
    fetch = '''import base64,hashlib,json,os,pathlib,stat,time
assert os.getuid()==os.geteuid()==1000
d=pathlib.Path(%r)/'native-runtime-r2'
end=time.monotonic()+30
def candidate(name):
 p=d/name
 assert p.resolve()==p
 try:
  ps=p.parent.lstat();assert stat.S_ISDIR(ps.st_mode) and ps.st_uid==1000 and not ps.st_mode&0o077
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 except FileNotFoundError:return None
 try:
  s=os.fstat(fd);assert stat.S_ISREG(s.st_mode) and s.st_uid==1000 and s.st_nlink==1 and not s.st_mode&0o077 and 0<=s.st_size<=131072
  with os.fdopen(os.dup(fd),'rb') as f:raw=f.read(131073)
  t=os.fstat(fd)
  if not raw or len(raw)!=s.st_size or not all(getattr(s,k)==getattr(t,k) for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns','st_nlink','st_mode','st_uid')):return None
  try:value=json.loads(raw)
  except (ValueError,UnicodeError):return None
  assert type(value) is dict
  return raw,value,{'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'base64':base64.b64encode(raw).decode()}
 finally:os.close(fd)
while True:
 assert time.monotonic()<end
 start=candidate('start.json');inp=candidate('input.json') if start else None
 if start and inp:
  expected={k:inp[2][k] for k in ('path','bytes','sha256')}
  assert start[1].get('input')==expected
  # Recheck complete immutable bytes across two observations; no mutation or runtime replay occurs.
  again_start=candidate('start.json');again_input=candidate('input.json')
  if again_start and again_input and again_start[0]==start[0] and again_input[0]==inp[0]:
   out={'input.json':inp[2],'start.json':start[2]};break
 time.sleep(0.1)
print(json.dumps(out,sort_keys=True))
''' % G
    originals = decode(remote(fetch,40))
    need(set(originals) == {'input.json','start.json'}, 'closed-native-copy-envelope')
    copies = {}
    for old, name in (('input.json','native-input.json'),('start.json','native-start.json')):
        row = originals[old]
        need(set(row) == {'path','bytes','sha256','base64'} and row['path'] == G+'/native-runtime-r2/'+old, 'original-google-native-path')
        raw = base64.b64decode(row['base64'],validate=True)
        need(0 < len(raw) == row['bytes'] <= MAX and sha(raw) == row['sha256'], 'unchanged-native-DATA-copy')
        copies[name] = write(I/name, raw)
    start = decode(read(copies['native-start.json']))
    useful(start,start['nativeDeadlineUTC'])
    post_request = {k:q[k] for k in ('sourceReview','preNativePreparationReceipt','ownerCoordinationReceipt',
                    'rootMacWindowReceipt','incrementalDiskBytes','systemMarginBytes','remainingPeerGrowthBytes')}
    now = datetime.now(timezone.utc)
    post_request.update(contract='pro02-root-post-start-preparation-request-v1',state='ROOT_AUTHORIZED_ONE_POST_START_MATERIALIZATION',
                        controlSHA256=POST_PIN[1],issuedUTC=now.isoformat(),preparationDeadlineUTC=q['preparationDeadlineUTC'],
                        nativeInput=copies['native-input.json'],nativeStart=copies['native-start.json'])
    post_request_pin = write(I/'root-post-start-request.json',data(post_request))
    reply = decode(call([PY,'-I',str(POST),'--request',post_request_pin['path'],'--request-sha256',post_request_pin['sha256'],
                         '--self-sha256',POST_PIN[1]],30,limit=MAX))
    receipt = decode(read(reply['receipt']))
    need(receipt['state'] == 'MATERIALIZED_REQUIRES_GOOGLE_COPY_READBACK_AND_ROOT_RELAY_DISPATCH', 'original-post-success-required')
    need(len(receipt['outputs']) == 4, 'four-post-admissions-required')
    for row in receipt['outputs']:
        read(row)
    end = receipt['effectiveDeadlineUTC']
    useful(start,end)
    export = receipt['googleHostAdmissionCopy']
    raw = read(export['localExport'])
    target = export['requiredGoogleDestination']
    need(target == pin(Path(G)/'native-runtime-r2-input/google-host-admission.json',raw), 'fixed-google-admission-destination')
    install = '''import hashlib,json,os,pathlib,stat,sys
assert os.getuid()==os.geteuid()==1000
q=json.loads(sys.stdin.buffer.read(262145));assert set(q)=={'path','bytes','sha256','base64'}
import base64
raw=base64.b64decode(q['base64'],validate=True);assert 0<len(raw)==q['bytes']<=131072 and hashlib.sha256(raw).hexdigest()==q['sha256']
p=pathlib.Path(%r)/'native-runtime-r2-input/google-host-admission.json';assert str(p)==q['path'] and p.resolve()==p
s=p.parent.lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==1000 and not s.st_mode&0o077
fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
with os.fdopen(fd,'rb') as f:
 s=os.fstat(f.fileno());b=f.read(131073);assert stat.S_ISREG(s.st_mode) and s.st_uid==1000 and s.st_nlink==1 and not s.st_mode&0o077 and b==raw
dfd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
try:os.fsync(dfd)
finally:os.close(dfd)
print(json.dumps({'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'uid':s.st_uid,'mode':oct(stat.S_IMODE(s.st_mode)),'nlink':s.st_nlink},sort_keys=True))
''' % G
    actual = decode(remote(install,15,data({**target,'base64':base64.b64encode(raw).decode()})))
    need(actual == {**target,'uid':1000,'mode':'0o600','nlink':1}, 'google-copy-readback-required')
    relay_pin = next(row for row in receipt['outputs'] if row['path'] == str(I/'relay-admission.json'))
    read(relay_pin)
    read({'path': str(RELAY), 'bytes': RELAY_PIN[0], 'sha256': RELAY_PIN[1]})
    free = os.statvfs(B)
    free_bytes = free.f_bavail*free.f_frsize
    required = sum(q[k] for k in ('incrementalDiskBytes','systemMarginBytes','remainingPeerGrowthBytes','transportAllowanceBytes'))
    need(free_bytes >= required, 'fresh-root-disk-with-transport-allowance')
    age, left = useful(start,end)
    handoff = {'contract':'pro02-root-original-relay-dispatch-receipt-v1','state':'PREPARATION_CLOSED_ABOUT_TO_EXEC_ORIGINAL_RELAY',
               'createdUTC':datetime.now(timezone.utc).isoformat(),'control':self_pin,'request':request_pin,
               'nativeCopies':copies,'postReceipt':reply['receipt'],'googleHostInstalledAndReadBack':actual,
               'relayAdmission':relay_pin,'nativeDeadlineUTC':start['nativeDeadlineUTC'],'effectiveDeadlineUTC':end,
               'nativeAgeSeconds':age,'remainingSeconds':left,'freeDiskBytes':free_bytes,'requiredDiskBytes':required,
               'nativeInvocations':0,'postInvocations':1,'relayInvocationsAuthorized':1,'relayExitObserved':False,
               'runtimeQualified':False,'deadlineReset':False,'retryAuthorized':False}
    handoff_pin = write(I/'root-relay-dispatch-receipt.json',data(handoff))
    useful(start,end)
    print(json.dumps({'state':handoff['state'],'receipt':handoff_pin,'relayAdmission':relay_pin}),flush=True)
    budget()
    need(datetime.now(timezone.utc) < utc(q['preparationDeadlineUTC']), 'root-preparation-grant-expired')
    useful(start,end)
    os.execv(PY,[PY,'-I',str(RELAY),'--admission',relay_pin['path'],'--admission-sha256',relay_pin['sha256']])


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'state':'REFUSED_NO_RETRY','failureType':type(error).__name__,
                          'code':str(error) if type(error) is RuntimeError else 'root-delivery-or-dispatch-refused'}),file=sys.stderr)
        raise SystemExit(1)
