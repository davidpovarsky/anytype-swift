#!/usr/bin/env python3
"""Verify exact retained original CID/signatures; never decrypt or assert ACL authority."""
import os,sys,stat,json,hashlib,base64,time,resource
from pathlib import Path
sys.dont_write_bytecode=True
START=time.monotonic(); DEADLINE=START+60
OUT=Path('/mnt/development/projects/evidence/pinkha-w1-original-history-signatures-20261128-attempt1')
BUNDLE=Path('/mnt/development/projects/evidence/migration-final-20261125/native-head-census/original-source-recovery/original156/bundle')
SYNC=Path('/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/attempt2/source/sync')
ORIGINAL_SYNC='c005bd6cde8d8f8a6007c35f06894f3d89f9f07c'
ORIGINAL_ROOT='/mnt/development/projects/worktrees/any-sync-loaded-account-witness-20261123/'
SOURCES=json.loads("[{\"relativePath\":\"commonspace/object/tree/objecttree/changebuilder.go\",\"bytes\":12291,\"sha256\":\"b473107b7a6c514cae9034f4b9593698e312e9c1b553860304a3177f20d8a57b\"},{\"relativePath\":\"commonspace/object/tree/treechangeproto/protos/treechange.proto\",\"bytes\":5086,\"sha256\":\"44deb4d3419da6b1b6edc6bb3d461f703695a0705c44bfd92f07927aa55b717c\"},{\"relativePath\":\"util/cidutil/cid.go\",\"bytes\":541,\"sha256\":\"f55f72aae92e914672a695d9894edbaa42e9bbfd8cabe390fb321c9991b0d7ec\"},{\"relativePath\":\"util/crypto/decode.go\",\"bytes\":1458,\"sha256\":\"6e3c2e8172ea8690d33ddb6b6728ebb13defccce3bfdb88b23f65e266d1770eb\"},{\"relativePath\":\"util/crypto/ed25519.go\",\"bytes\":7211,\"sha256\":\"ab36da0ffbfbc31450cbcf52408cb55ee5fb0bc4c97e8bee604ea5b74d70ecfd\"},{\"relativePath\":\"util/crypto/key.go\",\"bytes\":2261,\"sha256\":\"54c38e3337023bfef567f4841b794469a81806a7cf1b1f24d0b263f1cd28adb3\"},{\"relativePath\":\"util/crypto/keystorage.go\",\"bytes\":1022,\"sha256\":\"b1f782b6a0f614ea8a6245522fe57402e2746d58c37604747f931e153b0f58b9\"},{\"relativePath\":\"util/crypto/cryptoproto/crypto.pb.go\",\"bytes\":5009,\"sha256\":\"0646f73d93f96515b10299f7feb7b5ba43d5d015b55f9ac63979b95793bfbcc4\"},{\"relativePath\":\"util/crypto/cryptoproto/crypto_vtproto.pb.go\",\"bytes\":3987,\"sha256\":\"23a6a8f53e82456e0a3264bb30808649a5a140c16c2adc7b6c6062ad6bafc9cd\"}]")
INPUTS=[]
RESULT={'schema':'pinkha-original315-cid161-signatures-v1','status':'FAIL','accountOpened':False,'accountExtracted':False,'privateKeyConsumed':False,'privateArchiveOpened':False,'payloadDecryptionAttempted':False,'historySemanticsValidated':False,'nativeHistoryReaderExecuted':False,'aclAuthorizationValidated':False,'sourceAdmissionPromoted':False,'original182Rerun':False,'nativeBuilds':0,'nativeTests':0,'children':0,'externalNetworkActions':0,'errors':[]}
CREATED=False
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
try:
 resource.setrlimit(resource.RLIMIT_AS,(384*1024**2,384*1024**2))
 resource.setrlimit(resource.RLIMIT_CPU,(45,50))
 resource.setrlimit(resource.RLIMIT_FSIZE,(4*1024**2,4*1024**2))
 need(os.geteuid()==0 and os.uname().nodename=='torah-social','authorized Oracle host')
 need(__debug__ and sys.flags.optimize==0,'all inherited decoder assertions enabled')
 need(len(sys.argv)==3 and len(sys.argv[1])==64 and sys.argv[2].isdigit(),'exact controller invocation')
 controller=load_exact(Path(__file__),int(sys.argv[2]),sys.argv[1],register=False)
 need(8192<=len(controller)<=65536,'bounded controller')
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
  need(len(matches)==1,'repository-qualified original source row')
  row=matches[0]
  need(row[4]==source['sha256'] and int(row[3][6])==source['bytes'] and row[6]['commit']==ORIGINAL_SYNC,'original/current source byte correspondence')
  load_exact(SYNC/source['relativePath'],source['bytes'],source['sha256'],keep=False)
  joined.append(dict(source,originalManifestPath=row[0],originalNativeGitCommit=row[6]['commit'],originalGitBlob=row[6]['git_blob_sha1']))
 del metadata,all_original,source_metadata_raw
 tick()
 header_raw=load_exact('/var/lib/pinkha-w1-functional-migration-20261127/original156-source-history-headers1/result.json',283116,'52c1116d78f171aa3ae7d18e8e44a965c7321351055affeef5b52d3627a95c96')
 retained=json.loads(header_raw)
 need(retained['status']=='PASS_ORIGINAL_NATIVE_HISTORY_ENVELOPE_HEADERS_ONLY' and retained['independentSignatureVerification'] is False and retained['historySemanticsValidated'] is False,'retained header scope unchanged')
 need(retained['controllerSHA256']=='873a8da71045d0e5f1f41bfe8ed1b71143d2b934d5a5c65966d6f9791d86ee34','exact bounded decoder donor')
 manifest_raw=load_exact(BUNDLE/'manifest.json',247643,'cbfb3aa1fd89707138adeccbce7389c40dc0a993f2285f6e517120e4e4239ed4')
 witness=load_exact(BUNDLE/'native-source-rows.witness',443179,'31e69a8801070274f01ff0dd2f2899c81fae3e0fb70933a2984017ecae8846ec')
 manifest=json.loads(manifest_raw);native=manifest['Receipt']['Source']['source']['native']
 need(manifest['SourceRows']['Path']=='native-source-rows.witness' and manifest['SourceRows']['Bytes']==len(witness) and manifest['SourceRows']['SHA256']==sha(witness),'exact manifest witness authority')
 need(native['Encoding']=='anyenc-v1.0.3-decoded-value-roundtrip-v1' and native['WitnessSHA256']==sha(witness),'native witness encoding')
 reader=Framed(witness)
 need(reader.field(128)==b'pinkha-localstore-witness-v1' and reader.field(128)==b'anyenc-v1.0.3-decoded-value-roundtrip-v1' and reader.field(128)==b'heart-owned-local-store-v1','closed framing')
 owner=reader.field(32);space=reader.field(4096)
 need(len(owner)==32 and sha(owner)==native['OwnerSHA256'] and sha(space)==native['SpaceSHA256']=='b8a6fd56b502aca4a9f28783974fe33a4dc9313320f8fdffe2041ab8e95c19df','original owner and space hash authority')
 need(reader.number()==native['Generation'],'original witness generation')
 count=reader.number();need(count==native['Collections']==len(native['CollectionCoverage'])==6,'closed collection count')
 changes=[];coverage=[];previous_name=b''
 for index in range(count):
  name=reader.field(4096);need(name>previous_name,'sorted unique collections');previous_name=name
  row_count=reader.number();need(row_count<=477,'bounded original rows')
  previous_id=b'';total=0
  for _ in range(row_count):
   row_id=reader.field(443179);row_value=reader.field(443179)
   need(row_id>previous_id,'sorted unique rows');previous_id=row_id;total+=len(row_value)
   if name==b'changes':changes.append((row_id,row_value))
  declared=native['CollectionCoverage'][index]
  need(declared['NameSHA256']==sha(name) and declared['Rows']==row_count and declared['EncodedValueBytes']==total,'exact full collection coverage')
  coverage.append({'nameSHA256':sha(name),'rows':row_count,'encodedValueBytes':total})
 need(reader.offset==len(witness) and sum(x['rows'] for x in coverage)==native['Rows']==477 and sum(x['encodedValueBytes'] for x in coverage)==native['EncodedValueBytes'],'whole closed original witness')
 need(len(changes)==315,'exact original change count')
 trees={x['ObjectID'].encode() for x in manifest['Trees']};need(len(trees)==len(manifest['Trees'])==157,'original157trees')
 import cryptography
 from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
 from cryptography.exceptions import InvalidSignature
 from cryptography.hazmat.backends import default_backend
 vectors=[
  ('d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a','','e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e0652249015555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b'),
  ('3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c','72','92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00')
 ]
 for pubhex,msghex,sighex in vectors:
  pub=Ed25519PublicKey.from_public_bytes(bytes.fromhex(pubhex));msg=bytes.fromhex(msghex);sig=bytes.fromhex(sighex)
  pub.verify(sig,msg)
  must_reject(lambda:pub.verify(flip(sig),msg),(InvalidSignature,))
  must_reject(lambda:pub.verify(sig,msg+b'\x00'),(InvalidSignature,))
 controls={'rfc8032Positive':2,'rfc8032Negative':4,'storedRawCIDCorruption':0,'signedPayloadCorruption':0,'storedSignatureCorruption':0,'wrongDeclaredPublicKey':0,'truncatedSignature':0,'keyProtoWrongType':0,'keyProtoDuplicateData':0}
 decoded=[];proof=[];ids=set();roots=set();pubkeys=set();signed=derived=0
 for index,(row_id,raw_value) in enumerate(changes):
  if index%32==0:tick()
  value=decode_anyenc(raw_value);need(value[0]==7,'native change row object')
  fields=dict(value[1])
  def typed(name,kind):
   need(fields[name.encode()][0]==kind,'native typed change field')
   return fields[name.encode()][1]
  identity,tree,raw_change=typed('id',3),typed('t',3),typed('r',8)
  need(row_id==b'\x03'+identity+b'\x00' and identity not in ids and tree in trees,'original routing identity')
  ids.add(identity)
  need(cid(raw_change)==identity,'original exact CIDv1 dag-cbor sha2-256')
  need(cid(flip(raw_change))!=identity,'raw CID tamper rejection');controls['storedRawCIDCorruption']+=1
  envelope=protobuf(raw_change,{1:2,2:2});payload,signature=single(envelope,1),single(envelope,2);need(payload,'nonempty signed payload')
  root=identity==tree
  if root:
   roots.add(tree)
   h=protobuf(payload,{1:2,2:2,3:2,4:0,5:2,6:2,7:2,8:0,9:2})
   for f in h:single(h,f)
   read_key=b'';body=single(h,7);predecessor=[];snapshot=False;is_derived=bool(single(h,8,0));identity_proto=single(h,6)
   body_kind='root-change-type-payload-not-history-change'
  else:
   h=protobuf(payload,{1:2,2:2,3:2,4:2,5:2,6:0,7:2,8:0,9:2})
   for f in h:
    if f!=1:single(h,f)
   read_key=single(h,5);need(len(read_key)<=4096 and b'\x00' not in read_key,'bounded read key identifier');read_key.decode('utf-8')
   body=single(h,4);predecessor=h.get(1,[]);need(len(predecessor)==len(set(predecessor))<=10000,'unique bounded predecessor IDs')
   snapshot=bool(single(h,8,0));is_derived=False;identity_proto=single(h,7)
   body_kind='requires-matching-read-key' if read_key else 'unencrypted-change-by-native-header-contract'
  base={'sourceChangeIDSHA256':sha(identity),'sourceTreeIDSHA256':sha(tree),'nativeStoredRowSHA256':sha(raw_value),'rawChangeSHA256':sha(raw_change),'rawPayloadSHA256':sha(payload),'signatureBytes':len(signature),'isRootChange':root,'isDerivedRoot':is_derived,'isSnapshotChange':snapshot,'bodyBytes':len(body),'bodySHA256':sha(body),'bodyInterpretation':body_kind,'readKeyIDSHA256':sha(read_key) if read_key else None,'predecessorCount':len(predecessor)}
  decoded.append(base)
  rowproof={'sourceChangeIDSHA256':sha(identity),'rawChangeSHA256':sha(raw_change),'cidVerified':True,'isDerivedRoot':is_derived}
  if is_derived:
   need(root and not signature and not identity_proto,'original unsigned derived-root contract')
   derived+=1;rowproof['signatureMode']='unsigned-derived-root-not-a-signature-verification'
  else:
   public_bytes=public_key_from_proto(identity_proto);need(len(signature)==64,'exact original Ed25519 signature size')
   pub=Ed25519PublicKey.from_public_bytes(public_bytes)
   pub.verify(signature,payload)
   must_reject(lambda:pub.verify(signature,flip(payload)),(InvalidSignature,));controls['signedPayloadCorruption']+=1
   must_reject(lambda:pub.verify(flip(signature),payload),(InvalidSignature,));controls['storedSignatureCorruption']+=1
   must_reject(lambda:Ed25519PublicKey.from_public_bytes(flip(public_bytes)).verify(signature,payload),(InvalidSignature,));controls['wrongDeclaredPublicKey']+=1
   must_reject(lambda:pub.verify(signature[:-1],payload),(InvalidSignature,));controls['truncatedSignature']+=1
   must_reject(lambda:public_key_from_proto(b'\x08\x01\x12\x20'+public_bytes),(RuntimeError,));controls['keyProtoWrongType']+=1
   must_reject(lambda:public_key_from_proto(b'\x12\x20'+public_bytes+b'\x12\x20'+public_bytes),(AssertionError,));controls['keyProtoDuplicateData']+=1
   pubkeys.add(sha(public_bytes));signed+=1
   rowproof.update(signatureMode='ed25519-public-signature-verified',declaredPublicKeySHA256=sha(public_bytes),signatureSHA256=sha(signature))
  proof.append(rowproof)
 need(roots==trees and signed==161 and derived==154,'all original signed and derived rows accounted without skips')
 need(decoded==retained['changeHeaders'],'all315 retained header rows matched exactly')
 need(retained['nativeChangeRowCount']==315 and retained['rootChangeCount']==157 and retained['nonRootChangeCount']==158 and retained['encryptedSnapshotChangeCount']==156 and retained['encryptedBodyBytes']==216043,'exact retained header scope')
 need(controls=={'rfc8032Positive':2,'rfc8032Negative':4,'storedRawCIDCorruption':315,'signedPayloadCorruption':161,'storedSignatureCorruption':161,'wrongDeclaredPublicKey':161,'truncatedSignature':161,'keyProtoWrongType':161,'keyProtoDuplicateData':161},'all negative controls executed')
 for pin in INPUTS:
  need(ident(Path(pin['path']).lstat())==pin['identity'],'final original full metadata')
  load_exact(pin['path'],pin['bytes'],pin['sha256'],keep=False,register=False)
 RESULT.update(status='PASS_ORIGINAL315_CIDS_AND161_PUBLIC_SIGNATURES',nativeChangeRowCount=315,cidsVerified=315,signedRowsVerified=161,signedOrdinaryRoots=3,signedNonRoots=158,unsignedDerivedRoots=154,distinctDeclaredPublicKeys=len(pubkeys),signedPublicKeyHashes=sorted(pubkeys),retainedHeader315ExactJoin=True,retainedHeaderReceiptSHA256='52c1116d78f171aa3ae7d18e8e44a965c7321351055affeef5b52d3627a95c96',encryptedSnapshotSemanticsStillUnverified=156,originalSourceCorrespondence=joined,originalSourceColumnNames=columns,originalSyncCommit=ORIGINAL_SYNC,pureDecoderDonorSHA256='873a8da71045d0e5f1f41bfe8ed1b71143d2b934d5a5c65966d6f9791d86ee34',publicKeyFields={'RootChange':6,'TreeChange':7,'KeyType':1,'KeyData':2,'Ed25519PublicType':0},cidEncoding='CIDv1/dag-cbor(0x71)/sha2-256(0x12)/base32lower',negativeControls=controls,rfcControlSource='https://www.rfc-editor.org/rfc/rfc8032#section-7.1',cryptoRuntime={'python':sys.version,'cryptography':cryptography.__version__,'openssl':default_backend().openssl_version_text()},signatureValidityDoesNotEstablishACLAuthorization=True,sourceWitnessManifestHeadersAndNineSourcesUnchanged=True,immutableInputs=INPUTS,perChangeProof=proof,controllerSHA256=sha(controller),seconds=time.monotonic()-START,endedAtUTC=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
 os.mkdir(OUT,0o700);CREATED=True;os.chown(OUT,0,0);os.chmod(OUT,0o700)
 controller_receipt=write_new('verify_original_signatures.py',controller)
 RESULT['retainedController']=controller_receipt
 result_receipt=write_new('result.json',(json.dumps(RESULT,sort_keys=True,indent=2)+'\n').encode())
 fd=os.open(OUT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
 try:os.fsync(fd)
 finally:os.close(fd)
 print(json.dumps({'status':RESULT['status'],'result':result_receipt,'cidsVerified':315,'signedRowsVerified':161,'unsignedDerivedRoots':154,'declaredPublicKeys':len(pubkeys),'controls':controls,'originalHeaders315ExactJoin':True,'decryptionAttempted':False,'aclAuthorizationValidated':False,'nativeHistoryReaderExecuted':False,'seconds':RESULT['seconds']},sort_keys=True))
except BaseException as exc:
 RESULT['errors'].append({'type':type(exc).__name__,'message':str(exc)})
 RESULT['status']='FAIL_ORIGINAL_HISTORY_PUBLIC_SIGNATURE_VERIFICATION'
 fail={'status':RESULT['status'],'outputCreated':CREATED,'errors':RESULT['errors'],'immutableInputsObserved':len(INPUTS),'originalDataMutations':0,'nativeInvocations':0,'seconds':time.monotonic()-START}
 print(json.dumps(fail,sort_keys=True))
 raise
