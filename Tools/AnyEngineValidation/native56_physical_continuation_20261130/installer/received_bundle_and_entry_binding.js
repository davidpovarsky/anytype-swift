(function () {
"use strict";
const H = (function makeReceivedHashTools() {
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
)();
const FIXED = [{"path":"metadata-controller.py","pin":{"bytes":56178,"gitBlob":"414321c9d11dbbdc47edf64b8d0edfdb32eeae88","sha256":"2841aad13d6aa736a38c5e7d3b98a0284de020ca39de1fd2535acdbd588dc015"}},{"path":"metadata-packet.json","pin":{"bytes":2090781,"gitBlob":"bfe9b60edd9a0e97d907f3ec721b248318488b07","sha256":"06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a"}},{"path":"metadata-qualification.json","pin":{"bytes":148221,"gitBlob":"6ea1e2cf905b74d073972fe012d430d451fa95c1","sha256":"a38f7afe701dd477f71da9f1a4f2a4f469bbac6e9a025c2ab4a838c57355de76"}},{"path":"models/any/model.json.part000.txt","pin":{"bytes":262144,"gitBlob":"58f057e38bb8a77aa27d632f06f88b19caa47372","sha256":"b024700133122a1a3133ec4b80a5e9aa6c1e4f8e065c0011b04b5f18af72c21e"}},{"path":"models/any/model.json.part001.txt","pin":{"bytes":262144,"gitBlob":"f505a8a5b746f50db7f6c3838708ed13ee830848","sha256":"e01cc73a0c0dde2efc1e292017f6dcb2db9cea8e85d8f5a31b3b749bc16d6d57"}},{"path":"models/any/model.json.part002.txt","pin":{"bytes":262144,"gitBlob":"578ae75772d181ebb0d9b49a9d918d20276ff58c","sha256":"5797c7efbe2865966f0be112e856ea287ee57596bab9600696ae9bb686b49be0"}},{"path":"models/any/model.json.part003.txt","pin":{"bytes":262144,"gitBlob":"0fbd4df9abd33c028ce719c928440b2daea0af91","sha256":"6b144241de2621462e655940524d31ab95535549500d31aacbd956bf9f1cbfaf"}},{"path":"models/any/model.json.part004.txt","pin":{"bytes":262144,"gitBlob":"07f33b61fb1340bec630d0c84772c3ea967a1da4","sha256":"929ede33a19c9b593db4ed296eab23179759e56d35f554956a0c2e9c22625975"}},{"path":"models/any/model.json.part005.txt","pin":{"bytes":262144,"gitBlob":"745254f830e23b0ed6bbe00943f756435a094d54","sha256":"c5f36f086ccdc8ab16fef980461bf92421a762d876d233ab14e7411d310d2646"}},{"path":"models/any/model.json.part006.txt","pin":{"bytes":262144,"gitBlob":"0eed96740fbc9260d8a01bdaceba11dac1706904","sha256":"52eb9810aae872aaa7e3c29633c2d49531b9ac2845214c8a01f9759e7017e233"}},{"path":"models/any/model.json.part007.txt","pin":{"bytes":262144,"gitBlob":"e1802b8ca3e13525638a1a06c87c18acc50490e4","sha256":"dc8dd141ab5325c9cc70b90f1e4c95767669944739345633a72ed3c01a25c0f1"}},{"path":"models/any/model.json.part008.txt","pin":{"bytes":262144,"gitBlob":"f57d8a4bb2fff5aefb9ebf62808b68afadca3b14","sha256":"5823ed970c9f90585b433f233c1085f4a71edd9a8a4a5a6688891db940f07869"}},{"path":"models/any/model.json.part009.txt","pin":{"bytes":262144,"gitBlob":"bea2b980631d86343a295a2f20764a6f1199dc39","sha256":"d6b380a46606b19abbd0da784359bee09abab6b5bbe7454ce8a3ff8ad3ac1d74"}},{"path":"models/any/model.json.part010.txt","pin":{"bytes":262144,"gitBlob":"d82593b274919c294a11b921a92f1106c462bea1","sha256":"0dc167b46022f8ed58df4ea35efaae733cf1428f2e287c60af8aea8031366140"}},{"path":"models/any/model.json.part011.txt","pin":{"bytes":262144,"gitBlob":"a3c9934bbe7833f246824e49af7081db0913b908","sha256":"87a800ac2030cb0fc3c43d2c2e2f662142c39036ff891a5682bf9372270ae1fd"}},{"path":"models/any/model.json.part012.txt","pin":{"bytes":262144,"gitBlob":"46c4b26a25b35078b76079543ae9a663e88222e7","sha256":"536d37bff3f17e074e8f4986c6b8698dfbd0938786955adbc71e432757e9568a"}},{"path":"models/any/model.json.part013.txt","pin":{"bytes":262144,"gitBlob":"9862d34af7a0fad6d12909421bf42edf4f58b524","sha256":"2ba68ffae1f85c3345ffcee1aad07b2591c504f7628364b581141bcff0698666"}},{"path":"models/any/model.json.part014.txt","pin":{"bytes":262144,"gitBlob":"b92417c072328af757a4d9402526ba9e7edeb852","sha256":"726f264d7e6557fb796f5d9147e5ca971ead72a3fa536fc90db7fb73b6aeebc6"}},{"path":"models/any/model.json.part015.txt","pin":{"bytes":262144,"gitBlob":"6e66eb2b3f3e4a88323fc0f13558b0af62b32f91","sha256":"dbb338480fd5d46034fb395ce74d228330824cd81200922068621c17c429b210"}},{"path":"models/any/model.json.part016.txt","pin":{"bytes":262144,"gitBlob":"20168d1b2ad8946d458fbd56f57a0df8cc4a43d5","sha256":"da38a2aa0e44f00ac2d65182bf4edce70f67721439b72c80e786cda1285e0d39"}},{"path":"models/any/model.json.part017.txt","pin":{"bytes":262144,"gitBlob":"51b0a51014155eb92af580e857bb23dc1716a227","sha256":"14b8c4a2f097861f5f834bf7e82d73a8925bac6ef38b1f5f47b7ad3e7417b61a"}},{"path":"models/any/model.json.part018.txt","pin":{"bytes":262144,"gitBlob":"8e4a640f7254bc6024eabfcb34d73ee874847732","sha256":"a14169866a94c456d329f27491133c83a0b225150dde822f001f9ca1483066a2"}},{"path":"models/any/model.json.part019.txt","pin":{"bytes":262144,"gitBlob":"24747049331d39b09dfdfb2034ad7042f96305dc","sha256":"dff749e7360acb490ce4e3e2384aa2e28b823f3fc53978e92f26eea62e058a9b"}},{"path":"models/any/model.json.part020.txt","pin":{"bytes":262144,"gitBlob":"d36befab3028935f05448d45a8b05bd78d24475e","sha256":"af5edfc52c4196654001d8a8dabebe98b8bb2acfc86727e2cdca6727c66909b7"}},{"path":"models/any/model.json.part021.txt","pin":{"bytes":262144,"gitBlob":"ac704df69e19576d0b533c14c3093cb800d05199","sha256":"57f21f9793d200004b7210dda481803a484e5fa4aebbee37352066ea01fe9f04"}},{"path":"models/any/model.json.part022.txt","pin":{"bytes":262144,"gitBlob":"bc4f4d936fe195616d423290751207f05e078d7d","sha256":"123330247f8464beaefa3616cf0236234e49ae35bc1eca7df92d9049f45e622d"}},{"path":"models/any/model.json.part023.txt","pin":{"bytes":262144,"gitBlob":"624212374b28ed6a72d8c767f4a03aa2b4f94984","sha256":"0aa31b92d9d9527ea447152f6c2000be37e8a641b1cfd4b0f8440396655a17f3"}},{"path":"models/any/model.json.part024.txt","pin":{"bytes":187521,"gitBlob":"3a6c065238a720ae449273756f8438cc9b673614","sha256":"722fd6e022744134f9c5ce03abd9518e6082c53569f9dcd4aa654453aacfafcd"}},{"path":"models/manifest.json","pin":{"bytes":43988,"gitBlob":"212e0110490687a47401c2b389b49827e166eb3c","sha256":"f1a6f35179920c876c9112b8e14ab1ca6099beedeb72d9c041959411623cfca8"}},{"path":"models/sdk/model.json.part000.txt","pin":{"bytes":262144,"gitBlob":"d1385ef2ff3b0ec4e9c77ee817d64318ca4b4777","sha256":"40433ae09966c41671f8e9a6093a6c8a314bff84bc45a2c8585f729698b7e343"}},{"path":"models/sdk/model.json.part001.txt","pin":{"bytes":262144,"gitBlob":"0db058fbcece220988fdc74a8ade21032aa7a03a","sha256":"4692ad41dfcdd54044a1de7eb445424c33d7615680f9631395f032bf13e5ed78"}},{"path":"models/sdk/model.json.part002.txt","pin":{"bytes":262144,"gitBlob":"8bc93c326e2bc3e7c2a35b02af52bb42cb6907e6","sha256":"cc5e9af2f4008133ede3bd14e769f681bf4996ac3799748bf3be7321b2af4ecb"}},{"path":"models/sdk/model.json.part003.txt","pin":{"bytes":262144,"gitBlob":"5d5f7eb6fea0583cf3071d3e94c4ec2d502fe1ae","sha256":"b95afd3dbd890ab75374b4fdc67a467910fdb0b320895dbfc22d9e676c6e2cc9"}},{"path":"models/sdk/model.json.part004.txt","pin":{"bytes":262144,"gitBlob":"59d91572a5100005dcc1036391fda2a613881f12","sha256":"55cd901eaaadfc0647bba37db1a037095d81c90344cee81a952cd53af3a87076"}},{"path":"models/sdk/model.json.part005.txt","pin":{"bytes":262144,"gitBlob":"7cefa173b50983f4b6e5fc8a6e9bb6e00e6b5bd7","sha256":"51e213f2fc764f6747450f272168ac5c36d2f538fa3605f99ecff12df98e830b"}},{"path":"models/sdk/model.json.part006.txt","pin":{"bytes":262144,"gitBlob":"27834b364e01abaa9f38a3ea95dcc618da507f46","sha256":"68a51fd85d23240e2b634512cc0d1d1886a028b5de964019eabf644dc95807c8"}},{"path":"models/sdk/model.json.part007.txt","pin":{"bytes":262144,"gitBlob":"89022e43ed5ce2c164d554472fd827f10f7bff77","sha256":"4662291b58dda64957228d42c6d0d3219c910706bb9607681c08a0eb9ec6f544"}},{"path":"models/sdk/model.json.part008.txt","pin":{"bytes":262144,"gitBlob":"d0271837d3a806180d8fee7f11419c11726896bb","sha256":"f797179cb4980e56806e95de768ec558e268d9ca131387b7a024b3dc186d19a6"}},{"path":"models/sdk/model.json.part009.txt","pin":{"bytes":262144,"gitBlob":"5f7adef40558ea78017671c185c8d188274aac2c","sha256":"1d9eab44f6dd40118107f4f26533d45955adebac0893618068dca2cd1c50d30c"}},{"path":"models/sdk/model.json.part010.txt","pin":{"bytes":262144,"gitBlob":"92f3f354692414ad616a47a14379ea9a702a8a37","sha256":"fc46fc5a8a884538dbe54f249804a07870942f87c7247ef6b34b328a2ca22680"}},{"path":"models/sdk/model.json.part011.txt","pin":{"bytes":262144,"gitBlob":"6df9154a003b29cce95b8d91701f28d3d223ca35","sha256":"5f5c3337aa346ec64177b497c9e41a12cabb2bb8f497dba99b3b26b8565bf4fc"}},{"path":"models/sdk/model.json.part012.txt","pin":{"bytes":262144,"gitBlob":"03d3f3976449f2e52d4cdb2ea086852ffa4b43bf","sha256":"0935d311833ca7428bab7bb616545b53bf24723f2f0c797c106bb17aae9adbb8"}},{"path":"models/sdk/model.json.part013.txt","pin":{"bytes":262144,"gitBlob":"86f74813aceede64db49c5d60753421cd47bca19","sha256":"dc52c63ff8c143d31a9fb1dd7f39cae4b4fae8c7a357dcbbbec44495b62a24e2"}},{"path":"models/sdk/model.json.part014.txt","pin":{"bytes":262144,"gitBlob":"4b05a1e8ca2346a7ea124f1ae28d8eeadb4a6ca1","sha256":"e7b1e73b30c088cb0583f49b3ec70ef76b1dcde4d5908e6244d16f1fa13753c5"}},{"path":"models/sdk/model.json.part015.txt","pin":{"bytes":262144,"gitBlob":"a0610dcc0e7244c29e0ae57eeecbfb9e296a2cf9","sha256":"a6e37b183945c3b66357b308333b757b8eb2810ff3813b353e8f57abcc1fdf3e"}},{"path":"models/sdk/model.json.part016.txt","pin":{"bytes":101091,"gitBlob":"ea51a91f8e0d6ceaef8c3ffd51be4d1d24e8e292","sha256":"bdeac4fe3b56dbc817ed7926feb6d7ab92839ec7102ab3428b78f56204c8b85b"}},{"path":"native56_build_audit.py","pin":{"bytes":69815,"gitBlob":"5ca53715507868540f9f4f97d9388c500e3b2f21","sha256":"a47258c21eb4f5cbcb7f17357dc731dfe82287de0016eb7a689c8ff80a6c71c5"}},{"path":"native56_current_cgo.py","pin":{"bytes":62102,"gitBlob":"f73de7ad29756611947ce63a0df9276279c3a302","sha256":"1c81f572a0489707b90449020030221c6232d945b31466f0d2e081f6f2d01a2c"}},{"path":"native56_entry.py","pin":{"bytes":47065,"gitBlob":"dbdcd538a06729dafd6ca74d645f73b1dad2cffd","sha256":"16e010af5d414322a53bcbc60cd0cbbb33b3be5bc0ff8c63f739b8b19fb54a47"}},{"path":"native56_event_ledger.py","pin":{"bytes":33604,"gitBlob":"5898454b195e54d1a73135677de641c4704c1a61","sha256":"9ad5add0c8db650dcd1a592740f154b45bc5c00a086577f17f29d14f31756edb"}},{"path":"native56_f9.py","pin":{"bytes":9527,"gitBlob":"e2155f395e5839ba0f8ed41e1057b9a228415f2c","sha256":"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56"}},{"path":"native56_generated_main.py","pin":{"bytes":25558,"gitBlob":"576cc4f51f599af56c7450a877fc40454aca6272","sha256":"090db43cc43c136ba9b31b1011ecebdae6cffc9253e526ada6448467fd383251"}},{"path":"native56_gnu8_observation.py","pin":{"bytes":82285,"gitBlob":"5dd382c5e3fe755847babc5703f64d70ed2c068a","sha256":"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816"}},{"path":"native56_loopback_only.py","pin":{"bytes":36759,"gitBlob":"f85bdf2f1166488a48a21e61bf50193a51ee87fe","sha256":"771781166fa9a4be787043f5452f0fdb76db373211e6eb521c76fefb28bf590a"}},{"path":"native56_loopback_qualifier.py","pin":{"bytes":37568,"gitBlob":"ad37c552bd711fbfc875c3ba21a2aabbfe6c5f04","sha256":"d12dd6be1f0f62d975d42f91747599c7a91054ea311070d368b35285761052d6"}},{"path":"native56_models.py","pin":{"bytes":58639,"gitBlob":"bbfd6168f044d865e7150718ee08b86d91f118f2","sha256":"272a5a237ca99a22d3812f46b5dfdb51c7a00f02b5098d94934b776e1d458ca3"}},{"path":"native56_mount_view.py","pin":{"bytes":55860,"gitBlob":"3fc57379e74400127a243f55227a1e3d042be5c5","sha256":"2ccc54d6b26d95dbeb8fe265b4544f151fc845ae3929f3e731fe90ad1a646cdc"}},{"path":"native56_osuser_adapter.py","pin":{"bytes":26531,"gitBlob":"cdd1e50ab95cf149c22fba26b8d8e9be105aae68","sha256":"ff76f97d68f531237fa985af6cb53f27444a3349ffefe3a68e08dbd1ce0b2adf"}},{"path":"native56_osuser_collector.py","pin":{"bytes":10378,"gitBlob":"6e56d8a4824b84cb8947411c0e11b9009b629ee2","sha256":"6d36bc2e8b917adcfbc3dde8e6f33767b2eec3670fd14206e3d66969000a8cfe"}},{"path":"native56_osuser_feeder.py","pin":{"bytes":120867,"gitBlob":"71326fa243acd53e4dd8da0581ccc97291874156","sha256":"d900323c1a914c3a26c661f225e66b8f1b3febfbbeb96698a0243209f62dfa00"}},{"path":"native56_osuser_inputs.py","pin":{"bytes":40147,"gitBlob":"d0e742898fc575de135ae0edd3b05938f90b3ee7","sha256":"5f8c3b0cf000e8598977dd3b4350540d83162f3d2b89e038585ed4186fa1769e"}},{"path":"native56_osuser_original_qualifier.py","pin":{"bytes":50550,"gitBlob":"a387c98b75c732a0f119aaf37544a4664f0b0964","sha256":"973fb0deec6b09cf8826a2fc7cff9d22c4d5f0655da20fcdeac519457eff01e9"}},{"path":"native56_owned_files.py","pin":{"bytes":28409,"gitBlob":"730cd446001354d6d202081e190e79c2aef2961d","sha256":"802e9ade666ff8e4659dae83d023ab09f7b28b72c81833ae227b519bb7fb0789"}},{"path":"native56_owner.py","pin":{"bytes":110213,"gitBlob":"13f37cf2e2ac07836f83b76b5a063e5c6a342b7d","sha256":"3695f97694a697a62f33db1cd5a47778e06f29310e7304eb7c41aa0a9b89df96"}},{"path":"native56_public_inputs.py","pin":{"bytes":60503,"gitBlob":"68958fc92225f3a15a65c68042abbff8ae6c601e","sha256":"ceeadaccff68bcde7d6ceeab1808a21046ffb9f0c45948de2e2f211e19e54567"}},{"path":"native56_release.py","pin":{"bytes":29068,"gitBlob":"0bf7b2b14ee4a2816a08d79848511602793a328f","sha256":"c57d37febde29593f0bf0c6e2d262c8309fa71cfcb7c286b3c971e9c32ad5855"}},{"path":"native56_resources.py","pin":{"bytes":64566,"gitBlob":"448c8e9c85a91b7527c7cfa01dd07ac5831524d1","sha256":"c5f4356d2427b662464f88d1cf97404dae451d09ec6ee040b25b07f314146edb"}},{"path":"native56_sequence.py","pin":{"bytes":33490,"gitBlob":"583a7f6e7b7ba036e3c7d6292e2921f950d536c5","sha256":"e6fdddc11174238d0e54424699301615a2ec14df85000a806c78f50d65ca1065"}},{"path":"native56_source.py","pin":{"bytes":31262,"gitBlob":"7a0a3c5ca706cf485c16715a4169426786ece5fc","sha256":"360e9c014b237495f363851008a1b2ab14cd08ca6302280e2642b735d57f14a8"}},{"path":"original-source-map.json","pin":{"bytes":369957,"gitBlob":"1bb7c086f3d28a8e7c2aedee26656a2ba40b71b3","sha256":"3552d6f65350c1eba2e9763c7f9a9daa64ada0335f64020ad585fff4a0e286e4"}},{"path":"osuser-packet.json","pin":{"bytes":37630,"gitBlob":"ef82f7002839ca84a3e958e465fb3037b477e702","sha256":"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5"}},{"path":"public-inputs.json","pin":{"bytes":2232148,"gitBlob":"b55215fc297241f59584bda79b8faa07367fcaa8","sha256":"88ebd14d75d25e17884f9a3c7ead3f05f2fcb73cf572b0e04e367f23591731b5"}},{"path":"retained-public-inputs.json","pin":{"bytes":1531070,"gitBlob":"c73e6df109016feb36308aba87b7f3a06f7ccb5a","sha256":"cddcffcdb4186a791a54a2f69a2c64affc6a888aa67a59c90591e071d787f004"}},{"path":"sdk-source-map.json","pin":{"bytes":166640,"gitBlob":"c8ef22cd5cb1774a1ae4e7ffdcd933381afb3e95","sha256":"9f3915e3d8d8c48dba82d518883126b5ecbdca6200ab0622ae10f8fcfa40442f"}},{"path":"shared-gnu-packet.json","pin":{"bytes":152926,"gitBlob":"3ae427536cdb2de7d72bde27047cfb2973c958e3","sha256":"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1"}},{"path":"source-map.json","pin":{"bytes":398558,"gitBlob":"6a105138f1d6167b06f8bc6fc726205a059dbd98","sha256":"42a84362fc5cbc9dac3ce4862c0df8d2774215a5835657d854e187ba927e0d16"}}];
const INSTALLER = {"bytes":58473,"gitBlob":"b42d15de2eeaf40f467180be24d9d8877551e4c9","sha256":"0f4e4fbd627e83e5918011408cc1a49ee97291514dd82863a87cf4c5e0d50d3e"};
const PREP = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-preparation1";
const SOURCE_PATH = "/var/lib/sentinelx/uploads/pinkha-w1-native56-controls-20261130-transfer1/install_native56_controls.py";
const BUNDLE_PATH = "/var/lib/sentinelx/uploads/pinkha-w1-native56-controls-20261130-transfer1/native56-controls.bundle";
const MAGIC = "pinkha-native56-control-bundle-v1\n";
const DIRS = [".", "models", "models/any", "models/sdk"];
const ANCESTORS = ["/", "/mnt", "/mnt/development", "/mnt/development/projects",
                  "/mnt/development/projects/evidence"];
function need(ok, message) { if (!ok) throw new Error("Native56 received bundle/binding: " + message); }
function own(x) { return JSON.parse(JSON.stringify(x)); }
function canonical(x, depth = 0) {
  need(depth <= 48, "bounded JSON depth");
  if (x === null || typeof x === "boolean") return JSON.stringify(x);
  if (typeof x === "number") { need(Number.isSafeInteger(x), "only exact safe integer document scalars"); return JSON.stringify(x); }
  if (typeof x === "string") { need([...x].every(c => c.codePointAt(0) < 128), "literal ASCII JSON data"); return JSON.stringify(x); }
  if (Array.isArray(x)) { need(x.length <= 4096, "bounded declaration list"); return "[" + x.map(v => canonical(v, depth + 1)).join(",") + "]"; }
  need(x && Object.getPrototypeOf(x) === Object.prototype && Object.keys(x).length <= 4096, "plain finite JSON object");
  return "{" + Object.keys(x).sort().map(k => canonical(k, depth + 1) + ":" + canonical(x[k], depth + 1)).join(",") + "}";
}
function keys(x, expected) {
  need(x && !Array.isArray(x) && typeof x === "object" &&
       Object.keys(x).sort().join("\0") === [...expected].sort().join("\0"), "closed object fields");
}
function bytes(x, cap) {
  let value;
  if (typeof x === "string") value = new Uint8Array(H.utf8(x));
  else if (x instanceof Uint8Array) value = new Uint8Array(x);
  else { need(Array.isArray(x) && x.every(v => Number.isInteger(v) && v >= 0 && v <= 255), "literal byte array"); value = new Uint8Array(x); }
  need(value.length > 0 && value.length <= cap, "whole bounded bytes");
  return value;
}
function pin(raw) { return {gitBlob:H.gitBlobSHA(raw),bytes:raw.length,sha256:H.sha256(raw)}; }
function declaredPin(x, cap) {
  keys(x, ["gitBlob", "bytes", "sha256"]);
  need(/^[0-9a-f]{40}$/.test(x.gitBlob) && /^[0-9a-f]{64}$/.test(x.sha256) &&
       Number.isSafeInteger(x.bytes) && x.bytes > 0 && x.bytes <= cap, "complete exact pin");
  return own(x);
}
function document(raw, cap) {
  const b = bytes(raw, cap);
  need(b.every(v => v < 128), "canonical ASCII prerequisite document");
  const text = H.utf8decode(b), value = JSON.parse(text);
  need(canonical(value) + "\n" === text, "whole duplicate-free canonical document with one LF");
  return {raw:b, value, pin:pin(b)};
}
function full11(row) {
  need(Array.isArray(row) && row.length === 11 && row.every(v =>
       typeof v === "string" && /^(0|[1-9][0-9]{0,29})$/.test(v)), "actual exact eleven decimal-string fields");
  return [...row];
}
async function assemble(readFixed, invocationRaw, releaseRaw) {
  need(typeof readFixed === "function", "explicit received-Git-body callback only");
  need(FIXED.length === 76 && FIXED.reduce((s, x) => s + x.pin.bytes, 0) === 19127235,
       "exact fixed76 input inventory");
  const invocation = document(invocationRaw, 8388608), release = document(releaseRaw, 8388608);
  keys(invocation.value, ["schema", "GNU8", "nativeSwiftInputs", "rootOwnershipRelease"]);
  need(invocation.value.schema === "pinkha-native56-runtime-prerequisites-v1" &&
       canonical(invocation.value.rootOwnershipRelease) === canonical({
          path:PREP + "/root-cache-release.json",pin:release.pin}), "exact actual Root-release body binding");
  need(release.value.schema === "pinkha-native56-root-cache-ownership-release-v1" &&
       canonical(release.value.ownerSource) === canonical(FIXED.find(x => x.path === "native56_owner.py").pin),
       "actual release is for this frozen owner; runtime authority remains external");
  const dynamic = [{path:"invocation.json",pin:invocation.pin},
                   {path:"root-cache-release.json",pin:release.pin}];
  const declarations = [...FIXED, ...dynamic].map(own).sort((a,b) => a.path < b.path ? -1 : a.path > b.path ? 1 : 0);
  const chunks = [];
  for (const row of declarations) {
    let raw;
    if (row.path === "invocation.json") raw = invocation.raw;
    else if (row.path === "root-cache-release.json") raw = release.raw;
    else raw = bytes(await readFixed(own(row)), 8388608);
    need(canonical(pin(raw)) === canonical(row.pin), "whole received original matches every declaration: " + row.path);
    chunks.push(raw);
  }
  const header = {schema:"pinkha-native56-control-bundle-v1",files:declarations,
                  payloadBytes:declarations.reduce((s,x) => s + x.pin.bytes,0)};
  const headerRaw = new Uint8Array(H.utf8(canonical(header)));
  need(headerRaw.length <= 65536, "header cap");
  const prefix = new Uint8Array(H.utf8(MAGIC + String(headerRaw.length).padStart(8,"0") + "\n"));
  const size = prefix.length + headerRaw.length + header.payloadBytes;
  need(size <= 41943040, "complete raw bundle ceiling");
  const bundle = new Uint8Array(size);
  let position = 0;
  for (const raw of [prefix,headerRaw,...chunks]) { bundle.set(raw,position); position += raw.length; }
  need(position === size, "complete exact concatenation");
  return {bundle,pin:pin(bundle),header:own(header),headerPin:pin(headerRaw),dynamicFiles:own(dynamic),
          source:{path:SOURCE_PATH,pin:own(INSTALLER)},bundlePath:BUNDLE_PATH,
          sourceOnlyAssembly:true,hostIO:false,runtimeAdmission:false};
}
function bindEntry(installedStdoutRaw, originalInstallation) {
  const raw = bytes(installedStdoutRaw,98304);
  keys(originalInstallation, ["installerSource","originalProvider","originalStdout","rootQualification"]);
  for (const x of Object.values(originalInstallation)) declaredPin(x,67108864);
  need(canonical(originalInstallation.installerSource) === canonical(INSTALLER) &&
       canonical(originalInstallation.originalStdout) === canonical(pin(raw)),
       "exact current installer and complete original installed stdout");
  const text = H.utf8decode(raw), result = JSON.parse(text);
  const elapsed = [...text.matchAll(/"elapsedSeconds":(-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)(?=[,}])/g)];
  need(elapsed.length === 1 && Number.isFinite(result.elapsedSeconds) &&
       result.elapsedSeconds >= 0 && result.elapsedSeconds < 35 &&
       Number(elapsed[0][1]) === result.elapsedSeconds, "one exact original finite elapsed token");
  const representation = own(result);
  representation.elapsedSeconds = "__actual_installer_elapsed_token__";
  const serialized = canonical(representation).replace(
      '"elapsedSeconds":"__actual_installer_elapsed_token__"', '"elapsedSeconds":' + elapsed[0][1]);
  need((serialized === text || serialized + "\n" === text) &&
       result.schema === "pinkha-native56-controls-installation-original-stdout-v1" &&
       result.status === "INSTALLED_ORIGINAL_PROVIDER_QUALIFICATION_REQUIRED" &&
       canonical(result.source) === canonical(INSTALLER) && result.preparation === PREP,
       "one complete positive installer representation");
  // The original provider exit, original dispatch body and opaque Root
  // qualification are independently checked by Root before this composition.
  need(result.custody && result.custody.allClosed === true && result.custody.failed === false &&
       result.custody.liveRecords.length === 0 && result.custody.scanner === null &&
       result.custody.closeErrors.length === 0 && result.wholeInstalledReadbacks === 78 &&
       result.fileCount === 78 && result.fixedSourceFiles === 76 && result.dynamicPrerequisiteFiles === 2 &&
       result.completeFirstPassBeforeCreation === true && result.runtimeAdmission === false &&
       result.ownerExecutions === 0 && result.children === 0 && result.GoQueries === 0 && result.testEvents === 0,
       "positive source/readback/closure fields required for binding composition");
  need(Array.isArray(result.bundlePasses) && result.bundlePasses.length === 2 &&
       result.bundlePasses.every(x => x.completeEOF === true &&
           canonical(x.pin) === canonical(result.bundle)), "both whole identical original bundle passes");
  const expected = new Map(FIXED.map(x => [x.path,x.pin]));
  const allNames = [...expected.keys(),"invocation.json","root-cache-release.json"].sort();
  need(Array.isArray(result.files) && result.files.length === 78 &&
       canonical(result.files.map(x=>x.path)) === canonical(allNames), "all and only the fixed78 installed files");
  for (const row of result.files) {
    keys(row,["path","pin","metadata11"]);
    declaredPin(row.pin, row.path === "native56_entry.py" ? 131072 : 8388608);
    if (expected.has(row.path)) need(canonical(row.pin) === canonical(expected.get(row.path)), "fixed whole installed pin");
    const m=full11(row.metadata11);
    need(m[0] === "2064" && canonical(m.slice(2,7)) === canonical(["33152","0","0","1",String(row.pin.bytes)]),
         "actual private single-link output full11");
  }
  keys(result.directories, DIRS);
  for (const row of Object.values(result.directories)) {
    const m=full11(row); need(m[0] === "2064" && canonical(m.slice(2,5)) === canonical(["16832","0","0"]),
                              "actual private installed directory full11");
  }
  need(canonical(result.directoryMembership) === canonical({".":36,models:3,"models/any":25,"models/sdk":17}),
       "complete exact four-directory membership");
  need(Array.isArray(result.entryAncestors) && result.entryAncestors.length === 5 &&
       canonical(result.entryAncestors.map(x=>x.path)) === canonical(ANCESTORS), "five exact entry ancestors");
  for (const row of result.entryAncestors) {
    keys(row,["path","owner5"]); need(Array.isArray(row.owner5) && row.owner5.length === 5 &&
       row.owner5.every(x=>typeof x==="string" && /^(0|[1-9][0-9]{0,29})$/.test(x)), "actual ancestor owner5");
  }
  const binding={schema:"pinkha-native56-genuine-installation-entry-binding-v1",
    originalInstallation:own(originalInstallation),ancestors:own(result.entryAncestors),
    directories:own(result.directories),files:own(result.files)};
  const bindingText=canonical(binding), bindingBytes=new Uint8Array(H.utf8(bindingText));
  need(bindingBytes.length<=65536, "fixed entry's whole argument cap");
  return {bindingRaw:bindingText,bindingPin:pin(bindingBytes),
    originalStdout:pin(raw),externalOriginalProviderAndRootQualificationStillRequired:true,
    standaloneRuntimeAcceptance:false};
}
return Object.freeze({assemble,bindEntry});
})