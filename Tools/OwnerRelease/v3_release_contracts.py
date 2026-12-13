#!/usr/bin/env python3
"""Pure Release input, profile, binary and IPA boundaries; no subprocess or network.

This is new owner-specific verification wiring. It does not create profiles,
choose bundle identifiers, sign code, resolve dependencies or grant acceptance.
Original owner_signing.py and the current product admission remain authoritative.
"""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import os
import posixpath
from pathlib import Path, PurePosixPath
import plistlib
import re
import stat
import struct
import zipfile

# Explicit V3 successor; the historical release_contracts.py remains unchanged.
ORIGINAL_CONTRACTS_SHA256="73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59"
PROFILE_VERIFIER_KIND="associated-domains-scalar-wildcard-v1"

MIB=1024**2
GIB=1024**3
SCHEMA="pinkha-owner-release-request-v1"
TEAM="NA6HPWARQ2"
CERTIFICATE="644940FCF25D1730DBD1BF7596AEBA7229E2B8FD"
TARGETS=("Anytype","AnytypeShareExtension","AnytypeNotificationServiceExtension","AnytypeWidgetExtension")
# Exact current Release-MiniAppsOwner declarations; no deployment target is raised.
DEPLOYMENT_TARGETS={"Anytype":"27.0","AnytypeShareExtension":"17.0",
                    "AnytypeNotificationServiceExtension":"17.0","AnytypeWidgetExtension":"17.0"}
BUNDLE_PATHS={"Anytype":".","AnytypeShareExtension":"PlugIns/AnytypeShareExtension.appex",
             "AnytypeNotificationServiceExtension":"PlugIns/AnytypeNotificationServiceExtension.appex",
             "AnytypeWidgetExtension":"PlugIns/AnytypeWidgetExtension.appex"}
SOURCE_ENTITLEMENTS={"Anytype":"Config/Signing/AnytypeOwnerRelease.entitlements",
 "AnytypeShareExtension":"Config/Signing/AnytypeShareOwner.entitlements",
 "AnytypeNotificationServiceExtension":"Config/Signing/AnytypeNotificationOwner.entitlements"}
LOCK_PATH="Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
STAT_FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
MACHO_MAGICS={b"\xcf\xfa\xed\xfe",b"\xfe\xed\xfa\xcf",b"\xce\xfa\xed\xfe",b"\xfe\xed\xfa\xce",
 b"\xca\xfe\xba\xbe",b"\xbe\xba\xfe\xca",b"\xca\xfe\xba\xbf",b"\xbf\xba\xfe\xca"}
DEFAULT_LIMITS={"phaseSeconds":10800,"archiveSeconds":7200,"exportSeconds":900,
 "validationSeconds":600,"uploadSeconds":1200,"processingSeconds":600,
 "resolveSeconds":600,"perReadSeconds":60,"maxCommands":2048,"liveFloorBytes":2*GIB,
 "concurrentReserveBytes":128*MIB,"ownedGrowthBytes":48*GIB,
 "maxFileBytes":8*GIB,"maxArchiveBytes":16*GIB,"maxUncompressedBytes":24*GIB,
 "maxMembers":100000,"maxCodeObjects":384,"maxLogBytes":512*MIB}

def require(value,message):
    if not value: raise ValueError(message)

def relative(name):
    require(isinstance(name,str) and name and "\0" not in name and "\\" not in name,"Invalid relative member")
    p=PurePosixPath(name)
    require(not p.is_absolute() and p.as_posix()==name and all(x not in ("",".","..") for x in p.parts),
            "Member escapes its exact relative namespace")
    return p

def physical(path,directory=False):
    p=Path(path)
    require(p.is_absolute() and p==p.resolve(strict=True),"Physical absolute path required")
    mode=p.lstat().st_mode
    require(stat.S_ISDIR(mode) if directory else stat.S_ISREG(mode),"Physical kind differs")
    return p

