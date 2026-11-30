#!/usr/bin/env python3
"""Read-only prerequisite reuse for one current SDK827 journal run.

This module has no import-time I/O, producer invocation, process probe, output
write or cache payload read. Original successful jobs and exact terminal streams
qualify provisional artifacts. The caller owns resource admission, one command,
all behavioral acceptance and terminal persistence.
"""
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import types
import zlib

PREP=Path("/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1")
SOURCE="/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate"
GNU_OUTPUT=Path('/var/lib/pinkha-c-journal68-gnu-seam-20261129-attempt1')
CAPTURE_OUTPUT=Path('/var/lib/pinkha-c-journal68-sdk827-inputs-20261129-capture1')
CAPTURE_SOURCE={'gitBlob':'8bf96e1569fe6f6892007dae17782b9c1f4455ea','bytes':966400,
 'sha256':'7d8521b290ab992d745beb3fb7e83237611917c2ddb2d38321a68075de099e5b'}
PINS={"CAPTURE_PACKET":{"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1/capture-packet.json","bytes":927162,"sha256":"8569554a1907090332a613bc132d6bdb5c2c689f27bd8148a8e2f7b8ed10e641","gitBlob":"dd7cd0aa89ecf56719802f9b9244e66e80e5279b"},"GNU_PACKET":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation1/gnu-packet.json","bytes":152926,"sha256":"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1","gitBlob":"3ae427536cdb2de7d72bde27047cfb2973c958e3"},"GNU_CORE":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation1/gnu_inputs.py","bytes":34772,"sha256":"14825ad338802500a19c477b387f3fa3886e62a5565912e60c51a38e5b2f857e","gitBlob":"5abcdf7471f3e4730ff3655c40985f7a0a05e61e"},"GNU_PARENT":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation1/gnu_seam.py","bytes":53364,"sha256":"96bc0d3ade06b5597012fd9f3f7804870c69e77a36ff5dde8792d5869a6f82f9","gitBlob":"d3a1ef5e79a7569b2791044e642504b87e09a145"},"GNU_SUPERVISOR":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation1/gnu_boundary_probe.py","bytes":83387,"sha256":"c471e28840abfe3f32c11eaa628a545cf4f37ed6dc8a6dfb258ff80d4a4d1450","gitBlob":"611b360ee1aff0a029b11423315c9973d9dd55fa"},"CACHE_LIBRARY":{"path":"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/plain_cache_origin_transition.py","bytes":58310,"sha256":"d708b3bfadaf7e301805dc909aab93e13d8cae6025f7f69f46c9bf6a04d68294","gitBlob":"02bf55dfaac52466c5e3585c984d7ec4353862a2"},"CACHE_RECEIPT":{"path":"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/cache-origin-admission.json","bytes":13982,"sha256":"b3024bc30c2fc46d2bcf8c9697a31695df1cbbd68e21fc56eacdca3b2be46505"},"CACHE_JOB":{"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1/cache-origin-original-job.json","bytes":1031,"sha256":"e4170ebc7567a4d53ea3ba7ec00e5a2817dcb7dad6411be506e809f7dae5edcf","gitBlob":"abfbcb566bc764de950249304e33004bf645df62"},"CACHE_QUALIFICATION":{"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1/cache-origin-qualification.json","bytes":9397,"sha256":"7b65ca5b8d011c920f7b8c0a8c14b2fedac0e04dbfef67d70ad9e5875bb64acb","gitBlob":"75d8b8367a56a38ad852c597298b825542a0235b"},"SELECTION":{"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1/selection.json","bytes":9788,"sha256":"dea71d0a02419c607ea6af32885d5bdf079d6c2625f2bc16b5283a3b17388fa1","gitBlob":"438b623ce14caf4f5803a4fd0dc92903fbe70c75"}}
F9_PIN={'bytes':9527,'sha256':'f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56',
 'gitBlob':'e2155f395e5839ba0f8ed41e1057b9a228415f2c'}
RULE_SHA256='252544bde5cb70f0d11ae322100896c84a112bced086c627c4851cabe65b048c'
CONTINUITY='\nSentinelX continuity: this conversation has accumulated resumable work. Consider calling sentinel_context_save(data=<compact operational state>) to create a portable SXC.'
READ_LIMIT=67108864

def require(value,message):
    if not value:
        raise RuntimeError('journal prerequisites: '+message)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,
                      allow_nan=False).encode('ascii')

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def full11(s):
    return [str(s.st_dev),str(s.st_ino),str(s.st_mode),str(s.st_uid),str(s.st_gid),
            str(s.st_nlink),str(s.st_size),str(s.st_blocks),str(s.st_atime_ns),
            str(s.st_mtime_ns),str(s.st_ctime_ns)]

def metadata_shape(value):
    require(type(value) is list and len(value)==11 and
            all(type(x) is str and re.fullmatch('0|[1-9][0-9]*',x) for x in value),
            'eleven exact nonnegative decimal metadata strings')

def unique(pairs):
    result={}
    for key,value in pairs:
        require(key not in result,'duplicate JSON member')
        result[key]=value
    return result

def parse(raw):
    require(type(raw) is bytes and 0<len(raw)<=8388608,'bounded complete JSON')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(RuntimeError('nonfinite JSON')))

def original_envelope(raw):
    # The original provider body is preserved literally, including this one
    # documented continuity suffix when present. No arbitrary tail is ignored.
    text=raw.decode('utf-8')
    decoder=json.JSONDecoder(object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(RuntimeError('nonfinite JSON')))
    value,end=decoder.raw_decode(text)
    require(text[end:] in ('','\n',CONTINUITY,CONTINUITY+'\n'),
            'closed original provider framing')
    return value

def record(raw):
    require(type(raw) is str and len(raw.encode('utf-8'))<=32768,
            'bounded original sole terminal stream')
    encoded=raw.encode('utf-8')
    value=parse(encoded)
    require(encoded in (canonical(value),canonical(value)+b'\n'),
            'exact sole canonical terminal JSON with optional provider-trimmed LF')
    return value

def pin3(value,path=None,maximum=8388608):
    require(type(value) is dict and set(value)=={'path','bytes','sha256'} and
            type(value['path']) is str and value['path'].startswith('/') and
            len(value['path'])<=4096 and type(value['bytes']) is int and
            0<value['bytes']<=maximum and type(value['sha256']) is str and
            re.fullmatch('[0-9a-f]{64}',value['sha256']) and
            value['sha256']!='0'*64 and (path is None or value['path']==str(path)),
            'closed independently supplied whole physical pin')
    return dict(value)

def only_pin(value):
    return {key:value[key] for key in ('path','bytes','sha256')}

