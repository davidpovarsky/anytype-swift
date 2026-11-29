"""Exact os/user dependency delta for the current Native56 owner.

No filesystem, subprocess, network, environment, or import-time action occurs.
The concrete owner supplies the seven admitted observations. Their complete
original f9 envelopes and current physical input receipts remain authoritative.
This module parses their combined logs; it cannot grant compiler/test admission.
"""
import hashlib
import json
import posixpath
import re

PACKET_PIN = {"gitBlob":"ef82f7002839ca84a3e958e465fb3037b477e702","bytes":37630,"sha256":"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5"}
CWD = "/mnt/development/toolchains/go1.27.4/go/src/os/user"
CC = "/usr/bin/aarch64-linux-gnu-gcc-13"
HEADER_ROOTS = ("/usr/include", "/usr/lib/gcc/aarch64-linux-gnu/13",
                "/usr/libexec/gcc/aarch64-linux-gnu/13")
SOURCE_PINS = (
    {"gitBlob":"4f78dcad23dbd9ff547a1e759a34c771e8a1b59b","bytes":3526,
     "sha256":"9ed2800b5271dcaa260b4d335dc0b65c45c3ac7a3dc359ce69126f660a19035f"},
    {"gitBlob":"9b033b89815e31f9226a6715b6a75efbcd7c175f","bytes":601,
     "sha256":"c3270991ecea12944ee46ce9633f7df85b7181dcd1e0bf1a7f2213c877e8f674"},
)

def require(value, message):
    if not value:
        raise RuntimeError("os/user dependency delta: " + message)

def pin(raw):
    require(type(raw) is bytes, "original bytes required")
    return {"gitBlob":hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
            "bytes":len(raw), "sha256":hashlib.sha256(raw).hexdigest()}

def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def nonfinite(value):
    raise RuntimeError("os/user dependency delta: nonfinite JSON value " + value)

def load_packet(raw):
    require(pin(raw) == PACKET_PIN, "whole fixed packet bytes/SHA256/Git")
    packet = json.loads(raw.decode("utf-8", "strict"),
                        object_pairs_hook=unique, parse_constant=nonfinite)
    require(packet["schema"] == "pinkha-native56-osuser-seven-dependency-actions-v1"
            and packet["status"] == "SOURCE_ONLY_NOT_EXECUTED"
            and packet["contexts"] == ["sdk-object34", "any-migrationnative3"],
            "exact declaration and two distinct model contexts")
    actions = packet["actions"]
    require(type(actions) is list and len(actions) == 7, "seven fixed actions only")
    require(packet["defaultCFlags"] == ["-O2", "-g"]
            and packet["cgoFlags"] == {
                "CgoCFLAGS":["-fno-stack-protector"], "CgoCPPFLAGS":[],
                "CgoCXXFLAGS":[], "CgoFFLAGS":[], "CgoLDFLAGS":[], "CgoPkgConfig":[]},
            "exact Linux os/user flags")
    for index, action in enumerate(actions):
        require(action["index"] == index and action["cwd"] == CWD
                and action["package"] == "os/user"
                and action["kind"] == "dependency-preprocessor"
                and action["argv"][0] == CC
                and action["target"] == "pinkha_osuser_gnu_%02d" % index
                and action["limits"] == {"timeoutSeconds":5, "combinedOutputBytes":131072},
                "closed action identity and per-action bounds")
        raw_input = action["stdinUTF8"].encode("utf-8")
        require(pin(raw_input) == action["stdin"] and len(raw_input) <= 4096,
                "whole exact stdin")
    require(sum(a["stdin"]["bytes"] for a in actions) == 12122,
            "fixed aggregate stdin byte count")
    return packet

def qualify_source_bodies(packet_raw, source_bodies):
    packet = load_packet(packet_raw)
    require(type(source_bodies) is dict
            and set(source_bodies) == {p["path"] for p in packet["preambles"]},
            "exact two original source byte bodies")
    rows = []
    for index, preamble in enumerate(packet["preambles"]):
        raw = source_bodies[preamble["path"]]
        require(pin(raw) == SOURCE_PINS[index] == preamble["source"],
                "complete original source joined")
        text = raw.decode("utf-8", "strict")
        matches = list(re.finditer(r'^import "C"$', text, re.M))
        require(len(matches) == 1, "one original import C")
        prefix = text[:matches[0].start()]
        end = prefix.rfind("*/")
        start = prefix.rfind("/*", 0, end)
        require(0 <= start < end and not prefix[end+2:].strip(),
                "unique immediately preceding original block comment")
        literal = text[start+2:end]
        cleaned, blanked = [], []
        for line_index, line in enumerate(literal.split("\n")):
            if re.match(r"^[ \t]*#cgo[ \t]", line):
                blanked.append({"line":line_index, "original":line})
                cleaned.append("")
            else:
                cleaned.append(line)
        cleaned = "\n".join(cleaned)
        offsets = [len(text[:start+2].encode("utf-8")), len(text[:end].encode("utf-8"))]
        require(offsets == preamble["commentByteRange"]
                and literal == preamble["literalComment"]
                and pin(literal.encode("utf-8")) == preamble["comment"]
                and cleaned == preamble["cleanedPreamble"]
                and pin(cleaned.encode("utf-8")) == preamble["cleaned"]
                and blanked == preamble["directiveLinesBlanked"],
                "literal preamble and only actual directive blanking re-derived")
        rows.append({"path":preamble["path"], "source":pin(raw),
                     "preamble":preamble["cleaned"], "directiveLinesBlanked":blanked})
    return {"schema":"pinkha-osuser-two-source-preamble-join-v1",
            "sources":rows, "hostReads":0, "physicalCurrentAdmission":False,
            "actualGeneratedInputQualification":False}

