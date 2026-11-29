function buildPlainCopyInstaller(previous, previousSourceInstallation, sourceItems, H) {
 const donorPin={git:"1ee8eec271e6da6d7a28d27cf4107c24a9da6692",bytes:99415,sha256:"d17eb52560364af0f56b5575d0ecfa7e06ccd66fbdb144a766afc84ea0e04f3d"};
 if(H.gitBlobSHA(previous)!==donorPin.git||H.utf8(previous).length!==donorPin.bytes||H.sha256(previous)!==donorPin.sha256)throw Error("installer donor");
 if(H.utf8(previousSourceInstallation).length!==2424||H.sha256(previousSourceInstallation)!=="0d530125004b769c63c1adcea33c2cd87bd03457250f53a1770591f6309e4b22")throw Error("old source installation");
 const line=previous.split("\n")[2],prefix="PACKET=json.loads(",suffix=")";
 if(!line.startsWith(prefix)||!line.endsWith(suffix))throw Error("literal original packet");
 const packet=JSON.parse(JSON.parse(line.slice(prefix.length,-suffix.length)));
 packet.priorSourceInstallationB64=H.b64encode(H.utf8(previousSourceInstallation));
 const wanted=["failed_native10_plain_lower.py","enter_failed_native10_plain_lower.py"];
 if(sourceItems.length!==2||sourceItems.some((s,i)=>s.name!==wanted[i]||!s.raw))throw Error("closed new source set");
 packet.sources=sourceItems.map(s=>({name:s.name,bytes:H.utf8(s.raw).length,sha256:H.sha256(s.raw),gitBlob:H.gitBlobSHA(s.raw),base64:H.b64encode(H.utf8(s.raw))}));
 const edits=[];
 const replace=(before,after,name)=>{if(previous.split(before).length-1!==1)throw Error("one installer edit "+name);previous=previous.replace(before,after);edits.push({name,before,after,occurrences:1});};
 replace(line,"PACKET=json.loads("+JSON.stringify(JSON.stringify(packet))+")","bind original receipts and exact new source bytes");
 replace("schema':'pinkha-failed-native10-lower-exclusive-source-installation-v1'","schema':'pinkha-failed-native10-plain-copy-exclusive-source-installation-v1'","new evidence schema");
 replace("    require(len(expected)==15 and sorted(expected)==last['exactFinalNames'],'exact fifteen existing controls')",
 "    require(len(expected)==15 and sorted(expected)==last['exactFinalNames'],'exact fifteen earlier controls')\n    previous_source_raw=base64.b64decode(PACKET['priorSourceInstallationB64'])\n    require(len(previous_source_raw)==2424 and hashlib.sha256(previous_source_raw).hexdigest()=='0d530125004b769c63c1adcea33c2cd87bd03457250f53a1770591f6309e4b22','exact original two-source installation')\n    previous_source=json.loads(previous_source_raw)\n    require(previous_source['status']=='PASS_EXACT_LOWER_CONTROLS_INSTALLED_NOT_EXECUTED' and previous_source['allFifteenOriginalBytesAndMetadataUnchanged'] is True and previous_source['allTwoNewSourceBytesAndMetadataExact'] is True,'successful original source installation')\n    for row in previous_source['newFiles']:\n        name=row['path'].removeprefix(PREP+'/');require(name not in expected and name in ('failed_native10_lower.py','enter_failed_native10_lower.py'),'preserve exact old source set');expected[name]=row\n    require(len(expected)==17 and sorted(expected)==previous_source['exactFinalNames'],'exact seventeen existing controls')","preserve all seventeen existing controls");
 replace("('failed_native10_lower.py','enter_failed_native10_lower.py') and len(data)","('failed_native10_plain_lower.py','enter_failed_native10_plain_lower.py') and len(data)","exclusive new source names");
 replace("absent=[s[0]['name'] for s in sources]+['failed-native10-lower-manifest.json','failed-native10-lower-candidate.json','failed-native10-lower-admission.json']",
 "absent=[s[0]['name'] for s in sources]+['failed-native10-lower-manifest.json','failed-native10-lower-candidate.json','failed-native10-lower-admission.json','failed-native10-plain-lower-manifest.json','failed-native10-plain-lower-candidate.json','failed-native10-plain-lower-admission.json']","both refused old and new control outputs absent");
 replace("'all fifteen original bytes and eleven current fields unchanged'","'all seventeen original bytes and eleven current fields unchanged'","explicit preserved count");
 replace("allFifteenOriginalBytesAndMetadataUnchanged=True","allSeventeenOriginalBytesAndMetadataUnchanged=True","result count");
 replace("status='PASS_EXACT_LOWER_CONTROLS_INSTALLED_NOT_EXECUTED'","status='PASS_EXACT_PLAIN_COPY_CONTROLS_INSTALLED_NOT_EXECUTED'","new result status");
 replace("[('/',2*1024**3),('/mnt/development',512*1024**2+need)]","[('/',2281701376),('/mnt/development',1577058304+need)]","retain stronger native admission before installation");
 return {source:previous,donorPin,edits};
}