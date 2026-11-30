"""Read two exact public release ZIPs in memory and retain their original receipts."""
import ctypes
import hashlib
import io
import json
import os
from pathlib import PurePosixPath
import shutil
import signal
import sys
import time
import urllib.parse
import urllib.request
import zipfile

GIB, MIB = 1024**3, 1024**2
START = time.monotonic()
DEADLINE = START + 40
ASSETS = [
    {"name": "ExpoUI", "assetID": 810018852, "bytes": 20202553,
     "sha256": "e90687894ff12ff8f8106f2a616386ae75e974df73cfe57acefda636cae8d9f5",
     "receiptBytes": 1333, "receiptSHA256": "e3c85dacbb839c7996413cabf171a928550aba702071bad84b496d0ab2e2dddb"},
    {"name": "ExpoAsset", "assetID": 810018976, "bytes": 238766,
     "sha256": "ead98510be173df8af69067e2547cfc98ac1a90751b095dbb9e65fda58febaad",
     "receiptBytes": 1353, "receiptSHA256": "3efd8378d5e3a65ceccaeb478ac127cb4c5da1e513981456ee2005402a6dc1ff"},
]
RELEASE = "https://github.com/davidpovarsky/hanlin-ai/releases/download/sdk-native-v1-db5c9f8dce3029e29205e29be296211d54a2414960dcbd37900deb5719689eaa/"
RESULT = {"schema": "pinkha-two-expo-original-producer-receipts-v1", "status": "NOT_ADMITTED",
          "assets": [], "assetWrites": 0, "childProcesses": 0, "compilerInvocations": 0,
          "testInvocations": 0, "runtimeAcceptance": False, "networkRequestsStarted": 0,
          "policy": {"workSeconds": 40, "maximumAssetReads": 2, "packedBytes": 32*MIB,
                     "liveDiskBytes": 2*GIB, "initialMemoryBytes": 1536*MIB,
                     "liveMemoryBytes": 512*MIB, "selectedReceiptBytes": 8192,
                     "maximumMembersPerZIP": 10000, "maximumDeclaredExpandedBytes": 256*MIB}}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def mac_memory():
    require(sys.platform == "darwin" and os.uname().machine == "arm64", "Actual hosted Apple silicon required")
    lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
    lib.mach_host_self.restype = ctypes.c_uint32
    lib.host_page_size.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
    lib.host_page_size.restype = ctypes.c_int
    lib.host_statistics.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32)]
    lib.host_statistics.restype = ctypes.c_int
    host = lib.mach_host_self()
    page, data, count = ctypes.c_uint32(), (ctypes.c_uint32 * 15)(), ctypes.c_uint32(15)
    require(lib.host_page_size(host, ctypes.byref(page)) == 0 and page.value in (4096, 16384), "Original Mach page size")
    require(lib.host_statistics(host, 2, data, ctypes.byref(count)) == 0 and count.value >= 12, "Original Mach VM counters")
    free, inactive = int(data[0]) * page.value, int(data[2]) * page.value
    return {"availableBytes": free + inactive, "freeBytes": free, "inactiveBytes": inactive,
            "pageBytes": page.value, "flavor": 2, "counterCount": count.value,
            "method": "Mach HOST_VM_INFO free_count plus inactive_count; no purgeable double count"}


def resources(fresh=False):
    require(time.monotonic() < DEADLINE, "Complete source-read work deadline expired")
    memory, free = mac_memory(), shutil.disk_usage("/Users/m1").free
    needed = 2*GIB + (128*MIB + sum(row["bytes"] for row in ASSETS) if fresh else 0)
    require(free >= needed, "Original 2GiB disk floor and complete packed allowance refused")
    require(memory["availableBytes"] >= (1536*MIB if fresh else 512*MIB), "Original memory admission/live floor refused")
    RESULT["minimumFreeBytes"] = min(RESULT.get("minimumFreeBytes", free), free)
    RESULT["minimumMemoryBytes"] = min(RESULT.get("minimumMemoryBytes", memory["availableBytes"]), memory["availableBytes"])
    return {"freeBytes": free, "requiredFreeBytes": needed, "memory": memory}


def interrupted(number, frame):
    raise TimeoutError("Bounded original producer-receipt read interrupted: " + str(number))


