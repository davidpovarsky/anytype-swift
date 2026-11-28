#!/usr/bin/env python3
"""Read finite public original ACL/ancestry contract sources; no runtime or account."""
import os,sys,stat,hashlib,json,time,resource,signal,zlib,base64
from pathlib import Path
sys.dont_write_bytecode=True
resource.setrlimit(resource.RLIMIT_AS,(256*1024**2,256*1024**2))
resource.setrlimit(resource.RLIMIT_CPU,(40,40))
START=time.monotonic()
def alarm(sig,frame):raise TimeoutError("public source read60-second deadline")
signal.signal(signal.SIGALRM,alarm);signal.alarm(60)
def need(ok,why):
 if not ok:raise RuntimeError(why)
need(os.geteuid()==0 and os.uname().nodename=="torah-social","authorized Oracle identity")
MANIFEST=Path("/mnt/development/projects/evidence/pinkha-c-original-public-history-release-source-20261127/attempt1/worker/original-public-source-manifest.json")
ORIGINAL="/mnt/development/projects/worktrees/any-sync-loaded-account-witness-20261123/"
CURRENT=Path("/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/attempt2/source/sync")
SPECS=json.loads("[{\"relativePath\":\"commonspace/spacepayloads/payloads.go\",\"bytes\":21135,\"sha256\":\"bf8c37a93f81a32b483d07752c48228291dbaed4dbc0646c783844b7181069e4\"},{\"relativePath\":\"commonspace/spacesyncproto/protos/spacesync.proto\",\"bytes\":8486,\"sha256\":\"a62c71f3383cd7091668aeb682b3930d7854dec34fd09572e4630cf3ef096df1\"},{\"relativePath\":\"commonspace/object/acl/list/list.go\",\"bytes\":12602,\"sha256\":\"7a44abd9184d1b05191c1955989c7eb45026ec664acab2811635b230d543cc2c\"},{\"relativePath\":\"commonspace/object/acl/list/models.go\",\"bytes\":3938,\"sha256\":\"977bc8b5783ba6ee4c17c5685f7bb5a64d0e541a8c5eb5b8f28e21a0f2824860\"}]")
INPUTS=[]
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



def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def read_exact(p,size,digest):
 need(0<=size<=24*1024**2 and len(digest)==64,"finite source size/hash")
 for parent in p.parents:need(stat.S_ISDIR(parent.lstat().st_mode),"physical ancestor")
 before=p.lstat();a=ident(before)
 need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size==size,"exact regular source shape")
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  need(ident(os.fstat(fd))==a,"source descriptor")
  parts=[];n=0;h=hashlib.sha256()
  while True:
   block=os.read(fd,65536)
   if not block:break
   n+=len(block);need(n<=size,"bounded complete source");h.update(block);parts.append(block)
  need(n==size and h.hexdigest()==digest,"whole public source bytes")
  need(ident(os.fstat(fd))==a==ident(p.lstat()),"source metadata unchanged")
 finally:os.close(fd)
 INPUTS.append({"path":str(p),"bytes":size,"sha256":digest,"identity":a})
 return b"".join(parts)
raw=read_exact(MANIFEST,22617055,"2a0a8807ffaae25b3596a387e47f42e5893d9a83ee64d161d029712d0acaced9")
manifest=json.loads(raw);table=manifest["files"]
need(table["columns"]==["source_path","physical_path_code","kind","source_metadata_values","sha256","git_origin_present","git_origin","retained_graph_selected","extra_fields"],"exact original manifest columns")
rows=table["rows"];need(len(rows)==59826,"finite original manifest row count")
original_sync="c005bd6cde8d8f8a6007c35f06894f3d89f9f07c"
bodies=[];public_rows=[]
def add_source(spec):
 relative=spec["relativePath"]
 need(relative and not relative.startswith("/") and ".." not in Path(relative).parts,"relative declared source")
 matches=[r for r in rows if r[0]==ORIGINAL+relative]
 need(len(matches)==1,"unique repository-qualified original source")
 row=matches[0]
 need(row[4]==spec["sha256"] and int(row[3][6])==spec["bytes"] and row[6]["commit"]==original_sync,"original complete public source correspondence")
 body=read_exact(CURRENT/relative,spec["bytes"],spec["sha256"])
 bodies.append(dict(spec,body=body.decode("utf-8"),originalGitBlob=row[6]["git_blob_sha1"],originalCompilerSelected=bool(row[7])))
 public_rows.append(row)
