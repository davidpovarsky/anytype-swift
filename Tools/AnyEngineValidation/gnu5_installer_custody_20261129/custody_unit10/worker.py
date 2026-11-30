#!/usr/bin/python3
"""Ten focused synthetic controls for exact GNU installer custody helpers."""
import base64
import builtins
import hashlib
import json
import resource
import signal as real_signal
import sys
import time

START=time.monotonic()
DEADLINE=START+8.0
MAX_STDOUT=24576
HELPER_PIN={"gitBlob":"a603f545a38abdbcd74025dd610a6ed4e3f817c8","bytes":5494,"sha256":"21373f01c6072875fee4ff32713bb45cc09f73cead4b66b3d61931c1a9f55070"}
SOURCE_PIN={"gitBlob":"ac29e7d490a3c6748c543f669c36ac2c943e21bb","bytes":988699,"sha256":"d52f32f37347c053a3ce130d671233054c0c5d9464810c11579d1a2e687f59cf"}
HELPER_BASE64="ZGVmIG5lZWQodmFsdWUsbWVzc2FnZSk6CiAgICBpZiBub3QgdmFsdWU6CiAgICAgICAgcmFpc2UgUnVudGltZUVycm9yKG1lc3NhZ2UpCgpkZWYgY2hlY2tfdGltZSgpOgogICAgbmVlZCh0aW1lLm1vbm90b25pYygpIDwgREVBRExJTkUsImZpbml0ZSBpbnN0YWxsYXRpb24gZGVhZGxpbmUiKQoKZGVmIGNsb3NlX2Vycm9yKGxhYmVsLGVycm9yKToKICAgIGlmIGxlbihDTE9TRV9FUlJPUlMpPDQ4OgogICAgICAgIENMT1NFX0VSUk9SUy5hcHBlbmQobGFiZWwrIjogIit0eXBlKGVycm9yKS5fX25hbWVfXysiOiAiK3N0cihlcnJvcilbOjI1Nl0pCgpkZWYgY3VzdG9keSgpOgogICAgaGVsZD1saXN0KEZEUy52YWx1ZXMoKSkrKFtdIGlmIE9SUEhBTiBpcyBOb25lIGVsc2UgW09SUEhBTl0pCiAgICByZXR1cm4geyJvd25lZERlc2NyaXB0b3JzIjpsZW4oaGVsZCksIm93bmVkU2Nhbm5lcnMiOmludChTQ0FOTkVSIGlzIG5vdCBOb25lKSwKICAgICAgICAgICAgInVuY2VydGFpbkRlc2NyaXB0b3JzIjpbeyJmZCI6clsiZmQiXSwicGF0aCI6clsicGF0aCJdfQogICAgICAgICAgICAgICAgZm9yIHIgaW4gaGVsZCBpZiByWyJ1bmNlcnRhaW5DbG9zZSJdXSwKICAgICAgICAgICAgInVuY2VydGFpblNjYW5uZXJDbG9zZSI6U0NBTk5FUiBpcyBub3QgTm9uZSBhbmQgU0NBTk5FUlsidW5jZXJ0YWluQ2xvc2UiXSwKICAgICAgICAgICAgImNsb3NlRXJyb3JzIjpsaXN0KENMT1NFX0VSUk9SUyksCiAgICAgICAgICAgICJhbGxDbG9zZWQiOm5vdCBGRFMgYW5kIE9SUEhBTiBpcyBOb25lIGFuZCBTQ0FOTkVSIGlzIE5vbmUgYW5kIG5vdCBDTE9TRV9FUlJPUlN9CgpkZWYgb3duX29wZW4ocGF0aCxmbGFncyxtb2RlPTBvNjAwLGRpcl9mZD1Ob25lKToKICAgIGdsb2JhbCBPUlBIQU4KICAgIGNoZWNrX3RpbWUoKQogICAgbmVlZChPUlBIQU4gaXMgTm9uZSBhbmQKICAgICAgICAgbGVuKEZEUykraW50KFNDQU5ORVIgaXMgbm90IE5vbmUpPDQ4LCJib3VuZGVkIGxpdmUgb3duZWQgaGFuZGxlcyIpCiAgICBlbnRyeT17ImZkIjpOb25lLCJwYXRoIjpzdHIocGF0aCksInVuY2VydGFpbkNsb3NlIjpGYWxzZX0KICAgIHByZXZpb3VzPXNpZ25hbC5wdGhyZWFkX3NpZ21hc2soc2lnbmFsLlNJR19CTE9DSyxPV05FRF9TSUdOQUxTKQogICAgdHJ5OgogICAgICAgIE9SUEhBTj1lbnRyeQogICAgICAgIHRyeToKICAgICAgICAgICAgZmQ9b3Mub3BlbihwYXRoLGZsYWdzfG9zLk9fQ0xPRVhFQyxtb2RlLGRpcl9mZD1kaXJfZmQpCiAgICAgICAgZXhjZXB0IEJhc2VFeGNlcHRpb246CiAgICAgICAgICAgIE9SUEhBTj1Ob25lCiAgICAgICAgICAgIHJhaXNlCiAgICAgICAgZW50cnlbImZkIl09ZmQKICAgICAgICB0cnk6CiAgICAgICAgICAgIEZEU1tmZF09ZW50cnkKICAgICAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbjoKICAgICAgICAgICAgZW50cnlbInVuY2VydGFpbkNsb3NlIl09VHJ1ZQogICAgICAgICAgICB0cnk6CiAgICAgICAgICAgICAgICBvcy5jbG9zZShmZCkKICAgICAgICAgICAgZXhjZXB0IEJhc2VFeGNlcHRpb24gYXMgZXJyb3I6CiAgICAgICAgICAgICAgICBjbG9zZV9lcnJvcigicmVnaXN0cmF0aW9uIGNsZWFudXAiLGVycm9yKQogICAgICAgICAgICBlbHNlOgogICAgICAgICAgICAgICAgT1JQSEFOPU5vbmUKICAgICAgICAgICAgcmFpc2UKICAgICAgICBPUlBIQU49Tm9uZQogICAgICAgIHJldHVybiBmZAogICAgZmluYWxseToKICAgICAgICBzaWduYWwucHRocmVhZF9zaWdtYXNrKHNpZ25hbC5TSUdfU0VUTUFTSyxwcmV2aW91cykKCmRlZiBjbG9zZShmZCk6CiAgICBpZiBmZCBpcyBOb25lOgogICAgICAgIHJldHVybgogICAgcHJldmlvdXM9c2lnbmFsLnB0aHJlYWRfc2lnbWFzayhzaWduYWwuU0lHX0JMT0NLLE9XTkVEX1NJR05BTFMpCiAgICB0cnk6CiAgICAgICAgbmVlZChmZCBpbiBGRFMsIm9ubHkgY2xvc2UgYSByZWdpc3RlcmVkIG93bmVkIGRlc2NyaXB0b3IiKQogICAgICAgIHJvdz1GRFNbZmRdCiAgICAgICAgbmVlZChub3Qgcm93WyJ1bmNlcnRhaW5DbG9zZSJdLCJuZXZlciByZXRyeSBhbiB1bmNlcnRhaW4gbnVtZXJpYyBkZXNjcmlwdG9yIikKICAgICAgICByb3dbInVuY2VydGFpbkNsb3NlIl09VHJ1ZQogICAgICAgIHRyeToKICAgICAgICAgICAgb3MuY2xvc2UoZmQpCiAgICAgICAgZXhjZXB0IEJhc2VFeGNlcHRpb24gYXMgZXJyb3I6CiAgICAgICAgICAgIGNsb3NlX2Vycm9yKCJvd25lZCBkZXNjcmlwdG9yIixlcnJvcikKICAgICAgICAgICAgcmFpc2UKICAgICAgICBlbHNlOgogICAgICAgICAgICBkZWwgRkRTW2ZkXQogICAgZmluYWxseToKICAgICAgICBzaWduYWwucHRocmVhZF9zaWdtYXNrKHNpZ25hbC5TSUdfU0VUTUFTSyxwcmV2aW91cykKCmRlZiBjbG9zZV9zY2FubmVyKCk6CiAgICBnbG9iYWwgU0NBTk5FUgogICAgaWYgU0NBTk5FUiBpcyBOb25lOgogICAgICAgIHJldHVybgogICAgcHJldmlvdXM9c2lnbmFsLnB0aHJlYWRfc2lnbWFzayhzaWduYWwuU0lHX0JMT0NLLE9XTkVEX1NJR05BTFMpCiAgICB0cnk6CiAgICAgICAgbmVlZChub3QgU0NBTk5FUlsidW5jZXJ0YWluQ2xvc2UiXSwibmV2ZXIgcmV0cnkgdW5jZXJ0YWluIGl0ZXJhdG9yIGNsb3N1cmUiKQogICAgICAgIFNDQU5ORVJbInVuY2VydGFpbkNsb3NlIl09VHJ1ZQogICAgICAgIHRyeToKICAgICAgICAgICAgU0NBTk5FUlsiaXRlcmF0b3IiXS5jbG9zZSgpCiAgICAgICAgZXhjZXB0IEJhc2VFeGNlcHRpb24gYXMgZXJyb3I6CiAgICAgICAgICAgIGNsb3NlX2Vycm9yKCJvd25lZCBzY2FubmVyIixlcnJvcikKICAgICAgICAgICAgcmFpc2UKICAgICAgICBlbHNlOgogICAgICAgICAgICBTQ0FOTkVSPU5vbmUKICAgIGZpbmFsbHk6CiAgICAgICAgc2lnbmFsLnB0aHJlYWRfc2lnbWFzayhzaWduYWwuU0lHX1NFVE1BU0sscHJldmlvdXMpCgpkZWYgY2xlYW51cCgpOgogICAgaWYgU0NBTk5FUiBpcyBub3QgTm9uZSBhbmQgbm90IFNDQU5ORVJbInVuY2VydGFpbkNsb3NlIl06CiAgICAgICAgdHJ5OgogICAgICAgICAgICBjbG9zZV9zY2FubmVyKCkKICAgICAgICBleGNlcHQgQmFzZUV4Y2VwdGlvbiBhcyBlcnJvcjoKICAgICAgICAgICAgaWYgU0NBTk5FUiBpcyBOb25lIG9yIG5vdCBTQ0FOTkVSWyJ1bmNlcnRhaW5DbG9zZSJdOgogICAgICAgICAgICAgICAgY2xvc2VfZXJyb3IoInNjYW5uZXIgY2xlYW51cCBib29ra2VlcGluZyIsZXJyb3IpCiAgICBmb3IgZmQgaW4gdHVwbGUoRkRTKToKICAgICAgICBpZiBGRFNbZmRdWyJ1bmNlcnRhaW5DbG9zZSJdOgogICAgICAgICAgICBjb250aW51ZQogICAgICAgIHRyeToKICAgICAgICAgICAgY2xvc2UoZmQpCiAgICAgICAgZXhjZXB0IEJhc2VFeGNlcHRpb24gYXMgZXJyb3I6CiAgICAgICAgICAgIGlmIGZkIG5vdCBpbiBGRFMgb3Igbm90IEZEU1tmZF1bInVuY2VydGFpbkNsb3NlIl06CiAgICAgICAgICAgICAgICBjbG9zZV9lcnJvcigiZGVzY3JpcHRvciBjbGVhbnVwIGJvb2trZWVwaW5nIixlcnJvcikKCmRlZiBwcmVzZXJ2ZV9pbmhlcml0ZWRfbGltaXRzKCk6CiAgICBzcGVjcz0oKCJBUyIscmVzb3VyY2UuUkxJTUlUX0FTLDI2ODQzNTQ1NiwyNjg0MzU0NTYpLAogICAgICAgICAgICgiQ1BVIixyZXNvdXJjZS5STElNSVRfQ1BVLDE1LDE4KSwKICAgICAgICAgICAoIk5PRklMRSIscmVzb3VyY2UuUkxJTUlUX05PRklMRSw2NCw2NCksCiAgICAgICAgICAgKCJGU0laRSIscmVzb3VyY2UuUkxJTUlUX0ZTSVpFLDI2MjE0NCwyNjIxNDQpLAogICAgICAgICAgICgiQ09SRSIscmVzb3VyY2UuUkxJTUlUX0NPUkUsMCwwKSkKICAgIGZvciBuYW1lLGtpbmQsc29mdF9jYXAsaGFyZF9jYXAgaW4gc3BlY3M6CiAgICAgICAgYmVmb3JlPXJlc291cmNlLmdldHJsaW1pdChraW5kKQogICAgICAgIG5lZWQoYWxsKHR5cGUodikgaXMgaW50IGFuZCAodj49MCBvciB2PT1yZXNvdXJjZS5STElNX0lORklOSVRZKQogICAgICAgICAgICAgICAgIGZvciB2IGluIGJlZm9yZSksInJlY29nbml6ZWQgaW5oZXJpdGVkIGxpbWl0IHBhaXIiKQogICAgICAgIGhhcmQ9aGFyZF9jYXAgaWYgYmVmb3JlWzFdPT1yZXNvdXJjZS5STElNX0lORklOSVRZIGVsc2UgbWluKGJlZm9yZVsxXSxoYXJkX2NhcCkKICAgICAgICBzb2Z0PW1pbihzb2Z0X2NhcCxoYXJkKSBpZiBiZWZvcmVbMF09PXJlc291cmNlLlJMSU1fSU5GSU5JVFkgZWxzZSBtaW4oYmVmb3JlWzBdLHNvZnRfY2FwLGhhcmQpCiAgICAgICAgTElNSVRfT0JTRVJWQVRJT05TLmFwcGVuZCh7Im5hbWUiOm5hbWUsInNvZnRDZWlsaW5nIjpzb2Z0X2NhcCwiaGFyZENlaWxpbmciOmhhcmRfY2FwLAogICAgICAgICAgICAiYmVmb3JlIjpbc3RyKHYpIGZvciB2IGluIGJlZm9yZV0sInJlcXVlc3RlZCI6W3N0cihzb2Z0KSxzdHIoaGFyZCldLCJhcHBsaWVkIjpOb25lfSkKICAgIGZvciAoX25hbWUsa2luZCxfc29mdCxfaGFyZCkscm93IGluIHppcChzcGVjcyxMSU1JVF9PQlNFUlZBVElPTlMpOgogICAgICAgIHBhaXI9dHVwbGUoaW50KHYpIGZvciB2IGluIHJvd1sicmVxdWVzdGVkIl0pCiAgICAgICAgcmVzb3VyY2Uuc2V0cmxpbWl0KGtpbmQscGFpcikKICAgICAgICBhY3R1YWw9cmVzb3VyY2UuZ2V0cmxpbWl0KGtpbmQpCiAgICAgICAgcm93WyJhcHBsaWVkIl09W3N0cih2KSBmb3IgdiBpbiBhY3R1YWxdCiAgICAgICAgbmVlZChhY3R1YWw9PXBhaXIsImV4YWN0IGFwcGxpZWQgbm9uLXJhaXNpbmcgcmVzb3VyY2UgcGFpciIpCgpkZWYgbmFtZXMoZmQpOgogICAgZ2xvYmFsIFNDQU5ORVIKICAgIGNoZWNrX3RpbWUoKQogICAgbmVlZChTQ0FOTkVSIGlzIE5vbmUgYW5kIE9SUEhBTiBpcyBOb25lIGFuZCBsZW4oRkRTKTw0OCwKICAgICAgICAgIm9uZSBzY2FubmVyIHdpdGhpbiB1bmNoYW5nZWQgb3duZWQtaGFuZGxlIGJvdW5kIikKICAgIGVudHJ5PXsiaXRlcmF0b3IiOk5vbmUsInVuY2VydGFpbkNsb3NlIjpGYWxzZX0KICAgIHByZXZpb3VzPXNpZ25hbC5wdGhyZWFkX3NpZ21hc2soc2lnbmFsLlNJR19CTE9DSyxPV05FRF9TSUdOQUxTKQogICAgdHJ5OgogICAgICAgIFNDQU5ORVI9ZW50cnkKICAgICAgICB0cnk6CiAgICAgICAgICAgIGVudHJ5WyJpdGVyYXRvciJdPW9zLnNjYW5kaXIoZmQpCiAgICAgICAgZXhjZXB0IEJhc2VFeGNlcHRpb246CiAgICAgICAgICAgIFNDQU5ORVI9Tm9uZQogICAgICAgICAgICByYWlzZQogICAgZmluYWxseToKICAgICAgICBzaWduYWwucHRocmVhZF9zaWdtYXNrKHNpZ25hbC5TSUdfU0VUTUFTSyxwcmV2aW91cykKICAgIGZvdW5kPVtdCiAgICB0cnk6CiAgICAgICAgZm9yIGl0ZW0gaW4gZW50cnlbIml0ZXJhdG9yIl06CiAgICAgICAgICAgIGNoZWNrX3RpbWUoKQogICAgICAgICAgICBuZWVkKGxlbihmb3VuZCk8Niwic2l4LW5hbWUgYm91bmQgYmVmb3JlIGFwcGVuZCIpCiAgICAgICAgICAgIGZvdW5kLmFwcGVuZChpdGVtLm5hbWUpCiAgICBmaW5hbGx5OgogICAgICAgIGNsb3NlX3NjYW5uZXIoKQogICAgcmV0dXJuIHNvcnRlZChmb3VuZCkKCg=="
REAL_LIMITS=[]
RESULT={"schema":"pinkha-gnu5-installer-custody-synthetic10-v1",
        "status":"FAIL_SYNTHETIC_CUSTODY_CONTROLS","source":SOURCE_PIN,
        "helpers":HELPER_PIN,"cases":[],"syntheticOnly":True,
        "actualInstallerInvoked":False,"actualTargetFiles":0,"children":0,
        "GNUCommands":0,"runtimeGrant":False}

