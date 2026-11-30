#!/usr/bin/env python3
"""One fresh exact Native56 preparation from a separately admitted raw bundle.

This source executes only with isolated Python -I -B -c and a genuine bounded
metadata binding. It never runs the installed owner, Go, GNU or a test. Root
must independently qualify the original upload/metadata/install provider
records before deriving the separate installed-entry argument.
"""
import sys
if sys.flags.dont_write_bytecode != 1:
    raise RuntimeError("Native56 installer requires -B before other imports")
sys.dont_write_bytecode = True
import hashlib
import json
import math
import os
import re
import resource
import signal
import stat
import time

START = time.monotonic()
MIB = 1048576
PREP = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-preparation1"
PARENT = "/mnt/development/projects/evidence"
UPLOAD = "/var/lib/sentinelx/uploads/pinkha-w1-native56-controls-20261130-transfer1"
SOURCE_PATH = UPLOAD + "/install_native56_controls.py"
BUNDLE_PATH = UPLOAD + "/native56-controls.bundle"
ANCESTORS = ("/", "/var", "/var/lib", "/var/lib/sentinelx",
             "/var/lib/sentinelx/uploads", UPLOAD, "/mnt", "/mnt/development",
             "/mnt/development/projects", PARENT)
ENTRY_ANCESTORS = ("/", "/mnt", "/mnt/development",
                   "/mnt/development/projects", PARENT)
