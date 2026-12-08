import pathlib,subprocess,json,hashlib,runpy,datetime,shutil,os,sys
r=pathlib.Path('/Users/m1/builds/otz-release-bitcode-control-492f9042')
s=pathlib.Path('/Users/m1/builds/otz-sdk-successor-475cf768/source')
c=pathlib.Path('/Users/m1/builds/otz-release-admission-control-492f9042')
e=s/'build/split-release-device02-evidence'
out=r/'build/bitcode-tool-probe01';out.mkdir(parents=True,exist_ok=False)
tool=pathlib.Path('/Applications/Xcode_27.2.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/bitcode_strip')
profile_path=c/'Tools/OriginalEditor/ApplicationRelease/application-native-device-exports.json'
profile=json.loads(profile_path.read_bytes())['profiles']['libssh2.framework'];packaging=profile['device_packaging']
fat=s/'build/split-release-device02-work/producer-derived/Build/Products/Release-Anytype-iphoneos/libssh2.framework/libssh2'
raw=fat.read_bytes();record=profile['selected_arm64'];selected=raw[record['offset']:record['offset']+record['bytes']]
def sha(b):return hashlib.sha256(b).hexdigest()
assert {'bytes':len(selected),'sha256':sha(selected)}==packaging['original_arm64']
helper=s/'Tools/OriginalEditor/hosted_libssh2_bitcode.py'
assert sha(helper.read_bytes())=='27048f09af1cb590d808d5afbb8b00219a3f5cf3cab0429f7d2e1233e219fcd0'
assert helper.read_bytes()==subprocess.check_output(['git','show','917570b6e00a86235f62261ea31e4f0277f0a42d:Tools/OriginalEditor/hosted_libssh2_bitcode.py'],cwd=s)
tool_before=tool.read_bytes();assert len(tool_before)==214688 and sha(tool_before)=='3a7e322f06f85a1ac8cd7ce01251a5776b79ea905eae7b557c8f14136f212ae1'
input=out/'libssh2.original-arm64';output=out/'libssh2.apple-stripped-arm64';input.write_bytes(selected)
commands=[]
def call(args,label,env=None):
 p=subprocess.run(args,text=True,capture_output=True,timeout=60,env=env)
 (out/(label+'.stdout.log')).write_text(p.stdout);(out/(label+'.stderr.log')).write_text(p.stderr)
 row={'command':args,'returncode':p.returncode,'stdout_sha256':sha(p.stdout.encode()),'stderr_sha256':sha(p.stderr.encode())};commands.append(row)
 assert p.returncode==0,(label,p.stderr)
 return p
start=datetime.datetime.now(datetime.timezone.utc).isoformat()
call(['codesign','--verify','--strict','-R','=identifier "com.apple.bitcode_strip" and anchor apple',str(tool)],'apple-identity')
env=dict(os.environ,DEVELOPER_DIR='/Applications/Xcode_27.2.app/Contents/Developer')
version=call(['xcodebuild','-version'],'actual-xcode',env).stdout.strip()
assert version=='Xcode 27.2\nBuild version 27B52'
call([str(tool),str(input),'-r','-o',str(output)],'actual-apple-strip')
new=output.read_bytes()
assert {'bytes':len(new),'sha256':sha(new)}==packaging['stripped_arm64'],(len(new),sha(new))
semantic=runpy.run_path(str(helper))['verify'](selected,new)
assert input.read_bytes()==selected and tool.read_bytes()==tool_before and fat.read_bytes()==raw
failure=(e/'execution.json').read_bytes()
assert sha(failure)=='4a47318b7a580be68a6dde1b31b79327a4617ceb9f8ed99d269b2b5819b83927'
result={'schema':'otzaria.actual-xcode27.2-bitcode-tool-observation/1','status':'PASS_EXACT_HISTORICAL_OUTPUT_AND_UNCHANGED_SEMANTIC_VERIFIER','started_at':start,'finished_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_sha':'917570b6e00a86235f62261ea31e4f0277f0a42d','failed_compiler_control':'e259e3460db9a567aecadc557d09626c73fdc82a','failed_execution_sha256':sha(failure),'historical_profile':{'path':str(profile_path),'sha256':sha(profile_path.read_bytes())},'historical_tool':packaging['apple_bitcode_strip'],'actual_tool':{'path':str(tool),'bytes':len(tool_before),'sha256':sha(tool_before),'xcode':version,'apple_requirement_verified':True},'original_fat':{'path':str(fat),'bytes':len(raw),'sha256':sha(raw)},'original_arm64':packaging['original_arm64'],'stripped_arm64':packaging['stripped_arm64'],'semantic_helper':{'path':str(helper),'sha256':sha(helper.read_bytes())},'semantic_proof':semantic,'commands':commands,'original_source_and_input_unchanged':True,'native_compiles':0,'sdk_or_app_acceptance':False}
(out/'RESULT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
shutil.copy2(e/'execution.json',out/'FAILED-DEVICE02-EXECUTION.json')
print(json.dumps({k:v for k,v in result.items() if k not in ['semantic_proof','commands']},sort_keys=True))
print('SEMANTIC_STATUS',semantic.get('status'), 'RESULT_SHA256',sha((out/'RESULT.json').read_bytes()))
