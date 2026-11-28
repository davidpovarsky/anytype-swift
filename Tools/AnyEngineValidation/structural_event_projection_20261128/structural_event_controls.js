// Pure V8 tests for the abstract event-set reducer; no native/test executable runs.
(function (M) {
"use strict";
const passed=[];let assertions=0,deliveryOrders=0;
function ok(value,message){assertions++;if(!value)throw new Error(message);}
function eq(a,b,message){ok(M.equal(a,b),message);}
function test(name,body){try{body();passed.push(name);}catch(error){error.message=name+": "+error.message;throw error;}}
function seed(){return [
 M.row("A",{text:"ab",other:"old",opaque:{future:["preserve",1]}},"010"),
 M.row("B",{text:"cd",other:"B-other",opaque:{future:["B",2]}},"010"),
 M.row("C",{text:"ef",other:"C-other",opaque:{future:["C",3]}},"010"),
 M.row("D",{text:"gh",other:"D-other",opaque:{future:["D",4]}},"010")
];}
function st(events,base){return M.fold(base||seed(),events||[]).state;}
function ordinary(id,target,fields,parents,version,requires){return {id,kind:"ordinary",version:version||"030",parents:parents||["ROOT"],requires:requires||[],target,fields};}
function deletion(id,target,parents,version){return {id,kind:"delete",version:version||"030",parents:parents||["ROOT"],requires:[],target};}
function merge(id,left,right,state,parents,version){
 const l=M.viewRow(state,left),r=M.viewRow(state,right);
 return {id,kind:"structural",version:version||"020",parents:parents||["ROOT"],requires:[],
 before:M.before(state,[left,right]),nativeIDs:[left,right],effects:[
  {id:left,action:"update",fields:{text:l.fields.text+r.fields.text}},
  {id:right,action:"retire"}
 ]};
}
function split(id,target,state,parents,version){
 const row=M.viewRow(state,target),created=id+":0";
 return {id,kind:"structural",version:version||"020",parents:parents||["ROOT"],requires:[],
 before:M.before(state,[target,created]),nativeIDs:[target,created],effects:[
  {id:target,action:"update",fields:{text:row.fields.text.slice(0,1)}},
  {id:created,action:"create",fields:{text:row.fields.text.slice(1),opaque:{synthetic:"new-row"}}}
 ]};
}
function inverse(id,original,state,parents,version){
 const receipt=state.receipts.get(original);
 return {id,kind:"structural",version,parents,requires:[original],inverseOf:original,
 before:M.before(state,receipt.inverseBasis.effects.map(x=>x.id)),
 nativeIDs:receipt.nativeIDs.slice(),effects:M.clone(receipt.inverseBasis.effects)};
}
function permutations(xs){if(xs.length===0)return [[]];const out=[];for(let i=0;i<xs.length;i++)for(const tail of permutations(xs.filter((_,j)=>i!==j)))out.push([xs[i],...tail]);return out;}
function allOrders(events,base){
 const expected=M.fold(base||seed(),events).value;
 for(const order of permutations(events)){
  deliveryOrders++;const incremental=new M.Incremental(base||seed()),prefix=[];
  for(const e of order){prefix.push(e);eq(incremental.add(e),M.fold(base||seed(),prefix).value,"every delivered-prefix projection equals reference");}
  eq(incremental.value(),expected,"all final delivery orders converge");
 }
 return expected;
}
test("late ordinary insertion rejects the entire previously visible merge",()=>{
 const m=merge("m_merge","A","B",st()),o=ordinary("a_edit","A",{text:"changed"});
 const p=new M.Incremental(seed());const first=p.add(m);
 ok(new Map(first.receipts).get(m.id).accepted,"local merge initially recorded");
 ok(first.rows.find(x=>x.id==="B").active===false,"consumed row initially retired");
 const next=p.add(o),receipts=new Map(next.receipts);
 ok(!receipts.get(m.id).accepted,"late earlier event rejects whole merge");
 eq(next.rows.find(x=>x.id==="A").fields.text,"changed","ordinary text retained");
 ok(next.rows.find(x=>x.id==="B").active,"no partial retirement remains");
 eq(next.readerStatus,"explicit_conflict","conflict explicit");
 allOrders([m,o]);
});
test("dependent edit to rejected split-created identity is explicitly rejected",()=>{
 const s=split("m_split","A",st()),q=ordinary("z_edit",s.id+":0",{text:"dependent"},[s.id],"040",[s.id]);
 const o=ordinary("a_edit","A",{text:"concurrent"}),out=allOrders([s,q,o]),rs=new Map(out.receipts);
 ok(!rs.get(s.id).accepted,"split rejected");
 eq(rs.get(q.id).reason,"rejected_prerequisite","dependent edit not misapplied");
 ok(!out.rows.some(x=>x.id===s.id+":0"),"rejected create has no materialized orphan");
});
test("overlapping concurrent structural groups have one deterministic winner",()=>{
 const a=merge("m_Afirst","A","B",st()),b=merge("n_Bsecond","B","C",st());
 const out=allOrders([a,b]),rs=new Map(out.receipts);
 ok(rs.get(a.id).accepted&&!rs.get(b.id).accepted,"CID causal-ready tie picks same group");
 eq(out.rows.find(x=>x.id==="A").fields.text,"abcd","winner complete text");
 ok(!out.rows.find(x=>x.id==="B").active&&out.rows.find(x=>x.id==="C").active,"no loser retirement");
});
test("disjoint structural groups and independent ordinary edits commute",()=>{
 const a=split("m_splitA","A",st()),b=merge("n_mergeCD","C","D",st()),o=ordinary("a_Bother","B",{other:"new"});
 const out=allOrders([a,b,o]);
 ok(out.receipts.every(([,r])=>r.accepted),"all disjoint operations accepted");
 eq(out.rows.find(x=>x.id==="B").fields.other,"new","independent field preserved");
});
test("four mixed events converge through every intermediate delivery prefix",()=>{
 const s=split("m_splitA","A",st()),o=ordinary("a_Bedit","B",{text:"BB"}),c=ordinary("b_Cedit","C",{text:"CC"});
 const q=ordinary("z_child",s.id+":0",{text:"tail"},[s.id],"040",[s.id]);
 allOrders([s,o,c,q]);
});
test("permanent tombstone absorbs a later higher-version ordinary edit",()=>{
 const d=deletion("a_delete","A",["ROOT"],"020"),o=ordinary("z_update","A",{text:"never"},[d.id],"999");
 const out=allOrders([d,o]),r=out.rows.find(x=>x.id==="A");
 ok(r.dead&&!r.active,"ordinary delete remains permanent");eq(r.fields,{},"ordinary tombstone removes body");
 eq(new Map(out.receipts).get(o.id).reason,"permanent_tombstone","higher version cannot resurrect");
});
test("delete before structural application refuses the whole group",()=>{
 const d=deletion("a_delete","B"),m=merge("m_merge","A","B",st());
 const out=allOrders([d,m]);
 ok(out.rows.find(x=>x.id==="B").dead,"hard deletion retained");
 eq(out.rows.find(x=>x.id==="A").fields.text,"ab","survivor untouched by rejected merge");
 ok(!new Map(out.receipts).get(m.id).accepted,"whole group refused");
});
test("hard delete after merge prevents inverse restoration of the same ID",()=>{
 const m=merge("m_merge","A","B",st()),d=deletion("n_delete","B",[m.id],"030"),state=st([m,d]);
 const u=inverse("u_undo",m.id,state,[d.id],"040"),out=allOrders([m,d,u]);
 ok(out.rows.find(x=>x.id==="B").dead,"inverse cannot clear tombstone");
 ok(!new Map(out.receipts).get(u.id).accepted,"inverse refused");
 eq(out.rows.find(x=>x.id==="A").fields.text,"abcd","refused inverse has no partial text rollback");
});
test("merge inverse and redo preserve exact IDs and unrelated newer fields",()=>{
 const m=merge("m_merge","A","B",st()),x=ordinary("n_other","A",{other:"newer"},[m.id],"040");
 const s1=st([m,x]),u=inverse("u_undo",m.id,s1,[x.id],"050"),s2=st([m,x,u]);
 ok(s2.receipts.get(u.id).accepted,"undo allowed after unrelated newer field");
 eq(s2.rows.get("A").fields.text,"ab","exact original text restored");
 eq(s2.rows.get("A").fields.other,"newer","unrelated newer field remains");
 eq(s2.rows.get("A").versions.other,"040","unrelated newer version remains");
 ok(s2.rows.get("B").active&&s2.rows.get("B").birth==="GENESIS","same consumed identity restored");
 const r=inverse("z_redo",u.id,s2,[u.id],"060"),out=allOrders([m,x,u,r]),a=out.rows.find(x=>x.id==="A"),b=out.rows.find(x=>x.id==="B");
 eq(a.fields.text,"abcd","redo complete text");eq(a.fields.other,"newer","redo does not restore unrelated field");
 ok(!b.active&&b.birth==="GENESIS"&&b.retirement===r.id,"same ID retired by actual redo");
});
test("split inverse and redo reuse the original CID-derived identity",()=>{
 const s=split("m_split","A",st()),s1=st([s]),u=inverse("u_undo",s.id,s1,[s.id],"030"),s2=st([s,u]);
 const id=s.id+":0";ok(s2.rows.has(id)&&!s2.rows.get(id).active,"Undo retires original new ID");
 const r=inverse("z_redo",u.id,s2,[u.id],"040"),out=allOrders([s,u,r]),created=out.rows.find(x=>x.id===id);
 ok(created.active&&created.birth===s.id,"Redo restores original birth identity");
 ok(!out.rows.some(x=>x.id.startsWith(r.id+":")),"no replacement identity minted");
});
test("affected later text edit refuses inverse without partial membership restore",()=>{
 const m=merge("m_merge","A","B",st()),x=ordinary("n_text","A",{text:"later"},[m.id],"040",[m.id]);
 const current=st([m,x]),u=inverse("u_undo",m.id,current,[x.id],"050"),out=M.fold(seed(),[m,x,u]).value;
 eq(new Map(out.receipts).get(u.id).reason,"inverse affected field changed","same field version/value protected");
 eq(out.rows.find(x=>x.id==="A").fields.text,"later","newer text not overwritten");
 ok(!out.rows.find(x=>x.id==="B").active,"no partial inverse membership");
});
test("forged inverse effects or ID vectors refuse",()=>{
 const m=merge("m_merge","A","B",st()),s=st([m]),u=inverse("u_bad",m.id,s,[m.id],"030");
 u.effects[0].fields.text="forged";
 ok(!st([m,u]).receipts.get(u.id).accepted,"forged inverse value rejected");
 const v=inverse("v_bad",m.id,s,[m.id],"030");v.nativeIDs=["A","foreign"];
 ok(!st([m,v]).receipts.get(v.id).accepted,"foreign inverse identity rejected");
});
test("invalid last effect leaves every earlier effect unapplied",()=>{
 const m=merge("m_bad","A","B",st());m.effects[1].fields={_private:"forbidden"};
 const out=M.fold(seed(),[m]).value;
 eq(out.rows,seed().sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0),"all rows unchanged");
 eq(new Map(out.receipts).get(m.id).changedIDs,[],"zero accepted row effects");
});
test("native whole-group version gate cannot leave a partial effect",()=>{
 const m=merge("m_old","A","B",st());m.version="009";
 const out=M.fold(seed(),[m]).value;
 ok(!new Map(out.receipts).get(m.id).accepted,"entire old structural group rejects");
 eq(out.rows,seed().sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0),"all original rows retained");
});
test("unknown unrelated fields survive forward inverse and redo",()=>{
 const m=merge("m_merge","A","B",st()),one=st([m]),u=inverse("u_undo",m.id,one,[m.id],"030"),two=st([m,u]),r=inverse("z_redo",u.id,two,[u.id],"040");
 const end=st([m,u,r]);for(const original of seed())eq(end.rows.get(original.id).fields.opaque,original.fields.opaque,"unknown field preserved");
});
test("ordinary active-field LWW result remains version-based",()=>{
 const high=ordinary("a_high","A",{text:"high"},["ROOT"],"090"),low=ordinary("z_low","A",{text:"low"},["ROOT"],"020");
 const out=allOrders([high,low]);eq(out.rows.find(x=>x.id==="A").fields.text,"high","higher native version wins independently of CID order");
 ok(new Map(out.receipts).get(low.id).accepted,"older ordinary write is a native LWW no-op");
});
test("missing causal input is not qualified as current projection",()=>{
 const s=split("m_split","A",st()),q=ordinary("z_child",s.id+":0",{text:"tail"},[s.id],"030",[s.id]);
 const p=new M.Incremental(seed()),first=p.add(q);
 eq(first.readerStatus,"pending_causal_input","missing parent explicit");
 ok(!first.rows.some(x=>x.id===s.id+":0"),"child cannot fabricate parent identity");
 eq(p.add(s),M.fold(seed(),[s,q]).value,"late parent completes exact causal replay");
});
test("uncertain duplicate receipt does not mint another identity",()=>{
 const s=split("m_split","A",st()),p=new M.Incremental(seed());const once=p.add(s);eq(p.add(M.clone(s)),once,"duplicate exact CID idempotent");
 eq(p.statistics().publishedRowWrites,2,"duplicate causes no row write");
 const forged=M.clone(s);forged.effects[0].fields.text="forged";let refused=false;
 try{p.add(forged);}catch(_){refused=true;}ok(refused,"same CID/different bytes refused");
});
test("cold reconstruction uses retained event bytes not prior projection",()=>{
 const s=split("m_split","A",st()),one=st([s]),u=inverse("u_undo",s.id,one,[s.id],"030");
 const exact=JSON.parse(JSON.stringify([s,u]));
 eq(M.fold(seed(),exact).value,M.fold(seed(),[u,s]).value,"projection reconstruction exact after uncertain delivery");
});
test("ordinary local-head appends avoid full history replay and unrelated row writes",()=>{
 const p=new M.Incremental(seed());let parent="ROOT";
 for(let i=0;i<1000;i++){const id="k"+String(i).padStart(4,"0");p.add(ordinary(id,"A",{text:"value"+i},[parent],String(100000+i).padStart(6,"0")));parent=id;}
 const stats=p.statistics();eq(stats.fastAppends,1000,"every local-head edit fast");eq(stats.referenceRebuilds,0,"no full replay on local keystrokes");
 eq(stats.publishedRowWrites,1000,"one dirty row per ordinary edit");
 eq(p.value().rows.find(x=>x.id==="A").fields.text,"value999","positive fixture actually enters the newer-field update branch");
 eq(p.value().rows.find(x=>x.id==="B"),seed()[1],"unrelated row untouched");
 p.add(ordinary("a_late","B",{text:"late"},["ROOT"],"000099"));
 eq(p.value().readerStatus,"replay_budget_or_input_refusal","over-budget concurrent rebuild refuses readable success");
 eq(p.value().projectionQualified,false,"no hidden unbounded replay or stale-success claim");
});
return {status:"PASS_PURE_ABSTRACT_MODEL_CONTROLS_ONLY",cases:passed,caseCount:passed.length,assertions,deliveryOrders,
limitations:["Not the native CRDT codec, native ACL, storage or signature implementation.","Model field language supports representative set/retire/restore/create/delete only, not all AnyEnc operations.","No native process, compiler, project source mutation or runtime gate release.","Full-history fold is a bounded reference oracle; production checkpointed dependency replay remains a separate implementation requirement."]};
})
