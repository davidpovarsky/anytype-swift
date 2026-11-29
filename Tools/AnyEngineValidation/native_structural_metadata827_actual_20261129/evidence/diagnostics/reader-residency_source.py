import os,sys,stat,json,resource
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CPU,(4,5))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
fd=os.open("/proc/self/status",os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
try:
 data=os.read(fd,16385)
 if len(data)>16384: raise RuntimeError("bounded self status")
finally: os.close(fd)
rows={}
for line in data.decode("ascii").splitlines():
 if line.startswith(("VmRSS:","VmHWM:","VmSize:")):
  k,v,unit=line.split()
  if unit!="kB": raise RuntimeError("self status units")
  rows[k[:-1]+"Bytes"]=int(v)*1024
s={"schema":"pinkha-sdk827-reader-residency-observation-v1","argv":sys.argv,"rusageMaxRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"currentExecMemory":rows,"stdoutKind":stat.S_IFMT(os.fstat(1).st_mode),"stdoutIsPipe":stat.S_ISFIFO(os.fstat(1).st_mode),"limits":{"as":resource.getrlimit(resource.RLIMIT_AS),"cpu":resource.getrlimit(resource.RLIMIT_CPU),"nofile":resource.getrlimit(resource.RLIMIT_NOFILE),"fsize":resource.getrlimit(resource.RLIMIT_FSIZE)},"auditBytesRead":0,"targetWrites":0,"children":0}
os.write(1,(json.dumps(s,sort_keys=True)+"\n").encode("ascii"))
