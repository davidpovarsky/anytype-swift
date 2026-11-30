import sys
sys.dont_write_bytecode=True
import os,json,time,resource,stat
started=time.monotonic()
deadline=started+8
rows=json.loads(r'''[{"id":"e108f055ac35da67aa47b237f35fca1d915c39e75f6d1159b1bd923cb7932c6f","name":"/pinkha-e-semantic-20261125-netcheck-1","logPath":"/var/lib/docker/containers/e108f055ac35da67aa47b237f35fca1d915c39e75f6d1159b1bd923cb7932c6f/e108f055ac35da67aa47b237f35fca1d915c39e75f6d1159b1bd923cb7932c6f-json.log"},{"id":"018d49ff9892911adf4b391dbc3f3a7aedfb4a2ac65acf1d8d785171b76b24ce","name":"/pinkha-e-semantic-20261125-any-sync-node-3-1","logPath":"/var/lib/docker/containers/018d49ff9892911adf4b391dbc3f3a7aedfb4a2ac65acf1d8d785171b76b24ce/018d49ff9892911adf4b391dbc3f3a7aedfb4a2ac65acf1d8d785171b76b24ce-json.log"},{"id":"e010915d78488d23f023ccd21a4fc7c898b9e150196eb509794d093b15c96176","name":"/pinkha-e-semantic-20261125-any-sync-filenode-1","logPath":"/var/lib/docker/containers/e010915d78488d23f023ccd21a4fc7c898b9e150196eb509794d093b15c96176/e010915d78488d23f023ccd21a4fc7c898b9e150196eb509794d093b15c96176-json.log"},{"id":"821e68698bf346a35d229b763d3f346a0e9e67367d6f0773d764777977809076","name":"/pinkha-e-semantic-20261125-any-sync-node-1-1","logPath":"/var/lib/docker/containers/821e68698bf346a35d229b763d3f346a0e9e67367d6f0773d764777977809076/821e68698bf346a35d229b763d3f346a0e9e67367d6f0773d764777977809076-json.log"},{"id":"d3a950062348612273d16ec78933034f581f4269e4b349ef62f1a306f8916a6e","name":"/pinkha-e-semantic-20261125-any-sync-node-2-1","logPath":"/var/lib/docker/containers/d3a950062348612273d16ec78933034f581f4269e4b349ef62f1a306f8916a6e/d3a950062348612273d16ec78933034f581f4269e4b349ef62f1a306f8916a6e-json.log"},{"id":"cf22d2160973a3f770a5aff86142b67f0be12d46d878a84a99c3a0bcdd1c752c","name":"/pinkha-e-semantic-20261125-any-sync-consensusnode-1","logPath":"/var/lib/docker/containers/cf22d2160973a3f770a5aff86142b67f0be12d46d878a84a99c3a0bcdd1c752c/cf22d2160973a3f770a5aff86142b67f0be12d46d878a84a99c3a0bcdd1c752c-json.log"},{"id":"d321c8aaf4eef1445e78e81fcbe8d7edd128d4f78ddb95e113a0700a6805d774","name":"/pinkha-e-semantic-20261125-any-sync-coordinator-1","logPath":"/var/lib/docker/containers/d321c8aaf4eef1445e78e81fcbe8d7edd128d4f78ddb95e113a0700a6805d774/d321c8aaf4eef1445e78e81fcbe8d7edd128d4f78ddb95e113a0700a6805d774-json.log"},{"id":"ae0db6f4a93b755da53848f238307cd58d52955af674e4a226217cf88d38c74e","name":"/pinkha-e-semantic-20261125-mongo-1-1","logPath":"/var/lib/docker/containers/ae0db6f4a93b755da53848f238307cd58d52955af674e4a226217cf88d38c74e/ae0db6f4a93b755da53848f238307cd58d52955af674e4a226217cf88d38c74e-json.log"},{"id":"3c7af169e0d526750f28a18ea30bd7cf0472b522b1e5103607e01b5904e81128","name":"/pinkha-e-semantic-20261125-redis-1","logPath":"/var/lib/docker/containers/3c7af169e0d526750f28a18ea30bd7cf0472b522b1e5103607e01b5904e81128/3c7af169e0d526750f28a18ea30bd7cf0472b522b1e5103607e01b5904e81128-json.log"},{"id":"a1b4cf7d71b4c11cc942b2fec73e82f984c53ff1273e0d624a7c3a1c4663ed4b","name":"/pinkha-e-semantic-20261125-garage-1","logPath":"/var/lib/docker/containers/a1b4cf7d71b4c11cc942b2fec73e82f984c53ff1273e0d624a7c3a1c4663ed4b/a1b4cf7d71b4c11cc942b2fec73e82f984c53ff1273e0d624a7c3a1c4663ed4b-json.log"},{"id":"d156f6f70861ce725982a09400d347c3ac49ae2f8e65bf5983ea860b8124a717","name":"/pinkha-t2-20261125-netcheck-1","logPath":"/var/lib/docker/containers/d156f6f70861ce725982a09400d347c3ac49ae2f8e65bf5983ea860b8124a717/d156f6f70861ce725982a09400d347c3ac49ae2f8e65bf5983ea860b8124a717-json.log"},{"id":"46ec6e6c14ce59dec272a05091be5942bddb2414d8ed5a6da11d6ab41d1374c3","name":"/pinkha-t2-20261125-any-sync-filenode-1","logPath":"/var/lib/docker/containers/46ec6e6c14ce59dec272a05091be5942bddb2414d8ed5a6da11d6ab41d1374c3/46ec6e6c14ce59dec272a05091be5942bddb2414d8ed5a6da11d6ab41d1374c3-json.log"},{"id":"5732dafc0a19a7869d996b982efaaad3c8ee74e54cd7af701c19bc636d68cc40","name":"/pinkha-t2-20261125-any-sync-consensusnode-1","logPath":"/var/lib/docker/containers/5732dafc0a19a7869d996b982efaaad3c8ee74e54cd7af701c19bc636d68cc40/5732dafc0a19a7869d996b982efaaad3c8ee74e54cd7af701c19bc636d68cc40-json.log"},{"id":"7d2cc3619bf1493e6d211207a8c8392e104f094442609bd28820ea08cb83d369","name":"/pinkha-t2-20261125-any-sync-node-3-1","logPath":"/var/lib/docker/containers/7d2cc3619bf1493e6d211207a8c8392e104f094442609bd28820ea08cb83d369/7d2cc3619bf1493e6d211207a8c8392e104f094442609bd28820ea08cb83d369-json.log"},{"id":"b794272e4513f73f4fc62deddf609495c7216f20689155ea8b832401bcc8840d","name":"/pinkha-t2-20261125-any-sync-node-1-1","logPath":"/var/lib/docker/containers/b794272e4513f73f4fc62deddf609495c7216f20689155ea8b832401bcc8840d/b794272e4513f73f4fc62deddf609495c7216f20689155ea8b832401bcc8840d-json.log"},{"id":"10116fc27053e2aed796e69d39738bc34f5dd4016b2ec6888f16f5affd106c46","name":"/pinkha-t2-20261125-any-sync-node-2-1","logPath":"/var/lib/docker/containers/10116fc27053e2aed796e69d39738bc34f5dd4016b2ec6888f16f5affd106c46/10116fc27053e2aed796e69d39738bc34f5dd4016b2ec6888f16f5affd106c46-json.log"},{"id":"3631912a79b81b0b1227a1eed29ff6d7fc205604950349c1eb66c6f94dcc990b","name":"/pinkha-t2-20261125-any-sync-coordinator-1","logPath":"/var/lib/docker/containers/3631912a79b81b0b1227a1eed29ff6d7fc205604950349c1eb66c6f94dcc990b/3631912a79b81b0b1227a1eed29ff6d7fc205604950349c1eb66c6f94dcc990b-json.log"},{"id":"5b245503b33e3f9216d7069fffcc0c507e9b6626b03f7d467ccf3909c518725d","name":"/pinkha-t2-20261125-redis-1","logPath":"/var/lib/docker/containers/5b245503b33e3f9216d7069fffcc0c507e9b6626b03f7d467ccf3909c518725d/5b245503b33e3f9216d7069fffcc0c507e9b6626b03f7d467ccf3909c518725d-json.log"},{"id":"a983001dd60c57935cf85ed7e665cd2c2d047d440a752f66e61e9c27d0d5430f","name":"/pinkha-t2-20261125-garage-1","logPath":"/var/lib/docker/containers/a983001dd60c57935cf85ed7e665cd2c2d047d440a752f66e61e9c27d0d5430f/a983001dd60c57935cf85ed7e665cd2c2d047d440a752f66e61e9c27d0d5430f-json.log"}]''')
assert sys.flags.isolated==1 and sys.flags.dont_write_bytecode==1 and sys.flags.optimize==0
assert len(rows)==19 and len({r["id"] for r in rows})==19
limits=[]
for name,key,s,h in [("CPU",resource.RLIMIT_CPU,3,5),("AS",resource.RLIMIT_AS,134217728,134217728),("NOFILE",resource.RLIMIT_NOFILE,16,16),("FSIZE",resource.RLIMIT_FSIZE,0,0),("CORE",resource.RLIMIT_CORE,0,0)]:
 before=resource.getrlimit(key)
 hard=h if before[1]==resource.RLIM_INFINITY else min(h,before[1])
 soft=min(hard,s if before[0]==resource.RLIM_INFINITY else min(s,before[0]))
 resource.setrlimit(key,(soft,hard))
 assert resource.getrlimit(key)==(soft,hard)
 limits.append({"name":name,"before":list(before),"applied":[soft,hard]})