def require(value,message):
    if not value: raise RuntimeError("GNU synthetic controls: "+message)

def tick():
    require(time.monotonic()<DEADLINE,"original eight-second deadline")

def interrupted(number,_frame):
    raise RuntimeError("synthetic control signal "+str(number))

def apply_real_limits():
    for name,kind,cap in (("AS",resource.RLIMIT_AS,268435456),
                          ("CPU",resource.RLIMIT_CPU,6),
                          ("FSIZE",resource.RLIMIT_FSIZE,0),
                          ("CORE",resource.RLIMIT_CORE,0),
                          ("NOFILE",resource.RLIMIT_NOFILE,32)):
        old=resource.getrlimit(kind)
        hard=cap if old[1]==resource.RLIM_INFINITY else min(old[1],cap)
        soft=hard if old[0]==resource.RLIM_INFINITY else min(old[0],hard)
        resource.setrlimit(kind,(soft,hard))
        require(resource.getrlimit(kind)==(soft,hard),"non-raising actual "+name)
        REAL_LIMITS.append({"name":name,"before":[str(x) for x in old],
                            "applied":[str(soft),str(hard)]})

class RegistrationFailure(MemoryError): pass
class CloseFailure(OSError): pass
class MaskFailure(RuntimeError): pass
class IterationFailure(RuntimeError): pass
class ScannerCloseFailure(OSError): pass

