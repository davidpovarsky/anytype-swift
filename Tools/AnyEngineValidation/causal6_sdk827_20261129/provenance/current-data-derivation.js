function deriveCurrent827(inputs, H) {
  const assert=(v,m)=>{if(!v)throw Error(m);};
  const stable=x=>{if(Array.isArray(x))return x.map(stable);if(x&&typeof x==="object")return Object.fromEntries(Object.keys(x).sort().map(k=>[k,stable(x[k])]));return x;};
  const canonical=v=>JSON.stringify(stable(v)).replace(/[\u007f-\uffff]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0"))+"\n";
  const eq=(a,b)=>canonical(a)===canonical(b);
  const M=new Map(inputs.descriptions),origins=new Map(inputs.origins);
  const SDK="/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate", MOD="/root/go/pkg/mod", GO="/mnt/development/toolchains/go1.27.4/go", MAIN="github.com/anyproto/any-sync-sdk";
  const mainRoots=["/var/lib/pinkha-w1-structural-integrations22-20261128-metadata1/candidate","/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/candidate",SDK];
  const views=["/var/lib/pinkha-w1-structural-integrations22-20261128-metadata1/module-cache-view","/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/module-cache-view","/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/module-cache-view"];
  const within=(p,r)=>p===r||p.startsWith(r+"/");
  const clean=p=>{assert(typeof p==="string"&&p.startsWith("/")&&!p.includes("\0")&&!p.includes("\\")&&!p.endsWith("/"),"invalid absolute path");assert(p.split("/").slice(1).every(x=>x&&x!=="."&&x!==".."),"noncanonical path");return p;};
  const translations=new Map();
  function translatePath(p,r) {
    clean(p);
    if(r.Standard){assert(within(p,GO),"GOROOT path");return p;}
    assert(r.Module&&!r.Module.Replace,"module without replacement");
    const mod=r.Module;
    if(mod.Main){assert(mod.Path===MAIN&&mainRoots.includes(mod.Dir)&&within(r.Dir,mod.Dir)&&within(p,mod.Dir),"known SDK root");translations.set(mod.Dir,SDK);return SDK+p.slice(mod.Dir.length);}
    const v=views.find(x=>within(mod.Dir,x));assert(v&&within(p,v)&&within(r.Dir,mod.Dir),"known readonly module view");assert(mod.Dir===v+"/"+mod.Path+"@"+mod.Version,"exact module version directory");translations.set(v,MOD);return MOD+p.slice(v.length);
  }
  const root=MAIN+"/internal/structural.test";
  function reach(seeds, allowC) {
    const todo=[...seeds],seen=new Set();
    while(todo.length){const id=todo.pop();if(seen.has(id))continue;const r=M.get(id);assert(r&&r.ImportPath===id&&!r.Error&&!r.Incomplete&&!(r.DepsErrors||[]).length,"missing/error package "+id);seen.add(id);
      for(const edge of new Set([...(r.Imports||[]),...(r.Deps||[])])){if(edge==="C"){assert(allowC,"unexpected C");continue;}const mapped=(r.ImportMap||{})[edge]||edge;assert(M.has(mapped),"unresolved import "+mapped);todo.push(mapped);}
    }
    return [...seen].sort();
  }
  const ids=reach([root],false),combined=reach(inputs.freshIds,true);
  assert(ids.length===191&&combined.length===367,"actual closure sizes");
  assert(eq(ids,inputs.oldModel.packages.map(r=>r.id).sort()),"same causal identities");
  const files=new Map(), modules=new Map(), packageRows=[], packageProofRows=[], ignored=new Set();
  const forbidden=["CgoFiles","CFiles","CXXFiles","MFiles","FFiles","SwigFiles","SwigCXXFiles","SysoFiles"];
  const ignoredOld=new Map(inputs.oldModel.packages.map(r=>[r.id,r]));
  for(const id of ids) {
    const r=M.get(id),gen=id===root;
    assert(forbidden.every(k=>!(r[k]||[]).length),"new external tool input "+id);
    assert(!(r.EmbedFiles||[]).length&&!(r.XTestEmbedFiles||[]).length&&!(r.TestEmbedFiles||[]).length,"unexpected embed inputs");
    assert(!r.Module?.Replace,"unexpected replacement");
    const dir=translatePath(r.Dir,r),role=r.Standard?"goroot":r.Module.Main?"sdk":"module";
    const physicalFile=name=>{assert(typeof name==="string"&&!name.startsWith("/")&&!name.includes("\\")&&!name.includes("\0")&&name.split("/").every(c=>c&&c!=="."&&c!==".."),"relative file name");return translatePath(r.Dir+"/"+name,r);};
    const hash=H.sha256(canonical(r)),origin=origins.get(id);
    assert(["retained594","actual787","actual827"].includes(origin),"origin");
    const row={id,baseImportPath:id.split(" [")[0],metadataSHA256:hash,metadataOrigin:origin==="actual827"?"fresh827":origin==="actual787"?"fresh14":"retained594",dir,standard:!!r.Standard,generatedTestMain:gen,goFiles:[],sFiles:[],hFiles:[],ignoredFiles:[],module:r.Module?{path:r.Module.Path,version:r.Module.Version||null,main:!!r.Module.Main}:null,cgoFiles:[],externalToolFiles:[]};
    if(gen){assert(r.Name==="main"&&(r.GoFiles||[]).length===1&&r.GoFiles[0].startsWith("/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/cache/")&&!r.TestGoFiles&&!r.XTestGoFiles,"actual synthetic main");}
    for(const [field,key] of [["GoFiles","goFiles"],["SFiles","sFiles"],["HFiles","hFiles"]]){
      if(gen&&field==="GoFiles")continue;
      row[key]=(r[field]||[]).map(physicalFile);
      for(const path of row[key]){
        const relativePath=path.slice(({sdk:SDK,module:MOD,goroot:GO}[role]).length+1);assert(relativePath,"nonempty file relative path");
        if(!files.has(path)){const f={role,path,relativePath,metadataFields:[],packages:[],byteAdmission:"PENDING_ROOT_OWNED_READONLY_CAPTURE"};if(role==="sdk"){const pin=inputs.map.files[relativePath];assert(pin&&Number.isSafeInteger(pin.bytes)&&pin.bytes>0&&/^[a-f0-9]{64}$/.test(pin.sha256),"current SDK row "+relativePath);f.expectedBytes=pin.bytes;f.expectedSHA256=pin.sha256;f.expectedMode=384;}files.set(path,f);}
        const f=files.get(path);assert(f.role===role&&f.relativePath===relativePath,"file identity grouping");if(!f.metadataFields.includes(field))f.metadataFields.push(field);if(!f.packages.includes(id))f.packages.push(id);
      }
    }
    row.ignoredFiles=[...new Set([...(r.IgnoredGoFiles||[]),...(r.IgnoredOtherFiles||[])].map(physicalFile))].sort();for(const p of row.ignoredFiles)ignored.add(p);
    const oldRow=ignoredOld.get(id);assert(eq(row.ignoredFiles,oldRow.ignoredFiles),"ignored analyzer inputs changed "+id);
    if(r.Module){const mod=r.Module;const one={path:mod.Path,version:mod.Version||null,main:!!mod.Main,sum:mod.Sum||null,goModSum:mod.GoModSum||null,goModPath:translatePath(mod.GoMod,r)};const k=one.path+"@"+one.version;if(modules.has(k))assert(eq(modules.get(k),one),"conflicting module "+k);else modules.set(k,one);}
    packageRows.push(row);packageProofRows.push({importPath:id,origin:row.metadataOrigin,canonicalDescriptionSHA256:hash,name:r.Name,forTest:r.ForTest||null});
  }
  const allFiles=[...files.values()];
  // Match the existing bytewise path order, never locale-dependent evidence ordering.
  allFiles.sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0);
  for(const f of allFiles){f.metadataFields.sort();f.packages.sort();}
  const allModules=[...modules.values()].sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0);
  const counts={};const fieldCounts={};for(const f of allFiles){counts[f.role]=(counts[f.role]||0)+1;for(const x of f.metadataFields)fieldCounts[x]=(fieldCounts[x]||0)+1;}
  assert(eq(counts,{goroot:948,module:339,sdk:43})&&allFiles.length===1330&&allModules.length===13,"derived files/modules");
  assert(eq(fieldCounts,{GoFiles:1264,SFiles:60,HFiles:6}),"source field counts");
  const oldFiles=new Map(inputs.oldClosure.files.map(r=>[r.role+"/"+r.relativePath,r]));
  const added=[],unchanged=[];
  for(const f of allFiles){const old=oldFiles.get(f.role+"/"+f.relativePath);if(!old){assert(f.role==="sdk","external new path");added.push(f);}else {const translated=JSON.parse(JSON.stringify(old));if(f.role==="sdk"){translated.path=SDK+"/"+f.relativePath;translated.expectedMode=384;}assert(eq(f,translated),"changed old byte/path/membership declaration "+f.path);unchanged.push(f.role+"/"+f.relativePath);}}
  assert(added.length===7&&unchanged.length===1323,"seven additions");
  const plain=M.get(MAIN+"/internal/structural"),testVariant=M.get(MAIN+"/internal/structural ["+root+"]");
  assert(eq(plain.TestGoFiles,["native_window_test.go","reduce_test.go"])&&!(plain.XTestGoFiles||[]).length,"current test inventory");
  const declarations=[];for(const body of inputs.fixtures){
    const pin=inputs.map.files[body.path];assert(pin&&pin.bytes===H.utf8(body.source).length&&pin.sha256===H.sha256(body.source),"whole fixture map join");
    assert(!/^\s*func\s+(init|TestMain|Example\w*|Benchmark\w*|Fuzz\w*)\s*\(/m.test(body.source),"unexpected generated main callback");
    const found=[...body.source.matchAll(/^func\s+(Test[A-Za-z0-9_]+)\s*\(\s*[A-Za-z_][A-Za-z0-9_]*\s+\*testing\.T\s*\)\s*\{/gm)].map(x=>x[1]);
    assert(found.length&&new Set(found).size===found.length,"test names");
    declarations.push(...found);
  }
  assert(declarations.length===21&&new Set(declarations).size===21,"current 21 test declarations");
  const selected=inputs.oldClosure.selected.parents,oldCompileOnly=inputs.oldClosure.tests.oldReducerParentsExcluded;
  assert(selected.every(x=>declarations.includes(x))&&eq(declarations.filter(x=>!selected.includes(x)).sort(),[...oldCompileOnly].sort()),"exact six selection plus15 compile only");
  assert(ignored.size===1580,"ignored analyzer name count");
  const changedHashes=packageRows.filter(r=>r.metadataSHA256!==ignoredOld.get(r.id).metadataSHA256).map(r=>({id:r.id,before:ignoredOld.get(r.id).metadataSHA256,after:r.metadataSHA256}));
  assert(changedHashes.length===3&&packageRows.filter(r=>r.metadataOrigin==="fresh827").length===3,"three current descriptions");
  return {root,ids,combined,packageRows,packageProofRows,files:allFiles,modules:allModules,counts,fieldCounts,added,unchangedCount:unchanged.length,sdkBytes:allFiles.filter(r=>r.role==="sdk").reduce((n,r)=>n+r.expectedBytes,0),declarations,compileOnly:declarations.filter(x=>!selected.includes(x)),ignoredCount:ignored.size,translations:[...translations.entries()].map(([from,to])=>({from,to})),changedHashes,externalCgoForCombined:combined.filter(id=>{const r=M.get(id);return (r.CgoFiles||[]).length||(r.Imports||[]).includes("C");}).map(id=>({id,origin:origins.get(id),canonicalDescriptionSHA256:H.sha256(canonical(M.get(id))),description:M.get(id)}))};
}
