#!/usr/bin/env python3
"""Portable read-only original-result consumer for the exact GNU8 continuation.

No import-time I/O, producer dispatch, process probe, source/cache payload replay
or output write. Only a genuinely successful original GNU8 job qualifies the
provisional six-control observation. Public data is returned as owned copies.
The caller supplies a finite resource/deadline checkpoint and owns all later
build, os/user delta, journal, native and behavioral acceptance.
"""
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import signal
import stat
import struct
import types
import zlib

GNU_PREP=Path("/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8")
GNU_OUTPUT=Path("/var/lib/pinkha-c-journal68-gnu-seam-20261129-attempt8")
PINS={"GNU_PARENT":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_seam.py","bytes":70815,"sha256":"af518cbba525646dd42995624aa5e7854002ce62ebad6b4bfb30f13b97a41482","gitBlob":"60fb8364cd344a81c3c0236f8abaa759190e7a11"},"GNU_SUPERVISOR":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_boundary_probe.py","bytes":91083,"sha256":"3a953e3794b149ad56b39cc25b96757090f7d582aa5ee55e4572965e7438e30f","gitBlob":"4fb576b932c0153a056e9f9968739a598287f7a8"},"GNU_CORE":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_inputs.py","bytes":148730,"sha256":"0ee4b11ff0973504ddb6fd320eeb40cec1532d6d5105f78a2693ae82f1db0a45","gitBlob":"2e6fd638bada995921c0080c341b0800863cfb99"},"GNU_PACKET":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu-packet.json","bytes":152926,"sha256":"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1","gitBlob":"3ae427536cdb2de7d72bde27047cfb2973c958e3"},"GNU_RETAINED":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu-retained-attempt3.json","bytes":205280,"sha256":"baf551078c91df350acc807e89dbc641334725c8976fee33b81106213731c263","gitBlob":"56eca29b0cacbbfb490ca477eaa597439211d696"},"GNU_TRANSITION":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu-current-transition.json","bytes":152191,"sha256":"059d91ff44566a29512915bb4305905475a544d4bbda8a033424b8626bad062e","gitBlob":"4d10ca447cd11da9a78801a406de9db1c8621ac8"}}
PRIOR_TRANSITION_PIN={"gitBlob":"c34d8aab3ec458de3afcfb86c93d55fba1221d57","bytes":125470,"sha256":"51c9b7f46f2cfc55f76fcec398de314108c91ca2a377788317f414f5b1e6b328"}
PRIOR_REFRESH_PIN={"gitBlob":"ff0d597ce5009d4f0b20c46ba5b856295301dbcd","bytes":187990,"sha256":"b2ae60578f635ed087333ea5c3ee68daf511d8796054e4c36b9b9c758b47a263"}
SOURCE_ROLE_KEYS={"core":"GNU_CORE","currentTransition":"GNU_TRANSITION","packet":"GNU_PACKET","parent":"GNU_PARENT","retained":"GNU_RETAINED","supervisor":"GNU_SUPERVISOR"}
F9_PIN={"bytes":9527,"sha256":"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56","gitBlob":"e2155f395e5839ba0f8ed41e1057b9a228415f2c"}
RULE_SHA256="252544bde5cb70f0d11ae322100896c84a112bced086c627c4851cabe65b048c"
CONTINUITY="\nSentinelX continuity: this conversation has accumulated resumable work. Consider calling sentinel_context_save(data=<compact operational state>) to create a portable SXC."
READ_LIMIT=67108864
GNU_LOADER="import hashlib,os,stat,sys,time,signal\np=sys.argv[1]\nassert len(sys.argv)==5 and p==\"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_boundary_probe.py\"\nassert sys.flags.isolated==1 and sys.flags.optimize==0 and sys.dont_write_bytecode\ndef require(value,message):\n    if not value:\n        raise RuntimeError('GNU supervisor loader: '+message)\n\nLOADER_SIGNALS = (signal.SIGALRM,signal.SIGTERM,signal.SIGINT)\nLOADER_CUSTODY = {'failed':False,'records':[[None,False,None],[None,False,None]]}\n\ndef loader_acquire(name,flags,parent=None):\n    require(not LOADER_CUSTODY['failed'],'no acquisition after loader custody failure')\n    records = LOADER_CUSTODY['records']\n    record = records[0] if records[0][0] is None else records[1]\n    require(record[0] is None,'bounded two-descriptor supervisor loader')\n    record[1] = False\n    record[2] = None\n    try:\n        previous = signal.pthread_sigmask(signal.SIG_BLOCK,LOADER_SIGNALS)\n        try:\n            record[0] = os.open(name,flags,dir_fd=parent)\n            return record[0]\n        finally:\n            signal.pthread_sigmask(signal.SIG_SETMASK,previous)\n    except BaseException:\n        LOADER_CUSTODY['failed'] = True\n        raise\n\ndef loader_cleanup(keep=None):\n    first_error = None\n    for record in reversed(LOADER_CUSTODY['records']):\n        fd = record[0]\n        if fd is None or (keep is not None and fd == keep):\n            continue\n        if record[1]:\n            if first_error is None:\n                first_error = record[2] or RuntimeError('uncertain loader descriptor is not retried')\n            continue\n        try:\n            previous = signal.pthread_sigmask(signal.SIG_BLOCK,LOADER_SIGNALS)\n            try:\n                record[1] = True\n                os.close(fd)\n                record[0] = None\n            finally:\n                signal.pthread_sigmask(signal.SIG_SETMASK,previous)\n        except BaseException as error:\n            LOADER_CUSTODY['failed'] = True\n            if record[2] is None:\n                record[2] = error\n            if first_error is None:\n                first_error = error\n    if first_error is not None:\n        LOADER_CUSTODY['failed'] = True\n        failure = RuntimeError('GNU supervisor loader: descriptor cleanup failed; '\n                               'descriptor/uncertain/error records ' +\n                               repr(LOADER_CUSTODY['records']))\n        failure.gnu_loader_custody = LOADER_CUSTODY\n        raise failure from first_error\n\ntry:\n d=loader_acquire(\"/\",os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)\n for x in p.split(\"/\")[1:-1]:\n  n=loader_acquire(x,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,parent=d)\n  loader_cleanup(keep=n);d=n\n f=loader_acquire(p.rsplit(\"/\",1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,parent=d)\n try:\n  s=os.fstat(f)\n  ident=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_uid,v.st_gid,v.st_nlink,v.st_size,v.st_blocks,v.st_atime_ns,v.st_mtime_ns,v.st_ctime_ns)\n  assert stat.S_ISREG(s.st_mode) and s.st_uid==s.st_gid==0 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600 and s.st_size==91083\n  raw=bytearray()\n  while len(raw)<=91083:\n   part=os.read(f,min(65536,91084-len(raw)))\n   if not part:break\n   raw.extend(part)\n  assert len(raw)==91083 and hashlib.sha256(raw).hexdigest()==\"3a953e3794b149ad56b39cc25b96757090f7d582aa5ee55e4572965e7438e30f\"\n  assert ident(os.fstat(f))==ident(s)==ident(os.stat(p.rsplit(\"/\",1)[1],dir_fd=d,follow_symlinks=False))\n finally:loader_cleanup(keep=d)\nfinally:loader_cleanup()\nassert not LOADER_CUSTODY['failed'] and all(r[0] is None for r in LOADER_CUSTODY['records'])\nsys.argv=sys.argv[1:]\nexec(compile(bytes(raw),p,\"exec\"),{\"__name__\":\"__main__\",\"__file__\":p})\n"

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

