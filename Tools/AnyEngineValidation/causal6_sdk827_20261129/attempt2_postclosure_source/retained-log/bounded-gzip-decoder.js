function gunzipBounded(base64, expectedBytes) {
 if (!Number.isSafeInteger(expectedBytes)||expectedBytes<0||expectedBytes>8*1024*1024) throw Error("output bound");
 if(typeof base64!=="string"||base64.length%4||!/^[A-Za-z0-9+/]*={0,2}$/.test(base64))throw Error("base64 grammar");
 const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
 const n=base64.length/4*3-(base64.endsWith("==")?2:base64.endsWith("=")?1:0),a=new Uint8Array(n);
 let ap=0;
 for(let p=0;p<base64.length;p+=4) {
  const x0=alphabet.indexOf(base64[p]),x1=alphabet.indexOf(base64[p+1]),x2=base64[p+2]==="="?0:alphabet.indexOf(base64[p+2]),x3=base64[p+3]==="="?0:alphabet.indexOf(base64[p+3]);
  if(x0<0||x1<0||x2<0||x3<0)throw Error("base64 digit");
  const x=(x0<<18)|(x1<<12)|(x2<<6)|x3;
  if(ap<n)a[ap++]=x>>>16;if(ap<n)a[ap++]=x>>>8;if(ap<n)a[ap++]=x;
 }
 if(n<18||a[0]!==31||a[1]!==139||a[2]!==8||a[3]!==0)throw Error("fixed gzip header");
 const end=n-8,output=new Uint8Array(expectedBytes);
 let pos=10,bits=0,buffer=0,used=0;
 function read(k) {
  while(bits<k){if(pos>=end)throw Error("deflate EOF");buffer|=a[pos++]<<bits;bits+=8;}
  const value=buffer&((1<<k)-1);buffer>>>=k;bits-=k;return value;
 }
 function huffman(lengths) {
  const counts=new Uint32Array(16);let max=0;
  for(const l of lengths){if(l<0||l>15)throw Error("code length");counts[l]++;if(l>max)max=l;}
  if(max===0)return {table:new Uint32Array(1),max:0};
  let left=1;for(let i=1;i<=15;i++){left=(left<<1)-counts[i];if(left<0)throw Error("oversubscribed tree");}
  const next=new Uint32Array(16);let code=0;
  for(let i=1;i<=15;i++){code=(code+(i===1?0:counts[i-1]))<<1;next[i]=code;}
  const table=new Uint32Array(1<<max);
  for(let sym=0;sym<lengths.length;sym++){const l=lengths[sym];if(!l)continue;
   let c=next[l]++,rev=0;for(let j=0;j<l;j++){rev=(rev<<1)|(c&1);c>>>=1;}
   const v=(l<<16)|sym;for(let j=rev;j<table.length;j+=1<<l)table[j]=v;
  }
  return {table,max};
 }
 function symbol(h){
  if(!h.max)throw Error("empty tree");
  while(bits<h.max&&pos<end){buffer|=a[pos++]<<bits;bits+=8;}
  const v=h.table[buffer&((1<<h.max)-1)],l=v>>>16;
  if(!l||l>bits)throw Error("invalid code");
  buffer>>>=l;bits-=l;return v&65535;
 }
 const lb=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
 const le=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
 const db=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577];
 const de=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
 let last=false;
 while(!last){
  last=read(1)===1;const kind=read(2);
  if(kind===0){
   const skip=bits%8;buffer>>>=skip;bits-=skip;const len=read(16),inv=read(16);
   if((len^65535)!==inv||len>expectedBytes-used)throw Error("stored block bound");
   for(let i=0;i<len;i++)output[used++]=read(8);
   continue;
  }
  if(kind===3)throw Error("reserved block");
  let lit,dist;
  if(kind===1){
   const lengths=new Array(288).fill(8);lengths.fill(9,144,256);lengths.fill(7,256,280);
   lit=huffman(lengths);dist=huffman(new Array(32).fill(5));
  }else{
   const hlit=257+read(5),hdist=1+read(5),hclen=4+read(4);
   if(hlit>286)throw Error("literal count");
   // RFC1951 code-length alphabet order, stated explicitly to avoid ambiguity.
   const corder=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15];
   const cl=new Array(19).fill(0);for(let i=0;i<hclen;i++)cl[corder[i]]=read(3);
   const ch=huffman(cl),all=[];
   while(all.length<hlit+hdist){
    const s=symbol(ch);
    if(s<=15){all.push(s);continue;}
    let count,value;
    if(s===16){if(!all.length)throw Error("repeat predecessor");count=3+read(2);value=all[all.length-1];}
    else if(s===17){count=3+read(3);value=0;}
    else if(s===18){count=11+read(7);value=0;}
    else throw Error("repeat code");
    if(count>hlit+hdist-all.length)throw Error("repeat length");
    for(let i=0;i<count;i++)all.push(value);
   }
   if(all[256]===0)throw Error("missing end symbol");
   lit=huffman(all.slice(0,hlit));dist=huffman(all.slice(hlit));
  }
  while(true){
   const s=symbol(lit);if(s===256)break;
   if(s<256){if(used>=expectedBytes)throw Error("literal output bound");output[used++]=s;continue;}
   if(s<257||s>285)throw Error("length symbol");
   const li=s-257,len=lb[li]+read(le[li]),di=symbol(dist);
   if(di>29)throw Error("distance symbol");
   const distance=db[di]+read(de[di]);
   if(distance>used||len>expectedBytes-used)throw Error("backreference bound");
   for(let i=0;i<len;i++){output[used]=output[used-distance];used++;}
  }
 }
 if(used!==expectedBytes||(end-pos)+Math.floor(bits/8)!==0)throw Error("inexact deflate completion");
 function u32(p){return (a[p]|(a[p+1]<<8)|(a[p+2]<<16)|(a[p+3]<<24))>>>0;}
 if(u32(end+4)!==(used>>>0))throw Error("gzip ISIZE");
 const crcTable=new Uint32Array(256);
 for(let i=0;i<256;i++){let c=i;for(let j=0;j<8;j++)c=(c&1)?0xedb88320^(c>>>1):c>>>1;crcTable[i]=c>>>0;}
 let crc=0xffffffff;for(const b of output)crc=crcTable[(crc^b)&255]^(crc>>>8);crc=(crc^0xffffffff)>>>0;
 if(crc!==u32(end))throw Error("gzip CRC32");
 return output;
}