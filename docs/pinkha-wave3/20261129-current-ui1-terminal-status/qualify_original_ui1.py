import hashlib, io, json, os, pathlib, re, stat, time, zipfile, xml.etree.ElementTree as ET
ROOT=pathlib.Path("/var/lib/pinkha-any-ui1-ad4-failure-intake-20261129-1")
def check(v,why):
    if not v: raise ValueError(why)
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def dec(b): return json.loads(b)
def read(p):
    a=p.lstat();check(stat.S_ISREG(a.st_mode),"regular")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
    with os.fdopen(fd,"rb") as f:b=f.read()
    check(a==p.lstat(),"original metadata changed")
    return b
def zip_members(raw,count,total):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        check(len(infos)==len({x.filename for x in infos})==count,"member count")
        check(sum(x.file_size for x in infos)==total,"expanded total")
        out={}
        for x in infos:
            p=pathlib.PurePosixPath(x.filename)
            check(not x.is_dir() and not x.flag_bits&1 and not p.is_absolute() and ".." not in p.parts and "\\" not in x.filename,"member path")
            out[x.filename]=z.read(x)
            check(len(out[x.filename])==x.file_size,"member whole size")
        return out
raw=read(ROOT/"artifact.original.zip")
check(len(raw)==1590470 and sha(raw)=="40f858bdc15b7b834e1854a20f8bc026d58188c5212539924e80298c861b7254","outer archive")
m=zip_members(raw,202,5867115)
r=dec(m["receipt.original.json"]);sp=dec(m["inputs.original.json"])
check(sha(m["inputs.original.json"])==r["inputSHA256"]=="5b5a25347c3d94557f2a40f66072f1f40e1601241e532cf1c9c5fc7d92343c48","current input table")
check(r["sourceCommit"]==r["source"]["commit"]=="ad4c12f70bb6305d4482732a674ce799fc7f798c" and r["runID"]=="46321639456" and r["runAttempt"]=="1","source run")
check(r["status"]=="PASS_CURRENT_ANY_SWIFT_PACKAGES_1_PLUS_ORIGINAL_HOST_ENGINE8_AND_MINI13" and r["phase"]=="COMPLETE","phase success")
check((r["actualMethods"],r["reusedMethods"],r["qualifiedMethods"],r["expectedMethods"])==(1,21,22,22),"count distinction")
check(not r["preservationErrors"] and not r.get("error"),"phase errors")
def ref(m,receipt,row):
    prefix=receipt["evidence"]+"/"
    check(row["path"].startswith(prefix),"reference root")
    name=row["path"][len(prefix):];check(name in m,"reference member:"+name)
    b=m[name];check(sha(b)==row["sha256"] and ("bytes" not in row or len(b)==row["bytes"]),"whole reference:"+name)
    return b
def commands(m,r,count,failures):
    rows=r["commands"];close=r["ownerClosure"]
    check(len(rows)==count==len({x["label"] for x in rows}),"commands unique")
    check(close["allKnownGroupsClosed"] is True and not close["unresolved"] and len(close["groups"])==len(set(close["groups"]))==count and set(close["groups"])==set(close["positivelyAbsent"]),"closure")
    groups=set()
    for row in rows:
        label=row["label"];result=dec(ref(m,r,row["result"]));start=dec(m["commands/"+label+"/started.json"])
        exited=dec(ref(m,r,result["processExitReceipt"]));log=ref(m,r,row["log"])
        check(row["argv"]==start["argv"]==result["argv"]==exited["argv"],"command argv:"+label)
        check(row["pgid"]==start["pgid"]==start["pid"]==result["pgid"]==result["pid"]==exited["pgid"],"command identity:"+label)
        code=1 if label in failures else 0
        check(row["exitCode"]==result["exitCode"]==exited["exitCode"]==code and row["status"]==result["status"]==("FAIL_COMMAND" if code else "PASS_COMMAND"),"command terminal:"+label)
        check(row["group"]==result["ownedGroupObservationStatus"]=="ABSENT_ESRCH" and result["ownedGroupPresentAfterExit"] is False and not result["termination"] and not result["cleanupErrors"],"positive closure:"+label)
        check(len(log)==result["logBytes"] and sha(log)==result["logSHA256"],"whole log:"+label)
        groups.add(row["pgid"])
    check(groups==set(close["groups"]),"group membership")
    return {"commands":count,"groups":count,"allKnownGroupsClosed":True,"failedCommandLabels":sorted(failures),"historicalGroupsReprobed":False}