class RejectRegistration(dict):
    def __setitem__(self,key,value):
        raise RegistrationFailure("injected registration failure")

class FakeSignal:
    SIGALRM,SIGTERM,SIGINT=14,15,2
    SIG_BLOCK,SIG_SETMASK=0,2
    def __init__(self):
        self.current=set()
        self.fail_restore=False
    def pthread_sigmask(self,how,value):
        tick()
        old=set(self.current)
        require(how in (self.SIG_BLOCK,self.SIG_SETMASK),"closed fake mask operation")
        require(set(value)<={14,15,2},"only three fake ownership signals")
        if how==self.SIG_BLOCK: self.current.update(value)
        else:
            self.current=set(value)
            if self.fail_restore:
                self.fail_restore=False
                raise MaskFailure("injected pending restore failure")
        return old

class FakeEntry:
    def __init__(self,name): self.name=name

class FakeScanner:
    def __init__(self,owner):
        self.owner=owner
        self.index=0
        self.closed=False
    def __iter__(self): return self
    def __next__(self):
        tick()
        require(not self.closed,"scanner not already closed")
        if self.owner.fail_iteration and self.index==1:
            raise IterationFailure("injected iterator failure")
        if self.index>=2: raise StopIteration
        self.index+=1
        return FakeEntry("item"+str(self.index))
    def close(self):
        tick()
        require(not self.closed,"no retry of possibly closed scanner")
        self.closed=True
        self.owner.scanner_closes+=1
        if self.owner.fail_scanner_close:
            raise ScannerCloseFailure("injected uncertain scanner close")