def read_asset(item):
    require(RESULT["networkRequestsStarted"] < 2, "Only two exact original asset reads admitted")
    resources()
    url = RELEASE + item["name"] + ".xcframework.zip"
    row = {"origin": url, "assetID": item["assetID"], "expectedBytes": item["bytes"],
           "expectedSHA256": item["sha256"], "startedUnix": time.time(), "status": "READ_STARTED"}
    RESULT["assets"].append(row)
    RESULT["networkRequestsStarted"] += 1
    digest, count, stream = hashlib.sha256(), 0, io.BytesIO()
    request = urllib.request.Request(url, headers={"Accept": "application/octet-stream", "User-Agent": "Pinkha-original-producer-receipt-read"})
    with urllib.request.urlopen(request, timeout=min(10, max(0.1, DEADLINE-time.monotonic()))) as response:
        parsed = urllib.parse.urlsplit(response.geturl())
        require(response.status == 200 and parsed.scheme == "https" and parsed.hostname in
                ("github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"),
                "Exact GitHub public HTTPS asset response required")
        row["responseHost"] = parsed.hostname
        while True:
            resources()
            block = response.read(min(MIB, item["bytes"]-count+1))
            if not block:
                break
            count += len(block)
            require(count <= item["bytes"] <= 32*MIB, "Whole asset exceeded exact primary byte count")
            digest.update(block)
            stream.write(block)
    row.update(bytes=count, sha256=digest.hexdigest())
    require(count == item["bytes"] and digest.hexdigest() == item["sha256"], "Whole primary release asset identity differs")
    stream.seek(0)
    with zipfile.ZipFile(stream) as archive:
        members = archive.infolist()
        require(0 < len(members) <= 10000 and sum(member.file_size for member in members) <= 256*MIB,
                "Bounded complete native archive directory required")
        names = [member.filename for member in members]
        require(len(set(names)) == len(names), "Duplicate native archive member refused")
        for member in members:
            path = PurePosixPath(member.filename.rstrip("/"))
            require(not path.is_absolute() and not set(path.parts) & {".", ".."}
                    and "\\" not in member.filename and "\0" not in member.filename
                    and not member.flag_bits & 1 and member.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                    "Native archive member alias/encryption/compression refused")
        selected = [member for member in members if PurePosixPath(member.filename).name == ".source-build-receipt.json"]
        require(len(selected) == 1 and selected[0].file_size == item["receiptBytes"] <= 8192,
                "One exact original source-build receipt required")
        raw = archive.read(selected[0])
        require(len(raw) == item["receiptBytes"] and hashlib.sha256(raw).hexdigest() == item["receiptSHA256"],
                "Actual App2 installed receipt identity differs")
        value = json.loads(raw)
        require(value["schemaVersion"] == 1 and isinstance(value["xcode"], str)
                and value["swiftModuleDistribution"] == "same-Xcode internal build input; exact compiler identity is part of inputSHA256",
                "Original same-Xcode source-build receipt schema differs")
        row["receipt"] = {"member": selected[0].filename, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
            "originalUTF8": raw.decode("utf-8"), "xcode": value["xcode"], "crcVerifiedByZipfile": True}
        row["archiveDirectory"] = {"members": len(members), "declaredExpandedBytes": sum(member.file_size for member in members),
            "wholeArchiveSHA256Verified": True, "unselectedMembersExpanded": 0, "extractedFiles": 0}
    stream.close()
    row.update(status="PASS_WHOLE_ARCHIVE_AND_LITERAL_ORIGINAL_RECEIPT", finishedUnix=time.time())


try:
    require(sys.platform == "darwin" and os.uname().machine == "arm64", "Existing Apple-silicon Mac required")
    RESULT["admission"] = resources(True)
    signal.signal(signal.SIGALRM, interrupted)
    signal.setitimer(signal.ITIMER_REAL, max(0.001, DEADLINE-time.monotonic()))
    RESULT["status"] = "READING_ORIGINALS"
    for item in ASSETS:
        read_asset(item)
    RESULT["finalResources"] = resources()
    RESULT["status"] = "PASS_TWO_ORIGINAL_PRODUCER_RECEIPTS_ONLY"
except BaseException as exc:
    RESULT["failure"] = {"type": type(exc).__name__, "message": str(exc)}
    if RESULT["status"] != "NOT_ADMITTED":
        RESULT["status"] = "FAIL"
finally:
    signal.setitimer(signal.ITIMER_REAL, 0)
    RESULT["elapsedSeconds"] = time.monotonic() - START
    print(json.dumps(RESULT, sort_keys=True), flush=True)
raise SystemExit(0 if RESULT["status"] == "PASS_TWO_ORIGINAL_PRODUCER_RECEIPTS_ONLY" else 1)