def parse_dependency_log(raw, action):
    """Parse the single original combined f9 log; diagnostics cannot be hidden."""
    require(type(raw) is bytes and 0 < len(raw) <= 131072,
            "bounded nonempty original combined output")
    require(type(action) is dict and action.get("cwd") == CWD
            and action.get("target") in {"pinkha_osuser_gnu_%02d" % i for i in range(7)},
            "fixed os/user dependency context")
    target = action["target"]
    text = raw.decode("utf-8", "strict")
    require("\x00" not in text and "\r" not in text, "ordinary complete dependency text")
    text = text.replace("\\\n", "").strip()
    require("\n" not in text and text.startswith(target + ":"),
            "one complete exact-target dependency rule, no diagnostics")
    rhs = text[len(target)+1:]
    tokens, current, cursor = [], [], 0
    while cursor < len(rhs):
        char = rhs[cursor]
        if char in " \t":
            if current:
                tokens.append("".join(current))
                current = []
                require(len(tokens) <= 1025, "finite dependency token count")
            cursor += 1
        elif char == "\\":
            require(cursor+1 < len(rhs) and rhs[cursor+1] in " \t#:$\\",
                    "complete bounded make escape")
            current.append(rhs[cursor+1])
            cursor += 2
        elif char == "$":
            require(cursor+1 < len(rhs) and rhs[cursor+1] == "$",
                    "no make variable expansion")
            current.append("$")
            cursor += 2
        else:
            require(char not in ":#" and 32 <= ord(char) != 127,
                    "no second rule, comment or control")
            current.append(char)
            cursor += 1
        require(len(current) <= 4096, "finite dependency path token")
    if current:
        tokens.append("".join(current))
    require(len(tokens) <= 1025, "finite complete dependency rule")
    paths, markers = [], []
    for token in tokens:
        if token in ("-", "<stdin>"):
            markers.append(token)
            require(len(markers) <= 1, "at most one stdin marker")
            continue
        require("\\" not in token and "\x00" not in token
                and not token.startswith("//")
                and len(token.encode("utf-8")) <= 4096, "ordinary bounded dependency path")
        path = posixpath.normpath(token if token.startswith("/") else posixpath.join(CWD, token))
        require(path.startswith("/") and not path.startswith("//")
                and len(path.split("/"))-1 <= 32
                and any(path.startswith(root + "/") for root in HEADER_ROOTS),
                "only reported headers inside exact public include roots")
        if path not in paths:
            paths.append(path)
    require(0 < len(paths) <= 1024, "nonempty finite reported system header closure")
    return {"target":target, "cwd":CWD, "paths":paths, "stdinMarkers":markers,
            "combinedOriginalLog":pin(raw), "reportedDependenciesOnly":True,
            "retroactiveConsumedByteClaim":False}

def observe_seven(packet_raw, observe_dependency):
    """Collect exact owner results. This function never grants their acceptance."""
    packet = load_packet(packet_raw)
    require(callable(observe_dependency), "concrete owner observation adapter")
    originals = []
    total = 0
    for action in packet["actions"]:
        original = observe_dependency(action["actionId"], list(action["argv"]),
            action["stdinUTF8"].encode("utf-8"),
            action["limits"]["combinedOutputBytes"], action["limits"]["timeoutSeconds"])
        require(type(original) is dict and original.get("actionID") == action["actionId"]
                and original.get("argv") == action["argv"] and original.get("cwd") == CWD,
                "returned fixed action mapping")
        log = original.get("log")
        require(type(log) is dict and type(log.get("raw")) is bytes
                and log.get("pin") == pin(log["raw"]), "whole combined original log")
        total += len(log["raw"])
        require(total <= 917504, "complete seven-action combined output cap")
        parsed = parse_dependency_log(log["raw"], action)
        originals.append({"action":action, "original":original, "dependencyRule":parsed})
    return {"schema":"pinkha-osuser-seven-collected-originals-v1",
            "actions":originals, "combinedOutputBytes":total,
            "requiresConcreteOwnerF9AndCurrentInputQualification":True,
            "sharedGNUSuccessInferred":False,
            "actualGeneratedInputQualification":False,
            "compilerOrTestAcceptance":False}