class FakeOS:
    O_CLOEXEC=524288
    def __init__(self,signals):
        self.signals=signals
        self.live=set()
        self.opens=[]
        self.closes=[]
        self.fail_close=set()
        self.scanners=[]
        self.scanner_closes=0
        self.fail_iteration=False
        self.fail_scanner_close=False
        self.fail_mask_after_scandir=False
    def open(self,path,flags,mode=0o600,dir_fd=None):
        tick()
        require(path=="declared-input" and dir_fd==3 and
                flags & self.O_CLOEXEC and mode==0o600,"closed fake open")
        fd=100+len(self.opens)
        self.opens.append(fd)
        self.live.add(fd)
        return fd
    def close(self,fd):
        tick()
        require(fd in self.live,"only a live owned fake FD; no repeated or foreign close")
        self.closes.append(fd)
        self.live.remove(fd)
        if fd in self.fail_close:
            raise CloseFailure("injected uncertain descriptor close")
    def scandir(self,fd):
        tick()
        require(fd in self.live,"fake scanner uses the actual owned parent")
        scanner=FakeScanner(self)
        self.scanners.append(scanner)
        if self.fail_mask_after_scandir:
            self.signals.fail_restore=True
        return scanner
    def __getattr__(self,name):
        raise RuntimeError("unpermitted actual OS surface: "+name)

