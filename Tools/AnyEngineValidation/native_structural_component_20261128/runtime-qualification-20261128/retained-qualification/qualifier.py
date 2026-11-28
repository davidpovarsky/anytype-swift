import base64,datetime,hashlib,json,os,re,resource,shlex,stat,sys,time
from pathlib import Path
started=time.monotonic();deadline=started+45
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(25,30))
resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456))
resource.setrlimit(resource.RLIMIT_FSIZE,(2097152,2097152))
os.umask(0o077)
ROOT=Path("/var/lib/pinkha-w1-structural-component-20261128-attempt1")
RAM=Path("/run/pinkha-w1-structural-component-20261128-attempt1")
OUT=Path("/var/lib/pinkha-w1-structural-component-20261128-retained-qualification1")
GO=Path("/mnt/development/toolchains/go1.27.4/go")
TARGET="github.com/anyproto/any-sync-sdk/internal/structural"
STDOUT=base64.b64decode("eyJidWlsZHNRdWFsaWZpZWQiOiAyLCAiY2FuZGlkYXRlTWV0aG9kc1Bhc3NlZCI6IDE1LCAiY29tbWFuZHMiOiBbeyJhYnNlbmNlT2JzZXJ2ZWRBdFNlY29uZHMiOiAyLjY2MDUzNzA4MTc3MDU5OSwgImFyZ3YiOiBbIi91c3IvYmluL3B5dGhvbjMiLCAiL3Zhci9saWIvcGlua2hhLXcxLXN0cnVjdHVyYWwtY29tcG9uZW50LTIwMjYxMTI4LWF0dGVtcHQxL3N0cnVjdHVyYWxfYnVpbGRfcmVhZG9ubHkucHkiLCAiL3Zhci9saWIvcGlua2hhLXcxLXN0cnVjdHVyYWwtY29tcG9uZW50LTIwMjYxMTI4LWF0dGVtcHQxIiwgImNhbmRpZGF0ZSJdLCAiY2xlYW51cEVycm9ycyI6IFtdLCAiY3dkIjogIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1hdHRlbXB0MS9jYW5kaWRhdGUiLCAiZXhpdENvZGUiOiAwLCAiZm9yY2VkQ2xlYW51cCI6IGZhbHNlLCAibG9nU0hBMjU2IjogIjZlNzZlZGMwMjhiM2YxMTIyY2YzZWU4NDk0ODlkODA3OTZmNDlkZGZiMzQ2MjQ3ZmQ2Y2U2MjhlZDhjNmJhMDYiLCAibWF4aW11bVJhbUFsbG9jYXRlZEJ5dGVzIjogMTE0NjIyNDY0LCAibWF4aW11bVJhbUVudHJpZXMiOiAyMDg1LCAibWF4aW11bVJvb3RBbGxvY2F0ZWRCeXRlcyI6IDI2NTAxMTIwLCAibWF4aW11bVJvb3RFbnRyaWVzIjogMTYzNywgIm1heGltdW1TYW1wbGVkR3JvdXBSU1NCeXRlcyI6IDEzMzc2MzA3MiwgInBnaWQiOiAxMzk5MTMyLCAicGlkIjogMTM5OTEzMiwgInByb2Nlc3NHcm91cEFic2VudCI6IHRydWUsICJzZWNvbmRzIjogMi42NjA1MzkxMjEzNjcwMzczLCAic2lnbmFscyI6IFtdLCAic3RvcFJlYXNvbiI6IG51bGwsICJ1bnJlYXBlZExlYWRlckR1cmluZ0dyb3VwQ2xlYW51cCI6IHRydWV9LCB7ImFic2VuY2VPYnNlcnZlZEF0U2Vjb25kcyI6IDAuMTQxNjUyMDkyMzM3NjA4MzQsICJhcmd2IjogWyIvdmFyL2xpYi9waW5raGEtdzEtc3RydWN0dXJhbC1jb21wb25lbnQtMjAyNjExMjgtYXR0ZW1wdDEvYmluYXJpZXMvY2FuZGlkYXRlLnRlc3QiLCAiLXRlc3QudiIsICItdGVzdC5jb3VudD0xIiwgIi10ZXN0LnRpbWVvdXQ9OTBzIiwgIi10ZXN0LnJ1bj1eKFRlc3ROYXRpdmVFbnZlbG9wZUFuZEJpcnRoVmVjdG9yfFRlc3RBdG9taWNHdWFyZEZhaWx1cmVQdWJsaXNoZXNOb1BhcnRpYWxFZmZlY3R8VGVzdENvbmN1cnJlbnRFZGl0VmV0b0lzRGVsaXZlcnlJbnZhcmlhbnR8VGVzdENvbmN1cnJlbnRTdHJ1Y3R1cmFsQ29uZmxpY3RBbmREaXNqb2ludENvbW11dGV8VGVzdFJlamVjdGVkQmlydGhDYW5ub3RCZUVkaXRlZHxUZXN0SW52ZXJzZVJlZG9LZWVwc01hcmtlckFuZFVzZXNGcmVzaE5hdGl2ZUlEc3xUZXN0SW52ZXJzZVByZXNlcnZlc1VucmVsYXRlZEZpZWxkQW5kUmVmdXNlc0NoYW5nZWRGaWVsZHxUZXN0UGVybWFuZW50RGVsZXRlQ29uY3VycmVudEFuZENhdXNhbFJ1bGVzfFRlc3RMZWdhY3lFcG9jaENvbmZsaWN0c05ldmVyTXV0YXRlUHJvamVjdGlvbnxUZXN0TWlzc2luZ0FuY2VzdHJ5UGVuZGluZ0FuZFBhcmVudFJlY292ZXJ5fFRlc3RJbW11dGFibGVDSURBbmRQZWVyTG9jYWxWZXJzaW9uSW5kZXBlbmRlbmNlfFRlc3RGb3JlaWduTWFya2VyQW5kSW5jb21wbGV0ZU1vdmVSZWZ1c2V8VGVzdEJvdW5kc0FuZENoZWNrcG9pbnRSZWZ1c2VXaXRob3V0VHJ1bmNhdGlvbnxUZXN0Q2Fub25pY2FsUGF5bG9hZEFuZE93bmVkSW52ZXJzZUJ5dGVzfFRlc3RDeWNsZUFuZENhdXNhbFdyaXRlcldpdG5lc3NSZWZ1c2UpJCJdLCAiY2xlYW51cEVycm9ycyI6IFtdLCAiY3dkIjogIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1hdHRlbXB0MS9jYW5kaWRhdGUiLCAiZXhpdENvZGUiOiAwLCAiZm9yY2VkQ2xlYW51cCI6IGZhbHNlLCAibG9nU0hBMjU2IjogIjRiZWJiNmY5MzExMTc0NGQ5NmJhMDY3Y2E3NzQ4NmE0NjYyY2QwZjBlMGYyN2QyMDVjYzU5MDE4YWI1NjgyZGIiLCAibWF4aW11bVJhbUFsbG9jYXRlZEJ5dGVzIjogMTE0NjIyNDY0LCAibWF4aW11bVJhbUVudHJpZXMiOiAyMDg1LCAibWF4aW11bVJvb3RBbGxvY2F0ZWRCeXRlcyI6IDI2NTM3OTg0LCAibWF4aW11bVJvb3RFbnRyaWVzIjogMTY0NSwgIm1heGltdW1TYW1wbGVkR3JvdXBSU1NCeXRlcyI6IDEzMzc2MzA3MiwgInBnaWQiOiAxMzk5Mzg3LCAicGlkIjogMTM5OTM4NywgInByb2Nlc3NHcm91cEFic2VudCI6IHRydWUsICJzZWNvbmRzIjogMC4xNDE2NTM4MTI0OTA0MDM2NSwgInNpZ25hbHMiOiBbXSwgInN0b3BSZWFzb24iOiBudWxsLCAidW5yZWFwZWRMZWFkZXJEdXJpbmdHcm91cENsZWFudXAiOiB0cnVlfSwgeyJhYnNlbmNlT2JzZXJ2ZWRBdFNlY29uZHMiOiAyLjcyNjkxMzU0MTU1NTQwNDcsICJhcmd2IjogWyIvdXNyL2Jpbi9weXRob24zIiwgIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1hdHRlbXB0MS9zdHJ1Y3R1cmFsX2J1aWxkX3JlYWRvbmx5LnB5IiwgIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1hdHRlbXB0MSIsICJiYXNlbGluZSJdLCAiY2xlYW51cEVycm9ycyI6IFtdLCAiY3dkIjogIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1hdHRlbXB0MS9iYXNlbGluZSIsICJleGl0Q29kZSI6IDAsICJmb3JjZWRDbGVhbnVwIjogZmFsc2UsICJsb2dTSEEyNTYiOiAiYzk1NmU3NWJkZmUxZWUwY2FlMDhkMTlmZTAxMmI4YzNlNmExZWMwYmNmMDYyMjkxNGMxMjE1YmJmNTFhM2Q5NSIsICJtYXhpbXVtUmFtQWxsb2NhdGVkQnl0ZXMiOiAyMjkyODk5ODQsICJtYXhpbXVtUmFtRW50cmllcyI6IDQxNzIsICJtYXhpbXVtUm9vdEFsbG9jYXRlZEJ5dGVzIjogMzM0ODg4OTYsICJtYXhpbXVtUm9vdEVudHJpZXMiOiAxNjUxLCAibWF4aW11bVNhbXBsZWRHcm91cFJTU0J5dGVzIjogMTcwMDI5MDU2LCAicGdpZCI6IDEzOTkzOTEsICJwaWQiOiAxMzk5MzkxLCAicHJvY2Vzc0dyb3VwQWJzZW50IjogdHJ1ZSwgInNlY29uZHMiOiAyLjcyNjkxNDU4MTg0MjcyMDUsICJzaWduYWxzIjogW10sICJzdG9wUmVhc29uIjogbnVsbCwgInVucmVhcGVkTGVhZGVyRHVyaW5nR3JvdXBDbGVhbnVwIjogdHJ1ZX0sIHsiYWJzZW5jZU9ic2VydmVkQXRTZWNvbmRzIjogMC4xOTE4MzU5Nzg5OTk3MzM5MiwgImFyZ3YiOiBbIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1hdHRlbXB0MS9iaW5hcmllcy9iYXNlbGluZS50ZXN0IiwgIi10ZXN0LnYiLCAiLXRlc3QuY291bnQ9MSIsICItdGVzdC50aW1lb3V0PTMwcyIsICItdGVzdC5ydW49XlRlc3RJbnZlcnNlUmVkb0tlZXBzTWFya2VyQW5kVXNlc0ZyZXNoTmF0aXZlSURzJCJdLCAiY2xlYW51cEVycm9ycyI6IFtdLCAiY3dkIjogIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1hdHRlbXB0MS9iYXNlbGluZSIsICJleGl0Q29kZSI6IDEsICJmb3JjZWRDbGVhbnVwIjogZmFsc2UsICJsb2dTSEEyNTYiOiAiOTlkYjg3Y2Q3NjgzM2NiYjk0MTdiNjIyMjRlNzBkZWZkNzYyZTg1NDczMDVmMzA3YjdjMWQ3OWFiMDZkNDYzOSIsICJtYXhpbXVtUmFtQWxsb2NhdGVkQnl0ZXMiOiAyMjkyODk5ODQsICJtYXhpbXVtUmFtRW50cmllcyI6IDQxNzIsICJtYXhpbXVtUm9vdEFsbG9jYXRlZEJ5dGVzIjogMzM1MjU3NjAsICJtYXhpbXVtUm9vdEVudHJpZXMiOiAxNjU5LCAibWF4aW11bVNhbXBsZWRHcm91cFJTU0J5dGVzIjogMTcwMDI5MDU2LCAicGdpZCI6IDEzOTk2MzMsICJwaWQiOiAxMzk5NjMzLCAicHJvY2Vzc0dyb3VwQWJzZW50IjogdHJ1ZSwgInNlY29uZHMiOiAwLjE5MTgzNzI1OTU2ODI3NDAyLCAic2lnbmFscyI6IFtdLCAic3RvcFJlYXNvbiI6IG51bGwsICJ1bnJlYXBlZExlYWRlckR1cmluZ0dyb3VwQ2xlYW51cCI6IHRydWV9XSwgImNvbnRyb2xJbnB1dEF1ZGl0UXVhbGlmaWVkIjogdHJ1ZSwgImNvbnRyb2xsZXIiOiB7ImJ5dGVzIjogMzgwMTU2LCAic2hhMjU2IjogIjQ4NzQ2MmU1MjcxNDhlMWY2M2JkN2QwZjM3MGZiOTAzOTI3ZmY3ZDBmYmVjYzZkMDUzODk4NGVkZWIyODk2YmEifSwgImVycm9ycyI6IFt7Im1lc3NhZ2UiOiAiZXhhY3Qgb3JpZ2luYWwgcmVwZWF0ZWQgaW52ZXJzZSB3cm9uZ2x5IGFwcGxpZWQiLCAicGhhc2UiOiAib3JpZ2luYWwtbmVnYXRpdmUtY29udHJvbCIsICJ0eXBlIjogIlJ1bnRpbWVFcnJvciJ9XSwgImZhaWx1cmVGYWxsYmFjayI6IG51bGwsICJuYW1lc3BhY2VBZnRlckZpbmFsUmVjZWlwdHMiOiB7InJhbSI6IHsiYWxsb2NhdGVkQnl0ZXMiOiAyMjkyODk5ODQsICJlbnRyaWVzIjogNDE3MiwgImluY2x1ZGVzRmluYWxSZWNlaXB0cyI6IHRydWUsICJvdmVybGF5V2hpdGVvdXRzIjogMH0sICJyb290IjogeyJhbGxvY2F0ZWRCeXRlcyI6IDMzNTUwMzM2LCAiZW50cmllcyI6IDE2NjIsICJpbmNsdWRlc0ZpbmFsUmVjZWlwdHMiOiB0cnVlLCAib3ZlcmxheVdoaXRlb3V0cyI6IDB9fSwgIm5hbWVzcGFjZUNyZWF0ZWQiOiB0cnVlLCAibmF0aXZlRW5naW5lSW52b2NhdGlvbnMiOiAwLCAibmVnYXRpdmVDb250cm9sUXVhbGlmaWVkIjogZmFsc2UsICJvdXRwdXQiOiAiL3Zhci9saWIvcGlua2hhLXcxLXN0cnVjdHVyYWwtY29tcG9uZW50LTIwMjYxMTI4LWF0dGVtcHQxIiwgInByaW1hcnkiOiB7ImFsbG9jYXRpb25DaGFyZ2VkQnl0ZXMiOiAxNjM4NCwgImJ5dGVzIjogMTYxNTAsICJjdW11bGF0aXZlRmluYWxSZWNlaXB0Q2hhcmdlIjogMTYzODQsICJwYXRoIjogIi92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1hdHRlbXB0MS9yZXN1bHQuanNvbiIsICJyZXNlcnZlZERpcmVjdG9yeUFuZE1ldGFkYXRhQnl0ZXMiOiA2NTUzNiwgInNoYTI1NiI6ICI5YzRhZjE1YTlkMjM0MzM0MGQxNDA4NTFlYmM4ODBkZjgwMjkzNDg2MDI3NGIwY2ExNDc1MGI2ZjFiZjk1NTAyIn0sICJyYW1OYW1lc3BhY2VDcmVhdGVkIjogdHJ1ZSwgInJhbU91dHB1dCI6ICIvcnVuL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLWNvbXBvbmVudC0yMDI2MTEyOC1hdHRlbXB0MSIsICJyZXNvdXJjZXNBZnRlckZpbmFsUmVjZWlwdHMiOiB7Ik1lbUF2YWlsYWJsZUJ5dGVzIjogMzQ2MzU0ODkyOCwgImRldmVsb3BtZW50RnJlZUJ5dGVzT2JzZXJ2ZWRPbmx5IjogNzgyNTk4OTYzMiwgInJhbUZyZWVCeXRlcyI6IDgyOTE2OTY2NCwgInJvb3RGcmVlQnl0ZXMiOiAyOTYzMDQ2NDAwfSwgInNlY29uZHMiOiAxNC41NzQ4NjQ5MzUxMjk4ODEsICJzb3VyY2VJbnB1dEF1ZGl0QWZ0ZXJRdWFsaWZpZWQiOiB0cnVlLCAic291cmNlSW5wdXRBdWRpdEJlZm9yZVF1YWxpZmllZCI6IHRydWUsICJzb3VyY2VNYW5pZmVzdFNIQTI1NiI6ICI4NzVjOGEwNWYzYjg4N2Q5ZTJmM2ZhNWFhNDFlN2E5ODE5NmU2Mzc4Mzg4NjJjYjY4MGJmYThlZTlmNWFkZmRiIiwgInNvdXJjZVBhY2tldFNIQTI1NiI6ICIxMTc3ODc5OWIxM2YzMGRjNDc0YTQ5MWIwYTVmYjkwODNiZTU2MTkzYmRlNzg3OTdmYTA2YzJhNDg5NjlhMDgyIiwgInN0YWdlZElucHV0QXVkaXRRdWFsaWZpZWQiOiB0cnVlLCAic3RhdGlzdGljcyI6IHsibWF4aW11bVJhbUFsbG9jYXRlZEJ5dGVzIjogMjI5Mjg5OTg0LCAibWF4aW11bVJhbUVudHJpZXMiOiA0MTcyLCAibWF4aW11bVJvb3RBbGxvY2F0ZWRCeXRlcyI6IDMzNTUwMzM2LCAibWF4aW11bVJvb3RFbnRyaWVzIjogMTY2MiwgIm1heGltdW1TYW1wbGVkR3JvdXBSU1NCeXRlcyI6IDE3MDAyOTA1Nn0sICJzdGF0dXMiOiAiRkFJTF9TVFJVQ1RVUkFMX0ZPQ1VTRURfQ09NUE9ORU5UIiwgInRlcm1pbmFsQ2FuZGlkYXRlIjogeyJhbGxvY2F0aW9uQ2hhcmdlZEJ5dGVzIjogNDA5NiwgImJ5dGVzIjogMTQ0NCwgImN1bXVsYXRpdmVGaW5hbFJlY2VpcHRDaGFyZ2UiOiAyMDQ4MCwgInBhdGgiOiAiL3Zhci9saWIvcGlua2hhLXcxLXN0cnVjdHVyYWwtY29tcG9uZW50LTIwMjYxMTI4LWF0dGVtcHQxL3Rlcm1pbmFsLWNhbmRpZGF0ZS5qc29uIiwgInJlc2VydmVkRGlyZWN0b3J5QW5kTWV0YWRhdGFCeXRlcyI6IDY1NTM2LCAic2hhMjU2IjogIjJlNzQzMDA3ODRjNWIyYjBlM2MxNTEzNjE1Y2QxMjA5MThjNzM1ZmE1ZmY1YzgwMmY4ODY5Y2I4ZmVhYTU1OGEifSwgInRlcm1pbmFsUmVjZWlwdFF1YWxpZmllZCI6IHRydWV9",validate=True)
READS={};kept=[];output_identity=None
def need(value,message):
 if not value:raise RuntimeError(message)
