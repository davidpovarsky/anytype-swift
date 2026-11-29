#!/usr/bin/env python3
"""Run the original Swift generators with actual closed universal FileSplit and
SwiftProtobuf products. Preserve complete current custom source and every genuine
output; typecheck the complete selected Protocol family without source activation.
"""
from __future__ import annotations
import argparse, gzip, hashlib, importlib.util, json, os, resource, shutil, stat, sys, tarfile, time, types
from pathlib import Path, PurePosixPath
sys.dont_write_bytecode = True
PREP = CONTROL = OUTPUT = RECOVERY = None
HOSTED_BRIDGE_SHA = '60c0f765960b43a7ccd3d487efe0aac089357f8b0b9dbb2ba2ecb62e93a8b124'
RELOCATION_CONTRACT_SHA = 'cf38801d5f40f442215172662e0a8e712ade4646214647737876bb51a71ec944'
OWNER_SHA = '73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a'
INPUTS_SHA = '31bec4d255db08119909bb8212ab91c1822314374358c99b24819fa102aa8ac3'
POLICY = {'phaseSeconds':3000,'commandSeconds':1800,'buildCommandSeconds':1800,
          'liveFloorBytes':2*1024**3,'concurrentAllowanceBytes':128*1024**2,
          'estimatedIncrementBytes':1280*1024**2,'maximumOwnedGrowthBytes':2*1024**3,
          'terminalReserveBytes':8*1024**2,'maximumNewFileBytes':512*1024**2,
          'maximumOneLogBytes':16*1024**2,'maximumLogsBytes':64*1024**2,
          'metadataEntries':150000,'metadataScanSeconds':30,'allocationSampleSeconds':5}

def need(ok, message):
    if not ok: raise RuntimeError(message)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def physical(path):
    path = Path(path)
    need(path.is_absolute(), 'absolute path required')
    for parent in reversed([path,*path.parents]):
        st = parent.lstat()
        need(not stat.S_ISLNK(st.st_mode), 'symlink path refused: '+str(parent))
    return path

def read(path, maximum=16*1024**2):
    path=physical(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_size<=maximum,'bounded regular file required')
        chunks=[]
        while True:
            data=os.read(fd,1024**2)
            if not data:break
            chunks.append(data)
        b=os.fstat(fd)
        fields=('st_dev','st_ino','st_mode','st_size','st_mtime_ns','st_ctime_ns')
        need(all(getattr(a,k)==getattr(b,k) for k in fields),'file changed while read')
        return b''.join(chunks)
    finally:os.close(fd)

def row(path):
    raw=read(path,256*1024**2)
    return {'path':str(path),'bytes':len(raw),'sha256':sha(raw)}

def put(path, raw, mode=0o600):
    path=Path(path);path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    physical(path.parent)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    try:
        remaining=memoryview(raw)
        while remaining:
            count=os.write(fd,remaining);need(count>0,'write failed');remaining=remaining[count:]
        os.fsync(fd)
    finally:os.close(fd)
    need(read(path,256*1024**2)==raw,'whole write readback differs')
    return row(path)

def write_json(path,value):
    return put(path,(json.dumps(value,indent=2,sort_keys=True)+'\n').encode())

def module(path, name, digest):
    need(sha(read(path))==digest,'source module differs')
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result