class FakeResource:
    RLIM_INFINITY=-1
    RLIMIT_AS,RLIMIT_CPU,RLIMIT_NOFILE,RLIMIT_FSIZE,RLIMIT_CORE=1,2,3,4,5
    def __init__(self):
        self.pairs={1:(134217728,201326592),2:(4,10),3:(8,16),4:(-1,-1),5:(0,-1)}
        self.sets=[]
        self.corrupt_readback=False
    def getrlimit(self,kind):
        tick()
        if self.corrupt_readback and self.sets and self.sets[-1][0]==kind:
            pair=self.pairs[kind]
            return (pair[0]+1,pair[1]+1)
        return self.pairs[kind]
    def setrlimit(self,kind,pair):
        tick()
        require(kind in self.pairs,"fixed fake resource")
        self.sets.append((kind,pair))
        self.pairs[kind]=pair

def forbidden(*args,**kwargs):
    raise RuntimeError("no imports or target file/code surfaces in selected helpers")

def load_helpers():
    tick()
    raw=base64.b64decode(HELPER_BASE64,validate=True)
    require(base64.b64encode(raw).decode("ascii")==HELPER_BASE64 and
            len(raw)==HELPER_PIN["bytes"] and
            hashlib.sha256(raw).hexdigest()==HELPER_PIN["sha256"] and
            hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
            ==HELPER_PIN["gitBlob"],"whole pinned helper bytes")
    return compile(raw,"<exact-gnu-installer-custody-helpers>","exec")

