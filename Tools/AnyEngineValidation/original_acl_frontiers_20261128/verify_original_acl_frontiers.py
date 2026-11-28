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

def obj(item):
 need(item[0]==7,'typed original object')
 return dict(item[1])
def field(fields,name,kind,default=None):
 key=name.encode()
 if key not in fields:
  need(default is not None,'required stored field '+name)
  return default
 need(fields[key][0]==kind,'typed stored field '+name)
 return fields[key][1]
def singleton_message(raw,allowed):
 values=protobuf(raw,allowed)
 for key in values:single(values,key)
 return values
def canonical_base36(value):
 need(type(value) is int and 0<=value<2**64,'native replication key')
 if not value:return b'0'
 out=b''
 while value:
  value,part=divmod(value,36);out=b'0123456789abcdefghijklmnopqrstuvwxyz'[part:part+1]+out
 return out
def authorize(acl_head,identity,acl_id,owner_key,permission=1):
 need(acl_head==acl_id,'writer references the only authenticated ACL head')
 need(identity==owner_key,'writer belongs to original root owner account')
 need(permission in (1,2,3),'native Owner/Admin/Writer only')
def head_ids(fields):
 values=field(fields,'h',6)
 need(1<=len(values)<=315 and all(v[0]==3 for v in values),'finite typed stored heads')
 ids=[v[1] for v in values]
 need(len(ids)==len(set(ids)),'unique stored heads')
 return ids
def verify_tree_frontier(tree,nodes,heads,snapshot):
 need(tree in nodes and nodes[tree]['tree']==tree and nodes[tree]['root'],'exact original tree root')
 members={identity for identity,node in nodes.items() if node['tree']==tree}
 need(1<=len(members)<=315 and len(heads)==len(set(heads)) and heads,'bounded complete tree and heads')
 children={identity:set() for identity in members}
 for identity in members:
  node=nodes[identity]
  need(node['root']==(identity==tree),'one designated root')
  if node['root']:need(not node['parents'],'root has no predecessor')
  else:need(1<=len(node['parents'])<=315 and len(node['parents'])==len(set(node['parents'])),'finite unique nonroot predecessors')
  for parent in node['parents']:
   need(parent in members and nodes[parent]['tree']==tree,'same-tree complete predecessor closure')
   children[parent].add(identity)
 seen=set();active=set()
 def visit(identity):
  need(identity in members,'stored frontier member exists in this tree')
  need(identity not in active,'acyclic original ancestor relation')
  if identity in seen:return
  active.add(identity)
  for parent in nodes[identity]['parents']:visit(parent)
  active.remove(identity);seen.add(identity)
 for head in heads:visit(head)
 need(seen==members,'stored frontier covers every retained tree change')
 need(set(heads)=={identity for identity in members if not children[identity]},'stored frontier equals maximal retained nodes')
 need(snapshot in members and (nodes[snapshot]['root'] or nodes[snapshot]['snapshot']),'stored common snapshot is actual root or snapshot')
 for head in heads:
  ancestors=set();todo=[head]
  while todo:
   identity=todo.pop()
   if identity in ancestors:continue
   ancestors.add(identity);todo.extend(nodes[identity]['parents'])
  need(snapshot in ancestors,'stored common snapshot belongs to each head ancestry')
 return {'treeIDSHA256':sha(tree),'changeCount':len(members),'headsSHA256':sorted(sha(h) for h in heads),'commonSnapshotIDSHA256':sha(snapshot),'rootIDSHA256':sha(tree),'maximalCompleteFrontier':True}
