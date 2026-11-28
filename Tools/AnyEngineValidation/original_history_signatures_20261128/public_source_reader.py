import os, stat, json, hashlib, time
from pathlib import Path
PINS=json.loads("[{\"path\":\"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/attempt2/source/sync/commonspace/object/tree/objecttree/changebuilder.go\",\"relativePath\":\"commonspace/object/tree/objecttree/changebuilder.go\",\"bytes\":12291,\"sha256\":\"b473107b7a6c514cae9034f4b9593698e312e9c1b553860304a3177f20d8a57b\",\"originalCompilerGraphSelected\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/attempt2/source/sync/commonspace/object/tree/treechangeproto/protos/treechange.proto\",\"relativePath\":\"commonspace/object/tree/treechangeproto/protos/treechange.proto\",\"bytes\":5086,\"sha256\":\"44deb4d3419da6b1b6edc6bb3d461f703695a0705c44bfd92f07927aa55b717c\",\"originalCompilerGraphSelected\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/attempt2/source/sync/util/cidutil/cid.go\",\"relativePath\":\"util/cidutil/cid.go\",\"bytes\":541,\"sha256\":\"f55f72aae92e914672a695d9894edbaa42e9bbfd8cabe390fb321c9991b0d7ec\",\"originalCompilerGraphSelected\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/attempt2/source/sync/util/crypto/decode.go\",\"relativePath\":\"util/crypto/decode.go\",\"bytes\":1458,\"sha256\":\"6e3c2e8172ea8690d33ddb6b6728ebb13defccce3bfdb88b23f65e266d1770eb\",\"originalCompilerGraphSelected\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/attempt2/source/sync/util/crypto/ed25519.go\",\"relativePath\":\"util/crypto/ed25519.go\",\"bytes\":7211,\"sha256\":\"ab36da0ffbfbc31450cbcf52408cb55ee5fb0bc4c97e8bee604ea5b74d70ecfd\",\"originalCompilerGraphSelected\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/attempt2/source/sync/util/crypto/key.go\",\"relativePath\":\"util/crypto/key.go\",\"bytes\":2261,\"sha256\":\"54c38e3337023bfef567f4841b794469a81806a7cf1b1f24d0b263f1cd28adb3\",\"originalCompilerGraphSelected\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/attempt2/source/sync/util/crypto/keystorage.go\",\"relativePath\":\"util/crypto/keystorage.go\",\"bytes\":1022,\"sha256\":\"b1f782b6a0f614ea8a6245522fe57402e2746d58c37604747f931e153b0f58b9\",\"originalCompilerGraphSelected\":true}]")
def ident(s): return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
if os.geteuid()!=0 or os.uname().nodename!='torah-social': raise RuntimeError('host authority')
parents={}
rows=[]
for pin in PINS:
    p=Path(pin['path'])
    for a in reversed(p.parents):
        s=a.lstat()
        if not stat.S_ISDIR(s.st_mode): raise RuntimeError('nonphysical ancestor')
        parents.setdefault(str(a),ident(s)[:5])
    before=p.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size!=pin['bytes']: raise RuntimeError('source shape')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
    try:
        if ident(os.fstat(fd))!=ident(before): raise RuntimeError('source open race')
        b=b''
        while len(b)<=pin['bytes']:
            c=os.read(fd,min(65536,pin['bytes']+1-len(b)))
            if not c: break
            b+=c
        if len(b)!=pin['bytes'] or hashlib.sha256(b).hexdigest()!=pin['sha256']: raise RuntimeError('source exact hash')
        if ident(os.fstat(fd))!=ident(before): raise RuntimeError('source descriptor mutation')
    finally: os.close(fd)
    if ident(p.lstat())!=ident(before): raise RuntimeError('source path mutation')
    rows.append(dict(pin,identity=ident(before),body=b.decode('utf-8')))
for a,v in parents.items():
    if ident(Path(a).lstat())[:5]!=v: raise RuntimeError('ancestor identity mutation')
print(json.dumps({'status':'PASS_READ_ONLY_SEVEN_ORIGINAL_PUBLIC_HISTORY_SOURCES','atUTC':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'sourceBytes':sum(x['bytes'] for x in rows),'originalSyncCommit':'c005bd6cde8d8f8a6007c35f06894f3d89f9f07c','originalProvenanceReceiptSHA256':'356534467b8aa1ebba2a09ae2cdff4275b73fcea8c6792919042ced2a20e7f42','sources':rows,'sourceAndAncestorIdentitiesUnchanged':True,'accountReads':0,'nativeInvocations':0,'compilerInvocations':0,'mutations':0},sort_keys=True))
