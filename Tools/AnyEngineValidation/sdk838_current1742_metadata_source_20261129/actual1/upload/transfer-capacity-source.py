import os,json,time
start=time.monotonic()
def need(ok,msg):
 if not ok: raise RuntimeError(msg)
need(os.uname().nodename=='torah-social' and os.uname().machine=='aarch64' and os.getuid()==os.geteuid()==0,'existing authorized Oracle')
with open('/proc/meminfo','rb') as f: raw=f.read(65537)
need(len(raw)<=65536,'bounded meminfo')
mem=int(next(x.split()[1] for x in raw.splitlines() if x.startswith(b'MemAvailable:')))*1024
root=os.statvfs('/');dev=os.statvfs('/mnt/development')
unit=max(root.f_bsize,root.f_frsize,4096)
need(unit<=65536,'existing allocation ceiling')
source=819886
transfer=((source+unit-1)//unit+1)*unit+4*unit
install=sum(((n+unit-1)//unit+1)*unit for n in (45031,562134))+65536
free=root.f_bavail*root.f_frsize
need(free>=1140850688+transfer+install and mem>=2147483648,'original SDK metadata floors plus exact transfer and installation reserves')
paths=['/var/lib/pinkha-w1-structural-sdk838-20261129-metadata-preparation1','/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1']
for path in paths:
 try: os.lstat(path)
 except FileNotFoundError: pass
 else: raise RuntimeError('exclusive current path already exists: '+path)
need(time.monotonic()-start<5,'five-second capacity observation')
print(json.dumps({'schema':'pinkha-sdk838-original-transfer-capacity-v1','status':'CAPACITY_AND_TWO_TARGET_ABSENCES_OBSERVED','atUnix':time.time(),'rootFreeBytes':free,'developmentFreeBytes':dev.f_bavail*dev.f_frsize,'MemAvailableBytes':mem,'block':unit,'transferReservation':transfer,'installationReservation':install,'originalROOTInitial':1140850688,'originalMemInitial':2147483648,'absentPaths':paths,'payloadBytesRead':0,'targetWrites':0,'children':0,'compiler':0,'tests':0,'seconds':time.monotonic()-start},sort_keys=True,separators=(',',':')))
