import ast,copy,datetime,difflib,hashlib,json,os,pathlib,stat
k=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim");d=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/native-controller-r3-isolated-baseline-r2")
assert not os.path.lexists(d)
parent_path=k/"native-controller-r2-volatile-build-budget/run_original_anytypecore_baseline.unbound.py"
parent=parent_path.read_text();assert hashlib.sha256(parent.encode()).hexdigest()=="c9aeb1ef476390f1dd06577ef9f324215d65fff3d05cbda524d299d4cf43c1dc"
ops=json.loads("[{\"old\":\"WORK = P(\\\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r1-255b921a\\\")\",\"new\":\"WORK = P(\\\"/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r2-255b921a\\\")\",\"count\":1},{\"old\":\"assert control==P(\\\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r1\\\")\",\"new\":\"assert control==P(\\\"/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r2\\\")\",\"count\":1},{\"old\":\"assert spec[\\\"attempt\\\"]==\\\"baseline-r1-20261207\\\"\",\"new\":\"assert spec[\\\"attempt\\\"]==\\\"baseline-r2-20261207\\\"\",\"count\":1}]")
child=parent
for op in ops:
 assert child.count(op["old"])==op["count"]==1
 child=child.replace(op["old"],op["new"],1)
back=child
for op in reversed(ops):
 assert back.count(op["new"])==1;back=back.replace(op["new"],op["old"],1)
assert back==parent
def defs(s):return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
pd,cd=defs(parent),defs(child);assert pd.keys()==cd.keys()
changed=[n for n in pd if pd[n]!=cd[n]]
assert changed==["validate_controls"]
assert pd["allocated_owned_bytes"]==cd["allocated_owned_bytes"]
assert not any(x in child for x in ["baseline-r1-20261207","baseline-r1-255b921a","/native-r1"])
sp=k/"native-controller-r1/native-spec.json";oldspecraw=sp.read_bytes()
assert hashlib.sha256(oldspecraw).hexdigest()=="90bbe5aad2580e07ff66822a20c2d2614fe25ebeb3f4669d4c8f9924248703c6"
oldspec=json.loads(oldspecraw);spec=copy.deepcopy(oldspec)
spec["attempt"]="baseline-r2-20261207"
spec["control"]="/Users/m1/builds/pinkha-next-synchronized-dictionary-controls-255b921a/native-r2"
spec["work"]="/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r2-255b921a"
spec["controllerSHA256"]=hashlib.sha256(child.encode()).hexdigest()
pdf=next(p for p in spec["peers"] if p["label"]=="pdf")
assert pdf["agent_id"]=="agent-ebb7b5e133444fe2b05edab1e3730b6d"
pdf["diskBytes"]=1184*1024**2;pdf["memoryBytes"]=1792*1024**2
pdf["note"]="Conservative actual PDF native1024/1536 plus source160/256 remains held under Root10ee3038bcb7e3aad091ef6318f74353ac1030cb5bd63fcbd6b89901b68231b9; actual12PASS does not release it. Any newer separate Root allocation/disposition must be bound before future dispatch."
assert spec["inputs"]==oldspec["inputs"] and spec["expectedCases"]==oldspec["expectedCases"]
assert spec["source"]=="dd3d8eaf1a591c45bccb7a0fcddf9db076464b6e" and spec["methods"]==10
specraw=(json.dumps(spec,indent=2,sort_keys=True)+"\n").encode()
def diff_json(a,b,path=""):
 if type(a)!=type(b):return [{"path":path,"old":a,"new":b}]
 if isinstance(a,dict):
  assert a.keys()==b.keys()
  return sum((diff_json(a[x],b[x],path+"/"+x) for x in a),[])
 if isinstance(a,list):
  assert len(a)==len(b)
  return sum((diff_json(x,y,path+"/"+str(i)) for i,(x,y) in enumerate(zip(a,b))),[])
 return [] if a==b else [{"path":path,"old":a,"new":b}]
