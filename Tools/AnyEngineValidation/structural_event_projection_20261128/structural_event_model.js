// Pure deterministic structural replay model. NOT native engine implementation.
// The field-value/Version model is deliberately smaller than AnyEnc/native CRDT.
// Signed CIDs, ancestry, scope and native ACL are assumed admitted inputs here.
(function () {
"use strict";
function requireValue(ok, message) { if (!ok) throw new Error(message); }
function canonical(value) {
  if (value === null || typeof value === "string" || typeof value === "boolean") return JSON.stringify(value);
  if (typeof value === "number") { requireValue(Number.isFinite(value), "finite model number"); return JSON.stringify(value); }
  if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
  requireValue(typeof value === "object" && value !== null, "closed model JSON value");
  return "{" + Object.keys(value).sort().map(k => JSON.stringify(k) + ":" + canonical(value[k])).join(",") + "}";
}
function clone(value) { return JSON.parse(canonical(value)); }
function equal(a,b) { return canonical(a) === canonical(b); }
function validID(id) { return typeof id === "string" && /^[!-~]{1,128}$/.test(id); }
function row(id, fields, version) {
  return { id, birth: "GENESIS", fields: clone(fields),
    versions: Object.fromEntries(Object.keys(fields).map(k => [k,version])),
    active: true, retirement: null, membershipVersion: version, dead: false };
}
function state(seed) {
  return { rows: new Map(seed.map(r => [r.id,clone(r)])), receipts: new Map(),
    order: [], frontier: new Set(["ROOT"]), stats: { transactions:0, dirtyRowWrites:0, fullRebuilds:0, fastAppends:0 } };
}
function viewRow(st,id) { return st.rows.has(id) ? clone(st.rows.get(id)) : null; }
function before(st,ids) { return Object.fromEntries(ids.map(id => [id,viewRow(st,id)])); }
function output(st,pending) {
  const receipts=Array.from(st.receipts).sort((a,b)=>(a[0]<b[0]?-1:a[0]>b[0]?1:0)).map(([id,r])=>[id,clone(r)]);
  const conflicts=receipts.filter(([,r])=>!r.accepted).map(([id,r])=>({id,reason:r.reason}));
  return { rows:Array.from(st.rows.values()).sort((a,b)=>(a.id<b.id?-1:a.id>b.id?1:0)).map(clone),
    receipts, order:st.order.slice(), pending:(pending||[]).slice().sort(),
    readerStatus:(pending||[]).length ? "pending_causal_input" : conflicts.length ? "explicit_conflict" : "current",
    conflicts };
}
function eventShape(e) {
  requireValue(validID(e.id) && e.id!=="ROOT" && typeof e.version==="string" && e.version.length>0,"event identity/version");
  requireValue(Array.isArray(e.parents) && e.parents.length>0 && new Set(e.parents).size===e.parents.length,"native parent set");
  requireValue(e.parents.every(validID) && !e.parents.includes(e.id),"native parent identities");
  requireValue(Array.isArray(e.requires) && new Set(e.requires).size===e.requires.length && e.requires.every(validID),"receipt prerequisites");
  requireValue(["ordinary","delete","structural","causal_only"].includes(e.kind),"known model event kind");
}
function causalAncestors(e,events) {
  const seen=new Set(),stack=e.parents.slice();
  while(stack.length){ const id=stack.pop(); if(seen.has(id))continue; seen.add(id);
    if(id!=="ROOT"){ const p=events.get(id); requireValue(!!p,"complete causal input"); stack.push(...p.parents); } }
  return seen;
}
function result(st,e,accepted,reason,changed,basis) {
  st.receipts.set(e.id,{accepted,reason,changedIDs:changed.slice().sort(),nativeIDs:(e.nativeIDs||[]).slice(),inverseBasis:basis||null});
  st.order.push(e.id); for(const id of e.parents)st.frontier.delete(id); st.frontier.add(e.id);
}
function apply(st,e,events) {
  eventShape(e);
  const ancestors=e.requires.length?causalAncestors(e,events):new Set();
  for(const needed of e.requires) {
    if(!ancestors.has(needed)) { result(st,e,false,"prerequisite_not_causal",[]); return; }
    if(!st.receipts.get(needed)?.accepted) { result(st,e,false,"rejected_prerequisite",[]); return; }
  }
  const drafts=new Map();
  const get=id=>drafts.has(id)?drafts.get(id):st.rows.get(id);
  const edit=id=>{ if(!drafts.has(id)){ const old=st.rows.get(id); drafts.set(id,old?clone(old):null); } return drafts.get(id); };
  const fields=(r,values,strict)=>{
    requireValue(values && typeof values==="object" && !Array.isArray(values),"field object");
    for(const k of Object.keys(values)) {
      requireValue(k!=="" && !k.startsWith("_") && !["id","birth","active","retirement","dead"].includes(k),"model reserved field");
      if((r.versions[k]||"")>=e.version) { if(strict) throw new Error("whole_group_version_gate"); continue; }
      r.fields[k]=clone(values[k]);r.versions[k]=e.version;
    }
  };
  try {
    if(e.kind==="causal_only") { result(st,e,true,"causal_only",[]); return; }
    if(e.kind==="ordinary") {
      const current=get(e.target);
      requireValue(!!current,"absent_identity");
      requireValue(!current.dead,"permanent_tombstone");
      requireValue(current.active,"structurally_retired");
      fields(edit(e.target),e.fields,false);
    } else if(e.kind==="delete") {
      const current=get(e.target);
      requireValue(!!current,"absent_identity");
      if(!current.dead) {
        drafts.set(e.target,{ id:current.id,birth:current.birth,fields:{},versions:{},
          active:false,retirement:null,membershipVersion:e.version,dead:true });
      }
    } else {
      requireValue(e.before && typeof e.before==="object" && !Array.isArray(e.before),"semantic before-image map");
      requireValue(Array.isArray(e.effects) && e.effects.length>0 && e.effects.length<=16,"finite whole effect set");
      requireValue(new Set(e.effects.map(x=>x.id)).size===e.effects.length,"one effect row per ID");
      requireValue(Array.isArray(e.nativeIDs) && new Set(e.nativeIDs).size===e.nativeIDs.length,"native ID vector");
      if(e.inverseOf) {
        requireValue(e.requires.includes(e.inverseOf),"inverse requires original receipt");
        requireValue(st.receipts.get(e.inverseOf)?.accepted,"inverse original accepted");
        const previous=st.receipts.get(e.inverseOf);
        requireValue(equal(previous.nativeIDs,e.nativeIDs),"inverse exact native ID vector");
        requireValue(!!previous.inverseBasis && equal(previous.inverseBasis.effects,e.effects),"inverse exact original effect vector");
        for(const g of previous.inverseBasis.guards) {
          const r=get(g.id);requireValue(!!r && r.birth===g.birth && !r.dead,"inverse current native identity");
          if(g.membership)requireValue(equal([r.active,r.retirement,r.membershipVersion],g.membership),"inverse membership changed");
          for(const k of Object.keys(g.fields))requireValue(equal(r.fields[k],g.fields[k].value)&&r.versions[k]===g.fields[k].version,"inverse affected field changed");
          if(g.fullFields)requireValue(equal(r.fields,g.fullFields.fields)&&equal(r.versions,g.fullFields.versions),"inverse created row changed");
        }
      }
      for(const id of Object.keys(e.before)) {
        requireValue(validID(id),"before-image identity");
        requireValue(equal(viewRow(st,id),e.before[id]),"stale_semantic_beforeimage");
      }
      for(const effect of e.effects) {
        requireValue(validID(effect.id) && Object.prototype.hasOwnProperty.call(e.before,effect.id),"effect has explicit before-image");
        requireValue(["update","create","retire","restore"].includes(effect.action),"known structural effect");
        const current=get(effect.id);
        if(effect.action==="create") {
          requireValue(current===undefined || current===null,"identity_already_exists");
          requireValue(e.nativeIDs.includes(effect.id),"create identity in signed vector");
          requireValue(effect.id.startsWith(e.id+":"),"model CID-derived identity");
          const made=row(effect.id,{},e.version);made.birth=e.id;fields(made,effect.fields||{},true);drafts.set(effect.id,made);
          continue;
        }
        requireValue(!!current,"absent_identity");
        requireValue(!current.dead,"permanent_tombstone");
        const changed=edit(effect.id);
        if(effect.action==="restore") {
          requireValue(!current.active && current.retirement===effect.retirementOf,"exact_structural_retirement");
          requireValue(e.requires.includes(effect.retirementOf),"restore requires retirement receipt");
          requireValue(e.version>current.membershipVersion,"whole_group_membership_gate");
          changed.active=true;changed.retirement=null;changed.membershipVersion=e.version;
        } else {
          requireValue(current.active,"structurally_retired");
          if(effect.action==="retire") {
            requireValue(e.version>current.membershipVersion,"whole_group_membership_gate");
            changed.active=false;changed.retirement=e.id;changed.membershipVersion=e.version;
          }
        }
        if(effect.fields){ for(const k of Object.keys(effect.fields))requireValue(Object.prototype.hasOwnProperty.call(current.fields,k),"prototype cannot invert an introduced field");fields(changed,effect.fields,true); }
      }
    }
    // No row is installed until every validation and dry-run effect succeeded.
    const dirty=[];
    for(const [id,next] of drafts) if(!equal(st.rows.get(id)||null,next))dirty.push(id);
    let basis=null;
    if(e.kind==="structural") {
      basis={effects:[],guards:[]};
      for(const effect of e.effects) {
        const old=st.rows.get(effect.id),next=drafts.get(effect.id),inverse={id:effect.id};
        if(effect.action==="create" || effect.action==="restore")inverse.action="retire";
        else if(effect.action==="retire"){inverse.action="restore";inverse.retirementOf=e.id;}
        else inverse.action="update";
        if(effect.action!=="create" && effect.fields)inverse.fields=Object.fromEntries(Object.keys(effect.fields).map(k=>[k,clone(old.fields[k])]));
        const g={id:effect.id,birth:next.birth,fields:{}};
        if(effect.action!=="update")g.membership=[next.active,next.retirement,next.membershipVersion];
        if(effect.fields)for(const k of Object.keys(effect.fields))g.fields[k]={value:clone(next.fields[k]),version:next.versions[k]};
        if(effect.action==="create")g.fullFields={fields:clone(next.fields),versions:clone(next.versions)};
        basis.effects.push(inverse);basis.guards.push(g);
      }
    }
    for(const id of dirty)st.rows.set(id,drafts.get(id));
    st.stats.transactions++;st.stats.dirtyRowWrites+=dirty.length;
    result(st,e,true,dirty.length?"applied":"native_lww_noop",dirty,basis);
  } catch(error) {
    result(st,e,false,String(error.message),[]);
  }
}
function index(input) {
  const events=new Map();
  for(const e of input) {
    eventShape(e);
    if(events.has(e.id))requireValue(equal(events.get(e.id),e),"same CID with different bytes");
    else events.set(e.id,clone(e));
  }
  return events;
}
function fold(seed,input) {
  requireValue(input.length<=256,"reference_replay_budget");
  const events=index(input),st=state(seed),processed=new Set(["ROOT"]),pending=new Set(events.keys());
  while(pending.size) {
    const ready=Array.from(pending).filter(id=>events.get(id).parents.every(p=>processed.has(p))).sort();
    if(!ready.length)break;
    const id=ready[0],e=events.get(id);apply(st,e,events);processed.add(id);pending.delete(id);
  }
  st.stats.fullRebuilds=1;
  return {state:st,events,pending:Array.from(pending).sort(),value:output(st,Array.from(pending))};
}
class Incremental {
  constructor(seed){ this.seed=clone(seed);this.events=new Map();this.current=state(seed);this.pending=[];this.rebuilds=0;this.fast=0;this.publishedRowWrites=0;this.blocked=null; }
  add(e) {
    eventShape(e);
    if(this.events.has(e.id)){ requireValue(equal(this.events.get(e.id),e),"same CID with different bytes");return this.value(); }
    const canAppend=this.blocked===null && this.pending.length===0 && equal(e.parents.slice().sort(),Array.from(this.current.frontier).sort());
    this.events.set(e.id,clone(e));
    if(canAppend) {
      const beforeWrites=this.current.stats.dirtyRowWrites;
      apply(this.current,e,this.events);this.fast++;this.publishedRowWrites+=this.current.stats.dirtyRowWrites-beforeWrites;
    } else {
      let next;
      try { next=fold(this.seed,Array.from(this.events.values())); }
      catch(error){this.blocked=String(error.message);return this.value();}
      // Reference rebuild may read history, but publishes only changed rows.
      for(const id of new Set([...this.current.rows.keys(),...next.state.rows.keys()]))
        if(!equal(this.current.rows.get(id)||null,next.state.rows.get(id)||null))this.publishedRowWrites++;
      this.current=next.state;this.pending=next.pending;this.rebuilds++;
    }
    return this.value();
  }
  value(){ const value=output(this.current,this.pending);if(this.blocked){value.readerStatus="replay_budget_or_input_refusal";value.blockedReason=this.blocked;value.projectionQualified=false;}return value; }
  statistics(){return {fastAppends:this.fast,referenceRebuilds:this.rebuilds,publishedRowWrites:this.publishedRowWrites};}
}
return {canonical,clone,equal,row,state,viewRow,before,output,fold,Incremental};
})();
