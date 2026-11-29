import os,sys,stat,json,resource,time
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CPU,(4,5))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
s={"schema":"pinkha-sdk827-reader-prelude-observation-v1","argv":sys.argv,"maxRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"stdoutKind":stat.S_IFMT(os.fstat(1).st_mode),"stdoutIsPipe":stat.S_ISFIFO(os.fstat(1).st_mode),"selfUID":os.geteuid(),"selfGID":os.getegid(),"filesRead":0,"targetWrites":0,"children":0}
os.write(1,(json.dumps(s,sort_keys=True)+"\n").encode("ascii"))
