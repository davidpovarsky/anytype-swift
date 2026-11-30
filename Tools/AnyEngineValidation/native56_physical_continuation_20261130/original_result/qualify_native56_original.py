"""Pure qualification of the fixed Native56 entry/owner original boundary.

Only received bytes and closed JSON arguments are inspected. This module never
executes an original control, opens a path, changes resources, probes a PID or
starts a child. The caller supplies one existing zero-argument checkpoint.
Success qualifies this outer/owner/final-receipt boundary only. The actual
dispatch-body join and all original command/log/build/prerequisite evidence
remain independent obligations; no standalone Native56 or prerequisite grant
is returned.
"""
import base64
import hashlib
import json
import math
from pathlib import PurePosixPath as Path
import re
import struct
import zlib

MIB = 1048576
PROVIDER_CAP = 262144
STDOUT_CAP = 98304
BINDING_CAP = 65536
RECEIPT_CAP = 8 * MIB
CLOSURE_GZIP_CAP = 49152
CLOSURE_RAW_CAP = 2 * MIB
RECEIVED_CAP = 18 * MIB
DECODED_CAP = 3 * MIB
JSON_NODE_CAP = 2000000
JSON_DEPTH_CAP = 64
PREP = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-preparation1"
ENTRY_PATH = PREP + "/native56_entry.py"
OWNER_PATH = PREP + "/native56_owner.py"
ANCESTORS = ("/", "/mnt", "/mnt/development", "/mnt/development/projects",
             "/mnt/development/projects/evidence")
DIRECTORIES = (".", "models", "models/any", "models/sdk")
DYNAMIC_FILES = ("invocation.json", "native56_entry.py", "root-cache-release.json")
CLOSURE_ORDER = ("osuser_inputs", "gnu", "public", "owned", "source", "resources",
                 "view", "owner-files")
OSUSER_ACTION_IDS = ("cgo_lookup_cgo.go-default", "cgo_lookup_cgo.go-unoptimized",
    "cgo_lookup_cgo.go-wrapper-headers", "getgrouplist_unix.go-default",
    "getgrouplist_unix.go-unoptimized", "getgrouplist_unix.go-wrapper-headers",
    "osuser-common-export-headers")

