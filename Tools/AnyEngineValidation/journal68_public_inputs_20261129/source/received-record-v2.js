function qualifyJournalDeltaRecord(raw, packetRaw, H) {
  function need(ok, message) { if (!ok) throw Error(message); }
  const sha = text => H.sha256(H.utf8(text));
  need(sha(packetRaw) === "8e477668b17dd3f2e517265893956966d43bf24b2cf7d794b7902403e3a4796c", "packet hash");
  const packet = JSON.parse(packetRaw), r = JSON.parse(raw);
  need(r.schema === "pinkha-c-journal68-public-input-delta-observation-v2", "record schema");
  need(r.status === "PASS_PUBLIC_INPUT_DELTA_NOT_RUNTIME_ACCEPTANCE", "record is not PASS");
  need(r.packet.bytes === 451904 && r.packet.sha256 === sha(packetRaw), "record packet");
  for (const k of ["beforeOpenAfterFinalEqual", "metadataScanComplete",
    "initialScanThroughFinalFull11Equal", "retainedUnchangedFull10Exact",
    "retainedStableIdentityAndExpectedBytesSHAExact", "refreshedOldAndCurrentMetadataExplicit",
    "refreshedExpectedBytesAndHashesEqual", "all69GoModSumChecksEqual",
    "headerCopiesEqualPinnedRuntimeBodies", "allOwnedDescriptorsClosed"]) need(r[k] === true, "required true " + k);
  for (const k of ["cachePayloadBytesRead","compilerInvocations","testMethodsExecuted","children"])
    need(r[k] === 0, "zero effect " + k);
  need(r.runtimeAdmission === false && Array.isArray(r.targetOutputFiles) && r.targetOutputFiles.length === 0,
    "runtime/output limitation");
  need(Array.isArray(r.descriptorCleanupErrors) && r.descriptorCleanupErrors.length === 0, "descriptor closure");
  need(r.scannedRows === 2087 && r.completedRows === 2087 && r.newRows.length === 778 &&
    r.reusedRows.length + r.refreshedRows.length === 1309 &&
    r.refreshedRows.length === r.plannedRefreshedCount, "complete counts");
  need(r.retainedIdentityFieldsIgnored === false && !("plannedRefreshes" in r) &&
    !("failureContext" in r), "no ignored identity fields or unfinished plan");
  need(r.secondsBeforeTerminalFrame >= 0 && r.secondsBeforeTerminalFrame < 45, "record time bound");
  for (const t of [r.resourcesBefore, r.resourcesAfter])
    need(Number.isSafeInteger(t.parentMaxRSSBytes) && t.parentMaxRSSBytes <= 134217728, "RSS bound");
  const metaFields = ["dev","ino","mode","uid","gid","nlink","size","blocks","atime_ns","mtime_ns","ctime_ns"];
  need(JSON.stringify(r.metadata11Fields) === JSON.stringify(metaFields), "metadata field vector");
  need(JSON.stringify(r.newRowFields) === JSON.stringify(["inputIndex","bytes","sha256","fullMetadata11"]), "new fields");
  need(JSON.stringify(r.reusedRowFields) === JSON.stringify(["inputIndex","observedBlocks"]), "reuse fields");
  need(JSON.stringify(r.refreshedRowFields) === JSON.stringify(["inputIndex","fullMetadata11","changedMetadata10Indices"]), "refresh fields");
  const pins = new Array(2087), reused = [], refreshed = [], newBytes = [];
  const decimal = value => typeof value === "string" && /^(0|[1-9][0-9]*)$/.test(value);
  function checkPin(i, size, hash, meta) {
    need(Number.isSafeInteger(i) && i >= 0 && i < pins.length && !pins[i], "unique input index");
    const input = packet.rows[i];
    need(Number.isSafeInteger(size) && size >= 0 && size <= 67108864, "input byte bound");
    need(typeof hash === "string" && /^[a-f0-9]{64}$/.test(hash), "whole input hash");
    need(Array.isArray(meta) && meta.length === 11 && meta.every(decimal), "exact decimal full11");
    need((Number(meta[2]) & 61440) === 32768 && meta[5] === "1" && meta[6] === String(size), "regular nlink1 size");
    need(meta[0] === (input[0].startsWith("/mnt/") ? "2064" : "2049"), "fixed input device");
    if (input[2] !== null) need(size === input[2] && hash === input[3], "expected bytes and hash");
    if (input[5] !== null) {
      const hex = sha(hash + "  go.mod\n");
      const bytes = Array.from(hex.match(/../g), x => parseInt(x, 16));
      need("h1:" + H.b64encode(bytes) === input[5], "actual module GoModSum");
    }
    const pin = [i,size,hash,meta];
    pins[i] = pin;
    return pin;
  }
  let previous = -1;
  for (const row of r.newRows) {
    need(Array.isArray(row) && row.length === 4 && row[0] > previous, "new row ordering");
    previous = row[0];
    need(packet.rows[row[0]] && packet.rows[row[0]][4] === null, "new row is actually new");
    checkPin(...row);
    newBytes.push(row[1]);
  }
  previous = -1;
  for (const row of r.reusedRows) {
    need(Array.isArray(row) && row.length === 2 && row[0] > previous && decimal(row[1]), "reuse row ordering/blocks");
    previous = row[0];
    const input = packet.rows[row[0]];
    need(input && input[4] !== null, "reuse row has retained source witness");
    const old = input[4], meta = old.slice(0,7).concat([row[1]],old.slice(7));
    reused.push(checkPin(row[0],input[2],input[3],meta));
  }
  previous = -1;
  for (const row of r.refreshedRows) {
    need(Array.isArray(row) && row.length === 3 && row[0] > previous, "refresh row ordering");
    previous = row[0];
    const input = packet.rows[row[0]], meta = row[1], changed = row[2];
    need(input && input[4] !== null, "refresh has a retained source witness");
    need(Array.isArray(meta) && meta.length === 11 && meta.every(decimal), "refresh full11");
    const old = input[4], current10 = meta.slice(0,7).concat(meta.slice(8));
    need(JSON.stringify(meta.slice(0,7)) === JSON.stringify(old.slice(0,7)), "unchanged stable identity");
    const actualChanged = old.map((v,i)=>v!==current10[i]?i:null).filter(i=>i!==null);
    need(actualChanged.length > 0 && actualChanged.every(i=>i>=7&&i<=9) &&
      JSON.stringify(actualChanged) === JSON.stringify(changed), "every exact timestamp delta");
    refreshed.push(checkPin(row[0],input[2],input[3],meta));
  }
  need(pins.filter(Boolean).length === 2087, "complete index partition");
  const actualNewBytes = newBytes.reduce((a,b) => a+b, 0);
  const actualRefreshBytes = refreshed.reduce((a,b)=>a+b[1],0);
  const actualBytes = actualNewBytes + actualRefreshBytes;
  need(actualNewBytes === r.newPayloadBytesRead && actualRefreshBytes === r.refreshedPayloadBytesRead &&
    actualBytes === r.plannedPayloadBytes && actualBytes === r.payloadBytesRead &&
    actualBytes <= 134217728, "exact planned and actually rehashed bytes");
  need(sha(JSON.stringify(pins)) === r.allInputPinsSHA256, "all full input pin aggregate");
  need(sha(JSON.stringify(reused)) === r.reusedInputPinsSHA256, "reused full input pin aggregate");
  need(sha(JSON.stringify(refreshed)) === r.refreshedInputPinsSHA256, "actually refreshed full input pin aggregate");
  need(sha(JSON.stringify(packet.rows.map(x=>x[0]))) === r.fixedPathVectorSHA256, "fixed path vector");
  const dirs = new Set(["/"]);
  for (const input of packet.rows) {
    const parts = input[0].split("/").filter(Boolean);
    let path = "";
    for (const part of parts.slice(0,-1)) { path += "/" + part; dirs.add(path); }
  }
  const expectedDirs = Array.from(dirs).sort();
  need(Array.isArray(r.namespaces) && r.namespaces.length === expectedDirs.length, "complete finite namespace count");
  for (let i=0; i<expectedDirs.length; i++) {
    const row = r.namespaces[i];
    need(row.length === 2 && row[0] === expectedDirs[i] && row[1].length === 5 &&
      row[1].every(decimal) && (Number(row[1][2]) & 61440) === 16384, "exact namespace row " + i);
  }
  const roots = new Map(r.sourceRootMetadata11);
  need(r.sourceRootMetadata11.length === 2 && roots.size === 2, "fixed root metadata count");
  for (const [path, owner] of packet.anchors) {
    const meta = roots.get(path);
    need(meta && meta.length === 11 && meta.every(decimal) &&
      JSON.stringify(meta.slice(0,5)) === JSON.stringify(owner), "fixed root full11/owner");
    const ns = r.namespaces.find(x=>x[0]===path);
    need(ns && JSON.stringify(ns[1]) === JSON.stringify(owner), "root namespace binding");
  }
  return {schema:"pinkha-c-journal68-received-record-data-join-v2",
    status:"RECORD_DATA_JOIN_ONLY_ORIGINAL_JOB_AND_FRAME_STILL_REQUIRED",
    records:2087,newBodies:778,reusedBodies:reused.length,refreshedBodies:refreshed.length,
    newPayloadBytesRead:actualNewBytes,refreshedPayloadBytesRead:actualRefreshBytes,payloadBytesRead:actualBytes,
    namespaceCount:r.namespaces.length,allInputPinsSHA256:r.allInputPinsSHA256,
    noCompilerOrRuntimeAcceptance:true,
    currentInputs:pins.map(([i,bytes,sha256,metadata11])=>({path:packet.rows[i][0],bytes,sha256,metadata11}))};
}
