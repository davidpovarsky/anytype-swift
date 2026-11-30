(function () {
"use strict";
const H = (function makeReceivedHashTools() {
  const own = Object.prototype.hasOwnProperty;
  function bytes(value) {
    if (typeof value === "string") return utf8(value);
    if (Array.isArray(value) || (value && value.constructor && value.constructor.name === "Uint8Array")) {
      const out = Array.from(value);
      if (out.some(x => !Number.isInteger(x) || x < 0 || x > 255)) throw new Error("byte array required");
      return out;
    }
    throw new Error("UTF8 string or byte array required");
  }
  function utf8(s) {
    if (typeof s !== "string") throw new Error("string required");
    const out=[];
    for(let i=0;i<s.length;i++){
      let c=s.charCodeAt(i);
      if(c>=0xd800&&c<=0xdbff){const d=s.charCodeAt(i+1);if(d>=0xdc00&&d<=0xdfff){c=0x10000+((c-0xd800)<<10)+(d-0xdc00);i++;}else c=0xfffd;}
      else if(c>=0xdc00&&c<=0xdfff)c=0xfffd;
      if(c<128)out.push(c);
      else if(c<2048)out.push(192|(c>>>6),128|(c&63));
      else if(c<65536)out.push(224|(c>>>12),128|((c>>>6)&63),128|(c&63));
      else out.push(240|(c>>>18),128|((c>>>12)&63),128|((c>>>6)&63),128|(c&63));
    }
    return out;
  }
  function utf8decode(v) {
    const a=bytes(v);let s="";
    for(let i=0;i<a.length;){
      const c=a[i++];let n,cp,min;
      if(c<128){s+=String.fromCharCode(c);continue;}
      if(c>=194&&c<=223){n=1;cp=c&31;min=128;}
      else if(c>=224&&c<=239){n=2;cp=c&15;min=2048;}
      else if(c>=240&&c<=244){n=3;cp=c&7;min=65536;}
      else throw new Error("invalid UTF8 lead");
      if(i+n>a.length)throw new Error("short UTF8");
      for(let j=0;j<n;j++){const d=a[i++];if((d&192)!==128)throw new Error("invalid UTF8 continuation");cp=(cp<<6)|(d&63);}
      if(cp<min||cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff))throw new Error("noncanonical UTF8");
      if(cp<65536)s+=String.fromCharCode(cp);else{cp-=65536;s+=String.fromCharCode(0xd800+(cp>>>10),0xdc00+(cp&1023));}
    }
    return s;
  }
  function padded(value){
    const a=bytes(value),n=a.length,hi=Math.floor(n/0x20000000),lo=(n*8)>>>0;
    a.push(128);while(a.length%64!==56)a.push(0);
    a.push((hi>>>24)&255,(hi>>>16)&255,(hi>>>8)&255,hi&255,(lo>>>24)&255,(lo>>>16)&255,(lo>>>8)&255,lo&255);
    return a;
  }
  function hex(words){return words.map(w=>(w>>>0).toString(16).padStart(8,"0")).join("");}
  function sha256(value){
    const K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
    const H=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19], a=padded(value), w=new Array(64),R=(x,n)=>(x>>>n)|(x<<(32-n));
    for(let p=0;p<a.length;p+=64){
      for(let i=0;i<16;i++){const j=p+i*4;w[i]=((a[j]<<24)|(a[j+1]<<16)|(a[j+2]<<8)|a[j+3])>>>0;}
      for(let i=16;i<64;i++){const x=w[i-15],y=w[i-2],s0=R(x,7)^R(x,18)^(x>>>3),s1=R(y,17)^R(y,19)^(y>>>10);w[i]=(w[i-16]+s0+w[i-7]+s1)>>>0;}
      let [h0,h1,h2,h3,h4,h5,h6,h7]=H;
      for(let i=0;i<64;i++){const S1=R(h4,6)^R(h4,11)^R(h4,25),ch=(h4&h5)^(~h4&h6),t1=(h7+S1+ch+K[i]+w[i])>>>0,S0=R(h0,2)^R(h0,13)^R(h0,22),maj=(h0&h1)^(h0&h2)^(h1&h2),t2=(S0+maj)>>>0;h7=h6;h6=h5;h5=h4;h4=(h3+t1)>>>0;h3=h2;h2=h1;h1=h0;h0=(t1+t2)>>>0;}
      const v=[h0,h1,h2,h3,h4,h5,h6,h7];for(let i=0;i<8;i++)H[i]=(H[i]+v[i])>>>0;
    }
    return hex(H);
  }
  function sha1(value){
    const H=[0x67452301,0xefcdab89,0x98badcfe,0x10325476,0xc3d2e1f0],a=padded(value),w=new Array(80),L=(x,n)=>(x<<n)|(x>>>(32-n));
    for(let p=0;p<a.length;p+=64){
      for(let i=0;i<16;i++){const j=p+i*4;w[i]=((a[j]<<24)|(a[j+1]<<16)|(a[j+2]<<8)|a[j+3])>>>0;}
      for(let i=16;i<80;i++)w[i]=L(w[i-3]^w[i-8]^w[i-14]^w[i-16],1)>>>0;
      let [h0,h1,h2,h3,h4]=H;
      for(let i=0;i<80;i++){let f,k;if(i<20){f=(h1&h2)|(~h1&h3);k=0x5a827999;}else if(i<40){f=h1^h2^h3;k=0x6ed9eba1;}else if(i<60){f=(h1&h2)|(h1&h3)|(h2&h3);k=0x8f1bbcdc;}else{f=h1^h2^h3;k=0xca62c1d6;}const t=(L(h0,5)+f+h4+k+w[i])>>>0;h4=h3;h3=h2;h2=L(h1,30)>>>0;h1=h0;h0=t;}
      const v=[h0,h1,h2,h3,h4];for(let i=0;i<5;i++)H[i]=(H[i]+v[i])>>>0;
    }
    return hex(H);
  }
  function gitBlobSHA(value){const a=bytes(value);return sha1(utf8("blob "+a.length+"\0").concat(a));}
  const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  function b64encode(value){const a=bytes(value);let s="";for(let i=0;i<a.length;i+=3){const n=(a[i]<<16)|((a[i+1]||0)<<8)|(a[i+2]||0);s+=alphabet[(n>>>18)&63]+alphabet[(n>>>12)&63]+(i+1<a.length?alphabet[(n>>>6)&63]:"=")+(i+2<a.length?alphabet[n&63]:"=");}return s;}
  function b64bytes(s){if(typeof s!=="string"||s.length%4||!(/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/).test(s))throw new Error("canonical base64 required");const a=[];for(let i=0;i<s.length;i+=4){const n=(alphabet.indexOf(s[i])<<18)|(alphabet.indexOf(s[i+1])<<12)|((s[i+2]==="="?0:alphabet.indexOf(s[i+2]))<<6)|(s[i+3]==="="?0:alphabet.indexOf(s[i+3]));a.push((n>>>16)&255);if(s[i+2]!=="=")a.push((n>>>8)&255);if(s[i+3]!=="=")a.push(n&255);}if(b64encode(a)!==s)throw new Error("noncanonical base64 padding");return a;}
  function b64decode(s){return utf8decode(b64bytes(s));}
  return {utf8,utf8decode,bytes,sha1,sha256,gitBlobSHA,b64encode,b64bytes,b64decode};
}
)();
const INSTALLER = {"bytes":58473,"gitBlob":"b42d15de2eeaf40f467180be24d9d8877551e4c9","sha256":"0f4e4fbd627e83e5918011408cc1a49ee97291514dd82863a87cf4c5e0d50d3e"};
const OBSERVER = {"bytes":14160,"gitBlob":"dfaf7d268c042199aa1c665d01a8b51f2cfb6472","sha256":"be48d0490bdd388c409430e217a1725325db0096a481e481edc4a411fc0fef13"};