ENTRY_PIN = json.loads("{\"gitBlob\":\"dbdcd538a06729dafd6ca74d645f73b1dad2cffd\",\"bytes\":47065,\"sha256\":\"16e010af5d414322a53bcbc60cd0cbbb33b3be5bc0ff8c63f739b8b19fb54a47\"}")
OWNER_PIN = json.loads("{\"gitBlob\":\"13f37cf2e2ac07836f83b76b5a063e5c6a342b7d\",\"bytes\":110213,\"sha256\":\"3695f97694a697a62f33db1cd5a47778e06f29310e7304eb7c41aa0a9b89df96\"}")
ASSIGNMENT_PIN = json.loads("{\"gitBlob\":\"1fa0dc88dd3f9dcc5126ce94b0d95722cb9b55bd\",\"bytes\":6922,\"sha256\":\"5ac2573f2d3847bb8fa51c79f5303e38863788ccf4786e72b4d0ff047606b980\"}")
FIXED_FILES = json.loads("[{\"path\":\"metadata-controller.py\",\"pin\":{\"gitBlob\":\"414321c9d11dbbdc47edf64b8d0edfdb32eeae88\",\"bytes\":56178,\"sha256\":\"2841aad13d6aa736a38c5e7d3b98a0284de020ca39de1fd2535acdbd588dc015\"}},{\"path\":\"metadata-packet.json\",\"pin\":{\"gitBlob\":\"bfe9b60edd9a0e97d907f3ec721b248318488b07\",\"bytes\":2090781,\"sha256\":\"06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a\"}},{\"path\":\"metadata-qualification.json\",\"pin\":{\"gitBlob\":\"6ea1e2cf905b74d073972fe012d430d451fa95c1\",\"bytes\":148221,\"sha256\":\"a38f7afe701dd477f71da9f1a4f2a4f469bbac6e9a025c2ab4a838c57355de76\"}},{\"path\":\"models/any/model.json.part000.txt\",\"pin\":{\"gitBlob\":\"58f057e38bb8a77aa27d632f06f88b19caa47372\",\"bytes\":262144,\"sha256\":\"b024700133122a1a3133ec4b80a5e9aa6c1e4f8e065c0011b04b5f18af72c21e\"}},{\"path\":\"models/any/model.json.part001.txt\",\"pin\":{\"gitBlob\":\"f505a8a5b746f50db7f6c3838708ed13ee830848\",\"bytes\":262144,\"sha256\":\"e01cc73a0c0dde2efc1e292017f6dcb2db9cea8e85d8f5a31b3b749bc16d6d57\"}},{\"path\":\"models/any/model.json.part002.txt\",\"pin\":{\"gitBlob\":\"578ae75772d181ebb0d9b49a9d918d20276ff58c\",\"bytes\":262144,\"sha256\":\"5797c7efbe2865966f0be112e856ea287ee57596bab9600696ae9bb686b49be0\"}},{\"path\":\"models/any/model.json.part003.txt\",\"pin\":{\"gitBlob\":\"0fbd4df9abd33c028ce719c928440b2daea0af91\",\"bytes\":262144,\"sha256\":\"6b144241de2621462e655940524d31ab95535549500d31aacbd956bf9f1cbfaf\"}},{\"path\":\"models/any/model.json.part004.txt\",\"pin\":{\"gitBlob\":\"07f33b61fb1340bec630d0c84772c3ea967a1da4\",\"bytes\":262144,\"sha256\":\"929ede33a19c9b593db4ed296eab23179759e56d35f554956a0c2e9c22625975\"}},{\"path\":\"models/any/model.json.part005.txt\",\"pin\":{\"gitBlob\":\"745254f830e23b0ed6bbe00943f756435a094d54\",\"bytes\":262144,\"sha256\":\"c5f36f086ccdc8ab16fef980461bf92421a762d876d233ab14e7411d310d2646\"}},{\"path\":\"models/any/model.json.part006.txt\",\"pin\":{\"gitBlob\":\"0eed96740fbc9260d8a01bdaceba11dac1706904\",\"bytes\":262144,\"sha256\":\"52eb9810aae872aaa7e3c29633c2d49531b9ac2845214c8a01f9759e7017e233\"}},{\"path\":\"models/any/model.json.part007.txt\",\"pin\":{\"gitBlob\":\"e1802b8ca3e13525638a1a06c87c18acc50490e4\",\"bytes\":262144,\"sha256\":\"dc8dd141ab5325c9cc70b90f1e4c95767669944739345633a72ed3c01a25c0f1\"}},{\"path\":\"models/any/model.json.part008.txt\",\"pin\":{\"gitBlob\":\"f57d8a4bb2fff5aefb9ebf62808b68afadca3b14\",\"bytes\":262144,\"sha256\":\"5823ed970c9f90585b433f233c1085f4a71edd9a8a4a5a6688891db940f07869\"}},{\"path\":\"models/any/model.json.part009.txt\",\"pin\":{\"gitBlob\":\"bea2b980631d86343a295a2f20764a6f1199dc39\",\"bytes\":262144,\"sha256\":\"d6b380a46606b19abbd0da784359bee09abab6b5bbe7454ce8a3ff8ad3ac1d74\"}},{\"path\":\"models/any/model.json.part010.txt\",\"pin\":{\"gitBlob\":\"d82593b274919c294a11b921a92f1106c462bea1\",\"bytes\":262144,\"sha256\":\"0dc167b46022f8ed58df4ea35efaae733cf1428f2e287c60af8aea8031366140\"}},{\"path\":\"models/any/model.json.part011.txt\",\"pin\":{\"gitBlob\":\"a3c9934bbe7833f246824e49af7081db0913b908\",\"bytes\":262144,\"sha256\":\"87a800ac2030cb0fc3c43d2c2e2f662142c39036ff891a5682bf9372270ae1fd\"}},{\"path\":\"models/any/model.json.part012.txt\",\"pin\":{\"gitBlob\":\"46c4b26a25b35078b76079543ae9a663e88222e7\",\"bytes\":262144,\"sha256\":\"536d37bff3f17e074e8f4986c6b8698dfbd0938786955adbc71e432757e9568a\"}},{\"path\":\"models/any/model.json.part013.txt\",\"pin\":{\"gitBlob\":\"9862d34af7a0fad6d12909421bf42edf4f58b524\",\"bytes\":262144,\"sha256\":\"2ba68ffae1f85c3345ffcee1aad07b2591c504f7628364b581141bcff0698666\"}},{\"path\":\"models/any/model.json.part014.txt\",\"pin\":{\"gitBlob\":\"b92417c072328af757a4d9402526ba9e7edeb852\",\"bytes\":262144,\"sha256\":\"726f264d7e6557fb796f5d9147e5ca971ead72a3fa536fc90db7fb73b6aeebc6\"}},{\"path\":\"models/any/model.json.part015.txt\",\"pin\":{\"gitBlob\":\"6e66eb2b3f3e4a88323fc0f13558b0af62b32f91\",\"bytes\":262144,\"sha256\":\"dbb338480fd5d46034fb395ce74d228330824cd81200922068621c17c429b210\"}},{\"path\":\"models/any/model.json.part016.txt\",\"pin\":{\"gitBlob\":\"20168d1b2ad8946d458fbd56f57a0df8cc4a43d5\",\"bytes\":262144,\"sha256\":\"da38a2aa0e44f00ac2d65182bf4edce70f67721439b72c80e786cda1285e0d39\"}},{\"path\":\"models/any/model.json.part017.txt\",\"pin\":{\"gitBlob\":\"51b0a51014155eb92af580e857bb23dc1716a227\",\"bytes\":262144,\"sha256\":\"14b8c4a2f097861f5f834bf7e82d73a8925bac6ef38b1f5f47b7ad3e7417b61a\"}},{\"path\":\"models/any/model.json.part018.txt\",\"pin\":{\"gitBlob\":\"8e4a640f7254bc6024eabfcb34d73ee874847732\",\"bytes\":262144,\"sha256\":\"a14169866a94c456d329f27491133c83a0b225150dde822f001f9ca1483066a2\"}},{\"path\":\"models/any/model.json.part019.txt\",\"pin\":{\"gitBlob\":\"24747049331d39b09dfdfb2034ad7042f96305dc\",\"bytes\":262144,\"sha256\":\"dff749e7360acb490ce4e3e2384aa2e28b823f3fc53978e92f26eea62e058a9b\"}},{\"path\":\"models/any/model.json.part020.txt\",\"pin\":{\"gitBlob\":\"d36befab3028935f05448d45a8b05bd78d24475e\",\"bytes\":262144,\"sha256\":\"af5edfc52c4196654001d8a8dabebe98b8bb2acfc86727e2cdca6727c66909b7\"}},{\"path\":\"models/any/model.json.part021.txt\",\"pin\":{\"gitBlob\":\"ac704df69e19576d0b533c14c3093cb800d05199\",\"bytes\":262144,\"sha256\":\"57f21f9793d200004b7210dda481803a484e5fa4aebbee37352066ea01fe9f04\"}},{\"path\":\"models/any/model.json.part022.txt\",\"pin\":{\"gitBlob\":\"bc4f4d936fe195616d423290751207f05e078d7d\",\"bytes\":262144,\"sha256\":\"123330247f8464beaefa3616cf0236234e49ae35bc1eca7df92d9049f45e622d\"}},{\"path\":\"models/any/model.json.part023.txt\",\"pin\":{\"gitBlob\":\"624212374b28ed6a72d8c767f4a03aa2b4f94984\",\"bytes\":262144,\"sha256\":\"0aa31b92d9d9527ea447152f6c2000be37e8a641b1cfd4b0f8440396655a17f3\"}},{\"path\":\"models/any/model.json.part024.txt\",\"pin\":{\"gitBlob\":\"3a6c065238a720ae449273756f8438cc9b673614\",\"bytes\":187521,\"sha256\":\"722fd6e022744134f9c5ce03abd9518e6082c53569f9dcd4aa654453aacfafcd\"}},{\"path\":\"models/manifest.json\",\"pin\":{\"gitBlob\":\"212e0110490687a47401c2b389b49827e166eb3c\",\"bytes\":43988,\"sha256\":\"f1a6f35179920c876c9112b8e14ab1ca6099beedeb72d9c041959411623cfca8\"}},{\"path\":\"models/sdk/model.json.part000.txt\",\"pin\":{\"gitBlob\":\"d1385ef2ff3b0ec4e9c77ee817d64318ca4b4777\",\"bytes\":262144,\"sha256\":\"40433ae09966c41671f8e9a6093a6c8a314bff84bc45a2c8585f729698b7e343\"}},{\"path\":\"models/sdk/model.json.part001.txt\",\"pin\":{\"gitBlob\":\"0db058fbcece220988fdc74a8ade21032aa7a03a\",\"bytes\":262144,\"sha256\":\"4692ad41dfcdd54044a1de7eb445424c33d7615680f9631395f032bf13e5ed78\"}},{\"path\":\"models/sdk/model.json.part002.txt\",\"pin\":{\"gitBlob\":\"8bc93c326e2bc3e7c2a35b02af52bb42cb6907e6\",\"bytes\":262144,\"sha256\":\"cc5e9af2f4008133ede3bd14e769f681bf4996ac3799748bf3be7321b2af4ecb\"}},{\"path\":\"models/sdk/model.json.part003.txt\",\"pin\":{\"gitBlob\":\"5d5f7eb6fea0583cf3071d3e94c4ec2d502fe1ae\",\"bytes\":262144,\"sha256\":\"b95afd3dbd890ab75374b4fdc67a467910fdb0b320895dbfc22d9e676c6e2cc9\"}},{\"path\":\"models/sdk/model.json.part004.txt\",\"pin\":{\"gitBlob\":\"59d91572a5100005dcc1036391fda2a613881f12\",\"bytes\":262144,\"sha256\":\"55cd901eaaadfc0647bba37db1a037095d81c90344cee81a952cd53af3a87076\"}},{\"path\":\"models/sdk/model.json.part005.txt\",\"pin\":{\"gitBlob\":\"7cefa173b50983f4b6e5fc8a6e9bb6e00e6b5bd7\",\"bytes\":262144,\"sha256\":\"51e213f2fc764f6747450f272168ac5c36d2f538fa3605f99ecff12df98e830b\"}},{\"path\":\"models/sdk/model.json.part006.txt\",\"pin\":{\"gitBlob\":\"27834b364e01abaa9f38a3ea95dcc618da507f46\",\"bytes\":262144,\"sha256\":\"68a51fd85d23240e2b634512cc0d1d1886a028b5de964019eabf644dc95807c8\"}},{\"path\":\"models/sdk/model.json.part007.txt\",\"pin\":{\"gitBlob\":\"89022e43ed5ce2c164d554472fd827f10f7bff77\",\"bytes\":262144,\"sha256\":\"4662291b58dda64957228d42c6d0d3219c910706bb9607681c08a0eb9ec6f544\"}},{\"path\":\"models/sdk/model.json.part008.txt\",\"pin\":{\"gitBlob\":\"d0271837d3a806180d8fee7f11419c11726896bb\",\"bytes\":262144,\"sha256\":\"f797179cb4980e56806e95de768ec558e268d9ca131387b7a024b3dc186d19a6\"}},{\"path\":\"models/sdk/model.json.part009.txt\",\"pin\":{\"gitBlob\":\"5f7adef40558ea78017671c185c8d188274aac2c\",\"bytes\":262144,\"sha256\":\"1d9eab44f6dd40118107f4f26533d45955adebac0893618068dca2cd1c50d30c\"}},{\"path\":\"models/sdk/model.json.part010.txt\",\"pin\":{\"gitBlob\":\"92f3f354692414ad616a47a14379ea9a702a8a37\",\"bytes\":262144,\"sha256\":\"fc46fc5a8a884538dbe54f249804a07870942f87c7247ef6b34b328a2ca22680\"}},{\"path\":\"models/sdk/model.json.part011.txt\",\"pin\":{\"gitBlob\":\"6df9154a003b29cce95b8d91701f28d3d223ca35\",\"bytes\":262144,\"sha256\":\"5f5c3337aa346ec64177b497c9e41a12cabb2bb8f497dba99b3b26b8565bf4fc\"}},{\"path\":\"models/sdk/model.json.part012.txt\",\"pin\":{\"gitBlob\":\"03d3f3976449f2e52d4cdb2ea086852ffa4b43bf\",\"bytes\":262144,\"sha256\":\"0935d311833ca7428bab7bb616545b53bf24723f2f0c797c106bb17aae9adbb8\"}},{\"path\":\"models/sdk/model.json.part013.txt\",\"pin\":{\"gitBlob\":\"86f74813aceede64db49c5d60753421cd47bca19\",\"bytes\":262144,\"sha256\":\"dc52c63ff8c143d31a9fb1dd7f39cae4b4fae8c7a357dcbbbec44495b62a24e2\"}},{\"path\":\"models/sdk/model.json.part014.txt\",\"pin\":{\"gitBlob\":\"4b05a1e8ca2346a7ea124f1ae28d8eeadb4a6ca1\",\"bytes\":262144,\"sha256\":\"e7b1e73b30c088cb0583f49b3ec70ef76b1dcde4d5908e6244d16f1fa13753c5\"}},{\"path\":\"models/sdk/model.json.part015.txt\",\"pin\":{\"gitBlob\":\"a0610dcc0e7244c29e0ae57eeecbfb9e296a2cf9\",\"bytes\":262144,\"sha256\":\"a6e37b183945c3b66357b308333b757b8eb2810ff3813b353e8f57abcc1fdf3e\"}},{\"path\":\"models/sdk/model.json.part016.txt\",\"pin\":{\"gitBlob\":\"ea51a91f8e0d6ceaef8c3ffd51be4d1d24e8e292\",\"bytes\":101091,\"sha256\":\"bdeac4fe3b56dbc817ed7926feb6d7ab92839ec7102ab3428b78f56204c8b85b\"}},{\"path\":\"native56_build_audit.py\",\"pin\":{\"gitBlob\":\"5ca53715507868540f9f4f97d9388c500e3b2f21\",\"bytes\":69815,\"sha256\":\"a47258c21eb4f5cbcb7f17357dc731dfe82287de0016eb7a689c8ff80a6c71c5\"}},{\"path\":\"native56_current_cgo.py\",\"pin\":{\"gitBlob\":\"f73de7ad29756611947ce63a0df9276279c3a302\",\"bytes\":62102,\"sha256\":\"1c81f572a0489707b90449020030221c6232d945b31466f0d2e081f6f2d01a2c\"}},{\"path\":\"native56_event_ledger.py\",\"pin\":{\"gitBlob\":\"5898454b195e54d1a73135677de641c4704c1a61\",\"bytes\":33604,\"sha256\":\"9ad5add0c8db650dcd1a592740f154b45bc5c00a086577f17f29d14f31756edb\"}},{\"path\":\"native56_f9.py\",\"pin\":{\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"bytes\":9527,\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"}},{\"path\":\"native56_generated_main.py\",\"pin\":{\"gitBlob\":\"576cc4f51f599af56c7450a877fc40454aca6272\",\"bytes\":25558,\"sha256\":\"090db43cc43c136ba9b31b1011ecebdae6cffc9253e526ada6448467fd383251\"}},{\"path\":\"native56_gnu8_observation.py\",\"pin\":{\"gitBlob\":\"5dd382c5e3fe755847babc5703f64d70ed2c068a\",\"bytes\":82285,\"sha256\":\"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816\"}},{\"path\":\"native56_loopback_only.py\",\"pin\":{\"gitBlob\":\"f85bdf2f1166488a48a21e61bf50193a51ee87fe\",\"bytes\":36759,\"sha256\":\"771781166fa9a4be787043f5452f0fdb76db373211e6eb521c76fefb28bf590a\"}},{\"path\":\"native56_loopback_qualifier.py\",\"pin\":{\"gitBlob\":\"ad37c552bd711fbfc875c3ba21a2aabbfe6c5f04\",\"bytes\":37568,\"sha256\":\"d12dd6be1f0f62d975d42f91747599c7a91054ea311070d368b35285761052d6\"}},{\"path\":\"native56_models.py\",\"pin\":{\"gitBlob\":\"bbfd6168f044d865e7150718ee08b86d91f118f2\",\"bytes\":58639,\"sha256\":\"272a5a237ca99a22d3812f46b5dfdb51c7a00f02b5098d94934b776e1d458ca3\"}},{\"path\":\"native56_mount_view.py\",\"pin\":{\"gitBlob\":\"3fc57379e74400127a243f55227a1e3d042be5c5\",\"bytes\":55860,\"sha256\":\"2ccc54d6b26d95dbeb8fe265b4544f151fc845ae3929f3e731fe90ad1a646cdc\"}},{\"path\":\"native56_osuser_adapter.py\",\"pin\":{\"gitBlob\":\"cdd1e50ab95cf149c22fba26b8d8e9be105aae68\",\"bytes\":26531,\"sha256\":\"ff76f97d68f531237fa985af6cb53f27444a3349ffefe3a68e08dbd1ce0b2adf\"}},{\"path\":\"native56_osuser_collector.py\",\"pin\":{\"gitBlob\":\"6e56d8a4824b84cb8947411c0e11b9009b629ee2\",\"bytes\":10378,\"sha256\":\"6d36bc2e8b917adcfbc3dde8e6f33767b2eec3670fd14206e3d66969000a8cfe\"}},{\"path\":\"native56_osuser_feeder.py\",\"pin\":{\"gitBlob\":\"71326fa243acd53e4dd8da0581ccc97291874156\",\"bytes\":120867,\"sha256\":\"d900323c1a914c3a26c661f225e66b8f1b3febfbbeb96698a0243209f62dfa00\"}},{\"path\":\"native56_osuser_inputs.py\",\"pin\":{\"gitBlob\":\"d0e742898fc575de135ae0edd3b05938f90b3ee7\",\"bytes\":40147,\"sha256\":\"5f8c3b0cf000e8598977dd3b4350540d83162f3d2b89e038585ed4186fa1769e\"}},{\"path\":\"native56_osuser_original_qualifier.py\",\"pin\":{\"gitBlob\":\"a387c98b75c732a0f119aaf37544a4664f0b0964\",\"bytes\":50550,\"sha256\":\"973fb0deec6b09cf8826a2fc7cff9d22c4d5f0655da20fcdeac519457eff01e9\"}},{\"path\":\"native56_owned_files.py\",\"pin\":{\"gitBlob\":\"730cd446001354d6d202081e190e79c2aef2961d\",\"bytes\":28409,\"sha256\":\"802e9ade666ff8e4659dae83d023ab09f7b28b72c81833ae227b519bb7fb0789\"}},{\"path\":\"native56_owner.py\",\"pin\":{\"gitBlob\":\"13f37cf2e2ac07836f83b76b5a063e5c6a342b7d\",\"bytes\":110213,\"sha256\":\"3695f97694a697a62f33db1cd5a47778e06f29310e7304eb7c41aa0a9b89df96\"}},{\"path\":\"native56_public_inputs.py\",\"pin\":{\"gitBlob\":\"68958fc92225f3a15a65c68042abbff8ae6c601e\",\"bytes\":60503,\"sha256\":\"ceeadaccff68bcde7d6ceeab1808a21046ffb9f0c45948de2e2f211e19e54567\"}},{\"path\":\"native56_release.py\",\"pin\":{\"gitBlob\":\"0bf7b2b14ee4a2816a08d79848511602793a328f\",\"bytes\":29068,\"sha256\":\"c57d37febde29593f0bf0c6e2d262c8309fa71cfcb7c286b3c971e9c32ad5855\"}},{\"path\":\"native56_resources.py\",\"pin\":{\"gitBlob\":\"448c8e9c85a91b7527c7cfa01dd07ac5831524d1\",\"bytes\":64566,\"sha256\":\"c5f4356d2427b662464f88d1cf97404dae451d09ec6ee040b25b07f314146edb\"}},{\"path\":\"native56_sequence.py\",\"pin\":{\"gitBlob\":\"583a7f6e7b7ba036e3c7d6292e2921f950d536c5\",\"bytes\":33490,\"sha256\":\"e6fdddc11174238d0e54424699301615a2ec14df85000a806c78f50d65ca1065\"}},{\"path\":\"native56_source.py\",\"pin\":{\"gitBlob\":\"7a0a3c5ca706cf485c16715a4169426786ece5fc\",\"bytes\":31262,\"sha256\":\"360e9c014b237495f363851008a1b2ab14cd08ca6302280e2642b735d57f14a8\"}},{\"path\":\"original-source-map.json\",\"pin\":{\"gitBlob\":\"1bb7c086f3d28a8e7c2aedee26656a2ba40b71b3\",\"bytes\":369957,\"sha256\":\"3552d6f65350c1eba2e9763c7f9a9daa64ada0335f64020ad585fff4a0e286e4\"}},{\"path\":\"osuser-packet.json\",\"pin\":{\"gitBlob\":\"ef82f7002839ca84a3e958e465fb3037b477e702\",\"bytes\":37630,\"sha256\":\"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5\"}},{\"path\":\"public-inputs.json\",\"pin\":{\"gitBlob\":\"b55215fc297241f59584bda79b8faa07367fcaa8\",\"bytes\":2232148,\"sha256\":\"88ebd14d75d25e17884f9a3c7ead3f05f2fcb73cf572b0e04e367f23591731b5\"}},{\"path\":\"retained-public-inputs.json\",\"pin\":{\"gitBlob\":\"c73e6df109016feb36308aba87b7f3a06f7ccb5a\",\"bytes\":1531070,\"sha256\":\"cddcffcdb4186a791a54a2f69a2c64affc6a888aa67a59c90591e071d787f004\"}},{\"path\":\"sdk-source-map.json\",\"pin\":{\"gitBlob\":\"c8ef22cd5cb1774a1ae4e7ffdcd933381afb3e95\",\"bytes\":166640,\"sha256\":\"9f3915e3d8d8c48dba82d518883126b5ecbdca6200ab0622ae10f8fcfa40442f\"}},{\"path\":\"shared-gnu-packet.json\",\"pin\":{\"gitBlob\":\"3ae427536cdb2de7d72bde27047cfb2973c958e3\",\"bytes\":152926,\"sha256\":\"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1\"}},{\"path\":\"source-map.json\",\"pin\":{\"gitBlob\":\"6a105138f1d6167b06f8bc6fc726205a059dbd98\",\"bytes\":398558,\"sha256\":\"42a84362fc5cbc9dac3ce4862c0df8d2774215a5835657d854e187ba927e0d16\"}}]")
OWNER_CONTROL_PINS = json.loads("{\"resources\":{\"gitBlob\":\"448c8e9c85a91b7527c7cfa01dd07ac5831524d1\",\"bytes\":64566,\"sha256\":\"c5f4356d2427b662464f88d1cf97404dae451d09ec6ee040b25b07f314146edb\"},\"source\":{\"gitBlob\":\"7a0a3c5ca706cf485c16715a4169426786ece5fc\",\"bytes\":31262,\"sha256\":\"360e9c014b237495f363851008a1b2ab14cd08ca6302280e2642b735d57f14a8\"},\"public\":{\"gitBlob\":\"68958fc92225f3a15a65c68042abbff8ae6c601e\",\"bytes\":60503,\"sha256\":\"ceeadaccff68bcde7d6ceeab1808a21046ffb9f0c45948de2e2f211e19e54567\"},\"models\":{\"gitBlob\":\"bbfd6168f044d865e7150718ee08b86d91f118f2\",\"bytes\":58639,\"sha256\":\"272a5a237ca99a22d3812f46b5dfdb51c7a00f02b5098d94934b776e1d458ca3\"},\"owned\":{\"gitBlob\":\"730cd446001354d6d202081e190e79c2aef2961d\",\"bytes\":28409,\"sha256\":\"802e9ade666ff8e4659dae83d023ab09f7b28b72c81833ae227b519bb7fb0789\"},\"cgo\":{\"gitBlob\":\"f73de7ad29756611947ce63a0df9276279c3a302\",\"bytes\":62102,\"sha256\":\"1c81f572a0489707b90449020030221c6232d945b31466f0d2e081f6f2d01a2c\"},\"auditor\":{\"gitBlob\":\"5ca53715507868540f9f4f97d9388c500e3b2f21\",\"bytes\":69815,\"sha256\":\"a47258c21eb4f5cbcb7f17357dc731dfe82287de0016eb7a689c8ff80a6c71c5\"},\"mainHelper\":{\"gitBlob\":\"576cc4f51f599af56c7450a877fc40454aca6272\",\"bytes\":25558,\"sha256\":\"090db43cc43c136ba9b31b1011ecebdae6cffc9253e526ada6448467fd383251\"},\"GNU\":{\"gitBlob\":\"5dd382c5e3fe755847babc5703f64d70ed2c068a\",\"bytes\":82285,\"sha256\":\"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816\"},\"osuserInputs\":{\"gitBlob\":\"d0e742898fc575de135ae0edd3b05938f90b3ee7\",\"bytes\":40147,\"sha256\":\"5f8c3b0cf000e8598977dd3b4350540d83162f3d2b89e038585ed4186fa1769e\"},\"osuserAdapter\":{\"gitBlob\":\"cdd1e50ab95cf149c22fba26b8d8e9be105aae68\",\"bytes\":26531,\"sha256\":\"ff76f97d68f531237fa985af6cb53f27444a3349ffefe3a68e08dbd1ce0b2adf\"},\"osuserCollector\":{\"gitBlob\":\"6e56d8a4824b84cb8947411c0e11b9009b629ee2\",\"bytes\":10378,\"sha256\":\"6d36bc2e8b917adcfbc3dde8e6f33767b2eec3670fd14206e3d66969000a8cfe\"},\"f9\":{\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"bytes\":9527,\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"},\"loopback\":{\"gitBlob\":\"f85bdf2f1166488a48a21e61bf50193a51ee87fe\",\"bytes\":36759,\"sha256\":\"771781166fa9a4be787043f5452f0fdb76db373211e6eb521c76fefb28bf590a\"},\"release\":{\"gitBlob\":\"0bf7b2b14ee4a2816a08d79848511602793a328f\",\"bytes\":29068,\"sha256\":\"c57d37febde29593f0bf0c6e2d262c8309fa71cfcb7c286b3c971e9c32ad5855\"},\"mounts\":{\"gitBlob\":\"3fc57379e74400127a243f55227a1e3d042be5c5\",\"bytes\":55860,\"sha256\":\"2ccc54d6b26d95dbeb8fe265b4544f151fc845ae3929f3e731fe90ad1a646cdc\"},\"sequence\":{\"gitBlob\":\"583a7f6e7b7ba036e3c7d6292e2921f950d536c5\",\"bytes\":33490,\"sha256\":\"e6fdddc11174238d0e54424699301615a2ec14df85000a806c78f50d65ca1065\"},\"ledger\":{\"gitBlob\":\"5898454b195e54d1a73135677de641c4704c1a61\",\"bytes\":33604,\"sha256\":\"9ad5add0c8db650dcd1a592740f154b45bc5c00a086577f17f29d14f31756edb\"},\"osuserQualifier\":{\"gitBlob\":\"a387c98b75c732a0f119aaf37544a4664f0b0964\",\"bytes\":50550,\"sha256\":\"973fb0deec6b09cf8826a2fc7cff9d22c4d5f0655da20fcdeac519457eff01e9\"},\"osuserFeeder\":{\"gitBlob\":\"71326fa243acd53e4dd8da0581ccc97291874156\",\"bytes\":120867,\"sha256\":\"d900323c1a914c3a26c661f225e66b8f1b3febfbbeb96698a0243209f62dfa00\"},\"loopbackQualifier\":{\"gitBlob\":\"ad37c552bd711fbfc875c3ba21a2aabbfe6c5f04\",\"bytes\":37568,\"sha256\":\"d12dd6be1f0f62d975d42f91747599c7a91054ea311070d368b35285761052d6\"}}")
OWNER_DATA_PINS = json.loads("{\"combined\":{\"gitBlob\":\"6a105138f1d6167b06f8bc6fc726205a059dbd98\",\"bytes\":398558,\"sha256\":\"42a84362fc5cbc9dac3ce4862c0df8d2774215a5835657d854e187ba927e0d16\"},\"SDK\":{\"gitBlob\":\"c8ef22cd5cb1774a1ae4e7ffdcd933381afb3e95\",\"bytes\":166640,\"sha256\":\"9f3915e3d8d8c48dba82d518883126b5ecbdca6200ab0622ae10f8fcfa40442f\"},\"publicManifest\":{\"gitBlob\":\"b55215fc297241f59584bda79b8faa07367fcaa8\",\"bytes\":2232148,\"sha256\":\"88ebd14d75d25e17884f9a3c7ead3f05f2fcb73cf572b0e04e367f23591731b5\"},\"retainedPublic\":{\"gitBlob\":\"c73e6df109016feb36308aba87b7f3a06f7ccb5a\",\"bytes\":1531070,\"sha256\":\"cddcffcdb4186a791a54a2f69a2c64affc6a888aa67a59c90591e071d787f004\"},\"sharedGNU\":{\"gitBlob\":\"3ae427536cdb2de7d72bde27047cfb2973c958e3\",\"bytes\":152926,\"sha256\":\"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1\"},\"osuser\":{\"gitBlob\":\"ef82f7002839ca84a3e958e465fb3037b477e702\",\"bytes\":37630,\"sha256\":\"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5\"},\"original\":{\"gitBlob\":\"1bb7c086f3d28a8e7c2aedee26656a2ba40b71b3\",\"bytes\":369957,\"sha256\":\"3552d6f65350c1eba2e9763c7f9a9daa64ada0335f64020ad585fff4a0e286e4\"},\"metadataQualification\":{\"gitBlob\":\"6ea1e2cf905b74d073972fe012d430d451fa95c1\",\"bytes\":148221,\"sha256\":\"a38f7afe701dd477f71da9f1a4f2a4f469bbac6e9a025c2ab4a838c57355de76\"},\"metadataController\":{\"gitBlob\":\"414321c9d11dbbdc47edf64b8d0edfdb32eeae88\",\"bytes\":56178,\"sha256\":\"2841aad13d6aa736a38c5e7d3b98a0284de020ca39de1fd2535acdbd588dc015\"},\"metadataPacket\":{\"gitBlob\":\"bfe9b60edd9a0e97d907f3ec721b248318488b07\",\"bytes\":2090781,\"sha256\":\"06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a\"}}")
MODEL_COUNTS = json.loads("{\"SDK\":592,\"ANY\":936}")
OUTPUT = Path('/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1')
PREPARATION = Path('/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-preparation1')
SOURCES = {'ANY': OUTPUT/'source', 'SDK': OUTPUT/'source'/'.runtime-artifacts'/'sdk-source'}
CACHE = '/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127'
BOUNDARY = PREPARATION/'native56_loopback_only.py'
COMMAND_ORDER = ('sdk-object34', 'sdk-crdt13', 'any-editor6', 'any-migrationnative3')
COMMANDS = json.loads("{\"sdk-object34\":{\"id\":\"sdk-object34\",\"moduleContext\":\"SDK\",\"package\":\"github.com/anyproto/any-sync-sdk/internal/object\",\"parents\":[\"TestStructuralEditorEpochSignedReservationAndCurrentProjection\",\"TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope\",\"TestStructuralEditorEpochColdReaderUsesHistoricalAuthority\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch\",\"TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse\",\"TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree\",\"TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec\",\"TestStructuralEditorNativePermanentDeleteStillWins\",\"TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused\",\"TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused\",\"TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects\"],\"children\":[\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-before-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-after-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/old-operation-id\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/root-is-not-seed\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/epoch-control\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/versioned-group\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/author\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/seed-checkpoint\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/foreign-data-type\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/competing-epoch\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/legacy-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/foreign-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-grammar\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-epoch\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/missing-receipt\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/epoch-is-not-group\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/wrong-kind\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/redo-of-structural\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/cancelled\"],\"runRegexp\":\"^(TestStructuralEditorEpochSignedReservationAndCurrentProjection|TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope|TestStructuralEditorEpochColdReaderUsesHistoricalAuthority|TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar|TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes|TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch|TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse|TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup|TestStructuralEditorNativeHeaderBodyAndEpochMustAgree|TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec|TestStructuralEditorNativePermanentDeleteStillWins|TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused|TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused|TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter|TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects)$\",\"cohorts\":[{\"name\":\"native27\",\"parents\":[\"TestStructuralEditorEpochSignedReservationAndCurrentProjection\",\"TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope\",\"TestStructuralEditorEpochColdReaderUsesHistoricalAuthority\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch\",\"TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse\",\"TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree\",\"TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec\",\"TestStructuralEditorNativePermanentDeleteStillWins\",\"TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused\",\"TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused\"],\"children\":[\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-before-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/changed-after-prepare\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/old-operation-id\",\"TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar/root-is-not-seed\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/epoch-control\",\"TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes/versioned-group\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/author\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/seed-checkpoint\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/foreign-data-type\",\"TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch/competing-epoch\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/legacy-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/foreign-header\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-grammar\",\"TestStructuralEditorNativeHeaderBodyAndEpochMustAgree/wrong-epoch\"],\"eventCount\":27,\"selectionAuthority\":\"fff02472bba4d7c7bdd0abe7218edd77fa15c8e9\"},{\"name\":\"inverse7\",\"parents\":[\"TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects\"],\"children\":[\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/missing-receipt\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/epoch-is-not-group\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/wrong-kind\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/redo-of-structural\",\"TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects/cancelled\"],\"eventCount\":7,\"selectionAuthority\":\"5864f79a1124e092fc4785468db725c651839616\"}]},\"sdk-crdt13\":{\"id\":\"sdk-crdt13\",\"moduleContext\":\"SDK\",\"package\":\"github.com/anyproto/any-sync-sdk/internal/crdt\",\"parents\":[\"TestEditorReplayProjectionCannotAdoptReadAheadCachePosition\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger\",\"TestEditorReplayProjectionExactFloat64MetadataBoundary\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain\"],\"children\":[\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/metadata-after-write\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/position-moved-after-cells\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/stale-position\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/unknown-trigger\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/bad-parent\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/ambient-write\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/add-seq\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/apply-seq\"],\"runRegexp\":\"^(TestEditorReplayProjectionCannotAdoptReadAheadCachePosition|TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata|TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger|TestEditorReplayProjectionExactFloat64MetadataBoundary|TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain)$\",\"cohorts\":[{\"name\":\"numeric13\",\"parents\":[\"TestEditorReplayProjectionCannotAdoptReadAheadCachePosition\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger\",\"TestEditorReplayProjectionExactFloat64MetadataBoundary\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain\"],\"children\":[\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/metadata-after-write\",\"TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata/position-moved-after-cells\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/stale-position\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/unknown-trigger\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/bad-parent\",\"TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger/ambient-write\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/add-seq\",\"TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain/apply-seq\"],\"eventCount\":13,\"selectionAuthority\":\"ff741ec87af0affa972cb2d4a74847de1148a452\"}]},\"any-editor6\":{\"id\":\"any-editor6\",\"moduleContext\":\"ANY\",\"package\":\"github.com/anyproto/any/internal/editor\",\"parents\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor\"],\"children\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor/native-valid\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/empty-position\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/unknown-root\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/reserved-metadata\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/ordinary-tombstone\"],\"runRegexp\":\"^(TestStructuralLegacyReplayUsesActualStatelessEditor)$\",\"cohorts\":[{\"name\":\"ANY-clone6\",\"parents\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor\"],\"children\":[\"TestStructuralLegacyReplayUsesActualStatelessEditor/native-valid\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/empty-position\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/unknown-root\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/reserved-metadata\",\"TestStructuralLegacyReplayUsesActualStatelessEditor/ordinary-tombstone\"],\"eventCount\":6,\"selectionAuthority\":\"a6610c91aea1a4b69f52f4b3dc1bfc9a3d19ce13\"}]},\"any-migrationnative3\":{\"id\":\"any-migrationnative3\",\"moduleContext\":\"ANY\",\"package\":\"github.com/anyproto/any/internal/pinkha/migrationnative\",\"parents\":[\"TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore\",\"TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField\",\"TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget\"],\"children\":[],\"runRegexp\":\"^(TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore|TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField|TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget)$\",\"cohorts\":[{\"name\":\"ANY-inverse3\",\"parents\":[\"TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore\",\"TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField\",\"TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget\"],\"children\":[],\"eventCount\":3,\"selectionAuthority\":\"5864f79a1124e092fc4785468db725c651839616\"}]}}")
CONTROL_PINS = json.loads("{\"f9\":{\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"bytes\":9527,\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"},\"ledger\":{\"gitBlob\":\"5898454b195e54d1a73135677de641c4704c1a61\",\"bytes\":33604,\"sha256\":\"9ad5add0c8db650dcd1a592740f154b45bc5c00a086577f17f29d14f31756edb\"},\"loopback\":{\"gitBlob\":\"f85bdf2f1166488a48a21e61bf50193a51ee87fe\",\"bytes\":36759,\"sha256\":\"771781166fa9a4be787043f5452f0fdb76db373211e6eb521c76fefb28bf590a\"},\"release\":{\"gitBlob\":\"0bf7b2b14ee4a2816a08d79848511602793a328f\",\"bytes\":29068,\"sha256\":\"c57d37febde29593f0bf0c6e2d262c8309fa71cfcb7c286b3c971e9c32ad5855\"},\"metadataController\":{\"gitBlob\":\"414321c9d11dbbdc47edf64b8d0edfdb32eeae88\",\"bytes\":56178,\"sha256\":\"2841aad13d6aa736a38c5e7d3b98a0284de020ca39de1fd2535acdbd588dc015\"},\"metadataPacket\":{\"gitBlob\":\"bfe9b60edd9a0e97d907f3ec721b248318488b07\",\"bytes\":2090781,\"sha256\":\"06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a\"},\"modelBinding\":{\"gitBlob\":\"bbfd6168f044d865e7150718ee08b86d91f118f2\",\"bytes\":58639,\"sha256\":\"272a5a237ca99a22d3812f46b5dfdb51c7a00f02b5098d94934b776e1d458ca3\"}}")
SOURCE_MAPS = json.loads("{\"combined\":{\"gitBlob\":\"6a105138f1d6167b06f8bc6fc726205a059dbd98\",\"bytes\":398558,\"sha256\":\"42a84362fc5cbc9dac3ce4862c0df8d2774215a5835657d854e187ba927e0d16\"},\"SDK\":{\"gitBlob\":\"c8ef22cd5cb1774a1ae4e7ffdcd933381afb3e95\",\"bytes\":166640,\"sha256\":\"9f3915e3d8d8c48dba82d518883126b5ecbdca6200ab0622ae10f8fcfa40442f\"},\"original\":{\"gitBlob\":\"1bb7c086f3d28a8e7c2aedee26656a2ba40b71b3\",\"bytes\":369957,\"sha256\":\"3552d6f65350c1eba2e9763c7f9a9daa64ada0335f64020ad585fff4a0e286e4\"}}")
RESOURCE_POLICY = json.loads("{\"rootFloorBytes\":2147483648,\"developmentFloorBytes\":536870912,\"rootAdmissionReserveBytes\":33554432,\"developmentAdmissionReserveBytes\":1207959552,\"ownedOutputCapBytes\":671088640,\"observedSharedCacheGrowthCapBytes\":536870912,\"mainSeconds\":900,\"finalSeconds\":90,\"outerSeconds\":1050,\"goMemoryLimit\":\"1GiB\",\"goWorkers\":2,\"memoryAdmissionBytes\":3221225472,\"allocationCensusMinimumIntervalSeconds\":1,\"originalLogsCapBytes\":16777216,\"estimateOnlyNotMeasuredNewPeak\":true,\"estimateBasis\":\"Numeric limits are unchanged from current N24 attempt2. The combined64 plus accepted queue source/product peak on the separately released exact E cache is unmeasured. The original limits stop the run; no cache-hit or capacity sufficiency is assumed.\"}")
MODEL_PINS = json.loads("{\"SDK\":{\"gitBlob\":\"9d39182c66687a629baf228cfde286bf0add8127\",\"bytes\":4295395,\"sha256\":\"f58ec8f60581811a13b3be3d85e6040bfad5bdfb8628dfa1f6373d9810085d9a\"},\"ANY\":{\"gitBlob\":\"48e106c99ed2c9d13a6ee8e4d04142e2277aa026\",\"bytes\":6478977,\"sha256\":\"07f6137630a4e2f0187a7226c3dcecd5573ad63904fb5055398d1bd6d494117e\"}}")
MODEL_METADATA_QUALIFICATION = json.loads("{\"gitBlob\":\"6ea1e2cf905b74d073972fe012d430d451fa95c1\",\"bytes\":148221,\"sha256\":\"a38f7afe701dd477f71da9f1a4f2a4f469bbac6e9a025c2ab4a838c57355de76\"}")
COMMAND_MODEL_IDENTITIES = json.loads("{\"sdk-object34\":{\"packages\":590,\"sha256\":\"acda2f3045c5ec22ce808b96b9c320a02d07f513cd90a277e58d1f0676512d8d\"},\"sdk-crdt13\":{\"packages\":275,\"sha256\":\"dc3d13264f2440782230b5aed31acf6ae3e7d06e1086d51d145b0f6c8af84db6\"},\"any-editor6\":{\"packages\":444,\"sha256\":\"360effb2d4747747788de3275a4da0ef4e22170b52c7e29e171a914bb69cc6af\"},\"any-migrationnative3\":{\"packages\":934,\"sha256\":\"72bce329130e6efd01a4b53647d1843183b0009731797b96001b8d4e740474d9\"}}")
EXPECTED_ENVIRONMENT = json.loads("{\"PATH\":\"/mnt/development/toolchains/go1.27.4/go/bin:/usr/bin:/bin\",\"HOME\":\"/root\",\"GOPATH\":\"/root/go\",\"LANG\":\"C.UTF-8\",\"LC_ALL\":\"C.UTF-8\",\"TZ\":\"UTC\",\"GOROOT\":\"/mnt/development/toolchains/go1.27.4/go\",\"GOOS\":\"linux\",\"GOARCH\":\"arm64\",\"GOENV\":\"off\",\"GOTOOLCHAIN\":\"local\",\"GOPROXY\":\"off\",\"GOSUMDB\":\"off\",\"GOWORK\":\"off\",\"GOFLAGS\":\"-mod=readonly\",\"GOCACHE\":\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\",\"GOMODCACHE\":\"/root/go/pkg/mod\",\"TMPDIR\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/fixtures\",\"GOTMPDIR\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/temporary\",\"CGO_ENABLED\":\"1\",\"GOMAXPROCS\":\"2\",\"GOMEMLIMIT\":\"1GiB\",\"CC\":\"/usr/bin/aarch64-linux-gnu-gcc-13\",\"CXX\":\"/usr/bin/aarch64-linux-gnu-g++-13\",\"PINKHA_FRESH_FILES_FIXTURE_ROOT\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/fixtures\"}")
CONTINUITY="\nSentinelX continuity: this conversation has accumulated resumable work. Consider calling sentinel_context_save(data=<compact operational state>) to create a portable SXC."