def tick():need(time.monotonic()<deadline,"qualification wall bound")
def ident(v):return [v.st_dev,v.st_ino,v.st_mode,v.st_uid,v.st_gid,v.st_nlink,v.st_size,v.st_atime_ns,v.st_mtime_ns,v.st_ctime_ns]
def ns(v):return ident(v)[:5]
def read(p,n=None,sha=None,body=False,remember=True):
 tick();p=Path(p)
 need((p.is_relative_to(ROOT) or p.is_relative_to(RAM/"work") or p==Path(__file__)) and p.resolve()==p,"fixed physical retained path")
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  before=os.fstat(fd);need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<=before.st_size<=16777216,"bounded single-link retained file")
  need(n is None or before.st_size==n,"retained size "+str(p))
  count=0;h=hashlib.sha256();parts=[]
  while count<=before.st_size:
   tick();chunk=os.read(fd,min(1048576,before.st_size+1-count))
   if not chunk:break
   count+=len(chunk);h.update(chunk)
   if body:parts.append(chunk)
  need(count==before.st_size and (sha is None or h.hexdigest()==sha),"whole retained hash "+str(p))
  need(ident(before)==ident(os.fstat(fd))==ident(p.lstat()),"unchanged retained data/metadata during read")
  row={"path":str(p),"bytes":count,"sha256":h.hexdigest(),"identity":ident(before)}
  if remember:
   if str(p) in READS:need(READS[str(p)]==row,"same retained file across reads")
   else:READS[str(p)]=row
  return row,b"".join(parts) if body else None
 finally:os.close(fd)
