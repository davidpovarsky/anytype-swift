"""Fixed 50-file and 16-symlink inode metadata after original GNU7 refusal.
No payload/readlink, enumeration, source import, child, network or reuse grant.
"""
import sys
sys.dont_write_bytecode = True
import base64,hashlib,json,os,resource,signal,stat,struct,time,zlib
START = time.monotonic()
DEADLINE = START + 10.0
PAYLOAD_TEXT = r'''{
  "schema": "pinkha-gnu7-current-file-link66-received-extraction-v1",
  "scope": "Exactly the 50 regular-file and 16 symlink full11 rows already admitted by the pinned GNU7 ff0d refresh capsule. A new metadata-only comparison does not change this baseline, read payloads or link targets, attribute the original failure, or grant GNU/runtime reuse.",
  "originalObserverChild": {
    "gitBlob": "eec42451cc7ba71f5f0bb4f0b1b2adab51b44bc8",
    "bytes": 54530,
    "sha256": "921138c8f49bd6c8002c3c5c610617a8c94d1010d5b4f2a06cffebeaa352b4f3"
  },
  "currentCapsule": {
    "gitBlob": "ff0d597ce5009d4f0b20c46ba5b856295301dbcd",
    "bytes": 187990,
    "sha256": "b2ae60578f635ed087333ea5c3ee68daf511d8796054e4c36b9b9c758b47a263"
  },
  "previousProjection": {
    "gitBlob": "3a1e2cf603b3abf502d6f2abbef2bc81dca823f4",
    "bytes": 23468,
    "sha256": "723b507ddb5a009ff054dd94ec1bb4b744780a4d2fd18fcaef7592182826f3af"
  },
  "baselineObservation": {
    "gitBlob": "b12895e4f7f90b441b023ac893a824e22ff62b4f",
    "bytes": 29942,
    "sha256": "268168b4a7e353ba414e507b72413d0ba4b6928cfc443ceae33de4f0fae4ba5d"
  },
  "baselineRootQualification": {
    "gitBlob": "2d96dd3da2cc438776866d53fb71f08ccc4986f2",
    "bytes": 10164,
    "sha256": "7e3c18c7145d11586099c07f7cf6f66659469738a25676af0c0a91f7b9defb6e"
  },
  "changedBytesAndTargetsRootQualification": {
    "gitBlob": "fb130458ce29f6627ee0ae11958a9aa8b846a917",
    "bytes": 5505,
    "sha256": "f430c0388375cf62a20082152f1605ca21f52309b50b21558cefe321b8c7a982"
  },
  "triggeringFailure": {
    "gitBlob": "48ae8a03ef5c2a2e5c808afad5eb84ab28b35a60",
    "bytes": 975,
    "sha256": "26aabbfeb57c44dc0599a84122b6bb2ea64305adb4ababd742d38b63c61fcdcb"
  },
  "fileCount": 50,
  "symlinkCount": 16,
  "originalExpectationPreserved": true,
  "rows": [
    {
      "path": "/etc/ld.so.cache",
      "metadata11": [
        "2049",
        "4821",
        "33188",
        "0",
        "0",
        "1",
        "50820",
        "104",
        "1795934290379218040",
        "1795761490876919491",
        "1795761490879919508"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/net/cgo_linux.go",
      "metadata11": [
        "2064",
        "4728894",
        "33188",
        "1001",
        "1002",
        "1",
        "642",
        "8",
        "1795915064805352778",
        "1793651780000000000",
        "1795390907592253988"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/net/cgo_resnew.go",
      "metadata11": [
        "2064",
        "4728897",
        "33188",
        "1001",
        "1002",
        "1",
        "580",
        "8",
        "1795915064807352791",
        "1793651780000000000",
        "1795390907592822191"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/net/cgo_socknew.go",
      "metadata11": [
        "2064",
        "4728899",
        "33188",
        "1001",
        "1002",
        "1",
        "753",
        "8",
        "1795915064808352797",
        "1793651780000000000",
        "1795390907593126033"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/net/cgo_unix_cgo.go",
      "metadata11": [
        "2064",
        "4728904",
        "33188",
        "1001",
        "1002",
        "1",
        "2482",
        "8",
        "1795915064812352821",
        "1793651780000000000",
        "1795390907594021839"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/net/cgo_unix_cgo_res.go",
      "metadata11": [
        "2064",
        "4728905",
        "33188",
        "1001",
        "1002",
        "1",
        "892",
        "8",
        "1795915064813352828",
        "1793651780000000000",
        "1795390907594207520"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/abi_arm64.h",
      "metadata11": [
        "2064",
        "4729789",
        "33188",
        "1001",
        "1002",
        "1",
        "1531",
        "8",
        "1795915071295392816",
        "1793651780000000000",
        "1795390907786876743"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/abi_ppc64x.h",
      "metadata11": [
        "2064",
        "4729791",
        "33188",
        "1001",
        "1002",
        "1",
        "6709",
        "16",
        "1795915071296392822",
        "1793651780000000000",
        "1795390907787224665"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/cgo.go",
      "metadata11": [
        "2064",
        "4729808",
        "33188",
        "1001",
        "1002",
        "1",
        "1324",
        "8",
        "1795915071313392927",
        "1793651780000000000",
        "1795390907790178962"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_arm64.S",
      "metadata11": [
        "2064",
        "4729818",
        "33188",
        "1001",
        "1002",
        "1",
        "1789",
        "8",
        "1795915071320392970",
        "1793651780000000000",
        "1795390907791943053"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_clearenv.c",
      "metadata11": [
        "2064",
        "4729819",
        "33188",
        "1001",
        "1002",
        "1",
        "369",
        "8",
        "1795915071321392976",
        "1793651780000000000",
        "1795390907792094974"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_context.c",
      "metadata11": [
        "2064",
        "4729820",
        "33188",
        "1001",
        "1002",
        "1",
        "470",
        "8",
        "1795915071322392982",
        "1793651780000000000",
        "1795390907792294135"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_fatalf.c",
      "metadata11": [
        "2064",
        "4729821",
        "33188",
        "1001",
        "1002",
        "1",
        "781",
        "8",
        "1795915071322392982",
        "1793651780000000000",
        "1795390907792470976"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_libinit_unix.c",
      "metadata11": [
        "2064",
        "4729823",
        "33188",
        "1001",
        "1002",
        "1",
        "6903",
        "16",
        "1795915071325393001",
        "1793651780000000000",
        "1795390907792881819"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_mmap.c",
      "metadata11": [
        "2064",
        "4729829",
        "33188",
        "1001",
        "1002",
        "1",
        "916",
        "8",
        "1795915071351393161",
        "1793651780000000000",
        "1795390907794005705"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_setenv.c",
      "metadata11": [
        "2064",
        "4729833",
        "33188",
        "1001",
        "1002",
        "1",
        "487",
        "8",
        "1795915071354393179",
        "1793651780000000000",
        "1795390907794703469"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_sigaction.c",
      "metadata11": [
        "2064",
        "4729834",
        "33188",
        "1001",
        "1002",
        "1",
        "2257",
        "8",
        "1795915071354393179",
        "1793651780000000000",
        "1795390907794876030"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_traceback.c",
      "metadata11": [
        "2064",
        "4729835",
        "33188",
        "1001",
        "1002",
        "1",
        "1561",
        "8",
        "1795915071355393186",
        "1793651780000000000",
        "1795390907795033631"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_unix.c",
      "metadata11": [
        "2064",
        "4729836",
        "33188",
        "1001",
        "1002",
        "1",
        "1380",
        "8",
        "1795915071355393186",
        "1793651780000000000",
        "1795390907795234312"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/gcc_util.c",
      "metadata11": [
        "2064",
        "4729837",
        "33188",
        "1001",
        "1002",
        "1",
        "1498",
        "8",
        "1795915071356393192",
        "1793651780000000000",
        "1795390907795394233"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/libcgo.h",
      "metadata11": [
        "2064",
        "4729841",
        "33188",
        "1001",
        "1002",
        "1",
        "4652",
        "16",
        "1795915071358393204",
        "1793651780000000000",
        "1795390907796110438"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/libcgo_unix.h",
      "metadata11": [
        "2064",
        "4729842",
        "33188",
        "1001",
        "1002",
        "1",
        "363",
        "8",
        "1795915071359393210",
        "1793651780000000000",
        "1795390907796354239"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/linux_syscall.c",
      "metadata11": [
        "2064",
        "4729844",
        "33188",
        "1001",
        "1002",
        "1",
        "1925",
        "8",
        "1795915071360393216",
        "1793651780000000000",
        "1795390907796738201"
      ],
      "kind": "file"
    },
    {
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo/pthread_unix.c",
      "metadata11": [
        "2064",
        "4729848",
        "33188",
        "1001",
        "1002",
        "1",
        "3765",
        "8",
        "1795915071363393235",
        "1793651780000000000",
        "1795390907797450126"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/bin/aarch64-linux-gnu-as",
      "metadata11": [
        "2049",
        "27328",
        "33261",
        "0",
        "0",
        "1",
        "464304",
        "912",
        "1795880060493340455",
        "1795561426000000000",
        "1795761442343644161"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/bin/aarch64-linux-gnu-gcc-13",
      "metadata11": [
        "2049",
        "102372",
        "33261",
        "0",
        "0",
        "1",
        "990040",
        "1936",
        "1795936966811148621",
        "1766091591000000000",
        "1795391112788940428"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/bin/aarch64-linux-gnu-ld.bfd",
      "metadata11": [
        "2049",
        "27339",
        "33261",
        "0",
        "0",
        "1",
        "1710520",
        "3352",
        "1795973490697168121",
        "1795561426000000000",
        "1795761442344644166"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/bin/python3.12",
      "metadata11": [
        "2049",
        "8118",
        "33261",
        "0",
        "0",
        "1",
        "7845048",
        "15328",
        "1795904599677730172",
        "1788171506000000000",
        "1789108964073667889"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/ld-linux-aarch64.so.1",
      "metadata11": [
        "2049",
        "137634",
        "33261",
        "0",
        "0",
        "1",
        "203968",
        "400",
        "1795932432488359106",
        "1793899106000000000",
        "1794636344955928285"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libbfd-2.42-system.so",
      "metadata11": [
        "2049",
        "27650",
        "33188",
        "0",
        "0",
        "1",
        "1648264",
        "3232",
        "1795973490701168144",
        "1795561426000000000",
        "1795761442497645034"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libc.so",
      "metadata11": [
        "2049",
        "102233",
        "33188",
        "0",
        "0",
        "1",
        "291",
        "8",
        "1795916995790867067",
        "1793899106000000000",
        "1795391110165924956"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libc.so.6",
      "metadata11": [
        "2049",
        "137637",
        "33261",
        "0",
        "0",
        "1",
        "1722920",
        "3368",
        "1795932432488359106",
        "1793899106000000000",
        "1794636344955928285"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libctf.so.0.0.0",
      "metadata11": [
        "2049",
        "27306",
        "33188",
        "0",
        "0",
        "1",
        "265360",
        "520",
        "1795973490711168203",
        "1795561426000000000",
        "1795761441794641048"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libgmp.so.10.5.0",
      "metadata11": [
        "2049",
        "5977",
        "33188",
        "0",
        "0",
        "1",
        "526632",
        "1032",
        "1795928423398881786",
        "1727872851000000000",
        "1787399920990171805"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libisl.so.23.3.0",
      "metadata11": [
        "2049",
        "102267",
        "33188",
        "0",
        "0",
        "1",
        "2104984",
        "4112",
        "1795838902990511701",
        "1727872850000000000",
        "1795391110372926177"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libjansson.so.4.14.0",
      "metadata11": [
        "2049",
        "6311",
        "33188",
        "0",
        "0",
        "1",
        "67920",
        "136",
        "1795916995693866473",
        "1711848366000000000",
        "1787399921065174372"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libm.so.6",
      "metadata11": [
        "2049",
        "137640",
        "33188",
        "0",
        "0",
        "1",
        "591800",
        "1160",
        "1795932633502523039",
        "1793899106000000000",
        "1794636344955928285"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libmpc.so.3.3.1",
      "metadata11": [
        "2049",
        "102274",
        "33188",
        "0",
        "0",
        "1",
        "134232",
        "264",
        "1795838902997511742",
        "1727872851000000000",
        "1795391110466926732"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libmpfr.so.6.2.1",
      "metadata11": [
        "2049",
        "6213",
        "33188",
        "0",
        "0",
        "1",
        "694240",
        "1360",
        "1795942583464592604",
        "1727872852000000000",
        "1787399921048173790"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libopcodes-2.42-system.so",
      "metadata11": [
        "2049",
        "27653",
        "33188",
        "0",
        "0",
        "1",
        "1381392",
        "2712",
        "1795880060499340488",
        "1795561426000000000",
        "1795761442497645034"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libpthread.a",
      "metadata11": [
        "2049",
        "102242",
        "33188",
        "0",
        "0",
        "1",
        "8",
        "8",
        "1795959236624205326",
        "1793899106000000000",
        "1795391110165924956"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libresolv.so.2",
      "metadata11": [
        "2049",
        "137650",
        "33188",
        "0",
        "0",
        "1",
        "67720",
        "136",
        "1795933175479670137",
        "1793899106000000000",
        "1794636344956928291"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5",
      "metadata11": [
        "2049",
        "5157",
        "33188",
        "0",
        "0",
        "1",
        "133296",
        "264",
        "1795904224016542845",
        "1723170801000000000",
        "1787399920938170025"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libsframe.so.1.0.0",
      "metadata11": [
        "2049",
        "29799",
        "33188",
        "0",
        "0",
        "1",
        "67752",
        "136",
        "1795973490736168349",
        "1795561426000000000",
        "1795761442808646797"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libz.so.1.3",
      "metadata11": [
        "2049",
        "27108",
        "33188",
        "0",
        "0",
        "1",
        "133272",
        "264",
        "1795934018721628262",
        "1792616177000000000",
        "1792823431613970279"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libzstd.so.1.5.5",
      "metadata11": [
        "2049",
        "4882",
        "33188",
        "0",
        "0",
        "1",
        "657432",
        "1288",
        "1795903408157781731",
        "1723170802000000000",
        "1787399920898168656"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/gcc/aarch64-linux-gnu/13/libgcc.a",
      "metadata11": [
        "2049",
        "533314",
        "33188",
        "0",
        "0",
        "1",
        "3099922",
        "6056",
        "1795916995784867030",
        "1766091591000000000",
        "1795391112219937072"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/lib/gcc/aarch64-linux-gnu/13/libgcc_s.so",
      "metadata11": [
        "2049",
        "533316",
        "33188",
        "0",
        "0",
        "1",
        "132",
        "8",
        "1795916995790867067",
        "1766091591000000000",
        "1795391112219937072"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/libexec/gcc/aarch64-linux-gnu/13/cc1",
      "metadata11": [
        "2049",
        "533225",
        "33261",
        "0",
        "0",
        "1",
        "26761448",
        "52280",
        "1795880060365339748",
        "1766091591000000000",
        "1795391110832928891"
      ],
      "kind": "file"
    },
    {
      "path": "/usr/libexec/gcc/aarch64-linux-gnu/13/collect2",
      "metadata11": [
        "2049",
        "533343",
        "33261",
        "0",
        "0",
        "1",
        "331800",
        "656",
        "1795838903120512459",
        "1766091591000000000",
        "1795391112788940428"
      ],
      "kind": "file"
    },
    {
      "path": "/bin",
      "metadata11": [
        "2049",
        "12",
        "41471",
        "0",
        "0",
        "1",
        "7",
        "0",
        "1795903428448900120",
        "1713791283000000000",
        "1787399920529156026"
      ],
      "kind": "symlink"
    },
    {
      "path": "/lib",
      "metadata11": [
        "2049",
        "1665",
        "41471",
        "0",
        "0",
        "1",
        "7",
        "0",
        "1795903402378748013",
        "1713791283000000000",
        "1787399920624159277"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/bin/aarch64-linux-gnu-ld",
      "metadata11": [
        "2049",
        "27640",
        "41471",
        "0",
        "0",
        "1",
        "24",
        "0",
        "1795973490664167928",
        "1795561426000000000",
        "1795761442347644183"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/bin/as",
      "metadata11": [
        "2049",
        "27693",
        "41471",
        "0",
        "0",
        "1",
        "20",
        "0",
        "1795880060492340450",
        "1795561426000000000",
        "1795761442597645601"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/bin/ld",
      "metadata11": [
        "2049",
        "28933",
        "41471",
        "0",
        "0",
        "1",
        "20",
        "0",
        "1795973490664167928",
        "1795561426000000000",
        "1795761442597645601"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libctf.so.0",
      "metadata11": [
        "2049",
        "27307",
        "41471",
        "0",
        "0",
        "1",
        "15",
        "0",
        "1795973490710168197",
        "1795561426000000000",
        "1795761441794641048"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libgmp.so.10",
      "metadata11": [
        "2049",
        "5978",
        "41471",
        "0",
        "0",
        "1",
        "16",
        "0",
        "1795928423398881786",
        "1727872851000000000",
        "1787399920990171805"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libisl.so.23",
      "metadata11": [
        "2049",
        "102269",
        "41471",
        "0",
        "0",
        "1",
        "16",
        "0",
        "1795961075918079713",
        "1727872850000000000",
        "1795391110372926177"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libjansson.so.4",
      "metadata11": [
        "2049",
        "6312",
        "41471",
        "0",
        "0",
        "1",
        "20",
        "0",
        "1795916995692866467",
        "1711848366000000000",
        "1787399921065174372"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libmpc.so.3",
      "metadata11": [
        "2049",
        "102275",
        "41471",
        "0",
        "0",
        "1",
        "15",
        "0",
        "1795961338342630564",
        "1727872851000000000",
        "1795391110466926732"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libmpfr.so.6",
      "metadata11": [
        "2049",
        "6214",
        "41471",
        "0",
        "0",
        "1",
        "16",
        "0",
        "1795942583464592604",
        "1727872852000000000",
        "1787399921048173790"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libresolv.so",
      "metadata11": [
        "2049",
        "102258",
        "41471",
        "0",
        "0",
        "1",
        "14",
        "0",
        "1795961338342630564",
        "1793899106000000000",
        "1795391110165924956"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libsframe.so.1",
      "metadata11": [
        "2049",
        "29800",
        "41471",
        "0",
        "0",
        "1",
        "18",
        "0",
        "1795973490716500634",
        "1795561426000000000",
        "1795761442808646797"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libz.so.1",
      "metadata11": [
        "2049",
        "27124",
        "41471",
        "0",
        "0",
        "1",
        "11",
        "0",
        "1795934018721628262",
        "1792616177000000000",
        "1792823431613970279"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libzstd.so.1",
      "metadata11": [
        "2049",
        "4888",
        "41471",
        "0",
        "0",
        "1",
        "16",
        "0",
        "1795903408157781731",
        "1723170802000000000",
        "1787399920899168690"
      ],
      "kind": "symlink"
    },
    {
      "path": "/usr/lib/ld-linux-aarch64.so.1",
      "metadata11": [
        "2049",
        "137661",
        "41471",
        "0",
        "0",
        "1",
        "39",
        "0",
        "1795932432486359095",
        "1793899106000000000",
        "1794636344956928291"
      ],
      "kind": "symlink"
    }
  ]
}
'''
PAYLOAD_PIN = {"gitBlob":"120abe4f28e442c473e12eccb7d58125c3b81920","bytes":24543,"sha256":"efd85a83cf2cdd3c11895041eaccdeb0991785f35f5d1a0f243ab5daefd13b4b"}
FDS = {}
ORPHAN = None
SCANNER = None
CLOSE_ERRORS = []
LIMIT_OBSERVATIONS = []
OWNED_SIGNALS = {signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
OPERATIONS = 0
PEAK_FDS = 0
OLD_HANDLER = None
ALARM_INSTALLED = False
RESTORATION_ERRORS = []
def check_time():
    need(time.monotonic() < DEADLINE,"fixed ten-second file-link diagnostic")

def need(value,message):
    if not value:
        raise RuntimeError(message)

def close_error(label,error):
    if len(CLOSE_ERRORS)<48:
        CLOSE_ERRORS.append(label+": "+type(error).__name__+": "+str(error)[:256])

def custody():
    held=list(FDS.values())+([] if ORPHAN is None else [ORPHAN])
    return {"ownedDescriptors":len(held),"ownedScanners":int(SCANNER is not None),
            "uncertainDescriptors":[{"fd":r["fd"],"path":r["path"]}
                for r in held if r["uncertainClose"]],
            "uncertainScannerClose":SCANNER is not None and SCANNER["uncertainClose"],
            "closeErrors":list(CLOSE_ERRORS),
            "allClosed":not FDS and ORPHAN is None and SCANNER is None and not CLOSE_ERRORS}

def own_open(path,flags,mode=0o600,dir_fd=None):
    global ORPHAN
    check_time()
    need(ORPHAN is None and
         len(FDS)+int(SCANNER is not None)<48,"bounded live owned handles")
    entry={"fd":None,"path":str(path),"uncertainClose":False}
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        ORPHAN=entry
        try:
            fd=os.open(path,flags|os.O_CLOEXEC,mode,dir_fd=dir_fd)
        except BaseException:
            ORPHAN=None
            raise
        entry["fd"]=fd
        try:
            FDS[fd]=entry
        except BaseException:
            entry["uncertainClose"]=True
            try:
                os.close(fd)
            except BaseException as error:
                close_error("registration cleanup",error)
            else:
                ORPHAN=None
            raise
        ORPHAN=None
        return fd
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def close(fd):
    if fd is None:
        return
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        need(fd in FDS,"only close a registered owned descriptor")
        row=FDS[fd]
        need(not row["uncertainClose"],"never retry an uncertain numeric descriptor")
        row["uncertainClose"]=True
        try:
            os.close(fd)
        except BaseException as error:
            close_error("owned descriptor",error)
            raise
        else:
            del FDS[fd]
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def close_scanner():
    global SCANNER
    if SCANNER is None:
        return
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        need(not SCANNER["uncertainClose"],"never retry uncertain iterator closure")
        SCANNER["uncertainClose"]=True
        try:
            SCANNER["iterator"].close()
        except BaseException as error:
            close_error("owned scanner",error)
            raise
        else:
            SCANNER=None
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def cleanup():
    if SCANNER is not None and not SCANNER["uncertainClose"]:
        try:
            close_scanner()
        except BaseException as error:
            if SCANNER is None or not SCANNER["uncertainClose"]:
                close_error("scanner cleanup bookkeeping",error)
    for fd in tuple(FDS):
        if FDS[fd]["uncertainClose"]:
            continue
        try:
            close(fd)
        except BaseException as error:
            if fd not in FDS or not FDS[fd]["uncertainClose"]:
                close_error("descriptor cleanup bookkeeping",error)

def preserve_inherited_limits():
    specs=(("AS",resource.RLIMIT_AS,67108864,67108864),
           ("CPU",resource.RLIMIT_CPU,2,3),
           ("NOFILE",resource.RLIMIT_NOFILE,32,32),
           ("FSIZE",resource.RLIMIT_FSIZE,0,0),
           ("CORE",resource.RLIMIT_CORE,0,0))
    for name,kind,soft_cap,hard_cap in specs:
        before=resource.getrlimit(kind)
        need(all(type(v) is int and (v>=0 or v==resource.RLIM_INFINITY)
                 for v in before),"recognized inherited limit pair")
        hard=hard_cap if before[1]==resource.RLIM_INFINITY else min(before[1],hard_cap)
        soft=min(soft_cap,hard) if before[0]==resource.RLIM_INFINITY else min(before[0],soft_cap,hard)
        LIMIT_OBSERVATIONS.append({"name":name,"softCeiling":soft_cap,"hardCeiling":hard_cap,
            "before":[str(v) for v in before],"requested":[str(soft),str(hard)],"applied":None})
    for (_name,kind,_soft,_hard),row in zip(specs,LIMIT_OBSERVATIONS):
        pair=tuple(int(v) for v in row["requested"])
        resource.setrlimit(kind,pair)
        actual=resource.getrlimit(kind)
        row["applied"]=[str(v) for v in actual]
        need(actual==pair,"exact applied non-raising resource pair")


def counted(operation,*args,**kwargs):
    global OPERATIONS
    check_time()
    need(OPERATIONS < 8192,"finite named open/stat operation bound")
    OPERATIONS += 1
    return operation(*args,**kwargs)

def meta(value):
    return [str(x) for x in (value.st_dev,value.st_ino,value.st_mode,value.st_uid,value.st_gid,
        value.st_nlink,value.st_size,value.st_blocks,value.st_atime_ns,value.st_mtime_ns,value.st_ctime_ns)]

def open_dir(name,parent=None):
    global PEAK_FDS
    flags=os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    fd=counted(own_open,name,flags,dir_fd=parent)
    PEAK_FDS=max(PEAK_FDS,len(FDS))
    return fd

def open_leaf(name,parent):
    global PEAK_FDS
    flags=os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC
    fd=counted(own_open,name,flags,dir_fd=parent)
    PEAK_FDS=max(PEAK_FDS,len(FDS))
    return fd

def observe(path,kind):
    expected_type=stat.S_ISREG if kind=="file" else stat.S_ISLNK
    root=open_dir("/")
    try:
        before_root=meta(counted(os.fstat,root))
        need(meta(counted(os.stat,"/",follow_symlinks=False))==before_root,
             "root descriptor and physical name full11")
        parent=root
        links=[]
        parts=path.split("/")[1:]
        for index,name in enumerate(parts):
            leaf=index==len(parts)-1
            before=meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False))
            need(expected_type(int(before[2])) if leaf else stat.S_ISDIR(int(before[2])),
                 "expected regular/symlink leaf or ordinary physical ancestor")
            child=open_leaf(name,parent) if leaf else open_dir(name,parent)
            opened=meta(counted(os.fstat,child))
            named=meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False))
            need((expected_type(int(opened[2])) and expected_type(int(named[2]))) if leaf else
                 (stat.S_ISDIR(int(opened[2])) and stat.S_ISDIR(int(named[2]))),
                 "opened and named leaf/ancestor retain the required physical type")
            need(opened==before==named,"physical discovery/open/name full11")
            links.append((parent,name,child,before))
            parent=child
        current=meta(counted(os.fstat,parent))
        need(expected_type(int(current[2])),"final leaf has exactly the declared inode type")
        for parent_fd,name,child,before in links:
            need(meta(counted(os.fstat,child))==before==
                 meta(counted(os.stat,name,dir_fd=parent_fd,follow_symlinks=False)),
                 "every physical ancestor and leaf remains stable across this observation")
        need(meta(counted(os.fstat,root))==before_root==
             meta(counted(os.stat,"/",follow_symlinks=False)),
             "physical root full11 remains stable")
        return current
    finally:
        cleanup()
        need(custody()["allClosed"],"positive descriptor closure after one path")

