function metadataTransportCodec() {
 function decodeBase64(text) {
  if(typeof text!=="string"||text.length%4||!/^[A-Za-z0-9+/]*={0,2}$/.test(text))throw Error("invalid base64");
  const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  const count=text.length/4*3-(text.endsWith("==")?2:text.endsWith("=")?1:0);
  const out=new Uint8Array(count);let acc=0,bits=0,index=0;
  for(const c of text){if(c==="=")break;const v=alphabet.indexOf(c);if(v<0)throw Error("invalid base64 code");acc=(acc<<6)|v;bits+=6;if(bits>=8){bits-=8;out[index++]=(acc>>>bits)&255;}}
  if(index!==count)throw Error("base64 length");return out;
 }
 function inflateZlib(input,expectedSize) {
  if(!(input instanceof Uint8Array)||input.length<6||input[0]%16!==8||(input[0]>>>4)>7||((input[0]<<8)|input[1])%31||(input[1]&32))throw Error("zlib header");
  if(!Number.isInteger(expectedSize)||expectedSize<0||expectedSize>4194304)throw Error("output bound");
  const out=new Uint8Array(expectedSize);let p=2,bits=0,buffer=0,pos=0,blocks=0;
  const end=input.length-4;
  function take(n){while(bits<n){if(p>=end)throw Error("deflate EOF");buffer|=input[p++]<<bits;bits+=8;}const v=buffer&((1<<n)-1);buffer>>>=n;bits-=n;return v;}
  function tree(lengths){
   const counts=Array(16).fill(0);let maximum=0;
   for(const n of lengths){if(!Number.isInteger(n)||n<0||n>15)throw Error("Huffman length");if(n){counts[n]++;maximum=Math.max(maximum,n);}}
   let remaining=1;for(let n=1;n<=15;n++){remaining=remaining*2-counts[n];if(remaining<0)throw Error("oversubscribed Huffman tree");}
   const codes=Array(16).fill(0),maps=Array.from({length:16},()=>Object.create(null));let code=0;
   for(let n=1;n<=15;n++){code=(code+counts[n-1])<<1;codes[n]=code;}
   lengths.forEach((n,symbol)=>{if(!n)return;let v=codes[n]++,reversed=0;for(let j=0;j<n;j++){reversed=(reversed<<1)|(v&1);v>>>=1;}maps[n][reversed]=symbol;});
   return {maps,maximum};
  }
  function decode(t){let code=0;for(let n=1;n<=t.maximum;n++){code|=take(1)<<(n-1);const v=t.maps[n][code];if(v!==undefined)return v;}throw Error("unknown Huffman symbol");}
  const lengthBase=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
  const lengthExtra=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
  const distanceBase=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577];
  const distanceExtra=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
  let final=0;
  while(!final){
   if(++blocks>4096)throw Error("deflate block bound");final=take(1);const type=take(2);
   if(type===0){
    buffer=0;bits=0;if(p+4>end)throw Error("stored header");const n=input[p]|input[p+1]<<8,complement=input[p+2]|input[p+3]<<8;p+=4;
    if((n^complement)!==65535||p+n>end||pos+n>out.length)throw Error("stored block bound");
    out.set(input.subarray(p,p+n),pos);p+=n;pos+=n;continue;
   }
   let literals,distances;
   if(type===1){literals=tree(Array.from({length:288},(_,i)=>i<144?8:i<256?9:i<280?7:8));distances=tree(Array(32).fill(5));}
   else if(type===2){
    const nl=take(5)+257,nd=take(5)+1,nc=take(4)+4;
    if(nl>286||nd>32)throw Error("dynamic table bounds");
    const order=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15],cl=Array(19).fill(0);
    for(let i=0;i<nc;i++)cl[order[i]]=take(3);const ct=tree(cl),all=[];
    while(all.length<nl+nd){
     const symbol=decode(ct);let repeat=1,value=symbol;
     if(symbol===16){if(!all.length)throw Error("missing repeated code");value=all[all.length-1];repeat=take(2)+3;}
     else if(symbol===17){value=0;repeat=take(3)+3;}else if(symbol===18){value=0;repeat=take(7)+11;}
     else if(symbol>15)throw Error("code length symbol");
     if(all.length+repeat>nl+nd)throw Error("code length repeat bound");while(repeat--)all.push(value);
    }
    if(!all[256])throw Error("missing end-of-block code");literals=tree(all.slice(0,nl));distances=tree(all.slice(nl));
   } else throw Error("reserved block type");
   while(true){
    const symbol=decode(literals);
    if(symbol<256){if(pos>=out.length)throw Error("literal output bound");out[pos++]=symbol;continue;}
    if(symbol===256)break;if(symbol<257||symbol>285)throw Error("length symbol");
    const i=symbol-257,len=lengthBase[i]+take(lengthExtra[i]),di=decode(distances);
    if(di<0||di>29)throw Error("distance symbol");const distance=distanceBase[di]+take(distanceExtra[di]);
    if(distance>pos||distance<1||pos+len>out.length)throw Error("distance/output bound");
    for(let j=0;j<len;j++){out[pos]=out[pos-distance];pos++;}
   }
  }
  if(p!==end||pos!==out.length)throw Error("zlib exact byte closure");
  let a=1,b=0;for(const x of out){a=(a+x)%65521;b=(b+a)%65521;}
  const expected=((input[end]<<24)|(input[end+1]<<16)|(input[end+2]<<8)|input[end+3])>>>0;
  if(((b<<16)|a)>>>0!==expected)throw Error("Adler32 mismatch");return out;
 }
 function ascii(bytes){let result="";for(let i=0;i<bytes.length;i+=8192){const part=bytes.subarray(i,i+8192);if(part.some(x=>x>127))throw Error("expected ASCII transport");result+=String.fromCharCode(...part);}return result;}
 return {decodeBase64,inflateZlib,ascii};
}