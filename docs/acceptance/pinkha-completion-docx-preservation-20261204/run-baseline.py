import pathlib,subprocess,json,datetime,os,hashlib
root=pathlib.Path(__file__).parent
env=os.environ.copy();env['DEVELOPER_DIR']='/Applications/Xcode_27.2.app/Contents/Developer'
env['PINKHA_DOCX_PRESERVATION_ARTIFACTS']=str(root/'artifacts-baseline')
cmd=['/usr/bin/xcrun','swift','test','--package-path',str(root),'--scratch-path',str(root/'.build'),'--jobs','2','--filter','(PinkhaAuthoringExportTests/testDOCXXML|PinkhaNativeDocumentExporterTests/testNativeDOCXXML)']
start=datetime.datetime.now(datetime.timezone.utc).isoformat()
versions={name:subprocess.run(args,env=env,capture_output=True,text=True).stdout for name,args in [('xcode',['/usr/bin/xcodebuild','-version']),('swift',['/usr/bin/xcrun','swift','--version'])]}
with (root/'baseline.log').open('w') as log:
    result=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
receipt={'startedUTC':start,'finishedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':cmd,'exitCode':result.returncode,'versions':versions,'DEVELOPER_DIR':env['DEVELOPER_DIR'],'inputManifestSHA256':hashlib.sha256((root/'baseline-inputs.json').read_bytes()).hexdigest(),'logSHA256':hashlib.sha256((root/'baseline.log').read_bytes()).hexdigest(),'disk':subprocess.run(['df','-k','/System/Volumes/Data'],capture_output=True,text=True).stdout}
(root/'baseline-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
