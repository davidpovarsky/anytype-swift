import json, os, resource, signal, time
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CPU,(2,3))
resource.setrlimit(resource.RLIMIT_NOFILE,(16,16))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
signal.alarm(5)
rows=[]
for path in ('/','/mnt/development'):
 s=os.statvfs(path)
 rows.append({'path':path,'availableBytes':str(s.f_bavail*s.f_frsize),'freeBytes':str(s.f_bfree*s.f_frsize),'blockSize':str(s.f_frsize)})
print(json.dumps({'schema':'pinkha-root-capacity-after-gnu5-install-refusal-v1','atNs':str(time.time_ns()),'rows':rows,'payloadBytesRead':0,'childrenStarted':0,'targetWrites':0},separators=(',',':')))
