function qualifyJournalDeltaFrame(frameRaw, packetRaw, H, decodeGzipBytes, qualifyRecord) {
  function need(ok, message) { if (!ok) throw Error(message); }
  need(typeof frameRaw === "string" && H.utf8(frameRaw).length <= 102400, "complete100KiB wire");
  const f = JSON.parse(frameRaw);
  const keys = ["body","codec","gzipBytes","rawBytes","rawSHA256","schema"];
  need(JSON.stringify(Object.keys(f).sort()) === JSON.stringify(keys), "closed frame shape");
  const canonical = JSON.stringify(Object.fromEntries(keys.map(k=>[k,f[k]])));
  need(frameRaw === canonical || frameRaw === canonical+"\n", "one canonical frame; optional provider-trimmed final LF");
  need(f.schema === "pinkha-c-journal68-delta-input-frame-v2" && f.codec === "gzip+base64", "frame schema/codec");
  need(Number.isSafeInteger(f.rawBytes) && f.rawBytes > 0 && f.rawBytes <= 4194304, "raw bound");
  need(typeof f.rawSHA256 === "string" && /^[a-f0-9]{64}$/.test(f.rawSHA256), "raw hash shape");
  need(Number.isSafeInteger(f.gzipBytes) && f.gzipBytes > 0 && f.gzipBytes <= 76800, "gzip bound");
  need(typeof f.body === "string" && /^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(f.body), "canonical base64 shape");
  const tab="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  const zipped=[]; let acc=0,bits=0;
  for (const c of f.body) {
    if(c==="=") break;
    acc=(acc<<6)|tab.indexOf(c); bits+=6;
    if(bits>=8) { bits-=8; zipped.push((acc>>>bits)&255); }
  }
  need(zipped.length === f.gzipBytes && H.b64encode(zipped) === f.body, "whole canonical gzip bytes");
  need(typeof decodeGzipBytes === "function" && typeof qualifyRecord === "function", "explicit separately pinned pure helpers");
  // Caller supplies the previously validated bounded gzip decoder, never a
  // filesystem loader. It must honor the exact declared output length here.
  const unpacked=decodeGzipBytes(zipped, f.rawBytes);
  need(Array.isArray(unpacked) || ArrayBuffer.isView(unpacked), "decoder returned bytes");
  const bytes=Array.from(unpacked);
  need(bytes.length === f.rawBytes && bytes.every(x=>Number.isInteger(x)&&x>=0&&x<=127), "exact canonical ASCII bytes");
  need(H.sha256(bytes) === f.rawSHA256, "whole received decompressed SHA256");
  let decoded="";
  for(let i=0;i<bytes.length;i+=32768) decoded+=String.fromCharCode(...bytes.slice(i,i+32768));
  const record=qualifyRecord(decoded,packetRaw,H);
  return {schema:"pinkha-c-journal68-received-frame-data-join-v2",
    status:"FRAME_AND_RECORD_JOIN_ONLY_ORIGINAL_JOB_AND_SOURCE_STILL_REQUIRED",
    originalFrameBytes:H.utf8(frameRaw).length,
    originalFrameSHA256:H.sha256(H.utf8(frameRaw)),
    decodedBytes:f.rawBytes,decodedSHA256:f.rawSHA256,
    providerFinalLFPresent:frameRaw.endsWith("\n"),record,
    requiredIndependentQualification:"Exact invoked observer5647 source and original Sentinel succeeded0/noerror/nontruncated stdout are still mandatory. This pure decoder/record check supplies no runtime or compiler release."};
}
