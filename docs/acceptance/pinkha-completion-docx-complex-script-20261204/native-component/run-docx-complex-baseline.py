import pathlib,subprocess,json,datetime,os,hashlib
root=pathlib.Path("/Users/m1/builds/pinkha-completion-quote-source-f3d749a0")
env=os.environ.copy();env["DEVELOPER_DIR"]="/Applications/Xcode_27.2.app/Contents/Developer"
env["SWIFTPM_MODULECACHE_OVERRIDE"]=str(root/".module-cache")
env["CLANG_MODULE_CACHE_PATH"]=str(root/".clang-module-cache")
env["PINKHA_DOCX_COMPLEX_SCRIPT_ARTIFACTS"]=str(root/"docx-complex-baseline-artifacts")
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((root/"docx-complex-baseline-inputs.json").read_text())
before={f["target"]:digest(root/f["target"]) for f in manifest["files"]}
cmd=["/usr/bin/xcrun","swift","test","--package-path",str(root),"--scratch-path",str(root/".build"),"--jobs","2","--filter","PinkhaNativeDocumentExporterTests/(testNativeDOCXCodeParagraphRetainsComplexScriptFontAndSize|testNativeDOCXInlineCodeAndRealFootnoteKeepComplexScriptFormatting)"]
start=datetime.datetime.now(datetime.timezone.utc).isoformat()
versions={n:subprocess.run(a,env=env,capture_output=True,text=True).stdout for n,a in [("xcode",["/usr/bin/xcodebuild","-version"]),("swift",["/usr/bin/xcrun","swift","--version"])]}
with (root/"docx-complex-baseline.log").open("wb") as log:
    p=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
    (root/"docx-complex-baseline-native-pid.json").write_text(json.dumps({"pid":p.pid,"atUTC":start}))
    try:exitCode=p.wait(timeout=360)
    except subprocess.TimeoutExpired:
        p.terminate()
        try:p.wait(timeout=15)
        except subprocess.TimeoutExpired:p.kill();p.wait()
        exitCode=124
after={f["target"]:digest(root/f["target"]) for f in manifest["files"]}
receipt={"startedUTC":start,"finishedUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"sourceBase":manifest["base"],"command":cmd,"exitCode":exitCode,"versions":versions,"DEVELOPER_DIR":env["DEVELOPER_DIR"],"inputManifestSHA256":digest(root/"docx-complex-baseline-inputs.json"),"logSHA256":digest(root/"docx-complex-baseline.log"),"inputsUnchanged":before==after}
(root/"docx-complex-baseline-receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(receipt,ensure_ascii=False),flush=True)
