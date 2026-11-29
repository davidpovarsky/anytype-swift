import os,json,subprocess,stat,time
out={'schema':'pinkha-w1-fixed-filesystem-capacity-observation-v1','observedUTC':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'mutations':0,'projectPayloadReads':0,'filesystems':[]}
for path in ('/','/mnt/development'):
 s=os.stat(path);v=os.statvfs(path);major,minor=os.major(s.st_dev),os.minor(s.st_dev)
 sysdir='/sys/dev/block/%d:%d'%(major,minor)
 row={'path':path,'device':s.st_dev,'major':major,'minor':minor,'filesystemBytes':v.f_blocks*v.f_frsize,'freeBytes':v.f_bfree*v.f_frsize,'availableBytes':v.f_bavail*v.f_frsize,'fragmentBytes':v.f_frsize,'blockBytes':v.f_bsize,'systemDevicePath':os.path.realpath(sysdir)}
 for name in ('size','start','partition','ro'):
  try:
   with open(sysdir+'/'+name,'rb') as f:b=f.read(129)
   if len(b)>128:raise RuntimeError('bounded geometry scalar')
   row[name]=b.decode().strip()
  except FileNotFoundError:row[name]=None
 if row['partition'] is not None:
  parent=os.path.dirname(os.path.realpath(sysdir));row['parentSystemDevicePath']=parent
  with open(parent+'/size','rb') as f:b=f.read(129)
  if len(b)>128:raise RuntimeError('bounded parent geometry scalar')
  row['parentSectors512']=int(b)
 out['filesystems'].append(row)
with open('/proc/self/mountinfo','rb') as f:data=f.read(131073)
if len(data)>131072:raise RuntimeError('bounded mount metadata')
out['matchingMountRows']=[line.decode() for line in data.splitlines() if line.split()[4] in (b'/',b'/mnt/development')]
print(json.dumps(out,sort_keys=True),flush=True)