function need(ok, message) { if (!ok) throw new Error("Native56 received bundle/binding: " + message); }

function own(x) { return JSON.parse(JSON.stringify(x)); }

function canonical(x, depth = 0) {
  need(depth <= 48, "bounded JSON depth");
  if (x === null || typeof x === "boolean") return JSON.stringify(x);
  if (typeof x === "number") { need(Number.isSafeInteger(x), "only exact safe integer document scalars"); return JSON.stringify(x); }
  if (typeof x === "string") { need([...x].every(c => c.codePointAt(0) < 128), "literal ASCII JSON data"); return JSON.stringify(x); }
  if (Array.isArray(x)) { need(x.length <= 4096, "bounded declaration list"); return "[" + x.map(v => canonical(v, depth + 1)).join(",") + "]"; }
  need(x && Object.getPrototypeOf(x) === Object.prototype && Object.keys(x).length <= 4096, "plain finite JSON object");
  return "{" + Object.keys(x).sort().map(k => canonical(k, depth + 1) + ":" + canonical(x[k], depth + 1)).join(",") + "}";
}

function keys(x, expected) {
  need(x && !Array.isArray(x) && typeof x === "object" &&
       Object.keys(x).sort().join("\0") === [...expected].sort().join("\0"), "closed object fields");
}

