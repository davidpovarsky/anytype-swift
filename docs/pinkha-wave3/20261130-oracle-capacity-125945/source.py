import os,json,time
started=time.time()
rows=[]
for p in ['/','/mnt/development','/mnt/development/projects/worktrees/anytype-final-integration-20261125']:
 s=os.statvfs(p); rows.append({'path':p,'availableBytes':s.f_bavail*s.f_frsize,'freeBytes':s.f_bfree*s.f_frsize,'blockSize':s.f_frsize})
print(json.dumps({'schema':'pinkha-root-readonly-existing-path-capacity-observation-v1','observedUnix':started,'finishedUnix':time.time(),'rows':rows,'childrenSpawned':0,'writes':0,'admissionConferred':False}))
