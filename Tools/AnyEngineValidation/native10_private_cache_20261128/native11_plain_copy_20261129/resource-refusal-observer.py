import os,stat,time,json
paths=['/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed_native10_plain_lower.py','/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/enter_failed_native10_plain_lower.py','/var/lib/pinkha-e-failed-native10-plain-copy-20261129-attempt1']
out={'schema':'pinkha-plain-copy-installation-resource-refusal-observation-v1','observedUTC':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'rootNativeAdmissionBytes':2281701376,'developmentNativeAdmissionBytes':1577058304,'paths':[],'payloadReads':0,'filesWritten':0,'children':0,'processProbes':0}
for key,path in [('rootFreeBytes','/'),('developmentFreeBytes','/mnt/development')]:
 s=os.statvfs(path);out[key]=s.f_bavail*s.f_frsize
for path in paths:
 try:
  s=os.lstat(path);out['paths'].append({'path':path,'absent':False,'owner':[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]})
 except FileNotFoundError:out['paths'].append({'path':path,'absent':True})
print(json.dumps(out,sort_keys=True),flush=True)
