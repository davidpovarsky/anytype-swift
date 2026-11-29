"""Exact installed causal6 entry; same-PID isolation, no child or source writes."""
import os
import sys

# The direct provider entry is ordinary Python. Replace this same process once.
if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
    if len(sys.argv) != 1:
        raise RuntimeError("causal6 entry: closed initial arguments")
    source_path=os.path.abspath(__file__)
    if os.path.basename(source_path)!="enter_causal6_sdk827.py":
        raise RuntimeError("causal6 entry: fixed entry basename")
    os.execv(sys.executable,[sys.executable,"-I","-B",source_path,
                            "--same-pid",str(os.getpid())])
    raise RuntimeError("causal6 entry: same-PID exec unexpectedly returned")

import base64
import hashlib
import json
from pathlib import PurePosixPath
import resource
import signal
import stat
import time

INSTALLATION_RAW_B64 = "eyJhbGxGRHNDbG9zZWQiOnRydWUsImFsbFdob2xlQnl0ZXNBbmRGdWxsMTFFeGFjdCI6dHJ1ZSwiY2hpbGRyZW5TdGFydGVkIjowLCJjb21waWxlT25seVB5dGhvbkNvdW50IjozLCJjb21waWxlckludm9jYXRpb25zIjowLCJjcmVhdGVkIjpbIi92YXIvbGliL3BpbmtoYS13MS1jYXVzYWw2LWNvbXBvbmVudC0yMDI2MTEyOS1zaG0tcHJlcGFyYXRpb24yIiwiL3Zhci9saWIvcGlua2hhLXcxLWNhdXNhbDYtY29tcG9uZW50LTIwMjYxMTI5LXNobS1wcmVwYXJhdGlvbjIvcXVhbGlmeV9jYXVzYWw2LnB5IiwiL3Zhci9saWIvcGlua2hhLXcxLWNhdXNhbDYtY29tcG9uZW50LTIwMjYxMTI5LXNobS1wcmVwYXJhdGlvbjIvY2F1c2FsNl9ib3VuZGFyeS5weSIsIi92YXIvbGliL3BpbmtoYS13MS1jYXVzYWw2LWNvbXBvbmVudC0yMDI2MTEyOS1zaG0tcHJlcGFyYXRpb24yL293bmVkX2NvbW1hbmRzLnB5IiwiL3Zhci9saWIvcGlua2hhLXcxLWNhdXNhbDYtY29tcG9uZW50LTIwMjYxMTI5LXNobS1wcmVwYXJhdGlvbjIvY2FwdHVyZS1wYWNrZXQuanNvbiIsIi92YXIvbGliL3BpbmtoYS13MS1jYXVzYWw2LWNvbXBvbmVudC0yMDI2MTEyOS1zaG0tcHJlcGFyYXRpb24yL3NvdXJjZS1jbG9zdXJlLmpzb24iLCIvdmFyL2xpYi9waW5raGEtdzEtY2F1c2FsNi1jb21wb25lbnQtMjAyNjExMjktc2htLXByZXBhcmF0aW9uMi9jb21waWxlci1tb2RlbC5qc29uIiwiL3Zhci9saWIvcGlua2hhLXcxLWNhdXNhbDYtY29tcG9uZW50LTIwMjYxMTI5LXNobS1wcmVwYXJhdGlvbjIvY2FwdHVyZS1vcmlnaW5hbC10b29sLmpzb24iXSwiZmlsZXMiOlt7ImJ5dGVzIjo3OTc2MSwiZ2l0QmxvYiI6IjNjMzgwZTk5M2IwZGYzNzFjYTE1YWIwODcwYTBkMWYzMmJmNGE3NjkiLCJpZGVudGl0eSI6WzIwNDksMjkwMjAxOCwzMzE1MiwwLDAsMSw3OTc2MSwxNjAsMTc5NTk0NjA5NDc1MDQ4NTE1OCwxNzk1OTQ2MDk0NzUyNDg1MTcwLDE3OTU5NDYwOTQ3NTI0ODUxNzBdLCJwYXRoIjoiL3Zhci9saWIvcGlua2hhLXcxLWNhdXNhbDYtY29tcG9uZW50LTIwMjYxMTI5LXNobS1wcmVwYXJhdGlvbjIvcXVhbGlmeV9jYXVzYWw2LnB5Iiwic2hhMjU2IjoiNjBjNDhiYWUwNTUyMjViMzcxODk3MTIzYjRjOTFiYWQ3MzYxOTU0ZDMzMTg1YjliNjNmNjBmMGNlYWZhZjRmZiJ9LHsiYnl0ZXMiOjQ2OTM4LCJnaXRCbG9iIjoiZmI2NmVkODRhOWMwNjdkMDFhMDYzYzkyZmRmZjU3MDNlMTQwMGQ2MiIsImlkZW50aXR5IjpbMjA0OSwyOTAyMDE5LDMzMTUyLDAsMCwxLDQ2OTM4LDk2LDE3OTU5NDYwOTQ3NTU0ODUxODgsMTc5NTk0NjA5NDc1NjI0MjIzMywxNzk1OTQ2MDk0NzU2MjQyMjMzXSwicGF0aCI6Ii92YXIvbGliL3BpbmtoYS13MS1jYXVzYWw2LWNvbXBvbmVudC0yMDI2MTEyOS1zaG0tcHJlcGFyYXRpb24yL2NhdXNhbDZfYm91bmRhcnkucHkiLCJzaGEyNTYiOiI0NmIwYzdiMWEzOTUzYzhlYjg5ZGM2NDY0YjBkYTg3ZDc1YTAyNmNiM2Y5YTVkMmEyNzNjNTllNGI2NTIzZDJjIn0seyJieXRlcyI6OTUyNywiZ2l0QmxvYiI6ImUyMTU1ZjM5NWU1ODM5YmEwZjhlZDQxZTEwNTdiOWEyMjg0MTVmMmMiLCJpZGVudGl0eSI6WzIwNDksMjkwMjAyMCwzMzE1MiwwLDAsMSw5NTI3LDI0LDE3OTU5NDYwOTQ3NTg0ODUyMDcsMTc5NTk0NjA5NDc1OTAzMDYxMCwxNzk1OTQ2MDk0NzU5MDMwNjEwXSwicGF0aCI6Ii92YXIvbGliL3BpbmtoYS13MS1jYXVzYWw2LWNvbXBvbmVudC0yMDI2MTEyOS1zaG0tcHJlcGFyYXRpb24yL293bmVkX2NvbW1hbmRzLnB5Iiwic2hhMjU2IjoiZjlkZTE4YzBmZGM4NzlmZjkxNmJhMzRlOWFmYTBkYTlkNmI5MTQ0NGVlYmZhMWU1YThkNmE1MGQzNTIzY2E1NiJ9LHsiYnl0ZXMiOjgwNzYwNywiZ2l0QmxvYiI6Ijg2MWExMTMzNDQxNDQxMTdlZmVhNmNkMjRmMTIyN2Q3MzEyM2E2YjMiLCJpZGVudGl0eSI6WzIwNDksMjkwMjAyMSwzMzE1MiwwLDAsMSw4MDc2MDcsMTU4NCwxNzk1OTQ2MDk0NzYwNDg1MjE5LDE3OTU5NDYwOTQ3NjQ3OTA0MDUsMTc5NTk0NjA5NDc2NDc5MDQwNV0sInBhdGgiOiIvdmFyL2xpYi9waW5raGEtdzEtY2F1c2FsNi1jb21wb25lbnQtMjAyNjExMjktc2htLXByZXBhcmF0aW9uMi9jYXB0dXJlLXBhY2tldC5qc29uIiwic2hhMjU2IjoiNTBhZjZlMjUwZGYwOTM2ZGVkNGZhZDdkMmUzMjcxMzZjZGUyZGFhNDU5NGEyMjhlYzc5MjcyN2MyZWJkNGQzYSJ9LHsiYnl0ZXMiOjU1NzQ0NCwiZ2l0QmxvYiI6IjFmMWVlNDJlOGM4NDVjOGUzMThiNTljNDk4MTdjMDEzMTA2YzYzZDIiLCJpZGVudGl0eSI6WzIwNDksMjkwMjAyMywzMzE1MiwwLDAsMSw1NTc0NDQsMTA5NiwxNzk1OTQ2MDk0NzcyNDg1MjkxLDE3OTU5NDYwOTQ3NzUyNDgzODgsMTc5NTk0NjA5NDc3NTI0ODM4OF0sInBhdGgiOiIvdmFyL2xpYi9waW5raGEtdzEtY2F1c2FsNi1jb21wb25lbnQtMjAyNjExMjktc2htLXByZXBhcmF0aW9uMi9zb3VyY2UtY2xvc3VyZS5qc29uIiwic2hhMjU2IjoiZjQ2MWZiZDM3YjJjMmEwZDZkMDAyN2M3M2FhMWM1YTIzMGU2NjM1YWY4ZGQ5ZTBmNzNhYzhiN2U5ODdmYzZkZCJ9LHsiYnl0ZXMiOjg1Mjg1NywiZ2l0QmxvYiI6IjViZGQwNGZiN2JmZjgxZTMzN2RiOTVlZTY2YmI0YWU3ZDUxOGI5ZDAiLCJpZGVudGl0eSI6WzIwNDksMjkwMjAyNCwzMzE1MiwwLDAsMSw4NTI4NTcsMTY3MiwxNzk1OTQ2MDk0NzgxNDg1MzQ2LDE3OTU5NDYwOTQ3ODUwNDUzNjcsMTc5NTk0NjA5NDc4NTA0NTM2N10sInBhdGgiOiIvdmFyL2xpYi9waW5raGEtdzEtY2F1c2FsNi1jb21wb25lbnQtMjAyNjExMjktc2htLXByZXBhcmF0aW9uMi9jb21waWxlci1tb2RlbC5qc29uIiwic2hhMjU2IjoiNmFkNTI2YTAxNzZkMTVmMDQ1YmQzZTNjOTY3OTU0NWI3ZmMzNmI5YjIwYWRhMzdkN2Y5ZDNmMGQ2ZGUwNzc1ZCJ9LHsiYnl0ZXMiOjI0NTYsImdpdEJsb2IiOiIxNDJkM2U4Zjk5OTY4ZGJjMzM4NmIyMjhmYjk3ZjJkZTVjM2NlMDllIiwiaWRlbnRpdHkiOlsyMDQ5LDI5MDIwMjcsMzMxNTIsMCwwLDEsMjQ1Niw4LDE3OTU5NDYwOTQ3OTQ0ODU0MjQsMTc5NTk0NjA5NDc5NDg2MDM4NiwxNzk1OTQ2MDk0Nzk0ODYwMzg2XSwicGF0aCI6Ii92YXIvbGliL3BpbmtoYS13MS1jYXVzYWw2LWNvbXBvbmVudC0yMDI2MTEyOS1zaG0tcHJlcGFyYXRpb24yL2NhcHR1cmUtb3JpZ2luYWwtdG9vbC5qc29uIiwic2hhMjU2IjoiNzJlMDdhODBmYjkyMTZmNWU5ZGRhMGVlM2E0Njc0ZmU1Mjk2OTFjYzE3NmUwOGEwNmM1ZWYzNjRhOGU1M2FjYiJ9XSwiZmluYWxSZXNvdXJjZXMiOnsiTWVtQXZhaWxhYmxlQnl0ZXMiOjM5NjMyMDc2ODAsIm93bmVkQWxsb2NhdGlvbkJ5dGVzIjoyMzc5Nzc2LCJyZW1haW5pbmdSZXNlcnZhdGlvbkJ5dGVzIjowLCJyb290RnJlZUJ5dGVzIjoxNzE4OTU2MDMyfSwiaW5pdGlhbFJlc291cmNlcyI6eyJNZW1BdmFpbGFibGVCeXRlcyI6Mzk2MzA3MjUxMiwib3duZWRBbGxvY2F0aW9uQnl0ZXMiOjAsInJlbWFpbmluZ1Jlc2VydmF0aW9uQnl0ZXMiOjAsInJvb3RGcmVlQnl0ZXMiOjE3MjEzMzU4MDh9LCJuYW1lcyI6WyJjYXB0dXJlLW9yaWdpbmFsLXRvb2wuanNvbiIsImNhcHR1cmUtcGFja2V0Lmpzb24iLCJjYXVzYWw2X2JvdW5kYXJ5LnB5IiwiY29tcGlsZXItbW9kZWwuanNvbiIsIm93bmVkX2NvbW1hbmRzLnB5IiwicXVhbGlmeV9jYXVzYWw2LnB5Iiwic291cmNlLWNsb3N1cmUuanNvbiJdLCJvdXRwdXRBbmRCdWlsZFJlbWFpbkFic2VudCI6dHJ1ZSwib3duZWRBbGxvY2F0aW9uQnl0ZXMiOjIzNzk3NzYsInBhcnNlZEpTT05Db3VudCI6NCwicGF5bG9hZEJ5dGVzIjoyMzU2NTkwLCJwcmVwYXJhdGlvbiI6Ii92YXIvbGliL3BpbmtoYS13MS1jYXVzYWw2LWNvbXBvbmVudC0yMDI2MTEyOS1zaG0tcHJlcGFyYXRpb24yIiwicHJlcGFyYXRpb25JZGVudGl0eSI6WzIwNDksMjkwMDgzMiwxNjgzMiwwLDAsMiw0MDk2LDgsMTc5NTk0NjA5NDc0NDQ4NTEyMiwxNzk1OTQ2MDk0Nzk0NDg1NDI0LDE3OTU5NDYwOTQ3OTQ0ODU0MjRdLCJwcmVwYXJhdGlvbk93bmVyIjpbMjA0OSwyOTAwODMyLDE2ODMyLDAsMF0sInJ1bnRpbWVHcmFudCI6ZmFsc2UsInNjaGVtYSI6InBpbmtoYS1jYXVzYWw2LXNkazgyNy1zZXZlbi1jb250cm9sLWluc3RhbGxhdGlvbi12MSIsInNlY29uZHMiOjAuMTM1NTM1MTM4NjU5MTc5Miwic291cmNlIjp7ImJ5dGVzIjozMTU5OTAxLCJnaXRCbG9iIjoiOTg2N2I5NDIzMmZlNmM5NmFlYTQ3ZTdjNzAzNDc0ZWQ5OGU5M2UzZSIsImlkZW50aXR5IjpbMjA0OSwyOTAyMDI2LDMzMTg4LDAsMCwxLDMxNTk5MDEsNjE3NiwxNzk1OTQ2MDk0NjE3NDg0MzU0LDE3OTU5NDYwNzkzMjEzOTE4NzIsMTc5NTk0NjA3OTMyMTM5MTg3Ml0sInBhdGgiOiIvdmFyL2xpYi9zZW50aW5lbHgvdXBsb2Fkcy92YXIvbGliL3NlbnRpbmVseC91cGxvYWRzL3BpbmtoYS13MS1jYXVzYWw2LXNkazgyNy1jb250cm9scy0yMDI2MTEyOS10cmFuc2ZlcjMvaW5zdGFsbF9jYXVzYWw2X3NkazgyN19jb250cm9scy5weSIsInNoYTI1NiI6IjE1ODZkYWRmNWViOWIwNDNiZmUzODBjYWZlZGYwOGE5ODRlMWFhOTYwN2IzN2U5ZWFjMDg0ZDgwNmZhYmY1YWMifSwic3RhdHVzIjoiUEFTU19FWENMVVNJVkVfU0VWRU5fQ09OVFJPTFNfU1lOVEFYX09OTFkiLCJ0ZXN0RXZlbnRzIjowfQ=="
INSTALLATION_PIN = {"gitBlob":"81518b6d231dccf3cc4553c6539e0a2a9a9e815c","bytes":4618,"sha256":"07e2fccd74cce1ab8eb9b431ce800f9468466ba1473de12d434ec3fb7176b7d9"}
EXPECTED_FILES = {"qualify_causal6.py":{"gitBlob":"3c380e993b0df371ca15ab0870a0d1f32bf4a769","bytes":79761,"sha256":"60c48bae055225b371897123b4c91bad7361954d33185b9b63f60f0ceafaf4ff"},"causal6_boundary.py":{"gitBlob":"fb66ed84a9c067d01a063c92fdff5703e1400d62","bytes":46938,"sha256":"46b0c7b1a3953c8eb89dc6464b0da87d75a026cb3f9a5d2a273c59e4b6523d2c"},"owned_commands.py":{"gitBlob":"e2155f395e5839ba0f8ed41e1057b9a228415f2c","bytes":9527,"sha256":"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56"},"capture-packet.json":{"gitBlob":"861a113344144117efea6cd24f1227d73123a6b3","bytes":807607,"sha256":"50af6e250df0936ded4fad7d2e327136cde2daa4594a228ec792727c2ebd4d3a"},"source-closure.json":{"gitBlob":"1f1ee42e8c845c8e318b59c49817c013106c63d2","bytes":557444,"sha256":"f461fbd37b2c2a0d6d0027c73aa1c5a230e6635af8dd9e0f73ac8b7e987fc6dd"},"compiler-model.json":{"gitBlob":"5bdd04fb7bff81e337db95ee66bb4ae7d518b9d0","bytes":852857,"sha256":"6ad526a0176d15f045bd3e3c9679545b7fc36b9b20ada37d7f9d3f0d6de0775d"},"capture-original-tool.json":{"gitBlob":"142d3e8f99968dbc3386b228fb97f2de5c3ce09e","bytes":2456,"sha256":"72e07a80fb9216f5e9dda0ee3a4674fe529691cc176e08a06c5ef364a8e53acb"}}
PREP = "/var/lib/pinkha-w1-causal6-component-20261129-shm-preparation2"
OUTPUT = "/var/lib/pinkha-w1-causal6-component-20261129-shm-attempt2"
BUILD = "/dev/shm/pinkha-w1-causal6-component-20261129-attempt2"
PARENT_SOURCE = PREP+"/qualify_causal6.py"
START = time.monotonic()
HANDLES = []
LINKS = []
FLAGS = os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
OLD_HANDLER = signal.getsignal(signal.SIGALRM)
OLD_TIMER = signal.getitimer(signal.ITIMER_REAL)
DEADLINE = START+min(10.0,OLD_TIMER[0] if OLD_TIMER[0]>0 else 10.0)

