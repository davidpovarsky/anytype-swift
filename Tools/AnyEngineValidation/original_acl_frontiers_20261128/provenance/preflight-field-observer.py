#!/usr/bin/env python3
"""Add original root-ACL authority and stored-tree frontier proof; reuse315 CID/161 signatures."""
import os,sys,stat,json,hashlib,base64,time,resource,signal,copy
from pathlib import Path
sys.dont_write_bytecode=True
START=time.monotonic(); DEADLINE=START+60
OUT=Path('/mnt/development/projects/evidence/pinkha-w1-original-acl-frontiers-20261128-attempt1')
BUNDLE=Path('/mnt/development/projects/evidence/migration-final-20261125/native-head-census/original-source-recovery/original156/bundle')
SYNC=Path('/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/attempt2/source/sync')
ORIGINAL_SYNC='c005bd6cde8d8f8a6007c35f06894f3d89f9f07c'
ORIGINAL_ROOT='/mnt/development/projects/worktrees/any-sync-loaded-account-witness-20261123/'
SOURCES=json.loads("[{\"relativePath\":\"commonspace/object/tree/objecttree/changebuilder.go\",\"bytes\":12291,\"sha256\":\"b473107b7a6c514cae9034f4b9593698e312e9c1b553860304a3177f20d8a57b\"},{\"relativePath\":\"commonspace/object/tree/treechangeproto/protos/treechange.proto\",\"bytes\":5086,\"sha256\":\"44deb4d3419da6b1b6edc6bb3d461f703695a0705c44bfd92f07927aa55b717c\"},{\"relativePath\":\"util/cidutil/cid.go\",\"bytes\":541,\"sha256\":\"f55f72aae92e914672a695d9894edbaa42e9bbfd8cabe390fb321c9991b0d7ec\"},{\"relativePath\":\"util/crypto/decode.go\",\"bytes\":1458,\"sha256\":\"6e3c2e8172ea8690d33ddb6b6728ebb13defccce3bfdb88b23f65e266d1770eb\"},{\"relativePath\":\"util/crypto/ed25519.go\",\"bytes\":7211,\"sha256\":\"ab36da0ffbfbc31450cbcf52408cb55ee5fb0bc4c97e8bee604ea5b74d70ecfd\"},{\"relativePath\":\"util/crypto/key.go\",\"bytes\":2261,\"sha256\":\"54c38e3337023bfef567f4841b794469a81806a7cf1b1f24d0b263f1cd28adb3\"},{\"relativePath\":\"util/crypto/keystorage.go\",\"bytes\":1022,\"sha256\":\"b1f782b6a0f614ea8a6245522fe57402e2746d58c37604747f931e153b0f58b9\"},{\"relativePath\":\"util/crypto/cryptoproto/crypto.pb.go\",\"bytes\":5009,\"sha256\":\"0646f73d93f96515b10299f7feb7b5ba43d5d015b55f9ac63979b95793bfbcc4\"},{\"relativePath\":\"util/crypto/cryptoproto/crypto_vtproto.pb.go\",\"bytes\":3987,\"sha256\":\"23a6a8f53e82456e0a3264bb30808649a5a140c16c2adc7b6c6062ad6bafc9cd\"},{\"relativePath\":\"commonspace/object/acl/list/storage.go\",\"bytes\":7333,\"sha256\":\"99a45d282bed2fb5c6f817f350f4e31f20f2b7246c7846835c20b2b8282a32ef\"},{\"relativePath\":\"commonspace/object/acl/list/aclrecordbuilder.go\",\"bytes\":39667,\"sha256\":\"e8ba4a5b35427a4aee24c099cbb814b6dcfdd41e7ba5aa4479b48148f3f5c98b\"},{\"relativePath\":\"commonspace/object/acl/list/aclstate.go\",\"bytes\":35836,\"sha256\":\"6d68659ebb05e49fa851b015d30efe53ef31fe52501350b86bff398ad5f846de\"},{\"relativePath\":\"commonspace/object/acl/list/validator.go\",\"bytes\":20656,\"sha256\":\"1a5240567026c3a55f62652cb812e3fc17c7a2081d0f1ddcc9afd6c5d8dafd75\"},{\"relativePath\":\"commonspace/object/acl/recordverifier/recordverifier.go\",\"bytes\":1592,\"sha256\":\"80dae314e4d130d6fc28fd833cdaf31d69ae8179077ef2db7721010c466b944a\"},{\"relativePath\":\"commonspace/spacestorage/spacestorage.go\",\"bytes\":7098,\"sha256\":\"497140b1291e08d06c7a60c0962a1d07c81a1bbc1dabf52908f49185391928e1\"},{\"relativePath\":\"commonspace/object/tree/objecttree/objecttreevalidator.go\",\"bytes\":8732,\"sha256\":\"a1a25b06da6c89587c8392177f254c10f68b5be8ddf2ee9e0c4bee6f5e8e6ab4\"},{\"relativePath\":\"commonspace/headsync/headstorage/headstorage.go\",\"bytes\":7304,\"sha256\":\"c3ffa64b2f81a284f40c37a541ad7cdfbe8e2e71a106a6ea126c3af9ee70d694\"},{\"relativePath\":\"commonspace/headsync/statestorage/statestorage.go\",\"bytes\":4427,\"sha256\":\"2b387d0497694c64479c9513d734c912a07b779a2fe5d59b49f11a7477611588\"},{\"relativePath\":\"commonspace/object/acl/aclrecordproto/protos/aclrecord.proto\",\"bytes\":6191,\"sha256\":\"2da5f7021b1886b0b2645c28b53619d1213758b1da0af9436cc051fa623b515d\"},{\"relativePath\":\"commonspace/spacepayloads/payloads.go\",\"bytes\":21135,\"sha256\":\"bf8c37a93f81a32b483d07752c48228291dbaed4dbc0646c783844b7181069e4\"},{\"relativePath\":\"commonspace/spacesyncproto/protos/spacesync.proto\",\"bytes\":8486,\"sha256\":\"a62c71f3383cd7091668aeb682b3930d7854dec34fd09572e4630cf3ef096df1\"},{\"relativePath\":\"commonspace/object/acl/list/list.go\",\"bytes\":12602,\"sha256\":\"7a44abd9184d1b05191c1955989c7eb45026ec664acab2811635b230d543cc2c\"},{\"relativePath\":\"commonspace/object/acl/list/models.go\",\"bytes\":3938,\"sha256\":\"977bc8b5783ba6ee4c17c5685f7bb5a64d0e541a8c5eb5b8f28e21a0f2824860\"},{\"relativePath\":\"consensus/consensusproto/protos/consensus.proto\",\"bytes\":2827,\"sha256\":\"bc321c7eb64cc2b2de776a6c6ac2298aad6f92b4e65323c17dcafd448f9521d6\"}]")
INPUTS=[]; CREATED=False
RESULT={'schema':'pinkha-original-root-acl-and157-stored-frontiers-v1','status':'FAIL','errors':[],'accountOpened':False,'accountExtracted':False,'privateKeyConsumed':False,'privateArchiveOpened':False,'payloadDecryptionAttempted':False,'historySemanticsValidated':False,'nativeHistoryReaderExecuted':False,'sourceAdmissionPromoted':False,'original182Rerun':False,'original315CIDChecksRerun':False,'original161SignaturesRerun':False,'nativeBuilds':0,'nativeTests':0,'children':0,'externalNetworkActions':0}
def need(v,m):
 if not v: raise RuntimeError(m)
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def tick():
 need(time.monotonic()<DEADLINE,'bounded verifier wall time')
