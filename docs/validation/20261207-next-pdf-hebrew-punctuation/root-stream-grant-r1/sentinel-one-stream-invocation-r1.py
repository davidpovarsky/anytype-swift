from pathlib import Path
import hashlib,os,sys
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
G=B/'pdf-hebrew-punctuation-root-stream-grant-r1'
checks=[
(G/'root-one-read-only-stream-grant-r1.json','56a14ad7932a00d207d79b219f610377b61e9f24846b89973660c05bc7a30e60'),
(G/'invoke-one-read-only-stream-r1.py','8d124ec829b313a0b09b70a1c85623230e1bb04e7ae8ebbe0a06e21c6b937041'),
(B/'pdf-hebrew-punctuation-root-stream-verifier-r2/verify-original-punctuation-packet-stream-r2.py','b630add157984303f6a35771d7cc2762bf22c6cfd85f0ff21cbb9557940da2f8')]
for p,digest in checks:assert hashlib.sha256(p.read_bytes()).hexdigest()==digest,(str(p),digest)
os.execv(sys.executable,[sys.executable,str(G/'invoke-one-read-only-stream-r1.py')])