def read(path,maximum=32*MIB,pulse=lambda:None):
    p=Path(path);pulse()
    fd=os.open(p,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    try:
        a=os.fstat(fd)
        require(stat.S_ISREG(a.st_mode) and a.st_size<=maximum,"Bounded regular input required")
        with os.fdopen(fd,"rb",closefd=False) as f: raw=f.read(maximum+1)
        b=os.fstat(fd);c=p.lstat()
        require(len(raw)==a.st_size and all(getattr(a,k)==getattr(b,k)==getattr(c,k) for k in STAT_FIELDS),
                "Input changed during whole read")
    finally: os.close(fd)
    pulse();return raw

def file_ref(path,maximum=16*GIB,pulse=lambda:None):
    p=Path(path);pulse()
    fd=os.open(p,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    try:
        a=os.fstat(fd)
        require(stat.S_ISREG(a.st_mode) and 0<=a.st_size<=maximum,"Bounded regular artifact required")
        h=hashlib.sha256();n=0
        with os.fdopen(fd,"rb",closefd=False) as f:
            while True:
                chunk=f.read(MIB)
                if not chunk: break
                pulse();h.update(chunk);n+=len(chunk)
        b=os.fstat(fd);c=p.lstat()
        require(n==a.st_size and all(getattr(a,k)==getattr(b,k)==getattr(c,k) for k in STAT_FIELDS),
                "Artifact changed during hashing")
    finally: os.close(fd)
    return {"path":str(p),"bytes":n,"sha256":h.hexdigest()}

def exact_ref(row,pulse=lambda:None,maximum=16*GIB):
    require(isinstance(row,dict) and type(row.get("bytes")) is int and
            re.fullmatch("[0-9a-f]{64}",row.get("sha256","")),"Whole original reference required")
    got=file_ref(physical(row["path"]),maximum,pulse)
    require(got=={k:row[k] for k in ("path","bytes","sha256")},"Whole original reference differs")
    return got

def json_ref(row,pulse=lambda:None,maximum=32*MIB):
    exact_ref(row,pulse,maximum);return json.loads(read(row["path"],maximum,pulse))

def ready_request(request):
    require(request.get("schema")==SCHEMA and request.get("ready") is True,
            "Inactive Release proposal: Root-qualified activation request is required")
    require(request.get("phase") in ("archive-export","asc-validation","asc-upload","asc-internal-delivery"),"Fixed Release phase required")
    auth=request.get("authorization",{})
    if request["phase"]=="archive-export":
        require(auth.get("archive") is True and auth.get("export") is True,"Separate archive/export authorization required")
    elif request["phase"]=="asc-validation": require(auth.get("ascValidation") is True,"ASC validation authorization required")
    elif request["phase"]=="asc-internal-delivery":
        require(auth.get("ascValidation") is True and auth.get("testFlightUpload") is False
                and request.get("postUpload",{}).get("authorization",{}).get("observeProcessing") is True
                and request["postUpload"]["authorization"].get("associateExistingInternalGroup") is True,
                "Explicit internal completion authorization required; no second upload")
    else: require(auth.get("testFlightUpload") is True and auth.get("ascValidation") is True,"Explicit TestFlight upload authorization required")
    require(request.get("ownerDecision",{}).get("confirmed") is True,"Final owner Bundle decision is absent")
    decision=request["ownerDecision"]
    require(decision.get("teamID")==TEAM and set(decision.get("bundleIDs",{}))==set(TARGETS),
            "Exact four-target final owner decision required")
    ids=[decision["bundleIDs"][target] for target in TARGETS]
    require(len(set(ids))==4 and all(re.fullmatch(r"[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)+",x) for x in ids),
            "Four explicit unique Bundle identifiers required")
    require(all(ids[0]+"."==x[:len(ids[0])+1] for x in ids[1:]),"Extensions must belong to the final main Bundle")
    require(decision.get("nativeAppGroup")=="group.io.anytype.app.NA6HPWARQ2"
            and decision.get("sharedAppGroup")=="group.com.itorah.shared","Original two-group architecture required")
    require(re.fullmatch("[0-9a-f]{40}",request["source"].get("commit","")) and
            re.fullmatch("[0-9a-f]{40}",request["source"].get("tree","")),"Exact reviewed Release source required")
    require(request.get("certificateSHA1")==CERTIFICATE,"Existing owner Apple Distribution identity required")
    require(set(request.get("profiles",{}))==set(TARGETS),"Every executable requires an explicit profile")
    for target,row in request["profiles"].items():
        require(row.get("qualified") is True and row.get("bundleID")==decision["bundleIDs"][target]
                and re.fullmatch("[0-9A-Fa-f-]{36}",row.get("uuid","")),"Current profile qualification required")
        require(row.get("kind")=="IOS_APP_STORE" and row.get("installed") is True,
                "Existing installed App Store profile required; installation is outside this runner")
    require(request["profiles"]["Anytype"].get("multicastQualified") is True,
            "Main profile must explicitly grant Multicast; current candidate does not")
    require(request.get("version") and re.fullmatch(r"\d+\.\d+(?:\.\d+)?",request["version"])
            and re.fullmatch(r"\d+(?:\.\d+){0,2}",request.get("build","")) and request["build"]!="0",
            "Explicit final version/build, never automatic numbering, required")
    limits=request.get("limits",{})
    require(set(limits)==set(DEFAULT_LIMITS),"Complete reviewed resource/time/count profile required")
    require(all(type(v) is int and v>0 for v in limits.values()),"Positive finite bounds required")
    require(limits["liveFloorBytes"]>=2*GIB and limits["concurrentReserveBytes"]>=128*MIB
            and limits["maxLogBytes"]<=512*MIB and limits["maxCodeObjects"]<=384
            and limits["maxMembers"]<=100000 and limits["maxCommands"]<=2048,
            "Original live floor and explicit upper bounds must remain")
    require(limits["phaseSeconds"]<=10800 and limits["archiveSeconds"]<=7200
            and limits["exportSeconds"]<=900 and limits["ownedGrowthBytes"]<=48*GIB,
            "Bounded owner Release profile exceeded")
    require(request["signingSession"]=="existing-pinned-ssh-m1","Only the previously qualified normal-owner signing context")
    require(request.get("profileMutation") is False and request.get("sourceMutation") is False
            and request.get("automaticProvisioning") is False and request.get("automaticVersioning") is False,
            "No source, profile, capability or automatic provisioning/version mutation")
    auth=request["authorization"]
    require(set(auth)=={"archive","export","ascValidation","testFlightUpload"},"Separate fixed activation gates")
    require(not auth["testFlightUpload"] or auth["ascValidation"],"Upload requires the validation gate")
    if auth["ascValidation"] or auth["testFlightUpload"]:
        asc=request.get("asc",{})
        require(re.fullmatch(r"\d+",asc.get("appID","")) and asc.get("bundleID")==ids[0],
                "Owner's exact ASC app and Bundle linkage required")
        require(re.fullmatch("[A-Z0-9]{10}",asc.get("apiKeyID",""))
                and re.fullmatch("[0-9a-fA-F-]{36}",asc.get("issuerID","")),
                "Existing nonsecret ASC key/issuer identifiers required; no credential payload")
    return request

def required_entitlements(owner,target):
    groups=[owner["nativeAppGroup"],owner["sharedAppGroup"]] if target=="Anytype" else (
        [owner["nativeAppGroup"]] if target in SOURCE_ENTITLEMENTS else None)
    result={"application-identifier":TEAM+"."+owner["bundleIDs"][target],
            "com.apple.developer.team-identifier":TEAM,"get-task-allow":False}
    if groups is not None: result["com.apple.security.application-groups"]=groups
    if target=="Anytype":
        result.update({"aps-environment":"production","com.apple.developer.networking.multicast":True,
         "com.apple.developer.usernotifications.communication":True,
         "com.apple.developer.associated-domains":["applinks:invite-stage.any.coop","applinks:invite.any.coop"]})
    return result

def permits(grant,value):
    if type(grant) is not type(value): return False
    if isinstance(value,str):
        if grant.endswith("*") and grant.count("*")==1: return value.startswith(grant[:-1]) and "*" not in value
        return grant==value
    if isinstance(value,list): return all(any(permits(g,x) for g in grant) for x in value)
    if isinstance(value,dict): return all(k in grant and permits(grant[k],x) for k,x in value.items())
    return grant==value

def permits_entitlement(key,grant,value):
    """Match the profile allowlist; signed entitlements remain exact elsewhere.

    R107's unchanged Apple-validated IPA pairs a scalar '*' for this one
    profile key with the two concrete signed applinks. Do not coerce another
    key, a non-wildcard grant, malformed values or a wildcard signed claim.
    """
    if key=="com.apple.developer.associated-domains" and type(grant) is str and grant=="*":
        return type(value) is list and bool(value) and all(
            type(item) is str and bool(item) and permits(grant,item) for item in value)
    return permits(grant,value)

def profile_check(profile,row,owner,target,now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    require(profile.get("UUID","").lower()==row["uuid"].lower() and profile.get("TeamIdentifier")==[TEAM],
            "Embedded profile UUID/Team differs from explicit target mapping")
    require(profile.get("Name")==row["name"] and "iOS" in profile.get("Platform",[]),"Profile identity/platform differs")
    for key in ("CreationDate","ExpirationDate"):
        require(isinstance(profile.get(key),dt.datetime),"Profile validity dates required")
    creation=profile["CreationDate"].replace(tzinfo=dt.timezone.utc) if profile["CreationDate"].tzinfo is None else profile["CreationDate"]
    expiry=profile["ExpirationDate"].replace(tzinfo=dt.timezone.utc) if profile["ExpirationDate"].tzinfo is None else profile["ExpirationDate"]
    require(creation<=now<expiry,"Profile is not currently valid")
    require("ProvisionedDevices" not in profile and not profile.get("ProvisionsAllDevices",False),
            "Only App Store distribution profiles, not device/enterprise substitutes")
    grants=profile.get("Entitlements",{})
    need=required_entitlements(owner,target)
    require(all(k in grants and permits_entitlement(k,grants[k],v) for k,v in need.items()),"Profile does not grant all required capabilities")
    require(grants["application-identifier"]==TEAM+"."+owner["bundleIDs"][target],
            "Explicit final Bundle profile required")
    certs=profile.get("DeveloperCertificates",[])
    require(certs and all(isinstance(x,bytes) for x in certs)
            and CERTIFICATE in [hashlib.sha1(x).hexdigest().upper() for x in certs],
            "Profile does not include the existing Apple Distribution certificate")
    return {"uuid":profile["UUID"],"name":profile["Name"],"bundleID":owner["bundleIDs"][target],
            "teamID":TEAM,"expires":expiry.isoformat(),"capabilities":need,
            "certificateSHA1":CERTIFICATE,"profileKind":"IOS_APP_STORE"}

def entitlement_check(signed,profile,expected,owner,target):
    need=required_entitlements(owner,target)
    require(all(expected.get(k)==v for k,v in need.items()),"Reviewed expected entitlements omit a required capability")
    require(signed==expected,"Effective signed entitlements differ from the complete reviewed set")
    require(all(k in profile["Entitlements"] and permits_entitlement(k,profile["Entitlements"][k],v) for k,v in signed.items()),
            "Signed entitlement is not allowed by the actual embedded profile")
    require(signed.get("get-task-allow") is False and signed.get("com.apple.security.get-task-allow",False) is False,
            "Distribution binary allows debugging")
    require(not any("*" in x for x in signed.get("keychain-access-groups",[])),"Signed keychain wildcard refused")
    return signed

def export_options_check(value,request):
    expected={"method":"app-store-connect","teamID":TEAM,"destination":"export",
              "signingStyle":"manual","signingCertificate":CERTIFICATE,
              "manageAppVersionAndBuildNumber":False,
              "provisioningProfiles":{request["ownerDecision"]["bundleIDs"][t]:request["profiles"][t]["uuid"] for t in TARGETS}}
    require(value==expected,"Exact local/manual four-profile export options required; MyTeam/upload/automatic refused")
    return expected

def plist_from_display(raw,allow_empty=False):
    require(len(raw)<=4*MIB,"Signature display bound")
    start=raw.find(b"<?xml")
    if start<0:
        require(allow_empty and b"<plist" not in raw and b"bplist" not in raw,"No complete XML signed entitlement plist")
        return {}
    end=raw.find(b"</plist>",start)
    require(end>=0 and raw.find(b"<?xml",start+1)<0,"One complete signed entitlement plist required")
    return plistlib.loads(raw[start:end+8])

def macho(path,pulse=lambda:None):
    """Parse actual load commands. No binary rewrite or executable invocation."""
    p=Path(path);fd=os.open(p,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
    try:
        before=os.fstat(fd);require(stat.S_ISREG(before.st_mode),"Regular binary")
        def get(offset,count):
            require(0<=offset<=before.st_size and 0<=count<=16*MIB and offset+count<=before.st_size,
                    "Mach-O range bound")
            pulse();b=os.pread(fd,count,offset);require(len(b)==count,"Short binary read");return b
        magic=get(0,min(4,before.st_size))
        if magic not in MACHO_MAGICS: return []
        offsets=[(0,before.st_size)]
        if magic in (b"\xca\xfe\xba\xbe",b"\xbe\xba\xfe\xca",b"\xca\xfe\xba\xbf",b"\xbf\xba\xfe\xca"):
            endian=">" if magic[:1]==b"\xca" else "<";wide=magic in (b"\xca\xfe\xba\xbf",b"\xbf\xba\xfe\xca")
            n=struct.unpack(endian+"I",get(4,4))[0];require(0<n<=8,"Fat binary architecture bound")
            offsets=[];entry_size=32 if wide else 20
            for i in range(n):
                ent=get(8+i*entry_size,entry_size)
                if wide: _,_,off,size,_,_=struct.unpack(endian+"IIQQII",ent)
                else: _,_,off,size,_=struct.unpack(endian+"IIIII",ent)
                require(off>=8+n*entry_size and size>0 and off+size<=before.st_size,"Fat slice outside binary")
                require(all(off+size<=x or x+y<=off for x,y in offsets),"Overlapping fat slices")
                offsets.append((off,size))
        rows=[]
        for off,size in offsets:
            head=get(off,min(32,size));mg=head[:4]
            require(mg in (b"\xcf\xfa\xed\xfe",b"\xfe\xed\xfa\xcf"),"Only actual 64-bit iOS binary allowed")
            endian="<" if mg==b"\xcf\xfa\xed\xfe" else ">"
            cpu,sub,kind,count,command_bytes,flags,reserved=struct.unpack(endian+"7I",head[4:32])
            require(cpu==0x0100000c and 0<count<=4096 and 32+command_bytes<=size
                    and command_bytes<=16*MIB,"Device ARM64/load-command identity required")
            commands=get(off+32,command_bytes);pos=0;platforms=[];uuids=[];signature=False;dependencies=[];rpaths=[]
            for _ in range(count):
                require(pos+8<=len(commands),"Truncated Mach-O command")
                cmd,length=struct.unpack(endian+"II",commands[pos:pos+8])
                require(length>=8 and pos+length<=len(commands),"Invalid Mach-O command span")
                body=commands[pos:pos+length]
                if cmd==0x32:
                    require(length>=24,"Build version truncated")
                    platform,minos,sdk,ntools=struct.unpack(endian+"4I",body[8:24])
                    require(length==24+ntools*8,"Build-version tools span")
                    platforms.append({"platform":platform,"minimumOS":minos,"sdk":sdk})
                if cmd in (0xc,0x80000018,0x8000001f,0x20,0x80000023,0x8000001c):
                    header=12 if cmd==0x8000001c else 24
                    require(length>=header,"Dynamic load command header truncated")
                    string_offset=struct.unpack(endian+"I",body[8:12])[0]
                    require(header<=string_offset<length,"Dynamic load string offset outside command")
                    terminator=body.find(b"\0",string_offset)
                    require(string_offset<terminator and terminator-string_offset<=4096,
                            "Bounded terminated dynamic load name required")
                    name=body[string_offset:terminator].decode("utf-8")
                    require(all(ord(x)>=32 for x in name),"Control characters in dynamic load name")
                    if cmd==0x8000001c: rpaths.append(name)
                    else: dependencies.append({"path":name,"command":cmd,"weak":cmd==0x80000018})
                    require(len(rpaths)<=64 and len(dependencies)<=512,"Dynamic dependency count bound")
                if cmd==0x1b:
                    require(length==24,"UUID command span");uuids.append(body[8:24].hex())
                if cmd==0x1d:
                    require(length==16,"Code signature command span")
                    dataoff,datasize=struct.unpack(endian+"II",body[8:16])
                    require(datasize>0 and dataoff+datasize<=size,"Code signature outside slice");signature=True
                pos+=length
            require(pos==len(commands) and len(platforms)==1 and platforms[0]["platform"]==2,
                    "Actual iOS device platform required; simulator/Mac slices refused")
            require(kind in (2,6,8) and signature and len(uuids)==1,"Signed executable/dylib/bundle identity required")
            rows.append({"cpu":cpu,"subtype":sub,"fileType":kind,"uuid":uuids[0],**platforms[0],
                         "dependencies":dependencies,"rpaths":rpaths})
        require(len(rows)==1,"Current archive is a single ARM64 device architecture; extra architectures require review")
        after=os.fstat(fd)
        require(all(getattr(before,k)==getattr(after,k) for k in STAT_FIELDS),"Binary changed during parse")
        return rows
    finally: os.close(fd)

def bundle_identity(app,request,pulse=lambda:None):
    app=physical(app,directory=True);owner=request["ownerDecision"];seen={}
    for target,rel in BUNDLE_PATHS.items():
        path=app if rel=="." else app/rel
        physical(path,directory=True)
        info=plistlib.loads(read(path/"Info.plist",4*MIB,pulse))
        require(info.get("CFBundleIdentifier")==owner["bundleIDs"][target]
                and info.get("CFBundleShortVersionString")==request["version"]
                and info.get("CFBundleVersion")==request["build"],"Bundle/version/build differs for "+target)
        require(info.get("CFBundleSupportedPlatforms")==["iPhoneOS"],"Device iPhoneOS product required")
        require(os_version(info.get("MinimumOSVersion"))==os_version(DEPLOYMENT_TARGETS[target]),
                "Bundle minimum OS differs from the exact original target declaration: "+target)
        name=info.get("CFBundleExecutable")
        require(isinstance(name,str) and relative(name).as_posix()==name and "/" not in name,"Exact executable name")
        executable=physical(path/name)
        require(executable.is_relative_to(app),"Executable escaped app")
        if target!="Anytype": require(info.get("NSExtension",{}).get("NSExtensionPointIdentifier"),"Original extension point missing")
        seen[target]={"path":str(path),"info":info,"executable":str(executable)}
    actual=set()
    for parent,dirs,files in os.walk(app,followlinks=False):
        for name in dirs:
            p=Path(parent)/name
            if name.endswith((".app",".appex")): actual.add(p.relative_to(app).as_posix())
    require(actual==set(BUNDLE_PATHS.values())-{"."},"Unexpected/missing embedded app or extension")
    require(seen["Anytype"]["info"].get("UIDeviceFamily")==[1,2],"Original iPhone and iPad families required")
    return seen

def code_inventory(app,limits,pulse=lambda:None):
    app=physical(app,directory=True);files={};code={};bundles=set();count=0
    for parent,dirs,names in os.walk(app,followlinks=False):
        pulse();parent=Path(parent)
        for name in sorted(dirs+names):
            p=parent/name;rel=p.relative_to(app).as_posix();st=p.lstat();count+=1
            require(count<=limits["maxMembers"],"Embedded product member bound")
            if stat.S_ISLNK(st.st_mode):
                target=os.readlink(p);resolved=p.resolve(strict=True)
                require(not Path(target).is_absolute() and resolved.is_relative_to(app),"Embedded symlink escaped app")
                files[rel]={"kind":"symlink","target":target,"mode":stat.S_IMODE(st.st_mode)}
            elif stat.S_ISDIR(st.st_mode):
                files[rel]={"kind":"directory","mode":stat.S_IMODE(st.st_mode)}
                if name.endswith((".framework",".app",".appex",".xpc")): bundles.add(rel)
            else:
                require(stat.S_ISREG(st.st_mode),"Special embedded object refused")
                row=file_ref(p,limits["maxFileBytes"],pulse)
                files[rel]={"kind":"file","bytes":row["bytes"],"sha256":row["sha256"],"mode":stat.S_IMODE(st.st_mode)}
                rows=macho(p,pulse)
                if rows: code[rel]=rows
    require(code and len(code)<=limits["maxCodeObjects"],"Bounded nonempty actual binary inventory required")
    return {"files":files,"binaries":code,"codeBundles":sorted(bundles),"entries":count}

def binary_minimum_os_check(app,identities,inventory,pulse=lambda:None):
    """Check actual embedded dependency consumers; never infer shared ownership by folder."""
    app=physical(app,directory=True);binaries=inventory["binaries"]
    require(set(identities)==set(TARGETS) and binaries,"Complete original target/binary set required")
    require(len(binaries)<=DEFAULT_LIMITS["maxCodeObjects"],"Embedded binary count bound")
    for rel,rows in binaries.items():
        relative(rel)
        require(len(rows)==1 and rows[0]["platform"]==2,"One original device slice per binary required")
        require(isinstance(rows[0].get("dependencies"),list) and isinstance(rows[0].get("rpaths"),list),
                "Actual dynamic load metadata required; no inferred dependency graph")
    def system_path(value):
        normalized=posixpath.normpath(value)
        return value.startswith("/") and normalized.startswith(("/usr/lib/","/System/Library/"))
    def local(base,suffix):
        require(not suffix.startswith("/") and "\0" not in suffix,"Relative embedded dependency suffix required")
        normalized=posixpath.normpath(posixpath.join(base,suffix))
        require(normalized!=".." and not normalized.startswith("../") and not normalized.startswith("/"),
                "Dynamic dependency escapes the application")
        resolved=(app/normalized).resolve(strict=False)
        require(resolved.is_relative_to(app),"Dynamic dependency symlink escapes the application")
        return resolved.relative_to(app).as_posix()
    def expand(value,loader,executable):
        for token,base in (("@loader_path",posixpath.dirname(loader)),
                           ("@executable_path",posixpath.dirname(executable))):
            if value==token or value.startswith(token+"/"):
                return ("local",local(base,value[len(token):].lstrip("/")))
        require(system_path(value),"Unsupported or non-device dynamic search path")
        return ("system",posixpath.normpath(value))
    proofs={};all_reached=set();visits=0
    for target in TARGETS:
        identity=identities[target];declared=identity["info"].get("MinimumOSVersion")
        minimum=os_version(declared)
        require(minimum==os_version(DEPLOYMENT_TARGETS[target]),"Target declaration changed: "+target)
        executable=Path(identity["executable"]).relative_to(app).as_posix()
        require(executable in binaries and binaries[executable][0]["fileType"]==2,
                "Each target executable must be an actual device executable")
        pending=[(executable,())];seen=set();reached=set();edges=[]
        while pending:
            pulse();rel,inherited=pending.pop();row=binaries[rel][0]
            search=[]
            for value in row["rpaths"]:
                entry=expand(value,rel,executable)
                if entry not in search: search.append(entry)
            for entry in inherited:
                if entry not in search: search.append(entry)
            require(len(search)<=128,"Inherited dynamic search path bound")
            key=(rel,tuple(search))
            if key in seen: continue
            seen.add(key);visits+=1
            require(visits<=4096,"Embedded consumer graph traversal bound")
            require(row["minimumOS"]<=minimum,
                    "Embedded binary requires a newer OS than its actual consumer: "+target+" -> "+rel)
            reached.add(rel);all_reached.add(rel)
            for dependency in row["dependencies"]:
                name=dependency["path"];selected=None;external=False
                if name.startswith("@rpath/"):
                    suffix=name[len("@rpath/"):]
                    require(suffix and not suffix.startswith("/") and "@" not in suffix,
                            "Exact run-path dependency name required")
                    matches=[];system_candidates=[]
                    for kind,base in search:
                        if kind=="local":
                            candidate=local(base,suffix)
                            if candidate in binaries and candidate not in matches: matches.append(candidate)
                        else:
                            candidate=posixpath.normpath(posixpath.join(base,suffix))
                            # Swift system dylibs may be supplied by the device shared cache.
                            if base=="/usr/lib/swift" and re.fullmatch(r"libswift[A-Za-z0-9_]+\.dylib",suffix):
                                system_candidates.append(candidate)
                    # dyld selects the first existing embedded path in load-command order.
                    if matches: selected=matches[0]
                    else:
                        require(system_candidates,"Missing embedded dependency, including weak links: "+name)
                        external=True
                elif name.startswith(("@loader_path/","@executable_path/")):
                    kind,selected=expand(name,rel,executable)
                    require(kind=="local" and selected in binaries,"Missing explicit embedded dependency: "+name)
                else:
                    require(system_path(name),"Unqualified dynamic dependency: "+name)
                    external=True
                edges.append({"loader":rel,"loadCommand":dependency["command"],"installName":name,
                              "binary":selected,"systemDependency":external,"weak":dependency["weak"]})
                if selected is not None:
                    require(binaries[selected][0]["fileType"]==6,"Linked embedded dependency must be a dylib")
                    pending.append((selected,tuple(search)))
        proofs[target]={"minimumOSVersion":declared,"encodedMinimumOS":minimum,"executable":executable,
                        "binaries":sorted(reached),"dependencies":edges}
    require(all_reached==set(binaries),
            "Embedded code has no proven executable consumer; explicit runtime-loading evidence is required")
    return {"schema":"pinkha-owner-release-per-target-minimum-os-v1","targets":proofs,
            "allEmbeddedBinariesAccounted":True,"binaryCount":len(binaries),"graphStates":visits,
            "sourceDeploymentTargetsChanged":False,"systemLibraryAvailabilityTested":False,
            "staticArchiveMemberCompatibilityClaimed":False,"runtimeAcceptanceClaimed":False}

def safe_ipa_extract(ipa,destination,limits,pulse=lambda:None):
    ipa=physical(ipa);require(ipa.stat().st_size<=limits["maxArchiveBytes"],"IPA archive bound")
    destination=Path(destination);require(not destination.exists(),"Create-only IPA extraction root")
    with zipfile.ZipFile(ipa) as z:
        infos=z.infolist();require(0<len(infos)<=limits["maxMembers"],"IPA member count bound")
        names={};folded=set();total=0;rows=[]
        for info in infos:
            name=info.filename.rstrip("/") if info.is_dir() else info.filename
            relative(name);require(name not in names and name.casefold() not in folded,"Duplicate/case-folded IPA member")
            names[name]=info;folded.add(name.casefold());total+=info.file_size
            require(not info.flag_bits&1 and info.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),
                    "Encrypted or unsupported IPA member")
            mode=info.external_attr>>16;kind=stat.S_IFMT(mode)
            require(kind in (0,stat.S_IFREG,stat.S_IFDIR,stat.S_IFLNK),"Special IPA member")
            require(0<=info.file_size<=limits["maxFileBytes"] and total<=limits["maxUncompressedBytes"],
                    "IPA uncompressed growth bound")
        for name,info in names.items():
            for parent in PurePosixPath(name).parents:
                if str(parent)==".": break
                if str(parent) in names:
                    p=names[str(parent)]
                    require(p.is_dir() or stat.S_ISDIR(p.external_attr>>16),"IPA parent is not a directory")
        destination.mkdir(mode=0o700)
        for name,info in names.items():
            pulse();p=destination/name;mode=info.external_attr>>16
            if info.is_dir() or stat.S_ISDIR(mode):
                p.mkdir(parents=True,exist_ok=True,mode=0o700);continue
            p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            if stat.S_ISLNK(mode):
                require(info.file_size<=4096,"IPA link target bound")
                value=z.read(info).decode("utf-8")
                require(value and not Path(value).is_absolute() and "\0" not in value,"Absolute/NUL IPA link")
                normalized=(p.parent/value).resolve(strict=False)
                require(normalized.is_relative_to(destination),"IPA link escaped extraction")
                os.symlink(value,p)
            else:
                h=hashlib.sha256();n=0
                with z.open(info) as src,p.open("xb") as out:
                    while True:
                        block=src.read(MIB)
                        if not block: break
                        pulse();n+=len(block);require(n<=info.file_size,"IPA member expanded beyond declaration")
                        out.write(block);h.update(block)
                require(n==info.file_size,"IPA member length differs")
                os.chmod(p,stat.S_IMODE(mode) if mode else 0o600)
                rows.append({"path":name,"bytes":n,"sha256":h.hexdigest()})
        for name,info in sorted(names.items(),key=lambda x:len(PurePosixPath(x[0]).parts),reverse=True):
            if info.is_dir() or stat.S_ISDIR(info.external_attr>>16):
                os.chmod(destination/name,stat.S_IMODE(info.external_attr>>16) or 0o700)
        for name,info in names.items():
            p=destination/name
            if p.is_symlink(): require(p.resolve(strict=True).is_relative_to(destination),"IPA link resolves outside archive")
    payload=destination/"Payload"
    require(payload.is_dir(),"IPA Payload is absent")
    apps=list(payload.iterdir());require(len(apps)==1 and apps[0].name.endswith(".app") and not apps[0].is_symlink(),
                                     "Exactly one actual main app required")
    return {"root":str(destination),"app":str(apps[0]),"members":len(names),"uncompressedBytes":total,"files":rows}

def validate_source_delta(original,selected,approved):
    require(isinstance(original,dict) and isinstance(selected,dict),"Complete source maps required")
    changes={p for p in set(original)|set(selected) if original.get(p)!=selected.get(p)}
    require(changes==set(approved),"Release source differs outside exact Root-approved source followers")
    for p,row in approved.items():
        require(row["before"]==original.get(p) and row["after"]==selected.get(p)
                and row["classification"] in ("owner-signing-configuration","owner-release-evidence","owner-release-control"),
                "Complete source follower does not match either endpoint")
    signing={"Anytype.xcodeproj/project.pbxproj","Config/Signing/MiniAppsOwner.xcconfig",
             "Config/Signing/AnytypeOwner.entitlements","Config/Signing/AnytypeOwnerRelease.entitlements","Config/Signing/AnytypeShareOwner.entitlements",
             "Config/Signing/AnytypeNotificationOwner.entitlements","Tools/MiniApps/owner-signing.json",
             "Distribution/ExportOptions.plist"}
    for p in changes:
        kind=approved[p]["classification"]
        require((kind=="owner-signing-configuration" and p in signing)
                or (kind=="owner-release-evidence" and p.startswith("docs/pinkha-wave3/"))
                or (kind=="owner-release-control" and p.startswith("Tools/OwnerRelease/")),
                "Shipping implementation changes require fresh product qualification")
    return sorted(changes)

def verify_source_entitlements(source,decision,expected,pulse=lambda:None):
    original_main=plistlib.loads(read(Path(source)/"Config/Signing/AnytypeOwner.entitlements",4*MIB,pulse))
    release_main=plistlib.loads(read(Path(source)/SOURCE_ENTITLEMENTS["Anytype"],4*MIB,pulse))
    required_release=dict(original_main);required_release["aps-environment"]="production"
    require(release_main==required_release,"Release entitlements changed beyond the explicit APS environment follower")
    for target,name in SOURCE_ENTITLEMENTS.items():
        values=plistlib.loads(read(Path(source)/name,4*MIB,pulse))
        def replace(v):
            if isinstance(v,str): return v.replace("$(PINKHA_NATIVE_APP_GROUP)",decision["nativeAppGroup"])
            if isinstance(v,list): return [replace(x) for x in v]
            if isinstance(v,dict): return {k:replace(x) for k,x in v.items()}
            return v
        values=replace(values)
        require(all(expected[target].get(k)==v for k,v in values.items()),"Original entitlement/capability removed")
        need=required_entitlements(decision,target)
        require(all(expected[target].get(k)==v for k,v in need.items()),"Required effective owner capability omitted")
        if target=="Anytype": require(values.get("aps-environment")=="production",
             "Explicit reviewed Release APS follower required; development is not silently relabeled")
    return True

def os_version(value):
    require(isinstance(value,str) and re.fullmatch(r"\d+\.\d+(?:\.\d+)?",value),"Explicit minimum OS required")
    fields=[int(x) for x in value.split(".")]+[0]
    require(fields[0]<65536 and fields[1]<256 and fields[2]<256,"Mach-O version component bound")
    return fields[0]<<16|fields[1]<<8|fields[2]

def inventory_tree(root,limits,pulse=lambda:None):
    root=physical(root,directory=True);result={}
    for parent,dirs,files in os.walk(root,followlinks=False):
        pulse()
        for name in sorted(dirs+files):
            p=Path(parent)/name;key=p.relative_to(root).as_posix();st=p.lstat()
            require(len(result)<limits["maxMembers"],"Input inventory count bound")
            if stat.S_ISDIR(st.st_mode): row={"kind":"directory","mode":stat.S_IMODE(st.st_mode)}
            elif stat.S_ISLNK(st.st_mode):
                require(p.resolve(strict=True).is_relative_to(root),"Input link escaped its complete root")
                row={"kind":"symlink","mode":stat.S_IMODE(st.st_mode),"target":os.readlink(p)}
            else:
                require(stat.S_ISREG(st.st_mode),"Special physical input")
                pin=file_ref(p,limits["maxFileBytes"],pulse)
                row={"kind":"file","bytes":pin["bytes"],"sha256":pin["sha256"],"mode":stat.S_IMODE(st.st_mode)}
            result[key]=row
    require(result and len({x.casefold() for x in result})==len(result),"Nonempty case-safe complete inventory")
    return result

PINKHA_FLAGS=("PINKHA_DUAL_ENGINE_RUNTIME","PINKHA_NATIVE_DERIVED","PINKHA_NATIVE_T5_LOOKUP_V1",
              "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1","PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1")

def build_settings_from_log(raw):
    text=raw.decode("utf-8");decoder=json.JSONDecoder();matches=[]
    for match in re.finditer(r"\[",text):
        try: value,_=decoder.raw_decode(text[match.start():])
        except ValueError: continue
        if (isinstance(value,list) and value and all(isinstance(r,dict) and "target" in r and
                 isinstance(r.get("buildSettings"),dict) for r in value)): matches.append(value)
    require(len(matches)==1,"One exact original Xcode target settings array required")
    return matches[0]

def build_settings_check(rows,request):
    result={}
    for target in TARGETS:
        found=[r["buildSettings"] for r in rows if r["target"]==target]
        require(len(found)==1,"Exactly one actual settings record per owner target")
        settings=found[0]
        exact={"CONFIGURATION":"Release-MiniAppsOwner","PRODUCT_BUNDLE_IDENTIFIER":request["ownerDecision"]["bundleIDs"][target],
               "DEVELOPMENT_TEAM":TEAM,"CODE_SIGN_STYLE":"Manual","MARKETING_VERSION":request["version"],
               "CURRENT_PROJECT_VERSION":request["build"],
               "IPHONEOS_DEPLOYMENT_TARGET":DEPLOYMENT_TARGETS[target]}
        require(all(settings.get(k)==v for k,v in exact.items()),"Effective owner Release target settings differ")
        require(settings.get("PROVISIONING_PROFILE_SPECIFIER","").lower()==request["profiles"][target]["uuid"].lower(),
                "Effective per-target profile is not the explicit UUID")
        require(settings.get("CODE_SIGN_IDENTITY")==CERTIFICATE and settings.get("SDK_NAME","").startswith("iphoneos"),
                "Actual manual identity/device SDK differs")
        if target in SOURCE_ENTITLEMENTS:
            require(settings.get("CODE_SIGN_ENTITLEMENTS")==SOURCE_ENTITLEMENTS[target],
                    "Effective source entitlement file differs")
        else: require(settings.get("CODE_SIGN_ENTITLEMENTS","")=="","Widget gained unreviewed entitlements")
        if target=="Anytype":
            flags=settings.get("SWIFT_ACTIVE_COMPILATION_CONDITIONS","").split()
            require("RELEASE_ANYTYPE" in flags and "DEBUG" not in flags and all(x in flags for x in PINKHA_FLAGS),
                    "Owner Release omitted original shipping native/runtime flags or enabled DEBUG")
            require(settings.get("TARGETED_DEVICE_FAMILY")=="1,2","iPhone/iPad Release families differ")
        result[target]=exact|{"profileUUID":request["profiles"][target]["uuid"],
                             "entitlementFile":settings.get("CODE_SIGN_ENTITLEMENTS",""),
                             "swiftConditions":settings.get("SWIFT_ACTIVE_COMPILATION_CONDITIONS","")}
    return result