specops=diff_json(oldspec,spec);assert len(specops)==7
inputb={}
for row in spec["inputs"]:
 p=k/"native-controller-r1/inputs"/row["path"];a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink() and a.st_uid==0
 b=p.read_bytes();z=p.lstat();assert(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 inputb[row["path"]]=b
assert len(inputb)==10 and sum(map(len,inputb.values()))==505963
package=json.loads(inputb["original-package-inputs.json"]);dep=json.loads(inputb["original-dependency-git-map.json"]);target=json.loads(inputb["original-target-membership.json"])
assert len(package["baselineFiles"])==package["phaseFileCount"]==69 and package["baselinePackageBytes"]==139949
assert dep["trackedEntries"]==1028 and dep["regularFiles"]==1026 and dep["literalSymlinks"]==2 and len(dep["consumedPins"])==3
assert len(target["newMethods"])==10 and len(spec["expectedCases"])==10
assert package["newIdenticalFixture"]["sha256"]=="6582498b49edac0f9908b851e2628b59139e4cf201011d44826c4d8fd41864a4"
meta=lambda b:{"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+bytes([0])+b).hexdigest()}
definition_summary={"topLevelDefinitions":len(pd),"byteExact":len(pd)-len(changed),"changedOnlyLiteralNamespaces":changed,"reviewedSamplerByteExact":True}
derivation={"schema":"pinkha-dictionary-isolated-baseline-r2-source-derivation/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"SOURCE_ONLY_UNBOUND_NO_MAC","parent":{"path":str(parent_path),**meta(parent.encode())},"child":meta(child.encode()),"operations":ops,"wholeControllerForwardReverseExact":True,"definitions":definition_summary,"specParent":{"path":str(sp),**meta(oldspecraw),"content":oldspecraw.decode()},"specChild":meta(specraw),"exactSpecFieldChanges":specops,"allTenInputsByteExact":True,"inputBytes":505963,"source69":True,"dependency1028":True,"identicalFixture10":True,"actualR1ConsumedAndPreserved":True}
plan={"schema":"pinkha-dictionary-isolated-second-baseline-source-proposal/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"SOURCE_ONLY_SEPARATE_ROOT_REVIEW_DISPOSITION_AND_GRANT_REQUIRED","source":spec["source"],"candidateNotAuthorized":spec["candidateSourceNotAuthorized"],"attempt":spec["attempt"],"newWork":spec["work"],"newControl":spec["control"],"newGCPOuterDirectory":str(k/"native-outer-r2-isolated-baseline-r2"),"baselineMethods":10,"nativeTestsRunInThisProposal":0,"sourceFiles":69,"sourceBytes":139949,"dependencyEntries":1028,"originalDependencyPins":3,"fixtureSHA256":package["newIdenticalFixture"]["sha256"],"onlyBehaviorChangeFromActualR1":"Already reviewed c9aeb allocated_owned_bytes narrow live generated ENOENT sampler, with six GCP-only boundary probes; otherwise literal distinct namespace only.","namespaceWholeSourceAudit":{"oldActiveWorkOrControlOrAttemptLiterals":0,"oldSourceAndFixtureRefsRemainHistorical":True,"allOuterLayersPendingDistinctSourceDerivation":True},"oldActualFailure":{"work":oldspec["work"],"control":oldspec["control"],"attempt":oldspec["attempt"],"actualNativeExit":-15,"actualCases":None,"sourceOrCacheReuse":False,"physicalOriginalDataUntouched":True,"archiveSHA256":"3e2f732e27b1992b31588dc3cbbfd4ba82d28638b0ee067f27df15eb341bcbc9","independentRawSHA256":"fb32a93d5d7fb2966662a7dcd3bd51007b461771a15c497f259645fc73e1930c","finalObserverClosureSHA256":"8bc9b678b459dfadd44a107019ad3c947725c8a33b12932b814ccb4290d785f0","rootEndedNativeDisposition":"UNBOUND_PENDING_ROOT_ACTUAL_DISPOSITION"},"resources":{"futureNativeMiB":[2560,2048],"existingSourceMiB":[64,256],"currentEndedNativeHoldNotReleased":True,"peers":spec["peers"],"originalOSAndForeignOwnerFloorsUnchanged":True,"old67fePendingRawStillCounted":True,"futureGrantRequired":True},"sharedSerializationLocks":{"names":["pinkha-synchronized-dictionary-255b921a-workspace.lock","pinkha-synchronized-dictionary-255b921a-private-cache.lock","pinkha-synchronized-dictionary-255b921a-native.lock"],"acquireFunctionUnchanged":True,"existingFileOpenedNoTruncateOrWrite":True,"noOriginalLockBytesWritten":True},"reviews":{"samplerRoot":"7c3a55ec7f756080a5ee6b0c16fee72b68a00250ef7bc64fb23ef1990ae1a8f4","sixProbeRoot":"d2fdf53c64bcf245f065d0d275a2a0fd0152a05ff852eff4b1f941f166749b82","sixProbeResearch":"4bfd1c07130d6c6b78bec6b4627b6ad889c3f243a1ca3f1611db6798fe81c2db","newWholeControllerAndOuter":"UNBOUND"},"MacQueries":0,"MacWrites":0,"compilerOrNativeInvocations":0,"originalSourceOrAPIChanges":0}
items={"run_original_anytypecore_baseline.py":child.encode(),"native-spec.json":specraw,"whole-source-and-spec-inverse-r1.json":(json.dumps(derivation,indent=2,sort_keys=True)+"\n").encode(),"controller.diff":"".join(difflib.unified_diff(parent.splitlines(True),child.splitlines(True),fromfile=str(parent_path),tofile=str(d/"run_original_anytypecore_baseline.py"))).encode(),"PLAN.json":(json.dumps(plan,indent=2,sort_keys=True)+"\n").encode()}
d.mkdir(mode=0o700);(d/"inputs").mkdir(mode=0o700)
for name,b in {**items,**{"inputs/"+n:b for n,b in inputb.items()}}.items():
 p=d/name
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
out={"status":"SOURCE_ONLY_UNBOUND","directory":str(d),"definitions":definition_summary,"specOperations":len(specops),"files":[{"name":n,"path":str(d/n),**meta(b),"content":b.decode() if n!="run_original_anytypecore_baseline.py" else None} for n,b in items.items()],"inputs":[{"name":n,"path":str(d/"inputs"/n),**meta(b)} for n,b in inputb.items()]}
print(json.dumps(out))
