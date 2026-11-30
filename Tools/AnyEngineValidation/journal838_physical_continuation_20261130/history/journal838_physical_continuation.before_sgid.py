"""Pure received-byte binding for the current Journal838 preparation.
No filesystem, process, compiler, network or physical-admission operation exists.
This binds original provider frames; the exact installed adapter still performs
all physical capture/GNU/cache admission and its mandatory before/after pair.
"""
import base64
import hashlib
import json
import re
import struct
import zlib

INSTALLER_TEMPLATE_PIN = json.loads(r'''{"gitBlob":"ce1da8a5d701a0ba6506bf6d181ad975d83997f2","bytes":34380,"sha256":"c3d1738bd4fc08e2fdb7fde622c5a4f72201a91769b4a4d73be61ff2659f2bdd"}''')
STATIC_PAYLOAD_PIN = json.loads(r'''{"gitBlob":"d60a55cf2b0c12e4d5b35ca1627f0a874778ea37","bytes":774718,"sha256":"daa2dc60d3eebb4f2dab7aace87df53c0ecff819386d849c8f13b4f7464f39b2"}''')
STATIC_ROWS = json.loads(r'''[{"name":"journal_boundary.py","gitBlob":"3a646825a6687a17b7f7af60dcfbedfbebd03633","bytes":60715,"sha256":"809d2ee4eb12c051fe0bc28ed3b6f722aeb2728e4197ef21f7403b55465694dd","mode":384},{"name":"journal_test_exec.py","gitBlob":"c53d5e35df710d6c87a28ec18635431977d41caf","bytes":22177,"sha256":"f2f8d5d627e36855bce2c35885063ec633c9d46b2d9218aab29bf2a1b442d5ad","mode":384},{"name":"journal_prerequisites.py","gitBlob":"652116b7cbc9e8fda72ee962e879a2de4b4a279b","bytes":68920,"sha256":"9cc2530133850e7ef04e1101cae01892d9adf214a9895a7d2765ee27d4088bcc","mode":384},{"name":"gnu8_qualified_observation.py","gitBlob":"5dd382c5e3fe755847babc5703f64d70ed2c068a","bytes":82285,"sha256":"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816","mode":384},{"name":"gnu_inputs.py","gitBlob":"4af4a30eb1f1c915362c42ec07ebd9976f2f43d5","bytes":90030,"sha256":"49d224d2dad61d603648dc200d7e1e1ed123920e1e7ffbc88455a05750f00a05","mode":384},{"name":"journal_build_audit.py","gitBlob":"7f5dbed0d25329c0c429eadce1a91c2ff396c230","bytes":54459,"sha256":"2e196d8f64b1864e20f1c1edbabecf4e063321a920eeadbbee15b1bd7b250854","mode":384},{"name":"runtime-model.json","gitBlob":"53f2ffd182c30743121f781ba2b52464a81cfe63","bytes":1394120,"sha256":"a25f97a992bed7ff9e4923eeff2ff28e1c914bbfba99a8cc0f8c32c35f15ecf7","mode":384},{"name":"owned_commands.py","gitBlob":"e2155f395e5839ba0f8ed41e1057b9a228415f2c","bytes":9527,"sha256":"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56","mode":384},{"name":"capture-packet.json","gitBlob":"6665c7fce614671d727cdb73f9b5372387a89740","bytes":926704,"sha256":"aac8abedf8a85b6cfb6b3294a4864a67beaff8dd9bac3e483bcd276a5a0178a8","mode":384},{"name":"selection.json","gitBlob":"438b623ce14caf4f5803a4fd0dc92903fbe70c75","bytes":9788,"sha256":"dea71d0a02419c607ea6af32885d5bdf079d6c2625f2bc16b5283a3b17388fa1","mode":384},{"name":"cache-origin-original-job.json","gitBlob":"abfbcb566bc764de950249304e33004bf645df62","bytes":1031,"sha256":"e4170ebc7567a4d53ea3ba7ec00e5a2817dcb7dad6411be506e809f7dae5edcf","mode":384},{"name":"cache-origin-qualification.json","gitBlob":"75d8b8367a56a38ad852c597298b825542a0235b","bytes":9397,"sha256":"7b65ca5b8d011c920f7b8c0a8c14b2fedac0e04dbfef67d70ad9e5875bb64acb","mode":384},{"name":"qualify_journal68.py","gitBlob":"c44d2b1da373720daa6bbb7836fc7227f3d7159a","bytes":83393,"sha256":"1e85399c3a568a4f74751f878bb08d94d0dfc8ebb8e9fff3a51aa4de53cc4a08","mode":384}]''')
PREP = "/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1"
GNU_OUTPUT = "/var/lib/pinkha-c-journal68-gnu-seam-20261129-attempt8"
CAPTURE_OUTPUT = "/var/lib/pinkha-c-journal68-sdk838-inputs-20261130-capture1"
CAPTURE_SOURCE = {"gitBlob":"163da324af78a0132620d3d7e4d991328b511091","bytes":978819,
                  "sha256":"4efeca6955178927fcde89b1fce25873c89dbfaab9d5bd50b89df7731e57cd91"}
CAPTURE_PACKET = {"bytes":926704,"sha256":"aac8abedf8a85b6cfb6b3294a4864a67beaff8dd9bac3e483bcd276a5a0178a8"}
PARENT_PIN = {"gitBlob":"c44d2b1da373720daa6bbb7836fc7227f3d7159a","bytes":83393,
              "sha256":"1e85399c3a568a4f74751f878bb08d94d0dfc8ebb8e9fff3a51aa4de53cc4a08"}
ENTRY_PIN = {"gitBlob":"107fbfc2b73c7d8512d5c5a4cfb5c1282412345c","bytes":6849,
             "sha256":"13eaf0b144eb70ad5061c4cd8e99a68925ec593d7c057a1b8d9369ee9cc491df"}