DIRECTORIES = (".", "models", "models/any", "models/sdk")
DYNAMIC_FILES = ("invocation.json", "root-cache-release.json")
MAGIC = b"pinkha-native56-control-bundle-v1\n"
BINDING_CAP = HEADER_CAP = 65536
SOURCE_CAP = 131072
FILE_CAP, BUNDLE_CAP, READ_CAP = 8 * MIB, 40 * MIB, 128 * MIB
ALLOCATION_CAP, NAMESPACE_ALLOWANCE = 64 * MIB, 65536
ROOT_FLOOR, DEV_FLOOR, MEMORY_FLOOR = 2181038080, 1744830464, 3221225472
WORK_SECONDS, FINAL_SECONDS, STDOUT_CAP = 30, 5, 96 * 1024
OPS_CAP = 32768
FIXED_FILES = json.loads("[{\"path\":\"metadata-controller.py\",\"pin\":{\"bytes\":56178,\"gitBlob\":\"414321c9d11dbbdc47edf64b8d0edfdb32eeae88\",\"sha256\":\"2841aad13d6aa736a38c5e7d3b98a0284de020ca39de1fd2535acdbd588dc015\"}},{\"path\":\"metadata-packet.json\",\"pin\":{\"bytes\":2090781,\"gitBlob\":\"bfe9b60edd9a0e97d907f3ec721b248318488b07\",\"sha256\":\"06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a\"}},{\"path\":\"metadata-qualification.json\",\"pin\":{\"bytes\":148221,\"gitBlob\":\"6ea1e2cf905b74d073972fe012d430d451fa95c1\",\"sha256\":\"a38f7afe701dd477f71da9f1a4f2a4f469bbac6e9a025c2ab4a838c57355de76\"}},{\"path\":\"models/any/model.json.part000.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"58f057e38bb8a77aa27d632f06f88b19caa47372\",\"sha256\":\"b024700133122a1a3133ec4b80a5e9aa6c1e4f8e065c0011b04b5f18af72c21e\"}},{\"path\":\"models/any/model.json.part001.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"f505a8a5b746f50db7f6c3838708ed13ee830848\",\"sha256\":\"e01cc73a0c0dde2efc1e292017f6dcb2db9cea8e85d8f5a31b3b749bc16d6d57\"}},{\"path\":\"models/any/model.json.part002.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"578ae75772d181ebb0d9b49a9d918d20276ff58c\",\"sha256\":\"5797c7efbe2865966f0be112e856ea287ee57596bab9600696ae9bb686b49be0\"}},{\"path\":\"models/any/model.json.part003.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"0fbd4df9abd33c028ce719c928440b2daea0af91\",\"sha256\":\"6b144241de2621462e655940524d31ab95535549500d31aacbd956bf9f1cbfaf\"}},{\"path\":\"models/any/model.json.part004.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"07f33b61fb1340bec630d0c84772c3ea967a1da4\",\"sha256\":\"929ede33a19c9b593db4ed296eab23179759e56d35f554956a0c2e9c22625975\"}},{\"path\":\"models/any/model.json.part005.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"745254f830e23b0ed6bbe00943f756435a094d54\",\"sha256\":\"c5f36f086ccdc8ab16fef980461bf92421a762d876d233ab14e7411d310d2646\"}},{\"path\":\"models/any/model.json.part006.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"0eed96740fbc9260d8a01bdaceba11dac1706904\",\"sha256\":\"52eb9810aae872aaa7e3c29633c2d49531b9ac2845214c8a01f9759e7017e233\"}},{\"path\":\"models/any/model.json.part007.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"e1802b8ca3e13525638a1a06c87c18acc50490e4\",\"sha256\":\"dc8dd141ab5325c9cc70b90f1e4c95767669944739345633a72ed3c01a25c0f1\"}},{\"path\":\"models/any/model.json.part008.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"f57d8a4bb2fff5aefb9ebf62808b68afadca3b14\",\"sha256\":\"5823ed970c9f90585b433f233c1085f4a71edd9a8a4a5a6688891db940f07869\"}},{\"path\":\"models/any/model.json.part009.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"bea2b980631d86343a295a2f20764a6f1199dc39\",\"sha256\":\"d6b380a46606b19abbd0da784359bee09abab6b5bbe7454ce8a3ff8ad3ac1d74\"}},{\"path\":\"models/any/model.json.part010.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"d82593b274919c294a11b921a92f1106c462bea1\",\"sha256\":\"0dc167b46022f8ed58df4ea35efaae733cf1428f2e287c60af8aea8031366140\"}},{\"path\":\"models/any/model.json.part011.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"a3c9934bbe7833f246824e49af7081db0913b908\",\"sha256\":\"87a800ac2030cb0fc3c43d2c2e2f662142c39036ff891a5682bf9372270ae1fd\"}},{\"path\":\"models/any/model.json.part012.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"46c4b26a25b35078b76079543ae9a663e88222e7\",\"sha256\":\"536d37bff3f17e074e8f4986c6b8698dfbd0938786955adbc71e432757e9568a\"}},{\"path\":\"models/any/model.json.part013.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"9862d34af7a0fad6d12909421bf42edf4f58b524\",\"sha256\":\"2ba68ffae1f85c3345ffcee1aad07b2591c504f7628364b581141bcff0698666\"}},{\"path\":\"models/any/model.json.part014.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"b92417c072328af757a4d9402526ba9e7edeb852\",\"sha256\":\"726f264d7e6557fb796f5d9147e5ca971ead72a3fa536fc90db7fb73b6aeebc6\"}},{\"path\":\"models/any/model.json.part015.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"6e66eb2b3f3e4a88323fc0f13558b0af62b32f91\",\"sha256\":\"dbb338480fd5d46034fb395ce74d228330824cd81200922068621c17c429b210\"}},{\"path\":\"models/any/model.json.part016.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"20168d1b2ad8946d458fbd56f57a0df8cc4a43d5\",\"sha256\":\"da38a2aa0e44f00ac2d65182bf4edce70f67721439b72c80e786cda1285e0d39\"}},{\"path\":\"models/any/model.json.part017.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"51b0a51014155eb92af580e857bb23dc1716a227\",\"sha256\":\"14b8c4a2f097861f5f834bf7e82d73a8925bac6ef38b1f5f47b7ad3e7417b61a\"}},{\"path\":\"models/any/model.json.part018.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"8e4a640f7254bc6024eabfcb34d73ee874847732\",\"sha256\":\"a14169866a94c456d329f27491133c83a0b225150dde822f001f9ca1483066a2\"}},{\"path\":\"models/any/model.json.part019.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"24747049331d39b09dfdfb2034ad7042f96305dc\",\"sha256\":\"dff749e7360acb490ce4e3e2384aa2e28b823f3fc53978e92f26eea62e058a9b\"}},{\"path\":\"models/any/model.json.part020.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"d36befab3028935f05448d45a8b05bd78d24475e\",\"sha256\":\"af5edfc52c4196654001d8a8dabebe98b8bb2acfc86727e2cdca6727c66909b7\"}},{\"path\":\"models/any/model.json.part021.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"ac704df69e19576d0b533c14c3093cb800d05199\",\"sha256\":\"57f21f9793d200004b7210dda481803a484e5fa4aebbee37352066ea01fe9f04\"}},{\"path\":\"models/any/model.json.part022.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"bc4f4d936fe195616d423290751207f05e078d7d\",\"sha256\":\"123330247f8464beaefa3616cf0236234e49ae35bc1eca7df92d9049f45e622d\"}},{\"path\":\"models/any/model.json.part023.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"624212374b28ed6a72d8c767f4a03aa2b4f94984\",\"sha256\":\"0aa31b92d9d9527ea447152f6c2000be37e8a641b1cfd4b0f8440396655a17f3\"}},{\"path\":\"models/any/model.json.part024.txt\",\"pin\":{\"bytes\":187521,\"gitBlob\":\"3a6c065238a720ae449273756f8438cc9b673614\",\"sha256\":\"722fd6e022744134f9c5ce03abd9518e6082c53569f9dcd4aa654453aacfafcd\"}},{\"path\":\"models/manifest.json\",\"pin\":{\"bytes\":43988,\"gitBlob\":\"212e0110490687a47401c2b389b49827e166eb3c\",\"sha256\":\"f1a6f35179920c876c9112b8e14ab1ca6099beedeb72d9c041959411623cfca8\"}},{\"path\":\"models/sdk/model.json.part000.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"d1385ef2ff3b0ec4e9c77ee817d64318ca4b4777\",\"sha256\":\"40433ae09966c41671f8e9a6093a6c8a314bff84bc45a2c8585f729698b7e343\"}},{\"path\":\"models/sdk/model.json.part001.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"0db058fbcece220988fdc74a8ade21032aa7a03a\",\"sha256\":\"4692ad41dfcdd54044a1de7eb445424c33d7615680f9631395f032bf13e5ed78\"}},{\"path\":\"models/sdk/model.json.part002.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"8bc93c326e2bc3e7c2a35b02af52bb42cb6907e6\",\"sha256\":\"cc5e9af2f4008133ede3bd14e769f681bf4996ac3799748bf3be7321b2af4ecb\"}},{\"path\":\"models/sdk/model.json.part003.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"5d5f7eb6fea0583cf3071d3e94c4ec2d502fe1ae\",\"sha256\":\"b95afd3dbd890ab75374b4fdc67a467910fdb0b320895dbfc22d9e676c6e2cc9\"}},{\"path\":\"models/sdk/model.json.part004.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"59d91572a5100005dcc1036391fda2a613881f12\",\"sha256\":\"55cd901eaaadfc0647bba37db1a037095d81c90344cee81a952cd53af3a87076\"}},{\"path\":\"models/sdk/model.json.part005.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"7cefa173b50983f4b6e5fc8a6e9bb6e00e6b5bd7\",\"sha256\":\"51e213f2fc764f6747450f272168ac5c36d2f538fa3605f99ecff12df98e830b\"}},{\"path\":\"models/sdk/model.json.part006.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"27834b364e01abaa9f38a3ea95dcc618da507f46\",\"sha256\":\"68a51fd85d23240e2b634512cc0d1d1886a028b5de964019eabf644dc95807c8\"}},{\"path\":\"models/sdk/model.json.part007.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"89022e43ed5ce2c164d554472fd827f10f7bff77\",\"sha256\":\"4662291b58dda64957228d42c6d0d3219c910706bb9607681c08a0eb9ec6f544\"}},{\"path\":\"models/sdk/model.json.part008.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"d0271837d3a806180d8fee7f11419c11726896bb\",\"sha256\":\"f797179cb4980e56806e95de768ec558e268d9ca131387b7a024b3dc186d19a6\"}},{\"path\":\"models/sdk/model.json.part009.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"5f7adef40558ea78017671c185c8d188274aac2c\",\"sha256\":\"1d9eab44f6dd40118107f4f26533d45955adebac0893618068dca2cd1c50d30c\"}},{\"path\":\"models/sdk/model.json.part010.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"92f3f354692414ad616a47a14379ea9a702a8a37\",\"sha256\":\"fc46fc5a8a884538dbe54f249804a07870942f87c7247ef6b34b328a2ca22680\"}},{\"path\":\"models/sdk/model.json.part011.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"6df9154a003b29cce95b8d91701f28d3d223ca35\",\"sha256\":\"5f5c3337aa346ec64177b497c9e41a12cabb2bb8f497dba99b3b26b8565bf4fc\"}},{\"path\":\"models/sdk/model.json.part012.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"03d3f3976449f2e52d4cdb2ea086852ffa4b43bf\",\"sha256\":\"0935d311833ca7428bab7bb616545b53bf24723f2f0c797c106bb17aae9adbb8\"}},{\"path\":\"models/sdk/model.json.part013.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"86f74813aceede64db49c5d60753421cd47bca19\",\"sha256\":\"dc52c63ff8c143d31a9fb1dd7f39cae4b4fae8c7a357dcbbbec44495b62a24e2\"}},{\"path\":\"models/sdk/model.json.part014.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"4b05a1e8ca2346a7ea124f1ae28d8eeadb4a6ca1\",\"sha256\":\"e7b1e73b30c088cb0583f49b3ec70ef76b1dcde4d5908e6244d16f1fa13753c5\"}},{\"path\":\"models/sdk/model.json.part015.txt\",\"pin\":{\"bytes\":262144,\"gitBlob\":\"a0610dcc0e7244c29e0ae57eeecbfb9e296a2cf9\",\"sha256\":\"a6e37b183945c3b66357b308333b757b8eb2810ff3813b353e8f57abcc1fdf3e\"}},{\"path\":\"models/sdk/model.json.part016.txt\",\"pin\":{\"bytes\":101091,\"gitBlob\":\"ea51a91f8e0d6ceaef8c3ffd51be4d1d24e8e292\",\"sha256\":\"bdeac4fe3b56dbc817ed7926feb6d7ab92839ec7102ab3428b78f56204c8b85b\"}},{\"path\":\"native56_build_audit.py\",\"pin\":{\"bytes\":69815,\"gitBlob\":\"5ca53715507868540f9f4f97d9388c500e3b2f21\",\"sha256\":\"a47258c21eb4f5cbcb7f17357dc731dfe82287de0016eb7a689c8ff80a6c71c5\"}},{\"path\":\"native56_current_cgo.py\",\"pin\":{\"bytes\":62102,\"gitBlob\":\"f73de7ad29756611947ce63a0df9276279c3a302\",\"sha256\":\"1c81f572a0489707b90449020030221c6232d945b31466f0d2e081f6f2d01a2c\"}},{\"path\":\"native56_entry.py\",\"pin\":{\"bytes\":47065,\"gitBlob\":\"dbdcd538a06729dafd6ca74d645f73b1dad2cffd\",\"sha256\":\"16e010af5d414322a53bcbc60cd0cbbb33b3be5bc0ff8c63f739b8b19fb54a47\"}},{\"path\":\"native56_event_ledger.py\",\"pin\":{\"bytes\":33604,\"gitBlob\":\"5898454b195e54d1a73135677de641c4704c1a61\",\"sha256\":\"9ad5add0c8db650dcd1a592740f154b45bc5c00a086577f17f29d14f31756edb\"}},{\"path\":\"native56_f9.py\",\"pin\":{\"bytes\":9527,\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"}},{\"path\":\"native56_generated_main.py\",\"pin\":{\"bytes\":25558,\"gitBlob\":\"576cc4f51f599af56c7450a877fc40454aca6272\",\"sha256\":\"090db43cc43c136ba9b31b1011ecebdae6cffc9253e526ada6448467fd383251\"}},{\"path\":\"native56_gnu8_observation.py\",\"pin\":{\"bytes\":82285,\"gitBlob\":\"5dd382c5e3fe755847babc5703f64d70ed2c068a\",\"sha256\":\"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816\"}},{\"path\":\"native56_loopback_only.py\",\"pin\":{\"bytes\":36759,\"gitBlob\":\"f85bdf2f1166488a48a21e61bf50193a51ee87fe\",\"sha256\":\"771781166fa9a4be787043f5452f0fdb76db373211e6eb521c76fefb28bf590a\"}},{\"path\":\"native56_loopback_qualifier.py\",\"pin\":{\"bytes\":37568,\"gitBlob\":\"ad37c552bd711fbfc875c3ba21a2aabbfe6c5f04\",\"sha256\":\"d12dd6be1f0f62d975d42f91747599c7a91054ea311070d368b35285761052d6\"}},{\"path\":\"native56_models.py\",\"pin\":{\"bytes\":58639,\"gitBlob\":\"bbfd6168f044d865e7150718ee08b86d91f118f2\",\"sha256\":\"272a5a237ca99a22d3812f46b5dfdb51c7a00f02b5098d94934b776e1d458ca3\"}},{\"path\":\"native56_mount_view.py\",\"pin\":{\"bytes\":55860,\"gitBlob\":\"3fc57379e74400127a243f55227a1e3d042be5c5\",\"sha256\":\"2ccc54d6b26d95dbeb8fe265b4544f151fc845ae3929f3e731fe90ad1a646cdc\"}},{\"path\":\"native56_osuser_adapter.py\",\"pin\":{\"bytes\":26531,\"gitBlob\":\"cdd1e50ab95cf149c22fba26b8d8e9be105aae68\",\"sha256\":\"ff76f97d68f531237fa985af6cb53f27444a3349ffefe3a68e08dbd1ce0b2adf\"}},{\"path\":\"native56_osuser_collector.py\",\"pin\":{\"bytes\":10378,\"gitBlob\":\"6e56d8a4824b84cb8947411c0e11b9009b629ee2\",\"sha256\":\"6d36bc2e8b917adcfbc3dde8e6f33767b2eec3670fd14206e3d66969000a8cfe\"}},{\"path\":\"native56_osuser_feeder.py\",\"pin\":{\"bytes\":120867,\"gitBlob\":\"71326fa243acd53e4dd8da0581ccc97291874156\",\"sha256\":\"d900323c1a914c3a26c661f225e66b8f1b3febfbbeb96698a0243209f62dfa00\"}},{\"path\":\"native56_osuser_inputs.py\",\"pin\":{\"bytes\":40147,\"gitBlob\":\"d0e742898fc575de135ae0edd3b05938f90b3ee7\",\"sha256\":\"5f8c3b0cf000e8598977dd3b4350540d83162f3d2b89e038585ed4186fa1769e\"}},{\"path\":\"native56_osuser_original_qualifier.py\",\"pin\":{\"bytes\":50550,\"gitBlob\":\"a387c98b75c732a0f119aaf37544a4664f0b0964\",\"sha256\":\"973fb0deec6b09cf8826a2fc7cff9d22c4d5f0655da20fcdeac519457eff01e9\"}},{\"path\":\"native56_owned_files.py\",\"pin\":{\"bytes\":28409,\"gitBlob\":\"730cd446001354d6d202081e190e79c2aef2961d\",\"sha256\":\"802e9ade666ff8e4659dae83d023ab09f7b28b72c81833ae227b519bb7fb0789\"}},{\"path\":\"native56_owner.py\",\"pin\":{\"bytes\":110213,\"gitBlob\":\"13f37cf2e2ac07836f83b76b5a063e5c6a342b7d\",\"sha256\":\"3695f97694a697a62f33db1cd5a47778e06f29310e7304eb7c41aa0a9b89df96\"}},{\"path\":\"native56_public_inputs.py\",\"pin\":{\"bytes\":60503,\"gitBlob\":\"68958fc92225f3a15a65c68042abbff8ae6c601e\",\"sha256\":\"ceeadaccff68bcde7d6ceeab1808a21046ffb9f0c45948de2e2f211e19e54567\"}},{\"path\":\"native56_release.py\",\"pin\":{\"bytes\":29068,\"gitBlob\":\"0bf7b2b14ee4a2816a08d79848511602793a328f\",\"sha256\":\"c57d37febde29593f0bf0c6e2d262c8309fa71cfcb7c286b3c971e9c32ad5855\"}},{\"path\":\"native56_resources.py\",\"pin\":{\"bytes\":64566,\"gitBlob\":\"448c8e9c85a91b7527c7cfa01dd07ac5831524d1\",\"sha256\":\"c5f4356d2427b662464f88d1cf97404dae451d09ec6ee040b25b07f314146edb\"}},{\"path\":\"native56_sequence.py\",\"pin\":{\"bytes\":33490,\"gitBlob\":\"583a7f6e7b7ba036e3c7d6292e2921f950d536c5\",\"sha256\":\"e6fdddc11174238d0e54424699301615a2ec14df85000a806c78f50d65ca1065\"}},{\"path\":\"native56_source.py\",\"pin\":{\"bytes\":31262,\"gitBlob\":\"7a0a3c5ca706cf485c16715a4169426786ece5fc\",\"sha256\":\"360e9c014b237495f363851008a1b2ab14cd08ca6302280e2642b735d57f14a8\"}},{\"path\":\"original-source-map.json\",\"pin\":{\"bytes\":369957,\"gitBlob\":\"1bb7c086f3d28a8e7c2aedee26656a2ba40b71b3\",\"sha256\":\"3552d6f65350c1eba2e9763c7f9a9daa64ada0335f64020ad585fff4a0e286e4\"}},{\"path\":\"osuser-packet.json\",\"pin\":{\"bytes\":37630,\"gitBlob\":\"ef82f7002839ca84a3e958e465fb3037b477e702\",\"sha256\":\"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5\"}},{\"path\":\"public-inputs.json\",\"pin\":{\"bytes\":2232148,\"gitBlob\":\"b55215fc297241f59584bda79b8faa07367fcaa8\",\"sha256\":\"88ebd14d75d25e17884f9a3c7ead3f05f2fcb73cf572b0e04e367f23591731b5\"}},{\"path\":\"retained-public-inputs.json\",\"pin\":{\"bytes\":1531070,\"gitBlob\":\"c73e6df109016feb36308aba87b7f3a06f7ccb5a\",\"sha256\":\"cddcffcdb4186a791a54a2f69a2c64affc6a888aa67a59c90591e071d787f004\"}},{\"path\":\"sdk-source-map.json\",\"pin\":{\"bytes\":166640,\"gitBlob\":\"c8ef22cd5cb1774a1ae4e7ffdcd933381afb3e95\",\"sha256\":\"9f3915e3d8d8c48dba82d518883126b5ecbdca6200ab0622ae10f8fcfa40442f\"}},{\"path\":\"shared-gnu-packet.json\",\"pin\":{\"bytes\":152926,\"gitBlob\":\"3ae427536cdb2de7d72bde27047cfb2973c958e3\",\"sha256\":\"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1\"}},{\"path\":\"source-map.json\",\"pin\":{\"bytes\":398558,\"gitBlob\":\"6a105138f1d6167b06f8bc6fc726205a059dbd98\",\"sha256\":\"42a84362fc5cbc9dac3ce4862c0df8d2774215a5835657d854e187ba927e0d16\"}}]")


