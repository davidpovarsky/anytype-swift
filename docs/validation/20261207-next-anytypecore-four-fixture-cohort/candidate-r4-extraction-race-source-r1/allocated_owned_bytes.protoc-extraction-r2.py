def allocated_owned_bytes():
    # Only one retained live original Xcode child may retire known generated
    # nodes. Source, input, foreign and closed trees keep strict lstat behavior.
    import errno
    volatile = WORK/"cache/derived-data/Build/Intermediates.noindex"
    module_cache = WORK/"cache/swift-modules"
    derived_module_cache = WORK/"cache/derived-data/ModuleCache.noindex"
    protoc_extract = WORK/"cache/source-packages/artifacts/extract/swift-protobuf/protoc"
    active = [(label,p) for label,p in children
              if id(p) not in retired_popen_identities and p.returncode is None]
    native = active[0][1] if (not finalizing and r.get("nativeDispatched") is True
                             and len(active)==1 and active[0][0]=="original-native40") else None
    resolver = active[0][1] if (not finalizing and r.get("resolveDispatched") is True
                               and r.get("resolveExit") is None and len(active)==1
                               and active[0][0]=="original-resolve") else None
    live = native if native is not None else resolver
    live_label = active[0][0] if live is not None else None
    inspected = 0
    samples = []
    races = r.setdefault("generatedCacheBudgetRaces",[])
    for sweep in range(2 if live is not None else 1):
        total = 0; seen = set(); raced = 0
        for root in [control,WORK]:
            if not os.path.lexists(root):
                assert live is None, "A live original build root disappeared"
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
                        # SwiftPM retires only its UUID extraction workspace while
                        # this retained original resolver is alive. Permanent
                        # artifacts, checkouts, pins and post-resolve trees stay strict.
                        extract_parts = (p.relative_to(protoc_extract).parts
                                         if resolver is not None and p.is_relative_to(protoc_extract) else ())
                        resolver_extract = (len(extract_parts)>=1
                            and re.fullmatch(r"[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}",
                                             extract_parts[0]) is not None)
                        if resolver_extract:
                            if (missing.errno!=errno.ENOENT or finalizing
                                    or id(resolver) in retired_popen_identities
                                    or resolver.returncode is not None
                                    or not (p==P(directory) or (p.parent==P(directory) and p.name in fs))):
                                raise
                            owner=json.loads(regular(WORK/".anytypecore-cohort40-owner.json"))
                            assert (owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
                                    and owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"])
                            extraction_root=protoc_extract/extract_parts[0]
                            retired_ancestors=[]
                            ancestor=p.parent
                            while True:
                                try:
                                    parent_stat=ancestor.lstat()
                                except FileNotFoundError as retired:
                                    if (retired.errno!=errno.ENOENT
                                            or not ancestor.is_relative_to(extraction_root)):
                                        raise
                                    retired_ancestors.append(str(ancestor))
                                else:
                                    assert (stat.S_ISDIR(parent_stat.st_mode) and parent_stat.st_uid==501
                                            and not ancestor.is_symlink() and ancestor.resolve()==ancestor)
                                if ancestor==WORK: break
                                assert WORK in ancestor.parents
                                ancestor=ancestor.parent
                            assert len(races)<256, "Finite generated-cache race evidence bound"
                            event={"path":str(p),"at":now(),"sweep":sweep,
                                   "childLabel":live_label,"observedErrno":missing.errno,
                                   "originalInputsExcluded":True,"missingOnImmediateReread":None,
                                   "generatedScope":"swiftpm-protoc-uuid-extraction",
                                   "extractionRoot":str(extraction_root),
                                   "retiredTemporaryAncestors":retired_ancestors,
                                   "sampledWalkEntryKind":"directory" if p==P(directory) else "file",
                                   "prunedRetiredWalkDirectory":False}
                            races.append(event); raced += 1
                            try:
                                st=p.lstat()
                            except FileNotFoundError as again:
                                if again.errno!=errno.ENOENT: raise
                                event["missingOnImmediateReread"]=True
                                if p==P(directory) or retired_ancestors:
                                    # A retired directory cannot contribute later
                                    # siblings from the stale walk enumeration.
                                    ds[:]=[]
                                    event["prunedRetiredWalkDirectory"]=True
                                    break
                                continue
                            event["missingOnImmediateReread"]=False
                            assert st.st_uid==501 and not p.is_symlink() and p.resolve()==p
                            assert stat.S_ISDIR(st.st_mode) if p==P(directory) else stat.S_ISREG(st.st_mode)
                            # A reappearing node must have a wholly present, owned
                            # ordinary ancestry; retirement permission is not reused.
                            ancestor=p.parent
                            while True:
                                parent_stat=ancestor.lstat()
                                assert (stat.S_ISDIR(parent_stat.st_mode) and parent_stat.st_uid==501
                                        and not ancestor.is_symlink() and ancestor.resolve()==ancestor)
                                if ancestor==WORK: break
                                assert WORK in ancestor.parents
                                ancestor=ancestor.parent
                            key=(st.st_dev,st.st_ino)
                            if key not in seen:
                                total+=st.st_blocks*512; seen.add(key)
                            if p==P(directory) or retired_ancestors:
                                ds[:]=[]
                                event["prunedRetiredWalkDirectory"]=True
                                break
                            continue
                        # Permission follows the retained process object, never a
                        # read-back PID. Both validated Xcode phases may retire this
                        # exact two-level module-cache lock, never cache content.
                        module_lock = (live is not None
                            and p.is_relative_to(module_cache)
                            and len(p.relative_to(module_cache).parts)==2
                            and re.fullmatch(r"[A-Z0-9]{1,64}",p.parent.name) is not None
                            and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,223}\.pcm\.lock",p.name) is not None)
                        # The actual native build may rename only this generated
                        # two-level PCM temporary leaf. Permanent PCM content and
                        # resolver/other phases retain their original strictness.
                        native_pcm_tmp = (native is not None
                            and p.is_relative_to(derived_module_cache)
                            and len(p.relative_to(derived_module_cache).parts)==2
                            and re.fullmatch(r"[A-Z0-9]{1,64}",p.parent.name) is not None
                            and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.+-]{0,223}\.pcm\.tmp",p.name) is not None)
                        native_intermediate = native is not None and p.is_relative_to(volatile)
                        if (missing.errno!=errno.ENOENT or live is None or finalizing
                                or id(live) in retired_popen_identities
                                or live.returncode is not None
                                or p.parent!=P(directory) or p.name not in fs
                                or not (native_intermediate or module_lock or native_pcm_tmp)):
                            raise
                        owner=json.loads(regular(WORK/".anytypecore-cohort40-owner.json"))
                        assert (owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
                                and owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"])
                        # Every ancestor remains an owned ordinary directory.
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
                               "childLabel":live_label,"observedErrno":missing.errno,
                               "originalInputsExcluded":True,"missingOnImmediateReread":None,
                               "generatedScope":("derived-module-pcm-temporary" if native_pcm_tmp
                                                 else "swift-module-lock" if module_lock else "build-intermediate")}
                        races.append(event); raced += 1
                        try:
                            st=p.lstat()
                        except FileNotFoundError as again:
                            if again.errno!=errno.ENOENT: raise
                            event["missingOnImmediateReread"]=True
                            continue
                        event["missingOnImmediateReread"]=False
                        assert st.st_uid==501 and (stat.S_ISREG(st.st_mode) or (not native_pcm_tmp and stat.S_ISLNK(st.st_mode)))
                    key=(st.st_dev,st.st_ino)
                    if key not in seen:
                        total+=st.st_blocks*512; seen.add(key)
        samples.append({"sweep":sweep,"allocatedBytes":total,"racedEntries":raced})
        if not raced: break
    # Re-enumerate once after a race and retain the larger sample. This remains
    # a bounded live usage observation, never an exact in-flight snapshot.
    result=max(row["allocatedBytes"] for row in samples)
    r["allocatedOwnedSampling"]={"samples":samples,"inspectedNodes":inspected,
        "largestObservedAllocatedBytes":result,"atomicSnapshot":False,
        "strictWhenNoLiveOriginalBuild":live is None,"recordedRaces":len(races),
        "liveOriginalCommand":live_label}
    return result