function bytes(x, cap) {
  let value;
  if (typeof x === "string") value = new Uint8Array(H.utf8(x));
  else if (x instanceof Uint8Array) value = new Uint8Array(x);
  else { need(Array.isArray(x) && x.every(v => Number.isInteger(v) && v >= 0 && v <= 255), "literal byte array"); value = new Uint8Array(x); }
  need(value.length > 0 && value.length <= cap, "whole bounded bytes");
  return value;
}

function pin(raw) { return {gitBlob:H.gitBlobSHA(raw),bytes:raw.length,sha256:H.sha256(raw)}; }

function declaredPin(x, cap) {
  keys(x, ["gitBlob", "bytes", "sha256"]);
  need(/^[0-9a-f]{40}$/.test(x.gitBlob) && /^[0-9a-f]{64}$/.test(x.sha256) &&
       Number.isSafeInteger(x.bytes) && x.bytes > 0 && x.bytes <= cap, "complete exact pin");
  return own(x);
}

function full11(row) {
  need(Array.isArray(row) && row.length === 11 && row.every(v =>
       typeof v === "string" && /^(0|[1-9][0-9]{0,29})$/.test(v)), "actual exact eleven decimal-string fields");
  return [...row];
}

const SOURCE_PATH = "/var/lib/sentinelx/uploads/pinkha-w1-native56-controls-20261130-transfer1/install_native56_controls.py";
const BUNDLE_PATH = "/var/lib/sentinelx/uploads/pinkha-w1-native56-controls-20261130-transfer1/native56-controls.bundle";
const ANCESTORS = ["/","/var","/var/lib","/var/lib/sentinelx","/var/lib/sentinelx/uploads",
  "/var/lib/sentinelx/uploads/pinkha-w1-native56-controls-20261130-transfer1","/mnt","/mnt/development",
  "/mnt/development/projects","/mnt/development/projects/evidence"];