def git_hash(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

def load_library(raw,path,name):
    module=types.ModuleType(name)
    module.__file__=str(path)
    exec(compile(raw,str(path),'exec',dont_inherit=True,optimize=0),module.__dict__)
    return module

class Reader:
    def __init__(self,checkpoint):
        require(callable(checkpoint),'explicit caller checkpoint')
        self.checkpoint=checkpoint
        self.pins={}
        self.read_bytes=0

    def tick(self):
        require(self.checkpoint() is None,'checkpoint returns None or raises')

    def opened(self,path,flags):
        path=Path(path)
        require(path.is_absolute() and len(path.parts)<=64 and
                '..' not in path.parts and '.' not in path.parts and
                '\\' not in str(path),'bounded physical absolute path')
        fd=os.open('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
        try:
            if str(path)=='/':
                result,fd=fd,None
                return result
            for name in path.parts[1:-1]:
                self.tick()
                nxt=os.open(name,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
                os.close(fd)
                fd=nxt
            return os.open(path.name,flags|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
        finally:
            if fd is not None:
                os.close(fd)

    def meta(self,path,directory=False):
        fd=self.opened(path,os.O_PATH|(os.O_DIRECTORY if directory else 0))
        try:
            result=full11(os.fstat(fd))
            metadata_shape(result)
            return result
        finally:
            os.close(fd)

    def read(self,pin,private=True,register=True,expected=None):
        pin=pin3(pin)
        self.tick()
        require(len(self.pins)<256 or pin['path'] in self.pins,'bounded immutable controls')
        before=self.meta(pin['path'])
        fd=self.opened(pin['path'],os.O_RDONLY|os.O_NOATIME|os.O_NONBLOCK)
        try:
            st=os.fstat(fd)
            require(full11(st)==before and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and
                    st.st_size==pin['bytes'] and
                    (not private or st.st_uid==st.st_gid==0 and stat.S_IMODE(st.st_mode)==0o600),
                    'exact regular control before/open identity and optional private ownership')
            wanted=expected or self.pins.get(pin['path'],{}).get('metadata11')
            require(wanted is None or before==wanted,'same prior full control metadata')
            raw=bytearray()
            while len(raw)<=pin['bytes']:
                self.tick()
                count=min(65536,pin['bytes']-len(raw)+1)
                require(self.read_bytes+count<=READ_LIMIT,'prospective total control read bound')
                part=os.read(fd,count)
                self.read_bytes+=len(part)
                if not part:
                    break
                raw.extend(part)
            require(len(raw)==pin['bytes'] and hashlib.sha256(raw).hexdigest()==pin['sha256']
                    and full11(os.fstat(fd))==before==self.meta(pin['path']),
                    'whole NOATIME control hash and before/open/after/name identity')
        finally:
            os.close(fd)
        out={**pin,'metadata11':before}
        if register:
            previous=self.pins.get(pin['path'])
            require(previous is None or previous==out,'one immutable pin per current path')
            self.pins[pin['path']]=out
        return bytes(raw),out

    def fixed(self,name):
        expected=PINS[name]
        raw,pin=self.read(only_pin(expected))
        require('gitBlob' not in expected or git_hash(raw)==expected['gitBlob'],
                'fixed complete Git source/control identity')
        return raw,pin

    def audit(self):
        # At most two lifetime whole-control audits; source/cache payloads are
        # represented separately and are never fed to this routine.
        for pin in list(self.pins.values()):
            self.read(only_pin(pin),private=False,expected=pin['metadata11'])
        return {'files':len(self.pins),'allWholeHashesAndFull11Equal':True}

def inflate(compressed,count,sha,crc=None,isize=None,newline=True):
    require(type(count) is int and 0<count<=4194304 and
            18<=len(compressed)<=4194304,'bounded exact original gzip/raw')
    decoder=zlib.decompressobj(31)
    raw=decoder.decompress(compressed,4194305)
    require(len(raw)==count and decoder.eof and not decoder.unused_data and
            not decoder.unconsumed_tail and decoder.flush()==b'' and
            hashlib.sha256(raw).hexdigest()==sha,'one whole SHA-qualified gzip member')
    trailer=struct.unpack('<II',compressed[-8:])
    require(trailer==(zlib.crc32(raw)&0xffffffff,len(raw)) and
            (crc is None or trailer==(crc,isize)),'actual CRC/ISIZE')
    value=parse(raw)
    require(type(newline) is bool and raw==canonical(value)+(b'\n' if newline else b''),
            'exact producer-specific canonical raw framing')
    return value

def background(raw,expected):
    require(type(expected) is dict and set(expected)=={'id','timeoutSeconds'} and
            type(expected['id']) is str and re.fullmatch('job_[0-9a-f]+',expected['id']) and
            expected['timeoutSeconds'] in (90,100),'closed independently supplied original job')
    value=original_envelope(raw)
    require(type(value) is dict and set(value)=={'ok','job'} and value['ok'] is True,
            'original notifications_get envelope')
    job=value['job']
    require(type(job) is dict and job['id']==expected['id'] and
            job['type']=='job_result' and job['tool']=='script_run' and
            job['source']=='script_run@host_299cf75f6b338ecd' and
            job['host']=='host_299cf75f6b338ecd' and job['status']=='succeeded' and
            type(job['exit_code']) is int and job['exit_code']==0 and
            job['error'] is None and job['output_truncated'] is False and
            job['timeout_s']==expected['timeoutSeconds'] and
            type(job['duration_s']) in (int,float) and
            0<=job['duration_s']<=expected['timeoutSeconds'],'actual original successful nontruncated job')
    return record(job['output'])

def capture_job(raw,expected):
    require(type(expected) is dict and set(expected)=={'command','source','maximumSeconds'} and
            expected['source']==CAPTURE_SOURCE and expected['maximumSeconds']==60 and
            type(expected['command']) is list and len(expected['command'])==4 and
            expected['command'][:3]==['python3','-c',
             "import runpy, sys; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"] and
            re.fullmatch('/var/lib/sentinelx/uploads/\\.sentinelx_uploads/script_job_[0-9a-f]+/[^/]+\\.py',
                         expected['command'][3]),'independent exact original capture dispatch')
    value=original_envelope(raw)
    require(type(value) is dict and value['ok'] is True and value['interpreter']=='python3' and
            value['sudo'] is False and value['cwd']=='/mnt/development/projects' and
            value['cleanup'] is True and value['command']==expected['command'] and
            type(value['returncode']) is int and value['returncode']==0 and
            type(value['duration']) in (int,float) and 0<=value['duration']<=60 and
            value.get('error') is None and value.get('output_truncated',False) is False,
            'complete successful original foreground capture envelope')
    return record(value['output'])

def qualify_capture(reader,pointer,packet):
    require(pointer['schema']=='pinkha-c-journal68-sdk827-owned-input-capture-v1' and
            pointer['status']=='PASS_SDK827_PUBLIC_INPUT_CAPTURE_NOT_RUNTIME_ACCEPTANCE' and
            pointer['rawResultStatus']=='PASS_SDK827_PUBLIC_INPUT_REUSE_NOT_RUNTIME_ACCEPTANCE' and
            pointer['packet']=={k:PINS['CAPTURE_PACKET'][k] for k in ('bytes','sha256')} and
            pointer['postCaptureInputAudit'] is True and
            pointer['postCaptureSDKMembershipAudit'] is True and
            pointer['expectedInputCount']==2920 and pointer['expectedSDKFiles']==827 and
            pointer['allOwnedDescriptorsClosed'] is True and not pointer['descriptorCleanupErrors']
            and pointer['error'] is None and pointer['runtimeAdmission'] is False and
            all(pointer[k]==0 for k in ('compilerInvocations','testMethodsExecuted','children')),
            'complete original post-persistence capture success')
    capture=pointer['capture']
    pin=pin3(only_pin(capture),CAPTURE_OUTPUT/'inputs.json.gz',4194304)
    require(capture['wholeNOATIMEReadbackAndMetadataEqual'] is True and
            capture['readbackBytes']==pin['bytes'] and
            capture['fsyncFileDirectoryAndParent'] is True and
            0<capture['ownedAllocatedBytes']<=8388608 and
            capture['rootOwner5']==capture['directoryMetadata11'][:5] and
            capture['rootOwner5'][0]=='2049' and
            capture['rootOwner5'][2:]==['16832','0','0'] and
            reader.meta(CAPTURE_OUTPUT,True)==capture['directoryMetadata11'],
            'whole original capture ownership/persistence identity')
    compressed,actual=reader.read(pin,expected=capture['metadata11'])
    value=inflate(compressed,capture['rawBytes'],capture['rawSHA256'],newline=False)
    require(value['schema']=='pinkha-c-journal68-sdk827-full11-reuse-observation-v1' and
            value['status']=='PASS_SDK827_PUBLIC_INPUT_REUSE_NOT_RUNTIME_ACCEPTANCE' and
            value['packet']==pointer['packet'] and value.get('error') is None and
            value['newRows']==[] and value['scannedRows']==value['completedRows']==2920 and
            value['retainedIdentityFieldsIgnored'] is False and
            value['runtimeAdmission'] is False and
            value['qualifiedPriorWitnesses']==packet['witnesses'] and
            value['currentGraph']==packet['graph'] and
            value['currentSelection']==packet['selection'] and
            value['descriptorCleanupErrors']==[] and
            all(value[k]==0 for k in ('cachePayloadBytesRead','compilerInvocations',
                                     'testMethodsExecuted','children','newPayloadBytesRead')),
            'complete exact current SDK827 observation, no new/unproven input')
    for key in ('metadataScanComplete','beforeOpenAfterFinalEqual',
            'initialScanThroughFinalFull11Equal','retainedUnchangedFull11Exact',
            'retainedStableIdentityAndExpectedBytesSHAExact',
            'refreshedOldAndCurrentMetadataExplicit','refreshedExpectedBytesAndHashesEqual',
            'all69GoModSumChecksEqual','allFivePkgIncludeInputsJoined',
            'allSDK827NamesAndCurrentIdentitiesJoined','allOwnedDescriptorsClosed'):
        require(value[key] is True,'complete capture predicate '+key)
    rows=packet['rows']
    require(len(rows)==2920 and value['fixedPathVectorSHA256']==digest([x[0] for x in rows]),
            'exact complete fixed path vector')
    seen=set()
    metas={}
    unchanged=[]
    refreshed=[]
    for row in value['reusedRows']:
        reader.tick()
        require(type(row) is list and len(row)==1 and type(row[0]) is int and
                0<=row[0]<2920 and row[0] not in seen,'unique retained-row index')
        index=row[0]
        seen.add(index)
        meta=list(rows[index][4])
        metadata_shape(meta)
        metas[index]=meta
        unchanged.append([index,rows[index][2],rows[index][3],meta])
    for row in value['refreshedRows']:
        reader.tick()
        require(type(row) is list and len(row)==3 and type(row[0]) is int and
                0<=row[0]<2920 and row[0] not in seen,'unique genuinely refreshed-row index')
        index,meta,changed=row
        metadata_shape(meta)
        require(meta[:8]==rows[index][4][:8] and type(changed) is list and changed and
                changed==[k for k in range(11) if meta[k]!=rows[index][4][k]] and
                all(k in (8,9,10) for k in changed),'only explicit timestamp changes with fixed identity/bytes')
        seen.add(index)
        metas[index]=list(meta)
        refreshed.append([index,rows[index][2],rows[index][3],list(meta)])
    require(seen==set(range(2920)) and
            unchanged==sorted(unchanged,key=lambda x:x[0]) and
            refreshed==sorted(refreshed,key=lambda x:x[0]),'complete ordered disjoint capture partition')
    all_pins=[[i,rows[i][2],rows[i][3],metas[i]] for i in range(2920)]
    require(digest(all_pins)==value['allInputPinsSHA256'] and
            digest(unchanged)==value['reusedInputPinsSHA256'] and
            digest(refreshed)==value['refreshedInputPinsSHA256'] and
            len(refreshed)==value['plannedRefreshedCount'] and
            sum(x[1] for x in refreshed)==value['payloadBytesRead']==
              value['refreshedPayloadBytesRead']==value['plannedPayloadBytes']==pointer['sourcePayloadBytesRead']
            and value['payloadBytesRead']+len(refreshed)<=134217728,
            'all complete byte-witness vectors and bounded genuine refresh accounting')
    ns=dict(value['namespaces'])
    require(len(ns)==len(value['namespaces'])==701 and
            set(ns)=={x[0] for x in packet['namespaces']},'all finite captured namespaces')
    for path,owner in packet['namespaces']:
        metadata_shape(ns[path])
        require(ns[path][:5]==owner,'same retained namespace owner')
    roots=dict(value['sourceRootMetadata11'])
    require(len(roots)==3 and set(roots)=={x[0] for x in packet['anchors']} and
            all(roots[p]==ns[p] and roots[p][:5]==o for p,o in packet['anchors']),
            'complete three-root ownership/namespace join')
    sdk=value['SDKBefore']
    require(sdk==value['SDKBeforeRetention'] and sdk['files']==827 and
            sdk['directories']==57 and sdk['childEntries']==883 and
            sdk['allNamesAndDirectoryMetadataExact'] is True and
            len(sdk['directoryMetadata11'])==57,'full protected SDK membership snapshot')
    for path,meta in sdk['directoryMetadata11']:
        metadata_shape(meta)
        require(meta==ns[path] and meta[0]=='2049' and meta[2:5]==['16832','0','0'],
                'actual SDK directory full11 joins common namespace proof')
    files={rows[i][0]:{'path':rows[i][0],'bytes':rows[i][2],'sha256':rows[i][3],
                      'metadata11':metas[i],'role':rows[i][1]} for i in range(2920)}
    require(len(files)==2920,'unique current fixed physical files')
    return value,files,ns,sdk,actual

def audit_sdk(reader,packet,snapshot):
    expected={SOURCE:{}}
    for row in packet['rows']:
        reader.tick()
        if row[1]!='sdk':
            continue
        require(row[0].startswith(SOURCE+'/'),'fixed protected SDK path')
        path=SOURCE
        parts=row[0][len(SOURCE)+1:].split('/')
        for i,name in enumerate(parts):
            kind='file' if i+1==len(parts) else 'directory'
            require(name not in ('','.','..'),'literal SDK member')
            old=expected[path].get(name)
            require(old is None or old==kind,'no SDK type collision')
            expected[path][name]=kind
            if kind=='directory':
                path+='/'+name
                expected.setdefault(path,{})
    metas=dict(snapshot['directoryMetadata11'])
    require(set(expected)==set(metas) and len(expected)==57,'exact declared SDK directories')
    total=0
    names=[]
    for path in sorted(expected):
        reader.tick()
        require(reader.meta(path,True)==metas[path],'same SDK directory before census')
        fd=reader.opened(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
        try:
            require(full11(os.fstat(fd))==metas[path],'same SDK open directory')
            found=set()
            with os.scandir(fd) as entries:
                for entry in entries:
                    reader.tick()
                    require(total<883 and len(found)<len(expected[path]) and
                            entry.name in expected[path] and entry.name not in found,
                            'incremental closed SDK membership')
                    meta=full11(os.stat(entry.name,dir_fd=fd,follow_symlinks=False))
                    if expected[path][entry.name]=='file':
                        require(meta[0]=='2049' and meta[2:6]==['33152','0','0','1'],
                                'private original regular SDK file')
                    else:
                        require(meta[0]=='2049' and meta[2:5]==['16832','0','0'],
                                'private original SDK directory')
                    found.add(entry.name)
                    total+=1
            require(found==set(expected[path]) and full11(os.fstat(fd))==metas[path]
                    ==reader.meta(path,True),'full SDK before/open/after/name identity')
            names.append([path,sorted(found)])
        finally:
            os.close(fd)
    require(total==883 and digest(names)==snapshot['directoryNamesSHA256'],
            'same complete original SDK name vector')
    return {'files':827,'directories':57,'entries':883,'fullMetadataAndNamesEqual':True}

def normal_f9(row,started,argv):
    require(type(row) is dict and row['argv']==argv and row['cwd']=='/var/lib' and
            type(row['pid']) is int and row['pid']>0 and row['exitCode']==0 and
            row['processGroupAbsent'] is True and row['forcedCleanup'] is False and
            not row['signals'] and not row['cleanupErrors'] and row['stopReason'] is None and
            'originalError' not in row and 'retentionError' not in row and
            started['pid']==row['pid'] and started['argv']==argv and started['cwd']=='/var/lib',
            'original unchanged f9 argv/leader/normal closure')

def audit_gnu(reader,ledger,core,packet):
    tick=reader.tick
    opened=reader.opened
    public_meta=reader.meta
    input_checkpoint=reader.tick
    require(type(ledger) is dict and ledger['schema'] == 'pinkha-journal68-gnu-finite-public-inputs-v1'
            and ledger['limits'] == core.LIMITS and
            ledger['futureBuildInputQualification'] is False and
            0 <= ledger['actualPayloadAndELFRangeBytesRead'] <= 234881024,
            'reviewed complete actual input-ledger schema and counters')
    files = ledger['files']
    namespaces = ledger['namespaces']
    links = ledger['symlinks']
    aliases = ledger['logicalAliases']
    require(type(files) is list and len(files) <= 1175 and
            type(namespaces) is list and len(namespaces) <= 1024 and
            type(links) is list and len(links) <= 1024 and
            type(aliases) is list and len(aliases) <= 4096,'finite actual witness counts')
    filemap = {}
    for row in files:
        core.require_pin(row)
        require(row['path'] not in filemap and core.path_allowed(row['path']),
                'unique closed observed physical file path')
        filemap[row['path']] = row
    for source in packet['selectedSources']:
        require(source['path'] in filemap and all(filemap[source['path']][k] == source[k]
                for k in ('bytes','sha256','metadata11')),'all23 exact selected original sources')
    nsmap = {}
    for row in namespaces:
        require(set(row) == {'path','metadata11'} and row['path'] not in nsmap,
                'unique whole namespace witness')
        core.metadata_shape(row['metadata11'])
        path = row['path']
        allowed_ancestors = (*core.SYSTEM_ROOTS,*core.SYSTEM_FILES,*core.PACKAGE_ROOTS)
        require(path == '/' or core.path_allowed(path) or
                any(root.startswith(path+'/') for root in allowed_ancestors),
                'only declared input namespace/ancestor metadata')
        nsmap[path] = row['metadata11']
    require(len({x['path'] for x in links}) == len(links) and
            len({x['path'] for x in aliases}) == len(aliases),'unique links/logical aliases')
    # This is explicit metadata revalidation of the actual child byte witness.
    # It does not seed a new accepted byte ledger or replay GNU/header payloads.
    for _pass in range(2):
        tick()
        checker = core.Inputs(packet['selectedSources'],input_checkpoint)
        for row in files:
            fd,physical = checker.resolve_open(row['path'],os.O_PATH)
            try:
                require(physical == row['path'] and full11(os.fstat(fd)) == row['metadata11'],
                        'all observed files same full11 in final parent namespace')
            finally:
                os.close(fd)
        for row in aliases:
            require(set(row) == {'path','physicalPath'},'closed actual alias row')
            physical = row['physicalPath']
            is_dir = physical in nsmap and physical not in filemap
            fd,resolved = checker.resolve_open(row['path'],os.O_PATH,directory=is_dir)
            try:
                expected = nsmap[physical] if is_dir else filemap[physical]['metadata11']
                require(resolved == physical and full11(os.fstat(fd)) == expected,
                        'every recorded logical path still resolves to exact actual input')
            finally:
                os.close(fd)
        for row in links:
            require(set(row) == {'path','metadata11','targetBase64'} and
                    core.normalized(row['path']) == row['path'],'closed explicit symlink witness')
            core.metadata_shape(row['metadata11'])
            path = Path(row['path'])
            pfd = opened(path.parent,os.O_PATH | os.O_DIRECTORY)
            try:
                before = os.stat(path.name,dir_fd=pfd,follow_symlinks=False)
                require(stat.S_ISLNK(before.st_mode) and full11(before) == row['metadata11'],
                        'same explicit symlink full11 before readlink')
                target = os.readlink(path.name,dir_fd=pfd)
                require(base64.b64encode(os.fsencode(target)).decode('ascii') == row['targetBase64']
                        and full11(os.stat(path.name,dir_fd=pfd,follow_symlinks=False)) == row['metadata11'],
                        'same exact symlink text and complete metadata')
            finally:
                os.close(pfd)
        for path,meta in nsmap.items():
            require(public_meta(path,True) == meta,'all full11 namespace witnesses unchanged')
    return {'mode':'TWO_METADATA_NAME_SYMLINK_PASSES_OF_ACTUAL_CHILD_BYTE_WITNESS',
            'files':len(files),'namespaces':len(namespaces),'symlinks':len(links),
            'aliases':len(aliases),'payloadBytesReread':0,'complete':True}

def qualify_observation(value,terminal,packet,request_pin,controls,row,request,candidate):
    require(value['schema'] == 'pinkha-journal68-gnu-observation-v1' and
            value['status'] == 'PROVISIONAL_GNU_OBSERVATION_CANDIDATE_NOT_JOB_ACCEPTANCE' and
            value['completed'] is True and value['error'] is None and not value['finalErrors'] and
            value['allDirectChildrenReaped'] is True and
            value['childLaunchEffectUncertainCount'] == 0,'complete actual provisional observation')
    require(terminal['schema'] == 'pinkha-journal68-gnu-supervisor-terminal-v1' and
            terminal['status'] == 'SUPERVISOR_OBSERVATION_COMPLETE_REQUIRES_ORIGINAL_F9_AND_JOB' and
            terminal['qualifiedSupervisorOnly'] is True and terminal['error'] is None and
            terminal['allExplicitFDsClosed'] is True and
            all(x is True for x in terminal['finalChecks'].values()),
            'exact qualified supervisor stream after persistence')
    policy = value['policy']
    require(policy['sourceControls'] == value['sourceControls'] and
            policy['sourceControls'] == [request_pin,*controls] and
            policy['syscallRuleCount'] == 50 and policy['syscallRulesSHA256'] == RULE_SHA256 and
            len(policy['negativeControls']) == 15 and
            all(x['passed'] is True for x in policy['negativeControls']) and
            all(int(policy['restrictedStatus'][k],16) == 0 for k in
                ('CapInh','CapPrm','CapEff','CapBnd','CapAmb')) and
            policy['restrictedStatus']['NoNewPrivs'] == '1','original complete policy/source join')
    require(policy['leader']['pid'] == policy['leader']['pgid'] == policy['leader']['sid'] == row['pid']
            and policy['leader']['ppid'] == request['parentProcess']['pid'] and
            policy['parentProcess'] == request['parentProcess'] and
            policy['leader']['startTicks'] > 0 and
            policy['leader'] in candidate['observedOwnedIdentities'] and
            candidate['positiveGroupAbsenceLatched'] is True,
            'original independently sampled leader/parent and latched normal absence; no old PID probe')
    attempts = value['attempts']
    require(type(attempts) is list and 48 <= len(attempts) <= 53 and
            terminal['actualAttempts'] == terminal['actualDirectChildren'] == len(attempts) and
            value['actualDirectChildrenWithHandles'] == len(attempts),
            'complete actual serial action counts')
    metadata = [x for x in attempts if x['kind'] == 'gcc-metadata']
    dependencies = [x for x in attempts if x['kind'] == 'dependency-preprocessor']
    loaders = [x for x in attempts if x['kind'] == 'target-bound-loader-list']
    require(len(metadata) == 15 and len(dependencies) == 33 and len(loaders) <= 5,
            'all fixed48 GCC vectors plus bounded genuine loader actions')
    for expected,actual in zip(packet['metadataCommands'],metadata):
        require(all(actual[k] == expected[k] for k in ('label','argv','cwd','stdin')),
                'unchanged original ordered metadata/dry-run vector')
    for expected,actual in zip(packet['dependencyCommands'],dependencies):
        require(all(actual[k] == expected[k] for k in ('label','argv','cwd','stdin')),
                'unchanged original ordered dependency vector')
    expected_kinds = ['gcc-metadata']*13+['target-bound-loader-list']*len(loaders)+\
                     ['gcc-metadata']*2+['dependency-preprocessor']*33
    require([x['kind'] for x in attempts] == expected_kinds,'exact serial command-family order')
    files = {x['path']:x for x in value['inputLedger']['files']}
    total = 0
    for index,actual in enumerate(attempts):
        require(actual['sequence'] == index and actual['exitCode'] == 0 and
                actual['directReaped'] is True and actual['normalDirectCompletion'] is True and
                actual['forcedCleanup'] is False and not actual['cleanupSignals'] and
                not actual['cleanupErrors'] and all(actual['pipeEOF'].values()) and
                actual['stdinWrittenBytes'] == actual['stdin']['bytes'] and
                0 <= actual['elapsedSeconds'] <= 5,
                'actual normal action/EOF/reap/time proof')
        child = actual['processIdentity']
        require(child['pid'] == actual['pid'] and child['ppid'] == row['pid'] and
                child['pgid'] == child['sid'] == row['pid'] and child['startTicks'] > 0,
                'direct GNU child belongs to exact original group')
        for field in ('stdout','stderr'):
            original = actual[field]
            raw = base64.b64decode(original['base64'],validate=True)
            require(len(raw) == original['bytes'] <= 131072 and
                    hashlib.sha256(raw).hexdigest() == original['sha256'],
                    'complete reversible original command output')
            total += len(raw)
        exe = actual['executable']
        require(exe['path'] in files and all(files[exe['path']][k] == exe[k]
                for k in ('bytes','sha256','metadata11')),'actual executed file wholepin in final ledger')
    require(total == terminal['originalOutputBytes'] == value['actualOriginalActionOutputBytes']
            and total <= 2097152,'exact complete combined original output count')
    for actual in loaders:
        parsed = actual['parsed']
        target,loader = parsed['target'],parsed['loader']
        require(parsed['targetRole'] in ('driver','cc1','as','collect2','ld') and
                target['path'] in files and loader['path'] in files and
                actual['argv'] == [files[target['path']]['elf']['interpreter'],'--list',target['path']]
                and actual['executable'] == loader and actual['cwd'] == '/var/lib',
                'loader invocation bound to that exact target own PT_INTERP')
    require(value['scope'] == {'gnuMetadataAndDependencyActionsOnly':True,'goInvocations':0,
             'cCompilations':0,'assemblerOrLinkerEntries':0,'testEvents':0,
             'sourceOrCacheMutationAuthorized':False,'futureBuildAcceptance':False,
             'reportedNewBytesArePostProbeWitnesses':True},'explicit no-compile/no-test scope')
    return {'fixedGCCActions':48,'loaderActions':len(loaders),'actualActions':len(attempts),
            'originalOutputBytes':total,'originalF9NormalClosure':True,
            'allActualVectorsJoined':True,'noFutureRuntimeAcceptance':True}

GNU_LOADER="import hashlib,os,stat,sys,time\np=sys.argv[1]\nassert len(sys.argv)==5 and p==\"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation1/gnu_boundary_probe.py\"\nassert sys.flags.isolated==1 and sys.flags.optimize==0 and sys.dont_write_bytecode\nd=os.open(\"/\",os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)\ntry:\n for x in p.split(\"/\")[1:-1]:\n  n=os.open(x,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=d)\n  os.close(d);d=n\n f=os.open(p.rsplit(\"/\",1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=d)\n try:\n  s=os.fstat(f)\n  ident=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_uid,v.st_gid,v.st_nlink,v.st_size,v.st_blocks,v.st_atime_ns,v.st_mtime_ns,v.st_ctime_ns)\n  assert stat.S_ISREG(s.st_mode) and s.st_uid==s.st_gid==0 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600 and s.st_size==83387\n  raw=bytearray()\n  while len(raw)<=83387:\n   part=os.read(f,min(65536,83388-len(raw)))\n   if not part:break\n   raw.extend(part)\n  assert len(raw)==83387 and hashlib.sha256(raw).hexdigest()==\"c471e28840abfe3f32c11eaa628a545cf4f37ed6dc8a6dfb258ff80d4a4d1450\"\n  assert ident(os.fstat(f))==ident(s)==ident(os.stat(p.rsplit(\"/\",1)[1],dir_fd=d,follow_symlinks=False))\n finally:os.close(f)\nfinally:os.close(d)\nsys.argv=sys.argv[1:]\nexec(compile(bytes(raw),p,\"exec\"),{\"__name__\":\"__main__\",\"__file__\":p})\n"


def qualify_gnu(reader,inputs):
    require(type(inputs) is dict and set(inputs)=={'originalJob','expectedJob',
            'terminalCandidate','observation'} and inputs['expectedJob']['timeoutSeconds']==90,
            'closed independently supplied GNU originals')
    original_pin=pin3(inputs['originalJob'],PREP/'gnu-original-job.json',65536)
    original,_=reader.read(original_pin)
    final=background(original,inputs['expectedJob'])
    require(final['schema']=='pinkha-journal68-gnu-owner-qualified-stdout-v1' and
            final['status']=='GNU_METADATA_AND_DEPENDENCY_OBSERVATION_COMPLETE_NOT_COMPILE_OR_TEST_ACCEPTANCE'
            and final['actualTestEvents']==0 and
            all(final[k] is True for k in ('allSourcesAndActualInputMetadataRecheckedAfterPersistence',
              'postWriteResourcesQualified','originalGroupClosedNormally',
              'requiresOriginalJobSucceededZeroNontruncated')),
            'exact original post-write GNU final stdout')
    candidate_pin=pin3(inputs['terminalCandidate'],GNU_OUTPUT/'terminal-candidate.json')
    observation_pin=pin3(inputs['observation'],GNU_OUTPUT/'gnu-observation.json.gz',4194304)
    require(only_pin(final['terminalCandidate'])==candidate_pin and
            only_pin(final['observation'])==observation_pin,'independent pins equal original terminal stream')
    raw,candidate_current=reader.read(candidate_pin,expected=final['terminalCandidate']['metadata11'])
    candidate=parse(raw)
    require(raw==canonical(candidate)+b'\n' and
            candidate['schema']=='pinkha-journal68-gnu-owner-candidate-v1' and
            candidate['status']=='PROVISIONAL_GNU_METADATA_CANDIDATE_NOT_ORIGINAL_JOB_ACCEPTANCE' and
            candidate['originalF9Source']==F9_PIN and
            candidate['exactPacket']=={k:PINS['GNU_PACKET'][k] for k in ('bytes','sha256','gitBlob')} and
            candidate['positiveGroupAbsenceLatched'] is True and
            candidate['scope']=={'actualGNUObservationsOnly':True,'goInvocations':0,'cCompilations':0,
               'testEvents':0,'futureJournalOrNativeAcceptance':False,
               'requiresOriginalSuccessfulJobAndFinalStdout':True},
            'unaltered provisional original candidate with separate terminal qualification')
    controls=[]
    decoded={}
    for key in ('GNU_CORE','GNU_PACKET','GNU_PARENT','GNU_SUPERVISOR'):
        body,pin=reader.fixed(key)
        decoded[key]=body
        controls.append(pin)
    require(candidate['sourceControls']==controls,'exact four immutable original GNU controls')
    core=load_library(decoded['GNU_CORE'],PINS['GNU_CORE']['path'],'pinkha_journal_gnu_input_reuse')
    packet=parse(decoded['GNU_PACKET'])
    artifacts=candidate['originalArtifacts']
    paths=[GNU_OUTPUT/'request.json',GNU_OUTPUT/'boundary-ready.json',
           GNU_OUTPUT/'commands'/'gnu-metadata'/'original.log',
           GNU_OUTPUT/'commands'/'gnu-metadata'/'started.json',
           GNU_OUTPUT/'commands'/'gnu-metadata'/'result.json',
           GNU_OUTPUT/'gnu-observation.json.gz']
    require(type(artifacts) is list and len(artifacts)==6 and
            [x['path'] for x in artifacts]==[str(x) for x in paths],
            'closed six original GNU artifacts')
    bodies={}
    for pin,path in zip(artifacts,paths):
        require(set(pin)=={'path','bytes','sha256','metadata11'},'full original artifact pin')
        pin3(only_pin(pin),path)
        body,current=reader.read(only_pin(pin),expected=pin['metadata11'])
        require(current==pin,'whole exact original GNU artifact')
        bodies[str(path)]=body
    request_pin,ready_pin,log_pin,started_pin,result_pin,original_observation=artifacts
    require(original_observation==final['observation'] and
            ready_pin==final['boundaryReady'] and started_pin==final['originalF9Started'] and
            result_pin==final['originalF9Result'] and log_pin==final['originalF9Log'],
            'original job joins all whole f9/boundary/observation artifacts')
    request=parse(bodies[str(paths[0])])
    ready=parse(bodies[str(paths[1])])
    log=bodies[str(paths[2])]
    require(log.endswith(b'\n') and log.count(b'\n')==1,'sole original f9 supervisor stdout')
    terminal=parse(log)
    require(log==canonical(terminal)+b'\n' and terminal==candidate['supervisorOriginalTerminal']
            and terminal['observation']==original_observation and terminal['boundaryReady']==ready_pin,
            'original f9 stream equals complete supervisor terminal')
    value=inflate(bodies[str(paths[5])],terminal['rawBytes'],terminal['rawSHA256'],
                  terminal['gzipCRC32'],terminal['gzipISIZE'])
    started=parse(bodies[str(paths[3])])
    row=parse(bodies[str(paths[4])])
    argv=[request['python']['path'],'-I','-B','-c',GNU_LOADER,
          PINS['GNU_SUPERVISOR']['path'],str(paths[0]),str(request_pin['bytes']),request_pin['sha256']]
    normal_f9(row,started,argv)
    require(row==candidate['originalOwnedCommand'] and row['logSHA256']==log_pin['sha256'],
            'exact original normal f9 row/log')
    require(ready['schema']=='pinkha-journal68-gnu-boundary-ready-v1' and
            ready['status']=='POLICY_ARMED_BEFORE_GNU_NOT_ACTION_OR_JOB_ACCEPTANCE' and
            ready['request']==request_pin and ready['policy']==value['policy'] and
            value['boundaryReady']==ready_pin,'original pre-action policy and whole request')
    qualification=qualify_observation(value,terminal,packet,request_pin,controls,row,request,candidate)
    require(qualification==candidate['commandQualification']==final['qualification'],
            'independent full original GNU command qualification')
    public=audit_gnu(reader,value['inputLedger'],core,packet)
    return {'original':original_pin,'candidate':candidate_current,'observation':original_observation,
            'qualification':qualification,'inputAudit':public},value,core,packet

def runtime_elf_names(reader,value,core,observation):
    # Actual GNU metadata may return an ELF through -print-file-name without
    # executing it. Reuse its whole-byte witness, parsing only bounded ELF ranges.
    # No new path is discovered and no new loader action is made here.
    files={x['path']:x for x in value['inputLedger']['files']}
    elf={}
    range_bytes=0
    def reserve(count):
        require(type(count) is int and count>=0 and range_bytes+count<=8388608,
                'prospective fixed additional ELF-range budget')
    def charge(count):
        nonlocal range_bytes
        range_bytes+=count
        require(range_bytes<=8388608,'bounded actual ELF-range accounting')
    for path,row in files.items():
        reader.tick()
        if row.get('elf') is not None:
            elf[path]=copy.deepcopy(row['elf'])
        elif 'link-metadata' in row['roles'] and base64.b64decode(
                row['first16BytesBase64'],validate=True).startswith(b'\x7fELF'):
            require(reader.meta(path)==row['metadata11'],'same already-qualified link metadata')
            fd=reader.opened(path,os.O_RDONLY|os.O_NOATIME|os.O_NONBLOCK)
            try:
                require(full11(os.fstat(fd))==row['metadata11'],'same exact ELF range descriptor')
                elf[path]=core.elf_metadata(fd,row['bytes'],reader.tick,charge,reserve)
                require(full11(os.fstat(fd))==row['metadata11']==reader.meta(path),
                        'whole-prior-pinned link file stable across finite ELF parsing')
            finally:
                os.close(fd)
    aliases={x['path']:x['physicalPath'] for x in value['inputLedger']['logicalAliases']}
    interpreters=set()
    names=set()
    for path,body in elf.items():
        interpreter=body['interpreter']
        if interpreter:
            require(interpreter in aliases and aliases[interpreter] in elf,
                    'every allowed interpreter actually resolved and byte-qualified')
            interpreters.add(interpreter)
        dynamic=body['declaredDynamicStrings']
        require(not dynamic.get('rpath') and not dynamic.get('runpath'),
                'no alternative loader search path in admitted dynamic files')
        if dynamic.get('soname'):
            name=dynamic['soname']
            require(re.fullmatch('[A-Za-z0-9_.+-]{1,255}',name),'literal observed ELF SONAME')
            names.add(name)
    for action in value['attempts']:
        if action['kind']!='target-bound-loader-list':
            continue
        parsed=action['parsed']
        for resolved in parsed['postProbeResolvedPins']:
            require(resolved['path'] in files and
                    all(resolved[k]==files[resolved['path']][k] for k in ('bytes','sha256','metadata11')),
                    'whole actual loader-resolved library pin')
        for row in parsed['resolution']['rows']:
            if row['kind']=='resolved-file' and 'name' in row:
                require(row['path'] in aliases and aliases[row['path']] in files,
                        'loader name refers to actual resolved byte-qualified file')
                names.add(row['name'])
    require(0<len(interpreters)<=8 and len(names)<=128,'finite genuine runtime loader names')
    return {'gnuObservation':only_pin(observation),'interpreterPaths':sorted(interpreters),
            'neededNames':sorted(names)}, {'additionalELFRangeBytesRead':range_bytes,
              'wholeByteProofReplayed':False,'newPathsDiscovered':0}

class JournalPrerequisites:
    def __init__(self,input_pin,checkpoint):
        self.reader=Reader(checkpoint)
        self.failed=False
        self.active=False
        self.completed=0
        self.before=None
        self.after=None
        self.cache=None
        self.reader.tick()
        pin3(input_pin,PREP/'runtime-inputs.json',65536)
        raw,self.input_manifest=self.reader.read(input_pin)
        inputs=parse(raw)
        require(type(inputs) is dict and set(inputs)=={'schema','capture','gnu'} and
                inputs['schema']=='pinkha-journal68-runtime-inputs-v1',
                'closed independent future actual prerequisite pins')
        capture=inputs['capture']
        require(type(capture) is dict and set(capture)=={'originalTool','expectedOriginal','qualification'},
                'closed current827 capture original inputs')
        capture_original=pin3(capture['originalTool'],PREP/'capture-original-tool.json',65536)
        captured,_=self.reader.read(capture_original)
        self.capture_qualification_pin=pin3(capture['qualification'],
                                           PREP/'capture-qualification.json',65536)
        # Retained for audit only: original job/whole raw proof below performs the
        # admission. This separate Root record cannot substitute for that check.
        self.reader.read(self.capture_qualification_pin)
        pointer=capture_job(captured,capture['expectedOriginal'])
        packet_raw,_=self.reader.fixed('CAPTURE_PACKET')
        self.packet=parse(packet_raw)
        self.capture,self.public,self.namespaces,self.sdk,self.capture_primary=qualify_capture(
            self.reader,pointer,self.packet)
        self.capture_original_pin=capture_original
        self.gnu_summary,self.gnu,self.core,self.gnu_packet=qualify_gnu(self.reader,inputs['gnu'])
        for row in self.gnu['inputLedger']['files']:
            if row['path'] in self.public:
                expected=self.public[row['path']]
                require(all(row[k]==expected[k] for k in ('bytes','sha256','metadata11')),
                        'overlapping GNU/public witnesses agree in all current fields')
        self.permitted_runtime,self.elf_reuse=runtime_elf_names(
            self.reader,self.gnu,self.core,self.gnu_summary['observation'])
        self.system_roots=self._system_roots()
        selection_raw,self.selection_pin=self.reader.fixed('SELECTION')
        self.selection=parse(selection_raw)
        require(self.selection['parentCount']==8 and self.selection['childCount']==60 and
                self.selection['totalEvents']==68,'exact independent journal selection')
        cache_job_raw,_=self.reader.fixed('CACHE_JOB')
        terminal=background(cache_job_raw,{'id':'job_3393decfe896','timeoutSeconds':100})
        require(terminal['schema']=='pinkha-fixed-origin-v3-owned-caller-v1' and
                terminal['status']=='PASS_EXACT_ORIGIN_BYTE_ADMISSION_OWNED_GROUP' and
                terminal['qualified'] is True and terminal['outerProcessExitCode']==0,
                'original accepted plain-cache byte-admission job')
        qualification_raw,_=self.reader.fixed('CACHE_QUALIFICATION')
        qualification=parse(qualification_raw)
        require(qualification['schema']=='pinkha-root-origin-v3-actual-byte-admission-qualification-v1'
                and qualification['status']=='PASS_ORIGINAL_ORIGIN_V3_BYTE_ADMISSION_AND_NORMAL_OWNED_CLOSURE'
                and qualification['originalJob']=={k:PINS['CACHE_JOB'][k] for k in ('gitBlob','bytes','sha256')}
                and qualification['counts']=={'before':6513,'after':6513,'hashedBytes':347876210,'hashedFiles':5742}
                and qualification['checkCount']==51 and len(qualification['checks'])==51 and
                any(x['bytes']==PINS['CACHE_RECEIPT']['bytes'] and
                    x['sha256']==PINS['CACHE_RECEIPT']['sha256'] for x in qualification['artifacts']),
                'retained exact51-check qualification joins original receipt bytes')
        library_raw,self.cache_library_pin=self.reader.fixed('CACHE_LIBRARY')
        self.cache_module=load_library(library_raw,PINS['CACHE_LIBRARY']['path'],
                                       'pinkha_journal_original_plain_cache')
        self.cache=self.cache_module.PlainCacheOrigin(
            only_pin(PINS['CACHE_RECEIPT']),only_pin(PINS['CACHE_LIBRARY']),self.reader.tick)
        for pin in self.cache.input_pins.values():
            self.reader.read(only_pin(pin),private=False)
        self._audit_public()
        self.reader.tick()

    def _system_roots(self):
        namespaces={x['path']:x['metadata11'] for x in self.gnu['inputLedger']['namespaces']}
        files={x['path']:x for x in self.gnu['inputLedger']['files']}
        result=[]
        for path,executable in (('/usr/bin',True),('/usr/lib',True),('/usr/include',False),
                                ('/usr/lib64',True),('/etc/ld.so.cache',False)):
            if path=='/etc/ld.so.cache':
                if path not in files:
                    continue
                meta=files[path]['metadata11']
            else:
                if path not in namespaces:
                    require(path=='/usr/lib64','required actual GNU namespace '+path)
                    continue
                meta=namespaces[path]
            result.append({'path':path,'metadata11':list(meta),'executable':executable,
                           'directory':path!='/etc/ld.so.cache'})
        return result

    def _audit_public(self):
        for row in self.public.values():
            self.reader.tick()
            require(self.reader.meta(row['path'])==row['metadata11'],
                    'same full11 current captured file '+row['path'])
        for path,meta in self.namespaces.items():
            self.reader.tick()
            require(self.reader.meta(path,True)==meta,'same full11 captured namespace '+path)
        sdk=audit_sdk(self.reader,self.packet,self.sdk)
        gnu=audit_gnu(self.reader,self.gnu['inputLedger'],self.core,self.gnu_packet)
        return {'capturedFiles':2920,'capturedNamespaces':701,'sdk':sdk,'gnu':gnu,
                'payloadBytesRehashed':0,'complete':True}

    @property
    def input_pins(self):
        return copy.deepcopy(self.reader.pins)

    @property
    def needs_after(self):
        return self.active

    def verify_before(self):
        require(not self.active and self.completed==0 and not self.failed,
                'one complete fresh prerequisite/cache pair')
        try:
            public=self._audit_public()
            controls=self.reader.audit()
            cache=self.cache.verify_before()
            self.active=True
            self.before={'phase':'before','public':public,'controls':controls,'cache':cache}
            return copy.deepcopy(self.before)
        except BaseException:
            self.failed=True
            raise

    def verify_after(self):
        require(self.active and self.completed==0,'one required bounded final cache pair')
        error=None
        public=controls=cache=None
        try:
            public=self._audit_public()
            controls=self.reader.audit()
        except BaseException as exc:
            error=exc
        try:
            # Attempt the original complete cache after-pass even if the other
            # final immutable audit has already refused; caller deadline still
            # bounds the same checkpoint and cannot be extended here.
            cache=self.cache.verify_after()
        except BaseException as exc:
            if error is None:
                error=exc
        self.active=False
        self.after={'phase':'after','public':public,'controls':controls,'cache':cache}
        if error is not None:
            self.failed=True
            raise error
        self.completed=1
        return copy.deepcopy(self.after)

    def audit_controls(self):
        return self.reader.audit()

    def summary(self):
        return {'schema':'pinkha-journal68-prerequisite-reuse-v1',
            'status':'PAIRED_CURRENT_INPUT_AND_CACHE_METADATA_COMPLETE' if
              self.completed==1 and not self.failed else 'UNQUALIFIED',
            'inputManifest':copy.deepcopy(self.input_manifest),
            'captureOriginal':dict(self.capture_original_pin),
            'capturePrimary':copy.deepcopy(self.capture_primary),
            'captureRootQualification':dict(self.capture_qualification_pin),
            'gnu':copy.deepcopy(self.gnu_summary),'elfRangeReuse':dict(self.elf_reuse),
            'before':copy.deepcopy(self.before),'after':copy.deepcopy(self.after),
            'completedPairs':self.completed,'failed':self.failed,'awaitingAfter':self.active,
            'cache':self.cache.summary() if self.cache else None,
            'controlReadBytes':self.reader.read_bytes,
            'sourcePayloadBytesRehashed':0,'cachePayloadBytesRead':0,
            'children':0,'writes':0,'runtimeOrTestAcceptance':False}