HANDLES = [None] * 32
SCANNER = [None]
FD_FAILED = False
CLOSE_ERRORS = []
STOP = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
WRITE_FLAGS = os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
OPERATIONS = REQUESTED = RETURNED = WRITTEN = PEAK_HANDLES = RESERVED = 0
HOST_ADMITTED = False
ORIGINAL_BINDING = None
ANCHOR_FDS = {}
ANCHOR_ROWS = {}
DIRECTORY_FDS = {}
CREATED_FILES = {}
EFFECTS = [{"path": path, "kind": "directory", "state": "NOT_ATTEMPTED",
            "reservedBytes": 0, "allocatedBytes": 0}
           for path in DIRECTORIES]
EFFECTS += [{"path": path, "kind": "file", "state": "NOT_ATTEMPTED",
             "reservedBytes": 0, "allocatedBytes": 0}
            for path in sorted([row["path"] for row in FIXED_FILES] + list(DYNAMIC_FILES))]
EFFECT_BY_PATH = {row["path"]: row for row in EFFECTS}
LIMITS = {}
RESOURCE = {"observations": 0, "first": None, "last": None,
            "minimum": None, "source": "/proc/meminfo", "memoryPayloadBytes": 0}
NORMALIZATIONS = []
BUNDLE_PASSES = []
COMPILED = []
UMASK_BEFORE = None
FINALIZING = False
HEADER_RAW = None
HEADER = None