def verify_space_and_acl(space,raw_header,acl_id,raw_acl,settings_id,settings_raw):
 from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
 need(len(space)<=4096 and space.count(b'.')==1,'bounded native space ID')
 content_id,replication=space.split(b'.')
 need(cid(raw_header)==content_id,'original signed space-header CID')
 header_envelope=singleton_message(raw_header,{1:2,2:2})
 payload,signature=single(header_envelope,1),single(header_envelope,2)
 need(payload and len(signature)==64,'original space-header signature shape')
 h=singleton_message(payload,{1:2,2:0,3:2,4:0,5:2,6:2,7:2,8:2,9:0,100:0})
 owner=public_key_from_proto(single(h,1))
 Ed25519PublicKey.from_public_bytes(owner).verify(signature,payload)
 need(replication==canonical_base36(single(h,4,0)),'space ID replication suffix')
 version=single(h,100,0);need(version in (0,1),'closed original space-header version')
 need(cid(raw_acl)==acl_id,'original ACL-root CID')
 acl_envelope=singleton_message(raw_acl,{1:2,2:2,3:2,4:2,5:0})
 need(not any(k in acl_envelope for k in (3,4,5)),'original ACL root has no consensus acceptor fields')
 acl_payload,acl_signature=single(acl_envelope,1),single(acl_envelope,2)
 need(acl_payload and len(acl_signature)==64,'original ACL root signature shape')
 a=singleton_message(acl_payload,{1:2,2:2,3:2,4:2,5:0,6:2,7:2,8:2,9:2,10:2,11:2})
 need(10 not in a,'one-to-one authority requires separate original contract')
 acl_owner=public_key_from_proto(single(a,1))
 need(acl_owner==owner,'signed space owner and signed ACL root owner agree')
 Ed25519PublicKey.from_public_bytes(acl_owner).verify(acl_signature,acl_payload)
 master=public_key_from_proto(single(a,2));identity_signature=single(a,6)
 need(len(identity_signature)==64,'exact master-to-owner signature')
 Ed25519PublicKey.from_public_bytes(master).verify(identity_signature,acl_owner)
 if single(a,4):
  metadata_key=public_key_from_proto(single(a,7))
  need(len(metadata_key)==32,'original public metadata key is valid')
 else:metadata_key=None
 if 11 in a:
  options=singleton_message(single(a,11),{1:0})
  need(single(options,1,0) in (0,1),'original space option boolean')
 if version==1:
  need(single(h,7)==raw_acl and single(h,8)==settings_raw,'signed v1 header binds exact ACL and settings envelopes')
 else:
  need(single(a,3)==space,'v0 ACL root belongs to original space')
 settings_envelope=singleton_message(settings_raw,{1:2,2:2})
 settings=singleton_message(single(settings_envelope,1),{1:2,2:2,3:2,4:0,5:2,6:2,7:2,8:0,9:2})
 need(single(settings,1)==acl_id and not single(settings,8,0),'settings root references original ACL')
 if version==0:need(single(settings,2)==space,'v0 settings belongs to original space')
 need(public_key_from_proto(single(settings,6))==acl_owner,'settings root writer is original ACL owner')
 return {'owner':acl_owner,'master':master,'headerVersion':version,'aclRootData':a,'evidence':{
  'spaceIDSHA256':sha(space),'rawHeaderSHA256':sha(raw_header),'spaceHeaderPublicKeySHA256':sha(owner),
  'spaceHeaderSignatureVerified':True,'aclRootIDSHA256':sha(acl_id),'rawACLRootSHA256':sha(raw_acl),
  'aclRootPublicSignatureVerified':True,'masterPublicKeySHA256':sha(master),
  'masterToOwnerBindingVerified':True,'spaceHeaderVersion':version,'aclHistoryRecords':1,
  'aclStoredHeadIsRoot':True,'activeOriginalOwnerAccounts':1,'originalOwnerPermission':1,
  'oneToOneScope':False,'settingsRootIDSHA256':sha(settings_id),
  'settingsCIDAndSignatureReused':True,'metadataPublicKeySHA256':sha(metadata_key) if metadata_key else None,
  'readKeyAvailable':False,'noPrivateKeyDerivation':True}}

