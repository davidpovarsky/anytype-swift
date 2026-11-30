(function finalizeNative56Models(inputs,H,builderSource) {
const BUILDER_PIN={"gitBlob":"9b5fc54ce38197860870b371528af275d13417da","bytes":22847,"sha256":"e6f4b8b13bce8ed56b9c3b896c5648d2ae2b421ba5d6423ab5760ba5b4c15fa0"};
const EXTRA_PINS={"rootQualification":{"gitBlob":"d2dd2848d5fdbb835bac7bfca182eb35f7fdcd7d","bytes":340750,"sha256":"f33cb4a65f69a7c69dde615df5c11c75c092cd3c25d146c29df4b62a2c5da81b"},"sourceAudit":{"gitBlob":"c1e871276b28fa9e915e9eedba1a5bb27e85e190","bytes":1596592,"sha256":"d2140d21dfd4621d688264912888dd7c955f6422868c22b0adde272c21c75b22"},"journalGNUPacket":{"gitBlob":"3ae427536cdb2de7d72bde27047cfb2973c958e3","bytes":152926,"sha256":"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1"}};

function need(v,m){if(!v)throw new Error("native56 final model: "+m);}
function joined(raw,p,label){need(typeof raw==="string"&&H.utf8(raw).length===p.bytes&&H.sha256(raw)===p.sha256&&H.gitBlobSHA(raw)===p.gitBlob,"whole input "+label);return raw;}
function samePin(a,b){return a&&b&&a.gitBlob===b.gitBlob&&a.bytes===b.bytes&&a.sha256===b.sha256;}
function eq(a,b){return JSON.stringify(a)===JSON.stringify(b);}
joined(builderSource,BUILDER_PIN,"exact pure base constructor");
for(const [name,p] of Object.entries(EXTRA_PINS))joined(inputs[name],p,name);
const baseInputs=Object.fromEntries(Object.entries(inputs).filter(([name])=>!Object.prototype.hasOwnProperty.call(EXTRA_PINS,name)));
const built=eval(builderSource)(baseInputs,H);
const q=JSON.parse(inputs.rootQualification),s=JSON.parse(inputs.sourceAudit),g=JSON.parse(inputs.journalGNUPacket),primary=JSON.parse(inputs.primary);
need(q.status==="PASS_GO_DEPENDENCY_METADATA_ONLY"&&q.job.id==="job_b28f61b6bc97"&&q.job.exitCode===0&&q.job.truncated===false,"original metadata qualification");
need(q.metadata.freshPackageRecords===943&&q.checks.length===30&&q.qualificationBoundary.testMethodsExecuted===0&&q.qualificationBoundary.compilerOrGNUClosureAccepted===false&&q.qualificationBoundary.externalDependencyPayloadAccepted===false,"qualification scope unchanged");
const sourcePin=q.artifactManifest.filter(x=>x.path==="source-inputs-before.json");
need(sourcePin.length===1&&samePin(sourcePin[0],EXTRA_PINS.sourceAudit),"whole source-audit custody bound");
need(primary.sourceInputBefore.bytes===EXTRA_PINS.sourceAudit.bytes&&primary.sourceInputBefore.sha256===EXTRA_PINS.sourceAudit.sha256,"original primary source-audit pin");
need(s.identityFieldCount===10&&s.SDKSourceCopied===false&&s.compilationOrTestAcceptance===false&&s.allOtherTestsUnselected===true,"original source receipt remains ten-field metadata-only");
need(s.reusedSDK827.length===827&&s.stagedOuterANY.length===897&&s.originals.length===1718,"complete original source receipt membership");
const sourceRows=new Map();
for(const [group,rows] of [["reusedSDK827",s.reusedSDK827],["stagedOuterANY",s.stagedOuterANY]]){
 for(let index=0;index<rows.length;index++){
  const row=rows[index];
  need(typeof row.path==="string"&&!sourceRows.has(row.path)&&Number.isSafeInteger(row.bytes)&&row.bytes>=0&&/^[0-9a-f]{64}$/.test(row.sha256),"unique source receipt row");
  need(Array.isArray(row.identity)&&row.identity.length===10&&row.identity[2]===33152&&row.identity[6]===row.bytes,"private staged mode and size");
  sourceRows.set(row.path,{group,index,bytes:row.bytes,sha256:row.sha256});
 }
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
 need(samePin(s.currentSDK827Map,model.sourceMaps.SDK)&&samePin(s.finalCombined1724Map,model.sourceMaps.combined),"source maps exactly bound "+context);
 let projectCount=0;
 for(const file of model.sourceFiles){
  if(file.role==="sdk"||file.role==="any"){
   const row=sourceRows.get(file.path);
   need(row&&row.bytes===file.expectedSource.bytes&&row.sha256===file.expectedSource.sha256,"project source pin joins original audit "+file.path);
   file.historicalSourceWitness={auditGitBlob:EXTRA_PINS.sourceAudit.gitBlob,rowGroup:row.group,rowIndex:row.index,identityFieldCount:10,exactRawIdentityRetainedByReference:true,currentByteOrQualifiedMetadataRevalidationRequired:true};
   projectCount++;
  }
  if(sharedPins.has(file.path))file.retainedKnownSourcePin=sharedPins.get(file.path);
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
  allGNUFiles.push({package:p.id,path,field:name,retainedSourcePin:sharedPins.get(path)||null});
 }
 const missing=allGNUFiles.filter(x=>!x.retainedSourcePin);
 need(eq(missing.map(x=>x.path).sort(),allowedMissing)&&missing.every(x=>x.package==="os/user"&&x.field==="CgoFiles"),"only two precise os/user GNU-source additions");
 need(allGNUFiles.length===25&&allGNUFiles.filter(x=>x.retainedSourcePin).length===23,"exact shared plus delta GNU source counts");
 const osUser=packages.find(p=>p.id==="os/user");
 need(eq(osUser.cgoFlags.CgoCFLAGS,["-fno-stack-protector"])&&flags.filter(x=>x!=="CgoCFLAGS").every(x=>osUser.cgoFlags[x].length===0),"exact os/user flags");
 contexts[context]={
  cgoPackageIds:ids,
  packages:packages.map(p=>({id:p.id,dir:p.dir,metadataAuthority:p.metadata,cgoFlags:p.cgoFlags,ordinaryGoFiles:p.files.GoFiles,gnuSourceInputs:allGNUFiles.filter(x=>x.package===p.id),goAssemblerInputs:goAssemblerFiles.filter(x=>x.package===p.id)})),
  sharedJournalSourceCount:23,sharedJournalLogicalBytes:44029,sharedSourceFieldsAndFlagsExact:true,
  missingSourceCount:missing.length,missingCurrentBytePins:missing,
  perCommand:model.commands.map(c=>({target:c.target,cgoPackageIds:ids.filter(id=>c.exactAdmittedPackageIdentities.includes(id))})),
  reuseRule:"After the exact shared GNU observation succeeds and its original job, whole artifact and current input identities are qualified, reuse its shared tool/input closure. Do not repeat the unchanged shared 48-action sequence. The two os/user source/preamble/header/generated-input obligations remain a separate delta; no metadata replay is needed.",
  currentGNUAcceptance:false,sharedToolClosureActualSuccessBound:false,osUserHeaderOrGeneratedInputClosure:false
 };
 model.schema="pinkha-native56-separated-compiler-input-model-v2";
 model.wholeInputPins={...model.wholeInputPins,...EXTRA_PINS};
 model.derivation={baseConstructor:BUILDER_PIN,metadataQualification:EXTRA_PINS.rootQualification,sourceAudit:EXTRA_PINS.sourceAudit,projectDirectFilesJoinedToHistoricalSourceAudit:projectCount,identityPrecision:"Original ten-field full identity is referenced as raw artifact data; nanosecond fields are not read into or reserialized in this model."};
 model.acceptance.sourceInputBeforeWholeWitnessRequired=false;
 model.acceptance.historicalWholeSourceAuditBound=true;
 model.acceptance.metadataOnlyRootQualificationBound=true;
 model.pending=model.pending.filter(x=>x!=="Whole source-inputs-before and Root aggregate qualification");
 model.pending.push("Two os/user Cgo source bytes and exact preamble/header/generated-input delta beyond the shared journal GNU subset");
 model.cgoBoundary=contexts[context];
}
for(const id of ids){
 const a=built.models.SDK.packages.find(p=>p.id===id),b=built.models.ANY.packages.find(p=>p.id===id);
 need(a.metadata.canonicalDescriptionSHA256===b.metadata.canonicalDescriptionSHA256,"complete Cgo package description shared across contexts");
}
built.summary.schema="pinkha-native56-separated-model-derivation-v2";
built.summary.metadataQualification={pin:EXTRA_PINS.rootQualification,sourceAudit:EXTRA_PINS.sourceAudit,metadataOnly:true,originalJob:"job_b28f61b6bc97",freshRecords:943,sourceAuditOriginalFields:10,sourceAuditRewritten:false};
built.summary.cgoBoundary={journalPacket:EXTRA_PINS.journalGNUPacket,sharedPackages:["net","runtime/cgo"],additionalPackages:["os/user"],allThreeWholeDescriptionsEqualBetweenSDKAndANY:true,sharedSourceCount:23,sharedSourceBytes:44029,extraCgoSourcePaths:allowedMissing,knownExtraBytePins:null,contexts:Object.fromEntries(["SDK","ANY"].map(c=>[c,{perCommand:contexts[c].perCommand,allGNUInputs:25,missingBytePins:2,plainGoAssemblerInputs:contexts[c].packages.flatMap(x=>x.goAssemblerInputs).map(x=>x.path)}])),reusePolicy:contexts.SDK.reuseRule,compilerOrGNUAdmission:false};
return built;
})
