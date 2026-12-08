def actual_cases():
    expected=[]
    fixture_cases={}
    for path,klass,blob in FIXTURES:
        raw=regular(WORK/"source"/path)
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob
        methods=re.findall(r"^    func (test[A-Za-z0-9_]+)\(",raw.decode("utf-8"),re.M)
        assert len(methods)==len(set(methods))==10
        cases=sorted(klass+"/"+name+"()" for name in methods)
        fixture_cases[klass]=cases; expected.extend(cases)
    expected=sorted(expected)
    assert len(expected)==len(set(expected))==40 and expected==spec["expectedCases"]
    result_path=phase/"AnytypeCoreCohort40.xcresult"
    observation={"expected":expected,"rawNativeExit":r.get("nativeExit"),
        "complete40":False,"nativeAcceptance":False,"cases":[],"counts":None,
        "wholeAppAcceptance":False,"currentApplicationCallerClaim":False,
        "baselineFailureAssumed":False,"resultBundlePresent":os.path.lexists(result_path)}
    if os.path.lexists(result_path):
        st=result_path.lstat()
        assert stat.S_ISDIR(st.st_mode) and not result_path.is_symlink() and result_path.resolve()==result_path
        summary_row,out,err=command("xcresult-summary",["/usr/bin/xcrun","xcresulttool","get",
            "test-results","summary","--path",str(result_path)],60)
        tests_row,tests_out,tests_err=command("xcresult-tests",["/usr/bin/xcrun","xcresulttool","get",
            "test-results","tests","--path",str(result_path)],60)
        observation["summaryExit"]=summary_row["exit"]; observation["testsExit"]=tests_row["exit"]
        if summary_row["exit"]==0 and tests_row["exit"]==0:
            summary=json.loads(regular(out,8*MIB)); native_tree=json.loads(regular(tests_out,8*MIB))
            counts={key:summary.get(key) for key in ("totalTestCount","passedTests","failedTests","skippedTests")}
            nodes=[]
            def visit(value):
                if isinstance(value,dict):
                    if value.get("nodeType")=="Test Case": nodes.append(value)
                    for child in value.values(): visit(child)
                elif isinstance(value,list):
                    for child in value: visit(child)
            visit(native_tree)
            found=[]; unknown=[]
            for node in nodes:
                identifier=node.get("nodeIdentifier")
                matches=[name for name in expected if isinstance(identifier,str)
                         and (identifier==name or identifier.endswith("/"+name))]
                if len(matches)!=1 or node.get("result") not in ("Passed","Failed","Skipped"):
                    unknown.append(node)
                else:
                    found.append({"sourceCase":matches[0],"nativeIdentifier":identifier,
                                  "result":node["result"],"nativeNode":node})
            observation.update(counts=counts,cases=found,unexpectedCases=unknown,
                actualNativeCaseNodes=len(nodes),rawIssueDescriptions=summary.get("testFailures"),
                wholeOriginalTestTargetCompiledClaim=r.get("nativeExit")==0 or bool(nodes))
            complete=(not unknown and len(found)==40 and sorted(x["sourceCase"] for x in found)==expected
                and counts["totalTestCount"]==40
                and all(type(counts[k]) is int for k in counts)
                and sum(counts[k] for k in ("passedTests","failedTests","skippedTests"))==40
                and counts["passedTests"]==sum(x["result"]=="Passed" for x in found)
                and counts["failedTests"]==sum(x["result"]=="Failed" for x in found)
                and counts["skippedTests"]==sum(x["result"]=="Skipped" for x in found))
            observation["fixtureCohorts"]={}
            for klass,cases in fixture_cases.items():
                actual=[row for row in found if row["sourceCase"] in cases]
                observation["fixtureCohorts"][klass]={"expected":cases,"actualCases":actual,
                    "complete10":len(actual)==10 and sorted(row["sourceCase"] for row in actual)==cases,
                    "passed":sum(row["result"]=="Passed" for row in actual),
                    "failed":sum(row["result"]=="Failed" for row in actual),
                    "skipped":sum(row["result"]=="Skipped" for row in actual)}
            assert len(observation["fixtureCohorts"])==4
            observation["complete40"]=complete and all(row["complete10"] for row in observation["fixtureCohorts"].values())
            complete=observation["complete40"]
            observation["nativeAcceptance"]=bool(r.get("nativeExit")==0 and complete
                and counts["passedTests"]==40 and counts["failedTests"]==counts["skippedTests"]==0)
            if type(counts["totalTestCount"]) is int:
                r["tests_run"]=counts["totalTestCount"]
        attachments=phase/"native-attachments"
        assert not os.path.lexists(attachments)
        row,out,err=command("xcresult-attachments",["/usr/bin/xcrun","xcresulttool","export",
            "attachments","--path",str(result_path),"--output-path",str(attachments)],60)
        observation["attachmentExportExit"]=row["exit"]
        observation["attachmentExport"]=tree(attachments)
        observation["originalXCResultRetainedForWitnessReadback"]=True
        observation["exportedWitnessContentQualified"]=False
    r["actualCases"]=observation
    r["nativeAcceptance"]=observation["nativeAcceptance"]
    put(phase/"actual-cases.json",observation)
    save()
    return observation
