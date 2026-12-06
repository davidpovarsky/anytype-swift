import pathlib,hashlib,json,datetime,resource
P=pathlib.Path
base=P('/Applications/Xcode_27.2.app/Contents/Developer/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.2.sdk')
r={'schema':'pinkha.original-dyld-header-read/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'READ_ONLY_SMALL_SDK_TEXT_ZERO_COMMAND_CHILDREN','files':[]}
for path in [base/'usr/include/mach-o/dyld.h',base/'usr/include/mach-o/dyld_priv.h']:
 try:b=path.read_bytes()
 except FileNotFoundError:r['files'].append({'path':str(path),'present':False});continue
 assert len(b)<256*1024
 lines=b.decode().splitlines();hits=[]
 for i,line in enumerate(lines):
  if '_dyld_shared_cache_contains_path' in line or 'file system' in line or 'filesystem' in line or ('shared cache' in line and 'path' in line):
   hits.append({'line':i+1,'excerpt':'\n'.join(lines[max(0,i-6):min(len(lines),i+9)])})
 r['files'].append({'path':str(path),'present':True,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'excerpts':hits})
r['readerPeakRSS']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
print(json.dumps(r))