current_commands=commands(m,r,34,set())
for path,row in r["originalControlInputs"].items():
    body=m["original-controls/"+path]
    check(len(body)==row["bytes"] and sha(body)==row["sha256"] and ("gitBlob" not in row or blob(body)==row["gitBlob"]),"control body:"+path)
for path,row in sp["controlInputs"].items():
    check(r["originalControlInputs"][path]==row,"selected control input:"+path)
caller=m["original-controls/Tools/CurrentAnySwiftAcceptance/run_current_swift.py"]
check(blob(caller)=="565fc404dd974ad6d0d80d5d07d7a29d2a4bcff1" and sha(caller)=="bd5a29c0bfe618f1cd0e12d92a58a3ba58d9db6ad6504d32b1570ab2aa2865a3","primary original caller")
check(r["source"]["moduleTrees"]==sp["moduleTrees"] and r["source"]["testSources"]==sp["selectedTestSources"],"current module/test input")
for row in sp["selectedTestSources"]:
    body=m["original-tests/"+row["path"]]
    check(len(body)==row["bytes"] and sha(body)==row["sha256"] and blob(body)==row["gitBlob"],"test body")
trees=dict(sp["moduleTrees"]);trees.update(sp["reuseMini13"]["sourceTrees"])
check(m["commands/source-head/original.log"].decode().strip()==r["sourceCommit"],"actual HEAD")
check(m["commands/source-module-trees/original.log"].decode().splitlines()==[trees[p] for p in sorted(trees)],"actual source tree command")
check(not m["commands/untracked-module-source-before/original.log"] and not m["commands/untracked-module-source-after/original.log"],"source untracked")
check(m["sdk-before.json"]==m["sdk-after.json"],"current SDK final")
sdk=dec(m["sdk-before.json"])
def pinset(raw):return {x["identity"]:x for x in dec(raw)["pins"]}
def graph_identity(v,root,work,package):
    if isinstance(v,dict):return {k:graph_identity(x,root,work,package) for k,x in v.items()}
    if isinstance(v,list):return [graph_identity(x,root,work,package) for x in v]
    if isinstance(v,str):
        for p,mark in ((root+"/Modules/","$ROOT/Modules/"),(root+"/Dependencies/Hanlin/","$ROOT/Dependencies/Hanlin/"),(work+"/scratch/"+package+"/checkouts/","$WORK/scratch/"+package+"/checkouts/")):
            if v.startswith(p):return mark+v[len(p):]
    return v
current_root=dec(m["commands/source-head/started.json"])["cwd"]
deps={}
for package,dr in r["dependencyResolution"].items():
    lock=m["locks/resolved/"+package+".Package.resolved"];p=pinset(lock);q=dr["qualified"]
    check(lock==m["locks/after/"+package+".Package.resolved"] and p==q["pins"],"actual final pins")
    check(ref(m,r,dr["originalLock"])==lock,"resolved lock reference")
    for name,row in p.items():
        a=sp["dependencyPins"][name];check(row["state"]==a["state"] and row["location"] in a["locations"],"approved pin:"+name)
    graphraw=m["commands/"+package.lower()+"-graph/original.log"];graph=dec(graphraw)
    check(sha(graphraw)==q["graphSHA256"],"graph hash")
    remotes=set()
    def walk(node):
        check(isinstance(node.get("dependencies"),list),"graph node")
        path=node["path"];url=node["url"]
        if url.startswith("https://"):
            check(node["identity"] in p and url in sp["dependencyPins"][node["identity"]]["locations"] and path.startswith(r["work"]+"/scratch/"+package+"/checkouts/"),"remote graph")
            remotes.add(node["identity"])
        else:check(path==current_root or path.startswith(current_root+"/"),"local graph")
        for child in node["dependencies"]:walk(child)
    walk(graph);check(remotes==set(p),"complete remote graph")
    state=m["dependencies/"+package+".workspace-state.json"];check(sha(state)==q["workspaceStateSHA256"],"workspace hash")
    checkouts={}
    for x in dec(state)["object"]["dependencies"]:
        if x["state"].get("name")=="sourceControlCheckout":
            name=x["packageRef"]["identity"];check(name not in checkouts and name in p,"unique checkout")
            check(x["packageRef"]["location"] in sp["dependencyPins"][name]["locations"],"checkout location")
            checkouts[name]=x["state"]["checkoutState"];check(checkouts[name]==p[name]["state"],"actual checkout pin")
    check(checkouts==q["checkoutStates"] and set(checkouts)==set(p),"checkout closure")
    deps[package]={"pins":len(p),"lockBytes":len(lock),"lockSHA256":sha(lock),"graphSHA256":sha(graphraw),"workspaceSHA256":sha(state),"actualAllApprovedPins":True}