def encode_frame(value):
    raw=json.dumps(value,sort_keys=True,separators=(",",":"),
                   ensure_ascii=True,allow_nan=False).encode("ascii")
    need(len(raw)<=65536,"complete canonical raw JSON exceeds64KiB")
    compressor=zlib.compressobj(9,zlib.DEFLATED,-15)
    body=(b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\xff"+
          compressor.compress(raw)+compressor.flush()+
          struct.pack("<II",zlib.crc32(raw)&0xffffffff,len(raw)))
    envelope={"rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),
              "gzipBytes":len(body),"body":base64.b64encode(body).decode("ascii")}
    wire=json.dumps(envelope,sort_keys=True,separators=(",",":"),
                    ensure_ascii=True,allow_nan=False).encode("ascii")
    need(len(wire)<=32768,"complete four-key envelope exceeds32KiB")
    return wire+b"\n"

def stopped(_signum,_frame):
    raise RuntimeError("fixed ten-second file-link diagnostic alarm")

out={"schema":"pinkha-gnu7-current66-file-link-diagnostic-v1","status":"FAIL",
     "expectedProjectionPin":PAYLOAD_PIN,"rows":[],"completedPasses":0,
     "payloadBytesRead":0,"readlinkOperations":0,"directoryNamesEnumerated":0,
     "children":0,"targetWrites":0,"networkOperations":0,"xattrReads":0,
     "GNUCommands":0,"originalNineteenReplayed":0,
     "originalExpectedMetadataUnmodified":True,"causeAttributed":False,
     "runtimeOrReuseAcceptance":False,"completeResultRetained":True}