found=[]
missing=0
for row in rows:
 base=row["logPath"]
 assert base=="/var/lib/docker/containers/"+row["id"]+"/"+row["id"]+"-json.log"
 for suffix in ("",".1",".2",".3",""+".gz",".1.gz",".2.gz",".3.gz"):
  assert time.monotonic()<deadline
  path=base+suffix
  try: s=os.stat(path,follow_symlinks=False)
  except FileNotFoundError:
   missing+=1
   continue
  found.append({"container":row["name"],"id":row["id"],"path":path,"suffix":suffix,
   "regular":stat.S_ISREG(s.st_mode),
   "full11":[str(s.st_dev),str(s.st_ino),str(s.st_mode),str(s.st_uid),str(s.st_gid),str(s.st_nlink),str(s.st_size),str(s.st_blocks),str(s.st_atime_ns),str(s.st_mtime_ns),str(s.st_ctime_ns)]})
result={"schema":"pinkha-w1-project-log-metadata-diagnostic-v1","status":"METADATA_ONLY_NO_RELEASE",
 "containerCount":len(rows),"fixedCandidates":len(rows)*8,"missingCandidates":missing,
 "files":found,"observedLogicalBytes":sum(int(x["full11"][6]) for x in found),
 "observedAllocatedBytes":sum(int(x["full11"][7])*512 for x in found),
 "payloadBytesRead":0,"writes":0,"DockerMutations":0,"signals":0,"releaseGranted":False,
 "limits":limits,"observedAtUnixNS":str(time.time_ns()),"seconds":time.monotonic()-started}
wire=json.dumps(result,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n"
assert len(wire.encode("ascii"))<=131072 and time.monotonic()<deadline
sys.stdout.write(wire)
sys.stdout.flush()
assert time.monotonic()<deadline