PUBLIC_CONTRACT_PIN = json.loads("{\"gitBlob\":\"30945ee7279022cc099fb190fda5630b50f6a530\",\"bytes\":14821,\"sha256\":\"e6c378ffa3c4616d5f52489798e51cc22c3bd0112d030ef740ed54a988c13c6c\"}")
PUBLIC_MANIFEST_PIN = json.loads("{\"gitBlob\":\"b55215fc297241f59584bda79b8faa07367fcaa8\",\"bytes\":2232148,\"sha256\":\"88ebd14d75d25e17884f9a3c7ead3f05f2fcb73cf572b0e04e367f23591731b5\"}")
PUBLIC_CAPSULE_PIN = json.loads("{\"gitBlob\":\"c73e6df109016feb36308aba87b7f3a06f7ccb5a\",\"bytes\":1531070,\"sha256\":\"cddcffcdb4186a791a54a2f69a2c64affc6a888aa67a59c90591e071d787f004\"}")
PUBLIC_ORIGINAL_PINS = json.loads("{\"tool\":{\"gitBlob\":\"142d3e8f99968dbc3386b228fb97f2de5c3ce09e\",\"bytes\":2456,\"sha256\":\"72e07a80fb9216f5e9dda0ee3a4674fe529691cc176e08a06c5ef364a8e53acb\"},\"stdout\":{\"gitBlob\":\"84f7000d4cf98390fa8240b7be4c81f43ae97a28\",\"bytes\":1793,\"sha256\":\"cc9ea51fa703203054b19fdced8ba3fbaabc85a00a87d0293691c67c6df01cab\"},\"primary\":{\"gitBlob\":\"ef39327a781edde80eaef52a87cad83d35c053fc\",\"bytes\":1434344,\"sha256\":\"161a2e8a0647633d214dc8f8800b0c23aea1a74aabece62fa0ec53edec011bc1\"},\"terminal\":{\"gitBlob\":\"12492c0cb6e8753cdb9097bd2e5b1ab7d6d37d84\",\"bytes\":1957,\"sha256\":\"0a960587adf1327342de6b732fec41c7363204031cd70030228e6de61ea0ee7a\"},\"qualification\":{\"gitBlob\":\"826107dfad88876b4787105c70adc599b08f1075\",\"bytes\":10365,\"sha256\":\"82109d494fab78830fc0d2fdcf39680b13ea7c8e840d58cf7262b76651b38adf\"}}")