PROGRAM=None

def fresh(reject=False):
    signals=FakeSignal()
    operating=FakeOS(signals)
    limits=FakeResource()
    safe=dict(vars(builtins))
    safe.update({"__import__":forbidden,"open":forbidden,"exec":forbidden,
                 "eval":forbidden,"input":forbidden})
    scope={"__name__":"gnu_custody_synthetic_controls","__builtins__":safe,
           "os":operating,"signal":signals,"resource":limits,"time":time,
           "DEADLINE":DEADLINE,"FDS":RejectRegistration() if reject else {},
           "ORPHAN":None,"SCANNER":None,"CLOSE_ERRORS":[],"LIMIT_OBSERVATIONS":[],
           "OWNED_SIGNALS":{14,15,2}}
    exec(PROGRAM,scope,scope)
    return scope,operating,signals,limits

def expect(kind,call):
    try: call()
    except BaseException as error:
        require(type(error) is kind,"exact expected exception "+kind.__name__)
        return error
    raise RuntimeError("missing expected "+kind.__name__)

def opened(scope):
    return scope["own_open"]("declared-input",0,0o600,dir_fd=3)

def finish(name,scope,operating,signals,expected_calls,expected_fds,expected_scanners):
    tick()
    state=scope["custody"]()
    require(operating.closes==expected_calls and
            state["ownedDescriptors"]==expected_fds and
            state["ownedScanners"]==expected_scanners and
            not signals.current,"exact custody, close sequence and mask restoration")
    require(3 not in operating.closes,"foreign synthetic parent never closed")
    RESULT["cases"].append({"name":name,"status":"PASS_SYNTHETIC_ONLY",
        "openCalls":list(operating.opens),"closeCalls":list(operating.closes),
        "scannerCreations":len(operating.scanners),"scannerCloseCalls":operating.scanner_closes,
        "custody":state,"limitObservations":scope["LIMIT_OBSERVATIONS"]})

