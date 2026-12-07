def dependency_snapshot(label):
    previous=json.loads(exact_input("original-dependency-manifest.json","a923380033cf801c9b66fecab0c4f13e1ee34e22f432d0430c01bf7c8736da40"))
    original_lock=json.loads(exact_input("original-Package.resolved","8f47affd0c0481dd482300ccb21a63430b804601556215eab1ef22d8b2d2e5ba"))
    pins={pin["identity"]:pin for pin in original_lock["pins"]}
    assert len(pins)==len(original_lock["pins"]) and set(pins)==set(previous)
    cache_names={"swift-async-algorithms":"swift-async-algorithms-c3a8d752",
                 "swift-collections":"swift-collections-9a58d5cf"}
    assert set(cache_names)==set(previous)
    for name,pin in pins.items():
        assert pin["kind"]=="remoteSourceControl" and pin["state"]["revision"]==previous[name]["head"]
    owner=json.loads(regular(WORK/".task-stream-owner.json"))
    assert owner["agent_id"]==AGENT and owner["conversation_id"]==CONVERSATION
    assert owner["attempt"]==spec["attempt"] and owner["source"]==spec["source"]
    assert owner["cacheReuseSafe"] is False
    checkout_root=WORK/"cache/scratch/checkouts"
    assert checkout_root.is_dir() and not checkout_root.is_symlink()
    assert {p.name for p in checkout_root.iterdir()}==set(previous)
    result={}
    for name,original in sorted(previous.items()):
        root=checkout_root/name
        assert root.is_dir() and not root.is_symlink() and root.resolve()==root
        assert (root/".git").is_dir() and not (root/".git").is_symlink()
        git=["/usr/bin/env","GIT_ALLOW_PROTOCOL=","GIT_NO_LAZY_FETCH=1","/usr/bin/git","-c","protocol.allow=never","-c","core.fsmonitor=false","-c","gc.auto=0","-C",str(root)]
        alternate=root/".git/objects/info/alternates"
        private_objects=None
        if os.path.lexists(alternate):
            # SwiftPM's original local clone borrows this dependency's objects
            # from its own scratch mirror. No foreign or recursive alternate.
            repository=WORK/"cache/scratch/repositories"/cache_names[name]
            cached_repository=WORK/"cache/repositories/repositories"/cache_names[name]
            objects=repository/"objects"
            directories={}
            for path in [WORK,WORK/"cache",WORK/"cache/scratch",checkout_root,root,
                         root/".git",root/".git/objects",root/".git/objects/info",
                         WORK/"cache/scratch/repositories",repository,objects,
                         objects/"info",objects/"pack",WORK/"cache/repositories",
                         WORK/"cache/repositories/repositories",cached_repository,
                         cached_repository/"objects",cached_repository/"objects/info",
                         cached_repository/"objects/pack"]:
                st=path.lstat()
                assert stat.S_ISDIR(st.st_mode) and not path.is_symlink() and path.resolve()==path
                assert st.st_uid==501 and stat.S_IMODE(st.st_mode)&0o500==0o500
                assert not stat.S_IMODE(st.st_mode)&0o7022
                directories[str(path)]={"type":"directory","mode":stat.S_IMODE(st.st_mode),
                    "uid":st.st_uid,"gid":st.st_gid,"canonical":str(path.resolve())}
                assert stable_identity(path.lstat())==stable_identity(st)
            assert not os.path.lexists(root/".git/commondir")
            assert not os.path.lexists(objects/"info/alternates")
            assert not os.path.lexists(cached_repository/"objects/info/alternates")
            bindings={}
            for role,path in [("alternate",alternate),("checkoutConfig",root/".git/config"),
                              ("bareConfig",repository/"config"),("cacheConfig",cached_repository/"config")]:
                st=path.lstat(); raw=regular(path,64*1024)
                assert path.resolve()==path and stable_identity(path.lstat())==stable_identity(st)
                assert stat.S_IMODE(st.st_mode)&0o400 and not stat.S_IMODE(st.st_mode)&0o7022
                if role=="alternate":
                    assert raw==(str(objects)+"\n").encode("utf-8"), "Only the exact own single objects target"
                bindings[role]={"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
                    "mode":stat.S_IMODE(st.st_mode),"uid":st.st_uid,"gid":st.st_gid,
                    "mtime_ns":st.st_mtime_ns}
            checkout_origin=run(git+["config","--local","--get-all","remote.origin.url"])
            assert checkout_origin==str(repository)
            assert run(git+["rev-parse","--is-bare-repository"])=="false"
            repositories={}
            for role,path in [("scratch",repository),("cache",cached_repository)]:
                bare_git=git[:-1]+[str(path)]
                assert run(bare_git+["rev-parse","--is-bare-repository"])=="true"
                origin=run(bare_git+["config","--local","--get-all","remote.origin.url"])
                assert origin==pins[name]["location"]
                pinned_tree=run(bare_git+["rev-parse",original["head"]+"^{tree}"])
                assert pinned_tree==original["tree"]
                repositories[role]={"path":str(path),"origin":origin,"bare":True,
                                    "pinnedRevision":original["head"],"pinnedTree":pinned_tree}
            private_objects={"alternateLiteral":str(objects)+"\n","canonicalObjects":str(objects.resolve()),
                "checkoutOrigin":checkout_origin,"directories":directories,"bindings":bindings,
                "repositories":repositories,"nestedAlternatesAbsent":True,
                "workspaceOwnerBound":True,"gitReadNetworkDenied":True}
        head=run(git+["rev-parse","HEAD"]); tree_id=run(git+["rev-parse","HEAD^{tree}"])
        status=run(git+["status","--porcelain=v1","--untracked-files=all"])
        assert head==original["head"] and tree_id==original["tree"] and status==""
        row,out,err=command(label+"-"+name+"-git-tree",git+["ls-tree","-rz","--full-tree","HEAD"],30)
        assert row["exit"]==0
        tracked={}
        for line in out.read_bytes().split(b"\0"):
            if not line: continue
            descriptor,path_bytes=line.split(b"\t",1)
            mode,kind,blob=descriptor.decode("ascii").split(" ")
            path=path_bytes.decode("utf-8")
            assert path not in tracked and not path.startswith("/") and ".." not in P(path).parts
            assert kind=="blob" and mode in ("100644","100755","120000"), "Unreviewed dependency node type"
            tracked[path]={"mode":mode,"gitBlob":blob}
        actual=tree(root,exclude_git=True)
        files={n:v for n,v in actual.items() if v["type"]!="directory"}
        assert set(files)==set(tracked)==set(original["files"])
        rows={}
        for relative,binding in tracked.items():
            p=root/relative; current=files[relative]
            if binding["mode"]=="120000":
                assert current["type"]=="symlink"
                target=os.readlink(p).encode("utf-8")
                blob_hash=hashlib.sha1(b"blob "+str(len(target)).encode()+b"\0"+target).hexdigest()
                assert p.resolve().is_relative_to(root) and p.resolve().is_file()
                historical_sha=sha(p)
            else:
                assert current["type"]=="file" and not p.is_symlink()
                expected_executable=binding["mode"]=="100755"
                assert bool(current["mode"] & 0o111)==expected_executable
                assert current["mode"] & 0o400 and not current["mode"] & 0o7000
                # SwiftPM may make original Git files read-only (0444/0555).
                # Preserve the observed POSIX mode in the full before/after witness;
                # no checkout mode is normalized or changed.
                h=hashlib.sha1(b"blob "+str(current["size"]).encode()+b"\0")
                with p.open("rb") as handle:
                    for data in iter(lambda:handle.read(MIB),b""): remaining(); h.update(data)
                blob_hash=h.hexdigest(); historical_sha=current["sha256"]
            assert blob_hash==binding["gitBlob"]
            assert historical_sha==original["files"][relative]
            rows[relative]={**binding,**current,"historicalResolvedContentSHA256":historical_sha}
        result[name]={"head":head,"tree":tree_id,"status":status,"files":rows,
                      "fileCount":len(rows),"gitReadNetworkDenied":True,
                      "privateObjectsProvenance":private_objects}
    assert sum(x["fileCount"] for x in result.values())==1067
    put(phase/(label+"-dependencies.json"),result)
    return result