exit_code=1
try:
    need(sys.platform=="linux" and os.uname().nodename=="torah-social" and
         os.uname().machine=="aarch64" and os.getuid()==os.geteuid()==0,
         "existing root Oracle Linux aarch64")
    raw=PAYLOAD_TEXT.encode("ascii")
    need(len(raw)==PAYLOAD_PIN["bytes"]<=32768 and
         hashlib.sha256(raw).hexdigest()==PAYLOAD_PIN["sha256"] and
         hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()==PAYLOAD_PIN["gitBlob"],
         "exact immutable received expectation projection")
    payload=json.loads(raw)
    need(payload["schema"]=="pinkha-gnu7-current-file-link66-received-extraction-v1" and
         payload["originalExpectationPreserved"] is True and
         payload["fileCount"]==50 and payload["symlinkCount"]==16,
         "closed genuine current-observer projection")
    rows=payload["rows"]
    need(type(rows) is list and len(rows)==66 and len({r["path"] for r in rows})==66 and
         sum(r["kind"]=="file" for r in rows)==50 and
         sum(r["kind"]=="symlink" for r in rows)==16,
         "exact50 regular and16 symlink predetermined inode paths")
    for row in rows:
        path=row["path"]
        need(set(row)=={"path","metadata11","kind"} and
             row["kind"] in ("file","symlink") and type(path) is str and
             path.startswith("/") and path!="/" and "\\" not in path and "//" not in path and
             "." not in path.split("/") and ".." not in path.split("/") and
             len(path.split("/"))<=10 and not path.endswith("/") and
             type(row["metadata11"]) is list and len(row["metadata11"])==11 and
             all(type(x) is str and x.isascii() and x.isdecimal() and x==str(int(x))
                 for x in row["metadata11"]),
             "bounded exact physical path and eleven canonical decimal strings")
        need(stat.S_ISREG(int(row["metadata11"][2])) if row["kind"]=="file" else
             stat.S_ISLNK(int(row["metadata11"][2])),
             "original full11 has the declared regular/symlink inode type")
    preserve_inherited_limits()
    OLD_HANDLER=signal.getsignal(signal.SIGALRM)
    need(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0),"never replace an active borrowed alarm")
    signal.signal(signal.SIGALRM,stopped)
    ALARM_INSTALLED=True
    signal.setitimer(signal.ITIMER_REAL,max(.000001,DEADLINE-time.monotonic()))
    for row in rows:
        check_time()
        current=observe(row["path"],row["kind"])
        out["rows"].append({"path":row["path"],"kind":row["kind"],
            "originalFull11":list(row["metadata11"]),"currentFull11":current,
            "changedIndices":[i for i in range(11) if row["metadata11"][i]!=current[i]],
            "currentDiscoveryOpenFinalExact":True,"secondPassFull11Exact":False})
    out["completedPasses"]=1
    for row in out["rows"]:
        need(observe(row["path"],row["kind"])==row["currentFull11"],
             "second complete exact66 pass agrees with the first current full11")
        row["secondPassFull11Exact"]=True
    out["completedPasses"]=2
    check_time()
    out["status"]="EXACT66_METADATA_OBSERVED_NO_REUSE_GRANT"
    exit_code=0
