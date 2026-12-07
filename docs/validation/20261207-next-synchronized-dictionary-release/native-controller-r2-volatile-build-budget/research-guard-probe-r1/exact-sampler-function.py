def allocated_owned_bytes():
    # Only the live original build may retire generated intermediates between
    # directory enumeration and lstat. Immutable and closed trees stay strict.
    import errno
    volatile = WORK/"cache/derived-data/Build/Intermediates.noindex"
    active = [(label,p) for label,p in children
              if id(p) not in retired_popen_identities and p.returncode is None]
    native = active[0][1] if (not finalizing and r.get("nativeDispatched") is True
                             and len(active)==1 and active[0][0]=="original-native10") else None
    inspected = 0
    samples = []
    races = r.setdefault("generatedCacheBudgetRaces",[])
    for sweep in range(2 if native is not None else 1):
        total = 0; seen = set(); raced = 0
        for root in [control,WORK]:
            if not os.path.lexists(root):
                assert native is None, "A live original build root disappeared"
                continue
            assert root.is_dir() and not root.is_symlink() and root.resolve()==root
            for directory,ds,fs in os.walk(root,followlinks=False):
                for p in [P(directory),*[P(directory)/n for n in fs],
                          *[P(directory)/n for n in ds if (P(directory)/n).is_symlink()]]:
                    remaining()
                    inspected += 1
                    assert inspected<=150000, "Private input/cache/output node bound"
                    try:
                        st = p.lstat()
                    except FileNotFoundError as missing:
                        # The retained process object, never a read-back numeric PID,
                        # bounds this exception to the current original build.
                        if (missing.errno!=errno.ENOENT or native is None or finalizing
                                or id(native) in retired_popen_identities
                                or native.returncode is not None
                                or p.parent!=P(directory) or p.name not in fs
                                or not p.is_relative_to(volatile)):
                            raise
                        owner=json.loads(regular(WORK/".synchronized-dictionary-owner.json"))
                        assert (owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
                                and owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"])
                        # Every ancestor is still the exact owned, ordinary directory.
                        ancestor=p.parent
                        while True:
                            parent_stat=ancestor.lstat()
                            assert (stat.S_ISDIR(parent_stat.st_mode) and parent_stat.st_uid==501
                                    and not ancestor.is_symlink() and ancestor.resolve()==ancestor)
                            if ancestor==WORK: break
                            assert WORK in ancestor.parents
                            ancestor=ancestor.parent
                        assert len(races)<256, "Finite generated-cache race evidence bound"
                        event={"path":str(p),"at":now(),"sweep":sweep,
                               "childLabel":"original-native10","observedErrno":missing.errno,
                               "originalInputsExcluded":True,"missingOnImmediateReread":None}
                        races.append(event); raced += 1
                        try:
                            st=p.lstat()
                        except FileNotFoundError as again:
                            if again.errno!=errno.ENOENT: raise
                            event["missingOnImmediateReread"]=True
                            continue
                        event["missingOnImmediateReread"]=False
                        assert st.st_uid==501 and (stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode))
                    key=(st.st_dev,st.st_ino)
                    if key not in seen:
                        total+=st.st_blocks*512; seen.add(key)
        samples.append({"sweep":sweep,"allocatedBytes":total,"racedEntries":raced})
        if not raced: break
    # A second bounded enumeration observes replacements; retain the larger
    # sample and never describe an in-flight directory walk as an exact snapshot.
    result=max(row["allocatedBytes"] for row in samples)
    r["allocatedOwnedSampling"]={"samples":samples,"inspectedNodes":inspected,
        "largestObservedAllocatedBytes":result,"atomicSnapshot":False,
        "strictWhenNoLiveOriginalBuild":native is None,"recordedRaces":len(races)}
    return result