for spec in SPECS:add_source(spec)
prefix=ORIGINAL+"consensus/consensusproto/"
proto_rows=[r for r in rows if r[0].startswith(prefix) and r[0].endswith(".proto")]
need(1<=len(proto_rows)<=8,"finite original consensus protobuf declarations")
for row in sorted(proto_rows,key=lambda r:r[0]):
 need(row[6]["commit"]==original_sync and int(row[3][6])<=1024**2,"bounded original consensus declaration")
 add_source({"relativePath":row[0][len(ORIGINAL):],"bytes":int(row[3][6]),"sha256":row[4]})
models=[body for body in bodies if body["relativePath"]=="commonspace/object/acl/list/models.go"]
need(len(models)==1,"unique exact original permissions defining source")
need("func (p AclPermissions) CanWrite() bool {\n\tswitch aclrecordproto.AclUserPermissions(p) {\n\tcase aclrecordproto.AclUserPermissions_Admin:\n\t\treturn true\n\tcase aclrecordproto.AclUserPermissions_Writer:\n\t\treturn true\n\tcase aclrecordproto.AclUserPermissions_Owner:\n\t\treturn true\n\tdefault:\n\t\treturn false\n\t}\n}\n\n".replace("\\t","\t") in models[0]["body"],"original CanWrite returns true only for Admin, Writer, Owner")
del raw,manifest,table,rows
# Original witness is decoded only for finite field/routing observations.
# No account is opened and no signature/decryption/native test is repeated.
BUNDLE=Path("/mnt/development/projects/evidence/migration-final-20261125/native-head-census/original-source-recovery/original156/bundle")
wm=json.loads(read_exact(BUNDLE/"manifest.json",247643,"cbfb3aa1fd89707138adeccbce7389c40dc0a993f2285f6e517120e4e4239ed4"))
witness=read_exact(BUNDLE/"native-source-rows.witness",443179,"31e69a8801070274f01ff0dd2f2899c81fae3e0fb70933a2984017ecae8846ec")
native=wm["Receipt"]["Source"]["source"]["native"]
need(wm["SourceRows"]["Path"]=="native-source-rows.witness" and wm["SourceRows"]["Bytes"]==len(witness) and wm["SourceRows"]["SHA256"]==sha(witness),"whole witness manifest authority")
reader=Framed(witness)
need(reader.field(128)==b"pinkha-localstore-witness-v1" and reader.field(128)==b"anyenc-v1.0.3-decoded-value-roundtrip-v1" and reader.field(128)==b"heart-owned-local-store-v1","original framing")
owner=reader.field(32);space=reader.field(4096)
need(len(owner)==32 and sha(owner)==native["OwnerSHA256"] and sha(space)==native["SpaceSHA256"]=="b8a6fd56b502aca4a9f28783974fe33a4dc9313320f8fdffe2041ab8e95c19df","retained original owner/space binding")
need(reader.number()==native["Generation"],"original generation")
count=reader.number();need(count==native["Collections"]==len(native["CollectionCoverage"])==6,"finite original collections")
collections=[];nonchanges={};prior_name=b"";change_count=0
def shape(item):
 kind,data=item
 result={"kind":kind}
 if kind in (3,8):result.update(bytes=len(data),sha256=sha(data))
 elif kind==2:result.update(rawFloat64Hex=data.hex())
 elif kind==6:result.update(count=len(data),itemKinds=[x[0] for x in data[:8]])
 elif kind==7:result.update(keys=[k.decode("utf-8") for k,v in data])
 return result
for index in range(count):
 name=reader.field(4096);need(name>prior_name,"unique sorted original collection names");prior_name=name
 row_count=reader.number();need(row_count<=477,"finite rows")
 if name==b"changes":change_count=row_count
 prior_id=b"";size=0;decoded=[]
 for _ in range(row_count):
  row_id=reader.field(443179);value=reader.field(443179);need(row_id>prior_id,"unique sorted original row ids");prior_id=row_id;size+=len(value)
  if name!=b"changes":decoded.append((row_id,decode_anyenc(value),sha(value)))
 declared=native["CollectionCoverage"][index]
 need(declared["NameSHA256"]==sha(name) and declared["Rows"]==row_count and declared["EncodedValueBytes"]==size,"whole retained collection coverage")
 known=name.decode("utf-8") if name in (b"changes",b"heads",b"state") else None
 collections.append({"knownCollection":known,"nameSHA256":sha(name),"rows":row_count,"encodedValueBytes":size,"examples":[{"rowIDSHA256":sha(row_id),"valueSHA256":digest,"shape":shape(value),"fields":{k.decode("utf-8"):shape(v) for k,v in value[1]} if value[0]==7 else None} for row_id,value,digest in decoded[:3]]})
 if name!=b"changes":nonchanges[name]=decoded
