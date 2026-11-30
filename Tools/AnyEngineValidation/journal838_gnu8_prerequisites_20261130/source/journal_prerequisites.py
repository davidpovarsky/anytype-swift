#!/usr/bin/env python3
"""Read-only prerequisite reuse for one current SDK838 journal run with GNU8.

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
import signal
import stat
import struct
import types
import zlib

PREP=Path("/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1")
SOURCE="/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1/candidate"
GNU_OUTPUT=Path('/var/lib/pinkha-c-journal68-gnu-seam-20261129-attempt8')
CAPTURE_OUTPUT=Path('/var/lib/pinkha-c-journal68-sdk838-inputs-20261130-capture1')
CAPTURE_SOURCE={"gitBlob":"163da324af78a0132620d3d7e4d991328b511091","bytes":978819,"sha256":"4efeca6955178927fcde89b1fce25873c89dbfaab9d5bd50b89df7731e57cd91"}
PINS={"CAPTURE_PACKET":{"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1/capture-packet.json","gitBlob":"6665c7fce614671d727cdb73f9b5372387a89740","bytes":926704,"sha256":"aac8abedf8a85b6cfb6b3294a4864a67beaff8dd9bac3e483bcd276a5a0178a8"},"GNU_PACKET":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu-packet.json","bytes":152926,"sha256":"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1","gitBlob":"3ae427536cdb2de7d72bde27047cfb2973c958e3"},"GNU_CORE":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_inputs.py","bytes":148730,"sha256":"0ee4b11ff0973504ddb6fd320eeb40cec1532d6d5105f78a2693ae82f1db0a45","gitBlob":"2e6fd638bada995921c0080c341b0800863cfb99"},"GNU_PARENT":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_seam.py","bytes":70815,"sha256":"af518cbba525646dd42995624aa5e7854002ce62ebad6b4bfb30f13b97a41482","gitBlob":"60fb8364cd344a81c3c0236f8abaa759190e7a11"},"GNU_SUPERVISOR":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_boundary_probe.py","bytes":91083,"sha256":"3a953e3794b149ad56b39cc25b96757090f7d582aa5ee55e4572965e7438e30f","gitBlob":"4fb576b932c0153a056e9f9968739a598287f7a8"},"CACHE_LIBRARY":{"path":"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/plain_cache_origin_transition.py","bytes":58310,"sha256":"d708b3bfadaf7e301805dc909aab93e13d8cae6025f7f69f46c9bf6a04d68294","gitBlob":"02bf55dfaac52466c5e3585c984d7ec4353862a2"},"CACHE_RECEIPT":{"path":"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/cache-origin-admission.json","bytes":13982,"sha256":"b3024bc30c2fc46d2bcf8c9697a31695df1cbbd68e21fc56eacdca3b2be46505"},"CACHE_JOB":{"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1/cache-origin-original-job.json","bytes":1031,"sha256":"e4170ebc7567a4d53ea3ba7ec00e5a2817dcb7dad6411be506e809f7dae5edcf","gitBlob":"abfbcb566bc764de950249304e33004bf645df62"},"CACHE_QUALIFICATION":{"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1/cache-origin-qualification.json","bytes":9397,"sha256":"7b65ca5b8d011c920f7b8c0a8c14b2fedac0e04dbfef67d70ad9e5875bb64acb","gitBlob":"75d8b8367a56a38ad852c597298b825542a0235b"},"SELECTION":{"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1/selection.json","bytes":9788,"sha256":"dea71d0a02419c607ea6af32885d5bdf079d6c2625f2bc16b5283a3b17388fa1","gitBlob":"438b623ce14caf4f5803a4fd0dc92903fbe70c75"},"GNU_RETAINED":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu-retained-attempt3.json","bytes":205280,"sha256":"baf551078c91df350acc807e89dbc641334725c8976fee33b81106213731c263","gitBlob":"56eca29b0cacbbfb490ca477eaa597439211d696"},"GNU_TRANSITION":{"path":"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu-current-transition.json","bytes":152191,"sha256":"059d91ff44566a29512915bb4305905475a544d4bbda8a033424b8626bad062e","gitBlob":"4d10ca447cd11da9a78801a406de9db1c8621ac8"},"GNU_CONSUMER":{"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1/gnu8_qualified_observation.py","gitBlob":"5dd382c5e3fe755847babc5703f64d70ed2c068a","bytes":82285,"sha256":"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816"}}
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

class SDKDirectoryNames:
    """One retained iterator, borrowing its directory from the shared Reader."""
    def __init__(self,reader):
        self.reader=reader
        self.record=None

    def _release(self):
        if self.record is None:
            return
        try:
            require(not self.record['uncertainClose'],'never retry uncertain SDK iterator closure')
            previous=signal.pthread_sigmask(signal.SIG_BLOCK,self.reader._signals)
            try:
                self.record['uncertainClose']=True
                self.record['iterator'].close()
                self.record=None
            finally:
                self.reader._restore_mask(previous)
        except BaseException as error:
            self.reader._error('SDK iterator closure',error)
            raise

    def names(self,fd,limit):
        self.reader.tick()
        require(self.record is None and type(limit) is int and 0<=limit<=894 and
                self.reader._pending is None and len(self.reader._owned)==1 and
                fd in self.reader._owned and not self.reader._owned[fd]['uncertainClose'],
                'one fixed SDK iterator borrows the sole current Reader descriptor')
        row={'iterator':None,'uncertainClose':False}
        try:
            previous=signal.pthread_sigmask(signal.SIG_BLOCK,self.reader._signals)
            try:
                self.record=row
                try:
                    row['iterator']=os.scandir(fd)
                except BaseException:
                    self.record=None
                    raise
            finally:
                self.reader._restore_mask(previous)
        except BaseException as error:
            self.reader._error('SDK iterator acquisition',error)
            raise
        found=[]
        try:
            for entry in row['iterator']:
                self.reader.tick()
                require(len(found)<limit,'fixed SDK name bound before collection')
                found.append(entry.name)
        finally:
            self._release()
        return found

    def close(self):
        if self.record is not None and not self.record['uncertainClose']:
            try:
                self._release()
            except BaseException as error:
                self.reader._error('SDK iterator final cleanup',error)
        return self.summary()

    def summary(self):
        return {'ownedScanners':int(self.record is not None),
                'uncertainClose':self.record is not None and self.record['uncertainClose'],
                'allClosed':self.record is None,'maximumOwnedScanners':1,
                'directoryDescriptorIsBorrowedFromSharedReader':True}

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

def capture_recorded_changes(row,current):
    metadata_shape(current)
    retained=row[4]
    expected=10 if row[1]=='sdk' else 11
    require(type(retained) is list and len(retained)==expected and
            all(type(v) is str and re.fullmatch('0|[1-9][0-9]*',v) for v in retained),
            'original canonical SDK identity10 or external full11')
    if row[1]=='sdk':
        require(row[6]==2 and current[:7]==retained[:7],
                'all seven historical stable SDK fields exact; current blocks first observed')
        return [i for i in (8,9,10) if current[i]!=retained[i-1]]
    require(row[6] in (0,1) and current[:8]==retained[:8],
            'all eight historical stable external fields exact')
    return [i for i in (8,9,10) if current[i]!=retained[i]]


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


def capture_closed_custody(value):
    require(value=={'ownedDescriptors':0,'ownedScanners':0,'uncertainDescriptors':[],
                    'uncertainScannerClose':False,'failed':False,'closeErrors':[],
                    'allClosed':True},'complete positive capture descriptor and iterator custody')


def qualify_capture(reader,pointer,packet):
    require(pointer['schema']=='pinkha-c-journal68-sdk838-first-full11-capture-v1' and
            pointer['status']=='PASS_SDK838_FIRST_FULL11_CAPTURE_NOT_RUNTIME_ACCEPTANCE' and
            pointer['rawResultStatus']=='PASS_SDK838_FIRST_FULL11_NOT_RUNTIME_ACCEPTANCE' and
            pointer['packet']=={k:PINS['CAPTURE_PACKET'][k] for k in ('bytes','sha256')} and
            pointer['postCaptureInputAudit'] is True and
            pointer['postCaptureSDKMembershipAudit'] is True and
            pointer['expectedInputCount']==2931 and pointer['expectedSDKFiles']==838 and
            pointer['historicalSDKIdentityFields']==10 and pointer['historicalSDKBlocksAssumed'] is False and
            pointer['allOwnedDescriptorsClosed'] is True and not pointer['descriptorCleanupErrors']
            and pointer['error'] is None and pointer['runtimeAdmission'] is False and
            all(pointer[k]==0 for k in ('compilerInvocations','testMethodsExecuted','children')) and
            len(canonical(pointer))+1<=16384,
            'complete original post-persistence first-current838 capture success')
    capture_closed_custody(pointer['custody'])
    capture_limit_proof(pointer['appliedLimits'])
    require(pointer['created']==pointer['creationAttempts']==
            [str(CAPTURE_OUTPUT),str(CAPTURE_OUTPUT/'inputs.json.gz')],
            'only the two genuine exclusive capture creations')
    capture=pointer['capture']
    pin=pin3(only_pin(capture),CAPTURE_OUTPUT/'inputs.json.gz',4194304)
    metadata_shape(capture['directoryMetadata11'])
    metadata_shape(capture['metadata11'])
    require(capture['wholeNOATIMEReadbackAndMetadataEqual'] is True and
            capture['readbackBytes']==pin['bytes'] and
            capture['fsyncFileDirectoryAndParent'] is True and
            0<capture['ownedAllocatedBytes']<=8388608 and
            capture['rootOwner5']==capture['directoryMetadata11'][:5] and
            capture['rootOwner5'][0]=='2049' and
            capture['rootOwner5'][2:]==['16832','0','0'] and
            capture['directoryMetadata11'][5]=='2' and
            reader.meta(CAPTURE_OUTPUT,True)==capture['directoryMetadata11'],
            'whole original capture ownership/persistence identity')
    compressed,actual=reader.read(pin,expected=capture['metadata11'])
    value=inflate(compressed,capture['rawBytes'],capture['rawSHA256'],newline=False)
    require(value['schema']=='pinkha-c-journal68-sdk838-first-full11-observation-v1' and
            value['status']=='PASS_SDK838_FIRST_FULL11_NOT_RUNTIME_ACCEPTANCE' and
            value['packet']==pointer['packet'] and value.get('error') is None and
            value['newRows']==[] and value['scannedRows']==value['completedRows']==2931 and
            value['retainedIdentityFieldsIgnored'] is False and
            value['historicalSDKBlocksAssumed'] is False and value['runtimeAdmission'] is False and
            value['qualifiedPriorWitnesses']==packet['witnesses'] and
            value['currentGraph']==packet['graph'] and
            value['currentSelection']==packet['selection'] and
            value['currentLocalBinding']==packet['currentBinding'] and
            value['descriptorCleanupErrors']==[] and
            value['appliedLimits']==pointer['appliedLimits'] and
            all(value[k]==0 for k in ('cachePayloadBytesRead','compilerInvocations',
                                     'testMethodsExecuted','children','newPayloadBytesRead')),
            'complete exact current SDK838 observation, no unproven body')
    capture_closed_custody(value['custodyBeforePersistence'])
    require(value['metadata11Fields']==['dev','ino','mode','uid','gid','nlink','size',
                'blocks','atime_ns','mtime_ns','ctime_ns'] and
            value['historicalSDKIdentityFields']==['dev','ino','mode','uid','gid','nlink','size',
                'atime_ns','mtime_ns','ctime_ns'] and
            value['firstCurrentSDKRowFields']==['inputIndex','currentMetadata11',
                                               'changedCurrentTimestampIndices'] and
            value['firstCurrentPrivateSDKDirectoryOwnersRecorded']==56,
            'separate historical10 and first current11 field declarations')
    for key in ('metadataScanComplete','beforeOpenAfterFinalEqual',
            'initialScanThroughFinalFull11Equal','retainedUnchangedExternalFull11Exact',
            'retainedUnchangedSDKRecorded10Exact','firstCurrentSDKFull11Recorded',
            'allCurrentNamespaceFull11Exact','retainedStableIdentityAndExpectedBytesSHAExact',
            'refreshedOldAndCurrentMetadataExplicit','refreshedExpectedBytesAndHashesEqual',
            'all69GoModSumChecksEqual','allFivePkgIncludeInputsJoined',
            'allSDK838NamesAndCurrentIdentitiesJoined','allOwnedDescriptorsClosed'):
        require(value[key] is True,'complete capture predicate '+key)
    rows=packet['rows']
    require(packet['schema']=='pinkha-c-journal68-sdk838-first-full11-capture-input-v1' and
            len(rows)==2931 and value['fixedPathVectorSHA256']==digest([x[0] for x in rows]),
            'exact complete fixed current path vector')
    sdk_indices={i for i,row in enumerate(rows) if row[1]=='sdk'}
    first={}
    require(type(value['firstCurrentSDKRows']) is list and
            len(value['firstCurrentSDKRows'])==len(sdk_indices)==838,
            'all838 first-current SDK rows')
    for entry in value['firstCurrentSDKRows']:
        reader.tick()
        require(type(entry) is list and len(entry)==3 and type(entry[0]) is int and
                entry[0] in sdk_indices and entry[0] not in first,'unique first-current SDK index')
        index,meta,changed=entry
        require(type(changed) is list and changed==capture_recorded_changes(rows[index],meta),
                'first current11 exactly maps every recorded historical SDK field')
        first[index]=(list(meta),list(changed))
    require(set(first)==sdk_indices and list(first)==sorted(first),
            'complete ordered first-current SDK projection without invented old blocks')
    seen=set()
    metas={}
    unchanged=[]
    refreshed=[]
    for entry in value['reusedRows']:
        reader.tick()
        require(type(entry) is list and len(entry)==1 and type(entry[0]) is int and
                0<=entry[0]<2931 and entry[0] not in seen,'unique retained-row index')
        index=entry[0]
        meta=list(first[index][0]) if index in first else list(rows[index][4])
        require(capture_recorded_changes(rows[index],meta)==[],
                'reused row preserves all historically recorded fields')
        if index in first:
            require(first[index][1]==[],'first current SDK reused identity has no recorded change')
        seen.add(index)
        metas[index]=meta
        unchanged.append([index,rows[index][2],rows[index][3],meta])
    for entry in value['refreshedRows']:
        reader.tick()
        require(type(entry) is list and len(entry)==3 and type(entry[0]) is int and
                0<=entry[0]<2931 and entry[0] not in seen,'unique whole-refreshed index')
        index,meta,changed=entry
        require(type(changed) is list and changed and
                changed==capture_recorded_changes(rows[index],meta),
                'only explicit recorded timestamp changes with fixed identity/byte pins')
        if index in first:
            require([meta,changed]==list(first[index]),
                    'same first current SDK11 in the actual refresh partition')
        seen.add(index)
        metas[index]=list(meta)
        refreshed.append([index,rows[index][2],rows[index][3],list(meta)])
    require(seen==set(range(2931)) and unchanged==sorted(unchanged,key=lambda x:x[0]) and
            refreshed==sorted(refreshed,key=lambda x:x[0]),
            'complete ordered disjoint unchanged/refreshed capture partition')
    all_pins=[[i,rows[i][2],rows[i][3],metas[i]] for i in range(2931)]
    require(digest(all_pins)==value['allInputPinsSHA256'] and
            digest(unchanged)==value['reusedInputPinsSHA256'] and
            digest(refreshed)==value['refreshedInputPinsSHA256'] and
            len(refreshed)==value['plannedRefreshedCount'] and
            sum(x[1] for x in refreshed)==value['payloadBytesRead']==
              value['refreshedPayloadBytesRead']==value['plannedPayloadBytes']==pointer['sourcePayloadBytesRead']
            and value['payloadBytesRead']+len(refreshed)==value['plannedReadAllowanceIncludingEOF']
            and value['plannedReadAllowanceIncludingEOF']<=value['payloadRequestedBytes']==
                pointer['sourcePayloadRequestedBytes']<=134217728,
            'all complete byte vectors and bounded actual/prospective refresh accounting')
    ns=dict(value['namespaces'])
    require(len(ns)==len(value['namespaces'])==701 and
            set(ns)=={x[0] for x in packet['namespaces']} and
            value['namespaces']==[[p,ns[p]] for p in sorted(ns)],'all finite current11 namespaces')
    new_private=0
    for path,owner in packet['namespaces']:
        metadata_shape(ns[path])
        require(stat.S_ISDIR(int(ns[path][2])),'every namespace is an actual directory')
        if owner is None:
            require(path.startswith(SOURCE+'/') and ns[path][0]=='2049' and
                    ns[path][2:5]==['16832','0','0'],'first current private SDK descendant owner')
            new_private+=1
        else:
            require(ns[path][:5]==owner,'same previously qualified namespace owner5')
    require(new_private==56,'exact first-current private directory count')
    roots=dict(value['sourceRootMetadata11'])
    require(len(roots)==3 and set(roots)=={x[0] for x in packet['anchors']} and
            all(roots[p]==ns[p] and roots[p][:5]==o for p,o in packet['anchors']),
            'complete three-root ownership/current namespace join')
    placement=value['capturePlacement']
    require(placement['path']==str(CAPTURE_OUTPUT) and
            placement['parentOwner5']==['2049','83657','16877','0','0'] and
            placement['initialRequiredFreeBytes']==1082130432 and
            placement['initialRootFreeBytes']>=1082130432 and
            placement['parentMetadata11AtSourceEpoch']==ns['/var/lib'] and
            0<placement['initialOwnedAllocatedBytes']<=8388608 and
            all(placement[k] is True for k in ('absentBeforeSourcePayload','created',
                'createdBeforeSourceNamespaceBaselines','fsyncEmptyDirectoryAndParentBeforeSourceEpoch'))
            and value['snapshotPhase']==
                'AFTER_EXCLUSIVE_EMPTY_OUTPUT_DIRECTORY_BEFORE_SOURCE_NAMESPACE_BASELINES',
            'explicit source namespace epoch after the exclusive empty evidence directory')
    for key in ('parentMetadata11BeforeCreation','parentMetadata11AtSourceEpoch',
                'createdDirectoryMetadata11BeforeNormalization','initialDirectoryMetadata11'):
        metadata_shape(placement[key])
    initial=placement['initialDirectoryMetadata11']
    created=placement['createdDirectoryMetadata11BeforeNormalization']
    require(initial[:2]==created[:2] and initial[:5]==capture['rootOwner5'] and
            initial[5]=='2' and created[0]=='2049' and
            stat.S_ISDIR(int(created[2])) and created[3:6]==['0','0','2'] and
            placement['parentMetadata11BeforeCreation'][:5]==placement['parentOwner5']==
                ns['/var/lib'][:5],
            'same new named/open inode before and after intentional normalization')
    for resource_row in (value['resourcesBefore'],value['resourcesAfter'],pointer['resourcesAfter']):
        require(resource_row['rootFreeBytes']>=1073741824 and
                resource_row['parentMaxRSSBytes']<=134217728,
                'unchanged ROOT live floor and capture RSS bound; no DEV gate added')
    require(0<=value['secondsBeforeTerminalFrame']<45 and
            0<=pointer['secondsBeforeFinalStdout']<45,'original finite capture work interval')
    sdk=value['SDKBefore']
    require(sdk==value['SDKBeforeRetention'] and sdk['files']==838 and
            sdk['directories']==57 and sdk['childEntries']==894 and
            sdk['allNamesAndDirectoryMetadataExact'] is True and
            len(sdk['directoryMetadata11'])==57,'full protected current SDK membership snapshot')
    for path,meta in sdk['directoryMetadata11']:
        metadata_shape(meta)
        require(meta==ns[path] and meta[0]=='2049' and meta[2:5]==['16832','0','0'],
                'current SDK directory full11 joins the common namespace proof')
    files={rows[i][0]:{'path':rows[i][0],'bytes':rows[i][2],'sha256':rows[i][3],
                      'metadata11':metas[i],'role':rows[i][1]} for i in range(2931)}
    require(len(files)==2931,'unique current fixed physical files')
    return value,files,ns,sdk,actual

def audit_sdk(reader,packet,snapshot,scanner):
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
            for name in scanner.names(fd,len(expected[path])):
                reader.tick()
                require(total<894 and name in expected[path] and name not in found,
                        'incremental closed current SDK membership')
                meta=full11(os.stat(name,dir_fd=fd,follow_symlinks=False))
                if expected[path][name]=='file':
                    require(meta[0]=='2049' and meta[2:6]==['33152','0','0','1'],
                            'private current regular SDK file')
                else:
                    require(meta[0]=='2049' and meta[2:5]==['16832','0','0'],
                            'private current SDK directory')
                found.add(name)
                total+=1
            require(found==set(expected[path]) and full11(os.fstat(fd))==metas[path]
                    ==reader.meta(path,True),'full SDK before/open/after/name identity')
            names.append([path,sorted(found)])
        finally:
            reader.release(fd)
    require(total==894 and digest(names)==snapshot['directoryNamesSHA256'],
            'same complete original SDK name vector')
    return {'files':838,'directories':57,'entries':894,'fullMetadataAndNamesEqual':True}

def normal_f9(row,started,argv):
    require(type(row) is dict and row['argv']==argv and row['cwd']=='/var/lib' and
            type(row['pid']) is int and row['pid']>0 and row['exitCode']==0 and
            row['processGroupAbsent'] is True and row['forcedCleanup'] is False and
            not row['signals'] and not row['cleanupErrors'] and row['stopReason'] is None and
            'originalError' not in row and 'retentionError' not in row and
            started['pid']==row['pid'] and started['argv']==argv and started['cwd']=='/var/lib',
            'original unchanged f9 argv/leader/normal closure')

# GNU1 qualification is intentionally removed. The whole pinned GNU8 consumer
# supplies its exact original-job and current-input functions below. Both
# modules use this one Reader instance and its one unchanged64MiB read budget.

def runtime_elf_names(reader,value,core,observation,retained):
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
        elif {'link-metadata','gcc-link-plugin-metadata','gcc-lto-wrapper-metadata'} & set(row['roles']) and base64.b64decode(
                row['first16BytesBase64'],validate=True).startswith(b'\x7fELF'):
            for role in ('gcc-link-plugin-metadata','gcc-lto-wrapper-metadata'):
                if role in row['roles']:
                    require(path==core.GCC_METADATA_PATHS[role],
                            'only the exact previously qualified metadata-only GCC leaf')
            require(reader.meta(path)==row['metadata11'],'same already-qualified link metadata')
            fd=reader.opened(path,os.O_RDONLY|os.O_NOATIME|os.O_NONBLOCK)
            try:
                require(full11(os.fstat(fd))==row['metadata11'],'same exact ELF range descriptor')
                elf[path]=core.elf_metadata(fd,row['bytes'],reader.tick,charge,reserve)
                require(full11(os.fstat(fd))==row['metadata11']==reader.meta(path),
                        'whole-prior-pinned link file stable across finite ELF parsing')
            finally:
                reader.release(fd)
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
    for action in value['retainedAttempts']+value['attempts']:
        if action['kind']!='target-bound-loader-list':
            continue
        require(action in value['retainedAttempts'],
                'GNU8 retains its five original loader rows; no new loader action is inferred')
        parsed=action['parsed']
        current_pins=core.current_retained_claim(parsed['postProbeResolvedPins'],retained)
        for resolved in current_pins:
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
    """One shared GNU8 Reader and one independent Journal/cache metadata pair."""
    def __init__(self,input_pin,checkpoint):
        self.reader=Reader(checkpoint)
        self.scanner=SDKDirectoryNames(self.reader)
        self.failed=False
        self.closed=False
        self.active=False
        self.completed=0
        self.before=None
        self.after=None
        self.cache=None
        self.close_report=None
        self.input_manifest=None
        self.capture_original_pin=None
        self.capture_qualification_pin=None
        self.capture_primary=None
        self.capture_directory_metadata=None
        self.gnu_summary=None
        self.gnu_consumer_pin=None
        self.elf_reuse=None
        try:
            self._admit(input_pin)
        except BaseException as error:
            self._failure_cleanup(error)
            raise

    def _admit(self,input_pin):
        self.reader.tick()
        pin3(input_pin,PREP/'runtime-inputs.json',65536)
        raw,self.input_manifest=self.reader.read(input_pin)
        inputs=parse(raw)
        require(type(inputs) is dict and set(inputs)=={'schema','capture','gnu'} and
                inputs['schema']=='pinkha-journal68-sdk838-gnu8-runtime-inputs-v2',
                'closed independent future actual prerequisite pins')
        capture=inputs['capture']
        require(type(capture) is dict and set(capture)=={'originalTool','expectedOriginal','qualification'},
                'closed current838 original capture inputs')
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
        self.capture_directory_metadata=list(pointer['capture']['directoryMetadata11'])
        consumer_raw,self.gnu_consumer_pin=self.reader.fixed('GNU_CONSUMER')
        self.gnu_module=load_library(consumer_raw,PINS['GNU_CONSUMER']['path'],
                                     'pinkha_journal_exact_gnu8_consumer')
        # Deliberate pinned internal-function integration: do not construct a
        # second Reader or add a second64MiB allowance. This same Reader.fixed
        # supplies the exact six GNU8 PINS and owns every proof/control read.
        require(set(self.gnu_module.SOURCE_ROLE_KEYS.values())==
                {'GNU_PACKET','GNU_CORE','GNU_PARENT','GNU_SUPERVISOR','GNU_RETAINED','GNU_TRANSITION'} and
                all(PINS[key]==self.gnu_module.PINS[key]
                    for key in self.gnu_module.SOURCE_ROLE_KEYS.values()),
                'same exact six GNU8 source roles in the single Reader union')
        require(all(row is None for row in self.reader._core_owners),
                'the first registered core must be the restored GNU ledger')
        (self.gnu_summary,self.gnu,self.core,self.gnu_packet,self.gnu_retained,
         self.gnu_input_ledger,self.gnu_supervisor)=self.gnu_module._qualify_gnu8(
             self.reader,inputs['gnu'])
        require(self.reader._core_owners[0] is not None and
                self.reader._core_owners[0][0] is self.gnu_input_ledger and
                all(row is None for row in self.reader._core_owners[1:]),
                'one permanent restored GNU ledger in slot0 after temporary audit retirement')
        for row in self.gnu['inputLedger']['files']:
            if row['path'] in self.public:
                expected=self.public[row['path']]
                require(all(row[k]==expected[k] for k in ('bytes','sha256','metadata11')),
                        'overlapping GNU/public witnesses agree in all current fields')
        self.permitted_runtime,self.elf_reuse=runtime_elf_names(
            self.reader,self.gnu,self.core,self.gnu_summary['observation'],self.gnu_retained)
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
                                ('/usr/lib64',True),(self.core.GCC_PROGRAM_ROOT,True),
                                ('/etc/ld.so.cache',False)):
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
        require(not self.closed,'current prerequisite owner remains open for its audits')
        require(self.reader.meta(CAPTURE_OUTPUT,True)==self.capture_directory_metadata,
                'same final capture directory full11 before current input audit')
        for row in self.public.values():
            self.reader.tick()
            require(self.reader.meta(row['path'])==row['metadata11'],
                    'same full11 current captured file '+row['path'])
        for path,meta in self.namespaces.items():
            self.reader.tick()
            require(self.reader.meta(path,True)==meta,'same full11 captured namespace '+path)
        sdk=audit_sdk(self.reader,self.packet,self.sdk,self.scanner)
        self.gnu_module.owned_directories(self.reader,self.gnu_summary['ownedDirectories'])
        gnu=self.gnu_module.audit_gnu(self.reader,self.gnu['inputLedger'],self.core,
                                      self.gnu_packet,self.gnu_retained,self.gnu_input_ledger)
        require(self.reader.meta(CAPTURE_OUTPUT,True)==self.capture_directory_metadata,
                'same final capture directory full11 after current input audit')
        return {'captureDirectoryMetadata11':list(self.capture_directory_metadata),
                'capturedFiles':2931,'capturedNamespaces':701,'sdk':sdk,'gnu':gnu,
                'payloadBytesRehashed':0,'complete':True}

    def _failure_cleanup(self,error):
        self.failed=True
        report=self.close()
        if not report['allClosed']:
            failure=RuntimeError('journal prerequisites: unresolved combined custody: '+
                                 canonical(report).decode('ascii'))
            failure.journal_prerequisite_custody=report
            raise failure from error

    @property
    def input_pins(self):
        return copy.deepcopy(self.reader.pins)

    @property
    def needs_after(self):
        return self.active

    def verify_before(self):
        require(not self.closed and not self.active and self.completed==0 and not self.failed,
                'one complete fresh current838/GNU8 prerequisite/cache pair')
        try:
            public=self._audit_public()
            controls=self.reader.audit()
            cache=self.cache.verify_before()
            self.active=True
            self.before={'phase':'before','public':public,'controls':controls,'cache':cache}
            return copy.deepcopy(self.before)
        except BaseException as error:
            self._failure_cleanup(error)
            raise

    def verify_after(self):
        require(not self.closed and self.active and self.completed==0,
                'one required bounded final current838/GNU8/cache pair')
        error=None
        public=controls=cache=None
        try:
            public=self._audit_public()
        except BaseException as exc:
            error=exc
        try:
            controls=self.reader.audit()
        except BaseException as exc:
            if error is None:
                error=exc
        try:
            # Attempt the original after-pass even after another final audit
            # refuses. The same Reader checkpoint and caller deadline remain;
            # a failed checkpoint may itself refuse this required attempt.
            cache=self.cache.verify_after()
        except BaseException as exc:
            if error is None:
                error=exc
        self.active=False
        self.after={'phase':'after','public':public,'controls':controls,'cache':cache}
        if error is not None:
            self._failure_cleanup(error)
            raise error
        self.completed=1
        return copy.deepcopy(self.after)

    def audit_controls(self):
        try:
            require(not self.closed,'no whole-control audit after prerequisite close')
            return self.reader.audit()
        except BaseException as error:
            self._failure_cleanup(error)
            raise

    def close(self):
        """Mandatory bounded cleanup, after the last audit; never an after-pass."""
        self.closed=True
        scanner=reader=None
        errors=[]
        try:
            try:
                scanner=self.scanner.close()
            except BaseException as error:
                self.failed=True
                errors.append('SDK scanner cleanup: '+type(error).__name__+': '+str(error)[:256])
        finally:
            try:
                reader=self.reader.close()
            except BaseException as error:
                self.failed=True
                errors.append('shared Reader cleanup: '+type(error).__name__+': '+str(error)[:256])
        if scanner is None:
            scanner=self.scanner.summary()
        if reader is None:
            try:
                reader=self.reader.custody()
            except BaseException as error:
                self.failed=True
                errors.append('shared Reader custody: '+type(error).__name__+': '+str(error)[:256])
                reader={'allClosed':False,'failed':True,'custodyUnavailable':True}
        cache=None
        if self.cache is not None:
            try:
                cache=self.cache.summary()
            except BaseException as error:
                self.failed=True
                errors.append('cache pair summary: '+type(error).__name__+': '+str(error)[:256])
        all_closed=not errors and scanner['allClosed'] and reader['allClosed']
        cache_complete=cache is not None and cache['completedPairs']==1 and not cache['failed'] and \
                       not cache['beforeAwaitingAfter']
        if not all_closed or reader['failed'] or self.active or self.completed!=1 or not cache_complete:
            self.failed=True
        self.close_report={
            'schema':'pinkha-journal68-sdk838-gnu8-prerequisites-close-v1',
            'closed':True,'allClosed':all_closed,'failed':self.failed,
            'readerDescriptorCustody':reader,'sdkIteratorCustody':scanner,
            'completedPairs':self.completed,'awaitingAfter':self.active,
            'cachePairComplete':cache_complete,'closeErrors':errors,
            'runtimeOrTestAcceptance':False}
        return copy.deepcopy(self.close_report)

    def summary(self):
        custody=self.reader.custody()
        scanner=self.scanner.summary()
        cache=self.cache.summary() if self.cache else None
        failed=self.failed or custody['failed'] or not custody['allClosed'] or not scanner['allClosed']
        complete=(self.completed==1 and not failed and self.closed and custody['closed'] and
                  self.close_report is not None and self.close_report['allClosed'] and
                  self.close_report['cachePairComplete'])
        return {'schema':'pinkha-journal68-sdk838-gnu8-prerequisite-reuse-v3',
            'status':'PAIRED_CURRENT_INPUT_AND_CACHE_METADATA_COMPLETE' if complete else 'UNQUALIFIED',
            'inputManifest':copy.deepcopy(self.input_manifest),
            'captureOriginal':copy.deepcopy(self.capture_original_pin),
            'capturePrimary':copy.deepcopy(self.capture_primary),
            'captureDirectoryMetadata11':copy.deepcopy(self.capture_directory_metadata),
            'captureRootQualification':copy.deepcopy(self.capture_qualification_pin),
            'gnu':copy.deepcopy(self.gnu_summary),'gnuConsumer':copy.deepcopy(self.gnu_consumer_pin),
            'elfRangeReuse':copy.deepcopy(self.elf_reuse),
            'before':copy.deepcopy(self.before),'after':copy.deepcopy(self.after),
            'completedPairs':self.completed,'failed':failed,'awaitingAfter':self.active,
            'closed':self.closed,'closeReport':copy.deepcopy(self.close_report),
            'readerDescriptorCustody':custody,'sdkIteratorCustody':scanner,'cache':cache,
            'controlReadBytes':self.reader.read_bytes,'controlReadLimitBytes':READ_LIMIT,
            'sourcePayloadBytesRehashed':0,'cachePayloadBytesRead':0,
            'children':0,'writes':0,'runtimeOrTestAcceptance':False}