def swift_cases(eventsraw,lograw,cohort):
    records=[dec(x) for x in eventsraw.splitlines()]
    expected={cohort["testTarget"]+"."+s["suite"]+"/"+method for s in cohort["suites"] for method in s["methods"]}
    descriptors={x["payload"]["id"]:x["payload"] for x in records if x["kind"]=="test" and x["payload"]["kind"]=="function"}
    check(len(descriptors)==len(expected),"function descriptor count")
    mapping={i:"/".join(i.split("/")[:2]).removesuffix("()") for i in descriptors}
    check(set(mapping.values())==expected and all(not x.get("isParameterized") for x in descriptors.values()),"exact function IDs")
    events=[x["payload"] for x in records if x["kind"]=="event"]
    check(not any(x["kind"] in ("issueRecorded","testSkipped","testCaseSkipped","testCancelled") for x in events),"no failed skipped issue events")
    for identifier in descriptors:
        check(sum(x["kind"]=="testStarted" and x.get("testID")==identifier for x in events)==1 and sum(x["kind"]=="testEnded" and x.get("testID")==identifier for x in events)==1,"actual start/end")
    starts=[x for x in events if x["kind"]=="runStarted"];ends=[x for x in events if x["kind"]=="runEnded"]
    check(len(starts)==len(ends)==1,"run events")
    terminal="Test run with "+str(len(expected))+(" test" if len(expected)==1 else " tests")+" in 1 suite passed after "
    check(any(x["symbol"]=="pass" and x["text"].startswith(terminal) for x in ends[0]["messages"]),"actual terminal count")
    log=lograw.decode();passed=re.findall(r"^✔ Test (\w+)\(\) passed after ",log,re.M)
    check(len(passed)==len(expected) and set(passed)=={x.rsplit("/",1)[1] for x in expected},"actual log methods")
    check(not re.search(r"^✘",log,re.M),"no failed log terminal")
    return sorted(expected)