BOOTSTRAP = "import os,sys,stat,hashlib,signal\np=sys.argv[1];n=int(sys.argv[2]);h=sys.argv[3]\nassert sys.flags.isolated==1 and sys.dont_write_bytecode and 0<n<=131072\nassert p=='/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1/journal_boundary.py'\ndef ident(s):\n return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]\ndef require(value,message):\n    if not value:\n        raise RuntimeError('journal68 boundary bootstrap: '+message)\n\nLOADER_SIGNALS = (signal.SIGALRM,signal.SIGTERM,signal.SIGINT)\nLOADER_CUSTODY = {'failed':False,'records':[[None,False,None],[None,False,None]]}\n\ndef loader_acquire(name,flags,parent=None):\n    require(not LOADER_CUSTODY['failed'],'no acquisition after loader custody failure')\n    records = LOADER_CUSTODY['records']\n    record = records[0] if records[0][0] is None else records[1]\n    require(record[0] is None,'bounded two-descriptor supervisor loader')\n    record[1] = False\n    record[2] = None\n    try:\n        previous = signal.pthread_sigmask(signal.SIG_BLOCK,LOADER_SIGNALS)\n        try:\n            record[0] = os.open(name,flags,dir_fd=parent)\n            return record[0]\n        finally:\n            signal.pthread_sigmask(signal.SIG_SETMASK,previous)\n    except BaseException:\n        LOADER_CUSTODY['failed'] = True\n        raise\n\ndef loader_cleanup(keep=None):\n    first_error = None\n    for record in reversed(LOADER_CUSTODY['records']):\n        fd = record[0]\n        if fd is None or (keep is not None and fd == keep):\n            continue\n        if record[1]:\n            if first_error is None:\n                first_error = record[2] or RuntimeError('uncertain loader descriptor is not retried')\n            continue\n        try:\n            previous = signal.pthread_sigmask(signal.SIG_BLOCK,LOADER_SIGNALS)\n            try:\n                record[1] = True\n                os.close(fd)\n                record[0] = None\n            finally:\n                signal.pthread_sigmask(signal.SIG_SETMASK,previous)\n        except BaseException as error:\n            LOADER_CUSTODY['failed'] = True\n            if record[2] is None:\n                record[2] = error\n            if first_error is None:\n                first_error = error\n    if first_error is not None:\n        LOADER_CUSTODY['failed'] = True\n        failure = RuntimeError('journal68 boundary bootstrap: descriptor cleanup failed; '\n                               'descriptor/uncertain/error records ' +\n                               repr(LOADER_CUSTODY['records']))\n        failure.gnu_loader_custody = LOADER_CUSTODY\n        raise failure from first_error\n\ntry:\n d=loader_acquire('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)\n for part in p.split('/')[1:-1]:\n  q=loader_acquire(part,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,parent=d);loader_cleanup(keep=q);d=q\n f=loader_acquire(p.rsplit('/',1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,parent=d)\n try:\n  m=ident(os.fstat(f));assert m[2:7]==[33152,0,0,1,n]\n  a=[];total=0\n  while True:\n   b=os.read(f,min(65536,n+1-total))\n   if not b: break\n   total+=len(b);assert total<=n;a.append(b)\n  raw=b''.join(a)\n  assert len(raw)==n and hashlib.sha256(raw).hexdigest()==h and ident(os.fstat(f))==m\n  assert ident(os.stat(p.rsplit('/',1)[1],dir_fd=d,follow_symlinks=False))==m\n finally: loader_cleanup(keep=d)\nfinally: loader_cleanup()\nassert not LOADER_CUSTODY['failed'] and all(r[0] is None for r in LOADER_CUSTODY['records'])\nsys.argv=[p,*sys.argv[4:]]\nexec(compile(raw,p,'exec'),{'__name__':'__main__','__file__':p})\n"
EXPECTED_ENV = json.loads(r'''{"CC":"/usr/bin/aarch64-linux-gnu-gcc-13","CGO_ENABLED":"1","CXX":"/usr/bin/aarch64-linux-gnu-g++-13","GOARCH":"arm64","GOCACHE":"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/cache-view","GOENV":"off","GOFLAGS":"-mod=readonly","GOMAXPROCS":"2","GOMEMLIMIT":"256MiB","GOMODCACHE":"/root/go/pkg/mod","GOOS":"linux","GOPROXY":"off","GOROOT":"/mnt/development/toolchains/go1.27.4/go","GOSUMDB":"off","GOTMPDIR":"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/temporary","GOTOOLCHAIN":"local","GOWORK":"off","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","PATH":"/mnt/development/toolchains/go1.27.4/go/bin:/usr/bin:/bin","PYTHONDONTWRITEBYTECODE":"1","TMPDIR":"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/compiler-tmp","TZ":"UTC","XDG_CACHE_HOME":"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/xdg-cache","XDG_CONFIG_HOME":"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/xdg-config","GOPATH":"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/gopath"}''')
GNU_CONTROL_PINS = json.loads(r'''[{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_inputs.py","bytes":148730,"sha256":"0ee4b11ff0973504ddb6fd320eeb40cec1532d6d5105f78a2693ae82f1db0a45","gitBlob":"2e6fd638bada995921c0080c341b0800863cfb99"},{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu-current-transition.json","bytes":152191,"sha256":"059d91ff44566a29512915bb4305905475a544d4bbda8a033424b8626bad062e","gitBlob":"4d10ca447cd11da9a78801a406de9db1c8621ac8"},{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu-packet.json","bytes":152926,"sha256":"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1","gitBlob":"3ae427536cdb2de7d72bde27047cfb2973c958e3"},{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_seam.py","bytes":70815,"sha256":"af518cbba525646dd42995624aa5e7854002ce62ebad6b4bfb30f13b97a41482","gitBlob":"60fb8364cd344a81c3c0236f8abaa759190e7a11"},{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu-retained-attempt3.json","bytes":205280,"sha256":"baf551078c91df350acc807e89dbc641334725c8976fee33b81106213731c263","gitBlob":"56eca29b0cacbbfb490ca477eaa597439211d696"},{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_boundary_probe.py","bytes":91083,"sha256":"3a953e3794b149ad56b39cc25b96757090f7d582aa5ee55e4572965e7438e30f","gitBlob":"4fb576b932c0153a056e9f9968739a598287f7a8"}]''')
DYNAMIC_NAMES = ["runtime-inputs.json","capture-original-tool.json",
                 "capture-qualification.json","gnu-original-job.json"]
CONTINUITY = "\nSentinelX continuity: this conversation has accumulated resumable work. Consider calling sentinel_context_save(data=<compact operational state>) to create a portable SXC."

def require(value,message):
    if not value:
        raise RuntimeError("Journal838 received binding: "+message)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")

def unique(pairs):
    result={}
    for key,value in pairs:
        require(key not in result,"duplicate JSON key")
        result[key]=value
    return result

def parse(raw):
    def bad(value):
        raise RuntimeError("nonfinite JSON token "+value)
    require(type(raw) is bytes,"received raw bytes")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=bad)

def raw_pin(raw):
    require(type(raw) is bytes,"whole raw bytes")
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "gitBlob":hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()}

def exact(raw,pin,maximum):
    require(type(raw) is bytes and 0<len(raw)<=maximum and
            raw_pin(raw)=={k:pin[k] for k in ("bytes","sha256","gitBlob")},"whole received pin")
    return raw

