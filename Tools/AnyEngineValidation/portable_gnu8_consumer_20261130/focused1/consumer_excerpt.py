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

