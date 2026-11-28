function inflateZlibBase64(encoded, expected) {
    const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    const source=[];let word=0,bits=0;
    for(const c of encoded){if(c==="=")break;const v=alphabet.indexOf(c);if(v<0)throw Error("base64");
        word=(word<<6)|v;bits+=6;if(bits>=8){bits-=8;source.push((word>>bits)&255);}}
    const input=Uint8Array.from(source);
    if(input.length<6||(input[0]&15)!==8||((input[0]<<8)|input[1])%31!==0||(input[1]&32))throw Error("zlib header");
    const out=new Uint8Array(expected);let used=0,pos=16,blocks=0;
    function read(n){if(pos+n>(input.length-4)*8)throw Error("deflate eof");let v=0;
        for(let i=0;i<n;i++,pos++)v|=((input[pos>>3]>>(pos&7))&1)<<i;return v;}
    function table(lengths){const count=new Array(16).fill(0),next=new Array(16).fill(0),tables=Array.from({length:16},()=>new Map());
        for(const n of lengths){if(n<0||n>15)throw Error("code length");if(n)count[n]++;}
        let code=0;for(let n=1;n<=15;n++){code=(code+count[n-1])<<1;next[n]=code;if(code+count[n]>(1<<n))throw Error("oversubscribed");}
        for(let sym=0;sym<lengths.length;sym++){const n=lengths[sym];if(!n)continue;let c=next[n]++,r=0;for(let i=0;i<n;i++){r=(r<<1)|(c&1);c>>=1;}tables[n].set(r,sym);}return tables;}
    function symbol(t){let c=0;for(let n=1;n<=15;n++){c|=read(1)<<(n-1);if(t[n].has(c))return t[n].get(c);}throw Error("bad code");}
    function put(v){if(used>=expected)throw Error("output bound");out[used++]=v;}
    const lens=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
    const lex=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
    const dist=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577];
    const dex=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
    let final=0;
    do{
        if(++blocks>expected+1)throw Error("block bound");final=read(1);const type=read(2);
        if(type===0){pos=(pos+7)&~7;const n=read(16),inv=read(16);if((n^inv)!==65535)throw Error("stored length");for(let i=0;i<n;i++)put(read(8));continue;}
        let lt,dt;
        if(type===1){lt=table(Array.from({length:288},(_,i)=>i<144?8:i<256?9:i<280?7:8));dt=table(new Array(32).fill(5));}
        else if(type===2){const nl=read(5)+257,nd=read(5)+1,nc=read(4)+4;
            const order=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15],cl=new Array(19).fill(0);
            for(let i=0;i<nc;i++)cl[order[i]]=read(3);const ct=table(cl),all=[];
            while(all.length<nl+nd){const s=symbol(ct);if(s<16)all.push(s);else{let n,v=0;if(s===16){if(!all.length)throw Error("repeat initial");n=read(2)+3;v=all[all.length-1];}else if(s===17)n=read(3)+3;else if(s===18)n=read(7)+11;else throw Error("repeat");if(all.length+n>nl+nd)throw Error("repeat overrun");for(let i=0;i<n;i++)all.push(v);}}
            if(!all[256])throw Error("missing eob");lt=table(all.slice(0,nl));dt=table(all.slice(nl));
        }else throw Error("reserved block");
        while(true){const s=symbol(lt);if(s<256){put(s);continue;}if(s===256)break;
            if(s<257||s>285)throw Error("length symbol");const n=lens[s-257]+read(lex[s-257]),d=symbol(dt);
            if(d>29)throw Error("distance symbol");const back=dist[d]+read(dex[d]);if(back>used)throw Error("distance before start");
            for(let i=0;i<n;i++)put(out[used-back]);}
    }while(!final);
    if(used!==expected)throw Error("output size");let a=1,b=0;for(const v of out){a=(a+v)%65521;b=(b+a)%65521;}
    const i=input.length-4,actual=(((b<<16)|a)>>>0),wanted=(((input[i]<<24)|(input[i+1]<<16)|(input[i+2]<<8)|input[i+3])>>>0);
    if(actual!==wanted)throw Error("adler");
    return decodeURIComponent(Array.from(out,v=>"%"+v.toString(16).padStart(2,"0")).join(""));
}