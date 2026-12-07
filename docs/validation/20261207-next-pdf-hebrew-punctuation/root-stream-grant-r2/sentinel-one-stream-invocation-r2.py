from pathlib import Path
import hashlib,os,sys
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
G=B/'pdf-hebrew-punctuation-root-stream-grant-r2'
checks=[
(G/'root-one-read-only-stream-grant-r2.json','07cc876ff5ec83361deb937355ed58043ab3522c7f5b76d03e8cfc65748aa1d3'),
(G/'invoke-one-read-only-stream-r2.py','a92f5d64b1832d1106e89fc49f519062b79691aa5e2fc9bbb166fe2613e8d7bc'),
(B/'pdf-hebrew-punctuation-root-stream-verifier-r3/verify-original-punctuation-packet-stream-r3.py','83be7f384ebdfefacc8ea8449a1d5ad5334734f12af9e7039c0949ea754909ef')]
for p,digest in checks:assert hashlib.sha256(p.read_bytes()).hexdigest()==digest,(str(p),digest)
os.execv(sys.executable,[sys.executable,str(G/'invoke-one-read-only-stream-r2.py')])