function metadataRequest(bundlePin, originalUpload) {
  declaredPin(bundlePin,41943040);
  keys(originalUpload,["sourceUpload","bundleUpload","rootPreuploadQualification"]);
  for (const p of Object.values(originalUpload)) declaredPin(p,67108864);
  const request={schema:"pinkha-native56-upload-metadata-request-v1",
    source:{path:SOURCE_PATH,pin:own(INSTALLER)},bundle:{path:BUNDLE_PATH,pin:own(bundlePin)},
    originalUpload:own(originalUpload)};
  const text=canonical(request), raw=new Uint8Array(H.utf8(text));
  need(raw.length<=8192,"metadata request cap");
  return {requestRaw:text,requestPin:pin(raw),observerSource:own(OBSERVER),
          externalPreuploadAndUploadQualificationStillRequired:true,installationOrRuntimeAdmission:false};
}
function bindInstallation(metadataStdoutRaw, originalTransfer, dynamicFiles) {
  const raw=bytes(metadataStdoutRaw,16384), text=H.utf8decode(raw), result=JSON.parse(text);
  keys(originalTransfer,["sourceUpload","bundleUpload","metadataProvider","metadataStdout","rootQualification"]);
  for (const p of Object.values(originalTransfer)) declaredPin(p,67108864);
  need(canonical(originalTransfer.metadataStdout)===canonical(pin(raw)),"whole actual original metadata output");
  const elapsed=[...text.matchAll(/"elapsedSeconds":(-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)(?=[,}])/g)];
  need(elapsed.length===1 && Number.isFinite(result.elapsedSeconds) &&
       result.elapsedSeconds>=0 && result.elapsedSeconds<7 &&
       Number(elapsed[0][1])===result.elapsedSeconds,"one original finite elapsed token");
  const representation=own(result);
  representation.elapsedSeconds="__actual_metadata_elapsed_token__";
  const serialized=canonical(representation).replace(
    '"elapsedSeconds":"__actual_metadata_elapsed_token__"','"elapsedSeconds":'+elapsed[0][1]);
  need((serialized===text || serialized+"\n"===text) &&
       result.schema==="pinkha-native56-upload-metadata-original-stdout-v1" &&
       result.status==="METADATA_ONLY_ORIGINAL_PROVIDER_QUALIFICATION_REQUIRED",
       "complete exact positive metadata representation");
  need(result.custody && result.custody.allClosed===true && result.custody.failed===false &&
       result.custody.liveRecords.length===0 && result.custody.scanner===null &&
       result.custody.closeErrors.length===0 && result.payloadBytesRead===0 &&
       result.directoryEnumerations===0 && result.writes===0 && result.children===0 &&
       result.unknownDescriptorsClosed===0 && result.expectedPinsAreNotPayloadReadProof===true &&
       result.installationOrRuntimeAdmission===false,"only a closed zero-payload metadata observation");
  keys(result.originalUpload,["sourceUpload","bundleUpload","rootPreuploadQualification"]);
  for (const k of ["sourceUpload","bundleUpload"])
    need(canonical(result.originalUpload[k])===canonical(originalTransfer[k]),"same exact original uploads");
  declaredPin(result.originalUpload.rootPreuploadQualification,67108864);
  need(Array.isArray(result.ancestors) && result.ancestors.length===10 &&
       canonical(result.ancestors.map(x=>x.path))===canonical(ANCESTORS),"all fixed ten actual ancestor rows");
  for (const row of result.ancestors) { keys(row,["path","metadata11"]); full11(row.metadata11); }
  need(canonical(result.ancestors[0].metadata11.slice(0,5))===canonical(["2049","2","16877","0","0"]) &&
       canonical(result.ancestors[7].metadata11.slice(0,5))===canonical(["2064","2","17917","1001","1002"]),
       "unchanged physical ROOT and development owners");
  for (const [key,path,cap] of [["source",SOURCE_PATH,131072],["bundle",BUNDLE_PATH,41943040]]) {
    const row=result[key];keys(row,["path","pin","metadata11"]);declaredPin(row.pin,cap);
    const m=full11(row.metadata11);
    need(row.path===path && m[0]==="2049" && canonical(m.slice(3,7))===canonical(["0","0","1",String(row.pin.bytes)]) &&
         ["33152","33188"].includes(m[2]),"same actual root-owned regular single-link named upload");
  }
  need(canonical(result.source.pin)===canonical(INSTALLER),"current whole installer source pin");
  need(Array.isArray(dynamicFiles) && dynamicFiles.length===2 &&
       canonical(dynamicFiles.map(x=>x.path))===canonical(["invocation.json","root-cache-release.json"]),
       "only the two actual bundle dynamic declarations");
  for (const row of dynamicFiles) {keys(row,["path","pin"]);declaredPin(row.pin,8388608);}
  const binding={schema:"pinkha-native56-controls-installation-binding-v1",
    originalTransfer:own(originalTransfer),ancestors:own(result.ancestors),
    source:own(result.source),bundle:own(result.bundle),dynamicFiles:own(dynamicFiles)};
  const bindingText=canonical(binding), bindingBytes=new Uint8Array(H.utf8(bindingText));
  need(bindingBytes.length<=65536,"actual installer argument cap");
  return {bindingRaw:bindingText,bindingPin:pin(bindingBytes),metadataOriginal:pin(raw),
    installerSource:own(INSTALLER),metadataObserverSource:own(OBSERVER),
    originalProviderAndRootQualificationStillRequired:true,wholeInstallerAndBundleReadStillRequired:true,
    installationOrRuntimeAdmission:false};
}
return Object.freeze({metadataRequest,bindInstallation});
})