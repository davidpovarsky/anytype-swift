function(g,m,old,map){
 const canon=v=>Array.isArray(v)?v.map(canon):(v&&typeof v==="object"?Object.fromEntries(Object.keys(v).sort().map(k=>[k,canon(v[k])])):v);
 const eq=(a,b)=>JSON.stringify(canon(a))===JSON.stringify(canon(b));function need(v,s){if(!v)throw Error(s);}
 const sdk=g.translation.sdkRoot,view=g.translation.moduleView.view,physical=g.translation.moduleView.physicalSource,oldSDK="/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate";
 const translate=s=>typeof s==="string"?(s===view?physical:s.startsWith(view+"/")?physical+s.slice(view.length):s):s;
 const rewrite=v=>Array.isArray(v)?v.map(rewrite):(v&&typeof v==="object"?Object.fromEntries(Object.entries(v).map(([k,x])=>[k,rewrite(x)])):(typeof v==="string"?v.replaceAll(oldSDK,sdk).replaceAll("sdk827","sdk838"):v));
 need(eq(m.packages.map(x=>x.id),g.ids),"package ordered IDs");
 const recs=new Map(g.records.map(x=>[x.id,x]));
 const fields={goFiles:"GoFiles",cgoFiles:"CgoFiles",cFiles:"CFiles",cxxFiles:"CXXFiles",mFiles:"MFiles",sFiles:"SFiles",hFiles:"HFiles",fFiles:"FFiles",sysoFiles:"SysoFiles",embedFiles:"EmbedFiles"};
 let direct=new Map(),cgoPackages=[],generated=0;
 const joined=(d,n)=>translate(n.startsWith("/")?n:d.Dir+"/"+n);
 for(const p of m.packages){
  const r=recs.get(p.id),d=r.description;
  need(p.metadataSHA256===r.metadataSHA256&&p.dir===translate(d.Dir??null)&&p.standard===Boolean(d.Standard)&&p.forTest===(d.ForTest??null),"package metadata fields "+p.id);
  need(eq(p.imports,(d.Imports??[]).map(x=>d.ImportMap?.[x]??x)),"import edges "+p.id);
  need(eq(p.importMap,d.ImportMap??{}),"importMap "+p.id);
  for(const [field,key]of Object.entries(fields)){
   const expected=p.generatedTestMain?[]:(d[key]??[]).map(n=>joined(d,n));
   need(eq(p[field],expected),"actual metadata source field "+p.id+"/"+field);
   for(const path of expected){if(!direct.has(path))direct.set(path,{packages:new Set(),fields:new Set()});direct.get(path).packages.add(p.id);direct.get(path).fields.add(key);}
  }
  need(eq(p.cgoFlags,{CFLAGS:d.CgoCFLAGS??[],CPPFLAGS:d.CgoCPPFLAGS??[],LDFLAGS:d.CgoLDFLAGS??[]}),"cgo flags "+p.id);
  const ignored=[...(d.IgnoredGoFiles??[]),...(d.IgnoredOtherFiles??[])].map(n=>joined(d,n)).sort();
  need(eq(p.ignoredFiles,ignored),"ignored metadata files "+p.id);
  if(p.generatedTestMain){generated++;need(p.id===g.root&&p.goFiles.length===0,"only retained metadata-generated main");}
  if(p.cgoFiles.length)cgoPackages.push(p.id);
 }
 need(generated===1&&eq(cgoPackages,["net","runtime/cgo"]),"actual Cgo/main set");
 need(m.sourceFiles.length===2057&&direct.size===2057,"direct source cardinality");
 for(const r of m.sourceFiles){const d=direct.get(r.path);need(d&&eq([...d.packages].sort(),[...r.packages].sort())&&eq([...d.fields].sort(),[...r.metadataFields].sort()),"exact source backreferences "+r.path);}
 const priorRows=rewrite(old.sourceFiles),priorPaths=new Set(priorRows.map(x=>x.path)),currentRows=new Map(m.sourceFiles.map(x=>[x.path,x])),newRow=m.sourceFiles.filter(x=>!priorPaths.has(x.path));
 need(newRow.length===1&&newRow[0].relativePath==="internal/migrationintent/rendition.go","only new rendition");
 for(const row of priorRows)need(eq(row,currentRows.get(row.path)),"prior source preserved");
 need(eq(rewrite(old.modules),m.modules)&&m.modules.length===36,"module identities preserved");
 need(Object.keys(map.files).length===838&&Object.keys(map.modes).length===838,"whole qualified map");
 let retained=0,supplied=0;
 for(const a of g.activeSDKSourceProvenance){
  need(eq(map.files[a.relativePath],{bytes:a.bytes,sha256:a.sha256})&&map.modes[a.relativePath]===a.mode&&a.path===sdk+"/"+a.relativePath,"active SDK map "+a.relativePath);
  if(a.original){retained++;need(a.original.bytes===a.bytes&&a.original.sha256===a.sha256&&a.original.sourceMode===a.mode,"original active byte/mode");}else{supplied++;need(a.relativePath==="internal/migrationintent/rendition.go"&&a.bytes===15621&&a.gitBlob==="8d51ba18050cad598eb7d2a280f323248f36d8ad","supplied addition");}
 }
 need(retained===50&&supplied===1,"active provenance counts");
 for(const t of g.unchangedSixTestBodyPins){
  need(eq(map.files[t.path],{bytes:t.originalPin.bytes,sha256:t.originalPin.sha256})&&map.modes[t.path]===t.currentPrivateMode,"test body current map");
  need(eq(m.testDeclarationSources.find(x=>x.path===t.path).pin,t.originalPin),"original test pin retained");
 }
 return {sourceFieldsFromOriginal:363,directSources:2057,sourceRoles:m.sourceFiles.reduce((a,r)=>(a[r.role]=(a[r.role]??0)+1,a),{}),oldSourceRows:2056,newSourceRows:1,retainedSDKByteModes:50,newSuppliedSDK:1,unchangedTestBodies:6,modules:36,generatedMainSourceExcluded:true,cgoPackages,sourceCacheLifetimeAdmission:false};
}