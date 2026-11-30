import os,sys,stat,hashlib,signal
p=sys.argv[1];n=int(sys.argv[2]);h=sys.argv[3]
assert sys.flags.isolated==1 and sys.dont_write_bytecode and 0<n<=131072
assert p=='/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1/journal_boundary.py'
def ident(s):
 return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def require(value,message):
    if not value:
        raise RuntimeError('journal68 boundary bootstrap: '+message)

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
        failure = RuntimeError('journal68 boundary bootstrap: descriptor cleanup failed; '
                               'descriptor/uncertain/error records ' +
                               repr(LOADER_CUSTODY['records']))
        failure.gnu_loader_custody = LOADER_CUSTODY
        raise failure from first_error

try:
 d=loader_acquire('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
 for part in p.split('/')[1:-1]:
  q=loader_acquire(part,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,parent=d);loader_cleanup(keep=q);d=q
 f=loader_acquire(p.rsplit('/',1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,parent=d)
 try:
  m=ident(os.fstat(f));assert m[2:7]==[33152,0,0,1,n]
  a=[];total=0
  while True:
   b=os.read(f,min(65536,n+1-total))
   if not b: break
   total+=len(b);assert total<=n;a.append(b)
  raw=b''.join(a)
  assert len(raw)==n and hashlib.sha256(raw).hexdigest()==h and ident(os.fstat(f))==m
  assert ident(os.stat(p.rsplit('/',1)[1],dir_fd=d,follow_symlinks=False))==m
 finally: loader_cleanup(keep=d)
finally: loader_cleanup()
assert not LOADER_CUSTODY['failed'] and all(r[0] is None for r in LOADER_CUSTODY['records'])
sys.argv=[p,*sys.argv[4:]]
exec(compile(raw,p,'exec'),{'__name__':'__main__','__file__':p})
