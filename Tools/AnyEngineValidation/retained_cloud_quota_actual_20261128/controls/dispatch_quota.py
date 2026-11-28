#!/usr/bin/env python3
"""Bind the exact source-only quota packet and require a separately granted native window."""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
import time

ROOT = Path('/mnt/development/projects/evidence/pinkha-n-retained-cloud-quota-preparation-20261128-attempt1')
OUT = Path('/mnt/development/projects/evidence/pinkha-n-retained-cloud-quota-20261128-attempt1')
CONTROLLER = ROOT/'observe_retained_cloud_quota.py'
PINS = {
    'observe_retained_cloud_quota.py': {'bytes':44159,'sha256':'5f5cb79e5bb303a18b55cb1c04b2b049af0075ce7f119d2a69674b6c13b88692'},
    'QUOTA_OBSERVATION_PLAN.json': {'bytes':8525,'sha256':'b231fa2f6fc13261e352bb525a693e2a00a36f8c08dd566e175af7876646689d'},
    'SOURCE_SCHEMA_REVIEW.json': {'bytes':794,'sha256':'1983a89b7237476ffd44582389281e0224b840d3b15873950e78a5cf5fc5748d'},
    'prepare-source.py': {'bytes':81016,'sha256':'a50a83d852f54e86e309e5280d17b328e216404b6f01e93140a595424c6ab0b8'},
}
START = time.monotonic()
def require(ok,message):
    if not ok:
        raise RuntimeError(message)
def read(path,maximum):
    require(time.monotonic()-START<20,'finite bootstrap')
    def identity(value):
        return (value.st_dev,value.st_ino,value.st_mode,value.st_nlink,value.st_uid,value.st_gid,
                value.st_size,value.st_blocks,value.st_atime_ns,value.st_mtime_ns,value.st_ctime_ns)
    before=path.lstat()
    expected=identity(before)
    require(path.resolve()==path and stat.S_ISREG(before.st_mode) and before.st_nlink==1 and
            0<before.st_size<=maximum,'bounded physical control')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
    with os.fdopen(fd,'rb') as stream:
        require(identity(os.fstat(stream.fileno()))==expected,'control descriptor nanosecond identity')
        raw=stream.read(before.st_size+1)
        require(identity(os.fstat(stream.fileno()))==expected,'stable descriptor nanosecond identity')
    require(identity(path.lstat())==expected and len(raw)==before.st_size,'complete stable control')
    return raw,expected
def free(path):
    value=os.statvfs(path)
    return value.f_bavail*value.f_frsize


require(__debug__ and os.geteuid()==0 and os.uname().nodename=='torah-social','fixed ordinary Oracle identity')
require(len(sys.argv)==3 and all(re.fullmatch('[0-9a-f]{64}',value) for value in sys.argv[1:]),
        'caller-pinned actual source receipt and exact reviewed bootstrap SHA')
require(ROOT.resolve()==ROOT and stat.S_ISDIR(ROOT.lstat().st_mode) and not os.path.lexists(OUT),
        'fixed source and fresh quota observation output')
self_path=Path(__file__).absolute()
self_raw,self_before=read(self_path,131072)
require(self_path==ROOT/'dispatch_quota.py' and hashlib.sha256(self_raw).hexdigest()==sys.argv[2],
        'exact reviewed quota bootstrap')
receipt_raw,receipt_before=read(ROOT/'source-preparation-result.json',131072)
require(len(receipt_raw)==4671 and hashlib.sha256(receipt_raw).hexdigest()==sys.argv[1] and
        sys.argv[1]=='fbced3fb6a9d3160eb8e9b53412744f3e7e8d7a90b52e89ba7ced9328f08e9a2',
        'actual original quota source preparation')
receipt=json.loads(receipt_raw)
require(receipt['status']=='PASS_SOURCE_ONLY_RETAINED_QUOTA_PREPARATION' and
        receipt['errors']==receipt['completionErrors']==[] and receipt['children']==0 and
        receipt['nativeInvocations']==receipt['compilerInvocations']==receipt['testInvocations']==0 and
        receipt['accountPayloadReads']==receipt['nativeExecutableReads']==0 and
        receipt['runtimeStatus']=='NOT_RUN' and receipt['allPublicInputsUnchanged'] is True and
        receipt['sourceFiles']==PINS,'complete actual source-only packet; no runtime acceptance')
observed={}
for name,pin in PINS.items():
    raw,before=read(ROOT/name,131072)
    require(len(raw)==pin['bytes'] and hashlib.sha256(raw).hexdigest()==pin['sha256'],
            'exact quota source member '+name)
    if name.endswith('.py'):
        ast.parse(raw,filename=str(ROOT/name))
    observed[name]=(raw,before)
plan=json.loads(observed['QUOTA_OBSERVATION_PLAN.json'][0])
review=json.loads(observed['SOURCE_SCHEMA_REVIEW.json'][0])
require(plan['protocol']=='pinkha-retained-cloud-quota-observation-plan-v1' and plan['output']==str(OUT) and
        plan['account']['dataDir']=='/var/lib/pinkha-w1-cloud-filesv2-20261127/attempt2/alice' and
        plan['account']['id']=='AAgW9UF9iqUH1KrjQcAz5K2FDCc9kQgniwmnK2rei1M5ah2H' and
        plan['native']['sha256']=='84a4432a0f6b330444dc35f1cf024d95fe9eea1e4e8eb3e2dfb1b99dcb24e974' and
        plan['sourceFiles']==1638 and plan['sdkSourceFiles']==750 and
        plan['resourcePolicy']['maximumQuotaGETs']==plan['resourcePolicy']['maximumNativeProcesses']==1 and
        plan['resourcePolicy']['rootFloorBytes']==2*1024**3 and
        plan['resourcePolicy']['rootAdmissionReserveBytes']==128*1024**2 and
        plan['resourcePolicy']['developmentFloorBytes']==512*1024**2 and
        plan['resourcePolicy']['developmentAdmissionReserveBytes']==32*1024**2 and
        plan['resourcePolicy']['outerSeconds']==480,'same exact retained account/read scope and original admission')
require(review['status']=='PASS_SOURCE_PARSE_AND_ACTUAL_PUBLIC_SCHEMA_ONLY' and
        review['controller']==PINS['observe_retained_cloud_quota.py'] and
        review['plan']==PINS['QUOTA_OBSERVATION_PLAN.json'] and review['controllerMainOrNativeInvocations']==0 and
        review['accountPayloadReads']==review['nativeExecutableReads']==review['sourcePayloadReads']==0,
        'source parse/schema review remains distinct from actual observation')
require(free('/')>=(2048+128)*1024**2 and free('/mnt/development')>=(512+32)*1024**2,
        'fresh unchanged quota native storage gates')
for name,item in observed.items():
    require(read(ROOT/name,131072)==item,'source unchanged immediately before exec')
require(read(ROOT/'source-preparation-result.json',131072)==(receipt_raw,receipt_before) and
        read(self_path,131072)==(self_raw,self_before),'actual receipt and bootstrap unchanged before exec')
signal.pthread_sigmask(signal.SIG_UNBLOCK,{signal.SIGTERM,signal.SIGINT})
os.execv(sys.executable,[sys.executable,'-B',str(CONTROLLER),
    '--self-sha256',PINS['observe_retained_cloud_quota.py']['sha256'],
    '--plan-sha256',PINS['QUOTA_OBSERVATION_PLAN.json']['sha256']])
