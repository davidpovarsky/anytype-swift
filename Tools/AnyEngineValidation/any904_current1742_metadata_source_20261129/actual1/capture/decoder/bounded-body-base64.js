function decodeAnyArtifactBase64(input, expectedBytes, H) {
  const allowedBytes = [145446, 1164, 7998, 1618725, 4976395];
  if (typeof input !== "string" || !allowedBytes.includes(expectedBytes) || input.length !== 4 * Math.ceil(expectedBytes / 3)) throw Error("exact ANY artifact base64 size");
  const output = new Uint8Array(expectedBytes);
  let written = 0;
  for (let offset = 0; offset < input.length; offset += 65536) {
    const part = input.slice(offset, offset + 65536);
    if (offset + part.length < input.length && part.includes("=")) throw Error("nonfinal padding");
    const bytes = H.b64bytes(part);
    if (H.b64encode(bytes) !== part || written + bytes.length > output.length) throw Error("canonical bounded base64");
    output.set(bytes, written);
    written += bytes.length;
  }
  if (written !== expectedBytes) throw Error("decoded length");
  return output;
}