try:
 resource.setrlimit(resource.RLIMIT_AS,(384*1024**2,384*1024**2))
 resource.setrlimit(resource.RLIMIT_CPU,(45,50))
 resource.setrlimit(resource.RLIMIT_FSIZE,(4*1024**2,4*1024**2))
 def deadline_alarm(_signal,_frame):raise TimeoutError('original ACL proof deadline')
 signal.signal(signal.SIGALRM,deadline_alarm);signal.alarm(60)
 need(os.geteuid()==0 and os.uname().nodename=='torah-social','authorized Oracle host')
 need(__debug__ and sys.flags.optimize==0,'all inherited decoder assertions enabled')
 need(len(sys.argv)==3 and len(sys.argv[1])==64 and sys.argv[2].isdigit(),'exact controller invocation')
 controller=load_exact(Path(__file__),int(sys.argv[2]),sys.argv[1],register=False)
 need(16384<=len(controller)<=65536,'bounded new verifier')
 try:OUT.lstat()
 except FileNotFoundError:pass
 else:raise RuntimeError('fresh result namespace required')
 for p in ('/','/mnt/development'):
  v=os.statvfs(p);need(v.f_bavail*v.f_frsize>1024**3,'safe evidence disk floor')
 source_metadata_raw=load_exact('/mnt/development/projects/evidence/pinkha-c-original-public-history-release-source-20261127/attempt1/worker/original-public-source-manifest.json',22617055,'2a0a8807ffaae25b3596a387e47f42e5893d9a83ee64d161d029712d0acaced9')
 metadata=json.loads(source_metadata_raw)
 need(metadata['any_sync_commit']==ORIGINAL_SYNC and metadata['file_columns_schema']=='loaded-account-source-file-columns-v1','original sync provenance')
 columns=metadata['files']['columns'];all_original=metadata['files']['rows']
 need(len(columns)==9 and columns[0]=='source_path' and len(all_original)==59826,'exact original source column graph')
 joined=[]
 for source in SOURCES:
  matches=[row for row in all_original if row[0]==ORIGINAL_ROOT+source['relativePath']]
  need(len(matches)==1,'repository-qualified original defining source row')
  row=matches[0]
  need(row[4]==source['sha256'] and int(row[3][6])==source['bytes'] and row[6]['commit']==ORIGINAL_SYNC,'original/current defining-source byte correspondence')
  load_exact(SYNC/source['relativePath'],source['bytes'],source['sha256'],keep=False)
  joined.append(dict(source,originalManifestPath=row[0],originalNativeGitCommit=row[6]['commit'],originalGitBlob=row[6]['git_blob_sha1']))
 del metadata,all_original,source_metadata_raw
 retained=json.loads(load_exact('/var/lib/pinkha-w1-functional-migration-20261127/original156-source-history-headers1/result.json',283116,'52c1116d78f171aa3ae7d18e8e44a965c7321351055affeef5b52d3627a95c96'))
 need(retained['status']=='PASS_ORIGINAL_NATIVE_HISTORY_ENVELOPE_HEADERS_ONLY' and retained['completeRetainedChangeTopology'] is True and retained['missingPredecessorEdges']==[],'reuse retained complete topology without semantic promotion')
 signatures=json.loads(load_exact('/mnt/development/projects/evidence/pinkha-w1-original-history-signatures-20261128-attempt2/result.json',147853,'5f47878a605e705fcb282d99b6e97a8f57e28f57467f14efbef75834d4cace03'))
 need(signatures['status']=='PASS_ORIGINAL315_CIDS_AND161_PUBLIC_SIGNATURES' and signatures['cidsVerified']==315 and signatures['signedRowsVerified']==161 and signatures['unsignedDerivedRoots']==154 and signatures['retainedHeader315ExactJoin'] is True and signatures['sourceWitnessManifestHeadersAndNineSourcesUnchanged'] is True,'reuse complete accepted original signature/CID proof')
 need(signatures['retainedHeaderReceiptSHA256']=='52c1116d78f171aa3ae7d18e8e44a965c7321351055affeef5b52d3627a95c96' and signatures['originalSyncCommit']==ORIGINAL_SYNC,'signature proof has same complete source/header authority')
 signature_rows={x['sourceChangeIDSHA256']:x for x in signatures['perChangeProof']}
 header_rows={x['sourceChangeIDSHA256']:x for x in retained['changeHeaders']}
 need(len(signature_rows)==len(signatures['perChangeProof'])==len(header_rows)==len(retained['changeHeaders'])==315,'all reused proof rows unique')
 manifest=json.loads(load_exact(BUNDLE/'manifest.json',247643,'cbfb3aa1fd89707138adeccbce7389c40dc0a993f2285f6e517120e4e4239ed4'))
 witness=load_exact(BUNDLE/'native-source-rows.witness',443179,'31e69a8801070274f01ff0dd2f2899c81fae3e0fb70933a2984017ecae8846ec')
 native=manifest['Receipt']['Source']['source']['native']
 need(manifest['SourceRows']['Path']=='native-source-rows.witness' and manifest['SourceRows']['Bytes']==len(witness) and manifest['SourceRows']['SHA256']==sha(witness),'exact manifest witness authority')
 reader=Framed(witness)
 need(reader.field(128)==b'pinkha-localstore-witness-v1' and reader.field(128)==b'anyenc-v1.0.3-decoded-value-roundtrip-v1' and reader.field(128)==b'heart-owned-local-store-v1','closed original framing')
 owner=reader.field(32);space=reader.field(4096)
 need(len(owner)==32 and sha(owner)==native['OwnerSHA256'] and sha(space)==native['SpaceSHA256']=='b8a6fd56b502aca4a9f28783974fe33a4dc9313320f8fdffe2041ab8e95c19df','original owner and space witness binding')
 need(reader.number()==native['Generation'],'original witness generation')
 count=reader.number();need(count==native['Collections']==len(native['CollectionCoverage'])==6,'closed collection count')
 collections={};previous_name=b'';coverage=[]
 for index in range(count):
  name=reader.field(4096);need(name>previous_name,'sorted unique original collections');previous_name=name
  row_count=reader.number();need(row_count<=477,'bounded original rows')
  previous_id=b'';rows=[];total=0
  for _ in range(row_count):
   row_id=reader.field(443179);raw_value=reader.field(443179);need(row_id>previous_id,'sorted unique original rows');previous_id=row_id
   rows.append((row_id,obj(decode_anyenc(raw_value)),sha(raw_value)));total+=len(raw_value)
  declared=native['CollectionCoverage'][index]
  need(declared['NameSHA256']==sha(name) and declared['Rows']==row_count and declared['EncodedValueBytes']==total,'exact original collection coverage')
  collections[name]=rows;coverage.append({'nameSHA256':sha(name),'rows':row_count,'encodedValueBytes':total})
 need(reader.offset==len(witness) and sum(x['rows'] for x in coverage)==native['Rows']==477 and sum(x['encodedValueBytes'] for x in coverage)==native['EncodedValueBytes'],'complete original witness framing')
 need(len(collections[b'state'])==1 and len(collections[b'changes'])==315 and len(collections[b'heads'])==159,'exact state/change/head row counts')
 state_row,state,_=collections[b'state'][0]
 need(field(state,'id',3)==space and state_row==b'\x03'+space+b'\x00','stored state belongs to original space')
 acl_id,settings_id,raw_header=field(state,'a',3),field(state,'s',3),field(state,'e',8)
 need(acl_id in collections and len(collections[acl_id])==1,'only one original ACL record')
 acl_row,acl_fields,_=collections[acl_id][0]
 need(field(acl_fields,'id',3)==acl_id and acl_row==b'\x03'+acl_id+b'\x00' and field(acl_fields,'p',3)==b'','original ACL root row and empty predecessor')
 raw_acl=field(acl_fields,'r',8)
 # These numeric cells stay exact opaque original anyenc values. They are not
 # used as a clock/order/authority; CID+single-root+stored-head establish scope.
 need(field(acl_fields,'o',2).hex()=='bff0000000000000' and field(acl_fields,'sz',2).hex()=='c080580000000000' and len(raw_acl)==523,'unchanged observed original ACL row numeric cells')
 trees={x['ObjectID'].encode() for x in manifest['Trees']}
 need(len(trees)==len(manifest['Trees'])==157 and settings_id in trees,'exact original157 tree identities')
 heads={}
 for row_id,fields,_ in collections[b'heads']:
  identity=field(fields,'id',3)
  need(row_id==b'\x03'+identity+b'\x00' and identity not in heads,'unique exact stored head identity')
  heads[identity]=fields
 need(acl_id in heads and head_ids(heads[acl_id])==[acl_id],'stored ACL frontier is exactly its sole authenticated root')
 nodes={};reused=[]
 for row_id,fields,row_digest in collections[b'changes']:
  identity,tree,raw_change=field(fields,'id',3),field(fields,'t',3),field(fields,'r',8)
  need(row_id==b'\x03'+identity+b'\x00' and identity not in nodes and tree in trees,'original change-to-tree routing')
  sid=sha(identity);proof=signature_rows[sid];prior=header_rows[sid]
  need(proof['rawChangeSHA256']==prior['rawChangeSHA256']==sha(raw_change) and prior['nativeStoredRowSHA256']==row_digest and prior['sourceTreeIDSHA256']==sha(tree) and proof['cidVerified'] is True,'exact accepted raw/row/routing proof reuse')
  envelope=singleton_message(raw_change,{1:2,2:2});payload,signature=single(envelope,1),single(envelope,2)
  root=identity==tree
  if root:
   h=singleton_message(payload,{1:2,2:2,3:2,4:0,5:2,6:2,7:2,8:0,9:2})
   acl_head=single(h,1);identity_proto=single(h,6);derived=bool(single(h,8,0));parents=[];snapshot=False;read_key=b''
  else:
   h=protobuf(payload,{1:2,2:2,3:2,4:2,5:2,6:0,7:2,8:0,9:2})
   for key in h:
    if key!=1:single(h,key)
   acl_head=single(h,2);identity_proto=single(h,7);derived=False;parents=h.get(1,[]);snapshot=bool(single(h,8,0));read_key=single(h,5)
  need(proof['isDerivedRoot']==derived and prior['isRootChange']==root and prior['isSnapshotChange']==snapshot,'exact reused root/snapshot modes')
  public_key=None
  if derived:
   need(root and not identity_proto and not signature and proof['signatureMode']=='unsigned-derived-root-not-a-signature-verification','derived root keeps original unsigned semantics')
  else:
   public_key=public_key_from_proto(identity_proto)
   need(proof['signatureMode']=='ed25519-public-signature-verified' and proof['declaredPublicKeySHA256']==sha(public_key) and proof['signatureSHA256']==sha(signature),'exact accepted declared signing key and signature')
  nodes[identity]={'tree':tree,'root':root,'derived':derived,'snapshot':snapshot,'parents':parents,'acl':acl_head,'publicKey':public_key,'readKey':read_key,'raw':raw_change}
  reused.append(sid)
 need(set(reused)==set(signature_rows)==set(header_rows) and len(reused)==315,'no accepted original change proof omitted or duplicated')
 import cryptography
 from cryptography.hazmat.backends import default_backend
 need(cryptography.__version__==signatures['cryptoRuntime']['cryptography'] and default_backend().openssl_version_text()==signatures['cryptoRuntime']['openssl'],'same retained public crypto implementation runtime')
 authority=verify_space_and_acl(space,raw_header,acl_id,raw_acl,settings_id,nodes[settings_id]['raw'])
 acl_proofs=[];derived=0;edge_count=0
 for identity,node in nodes.items():
  if node['derived']:
   derived+=1;continue
  authorize(node['acl'],node['publicKey'],acl_id,authority['owner'])
  if not node['root']:need(node['readKey']==acl_id,'every original encrypted change references the sole ACL read-key record')
  for parent in node['parents']:
   need(parent in nodes and nodes[parent]['tree']==node['tree'],'native same-tree predecessor')
   need(nodes[parent]['derived'] or nodes[parent]['acl']==node['acl'],'original ACL monotonicity at every predecessor')
   edge_count+=1
  acl_proofs.append({'changeIDSHA256':sha(identity),'treeIDSHA256':sha(node['tree']),'aclHeadIDSHA256':sha(node['acl']),'signingPublicKeySHA256':sha(node['publicKey']),'permission':'Owner','authorizedAtReferencedOriginalRecord':True,'signatureProofReused':True})
 need(len(acl_proofs)==161 and derived==154,'all original signed writers authorized and unsigned roots kept separate')
 frontier_proofs=[]
 for tree in sorted(trees):
  need(tree in heads,'every original tree has a stored frontier row')
  snapshot=field(heads[tree],'s',3)
  frontier_proofs.append(verify_tree_frontier(tree,nodes,head_ids(heads[tree]),snapshot))
 need(sum(p['changeCount'] for p in frontier_proofs)==315,'all original changes covered by stored157 frontiers')
 # New bounded controls target this authority/frontier layer; the old315 CID
 # and161 signature controls are retained and not rerun.
 from cryptography.exceptions import InvalidSignature
 errors=(RuntimeError,AssertionError,InvalidSignature)
 controls={}
 def reject(name,operation):
  must_reject(operation,errors);controls[name]=True
 reject('unknownACLHead',lambda:authorize(b'unknown',authority['owner'],acl_id,authority['owner']))
 reject('foreignWriter',lambda:authorize(acl_id,flip(authority['owner']),acl_id,authority['owner']))
 reject('readerCannotWrite',lambda:authorize(acl_id,authority['owner'],acl_id,authority['owner'],4))
 reject('guestCannotWrite',lambda:authorize(acl_id,authority['owner'],acl_id,authority['owner'],5))
 reject('noPermissionsCannotWrite',lambda:authorize(acl_id,authority['owner'],acl_id,authority['owner'],0))
 reject('spaceIDMismatch',lambda:verify_space_and_acl(space+b'0',raw_header,acl_id,raw_acl,settings_id,nodes[settings_id]['raw']))
 reject('rawHeaderTamper',lambda:verify_space_and_acl(space,flip(raw_header),acl_id,raw_acl,settings_id,nodes[settings_id]['raw']))
 reject('rawACLTamper',lambda:verify_space_and_acl(space,raw_header,acl_id,flip(raw_acl),settings_id,nodes[settings_id]['raw']))
 sample=next(tree for tree in sorted(trees) if sum(n['tree']==tree for n in nodes.values())>1)
 hs=head_ids(heads[sample]);snap=field(heads[sample],'s',3)
 child=next(identity for identity,node in nodes.items() if node['tree']==sample and not node['root'])
 bad=copy.deepcopy(nodes);bad[child]['parents']=[b'not-a-member']
 reject('missingPredecessor',lambda:verify_tree_frontier(sample,bad,hs,snap))
 bad2=copy.deepcopy(nodes);bad2[child]['parents']=[next(tree for tree in trees if tree!=sample)]
 reject('crossTreePredecessor',lambda:verify_tree_frontier(sample,bad2,hs,snap))
 bad3=copy.deepcopy(nodes);bad3[child]['parents']=[child]
 reject('cyclicPredecessor',lambda:verify_tree_frontier(sample,bad3,hs,snap))
 reject('missingStoredHead',lambda:verify_tree_frontier(sample,nodes,[b'not-a-member'],snap))
 reject('duplicateStoredHead',lambda:verify_tree_frontier(sample,nodes,hs+hs,snap))
 reject('nonMaximalOrUncoveredStoredHead',lambda:verify_tree_frontier(sample,nodes,[sample],snap))
 reject('foreignCommonSnapshot',lambda:verify_tree_frontier(sample,nodes,hs,next(tree for tree in trees if tree!=sample)))
 # Positive crypto operations here are only the NEW header, ACL-root and
 # master→owner bindings. Direct tamper checks ensure their predicates are live.
 from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
 acl_env=singleton_message(raw_acl,{1:2,2:2,3:2,4:2,5:0})
 header_env=singleton_message(raw_header,{1:2,2:2})
 reject('aclOwnerSignatureTamper',lambda:Ed25519PublicKey.from_public_bytes(authority['owner']).verify(flip(single(acl_env,2)),single(acl_env,1)))
 reject('headerOwnerSignatureTamper',lambda:Ed25519PublicKey.from_public_bytes(authority['owner']).verify(flip(single(header_env,2)),single(header_env,1)))
 reject('masterIdentityBindingTamper',lambda:Ed25519PublicKey.from_public_bytes(authority['master']).verify(single(authority['aclRootData'],6),flip(authority['owner'])))
 need(len(controls)==18 and all(controls.values()),'all18 new authority/frontier controls executed')
 for pin in INPUTS:
  tick();need(ident(Path(pin['path']).lstat())==pin['identity'],'final original complete metadata')
  load_exact(pin['path'],pin['bytes'],pin['sha256'],keep=False,register=False)
 opaque_heads=sorted(sha(identity) for identity in heads if identity not in trees and identity!=acl_id)
 need(len(opaque_heads)==1,'one remaining non-tree/non-ACL head retained with no new semantic claim')
 RESULT.update(status='PASS_ORIGINAL_ROOT_ACL_AUTHORITY_AND157_STORED_TREE_FRONTIERS',
  originalSyncCommit=ORIGINAL_SYNC,sourceContracts=joined,immutableInputs=INPUTS,
  reusedSignatureReceiptSHA256='5f47878a605e705fcb282d99b6e97a8f57e28f57467f14efbef75834d4cace03',
  reusedHeaderReceiptSHA256='52c1116d78f171aa3ae7d18e8e44a965c7321351055affeef5b52d3627a95c96',
  newPublicSignatureChecks=3,original315CIDProofsReused=315,original161SignatureProofsReused=161,
  authority=authority['evidence'],authorizedOriginalSignedChanges=161,unsignedDerivedRoots=154,
  originalTreeFrontiersVerified=157,treeChangesCovered=315,aclConsistentPredecessorEdges=edge_count,
  allOriginalInputsUnchanged=True,encryptedSnapshotSemanticsStillUnverified=156,
  nativeKeyAvailabilityValidated=False,nativeContentValidatorsExecuted=False,sourceAdmissionPromoted=False,
  currentAccountOrCurrentRemoteACLClaim=False,completeOriginalPublicRootACLAuthority=True,
  opaqueNonTreeHeadHashes=opaque_heads,opaqueNonTreeHeadSemanticsClaim=False,
  negativeControls=controls,perChangeACL=sorted(acl_proofs,key=lambda p:p['changeIDSHA256']),
  treeFrontiers=frontier_proofs,controllerSHA256=sha(controller),seconds=time.monotonic()-START,
  endedAtUTC=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
 os.mkdir(OUT,0o700);CREATED=True;os.chown(OUT,0,0);os.chmod(OUT,0o700)
 RESULT['retainedController']=write_new('verify_original_acl_frontiers.py',controller)
 result_receipt=write_new('result.json',(json.dumps(RESULT,sort_keys=True,indent=2)+'\n').encode())
 fd=os.open(OUT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
 try:os.fsync(fd)
 finally:os.close(fd)
 signal.alarm(0)
 print(json.dumps({'status':RESULT['status'],'result':result_receipt,'authorizedSignedChanges':161,'storedTreeFrontiers':157,'coveredChanges':315,'unsignedDerivedRoots':154,'newControls':len(controls),'originalCIDAndSignatureProofsReused':True,'decryptionAttempted':False,'nativeHistoryReaderExecuted':False,'seconds':RESULT['seconds']},sort_keys=True))
except BaseException as exc:
 RESULT['errors'].append({'type':type(exc).__name__,'message':str(exc)})
 print(json.dumps({'status':'FAIL_ORIGINAL_ACL_FRONTIER_PROOF','outputCreated':CREATED,'errors':RESULT['errors'],'immutableInputsObserved':len(INPUTS),'originalDataMutations':0,'nativeInvocations':0,'seconds':time.monotonic()-START},sort_keys=True))
 raise