def need(value, message):
    if not value:
        raise RuntimeError(message)

def _pin(value):
    need(type(value) is dict and set(value) == {'gitBlob', 'bytes', 'sha256'},
         'closed independently qualified whole-body pin')
    need(type(value['bytes']) is int and 0 < value['bytes'] <= 64 * 1024 * 1024,
         'bounded whole-body pin length')
    for key, count in (('gitBlob', 40), ('sha256', 64)):
        text = value[key]
        need(type(text) is str and len(text) == count and
             all(character in '0123456789abcdef' for character in text),
             'exact lowercase whole-body digest')
    return value

def _path_pin(value, basename):
    need(type(value) is dict and set(value) == {'path', 'pin'},
         'closed actual executable path and whole-body pin')
    path = value['path']
    need(type(path) is str and 0 < len(path) <= 4096 and path.startswith('/') and
         str(Path(path)) == path and '..' not in Path(path).parts and
         '\\' not in path and '\0' not in path and Path(path).name == basename,
         'one actual canonical pinned executable')
    _pin(value['pin'])
    return value

def _bound_inputs(binding):
    need(type(binding) is dict,
         'native56 actual metadata/model/GNU/input/release/owner binding is absent')
    need(set(binding) == {
        'schema', 'metadataQualification', 'inputQualification',
        'gnuQualification', 'nativeSwiftReleaseQualification',
        'rootOwnershipRelease', 'ownerSource', 'moduleModels',
        'controlPins', 'sourceMaps', 'driver', 'python', 'resourcePolicy'},
        'closed actual native56 binding fields')
    need(binding['schema'] == 'pinkha-native56-actual-runtime-binding-v1',
         'exact native56 binding schema')
    for key in ('metadataQualification', 'inputQualification', 'gnuQualification',
                'nativeSwiftReleaseQualification', 'rootOwnershipRelease', 'ownerSource'):
        _pin(binding[key])
    need(binding['metadataQualification'] == MODEL_METADATA_QUALIFICATION,
         'the exact successful native56 metadata qualification, without runtime promotion')
    need(binding['controlPins'] == CONTROL_PINS and
         binding['sourceMaps'] == SOURCE_MAPS and
         binding['resourcePolicy'] == RESOURCE_POLICY,
         'unchanged exact controls/maps/original broad-policy envelope')
    _path_pin(binding['driver'], 'go')
    _path_pin(binding['python'], 'python3')
    need(type(binding['moduleModels']) is dict and
         set(binding['moduleModels']) == {'SDK', 'ANY'},
         'two independently admitted original main-module contexts')
    for context in ('SDK', 'ANY'):
        row = binding['moduleModels'][context]
        need(type(row) is dict and set(row) == {'pin', 'exactImportPaths'},
             'closed actual module-specific model')
        _pin(row['pin'])
        need(row['pin'] == MODEL_PINS[context],
             'exact immutable current SDK/ANY compiler-model bytes')
        identities = row['exactImportPaths']
        need(type(identities) is list and 0 < len(identities) <= 1024 and
             all(type(value) is str and 0 < len(value) <= 4096 and '\0' not in value
                 for value in identities) and
             identities == sorted(set(identities)),
             'bounded exact ordinary and synthetic current import identities')
        for command in COMMANDS.values():
            if command['moduleContext'] != context:
                continue
            target = command['package']
            need(target in identities and target+' ['+target+'.test]' in identities and
                 target+'.test' in identities,
                 'selected target and real internal-test/generated-main variants')
    return binding

def _logical_argv(binding, spec):
    return [binding['driver']['path'], 'test', '-json', '-x', '-work',
            '-count=1', '-p', '2', '-parallel=1', '-timeout=420s',
            '-run', spec['runRegexp'], spec['package']]

def _owned_argv(binding, command_id, logical):
    receipt = OUTPUT/('loopback-'+command_id+'.json')
    return [binding['python']['path'], '-I', '-B', str(BOUNDARY),
            '--driver-bytes', str(binding['driver']['pin']['bytes']),
            '--driver-sha256', binding['driver']['pin']['sha256'],
            '--command', command_id, '--receipt', str(receipt),
            '--exec', *logical]

def _environment(owner_environment):
    need(type(owner_environment) is dict and len(owner_environment) <= 256 and
         all(type(key) is str and type(value) is str for key, value in owner_environment.items()) and
         sum(len(key)+len(value) for key, value in owner_environment.items()) <= 65536,
         'bounded owner-qualified environment')
    required = {
        'GOTOOLCHAIN': 'local', 'GOPROXY': 'off', 'GOSUMDB': 'off', 'GOWORK': 'off',
        'GOFLAGS': '-mod=readonly', 'GOCACHE': CACHE, 'GOMODCACHE': '/root/go/pkg/mod',
        'TMPDIR': str(OUTPUT/'fixtures'), 'GOTMPDIR': str(OUTPUT/'temporary'),
        'CGO_ENABLED': '1', 'GOMAXPROCS': '2', 'GOMEMLIMIT': '1GiB',
        'CC': '/usr/bin/aarch64-linux-gnu-gcc-13', 'GOENV': 'off',
        'GOROOT': '/mnt/development/toolchains/go1.27.4/go',
        'GOOS': 'linux', 'GOARCH': 'arm64',
        'PINKHA_FRESH_FILES_FIXTURE_ROOT': str(OUTPUT/'fixtures'),
    }
    need(all(owner_environment.get(key) == value for key, value in required.items()) and
         not any(key.startswith(('LD_', 'DYLD_', 'PYTHONPATH', 'PYTHONHOME')) or
                 key.lower().endswith('_proxy') or
                 (key.startswith('CGO_') and key != 'CGO_ENABLED') for key in owner_environment),
         'original no-download environment and admitted GNU settings without injection')
    return dict(owner_environment)

def _normal(row):
    return (type(row) is dict and row.get('exitCode') == 0 and
            row.get('stopReason') is None and row.get('processGroupAbsent') is True and
            row.get('forcedCleanup') is False and row.get('signals') == [] and
            row.get('cleanupErrors') == [] and not row.get('retentionError') and
            not row.get('originalError'))

require = need

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,
                      allow_nan=False).encode('ascii')

def unique(pairs):
    result={}
    for key,value in pairs:
        require(key not in result,'duplicate JSON member')
        result[key]=value
    return result

def original_envelope(raw):
    # The original provider body is preserved literally, including this one
    # documented continuity suffix when present. No arbitrary tail is ignored.
    text=raw.decode('utf-8')
    decoder=json.JSONDecoder(object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(RuntimeError('nonfinite JSON')))
    value,end=decoder.raw_decode(text)
    require(text[end:] in ('','\n',CONTINUITY,CONTINUITY+'\n'),
            'closed original provider framing')
    return value