except BaseException as error:
    out["error"]={"type":type(error).__name__,"message":str(error)[:1200]}
finally:
    cleanup()
    if ALARM_INSTALLED:
        try:
            signal.setitimer(signal.ITIMER_REAL,0)
        except BaseException as error:
            RESTORATION_ERRORS.append("cancel alarm: "+type(error).__name__)
        try:
            signal.signal(signal.SIGALRM,OLD_HANDLER)
        except BaseException as error:
            RESTORATION_ERRORS.append("restore alarm handler: "+type(error).__name__)
out["descriptorCustody"]=custody()
out["allOwnedDescriptorsClosed"]=out["descriptorCustody"]["allClosed"]
out["alarmRestorationErrors"]=RESTORATION_ERRORS
out["appliedResourceLimits"]=LIMIT_OBSERVATIONS
out["namedOpenStatOperations"]=OPERATIONS
out["peakOwnedDescriptors"]=PEAK_FDS
out["changedFileCount"]=sum(row["kind"]=="file" and bool(row["changedIndices"])
                            for row in out["rows"])
out["changedSymlinkCount"]=sum(row["kind"]=="symlink" and bool(row["changedIndices"])
                               for row in out["rows"])
out["seconds"]=time.monotonic()-START
if not out["allOwnedDescriptorsClosed"] or RESTORATION_ERRORS or out["seconds"]>=10:
    out["status"]="FAIL"
    exit_code=1
try:
    check_time()
    wire=encode_frame(out)
    check_time()
except BaseException as error:
    exit_code=1
    fallback={"schema":out["schema"],"status":"FAIL","completeResultRetained":False,
        "error":{"type":type(error).__name__,"message":str(error)[:1200]},
        "priorStatus":out["status"],"priorError":out.get("error"),
        "expectedProjectionPin":PAYLOAD_PIN,"completedPasses":out["completedPasses"],
        "observedRowsOmitted":len(out["rows"]),"namedOpenStatOperations":OPERATIONS,
        "allOwnedDescriptorsClosed":out["allOwnedDescriptorsClosed"],
        "descriptorCustody":out["descriptorCustody"],
        "alarmRestorationErrors":RESTORATION_ERRORS,"appliedResourceLimits":LIMIT_OBSERVATIONS,
        "payloadBytesRead":0,"readlinkOperations":0,"children":0,"targetWrites":0,
        "originalNineteenReplayed":0,"runtimeOrReuseAcceptance":False}
    wire=encode_frame(fallback)
sys.stdout.buffer.write(wire)
sys.stdout.buffer.flush()
check_time()
raise SystemExit(exit_code)