fresh=swift_cases(m["tests/PinkhaAnyUI/original-events.jsonl"],m["commands/pinkhaanyui-selected-tests/original.log"],sp["cohorts"]["PinkhaAnyUI"])
check(len(fresh)==1 and len(r["cohorts"])==1 and r["cohorts"][0]["package"]=="PinkhaAnyUI" and r["cohorts"][0]["status"]=="PASS_EXACT_CURRENT_METHODS" and [x["method"] for x in r["cohorts"][0]["cases"]]==fresh,"fresh receipt methods")
check(sha(m["tests/PinkhaAnyUI/original-events.jsonl"])==r["cohorts"][0]["evidence"]["sha256"],"fresh events ref")
mini_raw=m["reused-original-mini13/artifact.original.zip"];mini_binding=sp["reuseMini13"]
check(len(mini_raw)==mini_binding["archive"]["bytes"] and sha(mini_raw)==mini_binding["archive"]["sha256"] and blob(mini_raw)==mini_binding["archive"]["gitBlob"],"original mini archive")
mm=zip_members(mini_raw,187,2622489);mr=dec(mm["receipt.original.json"]);mi=dec(mm["inputs.original.json"])
check(mr["runID"]=="46310093384" and mr["sourceCommit"]==mini_binding["sourceCommit"] and mr["status"]=="FAIL" and mr["actualMethods"]==13,"mini original aggregate")
mini_commands=commands(mm,mr,33,{"pinkhaanyhost-selected-tests"})
check(mr["toolchain"]==r["toolchain"] and dec(mm["sdk-before.json"])==sdk,"mini actual runtime SDK")
for path,tree in mini_binding["wholeModuleTrees"].items():check(mr["source"]["moduleTrees"][path]==tree==r["source"]["moduleTrees"][path],"mini module")
check(mr["source"]["moduleTrees"]["Modules/PinkhaAnyHost"]==mini_binding["originalHostTree"] and r["source"]["reuseSourceTrees"]==mini_binding["sourceTrees"],"mini Host production")
for key in ("selectedTestSources","dependencyPins","resolution"):check(mi[key]==sp[key],"mini original contract:"+key)
check(mi["controlInputs"]["Modules/PinkhaAnyHost/Package.swift"]==sp["controlInputs"]["Modules/PinkhaAnyHost/Package.swift"] and mi["cohorts"]["PinkhaAnyHanlin"]==sp["cohorts"]["PinkhaAnyHanlin"],"mini package/selection")
mini_cases=swift_cases(mm["tests/PinkhaAnyHanlin/original-events.jsonl"],mm["commands/pinkhaanyhanlin-selected-tests/original.log"],sp["cohorts"]["PinkhaAnyHanlin"])
check(mini_cases==sorted(x["method"] for x in r["reusedMini13"]["cases"]),"reused mini cases")
for key in ("pins","checkoutStates"):check(mr["dependencyResolution"]["PinkhaAnyHanlin"]["qualified"][key]==r["dependencyResolution"]["PinkhaAnyHanlin"]["qualified"][key],"mini dependencies")
oldroot=dec(mm["commands/pinkhaanyhanlin-selected-tests/started.json"])["cwd"]
check(graph_identity(dec(mm["commands/pinkhaanyhanlin-graph/original.log"]),oldroot,mr["work"],"PinkhaAnyHanlin")==graph_identity(dec(m["commands/pinkhaanyhanlin-graph/original.log"]),current_root,r["work"],"PinkhaAnyHanlin"),"mini full graph")
check(m["reused-original-mini13/original-events.jsonl"]==mm["tests/PinkhaAnyHanlin/original-events.jsonl"] and m["reused-original-mini13/original.log"]==mm["commands/pinkhaanyhanlin-selected-tests/original.log"],"mini literal copies")
host_raw=m["reused-original-host-engine8/artifact.original.zip"];hb=sp["reuseHostEngine8"]
check(len(host_raw)==hb["archive"]["bytes"] and sha(host_raw)==hb["archive"]["sha256"] and blob(host_raw)==hb["archive"]["gitBlob"],"host original archive")
hm=zip_members(host_raw,199,4404871);hr=dec(hm["receipt.original.json"]);hi=dec(hm["inputs.original.json"])
check(hr["runID"]=="46315975604" and hr["sourceCommit"]==hb["sourceCommit"] and hr["status"]=="FAIL" and hr["actualMethods"]==8 and hr["reusedMethods"]==13,"host original aggregate")
host_commands=commands(hm,hr,35,{"pinkhaanyui-selected-tests"})
check(hr["toolchain"]==r["toolchain"] and dec(hm["sdk-before.json"])==sdk,"host actual runtime SDK")
for key in ("controlInputs","selectedTestSources","dependencyPins","resolution","cohorts"):check(hi[key]==sp[key],"host source contract:"+key)
for path,tree in hb["wholeModuleTrees"].items():check(hr["source"]["moduleTrees"][path]==tree==r["source"]["moduleTrees"][path],"host whole module")
for field in ("status","sourceCommit","runID","runAttempt","originalAggregateStatus","newlyExecutedMethods","reusedMethods","cases","currentSourceAndRuntimeJoin","currentResolvedPins","graphRootsNormalizedOnly","originalGroupClosure"):check(hr["reusedMini13"][field]==r["reusedMini13"][field],"reused mini provenance:"+field)
host_cases=[]
for package in ("PinkhaAnyHost","PinkhaAnyEngine"):
    co=sp["cohorts"][package];label=package.lower()
    expected={(x["suite"],method) for x in co["suites"] for method in x["methods"]}
    xml=hm["tests/"+package+"/original-xunit.xml"];log=hm["commands/"+label+"-selected-tests/original.log"].decode();tree=ET.fromstring(xml)
    check(not any(list(tree.iter(t)) for t in ("failure","error","skipped")),"XCTest issues")
    actual=[]
    for case in tree.iter("testcase"):
        classname=case.attrib["classname"];name=case.attrib["name"]
        suite=classname.removeprefix(co["testTarget"]+".");name=name.removeprefix(classname+".");actual.append((suite,name))
    check(len(actual)==len(expected) and set(actual)==expected,"XCTest actual case set")
    pattern=r"^\s*Test Case '(?:-\[)?(?:"+re.escape(co["testTarget"])+r"\.)?([A-Za-z0-9_]+)[. /](test\w+)\]?' (passed|failed|skipped)(?:\s|$)"
    terms=re.findall(pattern,log,re.M);check(len(terms)==len(expected) and {(a,b) for a,b,_ in terms}==expected and all(c=="passed" for _,_,c in terms),"XCTest terminals")
    for key in ("pins","checkoutStates"):check(hr["dependencyResolution"][package]["qualified"][key]==r["dependencyResolution"][package]["qualified"][key],"host dependencies")
    oldroot=dec(hm["commands/"+label+"-selected-tests/started.json"])["cwd"]
    check(graph_identity(dec(hm["commands/"+label+"-graph/original.log"]),oldroot,hr["work"],package)==graph_identity(dec(m["commands/"+label+"-graph/original.log"]),current_root,r["work"],package),"host full graph")
    check(m["reused-original-host-engine8/"+package+"/original-xunit.xml"]==xml and m["reused-original-host-engine8/"+package+"/original.log"]==hm["commands/"+label+"-selected-tests/original.log"],"host literal copies")
    host_cases.extend([{"package":package,"suite":a,"method":b,"status":"passed"} for a,b in sorted(actual)])
