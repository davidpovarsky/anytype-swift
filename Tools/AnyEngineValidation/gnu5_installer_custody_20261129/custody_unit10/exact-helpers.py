def need(value,message):
    if not value:
        raise RuntimeError(message)

def check_time():
    need(time.monotonic() < DEADLINE,"finite installation deadline")

def close_error(label,error):
    if len(CLOSE_ERRORS)<48:
        CLOSE_ERRORS.append(label+": "+type(error).__name__+": "+str(error)[:256])

def custody():
    held=list(FDS.values())+([] if ORPHAN is None else [ORPHAN])
    return {"ownedDescriptors":len(held),"ownedScanners":int(SCANNER is not None),
            "uncertainDescriptors":[{"fd":r["fd"],"path":r["path"]}
                for r in held if r["uncertainClose"]],
            "uncertainScannerClose":SCANNER is not None and SCANNER["uncertainClose"],
            "closeErrors":list(CLOSE_ERRORS),
            "allClosed":not FDS and ORPHAN is None and SCANNER is None and not CLOSE_ERRORS}

def own_open(path,flags,mode=0o600,dir_fd=None):
    global ORPHAN
    check_time()
    need(ORPHAN is None and
         len(FDS)+int(SCANNER is not None)<48,"bounded live owned handles")
    entry={"fd":None,"path":str(path),"uncertainClose":False}
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        ORPHAN=entry
        try:
            fd=os.open(path,flags|os.O_CLOEXEC,mode,dir_fd=dir_fd)
        except BaseException:
            ORPHAN=None
            raise
        entry["fd"]=fd
        try:
            FDS[fd]=entry
        except BaseException:
            entry["uncertainClose"]=True
            try:
                os.close(fd)
            except BaseException as error:
                close_error("registration cleanup",error)
            else:
                ORPHAN=None
            raise
        ORPHAN=None
        return fd
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def close(fd):
    if fd is None:
        return
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        need(fd in FDS,"only close a registered owned descriptor")
        row=FDS[fd]
        need(not row["uncertainClose"],"never retry an uncertain numeric descriptor")
        row["uncertainClose"]=True
        try:
            os.close(fd)
        except BaseException as error:
            close_error("owned descriptor",error)
            raise
        else:
            del FDS[fd]
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def close_scanner():
    global SCANNER
    if SCANNER is None:
        return
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        need(not SCANNER["uncertainClose"],"never retry uncertain iterator closure")
        SCANNER["uncertainClose"]=True
        try:
            SCANNER["iterator"].close()
        except BaseException as error:
            close_error("owned scanner",error)
            raise
        else:
            SCANNER=None
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def cleanup():
    if SCANNER is not None and not SCANNER["uncertainClose"]:
        try:
            close_scanner()
        except BaseException as error:
            if SCANNER is None or not SCANNER["uncertainClose"]:
                close_error("scanner cleanup bookkeeping",error)
    for fd in tuple(FDS):
        if FDS[fd]["uncertainClose"]:
            continue
        try:
            close(fd)
        except BaseException as error:
            if fd not in FDS or not FDS[fd]["uncertainClose"]:
                close_error("descriptor cleanup bookkeeping",error)

def preserve_inherited_limits():
    specs=(("AS",resource.RLIMIT_AS,268435456,268435456),
           ("CPU",resource.RLIMIT_CPU,15,18),
           ("NOFILE",resource.RLIMIT_NOFILE,64,64),
           ("FSIZE",resource.RLIMIT_FSIZE,262144,262144),
           ("CORE",resource.RLIMIT_CORE,0,0))
    for name,kind,soft_cap,hard_cap in specs:
        before=resource.getrlimit(kind)
        need(all(type(v) is int and (v>=0 or v==resource.RLIM_INFINITY)
                 for v in before),"recognized inherited limit pair")
        hard=hard_cap if before[1]==resource.RLIM_INFINITY else min(before[1],hard_cap)
        soft=min(soft_cap,hard) if before[0]==resource.RLIM_INFINITY else min(before[0],soft_cap,hard)
        LIMIT_OBSERVATIONS.append({"name":name,"softCeiling":soft_cap,"hardCeiling":hard_cap,
            "before":[str(v) for v in before],"requested":[str(soft),str(hard)],"applied":None})
    for (_name,kind,_soft,_hard),row in zip(specs,LIMIT_OBSERVATIONS):
        pair=tuple(int(v) for v in row["requested"])
        resource.setrlimit(kind,pair)
        actual=resource.getrlimit(kind)
        row["applied"]=[str(v) for v in actual]
        need(actual==pair,"exact applied non-raising resource pair")

def names(fd):
    global SCANNER
    check_time()
    need(SCANNER is None and ORPHAN is None and len(FDS)<48,
         "one scanner within unchanged owned-handle bound")
    entry={"iterator":None,"uncertainClose":False}
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        SCANNER=entry
        try:
            entry["iterator"]=os.scandir(fd)
        except BaseException:
            SCANNER=None
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)
    found=[]
    try:
        for item in entry["iterator"]:
            check_time()
            need(len(found)<6,"six-name bound before append")
            found.append(item.name)
    finally:
        close_scanner()
    return sorted(found)

