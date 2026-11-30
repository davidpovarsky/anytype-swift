function receivedFactorySyntaxGate(rows, H) {
  "use strict";
  if (!Array.isArray(rows) || rows.length !== 2) throw new Error("exact two new JavaScript factory bodies");
  const names = ["native56_bundle_assembler", "native56_metadata_composer"];
  const results = [];
  let total = 0;
  const began = Date.now();
  for (let i = 0; i < rows.length; i++) {
    const row = rows[i];
    if (!row || Object.keys(row).sort().join(",") !== "case,raw,source" || row.case !== names[i] || typeof row.raw !== "string") throw new Error("closed fixed received source row");
    const bytes = H.utf8(row.raw);
    total += bytes.length;
    if (!row.source || Object.keys(row.source).sort().join(",") !== "bytes,gitBlob,sha256" || bytes.length < 1 || bytes.length > 65536 || total > 131072 || row.source.bytes !== bytes.length || row.source.sha256 !== H.sha256(bytes) || row.source.gitBlob !== H.gitBlobSHA(row.raw)) throw new Error("whole bounded original source pin");
    const wrapper = '"use strict";\nreturn (\n' + row.raw + '\n);\n';
    const compiled = new Function(wrapper);
    if (typeof compiled !== "function" || Date.now() - began > 5000) throw new Error("bounded syntax construction");
    results.push({case:row.case, source:{...row.source}, wrapper:{gitBlob:H.gitBlobSHA(wrapper),bytes:H.utf8(wrapper).length,sha256:H.sha256(H.utf8(wrapper))}, syntaxAccepted:true, targetFactoryInvoked:false});
  }
  return {schema:"pinkha-w1-received-javascript-factory-syntax-v1",status:"PASS_RECEIVED_FACTORY_SYNTAX_ONLY",runtime:"functions.exec V8 isolate",method:"Function constructor parses the complete exact factory expression inside an uncalled wrapper; neither wrapper nor factory is invoked.",results,sourceBytes:total,elapsedMilliseconds:Date.now()-began,targetFactoryInvocations:0,wrapperInvocations:0,targetHostCalls:0,filesystemOperations:0,bundleAssemblies:0,bindingCompositions:0,nativeAcceptance:false};
}