def normal_f9(row,started,argv):
    require(type(row) is dict and row['argv']==argv and row['cwd']=='/var/lib' and
            type(row['pid']) is int and row['pid']>0 and row['exitCode']==0 and
            row['processGroupAbsent'] is True and row['forcedCleanup'] is False and
            not row['signals'] and not row['cleanupErrors'] and row['stopReason'] is None and
            'originalError' not in row and 'retentionError' not in row and
            started['pid']==row['pid'] and started['argv']==argv and started['cwd']=='/var/lib',
            'original unchanged f9 argv/leader/normal closure')

class Reader:
    """Own every handle returned by opened until release or bounded close.

    Returned integers are borrowed from this serial Reader.  They never transfer
    close ownership to a caller.  Normal observations use a scope; cleanup does
    not re-enter a failed resource checkpoint or retry an uncertain numeric FD.
    """
    def __init__(self,checkpoint):
        require(callable(checkpoint),'explicit caller checkpoint')
        self.checkpoint=checkpoint
        self.pins={}
        self.read_bytes=0
        self._owned={}
        self._pending=None
        self._close_errors=[]
        self._failed=False
        self._closed=False
        self._signals={signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
        self._core_owners=[None]*7

    def tick(self):
        try:
            require(not self._closed and not self._failed,
                    'live unfailed GNU reader')
            require(self.checkpoint() is None,'checkpoint returns None or raises')
            require(not self._closed and not self._failed,
                    'checkpoint preserves live GNU reader')
        except BaseException:
            self._failed=True
            raise

    def _error(self,label,error):
        self._failed=True
        if len(self._close_errors)<32:
            try:
                message=type(error).__name__+': '+str(error)[:256]
            except BaseException:
                message='unprintable cleanup exception'
            self._close_errors.append(label+': '+message)

    def _restore_mask(self,previous):
        try:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)
        except BaseException as error:
            self._error('signal-mask restoration',error)
            raise

    def _acquire(self,path,flags,dir_fd=None):
        self.tick()
        require(self._pending is None and len(self._owned)<8,
                'at most eight owned GNU reader descriptors')
        entry={'fd':None,'path':str(path),'uncertainClose':False}
        previous=signal.pthread_sigmask(signal.SIG_BLOCK,self._signals)
        try:
            self._pending=entry
            try:
                fd=os.open(path,flags|os.O_CLOEXEC,dir_fd=dir_fd)
            except BaseException:
                self._pending=None
                self._failed=True
                raise
            entry['fd']=fd
            try:
                self._owned[fd]=entry
            except BaseException:
                self._failed=True
                entry['uncertainClose']=True
                try:
                    os.close(fd)
                except BaseException as error:
                    self._error('registration cleanup',error)
                else:
                    self._pending=None
                raise
            self._pending=None
            return fd
        finally:
            self._restore_mask(previous)

    def register_core(self,instance,base):
        """Retain each metadata-only core owner before its first possible open."""
        self.tick()
        require(not any(row is not None and row[0] is instance for row in self._core_owners),
                'one registration per received-input owner')
        slot=next((i for i,row in enumerate(self._core_owners) if row is None),None)
        require(slot is not None,'at most seven live retained GNU metadata owners')
        self._core_owners[slot]=[instance,base]

    def release_core(self,instance):
        """Retire only a successful temporary checker after both owners closed."""
        self.tick()
        previous=signal.pthread_sigmask(signal.SIG_BLOCK,self._signals)
        try:
            matches=[i for i,row in enumerate(self._core_owners)
                     if row is not None and row[0] is instance]
            require(len(matches)==1 and matches[0]>0 and self._core_owners[0] is not None,
                    'retain the original restored owner; retire only its exact temporary checker')
            core=self._core_custody()
            require(not self._owned and self._pending is None and
                    not core['failed'] and core['allClosed'],
                    'positive whole Reader/core closure before temporary owner retirement')
            self._core_owners[matches[0]]=None
        except BaseException:
            self._failed=True
            raise
        finally:
            self._restore_mask(previous)

    def acquire_core_result(self,instance,requested,flags,directory=False,recorded=False):
        """Atomically own a return from either of two exact core path helpers."""
        self.tick()
        matches=[row for row in self._core_owners if row is not None and row[0] is instance]
        require(len(matches)==1 and type(directory) is bool and type(recorded) is bool and
                flags==os.O_PATH and type(requested) is str,
                'registered core, metadata-only O_PATH request and closed helper selector')
        require(self._pending is None and len(self._owned)<8,
                'at most eight Reader-owned controls or returned metadata descriptors')
        base=matches[0][1]
        entry={'fd':None,'path':requested,'uncertainClose':False}
        previous=signal.pthread_sigmask(signal.SIG_BLOCK,self._signals)
        try:
            self._pending=entry
            try:
                if recorded:
                    answer=base._recorded_directory(instance,requested)
                    fd=answer
                else:
                    answer=base.resolve_open(instance,requested,flags,directory=directory)
                    fd=answer[0]
            except BaseException:
                # The exact core retains any unreturned/uncertain internal record.
                self._pending=None
                self._failed=True
                raise
            entry['fd']=fd
            try:
                self._owned[fd]=entry
            except BaseException:
                self._failed=True
                entry['uncertainClose']=True
                try:
                    os.close(fd)
                except BaseException as error:
                    self._error('core-return registration cleanup',error)
                else:
                    self._pending=None
                raise
            self._pending=None
            return answer
        finally:
            self._restore_mask(previous)

    def _core_custody(self):
        held=[]
        failed=False
        count=0
        for index,row in enumerate(self._core_owners):
            if row is None:
                continue
            count+=1
            instance,_base=row
            failed=failed or bool(getattr(instance,'_resolver_failed',False))
            handles=getattr(instance,'_resolver_handles',())
            require(type(handles) in (list,tuple) and len(handles)<=33,
                    'same fixed core root/component custody bound')
            for record in handles:
                require(type(record) is list and len(record)==3,
                        'exact core descriptor/uncertain/transferred record')
                fd,uncertain,transferred=record
                require((fd is None or type(fd) is int) and
                        type(uncertain) is bool and type(transferred) is bool,
                        'typed exact source-owned resolver record')
                if fd is not None and not transferred:
                    held.append({'owner':index,'fd':fd,'uncertainClose':uncertain})
        return {'registeredOwners':count,'maximumOwners':7,
                'maximumResolverRecordsPerOwner':33,
                'untransferredDescriptors':held,'failed':failed,
                'allClosed':not held}

    def _cleanup_cores(self):
        """Close only certain, untransferred core handles in bounded housekeeping."""
        for row in self._core_owners:
            if row is None:
                continue
            instance,base=row
            try:
                handles=getattr(instance,'_resolver_handles',())
                require(type(handles) in (list,tuple) and len(handles)<=33,
                        'bounded retained core cleanup records')
                certain=[record for record in handles
                         if record[0] is not None and not record[1] and not record[2]]
                if certain:
                    base._resolver_cleanup(instance,certain)
            except BaseException as error:
                self._error('retained core descriptor cleanup',error)

    def release(self,fd):
        """Close only a currently registered, never previously uncertain handle."""
        previous=signal.pthread_sigmask(signal.SIG_BLOCK,self._signals)
        try:
            require(type(fd) is int and fd in self._owned,
                    'release only this reader registered descriptor')
            entry=self._owned[fd]
            require(not entry['uncertainClose'],
                    'never retry an uncertain numeric GNU reader descriptor')
            entry['uncertainClose']=True
            try:
                os.close(fd)
            except BaseException as error:
                self._error('owned descriptor',error)
                raise
            else:
                del self._owned[fd]
        except BaseException:
            self._failed=True
            raise
        finally:
            self._restore_mask(previous)

    def _mark(self):
        return tuple(self._owned.values())

    def _cleanup_since(self,mark,leave=None):
        # Finite housekeeping only: no opens, reads, observations or callbacks.
        # Existing records are compared by object identity, not a reused FD value.
        previous=None
        masked=False
        try:
            previous=signal.pthread_sigmask(signal.SIG_BLOCK,self._signals)
            masked=True
            for fd,entry in tuple(self._owned.items()):
                if entry is leave or any(entry is old for old in mark):
                    continue
                if entry['uncertainClose']:
                    continue
                try:
                    self.release(fd)
                except BaseException as error:
                    if fd not in self._owned or not entry['uncertainClose']:
                        self._error('descriptor cleanup bookkeeping',error)
        except BaseException as error:
            self._error('bounded cleanup',error)
        finally:
            if masked:
                try:
                    self._restore_mask(previous)
                except BaseException:
                    pass

    def _finish_scope(self,mark,succeeded,leave=None):
        self._cleanup_since(mark,leave if succeeded else None)
        if succeeded and self._failed:
            # A return value must not escape after cleanup/mask restoration failed.
            self._cleanup_since(mark)
            raise RuntimeError('journal prerequisites: GNU reader scope cleanup failed')

    def custody(self):
        held=list(self._owned.values())
        if self._pending is not None and not any(self._pending is row for row in held):
            held.append(self._pending)
        core=self._core_custody()
        return {'schema':'pinkha-gnu8-reader-descriptor-custody-v2',
            'ownedDescriptors':len(held),
            'pendingRegistration':self._pending is not None,
            'uncertainDescriptors':[{'fd':row['fd'],'path':row['path']}
                for row in held if row['uncertainClose']],
            'closeErrors':list(self._close_errors),
            'failed':self._failed or core['failed'],'closed':self._closed,
            'allClosed':not held and not self._close_errors and core['allClosed'],
            'maximumOwnedDescriptors':8,'coreResolverCustody':core,
            'scope':'Reader controls and returned metadata leaves plus retained internal core resolver records'}

    def close(self):
        """Stop work and make one bounded cleanup pass; retain every uncertainty."""
        self._closed=True
        self._cleanup_since(())
        self._cleanup_cores()
        return self.custody()

    def opened(self,path,flags):
        mark=self._mark()
        succeeded=False
        leave=None
        try:
            self.tick()
            path=Path(path)
            require(path.is_absolute() and len(path.parts)<=64 and
                    '..' not in path.parts and '.' not in path.parts and
                    '\\' not in str(path),'bounded physical absolute path')
            fd=self._acquire('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
            if str(path)=='/':
                leave=self._owned[fd]
                succeeded=True
                return fd
            for name in path.parts[1:-1]:
                self.tick()
                nxt=self._acquire(name,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,
                                  dir_fd=fd)
                self.release(fd)
                fd=nxt
            result=self._acquire(path.name,flags|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
            leave=self._owned[result]
            self.release(fd)
            succeeded=True
            return result
        except BaseException:
            self._failed=True
            raise
        finally:
            self._finish_scope(mark,succeeded,leave)

    def meta(self,path,directory=False):
        mark=self._mark()
        succeeded=False
        try:
            fd=self.opened(path,os.O_PATH|(os.O_DIRECTORY if directory else 0))
            result=full11(os.fstat(fd))
            metadata_shape(result)
            succeeded=True
            return result
        except BaseException:
            self._failed=True
            raise
        finally:
            self._finish_scope(mark,succeeded)

    def read(self,pin,private=True,register=True,expected=None):
        pin=pin3(pin)
        self.tick()
        require(len(self.pins)<256 or pin['path'] in self.pins,'bounded immutable controls')
        before=self.meta(pin['path'])
        mark=self._mark()
        succeeded=False
        try:
            fd=self.opened(pin['path'],os.O_RDONLY|os.O_NOATIME|os.O_NONBLOCK)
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
            succeeded=True
        except BaseException:
            self._failed=True
            raise
        finally:
            self._finish_scope(mark,succeeded)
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
        # Every whole-control audit consumes the same cumulative 64 MiB budget.
        # Source/cache payloads are never fed to this routine.
        self.tick()
        require(self.custody()['allClosed'],'no outstanding reader handle before audit')
        for pin in list(self.pins.values()):
            self.read(only_pin(pin),private=False,expected=pin['metadata11'])
        require(self.custody()['allClosed'],'positive reader closure after audit')
        return {'files':len(self.pins),'allWholeHashesAndFull11Equal':True}

def owned_input_type(reader,core):
    """Use exact core metadata predicates with explicit returned-FD ownership.

    No core globals, resolver source, role policy or payload method is changed.
    Only these two audit bodies route their final leaf closes to this Reader.
    """
    require(core.LIMITS['components']==32,'unchanged current core component cap')
    base=core.Inputs
    class OwnedInputs(base):
        def __init__(self,selected_sources,checkpoint):
            base.__init__(self,selected_sources,checkpoint)
            reader.register_core(self,base)

        def resolve_open(self,requested,leaf_flags,directory=False):
            return reader.acquire_core_result(self,requested,leaf_flags,directory=directory)

        def _recorded_directory(self,path):
            return reader.acquire_core_result(self,path,os.O_PATH,recorded=True)

        def audit_preload_control(self):
            """One new current absence control; no historical configuration-inventory claim."""
            self.tick()
            require(self.current_transition is not None and "/etc" in self.namespaces,
                    "preload control requires the exact qualified current transition")
            fd = self._recorded_directory("/etc")
            try:
                require(full11(os.fstat(fd)) == self.namespaces["/etc"],
                        "current preload parent full11 before the absent name")
                try:
                    os.stat("ld.so.preload", dir_fd=fd, follow_symlinks=False)
                except FileNotFoundError:
                    pass
                else:
                    raise RuntimeError("GNU finite inputs: current /etc/ld.so.preload must remain absent")
                require(full11(os.fstat(fd)) == self.namespaces["/etc"],
                        "current preload parent full11 after the absent name")
                check = self._recorded_directory("/etc")
                try:
                    require(full11(os.fstat(check)) == self.namespaces["/etc"],
                            "current preload parent final named full11")
                finally:
                    reader.release(check)
                self.tick()
                self.preload_checks += 1
            finally:
                reader.release(fd)
            return {"path":"/etc/ld.so.preload", "state":"ABSENT",
                    "parentFull11":list(self.namespaces["/etc"]),
                    "completedCurrentChecks":self.preload_checks,
                    "payloadBytesRead":0, "symlinkFollowed":False,
                    "historicalAbsenceClaim":False, "configurationInventoryComplete":False}

        def audit(self):
            self.tick()
            before_files, before_namespaces, before_links = len(self.files), len(self.namespaces), len(self.symlinks)
            before_unadmitted = len(self.unadmitted_leaves)
            for path, record in list(self.files.items()):
                fd, physical = self.resolve_open(path, os.O_PATH)
                try:
                    require(physical == path and full11(os.fstat(fd)) == record["metadata11"],
                            "every admitted file final exact full11")
                finally:
                    reader.release(fd)
            for path, wanted in list(self.unadmitted_leaves.items()):
                require(path not in self.files and path not in self.namespaces,
                        "unadmitted leaf has no file/namespace admission")
                fd, physical = self.resolve_open(path, os.O_PATH)
                try:
                    require(physical == path and full11(os.fstat(fd)) == wanted,
                            "every observed unadmitted leaf final exact full11")
                finally:
                    reader.release(fd)
            for requested, expected in list(self.aliases.items()):
                directory = expected in self.namespaces and expected not in self.files
                if directory:
                    wanted = self.namespaces[expected]
                elif expected in self.files:
                    wanted = self.files[expected]["metadata11"]
                else:
                    require(expected in self.unadmitted_leaves,
                            "every observed alias has an explicit physical metadata owner")
                    wanted = self.unadmitted_leaves[expected]
                fd, physical = self.resolve_open(requested, os.O_PATH, directory=directory)
                try:
                    require(physical == expected and full11(os.fstat(fd)) == wanted,
                            "all logical alias/current physical bindings unchanged")
                finally:
                    reader.release(fd)
            # Also audit namespaces and links from an explicitly attempted optional
            # path that was absent; do not pretend only successful files cover them.
            for path in list(self.namespaces):
                fd = self._recorded_directory(path)
                try:
                    require(full11(os.fstat(fd)) == self.namespaces[path], "every recorded namespace final full11")
                finally:
                    reader.release(fd)
            for path, record in list(self.symlinks.items()):
                parent = posixpath.dirname(path)
                name = posixpath.basename(path)
                fd = self._recorded_directory(parent)
                try:
                    before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    require(stat.S_ISLNK(before.st_mode) and full11(before) == record["metadata11"],
                            "every explicit link final exact identity")
                    target = os.readlink(name, dir_fd=fd)
                    require(base64.b64encode(os.fsencode(target)).decode("ascii") == record["targetBase64"]
                            and full11(os.stat(name, dir_fd=fd, follow_symlinks=False)) == record["metadata11"],
                            "every explicit link final raw target/full11")
                finally:
                    reader.release(fd)
            require((len(self.files), len(self.namespaces), len(self.symlinks), len(self.unadmitted_leaves)) ==
                    (before_files, before_namespaces, before_links, before_unadmitted),
                    "final audit discovers no new file, namespace, link or unadmitted leaf")
            if self.current_transition is not None:
                self.audit_preload_control()
            return {"files": before_files, "namespaces": before_namespaces, "symlinks": before_links,
                    "unadmittedLeaves": before_unadmitted,
                    "allCurrentNamesAndFull11Equal": True, "payloadBytesReplayed": 0}

    return OwnedInputs

def audit_gnu(reader,ledger,core,packet,retained,input_ledger):
    tick=reader.tick
    opened=reader.opened
    public_meta=reader.meta
    input_checkpoint=reader.tick
    _retained=retained
    _input_ledger=input_ledger
    require(type(ledger) is dict and ledger['schema'] == 'pinkha-journal68-gnu-finite-public-inputs-v6'
            and ledger['unadmittedLeaves'] == [] and
            ledger['limits'] == core.LIMITS and
            ledger['futureBuildInputQualification'] is False and
            ledger['retainedPayloadAndELFRangeBytesRead'] == core.RETAINED_INPUT_BYTES and
            ledger['retainedPrefixQualification'] == _retained['summary'] and
            ledger['currentTransitionQualification'] == _retained['currentTransition'] and
            ledger['currentRefreshQualification'] == _retained['currentRefresh'] and
            ledger['additionalRefreshQualification'] == _retained['additionalRefresh'] and
            ledger['retainedAdditionalRefreshPayloadBytes'] == core.ADDITIONAL_REFRESH_INPUT_BYTES and
            ledger['retainedRefreshPayloadBytes'] == core.CURRENT_REFRESH_INPUT_BYTES and
            ledger['retainedTransitionPayloadBytes'] == core.CURRENT_TRANSITION_INPUT_BYTES and
            0 <= ledger['freshPayloadAndELFRangeBytesRead'] and
            ledger['actualPayloadAndELFRangeBytesRead'] == core.RETAINED_INPUT_BYTES+
                core.CURRENT_TRANSITION_INPUT_BYTES+core.CURRENT_REFRESH_INPUT_BYTES+
                core.ADDITIONAL_REFRESH_INPUT_BYTES+ledger['freshPayloadAndELFRangeBytesRead'] <= 234881024,
            'reviewed ledger with original, current-transition and genuinely new bytes separately charged')
    preload = ledger['currentPreloadControl']
    current_ns = {row['path']:row['metadata11'] for row in _retained['currentLedger']['namespaces']}
    require(type(preload['completedCurrentChecks']) is int and preload['completedCurrentChecks'] >= 68
            and preload == {'path':'/etc/ld.so.preload','state':'ABSENT_AT_COMPLETED_CHECKS',
                'parentFull11':current_ns['/etc'],'completedCurrentChecks':preload['completedCurrentChecks'],
                'payloadBytesRead':0,'symlinkFollowed':False,'historicalAbsenceClaim':False,
                'configurationInventoryComplete':False},
            'fresh fixed preload absence checks surround all34 actually completed child actions')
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
    for old in _retained['currentLedger']['files']:
        require(old['path'] in filemap and all(filemap[old['path']][k] == old[k]
                for k in ('bytes','sha256','metadata11','first16BytesBase64','elf',
                          'retainedOriginalMetadata11','currentMetadataObservationPin')) and
                set(old['roles']) <= set(filemap[old['path']]['roles']) and
                set(old['requestedPaths']) <= set(filemap[old['path']]['requestedPaths']),
                'all50 retained byte/ELF witnesses retain separate original and exact current full11 provenance')
    for source in packet['selectedSources']:
        require(source['path'] in filemap and all(filemap[source['path']][k] == source[k]
                for k in ('bytes','sha256','metadata11')),'all23 exact selected original sources')
    nsmap = {}
    for row in namespaces:
        require(set(row) == {'path','metadata11'} and row['path'] not in nsmap,
                'unique whole namespace witness')
        core.metadata_shape(row['metadata11'])
        path = row['path']
        allowed_ancestors = (*core.SYSTEM_ROOTS,*core.SYSTEM_FILES,*core.PACKAGE_ROOTS,
                             core.GCC_PROGRAM_ROOT)
        require(path == '/' or core.path_allowed(path) or
                any(root.startswith(path+'/') for root in allowed_ancestors),
                'only declared input namespace/ancestor metadata')
        nsmap[path] = row['metadata11']
    require(len({x['path'] for x in links}) == len(links) and
            len({x['path'] for x in aliases}) == len(aliases),'unique links/logical aliases')
    retained_ledger = _retained['currentLedger']
    for old in retained_ledger['namespaces']:
        require(nsmap.get(old['path']) == old['metadata11'],'all23 separately qualified current namespace full11 exact')
    for old in retained_ledger['symlinks']:
        require(old in links,'all16 separately qualified current symlink full11/text rows exact')
    for old in retained_ledger['logicalAliases']:
        require(old in aliases,'all77 retained logical-to-physical mappings exact')
    # This is explicit metadata revalidation of the actual child byte witness.
    # It does not seed a new accepted byte ledger or replay GNU/header payloads.
    for _pass in range(2):
        tick()
        checker = type(input_ledger)(packet['selectedSources'],input_checkpoint)
        for row in files:
            fd,physical = checker.resolve_open(row['path'],os.O_PATH)
            try:
                require(physical == row['path'] and full11(os.fstat(fd)) == row['metadata11'],
                        'all observed files same full11 in final parent namespace')
            finally:
                reader.release(fd)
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
                reader.release(fd)
        for row in links:
            require(set(row) == {'path','metadata11','targetBase64'} and
                    core.normalized(row['path']) == row['path'],'closed explicit symlink witness')
            core.metadata_shape(row['metadata11'])
            path = Path(row['path'])
            mark = reader._mark()
            succeeded = False
            try:
                pfd = opened(path.parent,os.O_PATH | os.O_DIRECTORY)
                before = os.stat(path.name,dir_fd=pfd,follow_symlinks=False)
                require(stat.S_ISLNK(before.st_mode) and full11(before) == row['metadata11'],
                        'same explicit symlink full11 before readlink')
                target = os.readlink(path.name,dir_fd=pfd)
                require(base64.b64encode(os.fsencode(target)).decode('ascii') == row['targetBase64']
                        and full11(os.stat(path.name,dir_fd=pfd,follow_symlinks=False)) == row['metadata11'],
                        'same exact symlink text and complete metadata')
                succeeded = True
            except BaseException:
                reader._failed = True
                raise
            finally:
                reader._finish_scope(mark,succeeded)
        for path,meta in nsmap.items():
            require(public_meta(path,True) == meta,'all full11 namespace witnesses unchanged')
        preload_recheck = _input_ledger.audit_preload_control()
        reader.release_core(checker)
    return {'currentTransitionCapsule':core.CURRENT_TRANSITION_CAPSULE_PIN,
            'currentRefreshCapsule':core.CURRENT_REFRESH_CAPSULE_PIN,
            'additionalRefreshCapsule':core.ADDITIONAL_REFRESH_CAPSULE_PIN,
            'currentPreloadAbsence':preload_recheck,'mode':'TWO_METADATA_NAME_SYMLINK_PASSES_OF_ACTUAL_CHILD_BYTE_WITNESS',
            'files':len(files),'namespaces':len(namespaces),'symlinks':len(links),
            'aliases':len(aliases),'payloadBytesReread':0,'complete':True}

def reparse_retained_dry_run(value,core,retained,supervisor):
    """Only derive claims from retained bytes and the final physically audited ledger."""
    _retained=retained
    b=supervisor
    files = {row['path']:row for row in value['inputLedger']['files']}
    aliases = {row['path']:row['physicalPath'] for row in value['inputLedger']['logicalAliases']}
    class Claims:
        def admit(self,requested,role,expected=None):
            requested = core.normalized(requested)
            require(expected is None and requested in aliases,'only an actual final explicit file alias')
            physical = aliases[requested]
            require(physical in files,'printed metadata points to a fully admitted final file')
            record = files[physical]
            require(role in record['roles'],'the original parser assigned this exact final input role')
            if role in core.GCC_METADATA_PATHS:
                require(requested == core.GCC_METADATA_PATHS[role] and
                        physical == core.GCC_METADATA_PATHS[role],
                        'same exact requested and physical metadata-only reported GCC leaf')
            if core.beneath(requested,core.GCC_PROGRAM_ROOT):
                require(requested == core.GCC_PROGRAM_PATHS.get(role) or
                        requested == core.GCC_METADATA_PATHS.get(role),
                        'closed requested GNU program/metadata role')
            if core.beneath(physical,core.GCC_PROGRAM_ROOT):
                require(physical == core.GCC_PROGRAM_PATHS.get(role) or
                        physical == core.GCC_METADATA_PATHS.get(role),
                        'closed physical GNU program/metadata role')
            return json.loads(canonical(record))
    original = _retained['observation']
    tools = {'driver':files[original['policy']['driver']['path']]}
    for row in original['attempts'][3:7]:
        tools[row['parsed']['role']] = files[row['parsed']['input']['path']]
    retained_raw = base64.b64decode(original['attempts'][18]['stderr']['base64'],validate=True)
    parsed = b.dry_run_files(retained_raw,Claims(),tools,core,core.RETAINED_OUTPUT+'/temporary')
    require(value['retainedDryRunNetParsed'] == parsed,
            'exact original dry-run output independently reparses under only the two metadata roles')
    return {'retainedDryRunOutputSHA256':original['attempts'][18]['stderr']['sha256'],
            'parsedMetadataFiles':len(parsed['explicitFilePins']),
            'printedStagesDispatched':0,'payloadBytesReread':0}

def qualify_observation(value,terminal,packet,request_pin,controls,row,request,candidate,
                        core,retained,supervisor):
    _retained=retained
    _controls=controls
    b=supervisor
    require(value['schema'] == 'pinkha-journal68-gnu-continuation-observation-v4' and
            value['status'] == 'PROVISIONAL_GNU_OBSERVATION_CANDIDATE_NOT_JOB_ACCEPTANCE' and
            value['completed'] is True and value['error'] is None and not value['finalErrors'] and
            value['allDirectChildrenReaped'] is True and
            value['childLaunchEffectUncertainCount'] == 0,'complete actual provisional observation')
    require(terminal['schema'] == 'pinkha-journal68-gnu-supervisor-continuation-terminal-v4' and
            terminal['status'] == 'SUPERVISOR_OBSERVATION_COMPLETE_REQUIRES_ORIGINAL_F9_AND_JOB' and
            terminal['qualifiedSupervisorOnly'] is True and terminal['error'] is None and
            terminal['allExplicitFDsClosed'] is True and
            all(x is True for x in terminal['finalChecks'].values()),
            'exact qualified supervisor stream after persistence')
    policy = value['policy']
    require(policy['sourceControls'] == value['sourceControls'] and
            policy['sourceControls'] == [request_pin,*_controls] and
            policy['syscallRuleCount'] == 50 and policy['syscallRulesSHA256'] == b.RULE_SHA256 and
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
    require(_retained is not None and
            value['retainedPrefixQualification'] == _retained['summary'] and
            value['currentTransitionQualification'] == _retained['currentTransition'] and
            value['currentRefreshQualification'] == _retained['currentRefresh'] and
            value['additionalRefreshQualification'] == _retained['additionalRefresh'] and
            terminal['additionalRefreshCapsule'] == core.ADDITIONAL_REFRESH_CAPSULE_PIN and
            terminal['retainedAdditionalRefreshPayloadBytes'] == core.ADDITIONAL_REFRESH_INPUT_BYTES and
            terminal['currentRefreshCapsule'] == core.CURRENT_REFRESH_CAPSULE_PIN and
            terminal['retainedRefreshPayloadBytes'] == core.CURRENT_REFRESH_INPUT_BYTES and
            terminal['currentTransitionCapsule'] == core.CURRENT_TRANSITION_CAPSULE_PIN and
            terminal['retainedTransitionPayloadBytes'] == core.CURRENT_TRANSITION_INPUT_BYTES and
            value['retainedAttempts'] == _retained['observation']['attempts'] and
            terminal['retainedSuccessfulActions'] == 19 and
            value['retainedOriginalOutputBytes'] == terminal['retainedOriginalOutputBytes'] ==
                core.RETAINED_OUTPUT_BYTES,
            'the original19 successful rows and failed original owner remain unchanged')
    fresh = value['attempts']
    require(type(fresh) is list and len(fresh) == 34 and
            terminal['actualAttempts'] == terminal['actualDirectChildren'] == len(fresh) and
            value['actualDirectChildrenWithHandles'] == len(fresh) and
            value['observedDirectChildIdentities'] == [x['processIdentity'] for x in fresh],
            'exactly34 new actual direct children, never19 synthetic process entries')
    attempts = value['retainedAttempts'] + fresh
    metadata = [x for x in attempts if x['kind'] == 'gcc-metadata']
    dependencies = [x for x in attempts if x['kind'] == 'dependency-preprocessor']
    loaders = [x for x in attempts if x['kind'] == 'target-bound-loader-list']
    require(len(metadata) == 15 and len(dependencies) == 33 and len(loaders) == 5,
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
        require(actual['sequence'] == (index if index < 19 else index-19) and actual['exitCode'] == 0 and
                actual['directReaped'] is True and actual['normalDirectCompletion'] is True and
                actual['forcedCleanup'] is False and not actual['cleanupSignals'] and
                not actual['cleanupErrors'] and all(actual['pipeEOF'].values()) and
                actual['stdinWrittenBytes'] == actual['stdin']['bytes'] and
                0 <= actual['elapsedSeconds'] <= 5,
                'actual normal action/EOF/reap/time proof')
        child = actual['processIdentity']
        owner_pid = 77450 if index < 19 else row['pid']
        require(child['pid'] == actual['pid'] and child['ppid'] == owner_pid and
                child['pgid'] == child['sid'] == owner_pid and child['startTicks'] > 0,
                'retained and fresh children each bind their own original group; no old PID probe')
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
    fresh_total = sum(x[stream]['bytes'] for x in fresh for stream in ('stdout','stderr'))
    require(fresh_total == terminal['originalOutputBytes'] == value['actualOriginalActionOutputBytes']
            and total == fresh_total+core.RETAINED_OUTPUT_BYTES ==
                terminal['combinedOriginalOutputBytes'] == value['combinedOriginalActionOutputBytes']
            and total <= 2097152,'exact retained/fresh output counts under the original combined cap')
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
    expected_summary = {'metadataActions':13,'loaderRoleRows':5,'retainedLoaderInvocations':5,
        'actualLoaderInvocations':0,'dryRunActions':2,'dependencyActions':33,
        'fixedGCCActions':48,'retainedTopLevelActions':19,'freshTopLevelActions':34,
        'combinedTopLevelActions':53,'actualTopLevelActions':34}
    require(value['commandSummary'] == expected_summary,
            'closed combined coverage without relabeling retained observations as new invocations')
    dry_join = reparse_retained_dry_run(value,core,retained,supervisor)
    return {'fixedGCCActions':48,'retainedLoaderActions':5,'actualLoaderActions':0,
            'retainedSuccessfulActions':19,'actualActions':34,'combinedActions':53,
            'currentTransitionCapsule':core.CURRENT_TRANSITION_CAPSULE_PIN,
            'priorCurrentLedgerSHA256':_retained['currentTransition']['currentLedgerSHA256'],
            'currentRefreshCapsule':core.CURRENT_REFRESH_CAPSULE_PIN,
            'priorRefreshedLedgerSHA256':_retained['currentRefresh']['currentLedgerSHA256'],
            'additionalRefreshCapsule':core.ADDITIONAL_REFRESH_CAPSULE_PIN,
            'currentLedgerSHA256':_retained['additionalRefresh']['currentLedgerSHA256'],
            'retainedAdditionalRefreshPayloadBytes':core.ADDITIONAL_REFRESH_INPUT_BYTES,
            'retainedRefreshPayloadBytes':core.CURRENT_REFRESH_INPUT_BYTES,
            'retainedTransitionPayloadBytes':core.CURRENT_TRANSITION_INPUT_BYTES,
            'currentPreloadAbsenceRequired':True,
            'retainedOriginalJobStatus':'failed','retainedOriginalExitCode':1,
            'originalOutputBytes':fresh_total,'retainedOutputBytes':core.RETAINED_OUTPUT_BYTES,
            'combinedOriginalOutputBytes':total,'originalF9NormalClosure':True,
            'retainedOriginalGroupClosedNormally':True,'retainedDryRunReparsed':dry_join,
            'allActualVectorsJoined':True,'noFutureRuntimeAcceptance':True}

MEMBERSHIP = {'gitBlob':'c1aa4a14d666aea94b1cb6119f7131d749e616f1','bytes':4090,
              'sha256':'0ab60ffcfa37943de929f6ee34a598cc5c9fc75285b7270f031cfed802efe7da',
              'combinedPackages':367,'cgoPackages':['net','runtime/cgo'],
              'rootQualification':'b81499d14fd389fcda1e6cd3d70734ab4da6822e'}

def owned_directories(reader,owners):
    expected={str(GNU_PREP),str(GNU_OUTPUT),str(GNU_OUTPUT/'temporary')}
    require(type(owners) is dict and set(owners)==expected,'closed GNU8 owned directory paths')
    result={}
    for path,wanted in owners.items():
        reader.tick()
        require(type(wanted) is list and len(wanted)==5 and
                all(type(x) is str and re.fullmatch('0|[1-9][0-9]*',x) for x in wanted) and
                wanted[0]=='2049' and int(wanted[1])>0 and wanted[2:]==['16832','0','0'],
                'actual original root-device private GNU8 owner')
        current=reader.meta(path,True)
        require(current[:5]==wanted,'same exact current GNU8 directory owner')
        result[path]=list(wanted)
    return result

def received_context(reader,request,candidate,final,value,controls,retained,core,supervisor):
    require(set(final)=={'schema','status','terminalCandidate','observation','boundaryReady',
            'originalF9Started','originalF9Result','originalF9Log','qualification','ownedDirectories',
            'allSourcesAndActualInputMetadataRecheckedAfterPersistence','postWriteResourcesQualified',
            'originalGroupClosedNormally','requiresOriginalJobSucceededZeroNontruncated',
            'actualTestEvents','elapsedSeconds'},'closed original GNU8 final stream')
    require(set(candidate)=={'schema','status','sourceControls','originalF9Source',
            'current827MembershipSourceJoin','exactPacket','exactCurrentTransitionCapsule',
            'originalOwnedCommand','originalArtifacts','supervisorOriginalTerminal',
            'commandQualification','inputMetadataRecheck','parentInitialInputLedger',
            'parentInitialResources','resourceSamples','observedOwnedIdentities',
            'positiveGroupAbsenceLatched','ownedDirectories','createdArtifacts',
            'actualInputReadBytes','retainedInputReadBytes','retainedTransitionInputReadBytes',
            'freshInputReadBytes','retainedPrefixQualification','currentTransitionQualification',
            'exactCurrentRefreshCapsule','retainedRefreshInputReadBytes','currentRefreshQualification',
            'exactAdditionalRefreshCapsule','retainedAdditionalRefreshInputReadBytes',
            'additionalRefreshQualification','elapsedBeforeCandidateSeconds','limits','scope'},'closed original GNU8 candidate')
    require(set(request)=={'schema','sources','parentProcess','parentNamespaces',
            'parentMountinfoSHA256','environment','ownedDirectories','driver','python',
            'policyLibrary','parentInputReadBytes','parentInputSummarySHA256','parentWorkDeadline',
            'retainedPrefixQualification','currentTransitionQualification','currentRefreshQualification',
            'additionalRefreshQualification'} and
            request['schema']=='pinkha-journal68-gnu-continuation-boundary-request-v4',
            'closed original GNU8 request')
    source_map={role:pin for role,pin in zip(sorted(SOURCE_ROLE_KEYS),controls)}
    require(request['sources']==source_map and
            request['retainedPrefixQualification']==retained['summary'] and
            request['currentTransitionQualification']==retained['currentTransition'] and
            request['currentRefreshQualification']==retained['currentRefresh'] and
            request['additionalRefreshQualification']==retained['additionalRefresh'],
            'all six original source roles and independent historical and additional capsules')
    owners=candidate['ownedDirectories']
    require(final['ownedDirectories']==request['ownedDirectories']==owners,
            'original candidate/request/final directory owners agree')
    owned_directories(reader,owners)
    expected_env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','TZ':'UTC',
                  'CC':'/usr/bin/aarch64-linux-gnu-gcc-13','TMPDIR':str(GNU_OUTPUT/'temporary')}
    environment=request['environment']
    require(type(environment) is dict and set(environment) in
            (set(expected_env),set(expected_env)|{'HOME'}) and
            all(type(k) is str and type(v) is str and len(k)+len(v)<=8192 and
                '\x00' not in k+v for k,v in environment.items()) and
            all(environment.get(k)==v for k,v in expected_env.items()),
            'original closed environment without loader/compiler override')
    policy=value['policy']
    require(policy['schema']=='pinkha-journal68-gnu-readonly-no-egress-policy-v1' and
            policy['beforeNamespaces']==request['parentNamespaces'] and
            policy['driver']==request['driver'] and policy['python']==request['python'] and
            policy['policyLibrary']==request['policyLibrary'] and
            policy['GNUEntryCountAtPolicyReceipt']==0 and
            policy['samePrivateGroupRequired'] is True and policy['noCompileOrTestAcceptance'] is True,
            'received original pre-action namespace/executable/policy bindings')
    require(request['driver']['path']==supervisor.CC and
            request['policyLibrary']['path']==str(supervisor.LIBRARY) and
            request['policyLibrary']['sha256']==supervisor.LIBRARY_SHA256,
            'exact declared driver and independent seccomp library')
    before,after=policy['beforeNamespaces'],policy['afterNamespaces']
    require(type(before) is dict and set(before)==set(after) and {'mnt','net'}<=set(before) and
            before['mnt']!=after['mnt'] and before['net']!=after['net'] and
            all(before[k]==after[k] for k in before if k not in ('mnt','net')),
            'only the two original private namespaces changed')
    initial=candidate['parentInitialInputLedger']
    require(initial['schema']=='pinkha-journal68-gnu-finite-public-inputs-v6' and
            initial['unadmittedLeaves']==[] and initial['limits']==core.LIMITS and
            initial['retainedPrefixQualification']==retained['summary'] and
            initial['currentTransitionQualification']==retained['currentTransition'] and
            initial['currentRefreshQualification']==retained['currentRefresh'] and
            initial['additionalRefreshQualification']==retained['additionalRefresh'] and
            initial['retainedAdditionalRefreshPayloadBytes']==core.ADDITIONAL_REFRESH_INPUT_BYTES and
            initial['retainedRefreshPayloadBytes']==core.CURRENT_REFRESH_INPUT_BYTES and
            initial['retainedPayloadAndELFRangeBytesRead']==core.RETAINED_INPUT_BYTES and
            initial['retainedTransitionPayloadBytes']==core.CURRENT_TRANSITION_INPUT_BYTES and
            initial['freshPayloadAndELFRangeBytesRead']==request['parentInputReadBytes'] and
            initial['actualPayloadAndELFRangeBytesRead']==core.RETAINED_INPUT_BYTES+
                core.CURRENT_TRANSITION_INPUT_BYTES+core.CURRENT_REFRESH_INPUT_BYTES+
                core.ADDITIONAL_REFRESH_INPUT_BYTES+request['parentInputReadBytes']<=234881024 and
            digest(initial)==request['parentInputSummarySHA256']==value['parentInputSummarySHA256'] and
            value['parentInputReadBytesIncluded']==request['parentInputReadBytes'],
            'original parent current-ledger digest and separate fresh-byte contribution')
    current=value['inputLedger']
    require(candidate['actualInputReadBytes']==current['actualPayloadAndELFRangeBytesRead'] and
            candidate['retainedInputReadBytes']==core.RETAINED_INPUT_BYTES and
            candidate['retainedTransitionInputReadBytes']==core.CURRENT_TRANSITION_INPUT_BYTES and
            candidate['retainedRefreshInputReadBytes']==core.CURRENT_REFRESH_INPUT_BYTES and
            candidate['retainedAdditionalRefreshInputReadBytes']==core.ADDITIONAL_REFRESH_INPUT_BYTES and
            candidate['freshInputReadBytes']==current['freshPayloadAndELFRangeBytesRead'],
            'candidate input counters preserve old, current-transition and fresh bytes')
    oldcheck=candidate['inputMetadataRecheck']
    require(oldcheck['currentTransitionCapsule']==core.CURRENT_TRANSITION_CAPSULE_PIN and
            oldcheck['currentRefreshCapsule']==core.CURRENT_REFRESH_CAPSULE_PIN and
            oldcheck['additionalRefreshCapsule']==core.ADDITIONAL_REFRESH_CAPSULE_PIN and
            oldcheck['mode']=='TWO_METADATA_NAME_SYMLINK_PASSES_OF_ACTUAL_CHILD_BYTE_WITNESS' and
            oldcheck['files']==len(current['files']) and
            oldcheck['namespaces']==len(current['namespaces']) and
            oldcheck['symlinks']==len(current['symlinks']) and
            oldcheck['aliases']==len(current['logicalAliases']) and
            oldcheck['payloadBytesReread']==0 and oldcheck['complete'] is True,
            'original owner completed its separate metadata revalidation')
    absent=oldcheck['currentPreloadAbsence']
    ns={x['path']:x['metadata11'] for x in retained['currentLedger']['namespaces']}
    require(type(absent['completedCurrentChecks']) is int and absent['completedCurrentChecks']>0 and
            absent=={'path':'/etc/ld.so.preload','state':'ABSENT','parentFull11':ns['/etc'],
                'completedCurrentChecks':absent['completedCurrentChecks'],'payloadBytesRead':0,
                'symlinkFollowed':False,'historicalAbsenceClaim':False,
                'configurationInventoryComplete':False},'original owner exact current preload control')
    require(candidate['limits']=={'outerSeconds':90,'hardAlarmSeconds':85,'parentSeconds':75,
            'ownedGroupMaximumSeconds':60,'perActionSeconds':5,'workSeconds':50,
            'ownedPreparationAndEvidenceBytes':16777216,'rootLiveBytes':1073741824,
            'developmentLiveBytes':536870912,'groupSampledRSSBytes':536870912,
            'parentSampledRSSBytes':268435456},
            'unchanged original GNU8 parent/resource limits')
    require(0<=candidate['elapsedBeforeCandidateSeconds']<=final['elapsedSeconds']<=75,
            'original candidate/final elapsed ordering inside fixed parent bound')

def _qualify_gnu8(reader,inputs):
    require(type(inputs) is dict and set(inputs)=={'originalJob','expectedJob',
            'terminalCandidate','observation'} and inputs['expectedJob']['timeoutSeconds']==90,
            'closed independently supplied GNU originals')
    original_pin=pin3(inputs['originalJob'],maximum=65536)
    original,_=reader.read(original_pin)
    final=background(original,inputs['expectedJob'])
    require(final['schema']=='pinkha-journal68-gnu-owner-continuation-qualified-stdout-v4' and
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
            candidate['schema']=='pinkha-journal68-gnu-owner-continuation-candidate-v4' and
            candidate['status']=='PROVISIONAL_GNU_METADATA_CANDIDATE_NOT_ORIGINAL_JOB_ACCEPTANCE' and
            candidate['originalF9Source']==F9_PIN and
            candidate['exactPacket']=={k:PINS['GNU_PACKET'][k] for k in ('bytes','sha256','gitBlob')} and
            candidate['exactCurrentTransitionCapsule']==PRIOR_TRANSITION_PIN and
            candidate['exactCurrentRefreshCapsule']==PRIOR_REFRESH_PIN and
            candidate['exactAdditionalRefreshCapsule']=={k:PINS['GNU_TRANSITION'][k] for k in ('bytes','sha256','gitBlob')} and
            candidate['current827MembershipSourceJoin']==MEMBERSHIP and
            candidate['positiveGroupAbsenceLatched'] is True and
            candidate['scope']=={'actualGNUObservationsOnly':True,'goInvocations':0,'cCompilations':0,
               'testEvents':0,'futureJournalOrNativeAcceptance':False,
               'requiresOriginalSuccessfulJobAndFinalStdout':True},
            'unaltered provisional original candidate with separate terminal qualification')
    controls=[]
    decoded={}
    for role in sorted(SOURCE_ROLE_KEYS):
        key=SOURCE_ROLE_KEYS[role]
        body,pin=reader.fixed(key)
        decoded[key]=body
        controls.append(pin)
    require(candidate['sourceControls']==controls,'exact six immutable original GNU controls, historical and current capsules separate')
    core=load_library(decoded['GNU_CORE'],PINS['GNU_CORE']['path'],'pinkha_journal_gnu_input_reuse')
    supervisor=load_library(decoded['GNU_SUPERVISOR'],PINS['GNU_SUPERVISOR']['path'],
                            'pinkha_gnu8_received_dry_run_parser')
    require(core.CURRENT_TRANSITION_CAPSULE_PIN==PRIOR_TRANSITION_PIN and
            core.CURRENT_REFRESH_CAPSULE_PIN==PRIOR_REFRESH_PIN and
            core.ADDITIONAL_REFRESH_CAPSULE_PIN=={k:PINS['GNU_TRANSITION'][k] for k in ('bytes','sha256','gitBlob')},
            'exact loaded core prior-transition, prior-refresh and additional-refresh constants')
    packet=parse(decoded['GNU_PACKET'])
    input_type=owned_input_type(reader,core)
    input_ledger=input_type(packet['selectedSources'],reader.tick)
    retained=input_ledger.restore_retained_prefix(decoded['GNU_RETAINED'],decoded['GNU_PACKET'],
                                                  decoded['GNU_TRANSITION'])
    require(candidate['retainedPrefixQualification']==retained['summary'] and
            candidate['currentTransitionQualification']==retained['currentTransition'] and
            candidate['currentRefreshQualification']==retained['currentRefresh'] and
            candidate['additionalRefreshQualification']==retained['additionalRefresh'],
            'independent original19 and all historical/current observation qualifications join candidate')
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
    received_context(reader,request,candidate,final,value,controls,retained,core,supervisor)
    qualification=qualify_observation(value,terminal,packet,request_pin,controls,row,request,candidate,
                                      core,retained,supervisor)
    require(qualification==candidate['commandQualification']==final['qualification'],
            'independent full original GNU command qualification')
    public=audit_gnu(reader,value['inputLedger'],core,packet,retained,input_ledger)
    summary={'schema':'pinkha-gnu8-original-result-qualification-v1',
        'status':'ORIGINAL_GNU8_RESULT_QUALIFIED_NOT_BUILD_OR_TEST_ACCEPTANCE',
        'original':original_pin,'expectedOriginalJob':dict(inputs['expectedJob']),
        'candidate':candidate_current,'observation':original_observation,
        'qualification':qualification,'inputAudit':public,
        'retainedPrefixQualification':copy.deepcopy(retained['summary']),
        'currentTransitionQualification':copy.deepcopy(retained['currentTransition']),
        'currentRefreshQualification':copy.deepcopy(retained['currentRefresh']),
        'additionalRefreshQualification':copy.deepcopy(retained['additionalRefresh']),
        'sourceControls':copy.deepcopy(controls),'ownedDirectories':copy.deepcopy(candidate['ownedDirectories']),
        'retainedOriginalSuccessfulActions':19,'newOriginalSuccessfulActions':34,
        'originalRetainedOwnerStatus':'failed','originalRetainedOwnerExitCode':1,
        'noOldPIDProbe':True,'publicInputPayloadBytesRehashed':0,
        'children':0,'writes':0,'runtimeOrTestAcceptance':False}
    return summary,value,core,packet,retained,input_ledger,supervisor

class GNU8Observation:
    """One successful-original qualification with one required current metadata pair.

    inputs is closed to originalJob, expectedJob, terminalCandidate and observation.
    The original job pin is a caller-owned exact private file; every GNU artifact
    and all six source controls have fixed paths and immutable whole pins here.
    This reader never installs, replays or executes GNU actions.
    """
    def __init__(self,inputs,checkpoint):
        self.reader=Reader(checkpoint)
        self._failed=False
        self._closed=False
        self._active=False
        self._completed=0
        self._before=None
        self._after=None
        try:
            self._inputs=copy.deepcopy(inputs)
            self.reader.tick()
            (self._qualified,self._value,self._core,self._packet,self._retained,
             self._input_ledger,self._supervisor)=_qualify_gnu8(self.reader,self._inputs)
            self._owners=copy.deepcopy(self._qualified['ownedDirectories'])
            self.reader.tick()
        except BaseException as error:
            self._failure_cleanup(error)
            raise

    def _failure_cleanup(self,error):
        self._failed=True
        self._closed=True
        custody=self.reader.close()
        if not custody['allClosed']:
            failure=RuntimeError('journal prerequisites: unresolved Reader custody: '+
                                 canonical(custody).decode('ascii'))
            failure.gnu_reader_custody=custody
            raise failure from error

    def _audit_inputs(self):
        self.reader.tick()
        owned=owned_directories(self.reader,self._owners)
        public=audit_gnu(self.reader,self._value['inputLedger'],self._core,self._packet,
                         self._retained,self._input_ledger)
        return {'ownedDirectories':owned,'public':public,'publicInputPayloadBytesRehashed':0,
                'oldPIDProbes':0,'children':0,'writes':0,'complete':True}

    @property
    def input_pins(self):
        return copy.deepcopy(self.reader.pins)

    @property
    def observation(self):
        return copy.deepcopy(self._value)

    @property
    def packet(self):
        return copy.deepcopy(self._packet)

    @property
    def files(self):
        return {x['path']:copy.deepcopy(x) for x in self._value['inputLedger']['files']}

    @property
    def input_ledger(self):
        return copy.deepcopy(self._value['inputLedger'])

    @property
    def current_transition(self):
        return copy.deepcopy(self._retained['currentTransition'])

    @property
    def current_refresh(self):
        return copy.deepcopy(self._retained['currentRefresh'])

    @property
    def additional_refresh(self):
        return copy.deepcopy(self._retained['additionalRefresh'])

    @property
    def qualified_original(self):
        return copy.deepcopy(self._qualified)

    @property
    def needs_after(self):
        return self._active

    def verify_before(self):
        require(not self._closed and not self._active and self._completed==0 and not self._failed,
                'one bounded GNU8 current-input pair before caller work')
        try:
            public=self._audit_inputs()
            controls=self.reader.audit()
            self._before={'phase':'before','public':public,'controls':controls}
            self._active=True
            return copy.deepcopy(self._before)
        except BaseException as error:
            self._failure_cleanup(error)
            raise

    def verify_after(self):
        require(not self._closed and self._active and self._completed==0,
                'one required GNU8 current-input after-pass')
        error=None
        public=controls=None
        try:
            public=self._audit_inputs()
        except BaseException as exc:
            error=exc
        try:
            controls=self.reader.audit()
        except BaseException as exc:
            if error is None:
                error=exc
        self._active=False
        self._after={'phase':'after','public':public,'controls':controls}
        if error is not None:
            self._failure_cleanup(error)
            raise error
        self._completed=1
        return copy.deepcopy(self._after)

    def audit_controls(self):
        try:
            return self.reader.audit()
        except BaseException as error:
            self._failure_cleanup(error)
            raise

    def close(self):
        """Explicit Reader cleanup; never substitutes for the required after-pass."""
        self._closed=True
        custody=self.reader.close()
        if custody['failed'] or not custody['allClosed'] or self._active or self._completed!=1:
            self._failed=True
        return {'schema':'pinkha-gnu8-observation-reader-close-v1',
            'closed':self._closed,'descriptorCustody':custody,
            'completedPairs':self._completed,'awaitingAfter':self._active,
            'failed':self._failed,'runtimeOrTestAcceptance':False,
            'scope':'Reader controls/returned metadata leaves and retained core internal resolver custody'}

    def summary(self):
        custody=self.reader.custody()
        failed=self._failed or custody['failed'] or not custody['allClosed']
        return {'schema':'pinkha-gnu8-qualified-observation-reuse-v1',
            'status':'PAIRED_CURRENT_GNU8_METADATA_COMPLETE_NOT_RUNTIME_ACCEPTANCE' if
                self._completed==1 and not failed else 'UNQUALIFIED_CURRENT_REUSE',
            'qualifiedOriginal':copy.deepcopy(self._qualified),
            'before':copy.deepcopy(self._before),'after':copy.deepcopy(self._after),
            'completedPairs':self._completed,'failed':failed,'awaitingAfter':self._active,
            'closed':self._closed,'readerDescriptorCustody':custody,
            'controlReadBytes':self.reader.read_bytes,'controlReadLimitBytes':READ_LIMIT,
            'publicInputPayloadBytesRehashed':0,'oldPIDProbes':0,'children':0,'writes':0,
            'retainedSuccessfulActions':19,'freshSuccessfulActionsInOriginalJob':34,
            'gnuActionsExecutedByThisConsumer':0,'sourceAndCachePayloadBytesRead':0,
            'runtimeOrTestAcceptance':False}