def need(ok, message):
    if not ok:
        raise RuntimeError("Native56 installer: " + message)

def check_time():
    global OPERATIONS, PEAK_HANDLES
    end = START + WORK_SECONDS + (FINAL_SECONDS if FINALIZING else 0)
    need(time.monotonic() < end, "one original absolute installation deadline")
    need(OPERATIONS < OPS_CAP, "prospective fixed installation operation bound")
    OPERATIONS += 1
    PEAK_HANDLES = max(PEAK_HANDLES, sum(row is not None for row in HANDLES) +
                      (SCANNER[0] is not None))
    need(not FD_FAILED, "sticky descriptor or scanner custody failure")

def alarm(number, frame):
    raise TimeoutError("Native56 installer absolute deadline or termination")

def whole_pin(raw):
    need(type(raw) is bytes, "whole exact byte string")
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")

def unique(pairs):
    value = {}
    for key, item in pairs:
        need(key not in value, "no duplicate JSON keys")
        value[key] = item
    return value

def parse_json(raw, maximum, final_lf=False):
    need(type(raw) is bytes and 0 < len(raw) <= maximum, "bounded whole JSON bytes")
    value = json.loads(raw, object_pairs_hook=unique,
        parse_constant=lambda x: (_ for _ in ()).throw(
            RuntimeError("Native56 installer: nonfinite JSON")))
    need(canonical(value) + (b"\n" if final_lf else b"") == raw,
         "one complete canonical ASCII JSON representation")
    return value

def metadata(value):
    need(type(value) is list and len(value) == 11 and
         all(type(x) is str and x.isascii() and x.isdecimal() and
             1 <= len(x) <= 30 and str(int(x)) == x for x in value),
         "eleven actual canonical decimal metadata fields")
    return list(value)

def pin(value, maximum):
    need(type(value) is dict and set(value) == {"gitBlob", "bytes", "sha256"} and
         type(value["bytes"]) is int and 0 < value["bytes"] <= maximum and
         type(value["gitBlob"]) is str and re.fullmatch("[0-9a-f]{40}", value["gitBlob"]) and
         type(value["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", value["sha256"]),
         "complete bounded whole pin")
    return dict(value)

def parse_argument():
    need(sys.argv[:1] == ["-c"] and len(sys.argv) == 2 and
         type(sys.argv[1]) is str and sys.argv[1].isascii(),
         "one actual isolated -c installation argument")
    raw = sys.argv[1].encode("ascii")
    value = parse_json(raw, BINDING_CAP)
    need(type(value) is dict and set(value) == {
        "schema", "originalTransfer", "ancestors", "source", "bundle", "dynamicFiles"} and
        value["schema"] == "pinkha-native56-controls-installation-binding-v1",
        "closed actual transfer/metadata installation binding")
    provenance = value["originalTransfer"]
    need(type(provenance) is dict and set(provenance) == {
        "sourceUpload", "bundleUpload", "metadataProvider", "metadataStdout", "rootQualification"},
        "five actual Root-qualified transfer originals")
    for row in provenance.values():
        pin(row, 64 * MIB)
    ancestors = value["ancestors"]
    need(type(ancestors) is list and len(ancestors) == len(ANCESTORS),
         "ten fixed actual ancestor observations")
    for path, row in zip(ANCESTORS, ancestors):
        need(type(row) is dict and set(row) == {"path", "metadata11"} and row["path"] == path,
             "exact ordered ancestor paths")
        meta = metadata(row["metadata11"])
        need(stat.S_ISDIR(int(meta[2])), "actual no-follow ancestor directory")
    by_path = {row["path"]: row["metadata11"] for row in ancestors}
    need(by_path["/"][:5] == ["2049", "2", "16877", "0", "0"] and
         by_path["/mnt/development"][:5] == ["2064", "2", "17917", "1001", "1002"],
         "unchanged physical ROOT and development anchors")
    for key, path, maximum in (("source", SOURCE_PATH, SOURCE_CAP),
                                ("bundle", BUNDLE_PATH, BUNDLE_CAP)):
        row = value[key]
        need(type(row) is dict and set(row) == {"path", "pin", "metadata11"} and
             row["path"] == path, "one exact original uploaded input")
        expected = pin(row["pin"], maximum)
        meta = metadata(row["metadata11"])
        need(meta[0] == "2049" and meta[3:7] == ["0", "0", "1", str(expected["bytes"])] and
             stat.S_ISREG(int(meta[2])) and stat.S_IMODE(int(meta[2])) in (0o600, 0o644),
             "actual root-owned single-link regular upload with admitted mode")
    dynamic = value["dynamicFiles"]
    need(type(dynamic) is list and len(dynamic) == 2 and
         [row.get("path") if type(row) is dict else None for row in dynamic] == list(DYNAMIC_FILES),
         "only the two genuine future prerequisite documents")
    for row in dynamic:
        need(type(row) is dict and set(row) == {"path", "pin"}, "closed dynamic document declaration")
        pin(row["pin"], FILE_CAP)
    return value, raw

def apply_limits():
    wanted = (("CPU", resource.RLIMIT_CPU, 30, 35),
              ("AS", resource.RLIMIT_AS, 256 * MIB, 256 * MIB),
              ("FSIZE", resource.RLIMIT_FSIZE, FILE_CAP, FILE_CAP),
              ("NOFILE", resource.RLIMIT_NOFILE, 32, 32),
              ("CORE", resource.RLIMIT_CORE, 0, 0))
    def finite_min(value, ceiling):
        need(type(value) is int and (value == resource.RLIM_INFINITY or value >= 0),
             "valid inherited resource limit")
        return ceiling if value == resource.RLIM_INFINITY else min(value, ceiling)
    for name, kind, soft, hard in wanted:
        before = resource.getrlimit(kind)
        applied_hard = finite_min(before[1], hard)
        applied = (min(finite_min(before[0], soft), applied_hard), applied_hard)
        LIMITS[name] = {"before": list(before), "requestedCeiling": [soft, hard],
                        "applied": list(applied)}
        resource.setrlimit(kind, applied)
        need(tuple(resource.getrlimit(kind)) == applied,
             "only inherited minima; no soft or hard resource limit is raised")

def full(s):
    return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]

