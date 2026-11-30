function splitGoMetadataStream(raw) {
  if (typeof raw !== "string" || raw.length > 8388608) throw Error("bounded Go metadata text");
  const rows = [];
  let i = 0;
  while (i < raw.length) {
    while (i < raw.length && /\s/.test(raw[i])) i++;
    if (i === raw.length) break;
    if (raw[i] !== "{" || rows.length >= 1024) throw Error("bounded object sequence");
    const start = i; let depth = 0, inString = false, escaped = false;
    for (; i < raw.length; i++) {
      const c = raw[i];
      if (inString) {
        if (escaped) escaped = false;
        else if (c === "\\") escaped = true;
        else if (c === '"') inString = false;
      } else if (c === '"') inString = true;
      else if (c === "{") depth++;
      else if (c === "}") { depth--; if (depth === 0) { i++; break; } }
    }
    if (depth !== 0 || inString) throw Error("incomplete metadata object");
    const row = JSON.parse(raw.slice(start, i));
    if (!row || Array.isArray(row) || typeof row !== "object" || row.Error || row.Incomplete || (row.DepsErrors && row.DepsErrors.length)) throw Error("metadata error");
    rows.push(row);
  }
  if (!rows.length) throw Error("empty metadata");
  return rows;
}