def path_pin(name,raw):
    require(name in DYNAMIC_NAMES and type(raw) is bytes and 0<len(raw)<=65536,"closed dynamic input")
    return {"path":PREP+"/"+name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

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

def capture_closed_custody(value):
    require(value=={'ownedDescriptors':0,'ownedScanners':0,'uncertainDescriptors':[],
                    'uncertainScannerClose':False,'failed':False,'closeErrors':[],
                    'allClosed':True},'complete positive capture descriptor and iterator custody')

def capture_limit_proof(rows):
    specs=[('AS',268435456,268435456),('CPU',43,45),
           ('NOFILE',32,32),('FSIZE',4194304,4194304)]
    require(type(rows) is list and len(rows)==4,'four original non-raising capture limits')
    for row,(name,soft_cap,hard_cap) in zip(rows,specs):
        require(type(row) is dict and set(row)=={'name','softCeiling','hardCeiling',
                'before','requested','applied'} and row['name']==name and
                row['softCeiling']==soft_cap and row['hardCeiling']==hard_cap,
                'exact capture limit identity and original ceiling')
        for key in ('before','requested','applied'):
            require(type(row[key]) is list and len(row[key])==2 and
                    all(type(v) is str and re.fullmatch('-1|0|[1-9][0-9]*',v)
                        for v in row[key]),'exact recorded inherited/applied limit pair')
        old=[int(v) for v in row['before']]
        hard=hard_cap if old[1]==-1 else min(old[1],hard_cap)
        soft=min(soft_cap,hard) if old[0]==-1 else min(old[0],soft_cap,hard)
        require(row['requested']==row['applied']==[str(soft),str(hard)],
                'all actual limits are exact inherited minima')


def gzip_row(name,raw):
    require(name in DYNAMIC_NAMES and type(raw) is bytes and 0<len(raw)<=65536,
            "one exact bounded dynamic original")
    encoder=zlib.compressobj(9,zlib.DEFLATED,-zlib.MAX_WBITS)
    body=encoder.compress(raw)+encoder.flush()
    compressed=(b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff"+body+
                struct.pack("<II",zlib.crc32(raw)&0xffffffff,len(raw)))
    return {"name":name,**raw_pin(raw),"mode":384,"gzipBytes":len(compressed),
            "gzipSHA256":hashlib.sha256(compressed).hexdigest(),
            "gzipBase64":base64.b64encode(compressed).decode("ascii")}

def bind_originals(capture_original_raw,capture_qualification_raw,expected_capture,
                   gnu_original_raw,expected_gnu,candidate_pin,observation_pin):
    for raw in (capture_original_raw,capture_qualification_raw,gnu_original_raw):
        require(type(raw) is bytes and 0<len(raw)<=65536,"complete bounded original")
    require(type(parse(capture_qualification_raw)) is dict,"retained whole capture qualification")
    pointer=capture_job(capture_original_raw,expected_capture)
    require(pointer["schema"]=="pinkha-c-journal68-sdk838-first-full11-capture-v1" and
            pointer["status"]=="PASS_SDK838_FIRST_FULL11_CAPTURE_NOT_RUNTIME_ACCEPTANCE" and
            pointer["rawResultStatus"]=="PASS_SDK838_FIRST_FULL11_NOT_RUNTIME_ACCEPTANCE" and
            pointer["packet"]==CAPTURE_PACKET and pointer["postCaptureInputAudit"] is True and
            pointer["postCaptureSDKMembershipAudit"] is True and pointer["expectedInputCount"]==2931 and
            pointer["expectedSDKFiles"]==838 and pointer["historicalSDKIdentityFields"]==10 and
            pointer["historicalSDKBlocksAssumed"] is False and pointer["error"] is None and
            pointer["allOwnedDescriptorsClosed"] is True and pointer["descriptorCleanupErrors"]==[] and
            pointer["created"]==pointer["creationAttempts"]==
                [CAPTURE_OUTPUT,CAPTURE_OUTPUT+"/inputs.json.gz"] and
            pointer["runtimeAdmission"] is False and
            all(pointer[k]==0 for k in ("compilerInvocations","testMethodsExecuted","children")),
            "successful original current838 terminal pointer, never provisional raw PASS")
    capture_closed_custody(pointer["custody"])
    capture_limit_proof(pointer["appliedLimits"])
    require(expected_gnu["timeoutSeconds"]==90,"exact GNU8 owner timeout")
    final=background(gnu_original_raw,expected_gnu)
    require(final["schema"]=="pinkha-journal68-gnu-owner-continuation-qualified-stdout-v4" and
            final["status"]=="GNU_METADATA_AND_DEPENDENCY_OBSERVATION_COMPLETE_NOT_COMPILE_OR_TEST_ACCEPTANCE" and
            final["actualTestEvents"]==0 and
            all(final[k] is True for k in ("allSourcesAndActualInputMetadataRecheckedAfterPersistence",
                "postWriteResourcesQualified","originalGroupClosedNormally",
                "requiresOriginalJobSucceededZeroNontruncated")),
            "successful original current GNU8 terminal stream, never old failed attempt")
    candidate_pin=pin3(candidate_pin,GNU_OUTPUT+"/terminal-candidate.json")
    observation_pin=pin3(observation_pin,GNU_OUTPUT+"/gnu-observation.json.gz",4194304)
    require(only_pin(final["terminalCandidate"])==candidate_pin and
            only_pin(final["observation"])==observation_pin,"original GNU terminal joins supplied whole artifact pins")
    original_pin=path_pin("capture-original-tool.json",capture_original_raw)
    qualification_pin=path_pin("capture-qualification.json",capture_qualification_raw)
    gnu_pin=path_pin("gnu-original-job.json",gnu_original_raw)
    inputs={"schema":"pinkha-journal68-sdk838-gnu8-runtime-inputs-v2",
        "capture":{"originalTool":original_pin,"expectedOriginal":expected_capture,
                   "qualification":qualification_pin},
        "gnu":{"originalJob":gnu_pin,"expectedJob":expected_gnu,
               "terminalCandidate":candidate_pin,"observation":observation_pin}}
    input_raw=canonical(inputs)+b"\n"
    bodies=[input_raw,capture_original_raw,capture_qualification_raw,gnu_original_raw]
    rows=[gzip_row(name,raw) for name,raw in zip(DYNAMIC_NAMES,bodies)]
    binding={"schema":"pinkha-journal838-physical-four-dynamic-controls-v1","rows":rows,
        "runtimeInputPin":path_pin("runtime-inputs.json",input_raw),
        "captureOriginal":original_pin,"captureQualification":qualification_pin,
        "gnuOriginal":gnu_pin,"expectedCapture":expected_capture,"expectedGNU":expected_gnu,
        "requiresPhysicalPrerequisiteAdmission":True}
    raw=canonical(binding)+b"\n"
    require(len(raw)<=1048576,"bounded exact binding transport")
    return {"bindingRaw":raw,"bindingPin":raw_pin(raw),
            "dynamicRaw":dict(zip(DYNAMIC_NAMES,bodies)),"runtimeInputPin":binding["runtimeInputPin"],
            "status":"RECEIVED_ORIGINALS_BOUND_PHYSICAL_ADAPTER_ADMISSION_STILL_REQUIRED",
            "physicalAdmission":False,"runtimeOrTestAcceptance":False}

def assemble_installer(template_raw,static_payload_raw,binding_raw):
    exact(template_raw,INSTALLER_TEMPLATE_PIN,1048576)
    exact(static_payload_raw,STATIC_PAYLOAD_PIN,1048576)
    require(type(binding_raw) is bytes and 0<len(binding_raw)<=1048576,"bounded dynamic binding")
    binding=parse(binding_raw)
    require(binding_raw==canonical(binding)+b"\n" and
            binding["schema"]=="pinkha-journal838-physical-four-dynamic-controls-v1" and
            binding["requiresPhysicalPrerequisiteAdmission"] is True,"exact canonical dynamic binding")
    binding_bodies(binding_raw)
    before=[b"STATIC_PAYLOAD_JSON = None\n",b"BINDING_JSON = None\n"]
    after=[b"STATIC_PAYLOAD_JSON = "+repr(static_payload_raw.decode("ascii")).encode("ascii")+b"\n",
           b"BINDING_JSON = "+repr(binding_raw.decode("ascii")).encode("ascii")+b"\n"]
    source=template_raw
    for old,new in zip(before,after):
        require(source.count(old)==1,"one closed installer literal binding")
        source=source.replace(old,new,1)
    restored=source
    for old,new in reversed(list(zip(before,after))):
        require(restored.count(new)==1,"one closed inverse binding")
        restored=restored.replace(new,old,1)
    require(restored==template_raw and len(source)<=1048576,
            "whole two-literal inverse and unchanged1MiB source transport ceiling")
    pin=raw_pin(source)
    return {"sourceRaw":source,"sourcePin":pin,"filename":"install_journal838_controls.py",
        "args":["--source-bytes",str(pin["bytes"]),"--source-sha256",pin["sha256"],
                "--source-git-blob",pin["gitBlob"]],"maximumProviderSeconds":30,
        "runtimeInputPin":binding["runtimeInputPin"],"entrySource":dict(ENTRY_PIN),
        "physicalAdmission":False,"runtimeOrTestAcceptance":False}


def terminal_record(raw,maximum):
    require(type(raw) is str and 0<len(raw.encode("utf-8"))<=maximum,"bounded complete terminal output")
    body=raw.encode("utf-8")
    value=parse(body)
    require(type(value) is dict and body in (canonical(value),canonical(value)+b"\n"),
            "one canonical original terminal record, optional provider-trimmed LF only")
    return value

def full11(value,strings=False):
    require(type(value) is list and len(value)==11,"complete full11")
    if strings:
        require(all(type(x) is str and re.fullmatch("0|[1-9][0-9]*",x) for x in value),
                "canonical full11 decimal strings")
        return [int(x) for x in value]
    require(all(type(x) is int and x>=0 for x in value),"exact integer full11, never JS-rounded identities")
    return list(value)

def limit_rows(rows,specs):
    require(type(rows) is list and len(rows)==len(specs),"complete actual limit rows")
    for row,(name,soft_cap,hard_cap) in zip(rows,specs):
        require(type(row) is dict and set(row)=={"name","softCeiling","hardCeiling",
                "before","requested","applied"} and row["name"]==name and
                row["softCeiling"]==soft_cap and row["hardCeiling"]==hard_cap,"fixed limit identity")
        for key in ("before","requested","applied"):
            require(type(row[key]) is list and len(row[key])==2 and
                    all(type(v) is str and re.fullmatch("-1|0|[1-9][0-9]*",v) for v in row[key]),
                    "canonical actual limit pair")
        old=[int(x) for x in row["before"]]
        hard=hard_cap if old[1]==-1 else min(old[1],hard_cap)
        soft=min(soft_cap,hard) if old[0]==-1 else min(old[0],soft_cap,hard)
        require(row["requested"]==row["applied"]==[str(soft),str(hard)],"exact inherited minima")

def foreground(raw,expected_command,maximum_seconds):
    require(type(raw) is bytes and 0<len(raw)<=262144 and type(expected_command) is list and
            len(expected_command)>=4 and expected_command[:3]==["python3","-c",
             "import runpy, sys; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"]
            and re.fullmatch("/var/lib/sentinelx/uploads/\\.sentinelx_uploads/script_job_[0-9a-f]+/[^/]+\\.py",
                             expected_command[3]),"independently bound original foreground command")
    value=original_envelope(raw)
    require(type(value) is dict and value["ok"] is True and value["interpreter"]=="python3" and
            value["sudo"] is False and value["cwd"]=="/mnt/development/projects" and
            value["cleanup"] is True and value["command"]==expected_command and
            type(value["returncode"]) is int and value["returncode"]==0 and
            type(value["duration"]) in (int,float) and 0<=value["duration"]<=maximum_seconds and
            value.get("error") is None and value.get("output_truncated",False) is False,
            "whole original foreground success/exit0 within provider bound")
    return terminal_record(value["output"],65536)

def binding_bodies(binding_raw):
    require(type(binding_raw) is bytes and 0<len(binding_raw)<=1048576,"bounded raw binding")
    binding=parse(binding_raw)
    require(binding_raw==canonical(binding)+b"\n" and
            type(binding) is dict and set(binding)=={"schema","rows","runtimeInputPin",
                "captureOriginal","captureQualification","gnuOriginal","expectedCapture",
                "expectedGNU","requiresPhysicalPrerequisiteAdmission"} and
            binding["schema"]=="pinkha-journal838-physical-four-dynamic-controls-v1" and
            binding["requiresPhysicalPrerequisiteAdmission"] is True and
            type(binding["rows"]) is list and len(binding["rows"])==4,"exact four-member canonical binding")
    bodies={}
    for name,row in zip(DYNAMIC_NAMES,binding["rows"]):
        require(type(row) is dict and set(row)=={"name","bytes","sha256","gitBlob","mode",
                "gzipBytes","gzipSHA256","gzipBase64"} and
                row["name"]==name and row["mode"]==384 and type(row["bytes"]) is int and
                0<row["bytes"]<=65536 and type(row["gzipBytes"]) is int and
                0<row["gzipBytes"]<=1048576 and
                len(row["gzipBase64"])==4*((row["gzipBytes"]+2)//3),"bounded declared dynamic gzip")
        compressed=base64.b64decode(row["gzipBase64"],validate=True)
        require(len(compressed)==row["gzipBytes"] and
                base64.b64encode(compressed).decode("ascii")==row["gzipBase64"] and
                hashlib.sha256(compressed).hexdigest()==row["gzipSHA256"] and
                compressed[:10]==b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff",
                "exact canonical dynamic gzip bytes")
        d=zlib.decompressobj(-zlib.MAX_WBITS)
        body=d.decompress(compressed[10:-8],row["bytes"]+1)
        require(d.eof and not d.unused_data and not d.unconsumed_tail and
                struct.unpack("<II",compressed[-8:])==(zlib.crc32(body)&0xffffffff,len(body)),
                "whole dynamic gzip CRC/ISIZE and exact end")
        exact(body,row,65536)
        bodies[name]=body
    inputs=parse(bodies["runtime-inputs.json"])
    rebuilt=bind_originals(bodies["capture-original-tool.json"],bodies["capture-qualification.json"],
        inputs["capture"]["expectedOriginal"],bodies["gnu-original-job.json"],
        inputs["gnu"]["expectedJob"],inputs["gnu"]["terminalCandidate"],inputs["gnu"]["observation"])
    # Compression is not authority. Compare reconstructed raw members and
    # every non-transport binding field; the original compressed bytes stay pinned.
    rebuilt_value=parse(rebuilt["bindingRaw"])
    require(rebuilt["dynamicRaw"]==bodies and
            {k:v for k,v in binding.items() if k!="rows"}==
            {k:v for k,v in rebuilt_value.items() if k!="rows"},
            "complete original-result reconstruction of all four raw dynamic members")
    return binding,bodies,inputs

def qualify_installation(original_raw,expected_command,template_raw,static_payload_raw,binding_raw):
    assembled=assemble_installer(template_raw,static_payload_raw,binding_raw)
    binding,bodies,inputs=binding_bodies(binding_raw)
    pin=assembled["sourcePin"]
    require(type(expected_command) is list and len(expected_command)==10 and
            expected_command[3].endswith("/install_journal838_controls.py") and
            expected_command[4:]==assembled["args"],"exact original installer basename/argv")
    value=foreground(original_raw,expected_command,30)
    require(value["schema"]=="pinkha-journal838-seventeen-control-installation-v1" and
            value["status"]=="PASS_EXCLUSIVE_JOURNAL838_CONTROLS_SYNTAX_ONLY" and
            value["source"]["path"]==expected_command[3] and
            {k:value["source"][k] for k in pin}==pin and
            value["staticPayload"]==STATIC_PAYLOAD_PIN and value["binding"]==raw_pin(binding_raw) and
            value["runtimeInputPin"]==binding["runtimeInputPin"] and value["preparation"]==PREP,
            "actual installed source/static/binding correspondence")
    full11(value["source"]["metadata11"],True)
    prep=full11(value["preparationMetadata11"],True)
    require(prep[:5]==[2064,int(value["preparationOwner"][1]),16832,0,0] and
            value["preparationOwner"]==value["preparationMetadata11"][:5] and prep[1]>0,
            "genuine current private DEV preparation owner")
    names=[r["name"] for r in STATIC_ROWS]+DYNAMIC_NAMES
    require(len(names)==17 and value["names"]==sorted(names) and
            value["created"]==[PREP]+[PREP+"/"+name for name in names] and
            value["creationAttempts"]==[{"path":path,"attempted":True,"confirmed":True}
                                        for path in value["created"]],
            "exact17 complete confirmed exclusive installations")
    expected=STATIC_ROWS+[{"name":name,**raw_pin(bodies[name]),"mode":384} for name in DYNAMIC_NAMES]
    require(type(value["files"]) is list and len(value["files"])==17,"seventeen complete original file rows")
    for row,want in zip(value["files"],expected):
        require(type(row) is dict and set(row)=={"path","bytes","sha256","gitBlob","metadata11"} and
                row["path"]==PREP+"/"+want["name"] and
                {k:row[k] for k in ("bytes","sha256","gitBlob")}==
                {k:want[k] for k in ("bytes","sha256","gitBlob")},"exact installed row pin")
        meta=full11(row["metadata11"],True)
        require(meta[0]==2064 and meta[2:6]==[33152,0,0,1] and meta[6]==row["bytes"],
                "each actual private single-link regular file full11")
    require(value["rawControlBytes"]==sum(row["bytes"] for row in expected)<=3074690 and
            value["allWholeBytesAndFull11Exact"] is True and value["runtimeRootsRemainAbsent"] is True and
            value["compileOnlyPythonCount"]==8 and value["parsedJSONCount"]==9 and
            all(value[k]==0 for k in ("children","compilerInvocations","testEvents")) and
            value["runtimeOrTestAcceptance"] is False and
            type(value["operations"]) is int and 0<value["operations"]<=20000 and
            type(value["readRequests"]) is int and 0<value["readRequests"]<=16777216 and
            type(value["seconds"]) in (int,float) and 0<=value["seconds"]<20,
            "complete finite install-only outcome")
    capture_closed_custody(value["descriptorCustody"])
    limit_rows(value["resourceLimits"],[("AS",268435456,268435456),("CPU",15,18),
        ("NOFILE",32,32),("FSIZE",2097152,2097152),("CORE",0,0)])
    for phase,mem in (("initialResources",1409286144),("finalResources",402653184)):
        r=value[phase]
        require(r["rootFreeBytes"]>=1073741824 and
                r["developmentFreeBytes"]>=(654311424 if phase=="initialResources" else 536870912) and
                r["MemAvailableBytes"]>=mem and 0<=r["sourceChargedBytes"]<=33554432 and
                r["remainingReservationBytes"]==0 and 0<=r["parentRSSBytes"]<=134217728,
                "unchanged installation floors and actual charged category")
    require(value["sourceChargedBytes"]==value["finalResources"]["sourceChargedBytes"],
            "actual final source charge correspondence")
    runtime_pin=binding["runtimeInputPin"]
    args=["--source-bytes",str(PARENT_PIN["bytes"]),"--source-sha256",PARENT_PIN["sha256"],
          "--source-git-blob",PARENT_PIN["gitBlob"],"--preparation-inode",str(prep[1]),
          "--inputs-bytes",str(runtime_pin["bytes"]),"--inputs-sha256",runtime_pin["sha256"]]
    return {"schema":"pinkha-journal838-original-installation-qualification-v1",
        "status":"ORIGINAL_EXCLUSIVE_INSTALLATION_QUALIFIED_NOT_RUNTIME",
        "original":raw_pin(original_raw),"expectedCommand":list(expected_command),
        "installerSource":pin,"binding":raw_pin(binding_raw),"preparation":value,
        "entrySource":dict(ENTRY_PIN),"entryArgs":args,"runtimeInputPin":runtime_pin,
        "physicalPrerequisiteAdmissionStillRequired":True,"runtimeOrTestAcceptance":False}

def journal_job(raw,expected):
    require(type(expected) is dict and set(expected)=={"id","timeoutSeconds"} and
            type(expected["id"]) is str and re.fullmatch("job_[0-9a-f]+",expected["id"]) and
            expected["timeoutSeconds"]==720 and type(raw) is bytes and 0<len(raw)<=262144,
            "closed independent original Journal720 job")
    outer=original_envelope(raw)
    require(type(outer) is dict and set(outer)=={"ok","job"} and outer["ok"] is True,
            "original Journal notification envelope")
    job=outer["job"]
    require(type(job) is dict and job["id"]==expected["id"] and job["type"]=="job_result" and
            job["tool"]=="script_run" and job["source"]=="script_run@host_299cf75f6b338ecd" and
            job["host"]=="host_299cf75f6b338ecd" and job["timeout_s"]==720 and
            type(job["duration_s"]) in (int,float) and 0<=job["duration_s"]<=720 and
            job["status"]=="succeeded" and type(job["exit_code"]) is int and job["exit_code"]==0 and
            job["error"] is None and job["output_truncated"] is False,
            "original successful nontruncated exit0 is mandatory after all finalization")
    return terminal_record(job["output"],65536)

def positive_prerequisite_close(summary,close,inputs):
    require(type(summary) is dict and
            summary["schema"]=="pinkha-journal68-sdk838-gnu8-prerequisite-reuse-v3" and
            summary["status"]=="PAIRED_CURRENT_INPUT_AND_CACHE_METADATA_COMPLETE" and
            summary["completedPairs"]==1 and summary["failed"] is False and
            summary["awaitingAfter"] is False and summary["closed"] is True and
            summary["closeReport"]==close,"one actual complete closed Journal prerequisite pair")
    require(type(close) is dict and set(close)=={"schema","closed","allClosed","failed",
            "readerDescriptorCustody","sdkIteratorCustody","completedPairs","awaitingAfter",
            "cachePairComplete","closeErrors","runtimeOrTestAcceptance"} and
            close["schema"]=="pinkha-journal68-sdk838-gnu8-prerequisites-close-v1" and
            close["closed"] is True and close["allClosed"] is True and close["failed"] is False and
            close["completedPairs"]==1 and close["awaitingAfter"] is False and
            close["cachePairComplete"] is True and close["closeErrors"]==[] and
            close["runtimeOrTestAcceptance"] is False,"explicit positive final close without uncertainty")
    reader=summary["readerDescriptorCustody"]
    scanner=summary["sdkIteratorCustody"]
    require(reader==close["readerDescriptorCustody"] and scanner==close["sdkIteratorCustody"],
            "whole identical Reader and borrowed-iterator custody in summary and close")
    require(reader["schema"]=="pinkha-gnu8-reader-descriptor-custody-v2" and
            reader["ownedDescriptors"]==0 and reader["pendingRegistration"] is False and
            reader["uncertainDescriptors"]==[] and reader["closeErrors"]==[] and
            reader["failed"] is False and reader["closed"] is True and reader["allClosed"] is True and
            reader["maximumOwnedDescriptors"]==8,"actual shared Reader positively closed")
    core=reader["coreResolverCustody"]
    require(core=={"registeredOwners":1,"maximumOwners":7,"maximumResolverRecordsPerOwner":33,
                   "untransferredDescriptors":[],"failed":False,"allClosed":True},
            "permanent restored slot0 only, temporary checkers retired without lost custody")
    require(scanner=={"ownedScanners":0,"uncertainClose":False,"allClosed":True,
                      "maximumOwnedScanners":1,"directoryDescriptorIsBorrowedFromSharedReader":True},
            "borrowed scanner closed without descriptor appropriation")
    cache=summary["cache"]
    require(cache["schema"]=="pinkha-fixed-plain-cache-origin-reuse-v2" and
            cache["status"]=="PAIRED_CURRENT_METADATA_VERIFIED_NO_BYTE_REPLAY" and
            cache["completedPairs"]==1 and cache["completeMetadataPasses"]==2 and
            cache["beforeAwaitingAfter"] is False and cache["failed"] is False and
            cache["priorActualByteAdmissionCounts"]==
                {"before":6513,"after":6513,"hashedBytes":347876210,"hashedFiles":5742} and
            all(cache[k]==0 for k in ("cacheBytesReplayed","projectWrites","cacheMutations","children")) and
            cache["oldRunRootsRead"] is False and cache["runtimeRelease"] is False and
            cache["parentOwnsActualAdmissionAndResourceQualification"] is True,
            "one complete original-cache metadata pair, no payload replay or native grant")
    for phase,last in (("before","lastBefore"),("after","lastAfter")):
        observation=summary[phase]
        require(type(observation) is dict and set(observation)=={"phase","public","controls","cache"} and
                observation["phase"]==phase and observation["cache"]==cache[last],
                "whole actual prerequisite/cache pair correspondence")
        public=observation["public"]
        require(observation["controls"]["allWholeHashesAndFull11Equal"] is True and
                type(observation["controls"]["files"]) is int and 0<observation["controls"]["files"]<=256,
                "whole original shared-control pass")
        require(public["sdk"]=={"files":838,"directories":57,"entries":894,"fullMetadataAndNamesEqual":True},
                "all current SDK838 names and full identities in each paired pass")
        require(public["complete"] is True and public["capturedFiles"]==2931 and
                public["capturedNamespaces"]==701 and public["payloadBytesRehashed"]==0 and
                public["captureDirectoryMetadata11"]==summary["captureDirectoryMetadata11"],
                "complete before/after current capture and shared GNU audit")
        require(observation["cache"]["phase"]==phase and observation["cache"]["entries"]==6513 and
                observation["cache"]["cacheBytesRead"]==0 and observation["cache"]["cacheFilesRehashed"]==0 and
                observation["cache"]["allNamesMetadataAndXattrsExact"] is True and
                observation["cache"]["allInputMetadataExact"] is True and
                observation["cache"]["testOrNativeAcceptance"] is False,
                "complete original cache name/metadata/xattr pass")
    require(only_pin(summary["inputManifest"])==inputs["runtimeInputPin"] and
            summary["captureOriginal"]==inputs["captureOriginal"] and
            summary["captureRootQualification"]==inputs["captureQualification"],
            "exact installed capture/runtime original bindings")
    gnu=summary["gnu"]
    require(gnu["schema"]=="pinkha-gnu8-original-result-qualification-v1" and
            gnu["status"]=="ORIGINAL_GNU8_RESULT_QUALIFIED_NOT_BUILD_OR_TEST_ACCEPTANCE" and
            gnu["original"]==inputs["gnuOriginal"] and gnu["expectedOriginalJob"]==inputs["expectedGNU"] and
            gnu["retainedOriginalSuccessfulActions"]==19 and gnu["newOriginalSuccessfulActions"]==34 and
            gnu["originalRetainedOwnerStatus"]=="failed" and gnu["originalRetainedOwnerExitCode"]==1 and
            gnu["children"]==gnu["writes"]==0 and gnu["runtimeOrTestAcceptance"] is False and
            gnu["publicInputPayloadBytesRehashed"]==0 and gnu["noOldPIDProbe"] is True,
            "genuine qualified GNU8, original19 preserved and only34 new actions")
    require(type(gnu["sourceControls"]) is list and len(gnu["sourceControls"])==6 and
            [{k:row[k] for k in ("path","bytes","sha256")} for row in gnu["sourceControls"]]==
            [{k:row[k] for k in ("path","bytes","sha256")} for row in GNU_CONTROL_PINS],
            "all six exact current GNU8 producer controls retain their independent whole pins")
    require(only_pin(summary["gnuConsumer"])=={"path":PREP+"/gnu8_qualified_observation.py",
            "bytes":82285,"sha256":"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816"} and
            type(summary["controlReadBytes"]) is int and
            0<summary["controlReadBytes"]<=summary["controlReadLimitBytes"]==67108864 and
            all(summary[k]==0 for k in ("sourcePayloadBytesRehashed","cachePayloadBytesRead","children","writes"))
            and summary["runtimeOrTestAcceptance"] is False,"single shared64MiB current prerequisite lifetime")
    return {"completePairs":1,"cachePasses":2,"readerAndSDKCustodyEqualAndClosed":True,
            "originalGNUActionsRetained":19,"newGNUActionsQualified":34,"nativeAcceptance":False}

def resource_sample(row,initial=False):
    require(type(row) is dict and row["rootFreeBytes"]>=1073741824 and
            row["developmentFreeBytes"]>=(654311424 if initial else 536870912) and
            row["tmpfsAvailableBytes"]>=(402653184 if initial else 134217728) and
            row["tmpfsAvailableInodes"]>=(24096 if initial else 4096) and
            row["MemAvailableBytes"]>=(1409286144 if initial else 402653184),
            "unchanged actual Journal resource floors")
    for key,limit in (("sourceChargedBytes",33554432),("fixtureChargedBytes",67108864),
                      ("evidenceChargedBytes",16777216),("tmpfsChargedBytes",268435456),
                      ("groupRSSBytes",536870912),("parentRSSBytes",134217728),("ownedEntries",20000)):
        require(type(row[key]) is int and 0<=row[key]<=limit,"unchanged resource category "+key)
    require(row["accountingAllowanceBytes"]==67108864 and
            row["combinedBytes"]==row["tmpfsChargedBytes"]+row["groupRSSBytes"]+
                row["parentRSSBytes"]+67108864 and row["combinedBytes"]<=1006632960,
            "unchanged conservative combined charge")

def observed_events(raw,model,reported):
    require(type(raw) is bytes and 0<len(raw)<=8388608 and b"\0" not in raw,
            "whole original bounded Go log")
    allowed=model["selected"]["events"]
    parents=model["selected"]["parents"]
    require(len(allowed)==len(set(allowed))==68 and len(parents)==8,"exact current8+60 event declaration")
    variants={row["id"] for row in model["packages"]}|{model["selected"]["package"]}
    runs=[];passes=[];starts=package_passes=records=0
    for line in raw.decode("utf-8").splitlines():
        require(len(line.encode("utf-8"))<=1048576,"bounded original log line")
        obj=None
        if line.startswith('{"'):
            try:
                candidate=parse(line.encode("utf-8"))
                if type(candidate) is dict and "Action" in candidate:
                    obj=candidate
            except (ValueError,UnicodeError):
                pass
        if obj is None:
            continue
        records+=1
        require(records<=40000 and not ("Package" in obj and "ImportPath" in obj),"bounded unique package context")
        package=obj.get("Package",obj.get("ImportPath"))
        action=obj["Action"]
        require(action not in ("fail","skip","pause","cont","build-fail") and
                not obj.get("FailedBuild") and package in variants|{""},
                "no actual failure/skip/unqualified package event")
        test=obj.get("Test")
        if test is not None:
            require(package==model["selected"]["package"] and test in allowed,"no old or foreign test event")
            if action=="run":
                require(test not in runs,"unique run")
                runs.append(test)
            elif action=="pass":
                require(test in runs and test not in passes,"unique pass after run")
                passes.append(test)
            else:
                require(action=="output","closed selected test action")
        elif action in ("pass","start"):
            require(package==model["selected"]["package"],"one selected package lifetime")
            if action=="pass":
                package_passes+=1
            else:
                starts+=1
    require(len(runs)==len(passes)==68 and set(runs)==set(passes)==set(allowed) and
            starts==package_passes==1,"all68 actual run/pass names and one original package PASS")
    for child in set(allowed)-set(parents):
        parent=child.split("/",1)[0]
        require(runs.index(parent)<runs.index(child) and passes.index(child)<passes.index(parent),
                "ordinary parent/child run/pass order")
    require(reported["run"]==runs and reported["pass"]==passes and
            reported["selectedParents"]==8 and reported["selectedChildren"]==60 and
            reported["oldParentsExecuted"]==reported["failures"]==reported["skips"]==0 and
            reported["packagePasses"]==1 and reported["originalJSONRecords"]==records and
            reported["globalBuildPrelude"]["records"]==2,"reported complete original event audit equality")
    return {"selectedParents":8,"selectedChildren":60,"totalEvents":68,
            "oldMethodEvents":0,"failures":0,"skips":0,"packagePasses":1,
            "originalJSONRecords":records,
            "fullBuildAndCgoGrammarAuthority":"Exact successful current parent and pinned auditor; no second build execution"}

def qualify_original_result(original_raw,expected_job,installation_original_raw,installation_command,
                            template_raw,static_payload_raw,binding_raw,controls,artifacts):
    installation=qualify_installation(installation_original_raw,installation_command,
                                     template_raw,static_payload_raw,binding_raw)
    binding,bodies,inputs=binding_bodies(binding_raw)
    final=journal_job(original_raw,expected_job)
    require(final["schema"]=="pinkha-journal68-qualified-controller-stdout-v2" and
            final["status"]=="PASS_JOURNAL68_COMPONENT_ONLY_DEFAULT_VET_NO_NATIVE_ACCEPTANCE" and
            "prerequisiteExceptionCustody" not in final and final["futureNativeGrant"] is False and
            final["selectedParents"]==8 and final["selectedChildren"]==60 and
            final["totalEvents"]==68 and final["oldMethodEvents"]==0 and
            final["defaultVet"] is True and final["CGO_ENABLED"]=="1" and
            final["normalCacheHitsAllowed"] is True and
            type(final["seconds"]) in (int,float) and 0<=final["seconds"]<660,
            "complete original final Journal68 component status")
    gate_names={"pairedImmutableInputsAndCacheComplete","allCallerControlsExact","allCurrentArtifactsExact",
        "allRetainedWholePinsAndFull11Exact","postPersistenceResourcesExact",
        "allOwnedGroupsPositivelyAbsent","parentNamespaceMountsUnchanged","allOwnedDescriptorsClosed"}
    require(final["qualifiedTerminalGate"]=={name:True for name in gate_names},
            "all eight unchanged terminal lifetime gates remain mandatory")
    close=positive_prerequisite_close(final["prerequisiteSummary"],final["prerequisiteClose"],binding)
    paths=[PREP+"/"+row["name"] for row in STATIC_ROWS]+[PREP+"/"+name for name in DYNAMIC_NAMES]
    require(type(controls) is dict and set(controls)==set(paths) and
            sum(len(raw) for raw in controls.values())<=3074690,"all17 exact received installed controls")
    for row in STATIC_ROWS:
        exact(controls[PREP+"/"+row["name"]],row,2097152)
    for name in DYNAMIC_NAMES:
        require(controls[PREP+"/"+name]==bodies[name],"literal original dynamic control "+name)
    model=parse(controls[PREP+"/runtime-model.json"])
    selection=parse(controls[PREP+"/selection.json"])
    require(model["schema"]=="pinkha-journal68-sdk838-runtime-model-v1" and
            len(model["packages"])==363 and len(model["sourceFiles"])==2057 and len(model["modules"])==36 and
            model["selected"]["parents"]==[group["method"] for group in selection["groups"]] and
            model["selected"]["events"]==[event for group in selection["groups"] for event in group["events"]],
            "exact current838 model and original8+60 selection")
    output="/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-attempt1"
    require(type(artifacts) is dict and 0<len(artifacts)<=1040 and
            all(type(path) is str and path.startswith(output+"/") and
                ".." not in path.split("/") and type(raw) is bytes for path,raw in artifacts.items()) and
            sum(len(raw) for raw in artifacts.values())<=16777216,
            "received retained artifact bytes within unchanged16MiB evidence category")
    def artifact(pin,expected_path=None,maximum=8388608):
        require(type(pin) is dict and set(pin)=={"path","bytes","sha256","metadata"} and
                pin["path"] in artifacts and (expected_path is None or pin["path"]==expected_path) and
                type(pin["bytes"]) is int and 0<pin["bytes"]<=maximum,"closed retained artifact pin")
        raw=artifacts[pin["path"]]
        meta=full11(pin["metadata"])
        require(len(raw)==pin["bytes"] and hashlib.sha256(raw).hexdigest()==pin["sha256"] and
                meta[0]==2064 and meta[2:6]==[33152,0,0,1] and meta[6]==len(raw),
                "whole original retained bytes and full11 field shape")
        return raw
    def object_artifact(pin,path,maximum):
        raw=artifact(pin,path,maximum)
        value=parse(raw)
        require(raw==canonical(value)+b"\n","exact producer canonical retained JSON+LF")
        return value
    primary=object_artifact(final["primary"],output+"/receipt.json",4194304)
    terminal=object_artifact(final["terminalCandidate"],output+"/terminal-candidate.json",65536)
    provenance=object_artifact(final["artifactProvenance"],output+"/artifact-provenance.json",4194304)
    require(primary["schema"]=="pinkha-journal68-component-receipt-v2" and
            primary["status"]=="PROVISIONAL_REQUIRES_PAIRED_FINAL_INPUTS_ORIGINAL_SUCCESSFUL_JOB_AND_STDOUT" and
            terminal["schema"]=="pinkha-journal68-terminal-candidate-v2" and
            terminal["status"]=="CANDIDATE_REQUIRES_ORIGINAL_EXIT0_FINAL_STDOUT_AND_POST_PERSISTENCE_INPUT_PAIR" and
            terminal["primary"]==final["primary"] and
            terminal["artifactProvenance"]==primary["artifactProvenance"]==final["artifactProvenance"] and
            terminal["selectedParents"]==8 and terminal["selectedChildren"]==60 and
            terminal["oldMethodEvents"]==0 and terminal["actualGroupClosedNormally"] is True and
            terminal["pairedAfterStillMandatory"] is True and terminal["runtimeOrTestAcceptance"] is False,
            "provisional immutable receipts qualified only by the successful final original")
    installed={row["path"]:row for row in installation["preparation"]["files"]}
    require(set(primary["sourceControls"])==set(paths) and
            primary["controllerSource"]==primary["sourceControls"][PREP+"/qualify_journal68.py"],
            "complete current17 control vector and exact current parent")
    for path,row in primary["sourceControls"].items():
        require(type(row) is dict and set(row)=={"path","bytes","sha256","metadata"} and row["path"]==path and
                row["bytes"]==installed[path]["bytes"] and row["sha256"]==installed[path]["sha256"] and
                full11(row["metadata"])==full11(installed[path]["metadata11"],True),
                "all17 unchanged installed full11/current control byte pins")
    require(final["preparationMembership"]==primary["preparationMembership"] and
            final["preparationMembership"]=={"path":PREP,
                "metadata":full11(installation["preparation"]["preparationMetadata11"],True),
                "members":installation["preparation"]["names"]},"installed preparation lifetime and exact17 names")
    require(primary["model"]=={"packages":363,"directSourceFiles":2057,"moduleIdentities":36,
            "selectedParents":8,"selectedChildren":60,"oldParentsCompileOnly":20,
            "normalCacheHitsAllowed":True,"wholeSourcePayloadReplayed":False,
            "CgoPackages":["net","runtime/cgo"],"defaultVet":True},"exact current model admission summary")
    policy=primary["policy"]
    require(policy=={"oneExactJournalCohort":True,"normalQualifiedCacheHitsAllowed":True,
        "testResultCacheDisabled":True,"defaultVet":True,"CGO_ENABLED":"1","DBFixturesDevice":2064,
        "compilerAndUpperDevice":31,"ROOTLive":1073741824,"DEVLive":536870912,"DEVAdmission":654311424,
        "sourceCap":33554432,"fixtureCap":67108864,"evidenceCap":16777216,"tmpfsCap":268435456,
        "combinedMemoryCap":1006632960,"allOriginalThresholdsPreserved":True,"fitClaim":False},
        "all original runtime/source/resource policies are unchanged")
    audit=primary["actualBuild"]
    require(audit["schema"]=="pinkha-journal68-observed-build-audit-v1" and
            audit["defaultVetEnabledByOriginalCommand"] is True and
            type(audit["targetDefaultVetActionObserved"]) is bool and
            audit["normalQualifiedBuildCacheHitsAllowed"] is True and
            audit["completeFreshCompileCoverageClaim"] is False and audit["testResultCacheDisabled"] is True and
            audit["ignoredAnalyzerBytesQualified"] is False and audit["hermeticGNUOrAnalyzerIOClaim"] is False,
            "original default-vet/cache-hit/build-audit scope without fresh-coverage invention")
    log=artifact(primary["originalLog"],output+"/command/original.log")
    events=observed_events(log,model,audit["testEvents"])
    boundary=primary["boundary"]
    require(boundary["normalGroupClosure"] is True and boundary["samePIDGoHandoff"] is True and
            boundary["negativeControls"]==15 and boundary["noSocketExceptions"] is True and
            boundary["oldPIDReprobe"] is False,"unchanged original boundary policy/closure outcome")
    ready=object_artifact(boundary["ready"],output+"/boundary-ready.json",131072)
    shim=object_artifact(primary["testEntry"],output+"/test-entry-ready.json",65536)
    started=object_artifact(boundary["started"],output+"/command/started.json",1048576)
    result=object_artifact(boundary["result"],output+"/command/result.json",1048576)
    request=object_artifact(ready["request"],output+"/request.json",65536)
    shim_request=object_artifact(shim["request"],output+"/test-entry-request.json",65536)
    require(type(primary["commands"]) is list and primary["commands"]==[result] and
            result["exitCode"]==0 and result["processGroupAbsent"] is True and
            result["forcedCleanup"] is False and result["signals"]==result["cleanupErrors"]==[] and
            result["stopReason"] is None and "originalError" not in result and "retentionError" not in result and
            result["unreapedLeaderDuringGroupCleanup"] is True and
            type(result["pid"]) is int and result["pid"]>0 and result["pgid"]==result["pid"] and
            started["pid"]==result["pid"] and started["argv"]==result["argv"] and
            started["cwd"]==result["cwd"]=="/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1/candidate" and
            result["logSHA256"]==primary["originalLog"]["sha256"] and
            type(result["seconds"]) in (int,float) and 0<=result["seconds"]<600,
            "sole actual unchanged f9 command, normal exit/reap and positive group absence")
    require(ready["schema"]=="pinkha-journal68-no-egress-ready-v1" and
            ready["status"]=="READY_NO_EGRESS_READONLY_INPUTS_BEFORE_GO_EXEC_NOT_TEST_ACCEPTANCE" and
            ready["logicalArgv"]==request["logicalArgv"]==primary["logicalArgv"] and
            ready["owner"]["pid"]==ready["owner"]["pgid"]==ready["owner"]["sid"]==result["pid"] and
            ready["samePIDExecOnly"] is True and ready["execCountAtReceipt"]==0 and
            ready["allNamespaceHandlesClosedBeforeGo"] is True and
            ready["parentProcess"]==request["parentProcess"] and
            ready["beforeNamespaces"]==request["parentNamespaces"] and
            ready["parentMountinfoSHA256"]==request["parentMountinfoSHA256"],
            "same actual f9 boundary request/process and parent namespace baseline")
    require(shim["schema"]=="pinkha-journal68-test-entry-ready-v2" and
            shim["status"]=="PRE_EXEC_ONLY_REQUIRES_ORIGINAL68_EVENTS_AND_NORMAL_GROUP_CLOSURE" and
            shim["boundaryReady"]==boundary["ready"] and shim["originalGoLeader"]==ready["owner"] and
            shim["samePIDExecOnly"] is True and shim["execCountAtReceipt"]==0 and shim["children"]==0 and
            shim["testOrRuntimeAcceptance"] is False and shim["namespaces"]==ready["afterNamespaces"] and
            shim["restrictedStatus"]==ready["restrictedStatus"] and
            shim["actualTestArgv"]==audit["actualTestArgv"] and
            shim["binary"]==audit["linkedOrCacheCopiedBinary"] and
            shim["process"]["ppid"]==result["pid"] and
            shim["process"]["pgid"]==shim["process"]["sid"]==result["pid"],
            "original exact generated-test execution receipt")
    logical=primary["logicalArgv"]
    require(type(logical) is list and len(logical)==14 and
            logical[0]=="/mnt/development/toolchains/go1.27.4/go/bin/go" and logical[1:11]==
            ["test","-json","-x","-work","-count=1","-p=1","-parallel=1","-timeout=120s","-run",
             selection["anchoredFilter"]] and logical[-1]=="./internal/migrationintent" and
            logical[11]=="-exec" and logical[12]==" ".join([request["python"]["path"],"-I","-B",
                PREP+"/journal_test_exec.py",str(shim["request"]["bytes"]),shim["request"]["sha256"]]),
            "one current selected Go command with unchanged default vet and cache controls")
    require(result["argv"]==[request["python"]["path"],"-I","-B","-c",BOOTSTRAP,
            PREP+"/journal_boundary.py","60715",
            "809d2ee4eb12c051fe0bc28ed3b6f722aeb2728e4197ef21f7403b55465694dd",
            output+"/request.json",str(ready["request"]["bytes"]),ready["request"]["sha256"]],
            "entire original f9 argv equals the exact current bootstrap/control/request")
    require(primary["environment"]==request["environment"] and
            set(primary["environment"]) in (set(EXPECTED_ENV),set(EXPECTED_ENV)|{"HOME"}) and
            all(primary["environment"][key]==value for key,value in EXPECTED_ENV.items()) and
            ("HOME" not in primary["environment"] or type(primary["environment"]["HOME"]) is str) and
            primary["environment"]["CGO_ENABLED"]=="1" and
            primary["environment"]["GOPROXY"]=="off" and primary["environment"]["GOSUMDB"]=="off" and
            primary["environment"]["GOWORK"]=="off" and primary["environment"]["GOFLAGS"]=="-mod=readonly",
            "original literal no-network module/tool environment")
    # Exact child/mount/Cgo/parser obligations remain proved by the pinned
    # controller/auditor's original exit0; no substitute host census is performed.
    require(ready["environmentSHA256"]==hashlib.sha256(canonical(primary["environment"])).hexdigest() and
            shim_request["compilerEnvironment"]==primary["environment"] and
            ready["testEntryRequest"]==only_pin(shim["request"]) and
            shim_request["selection"]==ready["selection"] and
            shim_request["gnuObservation"]==ready["gnuObservation"],
            "whole original immutable input/request correspondences")
    generated=audit["retainedGeneratedProofs"]
    require(type(generated) is list and len(generated)<=1024,"bounded original retained generated proofs")
    for item in generated:
        require(set(item)=={"original","retained"} and
                item["retained"]["bytes"]==item["original"]["bytes"] and
                item["retained"]["sha256"]==item["original"]["sha256"] and
                item["retained"]["path"]==output+"/evidence/generated-"+
                    hashlib.sha256(item["original"]["path"].encode()).hexdigest()+".bin",
                "same actual generated bytes in exact private retained path")
        artifact(item["retained"],maximum=2097152)
    require(provenance["schema"]=="pinkha-journal68-current-artifact-provenance-v1" and
            provenance["status"]=="PROVISIONAL_REQUIRES_FINAL_INPUT_PAIR_AND_ORIGINAL_JOB" and
            provenance["work"]==audit["work"] and
            provenance["summary"]==final["finalArtifactAudit"] and
            final["finalArtifactAudit"]["artifacts"]==len(provenance["artifacts"]) and
            final["finalArtifactAudit"]["canonicalProofSHA256"]==
                hashlib.sha256(canonical(provenance["artifacts"])+b"\n").hexdigest() and
            final["finalArtifactAudit"]["allCurrentMetadataAndOverlayPrecedenceExact"] is True and
            final["finalArtifactAudit"]["qualifiedLowerPayloadBytesRead"]==0,
            "same complete original artifact/overlay provenance after persistence")
    retained=[shim["request"],ready["request"],boundary["started"],boundary["result"],
              primary["originalLog"],boundary["ready"],primary["testEntry"]]
    retained.extend(item["retained"] for item in generated)
    retained.extend([final["artifactProvenance"],final["primary"],final["terminalCandidate"]])
    require(len({pin["path"] for pin in retained})==len(retained) and
            set(artifacts)=={pin["path"] for pin in retained},"whole exact original retained-artifact set")
    for pin in retained:
        artifact(pin)
    def retention(rows):
        return {"artifacts":len(rows),"allWholePinsAndFull11Exact":True,
                "pinsSHA256":hashlib.sha256(canonical(rows)+b"\n").hexdigest()}
    require(final["finalRetainedAudit"]==retention(retained) and
            terminal["retainedBeforeTerminal"]==retention(retained[:-1]),
            "reconstructed original ordered retained full-pin digests before/after terminal")
    before_final=primary["prerequisitesBeforeFinal"]
    require(before_final["schema"]=="pinkha-journal68-sdk838-gnu8-prerequisite-reuse-v3" and
            before_final["status"]=="UNQUALIFIED" and before_final["completedPairs"]==0 and
            before_final["awaitingAfter"] is True and before_final["closed"] is False and
            before_final["closeReport"] is None and
            before_final["before"]==final["prerequisiteSummary"]["before"] and before_final["after"] is None,
            "immutable primary retains genuine pre-after-pair provisional state")
    controls_final=final["finalControls"]
    require(controls_final["phase"]=="after final receipts and prerequisite pair" and
            controls_final["callerControls"]==17 and controls_final["complete"] is True and
            controls_final["sharedPrerequisiteControls"]["allWholeHashesAndFull11Equal"] is True and
            controls_final["sharedPrerequisiteControls"]["files"]==
                final["prerequisiteSummary"]["after"]["controls"]["files"],
            "mandatory whole-control audit after immutable receipts and after-pair")
    require(type(primary["inputAudits"]) is list and 1<=len(primary["inputAudits"])<=16 and
            all(row["complete"] is True and row["callerControls"]==17 and
                row["callerControlVectorSHA256"]==controls_final["callerControlVectorSHA256"]
                for row in primary["inputAudits"]),"same current control vector throughout runtime")
    resource_sample(primary["initialResources"],True)
    for row in primary["sampledResources"]+[primary["resourcesBeforeFinal"],
                  terminal["resourcesBeforeTerminal"],final["resourcesAfterFinalReceipts"]]:
        resource_sample(row)
    require(len(primary["sampledResources"])<=140 and
            final["resourcesAfterFinalReceipts"]["groupMembers"]==0,
            "finite resource observations and no actual remaining group members")
    require(final["parentAfter"]==terminal["parentAfter"]==boundary["parentAfter"],
            "same ordinary parent namespace/mount state across post-closure persistence")
    return {"schema":"pinkha-journal838-original-result-qualification-v1",
        "status":"ORIGINAL_JOURNAL68_CURRENT838_COMPONENT_PASS_NO_NATIVE_ACCEPTANCE",
        "original":raw_pin(original_raw),"expectedOriginalJob":dict(expected_job),
        "installationOriginal":installation["original"],"installerSource":installation["installerSource"],
        "currentParent":dict(PARENT_PIN),"currentEntry":dict(ENTRY_PIN),
        "primary":final["primary"],"terminalCandidate":final["terminalCandidate"],
        "originalGoLog":primary["originalLog"],"prerequisiteClose":final["prerequisiteClose"],
        "prerequisiteSummary":final["prerequisiteSummary"],"closeQualification":close,
        "testEvents":events,"allOriginalGroupsClosedNormally":True,
        "allRetainedPinsReconstructed":True,"retainedArtifacts":len(retained),
        "wholeReceivedControlBytes":sum(len(raw) for raw in controls.values()),
        "wholeReceivedEvidenceBytes":sum(len(raw) for raw in artifacts.values()),
        "defaultVet":True,"CGO_ENABLED":"1","normalCacheHitsAllowed":True,
        "oldMethodEvents":0,"nativeAcceptance":False,"migration156SecureKeyAcceptance":False,
        "newHostActions":0,"newCompilerInvocations":0,"newTestInvocations":0}

def inspect_original_failure(original_raw,expected_job,retained_failure_raw=None):
    require(type(original_raw) is bytes and 0<len(original_raw)<=1048576,"bounded complete failure original")
    outer=original_envelope(original_raw)
    require(type(outer) is dict and set(outer)=={"ok","job"} and outer["ok"] is True and
            type(expected_job) is dict and set(expected_job)=={"id","timeoutSeconds"} and
            expected_job["timeoutSeconds"]==720 and outer["job"]["id"]==expected_job["id"] and
            outer["job"]["timeout_s"]==720,"independently bound original failure job")
    job=outer["job"]
    require(job["status"]!="succeeded" or job.get("exit_code")!=0 or job.get("error") is not None,
            "failure inspection cannot replace positive qualification")
    value=terminal_record(job["output"],262144)
    require(value["schema"]=="pinkha-journal68-qualified-controller-stdout-v2" and
            value["status"]=="FAIL_UNQUALIFIED" and value["futureNativeGrant"] is False,
            "original unqualified failure only")
    custody=value.get("prerequisiteExceptionCustody")
    retained_pin=value.get("terminalFailure")
    if retained_pin is not None:
        require(type(retained_failure_raw) is bytes and 0<len(retained_failure_raw)<=262144 and
                len(retained_failure_raw)==retained_pin["bytes"] and
                hashlib.sha256(retained_failure_raw).hexdigest()==retained_pin["sha256"],
                "whole original retained failure artifact")
        saved=parse(retained_failure_raw)
        require(retained_failure_raw==canonical(saved)+b"\n" and
                saved["schema"]=="pinkha-journal68-terminal-failure-v2" and saved["status"]=="FAIL_UNQUALIFIED" and
                saved["prerequisiteExceptionCustody"]==custody and
                saved["prerequisiteClose"]==value["prerequisiteClose"] and
                saved["failure"]==value["failure"],"whole constructor custody retained in both original forms")
    else:
        require(retained_failure_raw is None,"no invented saved failure body")
    return {"schema":"pinkha-journal838-original-failure-retention-v1","status":"FAIL_UNQUALIFIED",
        "original":raw_pin(original_raw),"originalFinal":value,
        "retainedFailure":raw_pin(retained_failure_raw) if retained_failure_raw is not None else None,
        "prerequisiteExceptionCustody":custody,"prerequisiteClose":value.get("prerequisiteClose"),
        "positiveClosureInferred":False,"journalAcceptance":False,"nativeAcceptance":False}
