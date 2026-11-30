function parseStream(text,H){
 const rows=[];let i=0,bytes=0;
 while(i<text.length){
  const gap=i;while(i<text.length&&/\s/.test(text[i]))i++;
  bytes+=H.utf8(text.slice(gap,i)).length;if(i===text.length)break;
  if(text[i]!=="{")throw Error("non-object stream");
  const start=i,startByte=bytes;let depth=0,str=false,escaped=false,closed=false;
  while(i<text.length){const c=text[i++];
   if(str){if(escaped)escaped=false;else if(c==="\\")escaped=true;else if(c==='"')str=false;}
   else if(c==='"')str=true;else if(c==="{"||c==="[")depth++;else if(c==="}"||c==="]"){depth--;if(depth===0){closed=true;break;}if(depth<0)throw Error("negative depth");}
  }
  if(!closed||str)throw Error("incomplete object");
  const body=text.slice(start,i),n=H.utf8(body).length;
  rows.push({index:rows.length,startByte,endByte:startByte+n,bytes:n,sha256:H.sha256(body),description:JSON.parse(body)});
  bytes+=n;
 }
 if(bytes!==H.utf8(text).length)throw Error("stream whole byte count");return rows;
}