def acquire(path, flags, dir_fd=None):
    check_time()
    need(not FD_FAILED, "sticky descriptor custody failure")
    index = next((i for i, row in enumerate(HANDLES) if row is None), None)
    need(index is not None, "fixed32 descriptor custody bound")
    row = [None, os.fsdecode(path), False]
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        HANDLES[index] = row
        try:
            fd = os.open(path, flags, dir_fd=dir_fd)
        except BaseException:
            HANDLES[index] = None
            raise
        row[0] = fd
        return fd
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def release(fd):
    global FD_FAILED
    index = next((i for i, row in enumerate(HANDLES)
                  if row is not None and row[0] == fd), None)
    need(index is not None and not HANDLES[index][2],
         "one owned close; never retry a retained uncertain descriptor")
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        row = HANDLES[index]
        row[2] = True
        try:
            os.close(fd)
            HANDLES[index] = None
        except BaseException as error:
            FD_FAILED = True
            CLOSE_ERRORS.append({"fd": fd, "path": row[1],
                                 "error": type(error).__name__ + ": " + str(error)[:200]})
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def close_scanner():
    global FD_FAILED
    row = SCANNER[0]
    need(row is not None and row[0] is not None and not row[2],
         "one owned scanner close; never retry uncertain scanner custody")
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        row[2] = True
        try:
            row[0].close()
            SCANNER[0] = None
        except BaseException as error:
            FD_FAILED = True
            CLOSE_ERRORS.append({"kind": "scanner", "path": row[1],
                                 "error": type(error).__name__ + ": " + str(error)[:200]})
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def exact_names(fd, path, expected):
    check_time()
    need(SCANNER[0] is None and len(expected) <= 78,
         "one bounded scanner over an exact declared directory")
    row = [None, path, False]
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        SCANNER[0] = row
        try:
            row[0] = os.scandir(fd)
        except BaseException:
            SCANNER[0] = None
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    observed = []
    try:
        for entry in row[0]:
            check_time()
            need(len(observed) < len(expected) and entry.name in expected,
                 "no extra or undeclared preparation member")
            observed.append(entry.name)
        need(sorted(observed) == sorted(expected), "complete exact preparation membership")
        return sorted(observed)
    finally:
        close_scanner()

def expected_members(files):
    result = {path: set() for path in DIRECTORIES}
    result["."].add("models")
    result["models"].update(("any", "sdk"))
    for row in files:
        parent, separator, name = row["path"].rpartition("/")
        if not separator:
            parent, name = ".", row["path"]
        need(parent in result and name not in result[parent],
             "one literal installed member per fixed directory")
        result[parent].add(name)
    need([len(result[x]) for x in DIRECTORIES] == [36, 3, 25, 17],
         "exact Native56 preparation directory cardinalities")
    return result

def custody():
    return {"fixedDescriptorSlots": len(HANDLES),
            "liveRecords": [{"fd": row[0], "path": row[1], "uncertain": row[2]}
                            for row in HANDLES if row is not None],
            "scanner": None if SCANNER[0] is None else {
                "path": SCANNER[0][1], "uncertain": SCANNER[0][2],
                "handleAcquired": SCANNER[0][0] is not None},
            "failed": FD_FAILED, "closeErrors": list(CLOSE_ERRORS),
            "allClosed": all(row is None for row in HANDLES) and SCANNER[0] is None,
            "peakRecords": PEAK_HANDLES}


def seen(fd):
    check_time()
    return full(os.fstat(fd))

def named(parent, name):
    check_time()
    return full(os.stat(name, dir_fd=parent, follow_symlinks=False))

def read_bytes(fd, request):
    global REQUESTED, RETURNED
    check_time()
    need(type(request) is int and 0 < request <= 65536 and
         REQUESTED + request <= READ_CAP, "prospective one lifetime payload/EOF read budget")
    REQUESTED += request
    raw = os.read(fd, request)
    RETURNED += len(raw)
    return raw

def open_bound_directory(path, expected):
    parent_path, separator, name = path.rpartition("/")
    if path == "/":
        parent, name = None, "/"
    else:
        parent_path = parent_path or "/"
        need(parent_path in ANCHOR_FDS, "fixed already-admitted parent descriptor")
        parent = ANCHOR_FDS[parent_path]
    before = named(parent, name)
    need(before == expected and stat.S_ISDIR(int(before[2])),
         "current exact bound no-follow directory before open")
    fd = acquire(name, FLAGS, dir_fd=parent)
    check_time()
    need(fd >= 3 and not os.get_inheritable(fd), "owned noninheritable directory descriptor")
    need(seen(fd) == before and named(parent, name) == before,
         "one actual named directory before/open/after")
    ANCHOR_FDS[path] = fd
    ANCHOR_ROWS[path] = before
    return fd

def input_metadata(row, fd=None):
    parent, name = ANCHOR_FDS[UPLOAD], row["path"].rsplit("/", 1)[1]
    actual = named(parent, name)
    need(actual == row["metadata11"], "uploaded input named full11 remains exact")
    if fd is not None:
        need(seen(fd) == actual, "same actual uploaded descriptor full11")
    return actual

def open_input(row):
    input_metadata(row)
    fd = acquire(row["path"].rsplit("/", 1)[1], FILE_FLAGS, dir_fd=ANCHOR_FDS[UPLOAD])
    check_time()
    need(fd >= 3 and not os.get_inheritable(fd), "one noninheritable readonly uploaded input")
    input_metadata(row, fd)
    return fd

def read_whole_input(row):
    fd = open_input(row)
    try:
        data = bytearray()
        while len(data) < row["pin"]["bytes"]:
            part = read_bytes(fd, min(65536, row["pin"]["bytes"] - len(data)))
            need(part, "no premature end of uploaded source")
            data.extend(part)
        need(read_bytes(fd, 1) == b"", "exact whole uploaded source EOF")
        raw = bytes(data)
        need(whole_pin(raw) == row["pin"], "whole uploaded source length/SHA/Git")
        input_metadata(row, fd)
        return raw
    finally:
        release(fd)

def memory_available():
    fd = acquire("/proc/meminfo", FILE_FLAGS)
    try:
        check_time()
        need(stat.S_ISREG(os.fstat(fd).st_mode), "fixed proc resource information file")
        raw = read_bytes(fd, 32768)
        need(raw and read_bytes(fd, 1) == b"", "bounded complete resource information")
        matches = re.findall(rb"(?m)^MemAvailable:[ \t]+([0-9]+)[ \t]+kB[ \t]*$", raw)
        need(len(matches) == 1, "one actual MemAvailable resource field")
        RESOURCE["memoryPayloadBytes"] += len(raw)
        return int(matches[0]) * 1024
    finally:
        release(fd)

def capacity(extra=0):
    check_time()
    root = os.fstatvfs(ANCHOR_FDS["/"])
    check_time()
    development = os.fstatvfs(ANCHOR_FDS["/mnt/development"])
    memory = memory_available()
    row = {"rootAvailableBytes": root.f_bavail * root.f_frsize,
           "developmentAvailableBytes": development.f_bavail * development.f_frsize,
           "memoryAvailableBytes": memory,
           "remainingAllocationReserveBytes": ALLOCATION_CAP - RESERVED + extra}
    need(type(extra) is int and 0 <= extra <= ALLOCATION_CAP and
         0 <= RESERVED <= ALLOCATION_CAP and
         row["rootAvailableBytes"] >= ROOT_FLOOR and
         row["developmentAvailableBytes"] >= DEV_FLOOR + row["remainingAllocationReserveBytes"] and
         memory >= MEMORY_FLOOR, "unchanged runtime initial floors plus explicit unspent installer reserve")
    RESOURCE["observations"] += 1
    if RESOURCE["first"] is None:
        RESOURCE["first"] = dict(row)
        RESOURCE["minimum"] = {key: row[key] for key in (
            "rootAvailableBytes", "developmentAvailableBytes", "memoryAvailableBytes")}
    RESOURCE["last"] = dict(row)
    for key in RESOURCE["minimum"]:
        RESOURCE["minimum"][key] = min(RESOURCE["minimum"][key], row[key])
    return row