def load_exact(path,size,digest,keep=True,register=True):
 p=Path(path)
 for a in p.parents:need(stat.S_ISDIR(a.lstat().st_mode),'physical input ancestors')
 s=p.lstat();si=ident(s)
 need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==size,'exact original regular input shape')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME);h=hashlib.sha256();n=0;parts=[]
 try:
  need(ident(os.fstat(fd))==si,'exact input descriptor')
  while True:
   b=os.read(fd,65536)
   if not b:break
   h.update(b);n+=len(b);need(n<=size,'bounded input bytes')
   if keep:parts.append(b)
  need(n==size and h.hexdigest()==digest and ident(os.fstat(fd))==si,'whole exact original input')
 finally:os.close(fd)
 need(ident(p.lstat())==si,'original full metadata unchanged')
 if register:INPUTS.append({'path':str(p),'bytes':size,'sha256':digest,'identity':si})
 return b''.join(parts) if keep else None
def write_new(name,raw):
 p=OUT/name;fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 try:
  v=memoryview(raw)
  while v:
   n=os.write(fd,v);need(n>0,'new output progress');v=v[n:]
  os.fsync(fd)
 finally:os.close(fd)
 need(len(raw)<4*1024**2,'bounded output')
 load_exact(p,len(raw),hashlib.sha256(raw).hexdigest(),keep=False,register=False)
 return {'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
# Exact pure bounded decoders from retained header controller873a8da7; its main is not imported.
def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class Framed:
    def __init__(self, raw):
        self.raw, self.offset = raw, 0

    def field(self, limit):
        assert self.offset + 8 <= len(self.raw)
        size = int.from_bytes(self.raw[self.offset:self.offset + 8], "big")
        self.offset += 8
        assert size <= limit and self.offset + size <= len(self.raw)
        value = self.raw[self.offset:self.offset + size]
        self.offset += size
        return value

    def number(self):
        value = self.field(8)
        assert len(value) == 8
        return int.from_bytes(value, "big")


def decode_anyenc(raw):
    """Closed decoded-value encoding from the exact pinned anyenc MarshalTo.

    Floating point bytes remain opaque and round-trip exactly; this audit does
    not interpret or normalize storage clocks/counters. Only the native typed
    string/binary fields needed for envelope routing are consumed.
    """
    offset, nodes = 0, 0

    def take(count):
        nonlocal offset
        assert count >= 0 and offset + count <= len(raw)
        value = raw[offset:offset + count]; offset += count
        return value

    def terminated():
        nonlocal offset
        end = raw.find(b"\0", offset)
        assert end >= offset and end - offset <= 8192
        value = raw[offset:end]; offset = end + 1
        return value

    def value(depth):
        nonlocal nodes
        nodes += 1
        assert depth <= 32 and nodes <= 10000
        kind = take(1)[0]
        if kind in (1, 4, 5):
            return kind, None
        if kind == 2:
            return kind, take(8)
        if kind == 3:
            return kind, terminated()
        if kind == 8:
            count = int.from_bytes(take(4), "big")
            assert count <= 16 * 1024**2
            return kind, take(count)
        if kind == 6:
            values = []
            while raw[offset:offset + 1] != b"\0":
                values.append(value(depth + 1)); assert len(values) <= 10000
            take(1)
            return kind, values
        if kind == 7:
            pairs, seen = [], set()
            while raw[offset:offset + 1] != b"\0":
                key = terminated()
                assert key and key not in seen and key != b"\x1f"
                seen.add(key); pairs.append((key, value(depth + 1)))
            take(1)
            return kind, pairs
        raise AssertionError("unrecognized original anyenc type")

    def encode(item):
        kind, data = item
        if kind in (1, 4, 5): return bytes([kind])
        if kind == 2: return bytes([kind]) + data
        if kind == 3: return bytes([kind]) + data + b"\0"
        if kind == 8: return bytes([kind]) + len(data).to_bytes(4, "big") + data
        if kind == 6: return bytes([kind]) + b"".join(encode(v) for v in data) + b"\0"
        if kind == 7: return bytes([kind]) + b"".join(k + b"\0" + encode(v) for k, v in data) + b"\0"
        raise AssertionError("unrecognized original anyenc type")

    decoded = value(0)
    assert offset == len(raw) and encode(decoded) == raw
    return decoded


def protobuf(raw, allowed):
    offset, result = 0, {}

    def varint():
        nonlocal offset
        value = 0
        for index in range(10):
            assert offset < len(raw)
            byte = raw[offset]; offset += 1
            if index == 9: assert byte <= 1
            value |= (byte & 127) << (7 * index)
            if byte < 128:
                return value
        raise AssertionError("invalid native protobuf varint")

    while offset < len(raw):
        key = varint(); field, wire = key >> 3, key & 7
        assert field in allowed and allowed[field] == wire
        if wire == 0:
            value = varint()
        else:
            assert wire == 2
            count = varint(); assert offset + count <= len(raw)
            value = raw[offset:offset + count]; offset += count
        result.setdefault(field, []).append(value)
    return result


def single(fields, key, default=b""):
    values = fields.get(key, [])
    assert len(values) <= 1
    return values[0] if values else default



def public_key_from_proto(raw):
 fields=protobuf(raw,{1:0,2:2})
 need(single(fields,1,0)==0,'public Ed25519 protobuf type required')
 data=single(fields,2)
 need(len(data)==32,'exact public key bytes')
 return data
def cid(raw):
 return ('b'+base64.b32encode(b'\x01\x71\x12\x20'+hashlib.sha256(raw).digest()).decode('ascii').lower().rstrip('=')).encode('ascii')
def must_reject(operation,exceptions):
 try:operation()
 except exceptions:return
 raise RuntimeError('negative control accepted')
def flip(raw):
 need(len(raw)>0,'nonempty corruption control')
 return bytes([raw[0]^1])+raw[1:]

need(os.geteuid()==0 and os.uname().nodename=='torah-social','authorized Oracle')
resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2))
resource.setrlimit(resource.RLIMIT_CPU,(20,20))
header=json.loads(load_exact('/var/lib/pinkha-w1-functional-migration-20261127/original156-source-history-headers1/result.json',283116,'52c1116d78f171aa3ae7d18e8e44a965c7321351055affeef5b52d3627a95c96'))
wm=json.loads(load_exact(BUNDLE/'manifest.json',247643,'cbfb3aa1fd89707138adeccbce7389c40dc0a993f2285f6e517120e4e4239ed4'))
raw=load_exact(BUNDLE/'native-source-rows.witness',443179,'31e69a8801070274f01ff0dd2f2899c81fae3e0fb70933a2984017ecae8846ec')
reader=Framed(raw)
for _ in range(5):reader.field(4096)
reader.number();count=reader.number();need(count==6,'six original collections')
trees={t['ObjectID'].encode() for t in wm['Trees']}
snapshots=[];other=[]
for _ in range(count):
 name=reader.field(4096);rows=reader.number()
 for _ in range(rows):
  rid=reader.field(443179);value=reader.field(443179)
  if name!=b'heads':continue
  decoded=decode_anyenc(value);need(decoded[0]==7,'head object');fields=dict(decoded[1])
  identity=fields[b'id'][1]
  if identity in trees:
   snapshots.append({'treeIDSHA256':sha(identity),'sPresent':b's' in fields,'sKind':fields[b's'][0] if b's' in fields else None,'sBytes':len(fields[b's'][1]) if b's' in fields and fields[b's'][0]==3 else None,'hCount':len(fields[b'h'][1]),'rKind':fields[b'r'][0] if b'r' in fields else None})
  else:other.append({'idSHA256':sha(identity),'idBytes':len(identity),'fields':[k.decode() for k in fields]})
need(reader.offset==len(raw) and len(snapshots)==157,'whole witness and157tree-head rows')
import cryptography
from cryptography.hazmat.backends import default_backend
print(json.dumps({'schema':'pinkha-original-acl-proof-contract-preflight-observation-v1','missingPredecessorEdges':header['missingPredecessorEdges'],'missingPredecessorEdgesType':type(header['missingPredecessorEdges']).__name__,'snapshotFieldShapes':sorted(set((x['sPresent'],x['sKind'],x['sBytes']) for x in snapshots)),'treeHeadCounts':sorted(set(x['hCount'] for x in snapshots)),'otherHeadShapes':other,'cryptography':cryptography.__version__,'openssl':default_backend().openssl_version_text(),'allFullMetadataUnchanged':all(ident(Path(x['path']).lstat())==x['identity'] for x in INPUTS),'noOutputs':True,'noOriginalCryptoOrTopologyRerun':True},sort_keys=True))
