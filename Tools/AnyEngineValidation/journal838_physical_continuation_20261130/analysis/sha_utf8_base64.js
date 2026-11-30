function makeReceivedHashTools() {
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