def jsonread(p,n,sha):
 row,body=read(p,n,sha,True);kept.append(row)
 return json.loads(body)
def closed(row,code):
 return row.get("exitCode")==code and row.get("processGroupAbsent") is True and row.get("forcedCleanup") is False and not row.get("signals") and not row.get("cleanupErrors") and not row.get("stopReason") and not row.get("originalError") and not row.get("retentionError")
def metrics():
 s=os.statvfs("/")
 with open("/proc/meminfo","r") as f:m=f.read(65537)
 need(len(m)<=65536,"bounded memory metadata")
 return {"rootFreeBytes":s.f_bavail*s.f_frsize,"MemAvailableBytes":int(next(x.split()[1] for x in m.splitlines() if x.startswith("MemAvailable:")))*1024}
def jsonbytes(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode("utf-8")
def write(name,data):
 tick();need(output_identity==ns(OUT.lstat()) and len(data)<=2097152 and name in {"qualifier.py","original-controller-stdout.json","receipt.json"},"closed new evidence output")
 p=OUT/name;fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
 try:
  view=memoryview(data)
  while view:
   tick();n=os.write(fd,view);need(n>0,"output progress");view=view[n:]
  os.fsync(fd)
 finally:os.close(fd)
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  before=os.fstat(fd);got=os.read(fd,len(data)+1)
  need(got==data and ident(before)==ident(os.fstat(fd))==ident(p.lstat()),"new exact evidence readback")
 finally:os.close(fd)
 return {"path":str(p),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
def syncdir(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:os.fsync(fd)
 finally:os.close(fd)
def events(body):
 text=body.decode("utf-8")
 return text,re.findall(r"^=== RUN\s+(\S+)\s*$",text,re.M),re.findall(r"^--- (PASS|FAIL|SKIP): (\S+) \([0-9.]+s\)\s*$",text,re.M)
def trace(log,phase,proof):
 text=log.decode("utf-8");work=Path(proof["work"]);cwd=ROOT/phase
 need(re.findall(r"^WORK=(.+)$",text,re.M)==[str(work)] and work.parent==RAM/"work" and re.fullmatch(r"go-build[0-9]+",work.name),"exact compiler WORK")
 wanted={str(ROOT/phase/"internal/structural"/n) for n in ("types.go","decode.go","reduce.go","reduce_test.go")}
 main=[];testmain=[]
 for line in text.splitlines():
  tick()
  if line.startswith("cd "):
   words=shlex.split(line);need(len(words)==2,"compiler cd")
   p=Path(words[1].replace("$WORK",str(work)));cwd=Path(os.path.normpath(p if p.is_absolute() else cwd/p));continue
  needle=str(GO/"pkg/tool/linux_arm64/compile")
  if needle not in line:continue
  words=shlex.split(line)
  if needle not in words:continue
  args=words[words.index(needle)+1:]
  need("-p" in args,"compiler package");pkg=args[args.index("-p")+1]
  def resolve(x):
   p=Path(x.replace("$WORK",str(work)));return Path(os.path.normpath(p if p.is_absolute() else cwd/p))
  sources=[resolve(x) for x in args if x.endswith(".go")]
  if pkg==TARGET:
   need(len(sources)==4 and {str(x) for x in sources}==wanted,"four exact compiled structural sources")
   main.append({"cwd":str(cwd),"argv":[needle]+args,"sources":[str(x) for x in sources]})
  elif pkg=="main" and any(x.name=="_testmain.go" for x in sources):
   need(len(sources)==1 and sources[0].is_relative_to(work),"one actual generated testmain")
   testmain.append({"cwd":str(cwd),"argv":[needle]+args,"path":str(sources[0])})
 need(main==[proof["mainCompiler"]] and len(testmain)==1,"actual trace matches original package compiler proof")
 item=testmain[0];claimed=proof["generatedTestCompiler"]
 need(item["cwd"]==claimed["cwd"] and item["argv"]==claimed["argv"] and item["path"]==claimed["source"]["path"],"actual generated compiler trace join")
need(len(STDOUT)==6153 and hashlib.sha256(STDOUT).hexdigest()=="c9b62a2a0c8760230c1a4386a9d20ce3c4e3b6850c650cc9ce747d748e4ff2d2","exact original failed controller stdout")
original=json.loads(STDOUT)
need(original["status"]=="FAIL_STRUCTURAL_FOCUSED_COMPONENT" and original["terminalReceiptQualified"] and original["failureFallback"] is None,"original failure preserved and terminal retention")
expected_error={"message":"exact original repeated inverse wrongly applied","phase":"original-negative-control","type":"RuntimeError"}
need(original["errors"]==[expected_error],"sole original diagnostic matcher failure")
need(ROOT.resolve()==ROOT and ns(ROOT.lstat())==[2049,2885662,16832,0,0],"exact retained ROOT")
need(RAM.resolve()==RAM and ns(RAM.lstat())==[28,3044325,16832,0,0],"exact retained RAM")
need(not os.path.lexists(OUT) and OUT.parent.resolve()==OUT.parent,"fresh evidence output")
before=metrics();need(before["rootFreeBytes"]>=2147483648 and before["MemAvailableBytes"]>=1073741824,"small read-only qualification resource reserve")
primary=jsonread(ROOT/"result.json",16150,"9c4af15a9d2343340d140851ebc880df802934860274b0ca14750b6f1bf95502")
terminal=jsonread(ROOT/"terminal-candidate.json",1444,"2e74300784c5b2b0e3c1513615cd120918c735fa5ff5c802f8869cb8feaa558a")
need(primary["status"]=="PROVISIONAL_NO_ACCEPTANCE" and primary["computedOutcome"]==original["status"] and primary["errors"]==[expected_error],"original provisional/failure scope")
need(terminal["computedOutcome"]==original["status"] and terminal["status"]=="QUALIFICATION_CANDIDATE_NO_STANDALONE_ACCEPTANCE" and terminal["terminalReceiptQualified"] is False,"original candidate not rewritten")
for k in ("path","bytes","sha256"):need(terminal["primary"][k]==original["primary"][k],"original primary/terminal join")
for flag in ("admissionProofsQualified","allFourCommandsQualified","sourceInputAuditBeforeQualified","sourceInputAuditAfterQualified","stagedInputAuditQualified","controlInputAuditQualified"):
 need(primary[flag] is True,"unchanged original qualified gate "+flag)
need(primary["buildsQualified"]==original["buildsQualified"]==2 and primary["candidateMethodsPassed"]==original["candidateMethodsPassed"]==15,"both actual builds and15 candidates qualified")
need(primary["negativeControlQualified"] is False and original["negativeControlQualified"] is False,"original negative parser failure remains")
need(primary["nativeEngineInvocations"]==original["nativeEngineInvocations"]==0 and primary["retainedAccountAccess"] is False,"bounded component scope")
need(primary["sourceInputAuditBefore"]["actualObservationSHA256"]==primary["sourceInputAuditAfter"]["actualObservationSHA256"]=="3e997857c615f8f06a329f6126318c4c9079ee0af07932d44ea524abf10798c6","original2069 before/after audit identity")
for name in ("sourceInputAuditBefore","sourceInputAuditAfter"):
 x=primary[name];need(x["files"]==2069 and x["bytes"]==105017980 and x["strictDataIdentities"] and x["cacheRootMetadataUnchanged"],"complete original source audit")
need(primary["parentMountNamespaceBefore"]==primary["parentMountNamespaceAfter"]=={"device":4,"inode":4026531832},"original parent namespace preserved")
need(primary["controllerCPUSoftSignalAtMainEnd"] is False and primary["controllerCPUSecondsAtMainEnd"]<150 and original["seconds"]<660,"original controller budgets")
need(original["statistics"]["maximumSampledGroupRSSBytes"]<=805306368 and original["statistics"]["maximumRamAllocatedBytes"]<=536870912 and original["statistics"]["maximumRootAllocatedBytes"]<=134217728,"original unchanged peak limits")
r=original["resourcesAfterFinalReceipts"];need(r["rootFreeBytes"]>=1073741824 and r["ramFreeBytes"]>=402653184 and r["MemAvailableBytes"]>=2147483648,"original unchanged live reserves")
controller_info,controller_raw=read(ROOT/"controller.py",380156,"487462e527148e1f63bd7d0f370fb903927ff7d0fbecc6d0538984edeb2896ba",True);kept.append(controller_info)
packet=jsonread(ROOT/"source-packet.json",246773,"11778799b13f30dc474a491b0a5fb9083be56193bde78797fa06c2a48969a082")
manifest=jsonread(ROOT/"source-inputs.json",1404041,"875c8a05f3b887d9e2f3fa5aa41e7a98196e637838862cb680bfa8ee9f5adfdb")
for name,n,sha in (("owned_commands.py",9527,"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56"),("structural_build_readonly.py",27531,"aa39986416882f6b5ba04da3c86558d23e43504d3cd7d30d78a23c37c4616e6d")):
 info,_=read(ROOT/name,n,sha);kept.append(info)
need(manifest["sourceCount"]==2064 and len(manifest["sources"])==2064 and manifest["metadataPackages"]==192 and manifest["moduleCount"]==13 and manifest["packagesWithCgo"]==[] and len(manifest["sdkFiles"])==754,"same full SDK/native type context")
overrides={x["path"]:x for x in packet["files"]};need(len(overrides)==8,"eight fixed variants")
staged_digest=hashlib.sha256();staged_count=0;staged_bytes=0;four_bodies={}
for phase in ("candidate","baseline"):
 for x in manifest["sdkFiles"]:
  rel=Path(phase)/x["relativePath"];need(not Path(x["relativePath"]).is_absolute() and ".." not in Path(x["relativePath"]).parts,"closed staged SDK member")
  expected=overrides.get(str(rel),x);want_body=str(rel) in overrides
  item,body=read(ROOT/rel,expected["bytes"],expected["sha256"],want_body)
  staged_digest.update(jsonbytes(item));staged_count+=1;staged_bytes+=item["bytes"]
  if want_body:
   need(body==base64.b64decode(expected["base64"],validate=True),"exact staged packet override")
   four_bodies[str(rel)]=body
need(staged_count==1508 and len(four_bodies)==8,"all1508 staged sources")
for n in ("types.go","decode.go","reduce_test.go"):need(four_bodies["candidate/internal/structural/"+n]==four_bodies["baseline/internal/structural/"+n],"unchanged shared test/type/decode")
types=four_bodies["candidate/internal/structural/types.go"].decode()
need("type Outcome struct {\n\tChangeID string\n\tStatus   Status\n\tCode     Code\n\tRelated  []string\n}" in types,"actual fourth Outcome field")
tests=four_bodies["candidate/internal/structural/reduce_test.go"].decode()
need('t.Fatalf("%s outcome = %#v, want %s/%s", id, o, status, code)' in tests and 'second := native(t, b, "z-second-restore", []string{first.ChangeId}, restore)' in tests,"exact diagnostic formatter and second restore identity")
methods=packet["selection"]["parents"];method=packet["selection"]["negativeMethod"]
need(len(methods)==len(set(methods))==15 and set(re.findall(r"^func (Test[A-Za-z0-9_]+)\(t \*testing.T\)",tests,re.M))==set(methods),"same exact15 declarations")
need(method=="TestInverseRedoKeepsMarkerAndUsesFreshNativeIDs","same original negative method")
commands=primary["commands"];need(commands==original["commands"] and len(commands)==4 and all(closed(x,c) for x,c in zip(commands,[0,0,0,1])),"actual unchanged four normal commands and positive closure")
phases=["build-candidate","candidate-fifteen-controls","build-baseline","original-negative-control"];rawlogs={};logproofs=[]
for phase,row in zip(phases,commands):
 info,body=read(ROOT/"commands"/phase/"original.log",None,row["logSHA256"],True);kept.append(info);logproofs.append(info);rawlogs[phase]=body
expected_candidate=[str(ROOT/"binaries/candidate.test"),"-test.v","-test.count=1","-test.timeout=90s","-test.run=^("+("|".join(methods))+")$"]
expected_negative=[str(ROOT/"binaries/baseline.test"),"-test.v","-test.count=1","-test.timeout=30s","-test.run=^"+method+"$"]
need(commands[1]["argv"]==expected_candidate and commands[3]["argv"]==expected_negative,"unchanged exact test selection")
text,starts,outcomes=events(rawlogs["candidate-fifteen-controls"])
need(len(starts)==15 and len(set(starts))==15 and set(starts)==set(methods) and len(outcomes)==15 and {n for _,n in outcomes}==set(methods) and all(s=="PASS" for s,_ in outcomes),"15 exact actual passes noextra/noskip")
need(len(re.findall(r"^PASS\s*$",text,re.M))==1 and not re.search(r"^(FAIL|SKIP)\s*$",text,re.M) and "panic:" not in text and "test timed out" not in text,"candidate framework success")
text,starts,outcomes=events(rawlogs["original-negative-control"])
literal='z-second-restore outcome = structural.Outcome{ChangeID:"z-second-restore", Status:"applied-provisionally", Code:"", Related:[]string(nil)}, want conflict/inverse-does-not-match-receipt'
wrong='z-second-restore outcome = structural.Outcome{ChangeID:"z-second-restore", Status:"applied-provisionally", Code:""}, want conflict/inverse-does-not-match-receipt'
need(starts==[method] and outcomes==[("FAIL",method)] and len(re.findall(r"^FAIL\s*$",text,re.M))==1 and not re.search(r"^(PASS|SKIP)\s*$",text,re.M),"one exact original failure")
need(text.count(literal)==1 and wrong not in text and "panic:" not in text and "test timed out" not in text,"only exact four-field original defect qualifies")
need(wrong in controller_raw.decode() and literal not in controller_raw.decode(),"precise original matcher omission")
build_proofs=[]
for i,phase in ((0,"candidate"),(1,"baseline")):
 build=primary["builds"][i];c=build["compilation"];m=build["mount"]
 need(c["phase"]==m["phase"]==phase and c["sourceFiles"]==4 and c["compiledDeclaredTestMethods"]==15,"phase compile binding")
 proof=jsonread(c["proof"]["path"],c["proof"]["bytes"],c["proof"]["sha256"])
 need(proof["phase"]==phase and proof["sourceManifestSHA256"]==primary["sourceManifest"]["sha256"] and proof["compiledDeclaredTestMethods"]==15,"actual compilation receipt")
 log=rawlogs["build-"+phase];need(proof["compilerLog"]=={"bytes":len(log),"sha256":hashlib.sha256(log).hexdigest()},"whole actual build trace")
 trace(log,phase,proof)
 g=proof["generatedTestCompiler"];gi=g["source"]
 need(gi["bytes"]==2181 and gi["sha256"]==c["goGeneratedTestMainSHA256"]=="b3d9f5aa3dfefe04d798902af056443e5d8706c8806b802da8e8a9a65380ca0a","actual generated main pinned")
 read(gi["path"],gi["bytes"],gi["sha256"])
 info,body=read(g["retainedCopy"],gi["bytes"],gi["sha256"],True);kept.append(info)
 generated=body.decode();entries=re.findall(r'\{"(Test[A-Za-z0-9_]+)", _test\.([A-Za-z0-9_]+)\}',generated)
 need(len(entries)==15 and len({a for a,b in entries})==15 and all(a==b for a,b in entries) and {a for a,b in entries}==set(methods) and ('_test "'+TARGET+'"') in generated,"actual generated15 callbacks")
 need("m := testing.MainStart(testdeps.TestDeps{}, tests, benchmarks, fuzzTargets, examples)" in generated and "os.Exit(m.Run())" in generated,"default actual test entrypoint")
 cfgs=proof["importConfigurations"];need(len(cfgs)==2 and {x["role"] for x in cfgs}=={"structural","test-main"},"both importcfg roles")
 for cfg in cfgs:
  x=cfg["original"];read(x["path"],x["bytes"],x["sha256"]);info,_=read(cfg["retainedCopy"],x["bytes"],x["sha256"]);kept.append(info)
 binary=c["binary"];need(proof["binary"]==binary and binary["path"]==str(ROOT/"binaries"/(phase+".test")),"same actual ELF")
 info,_=read(binary["path"],binary["bytes"],binary["sha256"]);kept.append(info)
 old=list(binary["identity"]);new=list(info["identity"]);old[7]=new[7];need(old==new,"actual binary unchanged beyond prior execution atime")
 mount=jsonread(m["receipt"]["path"],m["receipt"]["bytes"],m["receipt"]["sha256"])
 need(mount["status"]=="READY_READONLY_DEPENDENCIES_PRIVATE_CACHE_NOT_GO_BUILD" and mount["phase"]==phase and mount["originalNamespace"]==primary["parentMountNamespaceBefore"] and mount["isolatedNamespace"]!=mount["originalNamespace"],"actual separate mount admission")
 roles=mount["verifiedReadOnlySources"];need(set(roles)=={"module","cacheLower","cacheRetainedUpper","goRoot"},"all4 readonly roots")
 for name,item in roles.items():
  flags=set(item["mount"]["options"]);required={"ro","nosuid","nodev","noatime"}|({"noexec"} if name!="goRoot" else set())
  need(item["stReadonly"] is True and required.issubset(flags) and "rw" not in flags and item["before"]==item["after"],"unchanged actual read-only root")
  if name=="goRoot":need("noexec" not in flags,"original Go executable")
 overlay=mount["verifiedCacheOverlay"]
 need(overlay["lower"]=="/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate:/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127" and overlay["lowerLayers"]==packet["retainedCache"]["orderedLayers"],"actual exact ordered two lower layers")
 need(overlay["upper"]==str(RAM/"cache-upper"/phase) and overlay["work"]==str(RAM/"cache-work"/phase),"fresh own mutable cache")
 build_proofs.append({"phase":phase,"compilation":c["proof"],"mount":m["receipt"],"binary":info,"generatedTestMainSHA256":gi["sha256"]})
for info in list(READS.values()):
 current,_=read(info["path"],info["bytes"],info["sha256"],remember=False);need(current==info,"all original retained inputs unchanged")
need(ns(ROOT.lstat())==primary["namespaceCreatedIdentity"] and ns(RAM.lstat())==primary["ramNamespaceCreatedIdentity"],"original roots unchanged")
need(not os.path.ismount(ROOT/"cache-view"),"no escaped original private overlay")
self_info,self_raw=read(Path(__file__),body=True)
proof={"schema":"pinkha-structural-retained-qualification-v1","status":"QUALIFICATION_CANDIDATE_REQUIRES_EXACT_SUCCESS_STDOUT","computedOutcome":"PASS_RETAINED_STRUCTURAL_FIFTEEN_AND_EXACT_V1_NEGATIVE","originalProviderJob":"job_d7688649fd97","originalControllerStatus":"FAIL_STRUCTURAL_FOCUSED_COMPONENT","originalPrimarySHA256":"9c4af15a9d2343340d140851ebc880df802934860274b0ca14750b6f1bf95502","originalTerminalSHA256":"2e74300784c5b2b0e3c1513615cd120918c735fa5ff5c802f8869cb8feaa558a","originalStdoutSHA256":hashlib.sha256(STDOUT).hexdigest(),"originalFailureUntouched":True,"preciseCorrection":{"reason":"Original string matcher omitted fourth declared Outcome field Related; actual Go formatter retained it.","sourceAssertionsChanged":False,"sourceOrSelectionChanged":False,"expectedExactOriginalDiagnostic":literal,"negativeExitCode":1,"singleNegativeMethod":method,"candidateMethods":methods,"candidatePasses":15,"candidateFailures":0,"candidateSkips":0},"qualificationSource":self_info,"retainedProofInputs":kept,"allRetainedInputAudit":{"files":len(READS),"bytes":sum(x["bytes"] for x in READS.values()),"fullIdentityBeforeAfter":True,"metadataDigestSHA256":hashlib.sha256(jsonbytes(sorted(READS.values(),key=lambda x:x["path"]))).hexdigest()},"all1508StagedSources":{"files":staged_count,"bytes":staged_bytes,"digestSHA256":staged_digest.hexdigest()},"original2069DependencyAuditReusedExactly":primary["sourceInputAuditAfter"],"builds":build_proofs,"fourNormalExitCodes":[0,0,0,1],"historicalProcessIdentitiesReprobed":False,"originalFourGroupClosureReusedExactly":True,"originalResourcesAndPeaksReusedExactly":{"statistics":original["statistics"],"final":original["resourcesAfterFinalReceipts"]},"scope":"Actual Go reducer component with native CRDT types and bounded synthetic DAG fixtures. No native account/CLI/auth/RPC/editor/ABI certification.","children":0,"compilerInvocations":0,"testReplays":0,"nativeInvocations":0,"existingFilesModified":0,"startedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"secondsBeforeRetention":time.monotonic()-started,"resourcesBefore":before}
need(OUT.parent.resolve()==OUT.parent and not os.path.lexists(OUT),"new output remains absent")
os.mkdir(OUT,0o700);output_identity=ns(OUT.lstat());need(output_identity[0]==2049 and output_identity[3]==os.geteuid(),"new owned output root")
syncdir(OUT.parent)
control=write("qualifier.py",self_raw);oldstdout=write("original-controller-stdout.json",STDOUT)
receipt=write("receipt.json",jsonbytes(proof));syncdir(OUT)
for info in list(READS.values()):
 current,_=read(info["path"],info["bytes"],info["sha256"],remember=False);need(current==info,"all originals unchanged after evidence retention")
need(ns(ROOT.lstat())==primary["namespaceCreatedIdentity"] and ns(RAM.lstat())==primary["ramNamespaceCreatedIdentity"] and ns(OUT.lstat())==output_identity,"final root identities")
after=metrics();need(after["rootFreeBytes"]>=2147483648 and after["MemAvailableBytes"]>=1073741824,"qualification final reserve")
tick()
print(json.dumps({"status":proof["computedOutcome"],"terminalReceiptQualified":True,"originalControllerStatus":"FAIL_STRUCTURAL_FOCUSED_COMPONENT","originalFailureUntouched":True,"receipt":receipt,"controller":control,"originalStdout":oldstdout,"retainedInputs":len(READS),"candidatePasses":15,"negativeQualified":True,"children":0,"compilerInvocations":0,"testReplays":0,"nativeInvocations":0,"existingFilesModified":0,"resourcesAfter":after,"seconds":time.monotonic()-started},sort_keys=True),flush=True)
