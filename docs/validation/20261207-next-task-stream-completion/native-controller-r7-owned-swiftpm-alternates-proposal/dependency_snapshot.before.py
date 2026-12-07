def dependency_snapshot(label):
    previous=json.loads(exact_input("original-dependency-manifest.json","a923380033cf801c9b66fecab0c4f13e1ee34e22f432d0430c01bf7c8736da40"))
    checkout_root=WORK/"cache/scratch/checkouts"
    assert checkout_root.is_dir() and not checkout_root.is_symlink()
    assert {p.name for p in checkout_root.iterdir()}==set(previous)
    result={}
    for name,original in sorted(previous.items()):
        root=checkout_root/name
        assert root.is_dir() and not root.is_symlink() and root.resolve()==root
        assert (root/".git").is_dir() and not (root/".git").is_symlink()
        assert not os.path.lexists(root/".git/objects/info/alternates")
        git=["/usr/bin/env","GIT_ALLOW_PROTOCOL=","GIT_NO_LAZY_FETCH=1","/usr/bin/git","-c","protocol.allow=never","-c","core.fsmonitor=false","-c","gc.auto=0","-C",str(root)]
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
                      "fileCount":len(rows),"gitReadNetworkDenied":True}
    assert sum(x["fileCount"] for x in result.values())==1067
    put(phase/(label+"-dependencies.json"),result)
    return result