need(reader.offset==len(witness) and sum(x["rows"] for x in collections)==native["Rows"]==477 and sum(x["encodedValueBytes"] for x in collections)==native["EncodedValueBytes"],"entire original witness accounted")
need(change_count==315,"exact retained change count, not reverified")
scout={"originalCollections":collections,"originalRows":477,"changeRowsNotReverified":315,"publicSignatureProofReused":"4566c6774e50aa99965fb81c39b21268fc87f4c9","scope":"Only field shapes and stored routing joins; no ACL authorization/ancestry acceptance, decryption or native replay."}
states=nonchanges.get(b"state",[])
scout["stateRows"]=len(states)
if len(states)==1 and states[0][1][0]==7:
 state=dict(states[0][1][1])
 need(state.get(b"id",(None,None))[0]==3 and state.get(b"a",(None,None))[0]==3,"typed stored state identity and ACL id")
 aclid=state[b"a"][1]
 scout["stateSpaceMatchesWitness"]=state[b"id"][1]==space
 scout["aclIDSHA256"]=sha(aclid)
 aclrows=nonchanges.get(aclid,[])
 scout["aclCollectionRows"]=len(aclrows)
 scout["aclRowShapes"]=[{"rowIDSHA256":sha(rowid),"rawValueSHA256":digest,"fields":{k.decode("utf-8"):shape(v) for k,v in value[1]} if value[0]==7 else None,"rowIDMatchesAclRoot":rowid==b"\x03"+aclid+b"\x00"} for rowid,value,digest in aclrows]
 heads=nonchanges.get(b"heads",[])
 matched=[]
 all_tree_ids={x["ObjectID"].encode() for x in wm["Trees"]}
 tree_head_matches=0
 for rowid,value,digest in heads:
  if value[0]!=7:continue
  entry=dict(value[1])
  if entry.get(b"id",(None,None))[0]!=3:continue
  identity=entry[b"id"][1]
  if identity in all_tree_ids:tree_head_matches+=1
  if identity==aclid:
   hs=entry.get(b"h")
   matched.append({"rowIDSHA256":sha(rowid),"rawValueSHA256":digest,"headShape":shape(hs) if hs else None,"heads":[{"kind":v[0],"idSHA256":sha(v[1]) if v[0]==3 else None,"isAclRoot":v[0]==3 and v[1]==aclid} for v in hs[1]] if hs and hs[0]==6 else []})
 scout["aclStoredHeadsEntries"]=matched
 scout["manifestTreeCount"]=len(all_tree_ids)
 scout["storedTreeHeadEntryMatches"]=tree_head_matches
for pin in INPUTS:need(ident(Path(pin["path"]).lstat())==pin["identity"],"all inputs retain complete metadata")
need(sum(x["bytes"] for x in bodies)<=512*1024,"bounded public body packet")
packet={"schema":"pinkha-original-acl-ancestry-contract-and-schema-read-v1","status":"PASS_FINITE_PUBLIC_SOURCE_READ_NO_RUNTIME","originalSyncCommit":original_sync,"publicSources":bodies,"originalRows":public_rows,"witnessSchemaObservation":scout,"immutableInputs":INPUTS,"outputsCreated":0,"children":0,"compiler":0,"native":0,"accountOpened":False,"readOnlyOriginalWitness":True,"original315SignaturesRerun":False,"aclAuthorityValidated":False,"allFullMetadataUnchanged":True,"seconds":time.monotonic()-START}
data=(json.dumps(packet,sort_keys=True,separators=(",",":"))+"\n").encode()
compressed=zlib.compress(data,9);encoded=base64.b64encode(compressed).decode()
need(len(encoded)<=100000,"bounded transport packet")
signal.alarm(0)
print(json.dumps({"schema":packet["schema"],"status":packet["status"],"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"compressedBytes":len(compressed),"compressedSHA256":hashlib.sha256(compressed).hexdigest(),"zlibBase64":encoded},sort_keys=True))
