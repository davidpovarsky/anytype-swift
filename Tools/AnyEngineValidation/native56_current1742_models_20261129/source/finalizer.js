(function finalizeCurrentNative56Models(inputs,H,builderSource,sdkCompatibilitySource) {
const BUILDER_PIN={"gitBlob":"50fd4b45f9efc4d1c79cf6ee8c94b583aac43fac","bytes":30799,"sha256":"4be72efb7a4be6dc91d6801dfd83fdf6cc59f223d43368a70d8f8e56432c15ea"};
const SDK_COMPATIBILITY_PIN={"gitBlob":"94622ca7e2ab9890180b110ab942e35cfda16f37","bytes":24154,"sha256":"74dddefee70dd1765c90d9683ec869153971906402824beed1f7ca661b1f4de4"};
const EXTRA_PINS={"journalGNUPacket":{"gitBlob":"3ae427536cdb2de7d72bde27047cfb2973c958e3","bytes":152926,"sha256":"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1"},"osuserQualification":{"gitBlob":"907f3efadbe88ae7e38bcc081642d959ad4bfa1f","bytes":3757,"sha256":"f6454f047ea0abe7c8b6e7bc507f62187947dd2dd21b0bd97228319b07ffd852"},"osuserLookup":{"gitBlob":"4f78dcad23dbd9ff547a1e759a34c771e8a1b59b","bytes":3526,"sha256":"9ed2800b5271dcaa260b4d335dc0b65c45c3ac7a3dc359ce69126f660a19035f"},"osuserGroup":{"gitBlob":"9b033b89815e31f9226a6715b6a75efbcd7c175f","bytes":601,"sha256":"c3270991ecea12944ee46ce9633f7df85b7181dcd1e0bf1a7f2213c877e8f674"}};

function need(v,m){if(!v)throw new Error("native56 current1742 final model: "+m);}
function preciseJSON(raw){let out="",i=0;while(i<raw.length){if(raw[i]==='"'){let j=i+1;while(j<raw.length){if(raw[j]==="\\"){j+=2;continue;}if(raw[j++]==='"')break;}out+=raw.slice(i,j);i=j;}else if(raw[i]==="-"||/[0-9]/.test(raw[i])){const m=/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/.exec(raw.slice(i));if(!m)throw Error("numeric token");const t=m[0];out+=/^-?\d+$/.test(t)&&!Number.isSafeInteger(Number(t))?JSON.stringify(t):t;i+=t.length;}else out+=raw[i++];}return JSON.parse(out);}
function joined(raw,p,label){need(typeof raw==="string"&&H.utf8(raw).length===p.bytes&&H.sha256(raw)===p.sha256&&H.gitBlobSHA(raw)===p.gitBlob,"whole input "+label);return raw;}
function samePin(a,b){return a&&b&&a.gitBlob===b.gitBlob&&a.bytes===b.bytes&&a.sha256===b.sha256;}
function eq(a,b){return JSON.stringify(a)===JSON.stringify(b);}
need(BUILDER_PIN!==null,"current base constructor must be frozen");
joined(builderSource,BUILDER_PIN,"exact current pure base constructor");
joined(sdkCompatibilitySource,SDK_COMPATIBILITY_PIN,"exact current SDK838/retained-CRDT composition");
for(const [name,p] of Object.entries(EXTRA_PINS))joined(inputs[name],p,name);
const baseInputs=Object.fromEntries(Object.entries(inputs).filter(([name])=>!Object.prototype.hasOwnProperty.call(EXTRA_PINS,name)));
const built=eval(builderSource)(baseInputs,H,sdkCompatibilitySource);
const g=JSON.parse(inputs.journalGNUPacket),osq=preciseJSON(inputs.osuserQualification);
const sourceAudits={SDK:preciseJSON(inputs.currentSourceAudit),ANY:preciseJSON(inputs.anySourceAudit)};
const sourceAuditPins={SDK:{gitBlob:H.gitBlobSHA(inputs.currentSourceAudit),bytes:H.utf8(inputs.currentSourceAudit).length,sha256:H.sha256(inputs.currentSourceAudit)},ANY:{gitBlob:H.gitBlobSHA(inputs.anySourceAudit),bytes:H.utf8(inputs.anySourceAudit).length,sha256:H.sha256(inputs.anySourceAudit)}};
const sourceRows={SDK:new Map(),ANY:new Map()};
const groupSpecs={SDK:[["staged",838]],ANY:[["reusedSDK838",838],["stagedOuterANY",904]]};
for(const context of ["SDK","ANY"]){
 const audit=sourceAudits[context],model=built.models[context];
 need(audit.compilationOrTestAcceptance===false,"source receipt is metadata-only "+context);
 need(samePin(audit.currentSDK838Map,model.sourceMaps.SDK),"current SDK source map "+context);
 if(context==="ANY")need(samePin(audit.finalCombined1742Map,model.sourceMaps.combined),"current combined map");
 for(const[group,count]of groupSpecs[context]){
  const rows=audit[group];need(Array.isArray(rows)&&rows.length===count,"complete actual "+context+"/"+group);
  for(let index=0;index<rows.length;index++){
   const row=rows[index],identity=row.identity||row.identity10;
   need(typeof row.path==="string"&&!sourceRows[context].has(row.path)&&Number.isSafeInteger(row.bytes)&&row.bytes>=0&&/^[0-9a-f]{64}$/.test(row.sha256),"unique source receipt row");
   need(Array.isArray(identity)&&identity.length===10&&identity[2]===33152&&identity[6]===row.bytes,"actual private staged mode and size");
   sourceRows[context].set(row.path,{group,index,bytes:row.bytes,sha256:row.sha256});
  }
 }
}
need(osq.status==="QUALIFIED_SOURCE_READ_NOT_GNU_OR_NATIVE_ACCEPTANCE"&&osq.originalExitCode===0&&osq.allOwnedDescriptorsClosed===true&&osq.payloadBytesRead===4127&&osq.rows.length===2,"retained actual os/user source read");
const osuserPins=new Map();
for(const[name,leaf]of[["osuserLookup","cgo_lookup_cgo.go"],["osuserGroup","getgrouplist_unix.go"]]){
 const path="/mnt/development/toolchains/go1.27.4/go/src/os/user/"+leaf,row=osq.rows.find(r=>r.path===path);
 need(row&&samePin(row,EXTRA_PINS[name])&&row.beforeOpenAfterFinalEqual===true&&row.fullMetadata11.length===11,"retained whole os/user pin");
 osuserPins.set(path,{path,metadataField:"CgoFiles",...EXTRA_PINS[name],bodyWitness:{qualification:EXTRA_PINS.osuserQualification,originalPath:path,originalFullMetadata11:row.fullMetadata11},authority:"RETAINED_ORIGINAL_OSUSER_SOURCE_READ_NOT_CURRENT_NATIVE56_BYTE_ADMISSION"});
}
need(g.selectedSources.length===23&&g.selectedSources.reduce((n,r)=>n+r.bytes,0)===44029&&g.selectedSourceCounts.total===23&&g.selectedSourceCounts.bytes===44029,"exact journal GNU source subset");
const sharedPins=new Map();
for(const row of g.selectedSources){
 need(!sharedPins.has(row.path)&&Number.isSafeInteger(row.bytes)&&row.bytes>0&&/^[0-9a-f]{64}$/.test(row.sha256)&&/^[0-9a-f]{40}$/.test(row.gitBlob),"closed retained GNU source pin");
 sharedPins.set(row.path,{path:row.path,metadataField:row.metadataField,bytes:row.bytes,sha256:row.sha256,gitBlob:row.gitBlob,bodyWitness:row.bodyWitness,authority:"RETAINED_JOURNAL_SOURCE_PIN_NOT_CURRENT_NATIVE56_BYTE_ADMISSION"});
}
const fields=["CgoFiles","CFiles","CXXFiles","MFiles","HFiles","FFiles","SFiles","SwigFiles","SwigCXXFiles","SysoFiles"];
const flags=["CgoCFLAGS","CgoCPPFLAGS","CgoCXXFLAGS","CgoFFLAGS","CgoLDFLAGS","CgoPkgConfig"];
const ids=["net","os/user","runtime/cgo"];
const allowedMissing=[
 "/mnt/development/toolchains/go1.27.4/go/src/os/user/cgo_lookup_cgo.go",
 "/mnt/development/toolchains/go1.27.4/go/src/os/user/getgrouplist_unix.go"
];
const contexts={};
for(const context of ["SDK","ANY"]){
 const model=built.models[context];
 need(sourceRows[context].size===(context==="SDK"?838:1742),"complete current per-context source audits");
 let projectCount=0;
 for(const file of model.sourceFiles){
  if(file.role==="sdk"||file.role==="any"){
   const row=sourceRows[context].get(file.path);
   need(row&&row.bytes===file.expectedSource.bytes&&row.sha256===file.expectedSource.sha256,"project source pin joins original audit "+file.path);
   file.historicalSourceWitness={auditGitBlob:sourceAuditPins[context].gitBlob,rowGroup:row.group,rowIndex:row.index,identityFieldCount:10,exactRawIdentityRetainedByReference:true,currentByteOrQualifiedMetadataRevalidationRequired:true};
   projectCount++;
  }
  if(sharedPins.has(file.path))file.retainedKnownSourcePin=sharedPins.get(file.path);
  if(osuserPins.has(file.path))file.retainedKnownSourcePin=osuserPins.get(file.path);
 }
 const packages=model.packages.filter(p=>p.files.CgoFiles.length);
 need(eq(packages.map(p=>p.id).sort(),ids),"exact observed Cgo identities "+context);
 for(const jp of g.exactMetadataPackages){
  const mp=packages.find(p=>p.id===jp.ImportPath);need(mp&&mp.dir===jp.Dir,"same GNU package path");
  for(const name of fields){
   const expected=(jp[name]||[]).map(n=>jp.Dir+"/"+n);
   need(eq(mp.files[name],expected),"shared exact source selection "+context+"/"+jp.ImportPath+"/"+name);
  }
  for(const name of flags)need(eq(mp.cgoFlags[name],jp[name]||[]),"shared exact flags "+context+"/"+jp.ImportPath+"/"+name);
 }
 need(eq(g.exactMetadataPackages.map(p=>p.ImportPath).sort(),["net","runtime/cgo"]),"closed original journal package scope");
 const allGNUFiles=[];
 const goAssemblerFiles=[];
 for(const p of packages)for(const name of fields)for(const path of p.files[name]){
  if(name==="SFiles"&&path.endsWith(".s")){goAssemblerFiles.push({package:p.id,path,field:name,scope:"Go assembler source; not part of the journal GNU 23-source subset"});continue;}
  allGNUFiles.push({package:p.id,path,field:name,retainedSourcePin:sharedPins.get(path)||osuserPins.get(path)||null});
 }
 const missing=allGNUFiles.filter(x=>!x.retainedSourcePin);
 const additional=allGNUFiles.filter(x=>osuserPins.has(x.path));
  need(missing.length===0&&eq(additional.map(x=>x.path).sort(),allowedMissing)&&additional.every(x=>x.package==="os/user"&&x.field==="CgoFiles"),"exact two os/user additional source pins, current byte admission still pending");
 need(allGNUFiles.length===25&&allGNUFiles.filter(x=>sharedPins.has(x.path)).length===23&&additional.length===2,"exact shared plus delta GNU source counts");
 const osUser=packages.find(p=>p.id==="os/user");
 need(eq(osUser.cgoFlags.CgoCFLAGS,["-fno-stack-protector"])&&flags.filter(x=>x!=="CgoCFLAGS").every(x=>osUser.cgoFlags[x].length===0),"exact os/user flags");
 contexts[context]={
  cgoPackageIds:ids,
  packages:packages.map(p=>({id:p.id,dir:p.dir,metadataAuthority:p.metadata,cgoFlags:p.cgoFlags,ordinaryGoFiles:p.files.GoFiles,gnuSourceInputs:allGNUFiles.filter(x=>x.package===p.id),goAssemblerInputs:goAssemblerFiles.filter(x=>x.package===p.id)})),
  sharedJournalSourceCount:23,sharedJournalLogicalBytes:44029,sharedSourceFieldsAndFlagsExact:true,
  missingOriginalSourcePinCount:missing.length,additionalOsUserSourceCount:additional.length,additionalOsUserSources:additional,currentByteRevalidationRequired:true,
  perCommand:model.commands.map(c=>({target:c.target,cgoPackageIds:ids.filter(id=>c.exactAdmittedPackageIdentities.includes(id))})),
  reuseRule:"After the current shared GNU observation succeeds and its original job, whole artifacts and current input identities are qualified by the explicit current portable consumer, reuse its shared tool/input closure. Do not replay already-retained shared observations. The two os/user source/current-byte/preamble/header/generated-input obligations remain a separate delta; no metadata replay is needed.",
  currentGNUAcceptance:false,sharedToolClosureActualSuccessBound:false,osUserHeaderOrGeneratedInputClosure:false
 };
 model.schema="pinkha-native56-current1742-separated-compiler-input-model-v3";
 model.wholeInputPins={...model.wholeInputPins,...EXTRA_PINS};
 model.derivation={baseConstructor:BUILDER_PIN,SDKCompatibilitySource:SDK_COMPATIBILITY_PIN,metadataQualification:null,originalRootQualification:built.metadataAuthority.originalRootQualifications[context],sourceAudit:sourceAuditPins[context],projectDirectFilesJoinedToHistoricalSourceAudit:projectCount,identityPrecision:"The original ten-field identity is referenced as raw artifact data; nanoseconds are never reserialized as approximate numbers. Source full11 and current consumed bytes remain separately unadmitted."};
 model.acceptance.sourceInputBeforeWholeWitnessRequired=false;
 model.acceptance.historicalWholeSourceAuditBound=true;
 model.acceptance.metadataOnlyRootQualificationBound=true;
 model.pending=model.pending.filter(x=>x!=="Whole source-inputs-before and Root aggregate qualification");
 model.pending.push("Current os/user source-byte revalidation and exact preamble/header/generated-input delta beyond the shared journal GNU subset; original two source bodies are retained by pin");
 model.cgoBoundary=contexts[context];
}
for(const id of ids){
 const a=built.models.SDK.packages.find(p=>p.id===id),b=built.models.ANY.packages.find(p=>p.id===id);
 need(a.metadata.canonicalDescriptionSHA256===b.metadata.canonicalDescriptionSHA256,"complete Cgo package description shared across contexts");
}
built.metadataAuthority.construction={baseConstructor:BUILDER_PIN,SDKCompatibilitySource:SDK_COMPATIBILITY_PIN};
built.metadataAuthority.sourceAuditIdentityFields=10;
built.metadataAuthority.originalOsUserSourceQualification=EXTRA_PINS.osuserQualification;
const authorityRaw=JSON.stringify(built.metadataAuthority,null,2)+"\n";
const authorityPin={gitBlob:H.gitBlobSHA(authorityRaw),bytes:H.utf8(authorityRaw).length,sha256:H.sha256(authorityRaw)};
for(const context of ["SDK","ANY"])built.models[context].derivation.metadataQualification=authorityPin;
built.metadataAuthorityArtifact={raw:authorityRaw,pin:authorityPin};
built.summary.schema="pinkha-native56-current1742-separated-model-derivation-v3";
built.summary.metadataQualification={composition:authorityPin,originalRootQualifications:built.metadataAuthority.originalRootQualifications,sourceAudits:sourceAuditPins,metadataOnly:true,originalJobs:built.metadataAuthority.originalJobs,freshRecords:1528,retainedCRDTVariants:2,sourceAuditOriginalFields:10,sourceAuditsRewritten:false};
built.summary.cgoBoundary={journalPacket:EXTRA_PINS.journalGNUPacket,sharedPackages:["net","runtime/cgo"],additionalPackages:["os/user"],allThreeWholeDescriptionsEqualBetweenSDKAndANY:true,sharedSourceCount:23,sharedSourceBytes:44029,extraCgoSourcePaths:allowedMissing,knownExtraBytePins:[...osuserPins.values()],contexts:Object.fromEntries(["SDK","ANY"].map(c=>[c,{perCommand:contexts[c].perCommand,allGNUInputs:25,missingOriginalBytePins:0,plainGoAssemblerInputs:contexts[c].packages.flatMap(x=>x.goAssemblerInputs).map(x=>x.path)}])),reusePolicy:contexts.SDK.reuseRule,compilerOrGNUAdmission:false};

return built;
})
