import os,json,datetime,signal,socket
signal.alarm(10)
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
def absent(n,group=False):
 assert type(n) is int and n>1
 try:(os.killpg if group else os.kill)(n,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
r={"schema":"pinkha.dictionary-exact-observer-post-return-closure/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":71206,"pgid":71206,"pidAbsent":absent(71206),"groupAbsent":absent(71206,True),"nonzeroSignalsSent":False,"otherMacProbes":False,"archiveReadOrCopy":False,"nativeOrResolverInvocations":0,"sourceOrLeaseWrites":False}
print(json.dumps(r,sort_keys=True))
signal.alarm(0)
assert r["pidAbsent"] and r["groupAbsent"]
