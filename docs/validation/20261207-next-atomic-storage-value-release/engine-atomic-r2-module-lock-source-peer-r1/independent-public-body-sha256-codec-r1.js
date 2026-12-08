function utf8Bytes(s){
 const a=[];
 for(let i=0;i<s.length;i++){
  let n=s.charCodeAt(i);
  if(n>=0xd800&&n<=0xdbff){
   const m=s.charCodeAt(++i);if(!(m>=0xdc00&&m<=0xdfff))throw Error("Unpaired high surrogate");
   n=0x10000+((n-0xd800)<<10)+(m-0xdc00);
  } else if(n>=0xdc00&&n<=0xdfff)throw Error("Unpaired low surrogate");
  if(n<=0x7f)a.push(n);
  else if(n<=0x7ff)a.push(0xc0|(n>>>6),0x80|(n&63));
  else if(n<=0xffff)a.push(0xe0|(n>>>12),0x80|((n>>>6)&63),0x80|(n&63));
  else a.push(0xf0|(n>>>18),0x80|((n>>>12)&63),0x80|((n>>>6)&63),0x80|(n&63));
 }
 return a;
}
function sha256Bytes(input){
 const K=[1116352408,1899447441,3049323471,3921009573,961987163,1508970993,2453635748,2870763221,3624381080,310598401,607225278,1426881987,1925078388,2162078206,2614888103,3248222580,3835390401,4022224774,264347078,604807628,770255983,1249150122,1555081692,1996064986,2554220882,2821834349,2952996808,3210313671,3336571891,3584528711,113926993,338241895,666307205,773529912,1294757372,1396182291,1695183700,1986661051,2177026350,2456956037,2730485921,2820302411,3259730800,3345764771,3516065817,3600352804,4094571909,275423344,430227734,506948616,659060556,883997877,958139571,1322822218,1537002063,1747873779,1955562222,2024104815,2227730452,2361852424,2428436474,2756734187,3204031479,3329325298];
 const H=[1779033703,3144134277,1013904242,2773480762,1359893119,2600822924,528734635,1541459225];
 const bytes=input.slice();const bitLength=input.length*8;
 bytes.push(0x80);while(bytes.length%64!==56)bytes.push(0);
 const hi=Math.floor(bitLength/0x100000000),lo=bitLength>>>0;
 for(let i=3;i>=0;i--)bytes.push((hi>>>(8*i))&255);
 for(let i=3;i>=0;i--)bytes.push((lo>>>(8*i))&255);
 const R=(v,n)=>(v>>>n)|(v<<(32-n));
 for(let offset=0;offset<bytes.length;offset+=64){
  const w=new Array(64);
  for(let t=0;t<16;t++)w[t]=((bytes[offset+4*t]<<24)|(bytes[offset+4*t+1]<<16)|(bytes[offset+4*t+2]<<8)|bytes[offset+4*t+3])>>>0;
  for(let t=16;t<64;t++){const x=w[t-15],y=w[t-2];w[t]=(w[t-16]+(R(x,7)^R(x,18)^(x>>>3))+w[t-7]+(R(y,17)^R(y,19)^(y>>>10)))>>>0;}
  let [a,b,c,d,e,f,g,h]=H;
  for(let t=0;t<64;t++){const t1=(h+(R(e,6)^R(e,11)^R(e,25))+((e&f)^(~e&g))+K[t]+w[t])>>>0;const t2=((R(a,2)^R(a,13)^R(a,22))+((a&b)^(a&c)^(b&c)))>>>0;h=g;g=f;f=e;e=(d+t1)>>>0;d=c;c=b;b=a;a=(t1+t2)>>>0;}
  const v=[a,b,c,d,e,f,g,h];for(let i=0;i<8;i++)H[i]=(H[i]+v[i])>>>0;
 }
 return H.map(x=>x.toString(16).padStart(8,"0")).join("");
}
return {utf8Bytes,sha256Bytes};