def reserve_effect(path, payload):
    global RESERVED
    effect = EFFECT_BY_PATH[path]
    need(effect["state"] == "NOT_ATTEMPTED" and type(payload) is int and payload >= 0,
         "one fresh exclusive declared effect")
    reserve = ((payload + 4095) // 4096) * 4096 + NAMESPACE_ALLOWANCE
    need(RESERVED + reserve <= ALLOCATION_CAP, "unchanged finite installation allocation ceiling")
    capacity()
    effect["reservedBytes"] = reserve
    RESERVED += reserve
    return effect

def hashers(size):
    return hashlib.sha256(), hashlib.sha1(b"blob " + str(size).encode("ascii") + b"\0")

def hashed_pin(sha, git, size):
    return {"gitBlob": git.hexdigest(), "bytes": size, "sha256": sha.hexdigest()}

def stream_read(fd, request, stream):
    raw = read_bytes(fd, request)
    stream["bytes"] += len(raw)
    need(stream["bytes"] <= stream["expected"]["bytes"], "one exact bounded bundle stream")
    stream["sha"].update(raw)
    stream["git"].update(raw)
    return raw

def stream_exact(fd, size, stream):
    need(type(size) is int and 0 < size <= HEADER_CAP, "fixed small bundle prefix extent")
    data = bytearray()
    while len(data) < size:
        part = stream_read(fd, min(65536, size - len(data)), stream)
        need(part, "complete fixed bundle prefix")
        data.extend(part)
    return bytes(data)

def read_header(fd, stream, dynamic):
    need(stream_exact(fd, len(MAGIC), stream) == MAGIC, "fixed raw bundle magic")
    size_raw = stream_exact(fd, 9, stream)
    need(size_raw[8:] == b"\n" and re.fullmatch(rb"[0-9]{8}", size_raw[:8]),
         "eight decimal header bytes followed by one LF")
    size = int(size_raw[:8])
    need(0 < size <= HEADER_CAP and ("%08d" % size).encode("ascii") == size_raw[:8],
         "exact bounded canonical header length")
    raw = stream_exact(fd, size, stream)
    header = parse_json(raw, HEADER_CAP)
    need(type(header) is dict and set(header) == {"schema", "files", "payloadBytes"} and
         header["schema"] == "pinkha-native56-control-bundle-v1",
         "closed finite raw bundle header")
    expected = sorted(FIXED_FILES + dynamic, key=lambda row: row["path"])
    need(header["files"] == expected and len(expected) == 78 and
         len({row["path"] for row in expected}) == 78 and
         header["payloadBytes"] == sum(row["pin"]["bytes"] for row in expected) and
         type(header["payloadBytes"]) is int and
         len(MAGIC) + 9 + len(raw) + header["payloadBytes"] == stream["expected"]["bytes"],
         "all fixed76 and genuine2 pins, exact order and complete payload extent")
    return header, raw

def payload(fd, declaration, stream, retain):
    size = declaration["pin"]["bytes"]
    need(0 < size <= FILE_CAP, "per-file admitted payload ceiling")
    sha, git = hashers(size)
    data = bytearray() if retain else None
    count = 0
    while count < size:
        raw = stream_read(fd, min(65536, size - count), stream)
        need(raw, "complete declared file payload")
        count += len(raw)
        sha.update(raw)
        git.update(raw)
        if data is not None:
            data.extend(raw)
    need(hashed_pin(sha, git, count) == declaration["pin"],
         "whole per-file length/SHA256/Git before any corresponding write")
    return bytes(data) if data is not None else None

def finish_stream(fd, row, stream):
    need(stream["bytes"] == row["pin"]["bytes"] and read_bytes(fd, 1) == b"" and
         hashed_pin(stream["sha"], stream["git"], stream["bytes"]) == row["pin"],
         "whole exact bundle length/SHA/Git and EOF")
    input_metadata(row, fd)
    return {"pin": dict(row["pin"]), "bytes": stream["bytes"],
            "full11": list(row["metadata11"]), "completeEOF": True}

def new_stream(fd, row):
    input_metadata(row, fd)
    check_time()
    need(os.lseek(fd, 0, os.SEEK_SET) == 0, "same admitted bundle descriptor rewound exactly")
    sha, git = hashers(row["pin"]["bytes"])
    return {"expected": row["pin"], "bytes": 0, "sha": sha, "git": git}

def prerequisite_shape(retained, declarations):
    configuration = parse_json(retained["invocation.json"], FILE_CAP, final_lf=True)
    release_value = parse_json(retained["root-cache-release.json"], FILE_CAP, final_lf=True)
    need(type(configuration) is dict and set(configuration) == {
        "schema", "GNU8", "nativeSwiftInputs", "rootOwnershipRelease"} and
        configuration["schema"] == "pinkha-native56-runtime-prerequisites-v1" and
        type(configuration["GNU8"]) is dict and type(configuration["nativeSwiftInputs"]) is dict,
        "actual invocation document shape, without qualification of its prerequisites")
    need(configuration["rootOwnershipRelease"] == {
        "path": PREP + "/root-cache-release.json", "pin": declarations["root-cache-release.json"]},
        "the exact actual supplied Root-release document is referenced")
    need(type(release_value) is dict and set(release_value) == {
        "schema", "scope", "ownerSource", "sourceMaps", "cachePath", "cacheOwner5",
        "nativePrimarySHA256", "swiftPrimarySHA256", "rootOwnershipGranted",
        "standaloneRuntimeAcceptance"} and
        release_value["schema"] == "pinkha-native56-root-cache-ownership-release-v1" and
        release_value["scope"] == "one fixed native56 owner with all unchanged prerequisites" and
        release_value["ownerSource"] == declarations["native56_owner.py"] and
        release_value["cachePath"] == "/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127" and
        release_value["cacheOwner5"] == ["2064", "168240", "16832", "0", "0"] and
        release_value["rootOwnershipGranted"] is True and
        release_value["standaloneRuntimeAcceptance"] is False,
        "the genuine Root document retains its exact source/ownership grammar")
    for key in ("nativePrimarySHA256", "swiftPrimarySHA256"):
        need(type(release_value[key]) is str and re.fullmatch("[0-9a-f]{64}", release_value[key]),
             "explicit existing original prerequisite receipt hash")
    for name in ("native56_owner.py", "native56_entry.py"):
        check_time()
        compile(retained[name], PREP + "/" + name, "exec", dont_inherit=True, optimize=0)
        COMPILED.append({"path": name, "pin": dict(declarations[name]), "execution": False})
    return {"configuration": dict(declarations["invocation.json"]),
            "rootRelease": dict(declarations["root-cache-release.json"]),
            "shapeOnly": True, "runtimePrerequisitesNotValidated": True}


def require_absent(parent, name):
    check_time()
    try:
        os.stat(name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return
    raise RuntimeError("Native56 installer: exclusive destination already exists")

def directory_parent(path):
    if path == ".":
        return ANCHOR_FDS[PARENT], PREP.rsplit("/", 1)[1]
    parent, separator, name = path.rpartition("/")
    parent = parent if separator else "."
    need(parent in DIRECTORY_FDS and name not in ("", ".", ".."),
         "one exact installed directory parent")
    return DIRECTORY_FDS[parent], name

def normalize_new_directory(fd, parent, name, effect):
    before = seen(fd)
    need(before == named(parent, name) and before[0] == "2064" and before[3] == "0" and
         stat.S_ISDIR(int(before[2])) and stat.S_IMODE(int(before[2])) in (0o700, 0o2700),
         "only the newly exclusive directory is normalized")
    parent_meta = seen(parent)
    need(before[4] in ("0", parent_meta[4]),
         "only root's group or the actual inherited SGID-parent group before normalization")
    check_time()
    os.fchown(fd, 0, 0)
    check_time()
    os.fchmod(fd, 0o700)
    after = seen(fd)
    need(after[:2] == before[:2] and after[2:5] == ["16832", "0", "0"] and
         named(parent, name) == after,
         "same actual new inode, private root ownership after descriptor-bound normalization")
    effect["allocatedBytes"] = int(after[7]) * 512
    need(effect["allocatedBytes"] <= effect["reservedBytes"], "new directory's reserved allocation")
    NORMALIZATIONS.append({"path": effect["path"], "before": before, "after": after,
                           "sameNewInode": True, "existingParentModified": False})

def make_directory(path):
    parent, name = directory_parent(path)
    require_absent(parent, name)
    effect = reserve_effect(path, 0)
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        effect["state"] = "CREATE_ATTEMPTED"
        try:
            check_time()
            os.mkdir(name, 0o700, dir_fd=parent)
        except BaseException:
            effect["state"] = "CREATE_REFUSED_OR_UNCERTAIN"
            raise
        effect["state"] = "CREATED"
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    fd = acquire(name, FLAGS, dir_fd=parent)
    check_time()
    need(fd >= 3 and not os.get_inheritable(fd), "owned fresh noninheritable directory")
    normalize_new_directory(fd, parent, name, effect)
    DIRECTORY_FDS[path] = fd
    effect["state"] = "NORMALIZED"
    return fd

def new_file(parent, name, effect):
    check_time()
    need(not FD_FAILED, "sticky descriptor custody failure")
    index = next((i for i, row in enumerate(HANDLES) if row is None), None)
    need(index is not None, "fixed32 descriptor custody bound")
    row = [None, PREP + "/" + effect["path"], False]
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        HANDLES[index] = row
        effect["state"] = "CREATE_ATTEMPTED"
        try:
            fd = os.open(name, WRITE_FLAGS, 0o600, dir_fd=parent)
        except BaseException:
            HANDLES[index] = None
            effect["state"] = "CREATE_REFUSED_OR_UNCERTAIN"
            raise
        row[0] = fd
        effect["state"] = "CREATED"
        return fd
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def installed_parent(declaration):
    parent, separator, name = declaration["path"].rpartition("/")
    parent = parent if separator else "."
    need(parent in DIRECTORY_FDS and name not in ("", ".", "..") and "/" not in name,
         "one fixed file within the four installed directories")
    return DIRECTORY_FDS[parent], name

def file_owner(fd, parent, name, owner, size):
    meta = seen(fd)
    need(meta[:5] == owner and meta[2:7] == ["33152", "0", "0", "1", str(size)] and
         named(parent, name) == meta, "same single-link private installed inode and exact current size")
    return meta

def write_file(declaration, raw):
    global WRITTEN
    need(type(raw) is bytes and whole_pin(raw) == declaration["pin"],
         "complete second-pass file bytes verified before exclusive creation")
    parent, name = installed_parent(declaration)
    require_absent(parent, name)
    effect = reserve_effect(declaration["path"], len(raw))
    fd = new_file(parent, name, effect)
    try:
        check_time()
        need(fd >= 3 and not os.get_inheritable(fd), "owned noninheritable newly exclusive file")
        initial = seen(fd)
        need(initial == named(parent, name) and initial[0] == "2064" and
             initial[2:7] == ["33152", "0", "0", "1", "0"],
             "private root-owned empty file under the already normalized parent")
        owner = initial[:5]
        count = 0
        view = memoryview(raw)
        while count < len(raw):
            current = file_owner(fd, parent, name, owner, count)
            effect["allocatedBytes"] = int(current[7]) * 512
            need(effect["allocatedBytes"] <= effect["reservedBytes"],
                 "actual allocated file blocks stay within its original reservation")
            capacity(effect["reservedBytes"] - effect["allocatedBytes"])
            check_time()
            written = os.write(fd, view[count:count + 65536])
            need(type(written) is int and 0 < written <= min(65536, len(raw) - count),
                 "bounded positive complete write progress")
            count += written
            WRITTEN += written
        file_owner(fd, parent, name, owner, len(raw))
        check_time()
        os.fsync(fd)
        before = file_owner(fd, parent, name, owner, len(raw))
        effect["allocatedBytes"] = int(before[7]) * 512
        need(effect["allocatedBytes"] <= effect["reservedBytes"], "file final allocated charge")
        check_time()
        need(os.lseek(fd, 0, os.SEEK_SET) == 0, "whole installed readback from the same descriptor")
        sha, git = hashers(len(raw))
        read_count = 0
        while read_count < len(raw):
            part = read_bytes(fd, min(65536, len(raw) - read_count))
            need(part, "complete new file readback")
            read_count += len(part)
            sha.update(part)
            git.update(part)
        need(read_bytes(fd, 1) == b"" and
             hashed_pin(sha, git, read_count) == declaration["pin"],
             "whole new file readback length/SHA/Git and EOF")
        need(file_owner(fd, parent, name, owner, len(raw)) == before,
             "unchanged full11 through whole NOATIME readback")
        row = {"path": declaration["path"], "pin": dict(declaration["pin"]),
               "metadata11": before}
        CREATED_FILES[declaration["path"]] = row
        effect["state"] = "WHOLE_READBACK_VERIFIED"
        return row
    finally:
        release(fd)

def verify_ancestors():
    rows = []
    for path in ANCESTORS:
        fd = ANCHOR_FDS[path]
        current = seen(fd)
        if path == "/":
            parent, name = None, "/"
        else:
            parent_path, separator, name = path.rpartition("/")
            parent = ANCHOR_FDS[parent_path or "/"]
        need(named(parent, name) == current, "retained named ancestor and descriptor identity")
        before = ANCHOR_ROWS[path]
        if path == PARENT:
            need(current[:5] == before[:5] and current[8] == before[8] and
                 int(current[5]) == int(before[5]) + 1 and
                 all(int(current[i]) >= int(before[i]) for i in (6, 7, 9, 10)),
                 "only the explicit newly created child's parent transition, with unchanged owner/atime")
        else:
            need(current == before, "all non-mutated fixed ancestor full11 values remain exact")
        rows.append({"path": path, "before": list(before), "after": current})
    return rows

def verify_destination(files):
    members = expected_members(files)
    directories = {}
    for path in DIRECTORIES:
        fd = DIRECTORY_FDS[path]
        parent, name = directory_parent(path)
        before = seen(fd)
        need(before[0] == "2064" and before[2:5] == ["16832", "0", "0"] and
             named(parent, name) == before, "same private installed directory before final scan")
        check_time()
        os.fsync(fd)
        exact_names(fd, PREP if path == "." else PREP + "/" + path, members[path])
        need(seen(fd) == before and named(parent, name) == before,
             "unchanged final directory full11 and complete closed membership")
        directories[path] = before
        EFFECT_BY_PATH[path]["allocatedBytes"] = int(before[7]) * 512
        need(EFFECT_BY_PATH[path]["allocatedBytes"] <= EFFECT_BY_PATH[path]["reservedBytes"],
             "final directory allocation within its reservation")
        EFFECT_BY_PATH[path]["state"] = "WHOLE_MEMBERSHIP_VERIFIED"
    need(sorted(CREATED_FILES) == [row["path"] for row in files],
         "all and only the seventy-eight declared output files")
    for declaration in files:
        parent, name = installed_parent(declaration)
        need(named(parent, name) == CREATED_FILES[declaration["path"]]["metadata11"],
             "every whole-readback file retains its actual final full11")
    allocated = sum(row["allocatedBytes"] for row in EFFECTS)
    need(allocated <= RESERVED <= ALLOCATION_CAP and WRITTEN == sum(row["pin"]["bytes"] for row in files),
         "complete actual allocation and written-byte accounting")
    return directories, {path: len(members[path]) for path in DIRECTORIES}, allocated

def perform(binding, binding_raw):
    global HEADER, HEADER_RAW
    for row in binding["ancestors"]:
        open_bound_directory(row["path"], row["metadata11"])
    capacity()
    # No preparation effect has occurred before this whole source and whole
    # first bundle pass, including both dynamic original-document shapes.
    source_raw = read_whole_input(binding["source"])
    need(whole_pin(source_raw) == binding["source"]["pin"],
         "actual physical installer body; dispatch equality remains a Root original join")
    bundle_fd = open_input(binding["bundle"])
    first = new_stream(bundle_fd, binding["bundle"])
    header, header_raw = read_header(bundle_fd, first, binding["dynamicFiles"])
    HEADER, HEADER_RAW = header, header_raw
    declarations = {row["path"]: row["pin"] for row in header["files"]}
    retained = {}
    for declaration in header["files"]:
        keep = declaration["path"] in (
            "native56_owner.py", "native56_entry.py", "invocation.json", "root-cache-release.json")
        raw = payload(bundle_fd, declaration, first, keep)
        if keep:
            retained[declaration["path"]] = raw
    BUNDLE_PASSES.append(finish_stream(bundle_fd, binding["bundle"], first))
    shapes = prerequisite_shape(retained, declarations)
    retained.clear()
    require_absent(ANCHOR_FDS[PARENT], PREP.rsplit("/", 1)[1])
    need(all(row["state"] == "NOT_ATTEMPTED" for row in EFFECTS),
         "complete first pass before every installation effect")
    for path in DIRECTORIES:
        make_directory(path)
    second = new_stream(bundle_fd, binding["bundle"])
    second_header, second_raw = read_header(bundle_fd, second, binding["dynamicFiles"])
    need(second_raw == header_raw and second_header == header, "same whole bundle header on second pass")
    for declaration in header["files"]:
        raw = payload(bundle_fd, declaration, second, True)
        write_file(declaration, raw)
    BUNDLE_PASSES.append(finish_stream(bundle_fd, binding["bundle"], second))
    release(bundle_fd)
    directories, membership, allocated = verify_destination(header["files"])
    for key in ("source", "bundle"):
        input_metadata(binding[key])
    ancestors = verify_ancestors()
    capacity()
    return {
        "schema": "pinkha-native56-controls-installation-original-stdout-v1",
        "status": "INSTALLED_ORIGINAL_PROVIDER_QUALIFICATION_REQUIRED",
        "source": dict(binding["source"]["pin"]), "bundle": dict(binding["bundle"]["pin"]),
        "binding": whole_pin(binding_raw), "originalTransfer": binding["originalTransfer"],
        "preparation": PREP, "entryAncestors": [
            {"path": path, "owner5": list(ANCHOR_ROWS[path][:5])} for path in ENTRY_ANCESTORS],
        "ancestorTransitions": ancestors, "directories": directories,
        "files": [CREATED_FILES[row["path"]] for row in header["files"]],
        "fileCount": 78, "fixedSourceFiles": 76, "dynamicPrerequisiteFiles": 2,
        "directoryMembership": membership, "bundleHeader": whole_pin(header_raw),
        "bundlePasses": list(BUNDLE_PASSES), "completeFirstPassBeforeCreation": True,
        "wholeInstalledReadbacks": 78, "compileOnly": list(COMPILED),
        "prerequisiteDocuments": shapes, "newDirectoryNormalizations": list(NORMALIZATIONS),
        "effects": EFFECTS, "actualAllocatedBytes": allocated, "reservedAllocationBytes": RESERVED,
        "allocationCapBytes": ALLOCATION_CAP, "requestedReadBytes": REQUESTED,
        "returnedReadBytes": RETURNED, "writtenBytes": WRITTEN,
        "resourceObservations": RESOURCE, "resourceLimits": LIMITS,
        "initialUmask": UMASK_BEFORE, "retainedUmask": 0o077,
        "ownerExecutions": 0, "children": 0, "GoQueries": 0, "testEvents": 0,
        "sourceDispatchEqualityStillRequiresOriginalRootQualification": True,
        "runtimeAdmission": False, "partialOutputDeleted": False}

def cleanup():
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        if SCANNER[0] is not None and SCANNER[0][0] is not None and not SCANNER[0][2]:
            try:
                close_scanner()
            except BaseException:
                pass
        for row in reversed(HANDLES):
            if row is not None and row[0] is not None and not row[2]:
                try:
                    release(row[0])
                except BaseException:
                    pass
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def main():
    global HOST_ADMITTED, ORIGINAL_BINDING, UMASK_BEFORE, FINALIZING
    result = None
    failure = None
    try:
        need(os.getuid() == os.geteuid() == os.getgid() == os.getegid() == 0 and
             os.uname().nodename == "torah-social" and os.uname().machine == "aarch64",
             "the already authorized root Oracle host")
        need(sys.flags.isolated == 1 and sys.flags.optimize == 0 and
             sys.flags.dont_write_bytecode == 1 and sys.dont_write_bytecode,
             "isolated unoptimized no-bytecode installer")
        need(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0) and
             signal.getsignal(signal.SIGALRM) in (signal.SIG_DFL, signal.SIG_IGN) and
             not signal.pthread_sigmask(signal.SIG_BLOCK, []),
             "no inherited alarm or blocked signal state is displaced")
        HOST_ADMITTED = True
        binding, binding_raw = parse_argument()
        ORIGINAL_BINDING = binding
        for number in STOP:
            signal.signal(number, alarm)
        signal.setitimer(signal.ITIMER_REAL, max(0.000001, START + WORK_SECONDS - time.monotonic()))
        apply_limits()
        check_time()
        UMASK_BEFORE = os.umask(0o077)
        need(os.umask(0o077) == 0o077, "private installation umask retained")
        result = perform(binding, binding_raw)
        check_time()
    except BaseException as error:
        failure = error
    if not HOST_ADMITTED:
        raise failure
    FINALIZING = True
    remaining = START + WORK_SECONDS + FINAL_SECONDS - time.monotonic()
    if remaining > 0:
        signal.signal(signal.SIGALRM, alarm)
        signal.setitimer(signal.ITIMER_REAL, remaining)
    try:
        cleanup()
    except BaseException as error:
        if failure is None:
            failure = error
    closed = custody()
    if (not closed["allClosed"] or FD_FAILED or CLOSE_ERRORS) and failure is None:
        failure = RuntimeError("Native56 installer: retained uncertain or failed descriptor custody")
    if failure is None:
        need(result is not None, "one complete successful installation result")
        result["custody"] = closed
        result["elapsedSeconds"] = time.monotonic() - START
        result["operations"] = OPERATIONS
        code = 0
    else:
        result = {"schema": "pinkha-native56-controls-installation-original-stdout-v1",
                  "status": "FAIL_NATIVE56_INSTALLATION",
                  "error": {"type": type(failure).__name__, "message": str(failure)[:2048]},
                  "custody": closed, "effects": EFFECTS,
                  "wholeReadbackFiles": [CREATED_FILES[key] for key in sorted(CREATED_FILES)],
                  "newDirectoryNormalizations": list(NORMALIZATIONS),
                  "bundlePasses": list(BUNDLE_PASSES), "compileOnly": list(COMPILED),
                  "bindingSource": None if ORIGINAL_BINDING is None else ORIGINAL_BINDING["source"],
                  "resourceLimits": LIMITS, "resourceObservations": RESOURCE,
                  "requestedReadBytes": REQUESTED, "returnedReadBytes": RETURNED,
                  "writtenBytes": WRITTEN, "reservedAllocationBytes": RESERVED,
                  "operations": OPERATIONS, "elapsedSeconds": time.monotonic() - START,
                  "partialOutputDeleted": False, "runtimeAdmission": False}
        code = 1
    encoded = canonical(result) + b"\n"
    need(len(encoded) <= STDOUT_CAP, "complete original installer output under its fixed96KiB cap")
    need(time.monotonic() < START + WORK_SECONDS + FINAL_SECONDS,
         "absolute original installation final-output deadline")
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()
    need(time.monotonic() < START + WORK_SECONDS + FINAL_SECONDS,
         "original deadline through complete final output")
    signal.setitimer(signal.ITIMER_REAL, 0)
    return code

if __name__ == "__main__":
    raise SystemExit(main())