def need(ok,message):
    if not ok:
        raise RuntimeError("causal6 exact entry: "+message)

def check_time():
    need(time.monotonic()<DEADLINE,"ten-second pre-entry deadline")

def alarm(_number,_frame):
    raise TimeoutError("causal6 exact entry deadline")

def full(st):
    return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,
            st.st_size,st.st_blocks,st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns]

def unique(pairs):
    result={}
    for key,value in pairs:
        need(key not in result,"duplicate JSON key")
        result[key]=value
    return result

def bad_constant(value):
    raise RuntimeError("nonfinite installation JSON "+value)

def opened(parent,name,owner):
    check_time()
    before=os.stat(name,dir_fd=parent,follow_symlinks=False)
    need(stat.S_ISDIR(before.st_mode) and full(before)[:5]==owner,
         "physical ancestor owner")
    fd=os.open(name,FLAGS,dir_fd=parent)
    HANDLES.append(fd)
    need(full(os.fstat(fd))[:5]==owner and
         full(os.stat(name,dir_fd=parent,follow_symlinks=False))[:5]==owner,
         "physical ancestor descriptor binding")
    LINKS.append((parent,name,fd,owner))
    return fd

def names(fd):
    result=[]
    with os.scandir(fd) as entries:
        for entry in entries:
            check_time()
            need(len(result)<7,"seven-name bound before append")
            result.append(entry.name)
    need(sorted(result)==sorted(EXPECTED_FILES),"exact installed seven names")

