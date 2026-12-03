"""Two independently compiled clients, one native-format file. No app/engine claim."""
import base64, concurrent.futures, hashlib, pathlib, subprocess, sys, tempfile
notebook, pinkha, shared = map(lambda s: pathlib.Path(s).resolve(), sys.argv[1:4])
assert hashlib.sha256(shared.read_bytes()).hexdigest() == 'c741a84129b3f83efb27242913801b194f8be5b1ec9438a64439327ef08d15fc'
def invoke(client, root, action, name, *data):
    return subprocess.run([str(client),str(root),action,name,*[base64.b64encode(x).decode() for x in data]],capture_output=True)
def ok(client, root, action, name, *data):
    p=invoke(client,root,action,name,*data)
    assert p.returncode==0,(p.returncode,p.stderr)
    return base64.b64decode(p.stdout)
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp); name='שיתוף.md'
    original='# שלום\n\n**מודגש**\n- [ ] משימה\n'.encode()
    edited=original+'\nעדכון\n'.encode()
    assert ok(notebook,root,'create',name,original)==original
    assert ok(pinkha,root,'read',name)==original
    assert ok(pinkha,root,'replace',name,original,edited)==edited
    assert ok(notebook,root,'read',name)==edited
    assert (root/name).read_bytes()==edited
    print('PASS A: Notebook probe creates, Pinkha probe edits, Notebook reads same plaintext file')
    name2='reverse.adoc'; first='= התחלה\n\n*בדיקה*\n'.encode(); second=first+b'\nchanged\n'
    assert ok(pinkha,root,'create',name2,first)==first
    assert ok(notebook,root,'read',name2)==first
    assert ok(notebook,root,'replace',name2,first,second)==second
    assert ok(pinkha,root,'read',name2)==second
    print('PASS B: Pinkha probe creates, Notebook probe edits, Pinkha reads same AsciiDoc file')
    def writer(pair):
        client,value=pair
        p=invoke(client,root,'replace',name,edited,value)
        return p.returncode,p.stderr,value
    with concurrent.futures.ThreadPoolExecutor(2) as ex:
        results=list(ex.map(writer,[(notebook,b'notebook edit'),(pinkha,b'pinkha edit')]))
    winners=[r for r in results if r[0]==0]; losers=[r for r in results if r[0]!=0]
    assert len(winners)==len(losers)==1 and b'staleRevision' in losers[0][1]
    assert ok(notebook,root,'read',name)==ok(pinkha,root,'read',name)==winners[0][2]
    print('PASS C: simultaneous edits across different executables do not silently overwrite')
print('3/3 new paired-client controls; shared source hash pinned; native apps and AnySync NOT RUN')
