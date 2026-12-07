#!/usr/bin/env python3
"""Only extracted Core40 source functions with labelled GCP data models; no native/main."""
import ast, copy, hashlib, json, os, pathlib, re, stat
P=pathlib.Path
B=P("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"anytypecore-four-fixture-cohort-preclaim";N=A/"native-controller-r1";S=A/"source-r1"
D=N/"gcp-boundary-probe-r2"
assert not D.exists();D.mkdir()
source_path=N/"baseline/run_original_anytypecore_cohort.py"
raw=source_path.read_bytes();assert hashlib.sha256(raw).hexdigest()=="d250f092242db8d669dd39bee86371eb6acb712b1774f8857f882e9b1ee87cd5"
source=raw.decode();parsed=ast.parse(source)
defs={n.name:n for n in parsed.body if isinstance(n,ast.FunctionDef)}
extracts={name:ast.get_source_segment(source,defs[name]) for name in ("package_rows","actual_cases","xcode_arguments")}
constants={}
names={"BASELINE_SOURCE","CANDIDATE_SOURCE","PACKAGE_BYTES","PRODUCT_BLOBS","FIXTURES","LOCAL_PACKAGES","COMPILED_ROOTS","DESTINATION"}
for n in parsed.body:
    if isinstance(n,ast.Assign):
        for target in n.targets:
            if isinstance(target,ast.Name) and target.id in names:constants[target.id]=ast.literal_eval(n.value)
assert set(constants)==names
spec=json.loads((N/"baseline/native-spec.json").read_bytes())
m=json.loads((N/"inputs/original-package-inputs.json").read_bytes())
ns={**constants,"P":P,"json":json,"hashlib":hashlib,"re":re,"spec":spec,"COHORT":"baseline"}
def exact_input(name,digest,limit=16*1024**2):
    p=N/"inputs"/name;b=p.read_bytes()
    assert len(b)<=limit and hashlib.sha256(b).hexdigest()==digest
    return b
ns["exact_input"]=exact_input
exec(compile("\n\n".join(extracts.values()),"EXTRACTED_SOURCE_FUNCTIONS_ONLY","exec"),ns)
package_results=[]
for cohort in ("baseline","candidate"):
    ns["COHORT"]=cohort
    rows=ns["package_rows"]()
    assert len(rows)==72
    for path,item in rows.items():
        expected=(S/cohort/path).read_bytes()
        assert item["content"]==expected
        assert item["sha256"]==hashlib.sha256(expected).hexdigest()
    package_results.append({"cohort":cohort,"files":len(rows),"bytes":sum(x["bytes"] for x in rows.values()),
                            "allActualGCPMaterializedBytesExact":True,"fixtureFiles":4,"candidateChangedProductFiles":3 if cohort=="candidate" else 0})
work=D/"model-work"
for path,klass,blob in constants["FIXTURES"]:
    p=work/"source"/path;p.parent.mkdir(parents=True,exist_ok=True)
    data=(S/"baseline"/path).read_bytes();assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==blob
    with p.open("xb") as f:f.write(data)
expected=m["expectedCases"];assert len(expected)==40
def nodes(results):
    return [{"nodeType":"Test Case","nodeIdentifier":"AnytypeCoreTests/"+name,"result":outcome}
            for name,outcome in results]
passed=[(name,"Passed") for name in expected]
def counts(passed=40,failed=0,skipped=0,total=None):
    return {"totalTestCount":passed+failed+skipped if total is None else total,
            "passedTests":passed,"failedTests":failed,"skippedTests":skipped}
cases=[
    {"name":"all40_pass_with_zero_native_exit","nativeExit":0,"rows":passed,"counts":counts(),"complete":True,"accept":True},
    {"name":"actual_two_failed_methods_preserved","nativeExit":65,"rows":[(n,"Failed" if i in (0,39) else "Passed") for i,(n,r) in enumerate(passed)],"counts":counts(38,2),"complete":True,"accept":False},
    {"name":"nonzero_native_exit_not_green","nativeExit":65,"rows":passed,"counts":counts(),"complete":True,"accept":False},
    {"name":"missing_one_case_not_complete","nativeExit":65,"rows":passed[:-1],"counts":counts(39),"complete":False,"accept":False},
    {"name":"duplicate_identity_not_complete","nativeExit":0,"rows":passed[:-1]+passed[:1],"counts":counts(),"complete":False,"accept":False},
    {"name":"extra_unknown_case_not_complete","nativeExit":0,"rows":passed+[("UnknownTests/testExtra()","Passed")],"counts":counts(41),"complete":False,"accept":False},
    {"name":"summary_disagrees_with_actual_case_results","nativeExit":0,"rows":[(n,"Failed" if i==0 else "Passed") for i,(n,r) in enumerate(passed)],"counts":counts(),"complete":False,"accept":False},
    {"name":"skipped_case_is_not_acceptance","nativeExit":0,"rows":[(n,"Skipped" if i==0 else "Passed") for i,(n,r) in enumerate(passed)],"counts":counts(39,0,1),"complete":True,"accept":False},
    {"name":"no_result_bundle_keeps_counts_null","nativeExit":65,"rows":[],"counts":None,"bundle":False,"complete":False,"accept":False},
    {"name":"failed_original_result_reader_keeps_counts_null","nativeExit":65,"rows":passed,"counts":counts(),"summaryExit":1,"complete":False,"accept":False},
    {"name":"unknown_result_value_not_complete","nativeExit":65,"rows":[(n,"Cancelled" if i==0 else "Passed") for i,(n,r) in enumerate(passed)],"counts":counts(39,1),"complete":False,"accept":False},
    {"name":"noninteger_summary_not_complete","nativeExit":0,"rows":passed,"counts":{**counts(),"passedTests":"40"},"complete":False,"accept":False}
]
results=[]
for model in cases:
    phase=D/model["name"];phase.mkdir()
    bundle=phase/"AnytypeCoreCohort40.xcresult"
    if model.get("bundle",True):bundle.mkdir()
    summary_path=phase/"model-summary.json";tests_path=phase/"model-tests.json";stderr=phase/"model-stderr.txt"
    summary_path.write_text(json.dumps(model["counts"])+"\n")
    tests_path.write_text(json.dumps({"children":[{"children":nodes(model["rows"])}]})+"\n")
    stderr.write_text("")
    calls=[];writes={}
    def command(label,argv,limit):
        calls.append({"label":label,"argv":argv,"limit":limit,"execution":"MODEL_ONLY_NO_PROCESS"})
        if label=="xcresult-summary":return {"exit":model.get("summaryExit",0)},summary_path,stderr
        if label=="xcresult-tests":return {"exit":model.get("testsExit",0)},tests_path,stderr
        assert label=="xcresult-attachments"
        (phase/"native-attachments").mkdir()
        return {"exit":0},stderr,stderr
    def regular(path,limit=16*1024**2):
        data=P(path).read_bytes();assert len(data)<=limit
        return data
    def put(path,value):writes[str(path)]=copy.deepcopy(value)
    ns.update(WORK=work,phase=phase,r={"nativeExit":model["nativeExit"],"tests_run":None},
              regular=regular,command=command,put=put,save=lambda:None,tree=lambda p:{},
              os=os,stat=stat,MIB=1024**2)
    observed=ns["actual_cases"]()
    assert observed["complete40"] is model["complete"],model["name"]
    assert observed["nativeAcceptance"] is model["accept"],model["name"]
    if model.get("bundle",True) and model.get("summaryExit",0)==0:
        assert len(observed["fixtureCohorts"])==4
    else:assert observed["counts"] is None and ns["r"]["tests_run"] is None
    if model["name"]=="actual_two_failed_methods_preserved":
        assert observed["counts"]["failedTests"]==2
        assert sum(row["failed"] for row in observed["fixtureCohorts"].values())==2
    if model["name"]=="missing_one_case_not_complete":
        assert ns["r"]["tests_run"]==39
    record={"name":model["name"],"expected":{"complete40":model["complete"],"nativeAcceptance":model["accept"]},
            "observed":observed,"modelCalls":calls,"nativeOrSwiftExecution":False,"status":"SOURCE_BOUNDARY_PASS"}
    (phase/"source-boundary-result.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
    results.append({"name":model["name"],"complete40":observed["complete40"],"nativeAcceptance":observed["nativeAcceptance"],
                    "counts":observed["counts"],"modeledCalls":len(calls),"status":"SOURCE_BOUNDARY_PASS"})
# Actual input bytes mutated only in the isolated GCP model copy.
fixture=work/"source"/constants["FIXTURES"][0][0]
original=fixture.read_bytes()
with fixture.open("wb") as f:f.write(original+b"\n// model-only corruption\n")
rejected=False
try:ns["actual_cases"]()
except AssertionError:rejected=True
assert rejected
results.append({"name":"changed_fixture_bytes_refused_before_native_reader","status":"SOURCE_BOUNDARY_PASS",
                "fixtureSHAChanged":True,"refused":True,"modelOnly":True})
ns.update(WORK=work,phase=D/"selector-model",spec=spec,DESTINATION=constants["DESTINATION"])
argv=ns["xcode_arguments"]("original-native40")
selectors=[x for x in argv if x.startswith("-only-testing:")]
assert selectors==["-only-testing:AnytypeCoreTests/"+x.removesuffix("()") for x in expected]
assert len(selectors)==len(set(selectors))==40
assert argv[argv.index("-parallel-testing-enabled")+1]=="NO"
proof={"schema":"pinkha-core40-extracted-source-boundary-check/1","status":"GCP_SOURCE_BOUNDARIES_PASS_NATIVE_NOT_RUN",
    "source":str(source_path),"sourceSHA256":hashlib.sha256(raw).hexdigest(),
    "functions":{name:{"bytes":len(value.encode()),"sha256":hashlib.sha256(value.encode()).hexdigest()} for name,value in extracts.items()},
    "packageProfiles":package_results,"cases":results,"caseCount":len(results),"exactSelectors":selectors,
    "original40SourceCases":expected,"wholeControllerMainExecuted":False,"processesSpawned":0,"SwiftOrMacExecution":False,
    "models":"These are explicit local JSON/XCResult-structure models and original source-byte checks, not native outcomes, owned-child observations or compiler acceptance.",
    "nativeAcceptanceRemains":"NOT_RUN"}
p=D/"source-boundary-proof-r1.json";data=(json.dumps(proof,indent=2,sort_keys=True)+"\n").encode();p.write_bytes(data)
print(json.dumps({"path":str(p),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),
    "cases":len(results),"profiles":package_results,"sourceOnly":True}))
