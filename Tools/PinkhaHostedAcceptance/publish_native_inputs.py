#!/usr/bin/env python3
"""Publish exact qualified native-library inputs for the hosted App build.

This is an explicit development prerelease. It creates no application release,
Apple resource, signing identity, or TestFlight build. Existing assets are never
replaced. A partial publication is retained as a failed original outcome.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import sys
import time
import traceback
import urllib.parse
import urllib.request

sys.dont_write_bytecode = True
REPO = "davidpovarsky/anytype-swift"
MANIFEST = "e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07"
HELPER = Path("/tmp/pinkha-native64-resource-foreground-controls-20261129-4/owned73bb.py")
HELPER_SHA = "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"
FLOOR = 512 * 1024**2
RESERVE = 64 * 1024**2
LIMIT = 512 * 1024**2
DEADLINE = None
SSH = ["/usr/bin/ssh", "-T", "-o", "BatchMode=yes",
       "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=15",
       "-o", "ControlMaster=no", "-o", "ControlPath=none",
       "-o", "ControlPersist=no", "-o", "ClearAllForwardings=yes",
       "-o", "PermitLocalCommand=no", "scaleway-mac"]
GH = ["/usr/sbin/runuser", "-u", "ubuntu", "--", "/usr/local/bin/gh"]
MAC_PATH = "/Users/m1/builds/pinkha-native-e305-two-slice-assembly-20261129-1/Lib.xcframework.zip"
REMOTE_READER = r'''
import hashlib,json,os,stat,sys
path,size,expected=sys.argv[1],int(sys.argv[2]),sys.argv[3]
assert path=="/Users/m1/builds/pinkha-native-e305-two-slice-assembly-20261129-1/Lib.xcframework.zip"
fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
try:
 before=os.fstat(fd)
 assert stat.S_ISREG(before.st_mode) and before.st_size==size and 0<size<=512*1024**2
 digest=hashlib.sha256();count=0
 while True:
  block=os.read(fd,1024*1024)
  if not block:break
  count+=len(block);assert count<=size
  digest.update(block);sys.stdout.buffer.write(block)
 sys.stdout.buffer.flush()
 after=os.fstat(fd);named=os.lstat(path)
 fields=("st_dev","st_ino","st_size","st_mtime_ns","st_ctime_ns","st_mode","st_uid","st_gid","st_nlink")
 assert count==size and digest.hexdigest()==expected
 assert all(getattr(before,k)==getattr(after,k)==getattr(named,k) for k in fields)
finally:os.close(fd)
'''
def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def physical(p):
    p = Path(p)
    require(p.is_absolute() and str(p) == os.path.normpath(str(p)), "Canonical absolute path required")
    for ancestor in [*list(p.parents)[::-1], p]:
        if os.path.lexists(ancestor):
            require(not ancestor.is_symlink(), "Symlink path refused")
    return p

def digest(p):
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
    return h.hexdigest()

def bound(row, maximum=16*1024**2):
    p = physical(row["path"])
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NOATIME", 0))
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= maximum, "Bounded regular input required")
        with os.fdopen(fd, "rb", closefd=False) as f:
            b = f.read(maximum + 1)
        after = os.fstat(fd); named = p.lstat()
        keys = ("st_dev","st_ino","st_size","st_mtime_ns","st_ctime_ns","st_mode","st_uid","st_gid","st_nlink")
        require(all(getattr(before,k)==getattr(after,k)==getattr(named,k) for k in keys), "Input changed while read")
        require(len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"], "Whole input identity differs")
        return b
    finally:
        os.close(fd)

def original(row):
    data = base64.b64decode(row["base64"], validate=True)
    require(len(data)==row["bytes"] and hashlib.sha256(data).hexdigest()==row["sha256"], "Original provenance body differs")
    return data

def write(p, value):
    b = (json.dumps(value, indent=2, sort_keys=True)+"\n").encode()
    with Path(p).open("xb") as f:
        os.fchmod(f.fileno(), 0o644)
        f.write(b); f.flush(); os.fsync(f.fileno())
    return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}

def remaining():
    value=DEADLINE-time.monotonic()
    require(value>60,"Publication overall deadline reached; closure reserve retained")
    return value-60

def remote_asset(row, root):
    require(row["state"]=="uploaded", "Asset is not uploaded")
    url = row["browser_download_url"]
    parsed = urllib.parse.urlparse(url)
    require(parsed.scheme=="https" and parsed.netloc=="github.com"
            and parsed.path.startswith("/"+REPO+"/releases/download/pinkha-native-e30582913f15-")
            and not parsed.query and not parsed.fragment, "Unexpected remote native asset")
    stop = min(time.monotonic()+900, DEADLINE-60)
    h=hashlib.sha256();count=0
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Pinkha-native-input-verification"}),timeout=30) as response:
        final=urllib.parse.urlparse(response.geturl())
        require(final.scheme=="https" and (final.netloc=="github.com"
                or final.netloc.endswith(".githubusercontent.com")), "Unexpected asset redirect")
        while True:
            require(time.monotonic()<stop, "Native asset readback deadline")
            require(shutil.disk_usage(root).free>=FLOOR, "Oracle live floor crossed")
            block=response.read(1024**2)
            if not block:break
            count+=len(block);require(count<=row["size"]<=LIMIT, "Native asset exceeds declared size")
            h.update(block)
    require(count==row["size"], "Incomplete native asset readback")
    return {"url":url,"assetID":row["id"],"bytes":count,"sha256":h.hexdigest()}

def main():
    global DEADLINE
    DEADLINE=time.monotonic()+3600
    parser=argparse.ArgumentParser()
    parser.add_argument("--plan",type=Path,required=True)
    args=parser.parse_args()
    plan_path=physical(args.plan)
    require(plan_path.stat().st_size<=65536,"Plan size limit")
    plan_raw=plan_path.read_bytes();plan=json.loads(plan_raw)
    require(plan["schema"]=="pinkha-qualified-native-publication-v1" and plan["ready"] is True,"Inactive publication")
    require(re.fullmatch(r"[0-9a-f]{40}",plan["publishedSourceSHA"]),"Exact published source required")
    require(re.fullmatch(r"pinkha-native-e30582913f15-[0-9]{8}(?:-[a-z0-9]+)?",plan["releaseTag"]),"Scoped native prerelease tag required")
    archive=plan["archive"]
    require(archive["macPath"]==MAC_PATH and 0<archive["bytes"]<=LIMIT,"Exact assembled archive required")
    require(re.fullmatch(r"[0-9a-f]{64}",archive["sha256"]),"Exact archive SHA required")
    privacy_raw=bound(plan["privacyReview"],65536);privacy=json.loads(privacy_raw)
    require(privacy["publicPublicationAllowed"] is True and privacy["scope"]=="native-library-and-original-provenance-only","Actual asset privacy classification required")
    provenance_raw=bound(plan["provenance"]);provenance=json.loads(provenance_raw)
    require(provenance["schema"]=="pinkha-hosted-native-provenance-v1"
            and provenance["sourceManifestSHA256"]==MANIFEST
            and provenance["runtimeHelperSHA256"]=="780bf72cf3c3671351261e25f8f7325f1853aea60e4d1e714e86bf925579aa48"
            and provenance["buildDate"]=="2026-11-28","Current native provenance required")
    assembly_raw=original(provenance["assembly"]["receipt"])
    require(assembly_raw==bound(plan["assemblyReceipt"]),"Assembly original does not match selected packet")
    assembly=json.loads(assembly_raw)
    require(assembly["status"]=="PASS_ASSEMBLED_TWO_QUALIFIED_SLICES_NOT_APP_ACCEPTANCE"
            and assembly["sourceManifestSHA256"]==MANIFEST and assembly["allKnownGroupsClosed"] is True
            and not assembly.get("failure") and assembly["inputFrameworksUnchangedAfter"] is True
            and assembly["originalRetention"]==assembly["originalRetentionAfter"],"Closed qualified assembly required")
    require(assembly.get("archiveSHA256")==archive["sha256"] and assembly.get("archiveBytes")==archive["bytes"],"Archive differs from actual assembly")
    inventory=original(provenance["assembly"]["inventory"])
    require(hashlib.sha256(inventory).hexdigest()==assembly["frameworkInventorySHA256"],"Assembly inventory differs")
    require(set(provenance["slices"])=={"simulator","device"},"Both actual slices required")
    for role in ("simulator","device"):
        for name in ("receipt","command","log"):
            original(provenance["slices"][role][name])
    helper_raw=bound({"path":str(HELPER),"bytes":63344,"sha256":HELPER_SHA},65536)
    root=physical(plan["publicationRoot"])
    require(str(root).startswith("/var/lib/pinkha-native-assets-publication-20261129-"),"Scoped publication root required")
    require(not os.path.lexists(root),"Fresh publication root required")
    required=FLOOR+RESERVE+archive["bytes"]+len(provenance_raw)+8*1024**2
    free=shutil.disk_usage(root.parent).free
    require(free>=required,"Oracle capacity insufficient for exact native transfer")
    root.mkdir(mode=0o700);os.chown(root,1001,1002)
    commands=None;results=[];receipt={"status":"FAIL","planSHA256":hashlib.sha256(plan_raw).hexdigest(),
        "sourceCommit":plan["publishedSourceSHA"],"sourceManifestSHA256":MANIFEST,
        "requiredFreeBytes":required,"freeBytesBefore":free,
        "oracleFloorBytes":FLOOR,"concurrentReserveBytes":RESERVE,
        "releaseTag":plan["releaseTag"],"applicationRelease":False,"appleActions":0,
        "originalOwnedHelperSHA256":HELPER_SHA,"overallDeadlineSeconds":3600,"closureReserveSeconds":60,"commands":results}
    try:
        write(root/"plan.original.json",plan)
        with (root/"native-provenance.json").open("xb") as f:
            os.fchmod(f.fileno(), 0o644)
            f.write(provenance_raw)
        with (root/"privacy-review.original.json").open("xb") as f:f.write(privacy_raw)
        spec=importlib.util.spec_from_file_location("native_publication_original_owned_lifecycle",HELPER)
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
        # This is the already-used Oracle transfer floor, not a Mac compiler budget.
        helper.FLOOR=FLOOR
        commands=helper.Commands(root/"commands",root)
        def run(argv,label,timeout=120):
            try:
                log,row=commands.run(argv,label,timeout=min(timeout,remaining()),capacity=True)
            finally:
                result_path=commands.root/label/"result.json"
                if result_path.is_file():
                    require(result_path.stat().st_size<=65536,"Bounded original command result required")
                    results.append(json.loads(result_path.read_bytes()))
            return log
        command=shlex.join(["/opt/homebrew/opt/python@3.12/bin/python3.12","-c",REMOTE_READER,
                             MAC_PATH,str(archive["bytes"]),archive["sha256"]])
        binary_log=run(SSH+[command],"transfer-native-archive",900)
        require(binary_log.stat().st_size==archive["bytes"] and digest(binary_log)==archive["sha256"],"Whole copied native archive differs")
        asset=root/"Lib.xcframework.zip"
        # Keep the immutable original command log and create a second owned name;
        # this uses no duplicate archive allocation and replaces no existing file.
        os.link(binary_log,asset,follow_symlinks=False)
        os.chmod(asset,0o644,follow_symlinks=False)
        # Only this new owned log/asset inode changes mode; its bytes and
        # original log path remain exact. The ubuntu-owned parent is0700.
        repo=json.loads(run(GH+["api","repos/"+REPO],"verify-public-repository").read_bytes())
        require(repo["full_name"]==REPO and repo["private"] is False,"Expected public repository required")
        commit=json.loads(run(GH+["api","repos/"+REPO+"/git/commits/"+plan["publishedSourceSHA"]],"verify-source-commit").read_bytes())
        require(commit["sha"]==plan["publishedSourceSHA"],"Published source commit absent")
        releases=json.loads(run(GH+["api","repos/"+REPO+"/releases?per_page=100"],"verify-unused-native-tag").read_bytes())
        require(isinstance(releases,list) and len(releases)<100,"Complete bounded release list required")
        require(not any(x["tag_name"]==plan["releaseTag"] for x in releases),"Existing native release retained; overwrite refused")
        refs=json.loads(run(GH+["api","repos/"+REPO+"/git/matching-refs/tags/"+plan["releaseTag"]],
                            "verify-absent-native-tag-ref").read_bytes())
        require(isinstance(refs,list) and len(refs)<100,"Bounded matching native refs required")
        require(not any(x["ref"]=="refs/tags/"+plan["releaseTag"] for x in refs),
                "Existing native tag retained; implicit target substitution refused")
        body={"tag_name":plan["releaseTag"],"target_commitish":plan["publishedSourceSHA"],
              "name":"Pinkha current dual native library — development input",
              "body":"Exact qualified e305 simulator and device library inputs for the shared App build. "
                     "The provenance asset retains original assembly and native build evidence. "
                     "This prerelease is a development library input; it carries no App, runtime acceptance, Distribution or TestFlight claim.\n\n"
                     "Native source manifest: "+MANIFEST+"\nArchive SHA-256: "+archive["sha256"],
              "draft":False,"prerelease":True,"make_latest":"false"}
        write(root/"release-create.request.json",body)
        created=json.loads(run(GH+["api","--method","POST","repos/"+REPO+"/releases",
                                  "--input",str(root/"release-create.request.json")],"create-native-prerelease").read_bytes())
        require(created["tag_name"]==plan["releaseTag"] and created["prerelease"] is True
                and created["draft"] is False,"Created release identity differs")
        created_ref=json.loads(run(GH+["api","repos/"+REPO+"/git/ref/tags/"+plan["releaseTag"]],
                                   "verify-created-native-tag-ref").read_bytes())
        require(created_ref["ref"]=="refs/tags/"+plan["releaseTag"]
                and created_ref["object"]["type"]=="commit"
                and created_ref["object"]["sha"]==plan["publishedSourceSHA"],
                "Created native tag does not resolve to selected published source")
        receipt["createdTagRef"]=created_ref
        receipt["releaseID"]=created["id"];receipt["releaseURL"]=created["html_url"]
        for name in ("Lib.xcframework.zip","native-provenance.json"):
            run(GH+["release","upload",plan["releaseTag"],str(root/name),"--repo",REPO],
                "upload-"+("library" if name.endswith(".zip") else "provenance"),900)
        release=json.loads(run(GH+["api","repos/"+REPO+"/releases/"+str(created["id"])],"read-published-assets").read_bytes())
        require(release["prerelease"] is True and release["draft"] is False
                and release["tag_name"]==plan["releaseTag"],"Final native prerelease identity differs")
        assets={x["name"]:x for x in release["assets"]}
        require(len(release["assets"])==len(assets)==2 and set(assets)=={"Lib.xcframework.zip","native-provenance.json"},"Exact two native assets required")
        expected={"Lib.xcframework.zip":(archive["bytes"],archive["sha256"]),
                  "native-provenance.json":(len(provenance_raw),hashlib.sha256(provenance_raw).hexdigest())}
        readbacks={}
        for name,row in assets.items():
            require(row["size"]==expected[name][0],"Published asset size differs")
            readbacks[name]=remote_asset(row,root)
            require(readbacks[name]["sha256"]==expected[name][1],"Whole public asset readback differs")
        require(digest(asset)==archive["sha256"] and (root/"native-provenance.json").read_bytes()==provenance_raw,"Local upload inputs changed")
        receipt.update(status="PASS_PUBLISHED_QUALIFIED_NATIVE_INPUTS_NOT_APP_RELEASE",
                       assets=readbacks,freeBytesAfter=shutil.disk_usage(root).free,
                       ownedGroups=commands.groups,ownedAbsentGroups=sorted(commands.absent_groups))
    except BaseException as error:
        receipt.update(failure={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()},
                       freeBytesAfter=shutil.disk_usage(root).free)
        raise
    finally:
        if commands is not None:
            receipt["ownedGroups"]=commands.groups
            receipt["ownedAbsentGroups"]=sorted(commands.absent_groups)
        write(root/"receipt.json",receipt)
        print(json.dumps({"status":receipt["status"],"root":str(root),"releaseID":receipt.get("releaseID"),"failure":receipt.get("failure")}),flush=True)

if __name__=="__main__":
    main()
