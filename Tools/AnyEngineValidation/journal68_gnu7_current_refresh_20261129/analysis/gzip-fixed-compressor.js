function gzipFixed(input) {
 if (!(input instanceof Uint8Array) || input.length > 4 * 1024 * 1024) throw Error("bounded byte input");
 const bytes = [], header = [31,139,8,0,0,0,0,0,0,255];
 let buffer = 0, bits = 0;
 function put(value, count) {
  if (count < 0 || count > 16 || value < 0 || value >= Math.pow(2,count)) throw Error("bit field");
  buffer |= value << bits; bits += count;
  while (bits >= 8) { bytes.push(buffer & 255); buffer >>>= 8; bits -= 8; }
 }
 function reverse(value, count) { let r=0; for(let i=0;i<count;i++){r=(r<<1)|(value&1);value>>>=1;} return r; }
 function literal(symbol) {
  if(symbol<144)put(reverse(48+symbol,8),8);
  else if(symbol<256)put(reverse(400+symbol-144,9),9);
  else if(symbol<280)put(reverse(symbol-256,7),7);
  else put(reverse(192+symbol-280,8),8);
 }
 const lb=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
 const le=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
 const db=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577];
 const de=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
 const heads=new Int32Array(65536); heads.fill(-1);
 const previous=new Int32Array(input.length); previous.fill(-1);
 function hash(p){return ((input[p]*251+input[p+1])*251+input[p+2])&65535;}
 function insert(p){if(p+2<input.length){const h=hash(p);previous[p]=heads[h];heads[h]=p;}}
 put(1,1);put(1,2);
 let p=0, searchSteps=0, comparisons=0, matches=0;
 while(p<input.length){
  let best=0,distance=0;
  if(p+2<input.length){
   let q=heads[hash(p)],remaining=96;
   const lowest=Math.max(0,p-32768),maximum=Math.min(258,input.length-p);
   while(q>=lowest&&q>=0&&remaining--){
    searchSteps++;
    if(input[q]===input[p]&&input[q+best]===input[p+best]){
     let length=0;
     while(length<maximum&&input[q+length]===input[p+length]){length++;comparisons++;}
     if(length>best){best=length;distance=p-q;if(best===maximum)break;}
    }
    q=previous[q];
   }
  }
  if(best>=3){
   let li=0;while(li+1<lb.length&&lb[li+1]<=best)li++;
   literal(257+li);put(best-lb[li],le[li]);
   let di=0;while(di+1<db.length&&db[di+1]<=distance)di++;
   put(reverse(di,5),5);put(distance-db[di],de[di]);
   for(let n=0;n<best;n++)insert(p+n);
   p+=best;matches++;
  }else{literal(input[p]);insert(p);p++;}
 }
 literal(256);if(bits)bytes.push(buffer&255);
 const crcTable=new Uint32Array(256);
 for(let i=0;i<256;i++){let c=i;for(let j=0;j<8;j++)c=(c&1)?0xedb88320^(c>>>1):c>>>1;crcTable[i]=c>>>0;}
 let crc=0xffffffff;for(const b of input)crc=crcTable[(crc^b)&255]^(crc>>>8);crc=(crc^0xffffffff)>>>0;
 const result=new Uint8Array(header.length+bytes.length+8);result.set(header);result.set(bytes,header.length);
 let at=header.length+bytes.length;
 for(const value of [crc,input.length>>>0]){for(let k=0;k<4;k++)result[at++]=(value>>>(8*k))&255;}
 return {bytes:result,stats:{rawBytes:input.length,gzipBytes:result.length,searchSteps,comparisons,matches,window:32768,maxChain:96}};
}