def successful_owned_cleanup():
    s,o,g,r=fresh()
    require(opened(s)==100 and opened(s)==101,"two distinct owned opens")
    s["cleanup"]();s["cleanup"]()
    require(s["custody"]()["allClosed"] and not o.live,"successful exact closure")
    finish("successful_owned_cleanup",s,o,g,[100,101],0,0)

def failed_registration_closes_once():
    s,o,g,r=fresh(True)
    expect(RegistrationFailure,lambda:opened(s))
    s["cleanup"]();s["cleanup"]()
    require(s["custody"]()["allClosed"] and not o.live,"registration failure closed once")
    finish("failed_registration_closes_once",s,o,g,[100],0,0)

def registration_and_close_uncertainty():
    s,o,g,r=fresh(True);o.fail_close.add(100)
    expect(RegistrationFailure,lambda:opened(s))
    s["cleanup"]();s["cleanup"]()
    state=s["custody"]()
    require(not state["allClosed"] and len(state["uncertainDescriptors"])==1
            and len(state["closeErrors"])==1,"unregistered uncertainty remains")
    finish("registration_and_close_uncertainty",s,o,g,[100],1,0)

def normal_close_uncertainty():
    s,o,g,r=fresh();fd=opened(s);o.fail_close.add(fd)
    expect(CloseFailure,lambda:s["close"](fd))
    s["cleanup"]();s["cleanup"]()
    state=s["custody"]()
    require(not state["allClosed"] and len(state["uncertainDescriptors"])==1
            and len(state["closeErrors"])==1,"normal uncertainty remains")
    finish("normal_close_uncertainty",s,o,g,[100],1,0)

def foreign_descriptor_refuses():
    s,o,g,r=fresh()
    error=expect(RuntimeError,lambda:s["close"](3))
    require("only close a registered" in str(error),"actual foreign-FD refusal")
    s["cleanup"]()
    require(s["custody"]()["allClosed"],"foreign descriptor untouched")
    finish("foreign_descriptor_refuses",s,o,g,[],0,0)

def pending_open_mask_failure_keeps_custody():
    s,o,g,r=fresh();g.fail_restore=True
    expect(MaskFailure,lambda:opened(s))
    require(100 in s["FDS"] and s["ORPHAN"] is None and not o.closes,
            "pending exception delivered after open registration")
    s["cleanup"]()
    require(s["custody"]()["allClosed"],"registered pending open closed")
    finish("pending_open_mask_failure_keeps_custody",s,o,g,[100],0,0)

def iterator_failure_closes_once():
    s,o,g,r=fresh();fd=opened(s);o.fail_iteration=True
    expect(IterationFailure,lambda:s["names"](fd))
    require(o.scanner_closes==1 and s["SCANNER"] is None,"failed iterator closes once")
    s["cleanup"]()
    require(s["custody"]()["allClosed"],"iterator failure has no lost custody")
    finish("iterator_failure_closes_once",s,o,g,[100],0,0)