def path_metadata(path):
    need(path.startswith("/") and str(PurePosixPath(path))==path and
         ".." not in path.split("/") and "\\" not in path,"closed physical check path")
    fd=os.open("/",os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        parts=path.split("/")[1:]
        for part in parts[:-1]:
            check_time()
            nxt=os.open(part,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
            os.close(fd)
            fd=nxt
        leaf=os.open(parts[-1],os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
        try:
            return full(os.fstat(leaf))
        finally:
            os.close(leaf)
    finally:
        os.close(fd)

def fresh_runtime():
    for path in (OUTPUT,BUILD):
        try:
            path_metadata(path)
        except FileNotFoundError:
            continue
        raise RuntimeError("causal6 entry: runtime namespace already exists")
    need(path_metadata("/dev/shm")[:5]==[31,1,17407,0,0],
         "same physical tmpfs parent; runtime mount/resources remain parent-owned")

need(sys.platform=="linux" and os.uname().machine=="aarch64" and
     os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,
     "existing root Oracle Linux/aarch64")
need(sys.flags.isolated==1 and sys.dont_write_bytecode and
     (len(sys.argv)==1 or (len(sys.argv)==3 and sys.argv[1]=="--same-pid" and
      sys.argv[2]==str(os.getpid()))),"direct isolated entry or one same-PID isolated re-entry")
need(os.path.basename(os.path.abspath(__file__))=="enter_causal6_sdk827.py",
     "fixed entry basename in both entry modes")
# Preserve the parent's required hard limits for the unchanged f9 child.
resource.setrlimit(resource.RLIMIT_AS,(268435456,4294967296))
resource.setrlimit(resource.RLIMIT_NOFILE,(64,256))
resource.setrlimit(resource.RLIMIT_FSIZE,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
controller=None
installed=None
try:
    check_time()
    raw=base64.b64decode(INSTALLATION_RAW_B64,validate=True)
    need(len(raw)==INSTALLATION_PIN["bytes"]<=32768 and
         hashlib.sha256(raw).hexdigest()==INSTALLATION_PIN["sha256"] and
         hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
            ==INSTALLATION_PIN["gitBlob"],"exact original qualified installation stdout bytes")
    installed=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=bad_constant)
    need(installed["schema"]=="pinkha-causal6-sdk827-seven-control-installation-v1" and
         installed["status"]=="PASS_EXCLUSIVE_SEVEN_CONTROLS_SYNTAX_ONLY" and
         installed["preparation"]==PREP and installed["payloadBytes"]==2356590 and
         installed["compileOnlyPythonCount"]==3 and installed["parsedJSONCount"]==4 and
         installed["childrenStarted"]==installed["compilerInvocations"]==installed["testEvents"]==0 and
         installed["runtimeGrant"] is False,"actual source-only installer outcome")
    for key in ("outputAndBuildRemainAbsent","allWholeBytesAndFull11Exact","allFDsClosed"):
        need(installed[key] is True,"original installer complete "+key)
    need(len(installed["files"])==7 and len(EXPECTED_FILES)==7 and
         installed["names"]==sorted(EXPECTED_FILES),"closed exact installed membership")
    rows={row["path"].rsplit("/",1)[1]:row for row in installed["files"]}
    need(len(rows)==7 and set(rows)==set(EXPECTED_FILES),"unique exact installed paths")
    need(type(installed["preparationIdentity"]) is list and
         len(installed["preparationIdentity"])==11 and
         all(type(x) is int and x>=0 for x in installed["preparationIdentity"]) and
         installed["preparationIdentity"][:5]==installed["preparationOwner"] and
         installed["preparationOwner"][0]==2049 and
         installed["preparationOwner"][2:]==[16832,0,0],"actual precise installed root identity")
    root=os.open("/",FLAGS)
    HANDLES.append(root)
    need(full(os.fstat(root))[:5]==[2049,2,16877,0,0],"ROOT owner")
    var=opened(root,"var",[2049,83656,16877,0,0])
    lib=opened(var,"lib",[2049,83657,16877,0,0])
    prep_name=PREP.rsplit("/",1)[1]
    prep=opened(lib,prep_name,installed["preparationOwner"])
    need(full(os.fstat(prep))==installed["preparationIdentity"],
         "exact original installation full eleven directory fields")
    names(prep)
    fresh_runtime()
    for name,wanted in EXPECTED_FILES.items():
        check_time()
        row=rows[name]
        need(row["path"]==PREP+"/"+name and
             all(row[key]==wanted[key] for key in ("bytes","sha256","gitBlob")) and
             type(row["identity"]) is list and len(row["identity"])==11 and
             all(type(x) is int and x>=0 for x in row["identity"]) and
             row["identity"][2:7]==[33152,0,0,1,row["bytes"]],
             "exact control source pin and precise original metadata")
        before=os.stat(name,dir_fd=prep,follow_symlinks=False)
        need(full(before)==row["identity"],"control pathname before open")
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK,
                   dir_fd=prep)
        try:
            need(full(os.fstat(fd))==row["identity"],"opened control identity")
            data=bytearray()
            while len(data)<=row["bytes"]:
                check_time()
                part=os.read(fd,min(65536,row["bytes"]+1-len(data)))
                if not part:
                    break
                data.extend(part)
                need(len(data)<=row["bytes"]<=2097152,"fixed control read ceiling")
            body=bytes(data)
            need(len(body)==row["bytes"] and hashlib.sha256(body).hexdigest()==row["sha256"] and
                 hashlib.sha1(b"blob "+str(len(body)).encode("ascii")+b"\0"+body).hexdigest()
                    ==row["gitBlob"],"complete current control SHA/Git bytes")
            need(full(os.fstat(fd))==row["identity"] and
                 full(os.stat(name,dir_fd=prep,follow_symlinks=False))==row["identity"],
                 "control full eleven fields unchanged after whole read")
            if name=="qualify_causal6.py":
                controller=compile(body,PARENT_SOURCE,"exec",dont_inherit=True)
        finally:
            os.close(fd)
    names(prep)
    for name,row in rows.items():
        check_time()
        need(full(os.stat(name,dir_fd=prep,follow_symlinks=False))==row["identity"],
             "all seven original full identities still exact at final handoff")
    need(full(os.fstat(prep))==installed["preparationIdentity"] and
         full(os.stat(prep_name,dir_fd=lib,follow_symlinks=False))==installed["preparationIdentity"],
         "preparation final eleven fields")
    for parent,name,fd,owner in LINKS:
        need(full(os.fstat(fd))[:5]==owner and
             full(os.stat(name,dir_fd=parent,follow_symlinks=False))[:5]==owner,
             "every physical ancestor binding unchanged")
    need(full(os.fstat(root))[:5]==[2049,2,16877,0,0] and
         full(os.lstat("/"))[:5]==[2049,2,16877,0,0],"ROOT final binding")
    fresh_runtime()
    need(controller is not None,"only exact parent source compiled for one handoff")
    os.fchdir(lib)
    check_time()
finally:
    for fd in reversed(HANDLES):
        os.close(fd)
    HANDLES.clear()
check_time()
signal.setitimer(signal.ITIMER_REAL,0)
signal.signal(signal.SIGALRM,OLD_HANDLER)
if OLD_TIMER[0]>0:
    remaining=OLD_TIMER[0]-(time.monotonic()-START)
    need(remaining>0,"original alarm has not expired during entry")
    signal.setitimer(signal.ITIMER_REAL,remaining,OLD_TIMER[1])
wanted=EXPECTED_FILES["qualify_causal6.py"]
sys.argv=[PARENT_SOURCE,"--source-bytes",str(wanted["bytes"]),
          "--source-sha256",wanted["sha256"],"--source-git-blob",wanted["gitBlob"],
          "--preparation-inode",str(installed["preparationOwner"][1])]
exec(controller,{"__name__":"__main__","__file__":PARENT_SOURCE,"__builtins__":__builtins__})
