function parseExactJSON(raw) {
  let result = "", i = 0;
  while (i < raw.length) {
    if (raw[i] === '"') {
      const start = i++;
      let closed = false;
      while (i < raw.length) {
        if (raw[i] === "\\") { i += 2; continue; }
        if (raw[i++] === '"') { closed = true; break; }
      }
      if (!closed) throw Error("unterminated JSON string");
      result += raw.slice(start, i); continue;
    }
    if (raw[i] === "-" || /[0-9]/.test(raw[i])) {
      const m = raw.slice(i).match(/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/);
      if (!m) throw Error("invalid JSON number");
      const token = m[0];
      const integer = /^-?(?:0|[1-9][0-9]*)$/.test(token);
      if (integer && (BigInt(token) > 9007199254740991n || BigInt(token) < -9007199254740991n)) result += JSON.stringify(token);
      else result += token;
      i += token.length; continue;
    }
    result += raw[i++];
  }
  return JSON.parse(result);
}