def uncertain_scanner_close_never_repeats():
    s,o,g,r=fresh();fd=opened(s);o.fail_scanner_close=True
    expect(ScannerCloseFailure,lambda:s["names"](fd))
    s["cleanup"]();s["cleanup"]()
    state=s["custody"]()
    require(o.scanner_closes==1 and state["uncertainScannerClose"] and
            not state["allClosed"] and len(state["closeErrors"])==1,
            "uncertain scanner preserved without retry")
    finish("uncertain_scanner_close_never_repeats",s,o,g,[100],0,1)

def pending_scanner_mask_failure_keeps_custody():
    s,o,g,r=fresh();fd=opened(s);o.fail_mask_after_scandir=True
    expect(MaskFailure,lambda:s["names"](fd))
    require(s["SCANNER"] is not None and o.scanner_closes==0,
            "pending exception after scanner registration")
    s["cleanup"]()
    require(o.scanner_closes==1 and s["custody"]()["allClosed"],"registered scanner closed")
    finish("pending_scanner_mask_failure_keeps_custody",s,o,g,[100],0,0)

def inherited_limits_and_actual_readback():
    s,o,g,r=fresh()
    original=dict(r.pairs)
    s["preserve_inherited_limits"]()
    expected=[(1,(134217728,201326592)),(2,(4,10)),(3,(8,16)),
              (4,(262144,262144)),(5,(0,0))]
    require(r.sets==expected,"tighter inherited values retained; unbounded values capped")
    require(len(s["LIMIT_OBSERVATIONS"])==5 and all(
        row["requested"]==row["applied"] for row in s["LIMIT_OBSERVATIONS"]),
        "all exact applied limit observations")
    bad,bo,bg,br=fresh();br.corrupt_readback=True
    error=expect(RuntimeError,bad["preserve_inherited_limits"])
    require("exact applied non-raising" in str(error) and len(br.sets)==1,
            "wrong actual limit readback refuses before remaining sets")
    require(s["custody"]()["allClosed"] and not bad["custody"]()["ownedDescriptors"],
            "limit controls have no target descriptors")
    finish("inherited_limits_and_actual_readback",s,o,g,[],0,0)

try:
    apply_real_limits()
    for number in (real_signal.SIGALRM,real_signal.SIGTERM,real_signal.SIGINT):
        real_signal.signal(number,interrupted)
    real_signal.setitimer(real_signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
    PROGRAM=load_helpers()
    for case in (successful_owned_cleanup,failed_registration_closes_once,
                 registration_and_close_uncertainty,normal_close_uncertainty,
                 foreign_descriptor_refuses,pending_open_mask_failure_keeps_custody,
                 iterator_failure_closes_once,uncertain_scanner_close_never_repeats,
                 pending_scanner_mask_failure_keeps_custody,inherited_limits_and_actual_readback):
        tick();case()
    require(len(RESULT["cases"])==10,"all ten exact focused controls")
    tick()
    RESULT["status"]="PASS_SYNTHETIC_CUSTODY_CONTROLS_ONLY"
except BaseException as error:
    RESULT["error"]=type(error).__name__+": "+str(error)[:1024]
finally:
    RESULT["resourceLimits"]=REAL_LIMITS
    RESULT["seconds"]=time.monotonic()-START
    if RESULT["seconds"]>=8:
        RESULT["status"]="FAIL_SYNTHETIC_CUSTODY_CONTROLS"
        RESULT.setdefault("error","absolute deadline")
    encoded=(json.dumps(RESULT,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode("utf-8")
    require(len(encoded)<=MAX_STDOUT,"bounded original JSON stdout")
    sys.stdout.buffer.write(encoded);sys.stdout.flush()
if RESULT["status"]!="PASS_SYNTHETIC_CUSTODY_CONTROLS_ONLY":raise SystemExit(1)
tick()
real_signal.setitimer(real_signal.ITIMER_REAL,0)