def qualify_module_cache_lock_alias(path,target,observed):
    """Read metadata only for LLVM's same-directory PCM lock link."""
    path=Path(path);cache=OUTPUT/'module-cache'
    build=OUTPUT/'candidate-swift'/'Tools'/'anytype-swift-filesplit'/'.build'
    for architecture in ('arm64','x86_64'):
        private_cache=build/(architecture+'-apple-macosx')/'release'/'ModuleCache'
        if path.is_relative_to(private_cache):cache=private_cache
    need(path.is_relative_to(cache) and path.name.endswith('.pcm.lock'),'owned PCM lock path required')
    stem=path.name[:-len('.pcm.lock')]
    need(stem and all(c in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-' for c in stem),
         'exact PCM lock filename required')
    need(observed.st_uid==os.getuid() and observed.st_nlink==1,'same-UID PCM lock alias required')
    target_path=Path(target) if os.path.isabs(target) else path.parent/target
    need(target and target_path.parent==path.parent,'PCM lock target must be immediate same directory')
    prefix=path.name+'-';suffix=target_path.name[len(prefix):]
    need(target_path.name.startswith(prefix) and len(suffix)==8
         and all(c in '0123456789abcdefABCDEF' for c in suffix),'exact LLVM unique PCM lock target required')
    physical(path.parent)
    directory=cache
    for part in ('',*path.parent.relative_to(cache).parts):
        if part:directory=directory/part
        st=directory.lstat()
        need(stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid(),'physical owned module-cache directory required')
    fields=('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
    parent_fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        parent=os.fstat(parent_fd);named_parent=path.parent.lstat()
        need((parent.st_dev,parent.st_ino,parent.st_uid,parent.st_mode)==
             (named_parent.st_dev,named_parent.st_ino,named_parent.st_uid,named_parent.st_mode),
             'PCM lock immediate physical directory changed')
        fd=os.open(target_path.name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=parent_fd)
        try:
            a=os.fstat(fd);named=os.stat(target_path.name,dir_fd=parent_fd,follow_symlinks=False)
            need(stat.S_ISREG(a.st_mode) and a.st_uid==os.getuid() and a.st_dev==parent.st_dev
                 and a.st_nlink==1 and a.st_size<=1024,'bounded physical same-UID PCM lock target required')
            need(all(getattr(a,k)==getattr(named,k) for k in fields),'PCM lock target descriptor/name changed')
            link=os.stat(path.name,dir_fd=parent_fd,follow_symlinks=False)
            need(all(getattr(observed,k)==getattr(link,k) for k in fields)
                 and os.readlink(path.name,dir_fd=parent_fd)==target,'PCM lock alias identity changed')
            z=os.fstat(fd)
            need(all(getattr(a,k)==getattr(z,k) for k in fields),'PCM lock target changed')
            return {'targetPath':str(target_path),'targetMetadata':{k:getattr(a,k) for k in fields},
                    'targetAllocatedBytes':a.st_blocks*512,'targetLogicalBytes':a.st_size,
                    'payloadRead':False,'targetCountedConservatively':True}
        finally:os.close(fd)
    finally:os.close(parent_fd)

class Budget:
    """Sample one fresh owned root, without following SwiftPM output aliases.
    Relative .build aliases and exact same-directory owned PCM lock links are
    admitted without traversal. PCM lock targets are also counted conservatively,
    even when the ordinary directory scan counts the physical target again.
    Estimate-based admission and a sampled maximum are distinct safeguards.
    """
    def __init__(self):
        self.started=time.monotonic();self.deadline=self.started+POLICY['phaseSeconds']
        self.command_deadline=None;self.last=-1.0;self.peak=0;self.latest=None;self.minimum_free=None
        self.latched=None;self.latest_alias=None
    def pulse(self):
        now=time.monotonic()
        need(now<self.deadline,'Swift tool phase deadline')
        if self.command_deadline is not None:need(now<self.command_deadline,'Swift tool command deadline')
        free=shutil.disk_usage(OUTPUT).free
        self.minimum_free=free if self.minimum_free is None else min(self.minimum_free,free)
        need(free>=POLICY['liveFloorBytes']+POLICY['concurrentAllowanceBytes'],'Swift tool live floor and concurrent reserve')
        return free
    def check(self, force=False):
        free=self.pulse();now=time.monotonic()
        if not force and now-self.last<POLICY['allocationSampleSeconds']:return
        started=now;lastpulse=now;entries=allocated=logical=logs=links=0;pcm_locks=pcm_target_bytes=0;stack=[OUTPUT]
        allowed=OUTPUT/'candidate-swift'/'Tools'/'anytype-swift-filesplit'/'.build'
        while stack:
            directory=stack.pop()
            try:items=os.scandir(directory)
            except FileNotFoundError:continue
            with items:
                for entry in items:
                    now=time.monotonic()
                    if now-lastpulse>=1:free=self.pulse();lastpulse=now
                    need(now-started<POLICY['metadataScanSeconds'],'Swift metadata scan deadline')
                    entries+=1;need(entries<=POLICY['metadataEntries'],'Swift metadata entry bound')
                    try:st=entry.stat(follow_symlinks=False)
                    except FileNotFoundError:continue
                    allocated+=st.st_blocks*512
                    p=Path(entry.path)
                    if stat.S_ISLNK(st.st_mode):
                        self.latest_alias={'path':str(p),'target':None,'decision':'OBSERVED_NOT_ADMITTED',
                            'linkMetadata':{k:getattr(st,k) for k in
                                ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')}}
                        try:
                            target=os.readlink(p);self.latest_alias['target']=target
                            if (p.is_relative_to(OUTPUT/'module-cache') or
                                p.is_relative_to(allowed/'arm64-apple-macosx'/'release'/'ModuleCache') or
                                p.is_relative_to(allowed/'x86_64-apple-macosx'/'release'/'ModuleCache')):
                                lock=qualify_module_cache_lock_alias(p,target,st)
                                allocated+=lock['targetAllocatedBytes'];logical+=lock['targetLogicalBytes']
                                pcm_target_bytes+=lock['targetAllocatedBytes'];pcm_locks+=1
                                self.latest_alias.update(decision='ADMITTED_OWNED_PCM_LOCK',qualification=lock)
                            else:
                                need(p.is_relative_to(allowed),'Swift alias outside owned .build')
                                need(target and not os.path.isabs(target),'absolute Swift alias refused')
                                resolved=p.resolve(strict=False)
                                need(resolved.is_relative_to(allowed),'Swift alias escapes owned .build')
                                self.latest_alias['decision']='ADMITTED_RELATIVE_BUILD_ALIAS'
                        except BaseException as error:
                            self.latest_alias.update(decision='REJECTED',errorType=type(error).__name__,error=str(error))
                            raise
                        links+=1
                        continue
                    if stat.S_ISDIR(st.st_mode):stack.append(p);continue
                    need(stat.S_ISREG(st.st_mode),'Swift output kind refused')
                    need(st.st_size<=POLICY['maximumNewFileBytes'],'Swift new-file bound')
                    logical+=st.st_size
                    if entry.name=='original.log':
                        need(st.st_size<=POLICY['maximumOneLogBytes'],'Swift log bound')
                        logs+=st.st_size
        free=self.pulse()
        remaining=max(0,POLICY['estimatedIncrementBytes']-allocated)
        self.latest={'at':time.time(),'freeBytes':free,'allocatedBytes':allocated,'logicalBytes':logical,
                     'entries':entries,'internalAliases':links,'ownedPCMLockAliases':pcm_locks,
                     'conservativePCMLockTargetBytes':pcm_target_bytes,'logsBytes':logs,'scanSeconds':time.monotonic()-started,
                     'remainingEstimatedIncrementBytes':remaining,
                     'requiredFreeBytes':POLICY['liveFloorBytes']+POLICY['concurrentAllowanceBytes']+remaining}
        self.peak=max(self.peak,allocated);self.last=time.monotonic()
        need(logs<=POLICY['maximumLogsBytes'],'Swift aggregate log bound')
        need(allocated<=POLICY['maximumOwnedGrowthBytes']-POLICY['terminalReserveBytes'],'Swift sampled allocation ceiling')
        need(free>=self.latest['requiredFreeBytes'],'Swift remaining estimate and live reserve unavailable')

class LiveProcess:
    def __init__(self, process, budget):self.process=process;self.budget=budget;self.guard=True
    def __getattr__(self,name):return getattr(self.process,name)
    def poll(self):
        if self.guard:
            try:self.budget.check()
            except BaseException:
                self.guard=False
                raise
        return self.process.poll()

def bind_owner(owner_module,budget):
    actual=owner_module.subprocess
    proxy=types.SimpleNamespace(**vars(actual))
    def spawn(*args,**kwargs):return LiveProcess(actual.Popen(*args,**kwargs),budget)
    proxy.Popen=spawn
    owner_module.subprocess=proxy
    class GuardedCommands(owner_module.Commands):
        def _terminate_owned_process(self, process, outcome):
            # Never let a resource observation interrupt the original cleanup.
            if isinstance(process,LiveProcess):process.guard=False
            return super()._terminate_owned_process(process,outcome)
    return GuardedCommands

def run(owner,budget,label,argv,cwd,timeout=None,checked=True,extra=None):
    budget.check(True);budget.command_deadline=time.monotonic()+min(timeout or POLICY['commandSeconds'],budget.deadline-time.monotonic())
    owner.cwd=Path(cwd);previous=owner.environment.copy()
    if extra:owner.environment.update(extra)
    try:
        return owner.run([str(x) for x in argv],label,timeout=max(.01,budget.command_deadline-time.monotonic()),checked=checked,capacity=True)
    finally:
        budget.command_deadline=None;owner.environment=previous

def source_admission(inputs):
    facts=[]
    for item in inputs['originalSwiftInputs']:
        p=Path(item['copy']['path']);raw=read(p,128*1024**2)
        need(len(raw)==item['bytes'] and sha(raw)==item['sha256'],'original Swift input differs: '+item['path'])
        need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==item['git_blob'],'original Swift Git blob differs')
        st=p.lstat()
        need(stat.S_IMODE(st.st_mode)==item['sourceMode'] and st.st_uid==item['sourceUID'] and st.st_gid==item['sourceGID'],'original Swift source metadata differs')
        facts.append({'path':item['path'],'sourcePath':str(p),'bytes':len(raw),'sha256':sha(raw),
                      'metadata':{k:getattr(st,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')}})
    for key in ('owner','generator','pins','sourceIndex','copyCorrection'):
        item=inputs[key];raw=read(item['path'],16*1024**2)
        need(len(raw)==item['bytes'] and sha(raw)==item['sha256'],'control source differs: '+key)
        st=Path(item['path']).lstat()
        facts.append({'role':key,**item,'metadata':{k:getattr(st,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')}})
    return facts

def git_tree(rows):
    directories={'':{}}
    for item in rows:
        parts=PurePosixPath(item['path']).parts
        need(parts and not item['path'].startswith('/') and '..' not in parts,'Git member path invalid')
        parent=''
        for part in parts[:-1]:
            child=part if not parent else parent+'/'+part
            directories.setdefault(parent,{})[part]=('40000',child)
            directories.setdefault(child,{})
            parent=child
        need(parts[-1] not in directories[parent],'duplicate Git leaf')
        directories[parent][parts[-1]]=(item['mode'],item['sha'])
    resolved={}
    for path in sorted(directories,key=lambda x:(x.count('/'),len(x)),reverse=True):
        entries=[]
        for name,(mode,value) in directories[path].items():
            digest=resolved[value] if mode=='40000' else value
            entries.append((name+('/' if mode=='40000' else ''),(mode+' '+name).encode()+b'\0'+bytes.fromhex(digest)))
        body=b''.join(value for _,value in sorted(entries,key=lambda x:x[0].encode()))
        resolved[path]=hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest()
    return resolved['']

def ref_read(ref, maximum=2*1024**2):
    raw=read(ref['path'],maximum)
    need(len(raw)==ref['bytes'] and sha(raw)==ref['sha256'],'whole input reference differs')
    return raw

def state(path):
    st=Path(path).lstat()
    return {k:getattr(st,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')}

def routing():
    return ['--cache-path',str(OUTPUT/'swiftpm/cache'),'--config-path',str(OUTPUT/'swiftpm/config'),
            '--security-path',str(OUTPUT/'swiftpm/security'),'--manifest-cache','local']

def run_text(owner,budget,label,argv,cwd,seconds):
    log,outcome=run(owner,budget,label,argv,cwd,seconds)
    return read(log,POLICY['maximumOneLogBytes']).decode('utf-8'),row(log),outcome

def primary_dependencies(inputs):
    result=[]
    for item in inputs['dependencies']:
        raw=ref_read(item['treeOriginal'],1024**2)
        decoded=gzip.decompress(raw)
        need(len(decoded)==item['treeUncompressed']['bytes'] and sha(decoded)==item['treeUncompressed']['sha256'],'primary dependency tree bytes differ')
        tree=json.loads(decoded)
        need(tree['sha']==item['tree'] and tree['truncated'] is False,'complete primary dependency tree required')
        files=[r for r in tree['tree'] if r['type']=='blob']
        need(all(r['mode'] in ('100644','100755') for r in files),'dependency special source file refused')
        need(len(files)==item['files'] and sum(r['size'] for r in files)==item['logicalBytes'],'dependency source census differs')
        need(git_tree(files)==item['tree'],'dependency full Git tree differs')
        package=ref_read(item['packageOriginal'],1024**2)
        expected=next(r for r in files if r['path']=='Package.swift')
        need(hashlib.sha1(b'blob '+str(len(package)).encode()+b'\0'+package).hexdigest()==expected['sha'],'primary package body differs')
        result.append({**item,'filesTable':files})
    need({r['identity'] for r in result}=={'swift-syntax','swift-argument-parser'},'exact original two dependencies required')
    return result

def verify_sources(root, expected, budget, skip_git=False):
    root=physical(root);table={r['path']:r for r in expected};seen=set();facts=[];stack=[root];started=time.monotonic();count=0
    while stack:
        directory=stack.pop()
        with os.scandir(directory) as items:
            for item in items:
                budget.pulse();need(time.monotonic()-started<60,'dependency source read deadline')
                p=Path(item.path);relative=p.relative_to(root).as_posix();s=item.stat(follow_symlinks=False)
                count+=1;need(count<=5000,'dependency entry bound')
                if skip_git and relative=='.git':
                    need(stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode),'checkout Git metadata kind differs');continue
                need(not stat.S_ISLNK(s.st_mode),'dependency source symlink refused')
                if stat.S_ISDIR(s.st_mode):stack.append(p);continue
                need(stat.S_ISREG(s.st_mode) and relative in table and relative not in seen,'dependency source membership differs')
                x=table[relative];a=state(p);raw=read(p,4*1024**2)
                need(state(p)==a and len(raw)==x['size'],'dependency source metadata/length differs')
                need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==x['sha'],'dependency source Git blob differs')
                admitted_modes=(0o644,0o444) if x['mode']=='100644' else (0o755,0o555)
                need(stat.S_IMODE(s.st_mode) in admitted_modes,'unexpected checkout file mode')
                facts.append({'relativePath':relative,'bytes':len(raw),'sha256':sha(raw),'gitBlob':x['sha'],'gitMode':x['mode'],'metadata':a})
                seen.add(relative)
    need(seen==set(table),'incomplete dependency source')
    return sorted(facts,key=lambda r:r['relativePath'])

def fixed_source_rows(inputs,root,budget=None):
    facts=[]
    for item in inputs['selectedOriginalSourceRows']:
        if budget:budget.pulse()
        p=Path(root)/item['path'];a=state(p);raw=read(p,4*1024**2)
        need(len(raw)==item['bytes'] and sha(raw)==item['sha256'] and state(p)==a,'original filesplit input differs')
        need(stat.S_IMODE(a['st_mode'])==item['sourceMode'],'original filesplit source mode differs')
        facts.append({'relativePath':item['path'],'path':str(p),'bytes':len(raw),'sha256':sha(raw),'metadata':a})
    need(len(facts)==7,'exact original seven package/Makefile source files required')
    return facts

def closed_binary_copy(source,target,budget):
    budget.pulse();a=state(source);raw=read(source,128*1024**2)
    need(state(source)==a and stat.S_IMODE(a['st_mode'])&0o111,'built original executable differs')
    result=put(target,raw,stat.S_IMODE(a['st_mode']))
    return {'original':{'path':str(source),'bytes':len(raw),'sha256':sha(raw),'metadata':a},'copy':result}

def authenticated_reference(reference,budget=None,maximum=128*1024**2):
    if budget:budget.pulse()
    p=physical(reference['path']);a=state(p)
    need(a['st_uid']==os.getuid() and a['st_nlink']==1 and stat.S_ISREG(a['st_mode']),
         'owned regular input required: '+str(p))
    raw=ref_read(reference,maximum)
    need(state(p)==a,'input metadata changed: '+str(p))
    return raw,{'reference':{k:reference[k] for k in ('path','bytes','sha256')},'metadata':a}

def exact_copy(reference,target,budget,mode=0o644):
    raw,fact=authenticated_reference(reference,budget)
    copied=put(target,raw,mode)
    return copied,fact

def bounded_output_files(root,budget,maximum=10000):
    root=physical(root);need(root.is_dir(),'generated directory absent: '+str(root))
    rows=[];stack=[root];count=0;started=time.monotonic()
    while stack:
        directory=stack.pop()
        with os.scandir(directory) as items:
            for item in items:
                budget.pulse();need(time.monotonic()-started<60,'finite generated inventory deadline')
                count+=1;need(count<=maximum,'finite generated inventory count')
                p=Path(item.path);s=item.stat(follow_symlinks=False)
                need(not stat.S_ISLNK(s.st_mode) and s.st_uid==os.getuid(),
                     'generated path must be physical and owned: '+str(p))
                if stat.S_ISDIR(s.st_mode):stack.append(p);continue
                need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=POLICY['maximumNewFileBytes'],
                     'generated regular-file bound')
                a=state(p);r=row(p);need(state(p)==a,'generated file changed while hashing')
                rows.append({'relativePath':p.relative_to(root).as_posix(),**r,
                             'mode':stat.S_IMODE(s.st_mode),'metadata':a})
    return sorted(rows,key=lambda x:x['relativePath'])

def selected_source_rows(inputs,budget):
    manifest=json.loads(ref_read(inputs['sourceMap'],2*1024**2))
    need(len(manifest['files'])==inputs['sourceCount']==2809
         and manifest['virtualTreeAfterGeneration']==inputs['sourceTree'],
         'exact reviewed whole Heart source map required')
    table={x['path']:x for x in manifest['files']};need(len(table)==2809,'duplicate Heart source path')
    wanted={}
    for x in inputs['rawProtos']+inputs['flatProtos']+inputs['bundleJSON']:
        need(x==table[x['path']],'selected original Heart input differs from complete source map')
        if x['path'] in wanted:need(wanted[x['path']]==x,'inconsistent duplicate selected source')
        wanted[x['path']]=x
    facts=[]
    for name,x in sorted(wanted.items()):
        ref={'path':x['wholeBodyPath'],'bytes':x['bytes'],'sha256':x['sha256']}
        raw,fact=authenticated_reference(ref,budget,2*1024**2)
        need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==x['gitBlob'],
             'selected original Heart Git blob differs')
        need(stat.S_IMODE(fact['metadata']['st_mode'])==x['mode'],'selected original Heart mode differs')
        facts.append({'relativePath':name,'sourceMapRow':x,**fact})
    return facts

def admit_original_products(inputs,plan,budget):
    records=[]
    def original(ref,maximum=16*1024**2):
        raw,fact=authenticated_reference(ref,budget,maximum);records.append(fact);return raw
    pb=json.loads(original(inputs['actualSwiftProtobuf']['receipt']))
    pr=json.loads(original(inputs['actualSwiftProtobuf']['rootReceipt']))
    need(pb['status']=='PASS_ORIGINAL_SWIFTPROTOBUF_PRODUCT_QUALIFICATION'
         and pb['allKnownGroupsClosed'] is True and pr['controllerInvocations']==1
         and pr['controllerExitCode']==0 and pr['allKnownGroupsClosed'] is True
         and pr['locksMetadataPreserved'] is True and pr['locksReleased']==2,
         'genuine closed original SwiftProtobuf product qualification required')
    need(pr['originalTerminal']==inputs['actualSwiftProtobuf']['receipt']
         and pr['controllerSHA256']==inputs['actualSwiftProtobuf']['controllerSHA256'],
         'SwiftProtobuf original owner/terminal binding differs')
    need(pb['products']==inputs['actualSwiftProtobuf']['products']
         and pb['sourceCommit']=='c6fe6442e6a64250495669325044052e113e990c'
         and pb['sourceTree']=='8df09ebe5814bb680ea10d7804d833e5decd0a82'
         and pb['originalInputsUnchanged'] is True and pb['originalRecordsUnchanged'] is True,
         'original SwiftProtobuf source and custody required')
    products=json.loads(original(pb['products']))
    need(products['actualVersion']==inputs['actualSwiftProtobuf']['expectedVersion']
         and products['plugin']==inputs['actualSwiftProtobuf']['expectedPlugin']
         and products['sourceCommit']==pb['sourceCommit'] and products['sourceTree']==pb['sourceTree'],
         'actual original SwiftProtobuf product identity differs')
    original(products['plugin'],128*1024**2)
    need(state(products['plugin']['path'])==products['pluginMetadata'],'original plugin physical identity changed')
    expected_modules=inputs['actualSwiftProtobuf']['expectedModule']
    need(len(products['module'])==len(expected_modules)==1,'exact original SwiftProtobuf module cohort required')
    for x,wanted in zip(products['module'],expected_modules):
        need({k:x['original'][k] for k in ('path','bytes','sha256')}==wanted['original']
             and x['retained']==wanted['retained'],'module consumer identity differs')
        original(x['original']);original(x['retained'])
        need(state(x['original']['path'])==x['original']['metadata'],'original SwiftProtobuf module changed')
    for name in ('recoveredSource','stagedSource','sourceInputs','productCustody','predecessorCustody'):
        before=pb[name+'Before'];after=pb[name+'After']
        need(original(before,8*1024**2)==original(after,8*1024**2),'accepted SwiftProtobuf before/after evidence differs')
    for x in pb['reusedOriginalCommands']:
        for name in ('started.json','process-exit.json','result.json','original.log'):original(x[name])
    original(products['literalQualifierFailure']);original(products['versionLog'])
    fs=json.loads(original(inputs['actualFileSplit']['receipt']))
    fr=json.loads(original(inputs['actualFileSplit']['rootReceipt']))
    need(fs['status']=='PASS_ORIGINAL_UNIVERSAL_FILESPLIT_BUILD'
         and fs['allKnownGroupsClosed'] is True and fs['originalUniversalBuildCompleted'] is True
         and fs['originalInputsUnchanged'] is True and fs['originalResolverReused'] is True
         and fs['resolverInvoked'] is False and fs['testsInvoked'] is False,
         'genuine closed original universal FileSplit required')
    need(fr['controllerInvocations']==1 and fr['controllerExitCode']==0
         and fr['controllerSHA256']==inputs['actualFileSplit']['controllerSHA256']
         and fr['originalTerminal']==inputs['actualFileSplit']['receipt']
         and fr['allKnownGroupsClosed'] is True and fr['locksMetadataPreserved'] is True
         and fr['locksReleased']==2,'exact original FileSplit owner/terminal binding differs')
    need(fs['products']==inputs['actualFileSplit']['products']
         and fs['priorFailedReceipt']==inputs['actualFileSplit']['priorFailure'],
         'FileSplit actual products or literal prior failure binding differs')
    fproducts=json.loads(original(fs['products']))
    need(set(fproducts['architectures'])=={'arm64','x86_64'} and len(fproducts['architectures'])==2
         and fproducts['backend']=='native' and fproducts['singleArchitectureCompilations']==2
         and fproducts['genuineLipoAssembly'] is True,'both original FileSplit architectures and genuine lipo required')
    original(fproducts['consumerPath'],128*1024**2)
    need(fproducts['consumerPath']==inputs['actualFileSplit']['consumerPath'],'selected FileSplit consumer differs')
    for thin in fproducts['thinProducts']:
        original(thin['binary'],128*1024**2)
        need(state(thin['binary']['path'])==thin['metadata'],'original thin FileSplit product changed')
        original(thin['architecturesLog']);original(thin['binPathLog'])
    need({x['architecture'] for x in fproducts['thinProducts']}=={'arm64','x86_64'},'two thin originals required')
    original(fproducts['architecturesLog']);original(fs['priorFailedReceipt'])
    for name in ('sourceInputs','recoveredSources','stagedSource','nativeBackend','thinProducts','priorOriginals'):
        need(original(fs[name+'Before'],8*1024**2)==original(fs[name+'After'],8*1024**2),
             'accepted FileSplit before/after evidence differs: '+name)
    need(fs['restoredOriginalTest']['copy']==fs['restoredOriginalTestAfter']['copy']
         and fs['restoredOriginalTest']['metadata']==fs['restoredOriginalTestAfter']['metadata'],
         'original restored test custody differs')
    original(fs['restoredOriginalTestAfter']['copy'])
    need(pb['toolchain']==fs['toolchain']==inputs['expectedToolchain'],
         'both genuine tool builds must share the original installed toolchain')
    return products,fproducts,records

def retain_current_consumer(inputs,budget):
    root=physical(inputs['currentConsumerSource']['physicalSourceRoot'])
    table={}
    for x in inputs['currentGeneratedRows']:
        need(x['path'] not in table,'duplicate current generated source');table[x['path']]=x
    for x in inputs['currentProtectedRows']:
        if x['path'] in table:
            need(table[x['path']]['bytes']==x['bytes'] and table[x['path']]['gitBlob']==x['gitBlob'],
                 'protected/current generated identity collision')
        else:table[x['path']]=x
    facts=[];dest=OUTPUT/'before-current'
    for name,x in sorted(table.items()):
        budget.pulse();p=physical(root/name);a=state(p);raw=read(p,2*1024**2)
        need(a==state(p) and a['st_uid']==os.getuid() and a['st_nlink']==1,
             'named current source identity changed')
        need(len(raw)==x['bytes'] and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==x['gitBlob'],
             'named current consumer differs: '+name)
        if 'sha256' in x:
            need(sha(raw)==x['sha256'],'protected current consumer SHA differs')
            need(raw==ref_read(x['reference'],2*1024**2),'retained immutable current primary source differs')
        expected_mode=(int(x['mode'],8)&0o7777) if isinstance(x['mode'],str) else x['mode']
        need(stat.S_IMODE(a['st_mode'])==expected_mode,'named current source mode differs')
        copied=put(dest/name,raw,stat.S_IMODE(a['st_mode']))
        facts.append({'relativePath':name,'original':{'path':str(p),'bytes':len(raw),'sha256':sha(raw)},
                      'gitBlob':x['gitBlob'],'metadata':a,'retained':copied})
    need(len(inputs['currentGeneratedRows'])==696 and len(inputs['currentProtectedRows'])==19,
         'exact current source cohort required; historical733 is not the current count')
    return facts

def verify_reference_facts(facts,budget):
    actual=[]
    for x in facts:
        reference=x.get('reference',x.get('original'))
        raw,fact=authenticated_reference(reference,budget)
        need(fact['metadata']==x['metadata'],'borrowed original physical identity changed')
        actual.append({'reference':fact['reference'],'metadata':fact['metadata']})
    return actual

def preserve_generated_delta(inputs,budget,swift,current):
    table={x['relativePath']:x for x in current};after={}
    for scope in inputs['outputsScopes']:
        p=physical(swift/scope)
        if p.is_dir():
            rows=bounded_output_files(p,budget)
            for x in rows:
                name=(PurePosixPath(scope)/x['relativePath']).as_posix()
                need(name not in after,'overlapping generated scope')
                after[name]={**x,'relativePath':name}
        else:
            a=state(p);r=row(p);need(state(p)==a,'generated leaf changed')
            after[scope]={'relativePath':scope,**r,'mode':stat.S_IMODE(a['st_mode']),'metadata':a}
    selected={name:{**x,'selection':'GENUINE_ORIGINAL_GENERATOR'} for name,x in after.items()}
    protected=[];rule=inputs['protectedGeneratedComparison'];header=rule['onlyPermittedComparisonNormalization']
    need(rule['expectedProtectedFiles']==len(inputs['currentProtectedRows'])==19
         and rule['authoredCurrentFiles']==16,'exact protected consumer cohort required')
    for x in inputs['currentProtectedRows']:
        name=x['path'];original=table[name]
        old=ref_read(original['retained'],2*1024**2)
        need(len(old)==x['bytes'] and sha(old)==x['sha256'],'protected retained current source changed')
        if name.startswith('Modules/ProtobufMessages/Sources/Protocol/'):
            need(name in after,'genuine generation omitted current Protocol type')
            fresh=ref_read(after[name],2*1024**2);comparison='WHOLE_BYTES_IDENTICAL'
            if fresh!=old:
                need(name in rule['currentProtocolPaths'],'generated current Protocol conflict retained for review')
                before=header['before'].encode();replacement=header['after'].encode()
                need(header['occurrences']==1 and fresh.count(before)==1
                     and fresh.replace(before,replacement,1)==old,
                     'generated current Protocol differs beyond exact Source header comment: '+name)
                comparison='EXACT_ONE_SOURCE_HEADER_COMMENT_ONLY'
            selected[name]={'relativePath':name,**original['retained'],
                            'mode':stat.S_IMODE(original['metadata']['st_mode']),
                            'selection':'PRESERVE_CURRENT_WHOLE_BYTES',
                            'genuineGeneratedOriginal':{k:after[name][k] for k in ('path','bytes','sha256')},
                            'comparison':comparison}
        else:
            fresh=physical(swift/name);need(read(fresh,2*1024**2)==old,'current authored consumer copy changed')
            selected[name]={'relativePath':name,**original['retained'],
                            'mode':stat.S_IMODE(original['metadata']['st_mode']),
                            'selection':'PRESERVE_CURRENT_WHOLE_BYTES','comparison':'UNCHANGED_AUTHORED_CURRENT'}
        protected.append(selected[name])
    before_names={x['path'] for x in inputs['currentGeneratedRows']}
    names=sorted(before_names|set(selected));delta=[]
    for name in names:
        old=table.get(name);new=selected.get(name)
        if old and new and old['original']['sha256']==new['sha256'] and old['original']['bytes']==new['bytes']:
            continue
        delta.append({'relativePath':name,'before':None if old is None else old['retained'],
                      'after':None if new is None else {k:new[k] for k in ('path','bytes','sha256')},
                      'wholeBeforePreserved':old is not None,'sourcePromoted':False})
    return {'beforeGeneratedFiles':len(before_names),'actualGeneratedFiles':len(after),
            'protocolFiles':sum(x.startswith('Modules/ProtobufMessages/Sources/Protocol/') and x.endswith('.swift') for x in after),
            'generated':[after[n] for n in sorted(after)],'selectedSource':[selected[n] for n in sorted(selected)],
            'protected':protected,'wholeFileInverse':delta,
            'historical733UsedAsGate':False,'sourcePromoted':False,'genuineGeneratedOriginalsUnmodified':True}


def main():
    global PREP,CONTROL,OUTPUT,RECOVERY
    parser=argparse.ArgumentParser();parser.add_argument('--plan',required=True);parser.add_argument('--sha256',required=True);args=parser.parse_args()
    raw=read(args.plan);need(sha(raw)==args.sha256,'bound generation plan differs');plan=json.loads(raw)
    need(sys.version_info[:2]==(3,12) and os.uname().sysname=='Darwin' and os.uname().machine=='arm64',
         'original Darwin ARM64 Python3.12 required')
    need(plan['ready'] is True and plan['rootGrant'] and plan['controllerSHA256']==sha(read(__file__)),
         'reviewed original generator grant required')
    need(plan['relocationContract']['sha256']==RELOCATION_CONTRACT_SHA,'frozen hosted input projection contract')
    bridge=module(Path(__file__).parent/'hosted_swift_inputs.py','qualified_hosted_swift_inputs',HOSTED_BRIDGE_SHA)
    host=bridge.admit(plan,Path(__file__),globals())
    PREP=host['root'];CONTROL=host['control'];OUTPUT=host['output'];RECOVERY=host['control']
    need(plan['outputRoot']==str(OUTPUT) and plan['policy']==POLICY,'exact private generation output/policy required')
    need(type(plan['admissionEpoch']) in (int,float) and 0<=time.time()-plan['admissionEpoch']<=120,
         'fresh original generation admission required')
    physical(OUTPUT.parent);need(not OUTPUT.exists() and not OUTPUT.is_symlink(),'fresh private generation namespace required')
    raw_inputs=read(CONTROL/'source-inputs.json',2*1024**2);need(sha(raw_inputs)==INPUTS_SHA,'complete generation input control differs')
    inputs=json.loads(raw_inputs);literal_inputs=inputs
    need(inputs['actualFileSplit'] is not None and inputs['sourcePromotion'] is False and inputs['nativeBuild'] is False,
         'actual universal FileSplit required; no source promotion or native build')
    original_owner=module(PREP/'controls/owned73bb.py','original_final_swift_generation_owner',OWNER_SHA)
    need(original_owner.FLOOR==POLICY['liveFloorBytes'],'original owned live floor differs')
    labels=['original-xcode-version','original-swift-version','original-swift-target','original-make-version',
            'original-protoc-version','original-swift-protobuf-version','original-sourcery-version',
            'original-swiftgen-version','original-heart-raw-swift','original-swift-generation',
            'original-generated-swift-typecheck']
    need(plan['commandLabels']==labels and all(original_owner.re.fullmatch(r'[a-z0-9-]+',x) for x in labels),
         'all original command labels must satisfy unchanged owner grammar')
    free=shutil.disk_usage(OUTPUT.parent).free
    admission=POLICY['liveFloorBytes']+POLICY['concurrentAllowanceBytes']+POLICY['estimatedIncrementBytes']
    need(free>=admission,'original generation estimated increment admission unavailable')
    OUTPUT.mkdir(mode=0o700);budget=Budget();Owner=bind_owner(original_owner,budget);owner=Owner(OUTPUT/'commands',OUTPUT)
    result={'schema':'pinkha-original-swift-generation-current-source-v1','status':'FAIL','policy':POLICY,
            'runtimeGrant':plan['rootGrant'],'outerOriginalLocksRequired':plan['outerOriginalLocksRequired'],
            'phase':'swift-generation','bindingSHA256':plan['nativeBinding']['sha256'],
            'ownerRef':host['binding']['ownerRef'],'sourceManifestSHA256':host['context']['sourceManifestSHA256'],
            'requiredAdmissionBytes':admission,'actualFreeBytesBefore':free,'sourceMap':inputs['sourceMap'],
            'sourceTree':inputs['sourceTree'],'sourceCount':inputs['sourceCount'],
            'currentConsumerSource':inputs['currentConsumerSource'],
            'compilerToolBuilds':0,'resolverInvocations':0,'downloads':0,'nativeCompilation':False,
            'sourcePromoted':False,'historical733UsedAsGate':False,'InvocationNativeLink':False,
            'currentAppAcceptance':False,'sourceGenerationInvoked':False,'originalToolProducts':{
                'swiftProtobuf':inputs['actualSwiftProtobuf'],'fileSplit':inputs['actualFileSplit']}}
    previous_limit=resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE,(min(POLICY['maximumNewFileBytes'],previous_limit[0])
        if previous_limit[0]!=resource.RLIM_INFINITY else POLICY['maximumNewFileBytes'],previous_limit[1]))
    input_facts=[];tool_facts=[];current=[];source_before=None;selected_before=None
    try:
        for name in ('tmp','module-cache','sourcery-cache','candidate-heart','candidate-swift','swiftprotobuf-module'):
            (OUTPUT/name).mkdir(mode=0o700)
        budget.check(True)
        result['hostedOwnerClaim']=bridge.claim(host,budget)
        inputs=bridge.prepare(host,literal_inputs,plan,globals(),budget)
        input_facts.extend(host['literalFacts'])
        result.update(sourceMap=inputs['sourceMap'],currentConsumerSource=inputs['currentConsumerSource'],
            literalOriginalInputs=plan['originalInputs'],hostedInputProjection=host['projectionRef'],
            hostedRelocationProof=host['proofRef'],ownerRef=host['binding']['ownerRef'],
            sourceManifestSHA256=host['context']['sourceManifestSHA256'],
            bindingSHA256=plan['nativeBinding']['sha256'],phase='swift-generation')
        recovery_raw,fact=authenticated_reference(inputs['recoveryReceipt'],budget);input_facts.append(fact)
        recovery=json.loads(recovery_raw)
        need(recovery['status']=='PASS_ORIGINAL_SWIFT_TOOL_RECOVERY_ONLY'
             and recovery['allKnownGroupsClosed'] is True and recovery['originalInputsUnchanged'] is True,
             'genuine original recovered tool/source proof required')
        raw_recovery,fact=authenticated_reference(inputs['recoveryInputs'],budget);input_facts.append(fact)
        recovery_inputs=bridge.project_recovery(json.loads(raw_recovery),inputs,host)
        source_before=source_admission(recovery_inputs)
        result['originalSourceBefore']=write_json(OUTPUT/'original-source-before.json',source_before)
        tool_input_raw,fact=authenticated_reference(inputs['recoveryToolInputs'],budget);input_facts.append(fact)
        tool_inputs=json.loads(tool_input_raw)
        need(tool_inputs['tools']==literal_inputs['originalToolBinaries'],'original recovered tool pins differ')
        pins_raw,fact=authenticated_reference(inputs['originalToolPins'],budget);input_facts.append(fact)
        pins=json.loads(pins_raw)
        need(next(x for x in pins['archives'] if x['name']=='protoc')==inputs['protocBundle']['archivePins'],
             'whole original protoc distribution required')
        go_raw,fact=authenticated_reference(inputs['actualGoGeneration'],budget);input_facts.append(fact)
        go=json.loads(go_raw)
        need(go['status']=='PASS_THREE_ORIGINAL_GENERATORS_CUTOVER_SCHEMA_SOURCE_ONLY'
             and go['allKnownGroupsClosed'] is True and go['originalInputsUnchanged'] is True
             and go['finalInputsUnchanged'] is True and go['requiredCutoverExports']==inputs['originalServiceNames'][6:]
             and go['requiredSixExports']==inputs['originalServiceNames'][:6],
             'actual three-command final schema generation required')
        for key in ('actualGoGenerationPredecessor','sourceMapQualification','acceptedStandaloneCopyCorrection'):
            _,fact=authenticated_reference(inputs[key],budget);input_facts.append(fact)
        selected_before=selected_source_rows(inputs,budget)
        result['selectedHeartInputsBefore']=write_json(OUTPUT/'selected-heart-inputs-before.json',selected_before)
        products,fproducts,product_facts=bridge.admit_original_products(inputs,plan,budget,host,globals())
        result['currentHostedProductRefs']=host['currentHostedProductRefs']
        tool_facts.extend(product_facts)
        current=retain_current_consumer(inputs,budget)
        result['currentConsumerBefore']=write_json(OUTPUT/'current-consumer-before.json',current)
        swift=OUTPUT/'candidate-swift';heart=OUTPUT/'candidate-heart'
        variants={x['path']:x for x in inputs['scriptVariants']};variant_facts=[];staged=[]
        for x in inputs['originalSwiftInputs']:
            reference=x['copy'];mode=x['sourceMode']
            if x['path'] in variants:
                v=variants[x['path']]
                before,fact=authenticated_reference(v['before'],budget);variant_facts.append(fact)
                after,fact=authenticated_reference(v['after'],budget);variant_facts.append(fact)
                if x['path']=='Modules/ProtobufMessages/Scripts/generate_models.sh':
                    need(before==ref_read(inputs['acceptedStandaloneCopyCorrection']),
                         'accepted standalone original correction differs')
                else:need(len(before)==x['bytes'] and sha(before)==x['sha256'],'original configuration beforeimage differs')
                reference=v['after']
            copied,fact=exact_copy(reference,swift/x['path'],budget,mode);input_facts.append(fact)
            staged.append({'relativePath':x['path'],'copy':copied,'metadata':state(copied['path'])})
        need(len(staged)==23 and len(variants)==3,'exact original source and three declared script/config variants')
        result['scriptVariantCustodyBefore']=write_json(OUTPUT/'script-variants-before.json',variant_facts)
        for x in current:
            if x['relativePath'] in {r['path'] for r in inputs['currentProtectedRows']} and not x['relativePath'].startswith('Modules/ProtobufMessages/Sources/Protocol/'):
                copied,fact=exact_copy(x['retained'],swift/x['relativePath'],budget,stat.S_IMODE(x['metadata']['st_mode']))
        result['stagedGeneratorInputsBefore']=write_json(OUTPUT/'staged-generator-inputs-before.json',staged)
        for x in selected_before:
            copied,fact=exact_copy(x['reference'],heart/x['relativePath'],budget,x['sourceMapRow']['mode'])
        for x in inputs['protocBundle']['members']:
            copied,fact=exact_copy(x,OUTPUT/'tools/protoc'/x['relativePath'],budget,x['mode']);tool_facts.append(fact)
        plugin_target=swift/'build/swift-protobuf/.build/release/protoc-gen-swift'
        copy=closed_binary_copy(products['plugin']['path'],plugin_target,budget)
        need(copy['copy']['sha256']==products['plugin']['sha256'],'actual plugin copy differs')
        for x in products['module']:
            copied,fact=exact_copy(x['retained'],OUTPUT/'swiftprotobuf-module'/Path(x['retained']['path']).name,budget,0o644)
            tool_facts.append(fact)
        split_target=swift/'build/anytype-swift-filesplit-v1'
        split=closed_binary_copy(fproducts['consumerPath']['path'],split_target,budget)
        need(split['copy']['sha256']==fproducts['consumerPath']['sha256'],'actual universal FileSplit copy differs')
        for x in inputs['originalToolBinaries']:
            copy=closed_binary_copy(x['binary']['path'],swift/'build'/x['name'],budget)
            need(copy['copy']['sha256']==x['binary']['sha256'],'original recovered generator copy differs')
            _,fact=authenticated_reference(x['binary'],budget);tool_facts.append(fact)
        tools=[row(OUTPUT/'tools/protoc/bin/protoc'),row(plugin_target),row(split_target),
               row(swift/'build/sourcery'),row(swift/'build/swiftgen'),row(swift/'Tools/anytype-swift-codegen')]
        copied_tool_facts=[{'reference':x,'metadata':state(x['path'])} for x in tools]
        copied_tool_facts.extend({'reference':row(x),'metadata':state(x)}
            for x in sorted((OUTPUT/'swiftprotobuf-module').iterdir()))
        result['copiedToolsBefore']=write_json(OUTPUT/'copied-tools-before.json',copied_tool_facts)
        result['originalToolCustodyBefore']=write_json(OUTPUT/'original-tools-before.json',tool_facts)
        result['originalInputCustodyBefore']=write_json(OUTPUT/'original-inputs-before.json',input_facts)
        owner.environment.update({'DEVELOPER_DIR':host['context']['developerDir'],
            'TMPDIR':str(OUTPUT/'tmp'),'CLANG_MODULE_CACHE_PATH':str(OUTPUT/'module-cache'),
            'SWIFT_MODULECACHE_PATH':str(OUTPUT/'module-cache'),'GIT_TERMINAL_PROMPT':'0','PROTOBUF_NO_PROTOC':'true',
            'GOTOOLCHAIN':'local','GOWORK':'off','GOFLAGS':'-mod=readonly','SHELLOPTS':'errexit:pipefail',
            'PATH':str(plugin_target.parent)+os.pathsep+str(OUTPUT/'tools/protoc/bin')+os.pathsep+'/usr/bin:/bin:/usr/sbin:/sbin'})
        xcode,_,_=run_text(owner,budget,'original-xcode-version',['xcodebuild','-version'],OUTPUT,30)
        swift_version,_,_=run_text(owner,budget,'original-swift-version',['xcrun','swift','--version'],OUTPUT,30)
        target,_,_=run_text(owner,budget,'original-swift-target',['xcrun','swiftc','-print-target-info'],OUTPUT,30)
        result['hostedToolchainRelocation']=bridge.qualify_toolchain(
            {'xcode':xcode,'swift':swift_version,'target':json.loads(target)},inputs['expectedToolchain'],host)
        result['toolchain']={'xcode':xcode,'swift':swift_version,'target':json.loads(target)}
        make_version,_,_=run_text(owner,budget,'original-make-version',['make','--version'],OUTPUT,30)
        pv,_,_=run_text(owner,budget,'original-protoc-version',[str(OUTPUT/'tools/protoc/bin/protoc'),'--version'],OUTPUT,30)
        need(pv.strip()==inputs['protocExpectedVersion'],'original protoc actual version differs')
        sv,_,_=run_text(owner,budget,'original-swift-protobuf-version',[str(plugin_target),'--version'],OUTPUT,30)
        need(sv==inputs['actualSwiftProtobuf']['expectedVersion'],'original plugin actual version differs')
        tool_versions={}
        for name in ('sourcery','swiftgen'):
            text,log,_=run_text(owner,budget,'original-'+name+'-version',[str(swift/'build'/name),'--version'],OUTPUT,30)
            tool_versions[name]={'actual':text,'log':log}
        result['actualToolVersions']={'protoc':pv,'swiftProtobuf':sv,'make':make_version,**tool_versions}
        rawdir=heart/'dist/ios/protobuf';rawdir.mkdir(mode=0o700,parents=True)
        raw_command=inputs['generationCommands'][0]
        need(raw_command['label']=='original-heart-raw-swift' and raw_command['cwd']==str(heart)
             and raw_command['timeoutSeconds']==600 and raw_command['argv'][0]==str(OUTPUT/'tools/protoc/bin/protoc'),
             'original raw Swift command binding differs')
        result['sourceGenerationInvoked']=True
        run(owner,budget,raw_command['label'],raw_command['argv'],heart,raw_command['timeoutSeconds'])
        raw_rows=bounded_output_files(rawdir,budget,32)
        need(len(raw_rows)==len(inputs['rawProtos'])==9
             and {x['relativePath'] for x in raw_rows}=={Path(x['path']).stem+'.pb.swift' for x in inputs['rawProtos']},
             'complete fresh raw protobuf output membership required')
        middleware=swift/'Dependencies/Middleware'
        for x in raw_rows:exact_copy(x,middleware/'protobuf'/x['relativePath'],budget,0o644)
        for x in inputs['flatProtos']:
            exact_copy({'path':str(heart/x['path']),'bytes':x['bytes'],'sha256':x['sha256']},
                       middleware/'protobuf/protos'/Path(x['path']).name,budget,0o644)
        for x in inputs['bundleJSON']:
            exact_copy({'path':str(heart/x['path']),'bytes':x['bytes'],'sha256':x['sha256']},
                       middleware/'json'/Path(x['path']).name,budget,0o644)
        for scope in inputs['outputsScopes']:
            p=swift/scope
            (p if scope in ('Modules/ProtobufMessages/Sources/Protocol',
                            'Modules/ProtobufMessages/Sources/Generated/CommandsInvocation') else p.parent).mkdir(mode=0o700,parents=True,exist_ok=True)
        gen=inputs['generationCommands'][1]
        need(gen['label']=='original-swift-generation' and gen['cwd']==str(swift)
             and gen['argv']==['make','SHELL=/bin/bash','.SHELLFLAGS=-e -o pipefail -c','generate-middle']
             and gen['timeoutSeconds']==900,'original Makefile generator command required')
        run(owner,budget,gen['label'],gen['argv'],swift,gen['timeoutSeconds'])
        authorized=middleware/'genmodels/pinkha_authorized_operation_read.pb.swift'
        need(read(authorized)==read(swift/'Modules/ProtobufMessages/Sources/Protocol/Commands/PinkhaTorahAuthorizedOperationRead.pb.swift'),
             'whole authentic standalone authorized-read message copy differs')
        cutover=next(x for x in inputs['currentProtectedRows'] if x['path'].endswith('/pinkha_torah_cutover.pb.swift'))
        need(sha(read(rawdir/'pinkha_torah_cutover.pb.swift'))==cutover['sha256']
             and read(rawdir/'pinkha_torah_cutover.pb.swift')==read(swift/cutover['path']),
             'genuine raw original cutover message and retained current body must be whole-identical')
        current_table={x['relativePath']:x for x in current}
        service_path='Modules/ProtobufMessages/Sources/Generated/service+invocation.swift'
        old_service=ref_read(current_table[service_path]['retained'],2*1024**2).decode()
        new_service=read(swift/service_path,2*1024**2).decode()
        pattern=r'\bpublic\s+static\s+func\s+([A-Za-z_][A-Za-z0-9_]*)\s*\('
        old_methods=original_owner.re.findall(pattern,old_service);new_methods=original_owner.re.findall(pattern,new_service)
        need(old_methods and len(old_methods)==len(set(old_methods)) and len(new_methods)==len(set(new_methods))
             and set(old_methods)<=set(new_methods),'original current service method lost or duplicate')
        for name in inputs['originalServiceNames']:
            need(new_service.count('Lib.Service'+name+'(')==1
                 and original_owner.re.search(r'messageName:\s*"'+original_owner.re.escape(name)+r'"',new_service),
                 'authentic generated original service call absent: '+name)
        result['serviceMethodPreservation']={'currentMethods':old_methods,'generatedMethods':new_methods,
                'allCurrentPreserved':True,'requiredElevenOriginalCalls':inputs['originalServiceNames'],
                'nativeExportsOrInvocationLinkProven':False}
        generated=preserve_generated_delta(inputs,budget,swift,current)
        result['generatedSourceMap']=write_json(OUTPUT/'generated-source-map.json',generated)
        middleware_rows=bounded_output_files(middleware,budget)
        result['rawSwiftOutputs']=write_json(OUTPUT/'raw-swift-outputs.json',raw_rows)
        result['middlewareOutputs']=write_json(OUTPUT/'middleware-outputs.json',middleware_rows)
        protocol=[x for x in generated['selectedSource']
                  if x['relativePath'].startswith('Modules/ProtobufMessages/Sources/Protocol/') and x['relativePath'].endswith('.swift')]
        need(protocol and len(protocol)==generated['protocolFiles'],'complete preserving Protocol response file required')
        rsp=OUTPUT/'candidate-swift-generated-inputs.rsp'
        response='\n'.join('"'+x['path'].replace('\\','\\\\').replace('"','\\"')+'"' for x in protocol)+'\n'
        result['protocolResponseFile']=put(rsp,response.encode())
        expected_typecheck=['xcrun','swiftc','-typecheck','-module-name','OtzariaGeneratedProtocolMessages',
                            '-I',str(OUTPUT/'swiftprotobuf-module'),'@'+str(rsp)]
        tc=inputs['generatedMessageTypecheck']
        need(tc['argv']==expected_typecheck and tc['cwd']==str(swift) and tc['timeoutSeconds']==900,
             'original complete generated message typecheck command required')
        run(owner,budget,'original-generated-swift-typecheck',tc['argv'],swift,tc['timeoutSeconds'])
        result['actualGeneratedProtocolFiles']=len(protocol);result['generatedMessageTypecheckPassed']=True
        result['originalToolCustodyAfter']=write_json(OUTPUT/'original-tools-after.json',verify_reference_facts(tool_facts,budget))
        result['originalInputCustodyAfter']=write_json(OUTPUT/'original-inputs-after.json',verify_reference_facts(input_facts,budget))
        result['copiedToolsAfter']=write_json(OUTPUT/'copied-tools-after.json',verify_reference_facts(copied_tool_facts,budget))
        need(ref_read(result['originalToolCustodyBefore'],8*1024**2)==ref_read(result['originalToolCustodyAfter'],8*1024**2)
             and ref_read(result['originalInputCustodyBefore'],8*1024**2)==ref_read(result['originalInputCustodyAfter'],8*1024**2)
             and ref_read(result['copiedToolsBefore'],8*1024**2)==ref_read(result['copiedToolsAfter'],8*1024**2),
             'whole original inputs, accepted binaries or copied tools changed')
        staged_after=[]
        for x in staged:
            need(row(x['copy']['path'])==x['copy'] and state(x['copy']['path'])==x['metadata'],
                 'original generator script/config copy changed')
            staged_after.append(x)
        result['stagedGeneratorInputsAfter']=write_json(OUTPUT/'staged-generator-inputs-after.json',staged_after)
        result['scriptVariantCustodyAfter']=write_json(OUTPUT/'script-variants-after.json',verify_reference_facts(variant_facts,budget))
        source_after=source_admission(recovery_inputs);need(source_after==source_before,'original recovered generator sources changed')
        result['originalSourceAfter']=write_json(OUTPUT/'original-source-after.json',source_after)
        selected_after=selected_source_rows(inputs,budget);need(selected_after==selected_before,'reviewed Heart sources changed')
        result['selectedHeartInputsAfter']=write_json(OUTPUT/'selected-heart-inputs-after.json',selected_after)
        current_after=verify_reference_facts(current,budget)
        result['currentConsumerAfter']=write_json(OUTPUT/'current-consumer-after.json',current_after)
        need(read(CONTROL/'source-inputs.json',2*1024**2)==raw_inputs and sha(read(__file__))==plan['controllerSHA256'],
             'reviewed source controls changed')
        budget.check(True)
        result.update(status='PASS_ORIGINAL_SWIFT_GENERATION_AND_COMPLETE_PROTOCOL_TYPECHECK',
                      originalInputsUnchanged=True,originalToolsUnchanged=True,allNineteenCurrentFilesPreserved=True,
                      sourcePromoted=False,nativeCompilation=False,InvocationNativeLink=False)
    except BaseException as error:
        result.update(status='FAIL',errorType=type(error).__name__,error=str(error))
    finally:
        result.update(finishedAt=time.time(),durationSeconds=time.monotonic()-budget.started,
                      ownedGroups=owner.groups,absentGroups=sorted(owner.absent_groups),
                      allKnownGroupsClosed=not(set(owner.groups)-owner.absent_groups),
                      minimumFreeBytes=budget.minimum_free,peakOwnedAllocatedBytes=budget.peak,
                      latestFootprint=budget.latest,latestAliasObservation=budget.latest_alias)
        if not result['allKnownGroupsClosed']:result['status']='FAIL'
        write_json(OUTPUT/'receipt.json',result)
        resource.setrlimit(resource.RLIMIT_FSIZE,previous_limit)
    print(json.dumps({'receipt':row(OUTPUT/'receipt.json'),'status':result['status'],
                     'allKnownGroupsClosed':result['allKnownGroupsClosed']},sort_keys=True),flush=True)
    return 0 if result['status']=='PASS_ORIGINAL_SWIFT_GENERATION_AND_COMPLETE_PROTOCOL_TYPECHECK' else 1

if __name__=='__main__':sys.exit(main())
