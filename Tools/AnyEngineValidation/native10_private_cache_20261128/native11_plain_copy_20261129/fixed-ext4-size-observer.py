import os,subprocess,json,hashlib,time
out={'schema':'pinkha-w1-fixed-ext4-size-metadata-v1','observedUTC':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'filesystemMutations':0,'projectPayloadReads':0,'devices':[]}
for device,sectors in [('/dev/sda1',102758367),('/dev/sdb',216006656)]:
 p=subprocess.run(['/usr/sbin/dumpe2fs','-h',device],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5,check=False)
 if len(p.stdout)>16384 or len(p.stderr)>2048:raise RuntimeError('bounded superblock metadata output')
 if p.returncode:raise RuntimeError('superblock observer failure '+p.stderr.decode()[:512])
 wanted=('Block count:','Block size:','Reserved block count:','Free blocks:','Filesystem features:')
 rows=[line for line in p.stdout.decode().splitlines() if line.startswith(wanted)]
 nums={}
 for line in rows:
  key,value=line.split(':',1)
  if key!='Filesystem features':nums[key]=int(value.strip())
 if not ('Block count' in nums and 'Block size' in nums):raise RuntimeError('required original size metadata')
 out['devices'].append({'device':device,'metadataRows':rows,'wholeOriginalStdoutBytes':len(p.stdout),'wholeOriginalStdoutSHA256':hashlib.sha256(p.stdout).hexdigest(),'deviceBytes':sectors*512,'filesystemBlockBytes':nums['Block count']*nums['Block size'],'unallocatedTrailingBytes':sectors*512-nums['Block count']*nums['Block size']})
print(json.dumps(out,sort_keys=True),flush=True)
