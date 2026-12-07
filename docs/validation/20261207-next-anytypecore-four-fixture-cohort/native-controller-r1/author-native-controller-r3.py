#!/usr/bin/env python3
"""GCP source authoring only: derive a two-profile Core40 proposal; never execute it."""
import ast, copy, datetime, difflib, hashlib, json, pathlib, re, stat
P=pathlib.Path
B=P("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"anytypecore-four-fixture-cohort-preclaim"
S=A/"source-r1"
N=A/"native-controller-r1"
K=B/"synchronized-dictionary-release-preclaim"
PN=K/"native-controller-r3-isolated-baseline-r2"
PO=K/"native-outer-r2-isolated-baseline-r2"
def h(b): return hashlib.sha256(b).hexdigest()
def jb(v): return json.dumps(v,indent=2,sort_keys=True).encode()+b"\n"
def read(p,expected=None):
    a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
    b=p.read_bytes();z=p.lstat()
    assert (a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
    if expected: assert h(b)==expected,(str(p),h(b))
    return b
def meta(p,b): return {"path":str(p),"bytes":len(b),"sha256":h(b)}
parent_path=PN/"run_original_anytypecore_baseline.py"
parent=read(parent_path,"fcc01ca5420fa012b972a0ba4ac3bbba77a65ff9ef05436bd02ff732e6a6b57f")
parent_spec_raw=read(PN/"native-spec.json","c36cd41211f0f2c99e7b146a83ee693f6e8e7a9d663f1cac13bc7550bda13203")
parent_spec=json.loads(parent_spec_raw);assert jb(parent_spec)==parent_spec_raw
parent_alloc_raw=read(PO/"root-allocation.template.json","34ac0c587eccbd5808c114d740299e3d79e55ce3a69e1d6ae7ed797fd06e51ac")
parent_alloc=json.loads(parent_alloc_raw);assert jb(parent_alloc)==parent_alloc_raw
map_raw=read(S/"public-bindings-r2/original-package-inputs.json","2e97c6a08e0972403c8235dddea36965a05573b8d55125c1f6ad09665917a397")
m=json.loads(map_raw);assert m["methods"]==40 and len(m["expectedCases"])==40
baseline=m["baseline"];candidate=m["candidate"]
assert baseline=="b766e38a3f84b359d59e992eb513fbce54ee0e54"
assert candidate=="0af837576d9632f208adab56ce87892be64113cc"
fixtures=[(x["path"],x["testClass"],x["gitBlob"]) for x in m["newIdenticalFixtures"]]
products={x["path"]:{c:m[c+"Files"][x["path"]]["gitBlob"] for c in ("baseline","candidate")} for x in m["candidateReplacements"]}
assert len(fixtures)==4 and len(products)==3
assert set(m["baselineFiles"])==set(m["candidateFiles"]) and len(m["baselineFiles"])==72
source=parent.decode()
operations=[]
def replace(old,new,count=1,label=None):
    global source
    actual=source.count(old);assert actual==count,(label,actual,count,old[:120])
    assert source.isascii() and old.isascii() and new.isascii()
    previous=source; positions=[]; cursor=0
    while True:
        found=previous.find(old,cursor)
        if found<0:break
        positions.append(found);cursor=found+len(old)
    assert len(positions)==count
    source=source.replace(old,new)
    operations.append({"label":label or "exact literal","old":old,"new":new,"count":count,
        "offsetUnit":"ASCII bytes","beforeOffsets":positions,
        "afterOffsets":[pos+i*(len(new)-len(old)) for i,pos in enumerate(positions)],
        "beforeSHA256":h(previous.encode()),"afterSHA256":h(source.encode())})
def change_function(name,new):
    nodes=[n for n in ast.parse(source).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==name]
    assert len(nodes)==1
    old=ast.get_source_segment(source,nodes[0])
    replace(old,new.strip("\n"),1,"function "+name)

replace('"""One separately allocated original AnytypeCoreTests Catalyst baseline.','"""One separately allocated original AnytypeCoreTests Catalyst cohort.')
replace('All 68 original local package files and the identical new ten-method fixture\nare materialized exactly.',
        'All 68 original local package files and four unchanged ten-method fixtures\nare materialized exactly; one separately authorized profile selects 40 methods.')
replace('WORK = P("/Users/m1/builds/pinkha-next-synchronized-dictionary-baseline-r2-255b921a")',
'''COHORT = "baseline"
ATTEMPT = "core40-baseline-r1-20261207"
WORK = P("/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r1-255b921a")
CONTROL = P("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1")
BASELINE_SOURCE = "b766e38a3f84b359d59e992eb513fbce54ee0e54"
CANDIDATE_SOURCE = "0af837576d9632f208adab56ce87892be64113cc"
PACKAGE_BYTES = {"baseline":188829,"candidate":189552}''')
old_globals='PRODUCT = "Modules/AnytypeCore/AnytypeCore/Utils/Synchronized colections/SynchronizedDictionary.swift"\nFIXTURE = "Modules/AnytypeCore/Tests/AnytypeCoreTests/SynchronizedDictionaryReleaseTests.swift"'
new_globals="PRODUCT_BLOBS = "+repr(products)+"\nFIXTURES = "+repr(tuple(fixtures))
replace(old_globals,new_globals)
for old,new in [
    ("pinkha.original-synchronized-dictionary-native-controller/1","pinkha.original-anytypecore-cohort40-native-controller/1"),
    (".synchronized-dictionary-owner.json",".anytypecore-cohort40-owner.json"),
    ("pinkha.synchronized-dictionary","pinkha.anytypecore-cohort40"),
    ("pinkha-next-synchronized-dictionary","pinkha-next-anytypecore-cohort40"),
    ("pinkha-synchronized-dictionary","pinkha-anytypecore-cohort40"),
    ("original-native10","original-native40"),
    ("SynchronizedDictionaryRelease.xcresult","AnytypeCoreCohort40.xcresult")]:
    replace(old,new,source.count(old),"exact cohort namespace")
change_function("package_rows",r'''
def package_rows():
    manifest=json.loads(exact_input("original-package-inputs.json","2e97c6a08e0972403c8235dddea36965a05573b8d55125c1f6ad09665917a397"))
    assert COHORT in ("baseline","candidate")
    assert manifest["baseline"]==BASELINE_SOURCE and manifest["candidate"]==CANDIDATE_SOURCE
    assert manifest["qualifiedBase"]=="83eac610282470663ef9ae493070ee4576f07d49"
    assert manifest["originalFileCount"]==68 and manifest["phaseFileCount"]==72
    assert manifest["baselinePackageBytes"]==PACKAGE_BYTES["baseline"]
    assert manifest["candidatePackageBytes"]==PACKAGE_BYTES["candidate"]
    assert manifest["originalManifestsUnchanged"] is True
    assert manifest["allOriginal68EqualQualified83e"] is True
    bodies={x["path"]:x["content"].encode("utf-8") for x in manifest["originalBodies"]}
    assert len(bodies)==len(manifest["originalBodies"])==68
    fixture_rows=manifest["newIdenticalFixtures"]
    assert len(fixture_rows)==4 and len({x["path"] for x in fixture_rows})==4
    assert {(x["path"],x["testClass"],x["gitBlob"]) for x in fixture_rows}==set(FIXTURES)
    expected_cases=[]
    for fixture in fixture_rows:
        name=fixture["path"]; assert name not in bodies
        raw=fixture["content"].encode("utf-8")
        methods=re.findall(r"^    func (test[A-Za-z0-9_]+)\(",fixture["content"],re.M)
        assert len(methods)==len(set(methods))==10 and methods==fixture["methods"]
        assert len(raw)==fixture["bytes"] and hashlib.sha256(raw).hexdigest()==fixture["sha256"]
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==fixture["gitBlob"]
        bodies[name]=raw
        expected_cases.extend(fixture["testClass"]+"/"+method+"()" for method in methods)
    assert len(expected_cases)==len(set(expected_cases))==40
    assert sorted(expected_cases)==manifest["expectedCases"]==spec["expectedCases"]
    variants={"baseline":bodies,"candidate":dict(bodies)}
    changes=manifest["candidateReplacements"]
    assert len(changes)==3 and {x["path"] for x in changes}==set(PRODUCT_BLOBS)
    for change in changes:
        name=change["path"]; old=change["old"].encode("utf-8"); new=change["new"].encode("utf-8")
        assert bodies[name]==old and old!=new
        variants["candidate"][name]=new
    assert set(manifest["originalPackagePaths"])==set(LOCAL_PACKAGES)
    assert manifest["compiledRoots"]==list(COMPILED_ROOTS)
    for cohort in ("baseline","candidate"):
        selected=manifest[cohort+"Files"]; phase_bodies=variants[cohort]
        assert len(selected)==72 and set(selected)==set(phase_bodies)
        for name,item in selected.items():
            assert not P(name).is_absolute() and ".." not in P(name).parts
            assert any(name.startswith(prefix+"/") for prefix in LOCAL_PACKAGES)
            raw=phase_bodies[name]
            assert item["gitMode"]=="100644" and len(raw)==item["bytes"]
            assert hashlib.sha256(raw).hexdigest()==item["sha256"]
            assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==item["gitBlob"]
        assert sum(x["bytes"] for x in selected.values())==PACKAGE_BYTES[cohort]
        for name,blobs in PRODUCT_BLOBS.items(): assert selected[name]["gitBlob"]==blobs[cohort]
        for name,klass,blob in FIXTURES: assert selected[name]["gitBlob"]==blob
    assert {n for n in bodies if manifest["baselineFiles"][n]!=manifest["candidateFiles"][n]}==set(PRODUCT_BLOBS)
    result={name:{**item,"content":variants[COHORT][name]} for name,item in manifest[COHORT+"Files"].items()}
    assert sum(name.startswith("Modules/AnytypeCore/Tests/AnytypeCoreTests/") for name in result)==10
    return result
''')
replace('"fileCount":69,"sourceBytes":139949','"fileCount":72,"sourceBytes":PACKAGE_BYTES[COHORT]')
replace('"existingTestFiles":6,"newTestFiles":1','"existingTestFiles":6,"newTestFiles":4')
replace('"-only-testing:AnytypeCoreTests/SynchronizedDictionaryReleaseTests",',
'''*["-only-testing:AnytypeCoreTests/"+case.removesuffix("()") for case in spec["expectedCases"]],''')
# Replace only the original function's source-derived case prefix. The original
# streaming XCResult parsing, raw issue retention and attachment reads remain.
old=ast.get_source_segment(source,next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=="actual_cases"))
new=old.replace(r'''    fixture=regular(WORK/"source"/FIXTURE).decode("utf-8")
    expected=sorted("SynchronizedDictionaryReleaseTests/"+name+"()" for name in
                    re.findall(r"^    func (test[A-Za-z0-9_]+)\(",fixture,re.M))
    assert len(expected)==len(set(expected))==10 and expected==spec["expectedCases"]''',
r'''    expected=[]
    fixture_cases={}
    for path,klass,blob in FIXTURES:
        raw=regular(WORK/"source"/path)
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob
        methods=re.findall(r"^    func (test[A-Za-z0-9_]+)\(",raw.decode("utf-8"),re.M)
        assert len(methods)==len(set(methods))==10
        cases=sorted(klass+"/"+name+"()" for name in methods)
        fixture_cases[klass]=cases; expected.extend(cases)
    expected=sorted(expected)
    assert len(expected)==len(set(expected))==40 and expected==spec["expectedCases"]''')
assert new!=old
new=new.replace('"complete10"','"complete40"')
new=new.replace('len(found)==10','len(found)==40').replace('counts["totalTestCount"]==10','counts["totalTestCount"]==40')
new=new.replace('counts["passedTests"]==10','counts["passedTests"]==40')
new=new.replace('for k in ("passedTests","failedTests","skippedTests"))==10','for k in ("passedTests","failedTests","skippedTests"))==40')
new=new.replace('''            observation["complete40"]=complete''','''            observation["fixtureCohorts"]={}
            for klass,cases in fixture_cases.items():
                actual=[row for row in found if row["sourceCase"] in cases]
                observation["fixtureCohorts"][klass]={"expected":cases,"actualCases":actual,
                    "complete10":len(actual)==10 and sorted(row["sourceCase"] for row in actual)==cases,
                    "passed":sum(row["result"]=="Passed" for row in actual),
                    "failed":sum(row["result"]=="Failed" for row in actual),
                    "skipped":sum(row["result"]=="Skipped" for row in actual)}
            assert len(observation["fixtureCohorts"])==4
            observation["complete40"]=complete and all(row["complete10"] for row in observation["fixtureCohorts"].values())
            complete=observation["complete40"]''')
change_function("actual_cases",new)
replace('"originalSource69Materialized":r.get("sourceBefore",{}).get("fileCount")==69',
        '"originalSource72Materialized":r.get("sourceBefore",{}).get("fileCount")==72')
replace('assert control==P("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/native-r2")','assert control==CONTROL')
replace('assert spec["schema"]=="pinkha.anytypecore-cohort40-baseline-native-spec/1"',
        'assert spec["schema"]=="pinkha.anytypecore-cohort40-native-spec/1"')
replace('''    assert spec["controllerSHA256"]==controller_sha and spec["source"]=="dd3d8eaf1a591c45bccb7a0fcddf9db076464b6e"
    assert spec["candidateSourceNotAuthorized"]=="01eb9fe24b3da561ba208996b95c81d145c968a1"
    assert spec["cohort"]=="baseline" and spec["methods"]==10''','''    assert COHORT in ("baseline","candidate")
    expected_source=BASELINE_SOURCE if COHORT=="baseline" else CANDIDATE_SOURCE
    other_source=CANDIDATE_SOURCE if COHORT=="baseline" else BASELINE_SOURCE
    assert spec["controllerSHA256"]==controller_sha and spec["source"]==expected_source
    assert spec["otherSourceNotAuthorized"]==other_source
    assert spec["cohort"]==COHORT and spec["methods"]==40''')
replace('assert spec["attempt"]=="baseline-r2-20261207"','assert spec["attempt"]==ATTEMPT')
replace('{"source":spec["source"],"cohort":"baseline","methods":10,','{"source":spec["source"],"cohort":COHORT,"methods":40,')
replace('assert allocation["candidateAuthorized"] is False','''assert allocation["candidateAuthorized"] is (COHORT=="candidate")
    assert allocation["otherCohortAuthorized"] is False
    if COHORT=="candidate":
        # A future candidate is a separate attempt, bound to a real Root baseline
        # disposition. No expected red result or unobserved baseline is accepted.
        disposition=spec["baselineOutcomeDispositionSHA256"]
        assert re.fullmatch("[0-9a-f]{64}",disposition)
        assert allocation["baselineOutcomeDispositionSHA256"]==disposition
        assert isinstance(json.loads(exact_input("qualified-baseline-disposition.json",disposition)),dict)''')
replace('r.update(attempt=spec["attempt"],source=spec["source"],cohort="baseline",',
        'r.update(attempt=spec["attempt"],source=spec["source"],cohort=COHORT,')
replace('sourceInputCount=69,sourceInputBytes=139949,fixtureMethods=10,',
        'sourceInputCount=72,sourceInputBytes=PACKAGE_BYTES[COHORT],fixtureMethods=40,')
replace('wholeOriginalTestTarget="AnytypeCoreTests",futureCandidateAuthorized=False)',
        'wholeOriginalTestTarget="AnytypeCoreTests",otherCohortAuthorized=False)')
replace('def execute_baseline(args):','def execute_cohort(args):')
replace('        execute_baseline(args)','        execute_cohort(args)')
replace('"ACTUAL_BASELINE10_PASS_ALL_CUSTODY_CLOSED"',
        '"ACTUAL_CORE40_"+COHORT.upper()+"_PASS_ALL_CUSTODY_CLOSED"')
replace('"ACTUAL_BASELINE_RESULT_RETAINED_ALL_CUSTODY_CLOSED"',
        '"ACTUAL_CORE40_"+COHORT.upper()+"_RESULT_RETAINED_ALL_CUSTODY_CLOSED"')
replace('"ACTUAL_NATIVE_OUTPUT_NOT_QUALIFIED_AS10"','"ACTUAL_NATIVE_OUTPUT_NOT_QUALIFIED_AS40"')

baseline_source=source.encode()
candidate_ops=[
    ('COHORT = "baseline"','COHORT = "candidate"'),
    ('ATTEMPT = "core40-baseline-r1-20261207"','ATTEMPT = "core40-candidate-r1-20261207"'),
    ('WORK = P("/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r1-255b921a")','WORK = P("/Users/m1/builds/pinkha-next-anytypecore-cohort40-candidate-r1-255b921a")'),
    ('CONTROL = P("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1")','CONTROL = P("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r1")')]
candidate_source=source
for old,new in candidate_ops:
    assert candidate_source.count(old)==1
    candidate_source=candidate_source.replace(old,new)
candidate_source=candidate_source.encode()
inverse=source
for op in reversed(operations):
    assert h(inverse.encode())==op["afterSHA256"]
    for offset in reversed(op["afterOffsets"]):
        assert inverse[offset:offset+len(op["new"])]==op["new"]
        inverse=inverse[:offset]+op["old"]+inverse[offset+len(op["new"]):]
    assert h(inverse.encode())==op["beforeSHA256"]
assert inverse.encode()==parent
inverse_candidate=candidate_source.decode()
for old,new in reversed(candidate_ops):
    assert inverse_candidate.count(new)==1;inverse_candidate=inverse_candidate.replace(new,old)
assert inverse_candidate.encode()==baseline_source
def definitions(b):
    s=b.decode()
    return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
before=definitions(parent);after=definitions(baseline_source);after_candidate=definitions(candidate_source)
assert len(before)==len(after)==len(after_candidate)==43
assert after==after_candidate
unchanged=[name for name in before if name in after and before[name]==after[name]]
changed=[name for name in before if name not in after or before[name]!=after[name]]
lifecycle=["now","remaining","sha","put","save","lease_save","absent","stop_owned","command","run","acquire","interrupted","reap_owned","current_child_closure"]
assert all(name in unchanged for name in lifecycle)
assert not any(old in source for old in ('/Users/m1/builds/pinkha-next-synchronized-dictionary','original-native10','baseline-r2-20261207','SynchronizedDictionaryRelease.xcresult'))
assert source.count('"original-native40"')==parent.decode().count('"original-native10"')

# Retain original historical target contract as a distinct input, then bind the
# current four-file membership without changing a package manifest or Xcode file.
original_inputs=K/"native-controller-r1/inputs"
input_bytes={}
for item in parent_spec["inputs"]:
    name=item["path"];b=read(original_inputs/name,item["sha256"]);assert len(b)==item["bytes"]
    input_bytes[name]=b
old_membership=input_bytes["original-target-membership.json"]
membership=json.loads(old_membership)
membership["schema"]="pinkha-anytypecore-core40-original-test-membership/1"
membership["sourceRefs"]={"qualifiedBase":m["qualifiedBase"],"baseline":baseline,"candidate":candidate}
membership.pop("sourceRef")
membership.pop("newFixture");membership.pop("newMethods");membership.pop("executionSelector")
membership["newFixtures"]=[{k:x[k] for k in ("path","testClass","bytes","sha256","gitBlob","methods")} for x in m["newIdenticalFixtures"]]
membership["testTargetSwiftFileCount"]=10
membership["newMethodCount"]=40
membership["executionSelectors"]=["AnytypeCoreTests/"+x.removesuffix("()") for x in m["expectedCases"]]
membership["newProductSourceChanges"]=3
membership["originalProductionAndManifestMembershipUnchanged"]=True
membership["runtimeAcceptance"]="NOT_RUN"
input_bytes["original-package-inputs.json"]=map_raw
input_bytes["original-target-membership.json"]=jb(membership)
input_bytes["historical-dictionary-target-membership.json"]=old_membership
extra_inputs={
    "cohort-compatibility-r1.json":(B/"synchronized-array-value-release-preclaim/source-r1/docs/cohort-compatibility-r1.json","ebbf972b3a22a6bb0cd4592355dcf2fb48bf5ae5b732b9f1c7b74e3032ba2aee"),
    "cohort-source-materialization-r1.json":(S/"docs/source-materialization-r1.json","407238ebd9372797cc0dcbfe42d13e6c1250204f49441db281c13f6830b13991"),
    "cohort-public-source-readback-r1.json":(S/"public-full-source-readback-r1.json","fc6171a0071cecf51c8a5ebb213838bea4ba0de35b7c9b1663aae91e6b244893"),
    "cohort-pdf-array-source-review-r1.json":(B/"pdf-synchronized-array-value-release-source-review-r1.json","ab0f3b5fe5e0deee4befad3811a0de09e4974d0f704109ae826d9faa5971a1d5")}
for name,(path,digest) in extra_inputs.items():input_bytes[name]=read(path,digest)
assert len(input_bytes)==15
control_rows=[{"path":name,"bytes":len(b),"sha256":h(b),"mode":"100644"} for name,b in sorted(input_bytes.items())]

def json_inverse(before,after,path=()):
    if isinstance(before,dict) and isinstance(after,dict):
        rows=[]
        for key in sorted(before.keys()|after.keys()):
            if key not in before:rows.append({"path":list(path+(key,)),"oldPresent":False,"newPresent":True,"new":after[key]})
            elif key not in after:rows.append({"path":list(path+(key,)),"oldPresent":True,"newPresent":False,"old":before[key]})
            else:rows.extend(json_inverse(before[key],after[key],path+(key,)))
        return rows
    if before==after:return []
    return [{"path":list(path),"oldPresent":True,"newPresent":True,"old":before,"new":after}]
def undo_json(value,ops):
    value=copy.deepcopy(value)
    for op in reversed(ops):
        at=value
        for key in op["path"][:-1]:at=at[key]
        key=op["path"][-1]
        assert (key in at)==op["newPresent"]
        if op["newPresent"]:assert at[key]==op["new"]
        if op["oldPresent"]:at[key]=op["old"]
        else:del at[key]
    return value

profiles={}
for cohort,code in [("baseline",baseline_source),("candidate",candidate_source)]:
    spec=copy.deepcopy(parent_spec)
    spec.update(schema="pinkha.anytypecore-cohort40-native-spec/1",
        attempt="core40-"+cohort+"-r1-20261207",cohort=cohort,methods=40,
        source=m[cohort],otherSourceNotAuthorized=m["candidate" if cohort=="baseline" else "baseline"],
        work="/Users/m1/builds/pinkha-next-anytypecore-cohort40-"+cohort+"-r1-255b921a",
        control="/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/"+cohort+"-r1",
        controllerSHA256=h(code),expectedCases=m["expectedCases"],inputs=control_rows)
    spec.pop("candidateSourceNotAuthorized")
    spec["originalPackage"].update(baselineBytes=188829,candidateBytes=189552,
        selectedBytes=m[cohort+"PackageBytes"],phaseFiles=72,newFixtureFiles=4,newTestFiles=4)
    spec["lifecycle"]["directSourceParentControllerSHA256"]=h(parent)
    spec["lifecycle"]["parentRootSourceReviewSHA256"]="474e3f2379969807f8dee2c527cc6bfeff4cc6b9ff6382f5a52aa10aa56b691f"
    spec["lifecycle"]["all14OriginalFunctionsByteExact"]=True
    spec["resultPolicy"].pop("complete10RequiresOriginalXCResultCaseMembership")
    spec["resultPolicy"].update(complete40RequiresOriginalXCResultCaseMembership=True,
        perFixtureExact10Required=True,automaticOtherCohortLaunch=False,
        candidateAuthorized=False,selectedProfile=cohort,actualCountsMustMatchAllNativeCaseResults=True)
    spec["routeSource"]={"qualifiedBase":m["qualifiedBase"],"baseline":baseline,"candidate":candidate,
        "publicEvidence":"5b9048f4e53fe68ce63e5dab5788d7906658dd2b",
        "fullSourceReadbackSHA256":"fc6171a0071cecf51c8a5ebb213838bea4ba0de35b7c9b1663aae91e6b244893",
        "fullEvidenceReadbackSHA256":"93d54a59d0b567c0c83ec4a6acc95b59e1d96df94ef0dd565603ec0be3da4c25"}
    spec["sourceReview"]={"newControllerReview":"UNBOUND_SEPARATE_ROOT_REVIEW_REQUIRED",
        "parentControllerRoot":"474e3f2379969807f8dee2c527cc6bfeff4cc6b9ff6382f5a52aa10aa56b691f",
        "historicalDictionaryProductRoot":"c1aebcd86e2597a89b96ed47b31cc57d8ee815960ebf5636766613002624c4ac",
        "historicalDictionaryProductResearch":"b483ae36291b282650def540876b0a05bf2e5b22431e68c38dbf29834b7fe7f9",
        "arrayCompositionAndValueReleasePDF":"ab0f3b5fe5e0deee4befad3811a0de09e4974d0f704109ae826d9faa5971a1d5"}
    spec["peers"][2]["note"]="Inherited conservative PDF1184/1792 floor retained. Actual ended-only release bce47555684979f020fa2fd9c185310a37c03023381e8667dcaed37171f592cf leaves current Mac source160/256; this higher proposed floor grants no native authority."
    spec["peers"][1]["note"]="Research Mac source64/256 after ended-only release264ccef6c373b9a36bba4d7ed37c5f0e14253ceacee114c3451294f468a260db. Separate GCPtemporary256/512 is not a Mac allocation. Any newer Mac allocation requires an explicit current binding."
    spec["baselineOutcomeDispositionSHA256"]="NOT_REQUIRED_FOR_FIRST_BASELINE" if cohort=="baseline" else "UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION"
    spec["hostSelection"]="Inherited exact Mac1 Catalyst route is source-only. A different host requires separate exact source/provenance binding; no host/resource allocation exists."
    spec["ownership"].update(noConsumedStandaloneWorkspaceReuse=True,
        protectedDictionaryR1DispositionSHA256="357a6f77337def47ec3d7c27c5fae492c9ef73323fe47f9b1eb37696dac118f1",
        otherCohortWorkspaceNeverReadOrWritten=True)
    spec["candidateBindingRequirement"]="Candidate remains non-executable until a separate real Root baseline disposition is appended as qualified-baseline-disposition.json, the exact spec/allocation digest matches, and a separate one-attempt candidate grant is supplied."
    spec_raw=jb(spec)
    allocation=copy.deepcopy(parent_alloc)
    allocation.update(schema="pinkha.anytypecore-cohort40-root-native-allocation/1",
        attempt=spec["attempt"],source=spec["source"],cohort=cohort,methods=40,
        controllerSHA256=h(code),specSHA256=h(spec_raw),
        rootSourceReviewSHA256="UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW",
        supervisorSHA256="UNBOUND_REVIEWED_FINITE_CORE40_OUTER",
        otherCohortAuthorized=False,baselineOutcomeDispositionSHA256=spec["baselineOutcomeDispositionSHA256"])
    assert allocation["authorized"] is False and allocation["candidateAuthorized"] is False
    alloc_raw=jb(allocation)
    spec_ops=json_inverse(parent_spec,spec);alloc_ops=json_inverse(parent_alloc,allocation)
    assert jb(undo_json(spec,spec_ops))==parent_spec_raw
    assert jb(undo_json(allocation,alloc_ops))==parent_alloc_raw
    profiles[cohort]={"controller":code,"spec":spec_raw,"allocation":alloc_raw,
        "specInverse":spec_ops,"allocationInverse":alloc_ops,
        "metadata":{"controller":meta(N/cohort/"run_original_anytypecore_cohort.py",code),
            "spec":meta(N/cohort/"native-spec.json",spec_raw),
            "allocation":meta(N/cohort/"root-allocation.template.json",alloc_raw),
            "attempt":spec["attempt"],"work":spec["work"],"control":spec["control"],
            "source":spec["source"],"sourceBytes":spec["originalPackage"]["selectedBytes"],
            "actualInputsCount":len(control_rows),"actualInputBytes":sum(row["bytes"] for row in control_rows)}}

proof={"schema":"pinkha-core40-controller-whole-derivation/1","status":"SOURCE_ONLY_UNBOUND",
    "parentController":meta(parent_path,parent),"parentSpec":meta(PN/"native-spec.json",parent_spec_raw),
    "parentAllocation":meta(PO/"root-allocation.template.json",parent_alloc_raw),
    "parentRootReviewSHA256":"474e3f2379969807f8dee2c527cc6bfeff4cc6b9ff6382f5a52aa10aa56b691f",
    "baselineWholeLiteralSubstitutions":operations,"wholeForwardAndReverseExact":True,
    "inverseApplication":"Exact recorded ASCII byte spans, each intermediate whole-source SHA256 checked; unrelated equal new namespace text is not replaced.",
    "candidateWholeSubstitutions":[{"old":old,"new":new,"count":1} for old,new in candidate_ops],
    "candidateReverseToBaselineExact":True,"candidateAll43FunctionBodiesExact":True,
    "all43ParentDefinitionsAccounted":True,"unchangedParentFunctions":unchanged,
    "changedOrRenamedParentFunctions":changed,"rename":{"execute_baseline":"execute_cohort"},
    "original14LifecycleFunctionsExact":lifecycle,
    "profiles":{c:v["metadata"] for c,v in profiles.items()},
    "specAndAllocationJSONInverses":{c:{"spec":v["specInverse"],"allocation":v["allocationInverse"]} for c,v in profiles.items()},
    "onlyNewFunctionalCohortWork":["68 originals plus four unchanged fixtures","exact three candidate substitutions",
        "40 exact source selectors and actual case identities","per-fixture ten-case result accounting",
        "separate future candidate actual-baseline-disposition binding"],
    "unchangedGuards":["canonical owners and unknown leases","own/OS/peer resource floors","strict whole source and pinned dependencies",
        "same actual Popen ownership and wait4 retirement","same finite native900/overall2100/cleanup180",
        "same bounded two-sweep live generated ENOENT sampler","same strict post-closure custody"],
    "nativeExecuted":False,"MacActions":0}
audit={"schema":"pinkha-core40-inner-namespace-input-audit/1",
    "profiles":{c:v["metadata"] for c,v in profiles.items()},
    "originalMapSHA256":h(map_raw),"sourceFileCount":72,"originalFiles":68,"newFixtureFiles":4,
    "expectedCases":m["expectedCases"],"count":40,"dependencyEntries":1028,"dependencyPins":3,
    "oldExecutableWorkspaceControlAttemptNative10Literals":0,
    "originalDictionaryProductAndFixturePathsRetainedAsOneOfFour":True,
    "baselineCandidateAll43FunctionBodiesEqual":True,"candidateOnlyFourTopLevelLiteralsDiffer":True,
    "nativeInvocationInputs":{"baselineCount":len(control_rows),"candidateCurrentTemplateCount":len(control_rows),
        "candidateNeedsOneActualDispositionInputBeforeAnyFutureGrant":True,"rows":control_rows},
    "completeOuterNamespaceAudit":"UNBOUND; bootstrap/supervisor/observer/launcher are not yet derived or executable",
    "actualHostAdmission":"NOT_RUN","nativeAllocated":False}
plan={"schema":"pinkha-core40-original-package-native-source-proposal/1","status":"SOURCE_ONLY_SEPARATE_ROOT_REVIEW_AND_GRANT_REQUIRED",
    "base":m["qualifiedBase"],"baseline":baseline,"candidate":candidate,"sourceOnlyTask":"1221258390677659",
    "phaseFiles":72,"originalFiles":68,"selectedCases":40,"fixturesUnchanged":True,
    "baselineMethodsObserved":None,"candidateMethodsObserved":None,"baselineFailureAssumed":False,
    "sourceAcceptance":"Only fixed source identity and GCP controller boundary checks; no Swift compilation or native test credit.",
    "futureOutcomeDomains":{"resolution":"actual original resolver exit and three pinned dependency records",
        "compilation":"genuine original AnytypeCore test target, never a copied class or substitute module",
        "methods":"all40 original XCResult identities, each exact once, four classes of10; counts agree with cases",
        "pass":"actual native exit0 plus40Passed/0Failed/0Skipped and all unchanged source/custody/closure gates",
        "red":"actual method failures only when read; preserve assertion details independently of failed-method count",
        "incomplete":"compile, resolver, timeout, missing bundle or partial case set never fabricated as40 failures",
        "candidate":"not automatically launched; separate complete baseline disposition and exact Root grant",
        "closure":"all actual retained handles closed plus independent observation, separate from product acceptance"},
    "profiles":{c:v["metadata"] for c,v in profiles.items()},
    "resources":{"currentEngineSourceMiB":[64,256],"currentEngineNativeMiB":[0,0],
        "proposedOneNativeMiB":[2560,2048],"proposedNativePlusSourceMiB":[2624,2304],
        "sourceGCPAndMacNotFungible":True,"parallelProfilesAllowed":False,
        "currentMacPeersMiB":{"Root":[256,256],"Research":[64,256],"PDF":[160,256]},
        "frozenConservativePDFMiB":[1184,1792],"ResearchSeparateGCPTemporaryMiB":[256,512],
        "currentHostChoiceUnallocated":True,"originalOSAndForeignUnknownHoldsUnchanged":True},
    "standaloneScopesPreserved":{"dictionaryOldR1PhysicalBytesFreed":0,
        "dictionaryUnexecutedR2Unchanged":True,"arrayThrowing8685Unchanged":True,
        "arrayValueA5cUnchanged":True,"handlerDaddUnchanged":True,
        "TaskStreamSeparateOriginalAsyncToolsRoute":True,"AtomicStorageOutsideFrozenCohort":True},
    "originalGeneratedSupportAndSparseCustody":"Retain original strict complete trees and all raw/log/XCResult material; no old cache reuse or cleanup.",
    "historyNote":"The embedded four-block assessment in the source map retains its original pre-materialization noCombinedSwiftFileOrBranchWritten field as historical evidence. The separate actual source commits b766/0af and materialization proof bind the now-written cohort.",
    "outerTransport":"Pending minimal derivative of the existing reviewed Dictionary R2 outer; no stage/native path is executable now."}
assert not N.exists()
N.mkdir(mode=0o755)
for name,b in input_bytes.items():
    p=N/"inputs"/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f:f.write(b)
for cohort,v in profiles.items():
    D=N/cohort;D.mkdir()
    for filename,key in [("run_original_anytypecore_cohort.py","controller"),("native-spec.json","spec"),("root-allocation.template.json","allocation")]:
        with (D/filename).open("xb") as f:f.write(v[key])
for name,value in [("whole-controller-spec-allocation-inverse-r1.json",proof),("namespace-input-audit-r1.json",audit),("PLAN.json",plan)]:
    with (N/name).open("xb") as f:f.write(jb(value))
for name,before_bytes,after_bytes in [
    ("dictionary-parent-to-core40-baseline.diff",parent,baseline_source),
    ("baseline-to-candidate.diff",baseline_source,candidate_source)]:
    diff="".join(difflib.unified_diff(before_bytes.decode().splitlines(True),after_bytes.decode().splitlines(True),
                                    fromfile="original/"+name,tofile="derived/"+name)).encode()
    with (N/name).open("xb") as f:f.write(diff)
complete={"profiles":{c:v["metadata"] for c,v in profiles.items()},"unchangedDefinitions":len(unchanged),
    "changedDefinitions":changed,"wholeOperations":len(operations),"inputs":len(control_rows),
    "inputBytes":sum(row["bytes"] for row in control_rows),"sourceOnly":True,
    "proof":meta(N/"whole-controller-spec-allocation-inverse-r1.json",jb(proof)),
    "audit":meta(N/"namespace-input-audit-r1.json",jb(audit)),"plan":meta(N/"PLAN.json",jb(plan))}
with (N/"source-authoring-completion-r1.json").open("xb") as f:f.write(jb(complete))
print(json.dumps(complete))
