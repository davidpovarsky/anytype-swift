def allocated_owned_bytes():
    total=count=0; seen=set()
    for root in [control,WORK]:
        if not os.path.lexists(root): continue
        assert root.is_dir() and not root.is_symlink() and root.resolve()==root
        for directory,ds,fs in os.walk(root,followlinks=False):
            for p in [P(directory),*[P(directory)/n for n in fs],
                      *[P(directory)/n for n in ds if (P(directory)/n).is_symlink()]]:
                count+=1
                assert count<=150000, "Private input/cache/output node bound"
                st=p.lstat(); key=(st.st_dev,st.st_ino)
                if key not in seen:
                    total+=st.st_blocks*512; seen.add(key)
    return total