check(len(host_cases)==8 and len(mini_cases)==13 and len(fresh)==1,"qualified 22")
check(r["uiKitMethodsExecuted"]==0 and r["nativeHTTPExecuted"] is False and r["w1EngineCohortsReplayed"] is False and r["hanlinAcceptedCohortsReplayed"] is False and r["mountedMiniAppDrainAcceptance"]=="NOT_RUN" and r["nativeArtifactOrAppAcceptance"]=="NOT_RUN","scope boundaries")
q={"schema":"pinkha-ui1-ad4-independent-original-qualification-v1","status":"PASS_ACCEPTANCE_RECEIPT_ORIGINAL_WORKFLOW_FAILURE_PRESERVED","sourceCommit":r["sourceCommit"],"runID":r["runID"],"jobID":"141530875822","runAttempt":"1","originalWorkflowConclusion":"failure","originalProcessExitCode":1,"originalFailure":"main() terminal expected-status predicate omits reuseHostEngine8 after execute() succeeded and wrote its original receipt","actualPhaseReceiptStatus":r["status"],"actualFreshMethods":1,"reusedOriginalMethods":21,"qualifiedMethods":22,"actualFreshCases":fresh,"reusedMiniCases":mini_cases,"reusedHostEngineCases":host_cases,"currentCommands":current_commands,"originalMini13Commands":mini_commands,"originalHostEngine8Commands":host_commands,"dependencies":deps,"source":{"wholeModuleTrees":r["source"]["moduleTrees"],"reuseProductionTrees":r["source"]["reuseSourceTrees"],"selectedTestSources":r["source"]["testSources"],"toolchain":r["toolchain"],"sdkBeforeSHA256":sha(m["sdk-before.json"]),"sdkAfterSHA256":sha(m["sdk-after.json"]),"inputSHA256":r["inputSHA256"],"callerSHA256":sha(caller),"callerGitBlob":blob(caller)},"custody":{"archive":{"path":str(ROOT/"artifact.original.zip"),"bytes":len(raw),"sha256":sha(raw)},"members":202,"wholeExpandedBytes":5867115,"allOriginalCRCAndSHA256Checked":True,"phaseReceipt":{"member":"receipt.original.json","bytes":len(m["receipt.original.json"]),"sha256":sha(m["receipt.original.json"])},"freshEvents":{"member":"tests/PinkhaAnyUI/original-events.jsonl","bytes":len(m["tests/PinkhaAnyUI/original-events.jsonl"]),"sha256":sha(m["tests/PinkhaAnyUI/original-events.jsonl"])},"freshLog":{"member":"commands/pinkhaanyui-selected-tests/original.log","bytes":len(m["commands/pinkhaanyui-selected-tests/original.log"]),"sha256":sha(m["commands/pinkhaanyui-selected-tests/original.log"])}},"noTestOrCompilerInvoked":True,"children":0,"historicalProcessGroupsReprobed":False,"runtimeAcceptance":{"macOSPackage22":"QUALIFIED_WITH_1_FRESH_AND_21_REUSED","actualUIKit":False,"actualNativeHTTP":False,"mountedMiniAppDrain":"NOT_RUN","currentApp":"NOT_RUN"}}
qraw=(json.dumps(q,sort_keys=True,indent=2)+"\n").encode()
p=ROOT/"qualification.original.json";check(not p.exists(),"fresh qualification output")
fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,"wb") as f:f.write(qraw);f.flush();os.fsync(f.fileno())
check(read(p)==qraw,"qualification readback")
print(json.dumps({"qualification":{"path":str(p),"bytes":len(qraw),"sha256":sha(qraw)},"result":q},separators=(",",":")))