def git_hash(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def _checkpoint(state):
    need(state["checkpoint"]() is None, "caller checkpoint returns None")


def _keys(value, names, label):
    need(type(value) is dict and set(value) == set(names), label)
    return value


def _integer(value, minimum, maximum, label):
    need(type(value) is int and minimum <= value <= maximum, label)
    return value


def _number(value, minimum, maximum, label, upper_open=False):
    need(type(value) in (int, float) and math.isfinite(value) and
         minimum <= value and (value < maximum if upper_open else value <= maximum), label)
    return value


def _tree(value, state):
    stack = [(value, 0)]
    while stack:
        if state["nodes"] % 256 == 0:
            _checkpoint(state)
        item, depth = stack.pop()
        state["nodes"] += 1
        need(state["nodes"] <= JSON_NODE_CAP and depth <= JSON_DEPTH_CAP,
             "bounded complete received JSON tree")
        kind = type(item)
        if kind is dict:
            need(all(type(key) is str for key in item), "JSON object string keys")
            children = list(item.values())
        elif kind is list:
            children = item
        else:
            need(item is None or kind in (str, bool, int, float), "plain JSON values only")
            need(kind is not float or math.isfinite(item), "finite JSON number")
            children = ()
        need(state["nodes"] + len(stack) + len(children) <= JSON_NODE_CAP,
             "prospective complete JSON node allowance")
        stack.extend((child, depth + 1) for child in children)
    _checkpoint(state)


def _raw_pin(raw):
    need(type(raw) is bytes, "whole immutable received bytes")
    return {"gitBlob": git_hash(raw), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def _pin_bound(value, maximum):
    _pin(value)
    need(value["bytes"] <= maximum, "the specific whole-body bound")
    return value


def _same_pin(raw, value, maximum):
    _pin_bound(value, maximum)
    need(len(raw) <= maximum and _raw_pin(raw) == value, "whole length/SHA256/Git equality")
    return value


def _received(raw, maximum, state):
    need(type(raw) is bytes and 0 < len(raw) <= maximum, "whole bounded received byte input")
    need(state["received"] + len(raw) <= RECEIVED_CAP, "cumulative received input bound")
    state["received"] += len(raw)
    _checkpoint(state)
    return raw


def _decoded(raw, maximum, state):
    need(type(raw) is bytes and 0 < len(raw) <= maximum, "whole bounded decoded bytes")
    need(state["decoded"] + len(raw) <= DECODED_CAP, "cumulative extra decoded bytes")
    state["decoded"] += len(raw)
    _checkpoint(state)
    return raw


def _json(raw, framing, state):
    _checkpoint(state)
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(RuntimeError("nonfinite JSON")))
    _tree(value, state)
    if framing == "compact":
        expected = canonical(value)
    elif framing == "compact-lf":
        expected = canonical(value) + b"\n"
    elif framing == "compact-optional-lf":
        expected = canonical(value)
        need(raw in (expected, expected + b"\n"), "sole canonical JSON with optional provider LF")
        return value
    elif framing == "pretty-lf":
        expected = json.dumps(value, sort_keys=True, ensure_ascii=True, indent=2,
                              allow_nan=False).encode("ascii") + b"\n"
    else:
        raise RuntimeError("unknown fixed producer serializer")
    need(raw == expected, "exact complete fixed-producer JSON bytes")
    _checkpoint(state)
    return value


def _b64(text, maximum, state):
    need(type(text) is str and text.isascii() and
         0 < len(text) <= 4 * ((maximum + 2) // 3), "bounded canonical base64")
    raw = base64.b64decode(text, validate=True)
    need(base64.b64encode(raw).decode("ascii") == text, "canonical base64 roundtrip")
    return _decoded(raw, maximum, state)


def _metadata(value, count=11):
    need(type(value) is list and len(value) == count and
         all(type(item) is str and item.isascii() and item.isdecimal() and
             1 <= len(item) <= 30 and str(int(item)) == item for item in value),
         "exact original canonical decimal metadata strings")
    return value


def _private_file(value, size):
    row = _metadata(value)
    need(row[0] == "2064" and row[2:7] ==
         ["33152", "0", "0", "1", str(size)],
         "actual private single-link development file and whole byte length")
    return row


def _physical(value, path, expected_pin=None, maximum=RECEIPT_CAP):
    _keys(value, ("path", "bytes", "sha256", "gitBlob", "before", "opened", "after", "named"),
          "complete original physical file read")
    need(value["path"] == path, "exact current owned physical path")
    actual_pin = {name: value[name] for name in ("gitBlob", "bytes", "sha256")}
    _pin_bound(actual_pin, maximum)
    if expected_pin is not None:
        need(actual_pin == expected_pin, "same whole original physical body")
    rows = [_private_file(value[name], actual_pin["bytes"])
            for name in ("before", "opened", "after", "named")]
    need(all(row == rows[0] for row in rows), "all four actual file identities unchanged")
    return actual_pin


def _capture(value, path, actual_pin, owner_row):
    _keys(value, ("path", "pin", "before", "opened", "after", "named"),
          "closed complete actual receipt capture")
    need(value["path"] == path and value["pin"] == actual_pin,
         "actual captured whole receipt path and pin")
    for name in ("before", "opened", "after", "named"):
        need(_private_file(value[name], actual_pin["bytes"]) == owner_row[name],
             "capture full11 equals corresponding original owner read")
    return value


def _expected_job(value, binding_raw):
    _keys(value, ("id", "timeoutSeconds", "dispatch"), "closed original job expectation")
    need(type(value["id"]) is str and len(value["id"]) <= 128 and
         re.fullmatch(r"job_[0-9a-f]+", value["id"]), "actual bounded original job id")
    need(type(value["timeoutSeconds"]) is int and value["timeoutSeconds"] == 1050,
         "unchanged original provider timeout")
    dispatch = _keys(value["dispatch"], ("originalDispatch", "source", "binding"),
                     "explicit actual dispatch provenance")
    _pin(dispatch["originalDispatch"])
    need(dispatch["source"] == ENTRY_PIN and dispatch["binding"] == _raw_pin(binding_raw),
         "exact frozen source and whole actual argument pins")
    return value


def _original(raw, expected, state):
    _checkpoint(state)
    value = original_envelope(raw)
    _tree(value, state)
    _keys(value, ("ok", "job"), "whole original notifications_get envelope")
    need(value["ok"] is True and type(value["job"]) is dict, "actual original job envelope")
    job = value["job"]
    need(job.get("id") == expected["id"] and job.get("type") == "job_result" and
         job.get("tool") == "exec" and
         job.get("source") == "exec@host_299cf75f6b338ecd" and
         job.get("host") == "host_299cf75f6b338ecd" and
         job.get("status") == "succeeded" and
         type(job.get("exit_code")) is int and job["exit_code"] == 0 and
         job.get("error") is None and "error" in job and
         job.get("output_truncated") is False and
         type(job.get("timeout_s")) is int and job["timeout_s"] == 1050,
         "genuine original successful nontruncated exact exec job")
    _number(job.get("duration_s"), 0, 1050, "actual original provider duration")
    need(type(job.get("output")) is str, "whole original returned stdout string")
    stdout = _decoded(job["output"].encode("utf-8"), STDOUT_CAP, state)
    return value, job, stdout, _json(stdout, "compact-optional-lf", state)


def _installation(binding, raw):
    _keys(binding, ("schema", "originalInstallation", "ancestors", "directories", "files"),
          "closed current actual-installation argument")
    need(binding["schema"] == "pinkha-native56-genuine-installation-entry-binding-v1",
         "current installation schema")
    provenance = _keys(binding["originalInstallation"],
        ("installerSource", "originalProvider", "originalStdout", "rootQualification"),
        "four externally qualified original installation pins")
    for item in provenance.values():
        _pin(item)
    rows = binding["ancestors"]
    need(type(rows) is list and len(rows) == 5, "five actual ancestor identities")
    for path, row in zip(ANCESTORS, rows):
        _keys(row, ("path", "owner5"), "one exact named ancestor")
        metadata = _metadata(row["owner5"], 5)
        need(row["path"] == path and int(metadata[2]) & 0o170000 == 0o040000,
             "same named physical directory ancestor")
    need(rows[0]["owner5"] == ["2049", "2", "16877", "0", "0"] and
         rows[2]["owner5"] == ["2064", "2", "17917", "1001", "1002"],
         "original physical ROOT and development anchors")
    directories = _keys(binding["directories"], DIRECTORIES, "exact four installed directories")
    for row in directories.values():
        _metadata(row)
        need(row[0] == "2064" and row[2:5] == ["16832", "0", "0"],
             "actual private root-owned preparation directory")
    expected = {row["path"]: row["pin"] for row in FIXED_FILES}
    need(len(expected) == 75 and sum(pin["bytes"] for pin in expected.values()) == 19080170,
         "all exact frozen current control/data/model declarations")
    files = binding["files"]
    need(type(files) is list and len(files) == 78 and
         [row.get("path") if type(row) is dict else None for row in files] ==
         sorted(list(expected) + list(DYNAMIC_FILES)), "all seventy-eight exact sorted names")
    by_name = {}
    for row in files:
        _keys(row, ("path", "pin", "metadata11"), "one installed whole-pin/full11 row")
        maximum = 131072 if row["path"] == "native56_entry.py" else RECEIPT_CAP
        _pin_bound(row["pin"], maximum)
        if row["path"] in expected:
            need(row["pin"] == expected[row["path"]], "same frozen installed body")
        _private_file(row["metadata11"], row["pin"]["bytes"])
        by_name[row["path"]] = row
    need(by_name["native56_entry.py"]["pin"] == ENTRY_PIN and
         by_name["native56_owner.py"]["pin"] == OWNER_PIN, "exact entry and owner whole source")
    return by_name


def _limits(entry):
    names = ("CPU", "AS", "FSIZE", "NOFILE", "CORE")
    maps = [entry[name] for name in ("limitsBefore", "limitsTemporary", "limitsRestored")]
    for values in maps:
        _keys(values, names, "all five actual resource-limit pairs")
        for pair in values.values():
            need(type(pair) is list and len(pair) == 2, "one actual limit pair")
            for value in pair:
                _integer(value, -1, (1 << 64) - 1, "actual finite or unlimited limit")
            need(pair[1] == -1 or pair[0] != -1 and pair[0] <= pair[1],
                 "consistent actual soft/hard limit")
    for name, ceiling in (("CPU", 10), ("AS", 256 * MIB), ("FSIZE", 0), ("NOFILE", 32)):
        before = maps[0][name]
        temporary = [ceiling if before[0] == -1 else min(before[0], ceiling), before[1]]
        need(maps[1][name] == temporary and maps[2][name] == before,
             "exact temporary soft minimum, unchanged hard and original restoration")
    need(maps[1]["CORE"] == maps[2]["CORE"] == [0, 0],
         "CORE is only lowered and remains zero")
    return maps[2]


def _entry(outer, binding, binding_raw, by_name):
    _keys(outer, ("schema", "status", "entry", "ownerReturn", "ownerExitCode",
                 "samePIDAfterOwner", "ownerReturnedAtMonotonic", "standaloneRuntimeAcceptance"),
          "closed current original entry stdout")
    need(outer["schema"] == "pinkha-native56-installed-entry-original-stdout-v1" and
         outer["status"] == "OWNER_RETURNED_ORIGINAL_PROVIDER_QUALIFICATION_REQUIRED" and
         type(outer["ownerExitCode"]) is int and outer["ownerExitCode"] == 0 and
         outer["standaloneRuntimeAcceptance"] is False, "positive original entry boundary only")
    entry = _keys(outer["entry"], (
        "schema", "binding", "originalInstallation", "actualOwnerBinding",
        "currentCompleteFileMetadataProjection", "currentCompleteDirectoryMetadataProjection",
        "allSeventyEightInstalledFileMetadataExact", "directoryMembership", "wholeFilesRead",
        "wholeReadBytes", "prospectivelyRequestedReadBytes", "fixedFileDeclarations",
        "otherSeventyFiveFilesAreMetadataOnlyInThisEntry",
        "ownerAndIndependentModelReadersStillRequireTheirOwnWholeReads",
        "inheritedUmask", "establishedUmask", "initialPID", "initialPPID", "ownerSourceCompileOnly",
        "originalDispatchBodyPinMustIndependentlyEqualPhysicalEntryPin",
        "noStandaloneNativeOrPrerequisiteAcceptance", "custody", "limitsBefore",
        "limitsTemporary", "limitsRestored", "setupElapsedSeconds",
        "originalMainDeadline", "originalFinalDeadline"), "whole exact entry admission receipt")
    need(len(canonical(entry)) <= 16384 and
         entry["schema"] == "pinkha-native56-installed-entry-admission-v1" and
         entry["binding"] == _raw_pin(binding_raw) and
         entry["originalInstallation"] == binding["originalInstallation"] and
         entry["currentCompleteFileMetadataProjection"] == _raw_pin(canonical(binding["files"])) and
         entry["currentCompleteDirectoryMetadataProjection"] ==
             _raw_pin(canonical(binding["directories"])), "complete installation/projection joins")
    actual = _keys(entry["actualOwnerBinding"],
        ("schema", "preparationMetadata11", "owner", "entry", "configuration",
         "beganMonotonic", "mainDeadline"), "same seven-field public owner invocation")
    need(actual["schema"] == "pinkha-native56-installed-entry-binding-v1" and
         actual["preparationMetadata11"] == binding["directories"]["."],
         "actual installed preparation identity")
    for key, name in (("owner", "native56_owner.py"), ("entry", "native56_entry.py"),
                      ("configuration", "invocation.json")):
        need(actual[key] == {"path": PREP + "/" + name, "pin": by_name[name]["pin"],
                            "metadata11": by_name[name]["metadata11"]},
             "same installed source/configuration row")
    began = _number(actual["beganMonotonic"], 0, 1e30, "original monotonic origin")
    need(actual["mainDeadline"] == began + 900 and entry["originalMainDeadline"] == began + 900 and
         entry["originalFinalDeadline"] == began + 990, "unchanged original deadlines")
    _number(entry["setupElapsedSeconds"], 0, 10, "actual setup within ten seconds", upper_open=True)
    _number(outer["ownerReturnedAtMonotonic"], began, began + 990,
            "owner returned before the original final deadline", upper_open=True)
    _integer(entry["initialPID"], 1, (1 << 63) - 1, "actual positive owner PID")
    _integer(entry["initialPPID"], 0, (1 << 63) - 1, "actual parent PID")
    need(type(outer["samePIDAfterOwner"]) is int and
         outer["samePIDAfterOwner"] == entry["initialPID"], "same original provider process")
    _integer(entry["inheritedUmask"], 0, 0o777, "actual inherited umask")
    need(type(entry["establishedUmask"]) is int and entry["establishedUmask"] == 0o077,
         "retained private entry umask")
    need(entry["directoryMembership"] == {".": 36, "models": 3, "models/any": 25, "models/sdk": 17} and
         entry["wholeFilesRead"] == ["native56_entry.py", "native56_owner.py", "invocation.json"] and
         type(entry["fixedFileDeclarations"]) is int and entry["fixedFileDeclarations"] == 75,
         "all fixed membership and exactly three whole entry reads")
    total = sum(by_name[name]["pin"]["bytes"] for name in entry["wholeFilesRead"])
    need(type(entry["wholeReadBytes"]) is int and entry["wholeReadBytes"] == total,
         "all three complete original bodies")
    _integer(entry["prospectivelyRequestedReadBytes"], total + 3, 16 * MIB,
             "same cumulative prospective requests including EOF probes")
    for name in ("allSeventyEightInstalledFileMetadataExact",
                 "otherSeventyFiveFilesAreMetadataOnlyInThisEntry",
                 "ownerAndIndependentModelReadersStillRequireTheirOwnWholeReads",
                 "ownerSourceCompileOnly", "originalDispatchBodyPinMustIndependentlyEqualPhysicalEntryPin",
                 "noStandaloneNativeOrPrerequisiteAcceptance"):
        need(entry[name] is True, "positive exact entry admission assertion")
    custody = _keys(entry["custody"], ("fixedDescriptorSlots", "liveRecords", "scanner",
        "failed", "closeErrors", "allClosed", "peakRecords"), "whole entry descriptor custody")
    need(type(custody["fixedDescriptorSlots"]) is int and custody["fixedDescriptorSlots"] == 32 and
         custody["liveRecords"] == [] and custody["scanner"] is None and
         custody["failed"] is False and custody["closeErrors"] == [] and custody["allClosed"] is True,
         "all entry custody positively closed before owner invocation")
    _integer(custody["peakRecords"], 1, 32, "fixed entry descriptor peak")
    _limits(entry)
    return entry, actual


def _exact(value, expected, label):
    need(canonical(value) == canonical(expected), label)


def _reader_custody(value, closed):
    _keys(value, ("schema", "ownedDescriptors", "pendingRegistration", "uncertainDescriptors",
        "closeErrors", "failed", "closed", "allClosed", "maximumOwnedDescriptors",
        "coreResolverCustody", "scope"), "complete single GNU reader custody")
    need(value["schema"] == "pinkha-gnu8-reader-descriptor-custody-v2" and
         type(value["ownedDescriptors"]) is int and value["ownedDescriptors"] == 0 and
         value["pendingRegistration"] is False and value["uncertainDescriptors"] == [] and
         value["closeErrors"] == [] and value["failed"] is False and
         value["closed"] is closed and value["allClosed"] is True and
         type(value["maximumOwnedDescriptors"]) is int and value["maximumOwnedDescriptors"] == 8 and
         value["scope"] == "Reader controls and returned metadata leaves plus retained internal core resolver records",
         "positive current Reader custody in its actual phase")
    core = _keys(value["coreResolverCustody"], ("registeredOwners", "maximumOwners",
        "maximumResolverRecordsPerOwner", "untransferredDescriptors", "failed", "allClosed"),
        "whole returned/internal core ownership evidence")
    _exact({key: core[key] for key in ("registeredOwners", "maximumOwners",
                                     "maximumResolverRecordsPerOwner")},
           {"registeredOwners": 1, "maximumOwners": 7, "maximumResolverRecordsPerOwner": 33},
           "only the permanent restored GNU ledger remains registered")
    need(core["untransferredDescriptors"] == [] and core["failed"] is False and
         core["allClosed"] is True, "no failed, uncertain or untransferred core custody")
    return value


def _mount_table(value):
    _keys(value, ("raw", "bytes", "sha256", "rows"), "whole original mount table projection")
    need(type(value["raw"]) is str, "retained literal mount table")
    raw = value["raw"].encode("utf-8")
    _integer(value["bytes"], 1, MIB, "bounded original mount table")
    _integer(value["rows"], 1, 1024, "bounded complete original mount rows")
    need(len(raw) == value["bytes"] and hashlib.sha256(raw).hexdigest() == value["sha256"],
         "whole retained mount-table bytes and SHA")
    return value


def _namespace(value, closed, actual_entry):
    _keys(value, ("schema", "status", "installAttempted", "installed", "failure",
        "closeErrors", "ownedDescriptors", "unresolvedCustody", "allFDsClosed", "exportedRoles",
        "borrowersMustCloseFirst", "operations", "operationLimit", "mountCalls", "mountCallLimit",
        "unshareCalls", "propagationCalls", "verificationCount", "stageState", "beforeNamespaces",
        "privateNamespaces", "namespaceMountIDMap", "originalMountinfo", "privateBaselineMountinfo",
        "currentMountinfo", "mountActions", "lastVerification", "rootBinding",
        "originalRoleIdentities", "observedAncestorOwners", "setupSeconds",
        "sourceFull11Rebased", "filesystemSuperblocksRemounted", "namespaceRestored",
        "namespaceRestoreHandlesRetained", "persistentPayloadWrites", "children", "networkChanges",
        "signalsToOtherProcesses", "resourceLimitsChanged", "runtimeOrGNUAuthorityGranted"),
        "whole original namespace component report")
    need(value["schema"] == "pinkha-native56-private-mount-view-v1" and
         value["status"] == ("CLOSED" if closed else "INSTALLED") and
         value["installAttempted"] is True and value["installed"] is True and
         value["failure"] is None and value["closeErrors"] == [],
         "same successfully installed private mount view")
    _integer(value["operations"], 1, 65536, "unchanged namespace operation ceiling")
    _exact({key: value[key] for key in ("operationLimit", "mountCallLimit",
                                      "unshareCalls", "propagationCalls", "setupSeconds")},
           {"operationLimit": 65536, "mountCallLimit": 15,
            "unshareCalls": 1, "propagationCalls": 1, "setupSeconds": 10.0},
           "one bounded private/noatime/readonly namespace setup")
    _integer(value["mountCalls"], 13, 15, "six bind/remount pairs, private propagation and zero-to-two noatime changes")
    need(type(value["mountActions"]) is list and len(value["mountActions"]) == 15 and
         all(type(row) is dict and row.get("completed") is True for row in value["mountActions"]),
         "all fifteen fixed mount effects or explicit already-noatime observations completed")
    actions = value["mountActions"]
    need(actions[0].get("operation") == "private-propagation" and
         [row.get("target") for row in actions[1:3]] == ["/", "/mnt/development"] and
         all(row.get("operation") in ("containing-noatime", "already-noatime-observation")
             for row in actions[1:3]) and
         [row.get("operation") for row in actions[3:]] ==
             ["readonly-self-bind", "readonly-remount"] * 6 and
         value["mountCalls"] == 15 - sum(
             row.get("operation") == "already-noatime-observation" for row in actions),
         "same source-permitted containing-mount policy, without an unconditional remount")
    _integer(value["verificationCount"], 1, 65536, "actual complete namespace verifications")
    if closed:
        need(type(value["ownedDescriptors"]) is int and value["ownedDescriptors"] == 0 and
             value["unresolvedCustody"] == [] and value["allFDsClosed"] is True,
             "all namespace descriptors positively closed after borrowers")
    else:
        need(type(value["ownedDescriptors"]) is int and value["ownedDescriptors"] == 5 and
             value["allFDsClosed"] is False and type(value["unresolvedCustody"]) is list and
             len(value["unresolvedCustody"]) == 5, "the five actual exported roots before final closure")
        for row in value["unresolvedCustody"]:
            _keys(row, ("path", "uncertainClose", "cleanupAttempted"), "exact live exported record")
            need(row["uncertainClose"] is False and row["cleanupAttempted"] is False,
                 "no unresolved close attempt before finalization")
    for name in ("sourceFull11Rebased", "filesystemSuperblocksRemounted", "namespaceRestored",
                 "namespaceRestoreHandlesRetained", "resourceLimitsChanged", "runtimeOrGNUAuthorityGranted"):
        need(value[name] is False, "no namespace or source-policy promotion")
    for name in ("persistentPayloadWrites", "children", "networkChanges", "signalsToOtherProcesses"):
        need(type(value[name]) is int and value[name] == 0, "unchanged zero extra namespace effects")
    names = ("net", "user", "mnt", "pid", "pid_for_children", "ipc", "uts", "cgroup",
             "time", "time_for_children")
    for key in ("beforeNamespaces", "privateNamespaces"):
        _keys(value[key], names, "complete actual namespace identity set")
        for row in value[key].values():
            _metadata(row, 2)
    need(value["beforeNamespaces"]["mnt"] != value["privateNamespaces"]["mnt"] and
         all(value["beforeNamespaces"][key] == value["privateNamespaces"][key]
             for key in names if key != "mnt"), "only the original parent mount namespace changed")
    for key in ("originalMountinfo", "privateBaselineMountinfo", "currentMountinfo"):
        _mount_table(value[key])
    verification = value["lastVerification"]
    _keys(verification, ("schema", "verificationNumber", "namespaceIdentities",
        "mountinfoSHA256", "mountinfoBytes", "mountRows", "readonlyViews", "writableRoles",
        "roots", "rootBinding", "allSourceFull11Exact", "allWritableOwner5Exact",
        "allMountTopologyAndFlagsExact", "runtimeOrGNUAuthorityGranted"),
        "complete final original mount verification")
    need(verification["schema"] == "pinkha-native56-private-mount-verification-v1" and
         verification["verificationNumber"] == value["verificationCount"] and
         verification["namespaceIdentities"] == value["privateNamespaces"] and
         verification["mountinfoSHA256"] == value["currentMountinfo"]["sha256"] and
         verification["mountinfoBytes"] == value["currentMountinfo"]["bytes"] and
         verification["mountRows"] == value["currentMountinfo"]["rows"] and
         verification["readonlyViews"] == ["goroot", "module", "usr", "etc", "preparation", "source"] and
         verification["writableRoles"] == ["root", "development", "output", "cache"] and
         all(verification[key] is True for key in (
             "allSourceFull11Exact", "allWritableOwner5Exact", "allMountTopologyAndFlagsExact")) and
         verification["runtimeOrGNUAuthorityGranted"] is False,
         "same exact actual readonly/writable topology verification")
    root_binding = _keys(value["rootBinding"], ("schema", "mountNamespace", "root"),
                         "actual freshly mounted root binding")
    need(root_binding == verification["rootBinding"] and
         root_binding["schema"] == "pinkha-native56-mounted-root-binding-v1" and
         root_binding["mountNamespace"] == value["privateNamespaces"]["mnt"],
         "same observed current mounted-root namespace")
    root = _keys(root_binding["root"], ("path", "metadata11", "mountReadOnly", "mountNoatime"),
                  "actual root descriptor/name and per-mount flags")
    _metadata(root["metadata11"])
    need(root["path"] == "/" and root["metadata11"][:5] == ["2049", "2", "16877", "0", "0"] and
         root["mountReadOnly"] is False and root["mountNoatime"] is True,
         "actual current root is writable/noatime")
    need(type(value["originalRoleIdentities"]) is dict and
         value["originalRoleIdentities"].get("preparation") == actual_entry["preparationMetadata11"],
         "mount source is the same actual installed preparation")
    return value


def _closure(frame, state, actual_entry):
    _keys(frame, ("format", "raw", "gzip", "body"), "whole final deterministic closure frame")
    need(frame["format"] == "deterministic-gzip-base64", "exact closure framing")
    packed = _b64(frame["body"], CLOSURE_GZIP_CAP, state)
    _same_pin(packed, frame["gzip"], CLOSURE_GZIP_CAP)
    _pin_bound(frame["raw"], CLOSURE_RAW_CAP)
    need(len(packed) >= 18 and packed[:4] == b"\x1f\x8b\x08\x00" and
         packed[4:8] == b"\0\0\0\0" and packed[8] == 2,
         "one original level-nine mtime-zero gzip header without optional fields")
    _checkpoint(state)
    inflater = zlib.decompressobj(31)
    raw = inflater.decompress(packed, CLOSURE_RAW_CAP + 1)
    need(len(raw) <= CLOSURE_RAW_CAP and inflater.eof and not inflater.unconsumed_tail and
         not inflater.unused_data, "one bounded complete gzip stream, no second member or tail")
    raw = _decoded(raw, CLOSURE_RAW_CAP, state)
    crc, size = struct.unpack("<II", packed[-8:])
    need(crc == zlib.crc32(raw) & 0xffffffff and size == len(raw) & 0xffffffff,
         "whole original gzip CRC and ISIZE")
    _same_pin(raw, frame["raw"], CLOSURE_RAW_CAP)
    value = _json(raw, "compact", state)
    _keys(value, ("components", "oldAndNewResourceRootOwnersClosed", "originalOutputAndCacheNotDeleted"),
          "complete successful aggregate closure")
    need(value["oldAndNewResourceRootOwnersClosed"] is True and
         value["originalOutputAndCacheNotDeleted"] is True and
         type(value["components"]) is list and len(value["components"]) == 8,
         "all original components preserved and closed")
    reports = {}
    for expected, row in zip(CLOSURE_ORDER, value["components"]):
        _keys(row, ("component", "report"), "one complete component close result")
        need(row["component"] == expected, "exact consumer-before-owner closure order")
        reports[expected] = row["report"]
    _exact(reports["osuser_inputs"], {"ownedDescriptorsClosed": True, "borrowedRootClosed": False,
        "partialOutputDeleted": False}, "actual os/user input close result")
    gnu = _keys(reports["gnu"], ("schema", "closed", "descriptorCustody", "completedPairs",
        "awaitingAfter", "failed", "runtimeOrTestAcceptance", "scope"), "whole final GNU8 close")
    need(gnu["schema"] == "pinkha-gnu8-observation-reader-close-v1" and
         gnu["closed"] is True and type(gnu["completedPairs"]) is int and gnu["completedPairs"] == 1 and
         gnu["awaitingAfter"] is False and gnu["failed"] is False and
         gnu["runtimeOrTestAcceptance"] is False and
         gnu["scope"] == "Reader controls/returned metadata leaves and retained core internal resolver custody",
         "one complete pair and mandatory successful Reader close")
    _reader_custody(gnu["descriptorCustody"], True)
    need(reports["public"] is None, "the actual public close returns None, without an invented report")
    _exact(reports["owned"], {"allOwnedDescriptorsClosed": True, "borrowedDescriptorsClosed": False,
        "priorOperationFailed": False, "uncertainDescriptors": [], "closeErrors": []},
        "positive generated-file ownership closure")
    _exact(reports["source"], {"ownedChildFDsClosed": True, "borrowedRootsRemainOwnerManaged": True,
        "auditCount": 11, "sourceBytes": 18652385, "sourceStageIsStandaloneRuntimeAcceptance": False},
        "all eleven current-source audits and child closure")
    _exact(reports["resources"], {"ownedComponentFDsClosed": True,
        "borrowedRootsRemainCallerManaged": True, "partialOutputDeleted": False},
        "positive resource-owner closure")
    _namespace(reports["view"], True, actual_entry)
    own = _keys(reports["owner-files"], ("ownedDescriptorsClosed", "peakDescriptors",
        "operations", "requestedBytes"), "whole owner-file closure")
    need(own["ownedDescriptorsClosed"] is True, "all owner-file custody closed")
    _integer(own["peakDescriptors"], 1, 24, "unchanged owner descriptor cap")
    _integer(own["operations"], 1, 262144, "unchanged owner operation cap")
    _integer(own["requestedBytes"], 1, 128 * MIB, "unchanged owner whole-control allowance")
    return value, raw, reports


def _owner(outer, state, actual_entry):
    returned = _keys(outer["ownerReturn"], ("pin", "canonicalJSONWithLFBase64", "ownerMainWasInvoked"),
                     "closed original public owner return")
    need(returned["ownerMainWasInvoked"] is False, "owner.main was never the public call")
    raw = _b64(returned["canonicalJSONWithLFBase64"], STDOUT_CAP, state)
    _same_pin(raw, returned["pin"], STDOUT_CAP)
    value = _json(raw, "compact-lf", state)
    _keys(value, ("schema", "status", "source", "primary", "terminal",
        "allFourNativeOriginalGroupsClosed", "allSevenDependencyOriginalGroupsClosed",
        "nativeParents", "nativeChildren", "nativeEvents", "publicCompletePasses",
        "GNUCompletedPairs", "closures", "selfDescriptors",
        "originalSuccessfulProviderAndWholeReceiptsStillRequired", "standaloneRuntimeAcceptance"),
        "whole exact positive owner return")
    need(value["schema"] == "pinkha-native56-owner-last-stdout-v1" and
         value["status"] == "OWNER_CLOSED_ORIGINAL_PROVIDER_QUALIFICATION_REQUIRED" and
         value["source"] == OWNER_PIN and value["allFourNativeOriginalGroupsClosed"] is True and
         value["allSevenDependencyOriginalGroupsClosed"] is True and
         value["originalSuccessfulProviderAndWholeReceiptsStillRequired"] is True and
         value["standaloneRuntimeAcceptance"] is False, "positive original current owner only")
    _exact({key: value[key] for key in ("nativeParents", "nativeChildren", "nativeEvents",
                                      "publicCompletePasses", "GNUCompletedPairs")},
           {"nativeParents": 24, "nativeChildren": 32, "nativeEvents": 56,
            "publicCompletePasses": 3, "GNUCompletedPairs": 1},
           "all exact events and final after-write public/GNU counts")
    census = _keys(value["selfDescriptors"], ("onlyStandardDescriptorsRemain",
        "unknownDescriptorsClosed", "observedDescriptorEntries"), "actual self-only descriptor census")
    need(census["onlyStandardDescriptorsRemain"] is True and
         type(census["unknownDescriptorsClosed"]) is int and census["unknownDescriptorsClosed"] == 0,
         "no unknown descriptor was closed to manufacture success")
    _integer(census["observedDescriptorEntries"], 4, 256, "bounded genuine original descriptor census")
    closure, closure_raw, reports = _closure(value["closures"], state, actual_entry)
    return value, raw, closure, closure_raw, reports


def _f9(value, argv, cwd, state):
    _checkpoint(state)
    _keys(value, ("argv", "cwd", "exitCode", "stopReason", "processGroupAbsent",
        "forcedCleanup", "signals", "cleanupErrors", "unreapedLeaderDuringGroupCleanup",
        "pid", "pgid", "absenceObservedAtSeconds", "seconds", "logSHA256"),
        "whole normal original current f9 row without failure-only fields")
    need(_normal(value) and type(value["exitCode"]) is int and
         value["argv"] == argv and value["cwd"] == cwd and
         value["unreapedLeaderDuringGroupCleanup"] is True,
         "same actual argv/cwd and normal unreaped group closure")
    _integer(value["pid"], 1, (1 << 63) - 1, "actual original child leader")
    need(type(value["pgid"]) is int and value["pgid"] == value["pid"],
         "same newly owned process group leader")
    _number(value["seconds"], 0, 900, "normal original f9 duration")
    _number(value["absenceObservedAtSeconds"], 0, value["seconds"],
            "positive historical group absence before normal return")
    need(type(value["logSHA256"]) is str and
         re.fullmatch(r"[0-9a-f]{64}", value["logSHA256"]), "whole original combined log digest")
    return value


def _events(value, command, state):
    spec = COMMANDS[command]
    _keys(value, ("schema", "command", "moduleContext", "package", "run", "pass",
        "selectedParents", "selectedChildren", "selectedEvents", "cohorts",
        "oldOrUnselectedTestEvents", "failures", "skips", "packageStarts", "packagePasses",
        "originalJSONRecords", "originalPhysicalLines", "globalBuildPreludeRecords",
        "ownedBuildWork", "nativeCgoBackground", "unqualifiedBuildTraceLines",
        "unqualifiedBuildTraceBytes", "standaloneRuntimeAcceptance",
        "requiresOriginalSuccessfulOwnedCommandAndBuildTraceQualification"),
        "complete original current-selection event ledger")
    need(value["schema"] == "pinkha-native56-current-selection-observed-events-v3" and
         value["command"] == command and value["moduleContext"] == spec["moduleContext"] and
         value["package"] == spec["package"] and value["standaloneRuntimeAcceptance"] is False and
         value["requiresOriginalSuccessfulOwnedCommandAndBuildTraceQualification"] is True,
         "same selected command and explicit original/build obligations")
    selected = spec["parents"] + spec["children"]
    for name in ("run", "pass"):
        rows = value[name]
        need(type(rows) is list and len(rows) == len(selected) and
             all(type(item) is str for item in rows) and
             len(set(rows)) == len(rows) and set(rows) == set(selected),
             "all and only exact selected original event names once")
    _exact({key: value[key] for key in ("selectedParents", "selectedChildren", "selectedEvents",
            "oldOrUnselectedTestEvents", "failures", "skips", "packageStarts", "packagePasses",
            "globalBuildPreludeRecords")},
           {"selectedParents": len(spec["parents"]), "selectedChildren": len(spec["children"]),
            "selectedEvents": len(selected), "oldOrUnselectedTestEvents": 0,
            "failures": 0, "skips": 0, "packageStarts": 1, "packagePasses": 1,
            "globalBuildPreludeRecords": 2}, "exact original cohort/package counts")
    for child in spec["children"]:
        parent = child.split("/", 1)[0]
        need(value["run"].index(parent) < value["run"].index(child) and
             value["pass"].index(child) < value["pass"].index(parent),
             "retained parent/child event ordering")
    need(type(value["cohorts"]) is list and len(value["cohorts"]) == len(spec["cohorts"]),
         "complete frozen cohort attribution")
    for expected, row in zip(spec["cohorts"], value["cohorts"]):
        _checkpoint(state)
        names = expected["parents"] + expected["children"]
        _exact(row, {"name": expected["name"], "selectionAuthority": expected["selectionAuthority"],
            "parents": expected["parents"], "children": expected["children"],
            "run": [name for name in value["run"] if name in names],
            "pass": [name for name in value["pass"] if name in names], "eventCount": len(names)},
            "whole exact selector-authority attribution")
    _integer(value["originalJSONRecords"], 2 * len(selected) + 4, 20000,
             "bounded genuine original event record count")
    _integer(value["originalPhysicalLines"], value["originalJSONRecords"], 200000,
             "whole original physical log line count")
    _integer(value["unqualifiedBuildTraceLines"], 2, 200000, "bounded retained trace-line count")
    _integer(value["unqualifiedBuildTraceBytes"], 1, 16 * MIB, "bounded retained trace bytes")
    work = value["ownedBuildWork"]
    need(type(work) is str and re.fullmatch(
        re.escape(str(OUTPUT / "temporary")) + r"/go-build[0-9]+", work),
        "one genuine command-owned Go work path")
    cgo = _keys(value["nativeCgoBackground"], ("records", "probeFlags",
        "sourceDerivedRepresentationOnly", "standaloneRuntimeAcceptance", "traceLineIndexes"),
        "complete retained Cgo background representation")
    need(cgo["sourceDerivedRepresentationOnly"] is True and
         cgo["standaloneRuntimeAcceptance"] is False and
         type(cgo["records"]) is list and len(cgo["records"]) <= 14 and
         type(cgo["probeFlags"]) is list and len(cgo["probeFlags"]) <= 7 and
         all(type(flag) is str for flag in cgo["probeFlags"]) and
         len(set(cgo["probeFlags"])) == len(cgo["probeFlags"]) and
         set(cgo["probeFlags"]) <= {
             "-fno-caret-diagnostics", "-Qunused-arguments", "-Wl,--no-gc-sections",
             "-fdebug-prefix-map=a=b", "-ffile-prefix-map=a=b",
             "-gno-record-gcc-switches", "-frandom-seed=1"},
         "same bounded source-derived background state, without raw-log acceptance")
    indices = cgo["traceLineIndexes"]
    need(type(indices) is list and len(indices) == len(cgo["records"]) and
         all(type(index) is int and 0 <= index < value["unqualifiedBuildTraceLines"]
             for index in indices) and indices == sorted(set(indices)),
         "one exact original trace coordinate per retained background record")
    return value


def _commands(value, binding, state):
    need(type(value) is list and len(value) == 4, "all four original selected commands")
    command_pins = []
    for command, row in zip(COMMAND_ORDER, value):
        _checkpoint(state)
        _keys(row, ("command", "moduleContext", "packageIdentitySHA256", "originalOwnedCommand",
            "events", "qualification", "actualOriginalEvidenceStillRequired"),
            "whole compact original command receipt")
        spec = COMMANDS[command]
        need(row["command"] == command and row["moduleContext"] == spec["moduleContext"] and
             row["packageIdentitySHA256"] == COMMAND_MODEL_IDENTITIES[command]["sha256"] and
             row["actualOriginalEvidenceStillRequired"] is True,
             "same current module-specific model and original evidence obligation")
        logical = _logical_argv(binding, spec)
        _f9(row["originalOwnedCommand"], _owned_argv(binding, command, logical),
            str(SOURCES[spec["moduleContext"]]), state)
        _events(row["events"], command, state)
        physical = _physical(row["qualification"], str(OUTPUT / command / "qualification.json"))
        command_pins.append({"command": command, "originalLogSHA256": row["originalOwnedCommand"]["logSHA256"],
                             "qualification": physical, "logicalArgv": logical})
    need(sum(row["events"]["selectedParents"] for row in value) == 24 and
         sum(row["events"]["selectedChildren"] for row in value) == 32 and
         sum(row["events"]["selectedEvents"] for row in value) == 56,
         "exact original selected event total without another suite")
    return command_pins


def _source(value):
    _keys(value, ("files", "bytes", "maps", "sourceStageCompleted", "audits",
        "completeOriginalCandidatesPreserved", "prospectiveW3SourceWasNotSubstituted"),
        "whole current staged-source summary")
    _exact({key: value[key] for key in ("files", "bytes", "maps")},
           {"files": 1742, "bytes": 18652385, "maps": SOURCE_MAPS}, "exact current SDK838 plus ANY904")
    need(value["sourceStageCompleted"] is True and
         value["completeOriginalCandidatesPreserved"] is True and
         value["prospectiveW3SourceWasNotSubstituted"] is True, "same completed current source composition")
    labels = ["complete-stage-readback"]
    for command in COMMAND_ORDER:
        labels.extend((command + "-before", command + "-after"))
    labels.append("commands-closed-before-final-receipts")
    need(type(value["audits"]) is list and len(value["audits"]) == 10,
         "the exact ten audits already completed when the primary was made")
    for label, row in zip(labels, value["audits"]):
        _keys(row, ("label", "files", "bytes", "readCalls", "EOFProbeRequestedBytes",
            "allSourceBytesExact", "allSourceModesExact", "allSourceIdentitiesExactExceptDeclaredAtime",
            "runtimeReadAtimeAllowed", "observedAtimeChanges", "allOriginalCandidateFull11Exact",
            "ownedChildFDsClosed", "externalInputsOrRuntimeQualified"), "complete original source audit")
        need(row["label"] == label and row["runtimeReadAtimeAllowed"] is False and
             row["observedAtimeChanges"] == [] and row["externalInputsOrRuntimeQualified"] is False and
             all(row[key] is True for key in ("allSourceBytesExact", "allSourceModesExact",
                "allSourceIdentitiesExactExceptDeclaredAtime", "allOriginalCandidateFull11Exact",
                "ownedChildFDsClosed")), "strict original noatime current-source audit")
        _exact({key: row[key] for key in ("files", "bytes", "EOFProbeRequestedBytes")},
               {"files": 1742, "bytes": 18652385, "EOFProbeRequestedBytes": 1742},
               "all original staged-source whole bytes and exact EOF count")
        _integer(row["readCalls"], 1742, 18652385 + 1742, "bounded actual full-source read calls")
    return value


def _public(value):
    _keys(value, ("schema", "contractPin", "manifestPin", "retainedCapsulePin", "retainedPrimaryPin",
        "retainedQualificationPin", "declaredPaths", "admittedPaths", "allDeclaredPathsAdmitted",
        "newWholeHashInputs", "retainedMetadataOnlyInputs", "changedRetainedWholeHashInputs",
        "cumulativePayloadBytes", "payloadLimitBytes", "cumulativeRequestedBytes", "wholeReadCalls",
        "metadataObservations", "completeAudits", "partialAudits", "knownNamespaceOwners",
        "observedNamespacePaths", "declaredAncestorPaths", "operations", "operationLimit",
        "borrowedDescriptors", "ownedDescriptors", "uncertainDescriptorCloses", "allOwnedDescriptorsClosed",
        "pendingLeaves", "failed", "closed", "failure", "closeErrors", "runtimeAcceptanceClaim"),
        "whole actual public-input reader state at primary time")
    need(value["schema"] == "pinkha-native56-public-input-reader-state-v1" and
         value["contractPin"] == PUBLIC_CONTRACT_PIN and value["manifestPin"] == PUBLIC_MANIFEST_PIN and
         value["retainedCapsulePin"] == PUBLIC_CAPSULE_PIN and
         value["retainedPrimaryPin"] == PUBLIC_ORIGINAL_PINS["primary"] and
         value["retainedQualificationPin"] == PUBLIC_ORIGINAL_PINS["qualification"],
         "exact current declared public inputs and retained-original provenance")
    _exact({key: value[key] for key in ("declaredPaths", "admittedPaths", "newWholeHashInputs",
        "payloadLimitBytes", "completeAudits", "operationLimit", "borrowedDescriptors", "ownedDescriptors")},
        {"declaredPaths": 4691, "admittedPaths": 4691, "newWholeHashInputs": 3379,
         "payloadLimitBytes": 512 * MIB, "completeAudits": 1, "operationLimit": 2000000,
         "borrowedDescriptors": 3, "ownedDescriptors": 0},
        "all declared public paths and the primary's earlier audit phase")
    for key in ("retainedMetadataOnlyInputs", "changedRetainedWholeHashInputs"):
        _integer(value[key], 0, 1312, "bounded retained input partition")
    need(value["retainedMetadataOnlyInputs"] + value["changedRetainedWholeHashInputs"] == 1312 and
         value["allDeclaredPathsAdmitted"] is True and value["allOwnedDescriptorsClosed"] is True and
         value["uncertainDescriptorCloses"] == [] and value["pendingLeaves"] == [] and
         value["failed"] is False and value["closed"] is False and value["failure"] is None and
         value["closeErrors"] == [] and value["runtimeAcceptanceClaim"] is False,
         "no pending, failed or uncertain public-input admission")
    _integer(value["cumulativePayloadBytes"], 1, 512 * MIB, "public payload cap")
    _integer(value["cumulativeRequestedBytes"], value["cumulativePayloadBytes"], 512 * MIB,
             "same prospective public request budget")
    for key in ("wholeReadCalls", "metadataObservations", "partialAudits", "operations"):
        _integer(value[key], 0, 2000000, "bounded actual public-reader operation counter")
    for key in ("knownNamespaceOwners", "observedNamespacePaths", "declaredAncestorPaths"):
        _integer(value[key], 1, 2000000, "bounded current namespace declaration counter")
    return value


def _gnu(value, binding, close_report):
    _keys(value, ("schema", "status", "qualifiedOriginal", "before", "after", "completedPairs",
        "failed", "awaitingAfter", "closed", "readerDescriptorCustody", "controlReadBytes",
        "controlReadLimitBytes", "publicInputPayloadBytesRehashed", "oldPIDProbes", "children",
        "writes", "retainedSuccessfulActions", "freshSuccessfulActionsInOriginalJob",
        "gnuActionsExecutedByThisConsumer", "sourceAndCachePayloadBytesRead", "runtimeOrTestAcceptance"),
        "whole actual shared GNU8 pair summary")
    need(value["schema"] == "pinkha-gnu8-qualified-observation-reuse-v1" and
         value["status"] == "PAIRED_CURRENT_GNU8_METADATA_COMPLETE_NOT_RUNTIME_ACCEPTANCE" and
         value["failed"] is False and value["awaitingAfter"] is False and value["closed"] is False and
         value["runtimeOrTestAcceptance"] is False and type(value["qualifiedOriginal"]) is dict and
         type(value["before"]) is dict and type(value["after"]) is dict and
         _raw_pin(canonical(value["qualifiedOriginal"])) == binding["gnuQualification"],
         "one genuinely bound qualified original and same earlier current pair")
    _exact({key: value[key] for key in ("completedPairs", "controlReadLimitBytes",
        "publicInputPayloadBytesRehashed", "oldPIDProbes", "children", "writes",
        "retainedSuccessfulActions", "freshSuccessfulActionsInOriginalJob",
        "gnuActionsExecutedByThisConsumer", "sourceAndCachePayloadBytesRead")},
        {"completedPairs": 1, "controlReadLimitBytes": 64 * MIB,
         "publicInputPayloadBytesRehashed": 0, "oldPIDProbes": 0, "children": 0, "writes": 0,
         "retainedSuccessfulActions": 19, "freshSuccessfulActionsInOriginalJob": 34,
         "gnuActionsExecutedByThisConsumer": 0, "sourceAndCachePayloadBytesRead": 0},
         "one existing pair and unchanged cumulative 64 MiB budget, without a replay")
    _integer(value["controlReadBytes"], 1, 64 * MIB, "single GNU control-byte allowance")
    _reader_custody(value["readerDescriptorCustody"], False)
    need(close_report["completedPairs"] == value["completedPairs"] and
         close_report["awaitingAfter"] is False and close_report["failed"] is False,
         "same completed pair reaches mandatory positive final close")
    return value


def _cgo(value):
    _keys(value, ("schema", "prepared", "failed", "completedCommands", "sourceRows",
        "generatedFiles", "reportPins", "GNU8ObjectsCreated", "GNU8PairsStartedOrClosed",
        "GNU8ControlBudgetResets", "children", "writes", "standaloneRuntimeAcceptance"),
        "whole current generated-input/Cgo callback summary")
    need(value["schema"] == "pinkha-native56-current-cgo-callback-summary-v1" and
         value["prepared"] is True and value["failed"] is False and
         value["completedCommands"] == list(COMMAND_ORDER) and
         value["standaloneRuntimeAcceptance"] is False, "all four current Cgo callbacks closed")
    need(type(value["sourceRows"]) is int and value["sourceRows"] == 25,
         "exact shared23 plus os/user2 current source bodies")
    _integer(value["generatedFiles"], 0, 128, "unchanged genuine generated-file cap")
    _keys(value["reportPins"], COMMAND_ORDER, "all original current Cgo reports")
    for row in value["reportPins"].values():
        _keys(row, ("bytes", "sha256"), "whole report length/SHA projection")
        _integer(row["bytes"], 1, MIB, "bounded complete callback report")
        need(type(row["sha256"]) is str and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]),
             "whole actual callback report digest")
    for key in ("GNU8ObjectsCreated", "GNU8PairsStartedOrClosed", "GNU8ControlBudgetResets",
                "children", "writes"):
        need(type(value[key]) is int and value[key] == 0, "no second GNU object, pair or child")
    return value


def _osuser(value, state):
    _keys(value, ("schema", "completedObservations", "activeObservation", "failed",
        "collectionStarted", "collectionComplete", "records", "ownedOriginalF9Rows",
        "sharedGNU8InstancesCreated", "sharedGNU8PairsStartedOrClosed", "sharedGNU8ControlBudgetResets",
        "nativeTestEventsCounted", "mappingAloneIsExecutionProof", "kernelExecTraceClaim",
        "runtimeAcceptance"), "whole seven original dependency-observation summary")
    need(value["schema"] == "pinkha-native56-osuser-f9-adapter-summary-v1" and
         type(value["completedObservations"]) is int and value["completedObservations"] == 7 and
         value["activeObservation"] is None and value["failed"] is False and
         value["collectionStarted"] is True and value["collectionComplete"] is True and
         value["mappingAloneIsExecutionProof"] is False and value["kernelExecTraceClaim"] is False and
         value["runtimeAcceptance"] is False, "all seven original observations, no event credit")
    for key in ("sharedGNU8InstancesCreated", "sharedGNU8PairsStartedOrClosed",
                "sharedGNU8ControlBudgetResets", "nativeTestEventsCounted"):
        need(type(value[key]) is int and value[key] == 0, "one shared GNU owner with zero test credit")
    need(type(value["records"]) is list and type(value["ownedOriginalF9Rows"]) is list and
         len(value["records"]) == len(value["ownedOriginalF9Rows"]) == 7,
         "all seven complete record/process projections")
    for index, (action, row, process) in enumerate(zip(
            OSUSER_ACTION_IDS, value["records"], value["ownedOriginalF9Rows"])):
        _checkpoint(state)
        _keys(row, ("actionID", "index", "originalPins", "qualification", "dependencyRule",
                    "nativeTestEventsCounted", "runtimeAcceptance"), "one whole original observation")
        need(row["actionID"] == action and type(row["index"]) is int and row["index"] == index and
             type(row["nativeTestEventsCounted"]) is int and row["nativeTestEventsCounted"] == 0 and
             row["runtimeAcceptance"] is False and type(row["dependencyRule"]) is dict,
             "same exact serial non-native observation")
        pins = _keys(row["originalPins"], ("request", "mapping", "started", "result", "log"),
                     "all five exact original observation bodies remain declared")
        for name, pin in pins.items():
            _pin_bound(pin, 131072 if name == "log" else 32768)
        argv = ["/usr/bin/python3", "-I", "-B", PREP + "/native56_osuser_feeder.py",
                "--action", action, "--request-bytes", str(pins["request"]["bytes"]),
                "--request-sha256", pins["request"]["sha256"],
                "--request-git", pins["request"]["gitBlob"]]
        _f9(process, argv, "/mnt/development/toolchains/go1.27.4/go/src/os/user", state)
        need(process["logSHA256"] == pins["log"]["sha256"], "whole retained original observation log")
        _physical(row["qualification"], str(OUTPUT / ("osuser-observation-%d" % index) / "qualification.json"),
                  maximum=MIB)
    return value


def _resources(value):
    _keys(value, ("schema", "initialMemoryAvailableBytes", "minimumFreeBytes", "peaks",
        "cacheAllocationBaseline", "allocationCensusCount", "receiptAttempts", "osuserReceiptAttempts",
        "osuserActionStates", "osuserActiveIndex", "osuserRowsCountAsNativeTestEvents",
        "serialSourceReservation", "sourceStageCompleted", "outputRootOwnership", "descriptorCustody",
        "created", "operations", "controlledOutputsOnDevelopmentOnly",
        "sharedCacheIsNeverCopiedCleanedOrDeletedByThisComponent",
        "fixturePayloadsOpenedByThisComponent", "globalRootWritesMeasured",
        "allocationIsEstimateNotMeasuredNewPeak"), "whole actual resource-owner primary observation")
    need(value["schema"] == "pinkha-native56-owned-resource-observations-v1" and
         value["sourceStageCompleted"] is True and
         value["controlledOutputsOnDevelopmentOnly"] is True and
         value["sharedCacheIsNeverCopiedCleanedOrDeletedByThisComponent"] is True and
         value["osuserRowsCountAsNativeTestEvents"] is False and value["globalRootWritesMeasured"] is False and
         value["allocationIsEstimateNotMeasuredNewPeak"] is True and
         type(value["fixturePayloadsOpenedByThisComponent"]) is int and
         value["fixturePayloadsOpenedByThisComponent"] == 0,
         "unchanged resource/fixture/cache scope without a fabricated quota or measured peak")
    _integer(value["initialMemoryAvailableBytes"], 3 * 1024 * MIB, (1 << 64) - 1,
             "original three-GiB available-memory admission")
    free = _keys(value["minimumFreeBytes"], ("root", "development"), "actual minimum live filesystems")
    _integer(free["root"], RESOURCE_POLICY["rootFloorBytes"], (1 << 64) - 1, "original ROOT live floor")
    _integer(free["development"], RESOURCE_POLICY["developmentFloorBytes"], (1 << 64) - 1,
             "original development live floor")
    peaks = _keys(value["peaks"], ("ownedOutputBytes", "observedCacheGrowthBytes"),
                   "actual earlier allocation observations")
    _integer(peaks["ownedOutputBytes"], 0, RESOURCE_POLICY["ownedOutputCapBytes"],
             "unchanged owned-output allocation ceiling")
    _integer(peaks["observedCacheGrowthBytes"], 0, RESOURCE_POLICY["observedSharedCacheGrowthCapBytes"],
             "unchanged observed shared-cache growth ceiling")
    _integer(value["cacheAllocationBaseline"], 0, (1 << 64) - 1, "actual released cache baseline")
    _integer(value["allocationCensusCount"], 1, 2000000, "bounded earlier allocation census count")
    _integer(value["receiptAttempts"], 1, 24, "original fixed non-osuser receipt allowance")
    need(type(value["osuserReceiptAttempts"]) is int and value["osuserReceiptAttempts"] == 28 and
         value["osuserActiveIndex"] is None, "all seven four-receipt dependency lanes closed")
    expected_states = [{"index": index, "actionID": action,
                        "state": "RETAINED_ORIGINALS_NOT_RUNTIME_ACCEPTANCE"}
                       for index, action in enumerate(OSUSER_ACTION_IDS)]
    _exact(value["osuserActionStates"], expected_states, "seven completed original dependency lanes")
    reservation = _keys(value["serialSourceReservation"], ("outputAllocationBefore",
        "reservedAdditionalBytes", "requests", "actualOutputAllocationAfter"),
        "one completed original serial source reservation")
    for key in ("outputAllocationBefore", "reservedAdditionalBytes", "actualOutputAllocationAfter"):
        _integer(reservation[key], 0, RESOURCE_POLICY["ownedOutputCapBytes"],
                 "bounded original serial source allocation")
    _integer(reservation["requests"], 1, 2000000, "bounded real source reservations")
    need(reservation["actualOutputAllocationAfter"] <=
         reservation["outputAllocationBefore"] + reservation["reservedAdditionalBytes"],
         "actual copied source fits all prior prospective reservations")
    ownership = _keys(value["outputRootOwnership"], ("path", "exclusiveMkdirCompleted",
        "initialNamedFull11", "openedFull11", "privateOpenedFull11", "privateNamedFull11",
        "normalizationCompleted", "borrowedRootsChownedOrChmodded"),
        "whole actual newly exclusive output root normalization")
    before = _metadata(ownership["initialNamedFull11"])
    after = _metadata(ownership["privateOpenedFull11"])
    need(ownership["path"] == str(OUTPUT) and ownership["exclusiveMkdirCompleted"] is True and
         ownership["normalizationCompleted"] is True and
         ownership["borrowedRootsChownedOrChmodded"] is False and
         ownership["openedFull11"] == before and ownership["privateNamedFull11"] == after and
         before[:2] == after[:2] and before[5:10] == after[5:10] and
         before[0] == "2064" and before[3] == "0" and int(before[2]) & 0o170000 == 0o040000 and
         after[2:5] == ["16832", "0", "0"],
         "only the exact newly owned inode was normalized after the original pre-open join")
    custody = _keys(value["descriptorCustody"], ("ownedDescriptors", "registeredDescriptors",
        "emergencyDescriptor", "uncertainDescriptors", "failed", "closeErrors"),
        "complete resource custody before final receipts")
    _integer(custody["ownedDescriptors"], 1, 6, "bounded earlier resource-owned handles")
    need(type(custody["registeredDescriptors"]) is list and
         len(custody["registeredDescriptors"]) == custody["ownedDescriptors"] and
         all(type(fd) is int and fd >= 3 for fd in custody["registeredDescriptors"]) and
         len(set(custody["registeredDescriptors"])) == len(custody["registeredDescriptors"]) and
         custody["emergencyDescriptor"] is None and custody["uncertainDescriptors"] == [] and
         custody["failed"] is False and custody["closeErrors"] == [],
         "earlier live resource handles have no failed/uncertain custody; closure is separate")
    need(type(value["created"]) is list and len(value["created"]) <= 100000 and
         len(set(value["created"])) == len(value["created"]) and
         all(type(path) is str and (path == str(OUTPUT) or path.startswith(str(OUTPUT) + "/")) and
             str(Path(path)) == path and ".." not in Path(path).parts and "\\" not in path and
             "\0" not in path for path in value["created"]),
         "complete bounded current owner-created path list")
    operations = value["operations"]
    need(type(operations) is list and 1 <= len(operations) <= 1 + 24 + 28,
         "whole original resource operation list")
    need(operations[0] == {"operation": "create-exclusive-output", "path": str(OUTPUT),
                           "state": "created", "rootOwnership": ownership},
         "original exclusive output operation is fully preserved")
    for row in operations[1:]:
        _keys(row, ("operation", "path", "state", "gitBlob", "bytes", "sha256"),
              "complete original exclusive receipt operation")
        need(row["operation"] == "retain-exclusive-receipt" and row["state"] == "read-back" and
             type(row["path"]) is str and row["path"].startswith(str(OUTPUT) + "/") and
             str(Path(row["path"])) == row["path"] and ".." not in Path(row["path"]).parts,
             "every earlier receipt completed whole readback in the owned output")
        _pin_bound({key: row[key] for key in ("gitBlob", "bytes", "sha256")}, RECEIPT_CAP)
    need(len(operations) == 1 + value["receiptAttempts"] + value["osuserReceiptAttempts"],
         "every earlier receipt attempt is represented without a pending operation")
    return value


def _primary_terminal(primary, terminal, owner, actual_entry, entry, by_name, reports, state):
    _keys(primary, ("schema", "status", "ownerSource", "actualEntry", "inputQualification",
        "binding", "commands", "nativeParents", "nativeChildren", "nativeEvents", "osUserObservations",
        "source", "public", "currentCgo", "GNU", "resources", "namespace", "controlPins",
        "sourceScope", "initialEnvironment", "inheritedResourceLimits", "inheritedAndRetainedEntryUmask",
        "finalPostwriteAuditsAndDescriptorClosureStillRequired", "standaloneRuntimeAcceptance"),
        "whole original current owner primary")
    need(primary["schema"] == "pinkha-native56-owner-primary-v1" and
         primary["status"] == "PROVISIONAL_NATIVE56_OWNER_RESULT" and
         primary["ownerSource"] == OWNER_PIN and primary["actualEntry"] == actual_entry and
         primary["sourceScope"] == "frozen current SDK838 plus ANY904; exact selected1742 source maps" and
         primary["finalPostwriteAuditsAndDescriptorClosureStillRequired"] is True and
         primary["standaloneRuntimeAcceptance"] is False,
         "exact provisional source-bound owner primary, never an inner PASS fallback")
    _exact({key: primary[key] for key in ("nativeParents", "nativeChildren", "nativeEvents")},
           {"nativeParents": 24, "nativeChildren": 32, "nativeEvents": 56}, "whole original native cohort")
    binding = _bound_inputs(primary["binding"])
    need(binding["ownerSource"] == OWNER_PIN and
         binding["rootOwnershipRelease"] == by_name["root-cache-release.json"]["pin"] and
         binding["python"]["path"] == "/usr/bin/python3",
         "same owner and genuine installed root release, without a second consumer")
    for context in ("SDK", "ANY"):
        need(len(binding["moduleModels"][context]["exactImportPaths"]) == MODEL_COUNTS[context],
             "complete current module-model identity counts")
    _exact(primary["controlPins"], OWNER_CONTROL_PINS, "all twenty-one exact current owner controls")
    _exact(primary["initialEnvironment"], EXPECTED_ENVIRONMENT, "entire closed original environment")
    _environment(primary["initialEnvironment"])
    _exact(primary["inheritedResourceLimits"], entry["limitsRestored"],
           "same exact entry-restored original inherited resource pairs")
    need(type(primary["inheritedAndRetainedEntryUmask"]) is int and
         primary["inheritedAndRetainedEntryUmask"] == 0o077, "same retained private entry umask")
    input_pin = _physical(primary["inputQualification"], str(OUTPUT / "input-admission.json"))
    need(input_pin == binding["inputQualification"], "one whole current input-admission identity")
    commands = _commands(primary["commands"], binding, state)
    _source(primary["source"])
    _public(primary["public"])
    _gnu(primary["GNU"], binding, reports["gnu"])
    _cgo(primary["currentCgo"])
    _osuser(primary["osUserObservations"], state)
    _resources(primary["resources"])
    namespace = _namespace(primary["namespace"], False, actual_entry)
    final_namespace = reports["view"]
    need(final_namespace["verificationCount"] >= namespace["verificationCount"] and
         final_namespace["operations"] >= namespace["operations"] and
         final_namespace["rootBinding"] == namespace["rootBinding"] and
         final_namespace["beforeNamespaces"] == namespace["beforeNamespaces"] and
         final_namespace["privateNamespaces"] == namespace["privateNamespaces"] and
         final_namespace["originalMountinfo"] == namespace["originalMountinfo"] and
         final_namespace["privateBaselineMountinfo"] == namespace["privateBaselineMountinfo"],
         "same actual namespace ownership reaches final borrower-ordered closure")
    _keys(terminal, ("schema", "status", "ownerSource", "inputQualification", "nativeCommands",
        "nativeParents", "nativeChildren", "nativeEvents", "dependencyObservations",
        "allOriginalF9RowsNormal", "originalSuccessfulJobStillRequired", "standaloneRuntimeAcceptance",
        "primary"), "whole original retained terminal")
    need(terminal["schema"] == "pinkha-native56-owner-terminal-v1" and
         terminal["status"] == "PROVISIONAL_NATIVE56_TERMINAL" and
         terminal["ownerSource"] == OWNER_PIN and terminal["inputQualification"] == input_pin and
         terminal["allOriginalF9RowsNormal"] is True and
         terminal["originalSuccessfulJobStillRequired"] is True and
         terminal["standaloneRuntimeAcceptance"] is False and terminal["primary"] == owner["primary"],
         "same exact terminal/primary/current-input correspondence")
    _exact({key: terminal[key] for key in ("nativeCommands", "nativeParents", "nativeChildren",
                                          "nativeEvents", "dependencyObservations")},
           {"nativeCommands": 4, "nativeParents": 24, "nativeChildren": 32,
            "nativeEvents": 56, "dependencyObservations": 7},
           "all original command/dependency totals without duplicate credit")
    return binding, commands, input_pin


def qualify_native56_original(original_raw, expected_job, entry_binding_raw, final_receipts, checkpoint):
    """Qualify one genuine original boundary; retain all wider evidence obligations.

    original_raw and both receipt raw members are exact bytes, not copied
    success summaries. The caller owns its original deadline/resource budget
    and must separately verify dispatch-body provenance and complete command,
    input, prerequisite and build evidence. No target is consulted here.
    """
    need(callable(checkpoint), "the existing caller checkpoint is required")
    state = {"checkpoint": checkpoint, "received": 0, "decoded": 0, "nodes": 0}
    _checkpoint(state)
    _received(original_raw, PROVIDER_CAP, state)
    _received(entry_binding_raw, BINDING_CAP, state)
    _expected_job(expected_job, entry_binding_raw)
    _keys(final_receipts, ("primary", "terminal"), "both whole actual final receipts")
    for name in ("primary", "terminal"):
        _keys(final_receipts[name], ("raw", "capture"), "whole receipt and original capture")
        _received(final_receipts[name]["raw"], RECEIPT_CAP, state)
    binding = _json(entry_binding_raw, "compact", state)
    by_name = _installation(binding, entry_binding_raw)
    original, job, stdout_raw, outer = _original(original_raw, expected_job, state)
    entry, actual_entry = _entry(outer, binding, entry_binding_raw, by_name)
    owner, owner_raw, closure, closure_raw, reports = _owner(outer, state, actual_entry)
    parsed, captures, receipt_pins = {}, {}, {}
    for name, filename in (("primary", "result.json"), ("terminal", "terminal.json")):
        _checkpoint(state)
        raw = final_receipts[name]["raw"]
        receipt_pin = _raw_pin(raw)
        _physical(owner[name], str(OUTPUT / filename), receipt_pin)
        captures[name] = _capture(final_receipts[name]["capture"], str(OUTPUT / filename),
                                  receipt_pin, owner[name])
        # Capture and expectation arguments are small closed JSON, charged
        # alongside the supplied raw bodies rather than hidden from the cap.
        _received(canonical(captures[name]), 65536, state)
        parsed[name] = _json(raw, "pretty-lf", state)
        receipt_pins[name] = receipt_pin
    _received(canonical(expected_job), 65536, state)
    actual_binding, command_pins, input_pin = _primary_terminal(
        parsed["primary"], parsed["terminal"], owner, actual_entry, entry, by_name, reports, state)
    _checkpoint(state)
    result = {
        "schema": "pinkha-native56-original-entry-owner-boundary-qualification-v1",
        "status": "ORIGINAL_ENTRY_OWNER_AND_FINAL_RECEIPTS_QUALIFIED_WIDER_EVIDENCE_REQUIRED",
        "qualifierAssignment": dict(ASSIGNMENT_PIN),
        "definingEntry": dict(ENTRY_PIN), "definingOwner": dict(OWNER_PIN),
        "expectedJob": json.loads(canonical(expected_job)),
        "originalProvider": _raw_pin(original_raw),
        "originalJob": {"id": job["id"], "tool": job["tool"], "source": job["source"],
            "host": job["host"], "type": job["type"], "status": job["status"],
            "exitCode": job["exit_code"], "error": job["error"],
            "outputTruncated": job["output_truncated"], "timeoutSeconds": job["timeout_s"],
            "durationSeconds": job["duration_s"]},
        "originalReturnedOutput": _raw_pin(stdout_raw),
        "actualEntryBinding": _raw_pin(entry_binding_raw),
        "entryAdmission": entry,
        "wholeOwnerReturn": {"pin": _raw_pin(owner_raw), "value": owner},
        "wholeClosure": {"pin": _raw_pin(closure_raw), "value": closure},
        "finalReceipts": {
            name: {"pin": receipt_pins[name], "capture": json.loads(canonical(captures[name])),
                   "value": parsed[name]} for name in ("primary", "terminal")},
        "currentInputAdmissionPin": input_pin, "actualRuntimeBinding": actual_binding,
        "originalCommandEvidencePins": command_pins,
        "selectedNativeParents": 24, "selectedNativeChildren": 32, "selectedNativeEvents": 56,
        "dependencyObservations": 7, "finalPublicCompletePasses": 3, "finalGNUCompletedPairs": 1,
        "allEightComponentClosureReportsRetained": True,
        "allFinalCustodyPositiveWithoutUnknownDescriptorCleanup": True,
        "originalExitZeroRequiredBeyondEveryProvisionalReceipt": True,
        "phaseSemantics": {
            "primarySourceAudits": 10, "finalSourceAudits": 11,
            "primaryPublicMetadataAudits": 1, "publicCloseReturnsNull": True,
            "postwriteResourceAndInputChecksRemainFixedProducerOriginalExitObligations": True},
        "requiredIndependentEvidence": [
            "Root joins the complete actual dispatch body/argv to expectedJob.dispatch source and binding; the provider has no command text.",
            "The complete original installation provider/stdout and its Root qualification remain required; opaque installation pins do not requalify themselves.",
            "The whole current input-admission body and its original GNU8/native-Swift/root-release evidence remain independently qualified by their exact consumers.",
            "For each of the four command pins: whole original started/result/log, exact loopback receipt, complete current-context build/byte/tool/cache proof and retained qualification must be independently joined.",
            "All seven os/user original request/mapping/started/result/log bodies and their exact retained qualifications remain available and independently qualified.",
            "The provisional primary's earlier resource/source/public snapshots are not relabelled as final observations; the fixed original owner and positive final closure govern the after-write gates."],
        "scope": {"filesystemReads": 0, "filesystemWrites": 0, "children": 0, "PIDProbes": 0,
                  "network": 0, "originalControlExecutions": 0, "oldSuiteReplays": 0},
        "bounds": {"receivedInputBytes": state["received"], "receivedInputCapBytes": RECEIVED_CAP,
                   "decodedAdditionalBytes": state["decoded"], "decodedAdditionalCapBytes": DECODED_CAP,
                   "visitedJSONNodes": state["nodes"], "JSONNodeCap": JSON_NODE_CAP,
                   "JSONDepthCap": JSON_DEPTH_CAP},
        "standaloneRuntimeAcceptance": False,
        "Native117Swift23GNUOrJournalAcceptanceGranted": False}
    _checkpoint(state)
    return result
