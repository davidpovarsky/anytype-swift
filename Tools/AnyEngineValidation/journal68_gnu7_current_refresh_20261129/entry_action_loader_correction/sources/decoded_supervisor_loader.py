import hashlib,os,stat,sys,time,signal
p=sys.argv[1]
assert len(sys.argv)==5 and p=="/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation7/gnu_boundary_probe.py"
assert sys.flags.isolated==1 and sys.flags.optimize==0 and sys.dont_write_bytecode
def require(value,message):
    if not value:
        raise RuntimeError('GNU supervisor loader: '+message)

LOADER_SIGNALS = (signal.SIGALRM,signal.SIGTERM,signal.SIGINT)
LOADER_CUSTODY = {'failed':False,'records':[[None,False,None],[None,False,None]]}

def loader_acquire(name,flags,parent=None):
    require(not LOADER_CUSTODY['failed'],'no acquisition after loader custody failure')
    records = LOADER_CUSTODY['records']
    record = records[0] if records[0][0] is None else records[1]
    require(record[0] is None,'bounded two-descriptor supervisor loader')
    record[1] = False
    record[2] = None
    try:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK,LOADER_SIGNALS)
        try:
            record[0] = os.open(name,flags,dir_fd=parent)
            return record[0]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)
    except BaseException:
        LOADER_CUSTODY['failed'] = True
        raise

def loader_cleanup(keep=None):
    first_error = None
    for record in reversed(LOADER_CUSTODY['records']):
        fd = record[0]
        if fd is None or (keep is not None and fd == keep):
            continue
        if record[1]:
            if first_error is None:
                first_error = record[2] or RuntimeError('uncertain loader descriptor is not retried')
            continue
        try:
            previous = signal.pthread_sigmask(signal.SIG_BLOCK,LOADER_SIGNALS)
            try:
                record[1] = True
                os.close(fd)
                record[0] = None
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK,previous)
        except BaseException as error:
            LOADER_CUSTODY['failed'] = True
            if record[2] is None:
                record[2] = error
            if first_error is None:
                first_error = error
    if first_error is not None:
        LOADER_CUSTODY['failed'] = True
        failure = RuntimeError('GNU supervisor loader: descriptor cleanup failed; '
                               'descriptor/uncertain/error records ' +
                               repr(LOADER_CUSTODY['records']))
        failure.gnu_loader_custody = LOADER_CUSTODY
        raise failure from first_error

try:
 d=loader_acquire("/",os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
 for x in p.split("/")[1:-1]:
  n=loader_acquire(x,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,parent=d)
  loader_cleanup(keep=n);d=n
 f=loader_acquire(p.rsplit("/",1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,parent=d)
 try:
  s=os.fstat(f)
  ident=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_uid,v.st_gid,v.st_nlink,v.st_size,v.st_blocks,v.st_atime_ns,v.st_mtime_ns,v.st_ctime_ns)
  assert stat.S_ISREG(s.st_mode) and s.st_uid==s.st_gid==0 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600 and s.st_size==90555
  raw=bytearray()
  while len(raw)<=90555:
   part=os.read(f,min(65536,90556-len(raw)))
   if not part:break
   raw.extend(part)
  assert len(raw)==90555 and hashlib.sha256(raw).hexdigest()=="0468a1573ba13ff0c2324b40f6729df72858a4ef271fd26dabee6a3692cd2a5e"
  assert ident(os.fstat(f))==ident(s)==ident(os.stat(p.rsplit("/",1)[1],dir_fd=d,follow_symlinks=False))
 finally:loader_cleanup(keep=d)
finally:loader_cleanup()
assert not LOADER_CUSTODY['failed'] and all(r[0] is None for r in LOADER_CUSTODY['records'])
sys.argv=sys.argv[1:]
exec(compile(bytes(raw),p,"exec"),{"__name__":"__main__","__file__":p})
