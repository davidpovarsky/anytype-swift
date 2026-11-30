#!/usr/bin/env python3
"""Fixed Native56 entry, with genuine installation metadata supplied separately.

Invoke this exact body with isolated Python -I -B -c and one canonical JSON
argument. Root must independently bind that argument to the successful original
installer and this exact entry body. No self pin, future inode, prerequisite
success or old runtime acceptance is fabricated here. The fixed physical entry
is read with O_NOATIME; it is not rewritten to embed its own installation receipt.
"""
import sys
sys.dont_write_bytecode = True
import base64
import fcntl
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
ENTRY_PATH = PREP + "/native56_entry.py"
OWNER_PATH = PREP + "/native56_owner.py"
ANCESTORS = ("/", "/mnt", "/mnt/development", "/mnt/development/projects",
             "/mnt/development/projects/evidence")
DIRECTORIES = (".", "models", "models/any", "models/sdk")
DYNAMIC_FILES = ("invocation.json", "native56_entry.py", "root-cache-release.json")
MAIN_SECONDS, FINAL_SECONDS = 900, 90
SETUP_SECONDS, FAILURE_SECONDS = 10, 5
BINDING_CAP, ENTRY_FILE_CAP, CONTROL_FILE_CAP = 65536, 131072, 8 * MIB
READ_CAP, OPS_CAP, STDOUT_CAP = 16 * MIB, 8192, 96 * 1024
FIXED_FILES = json.loads("[{\"path\":\"metadata-controller.py\",\"pin\":{\"gitBlob\":\"414321c9d11dbbdc47edf64b8d0edfdb32eeae88\",\"bytes\":56178,\"sha256\":\"2841aad13d6aa736a38c5e7d3b98a0284de020ca39de1fd2535acdbd588dc015\"}},{\"path\":\"metadata-packet.json\",\"pin\":{\"gitBlob\":\"bfe9b60edd9a0e97d907f3ec721b248318488b07\",\"bytes\":2090781,\"sha256\":\"06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a\"}},{\"path\":\"metadata-qualification.json\",\"pin\":{\"gitBlob\":\"6ea1e2cf905b74d073972fe012d430d451fa95c1\",\"bytes\":148221,\"sha256\":\"a38f7afe701dd477f71da9f1a4f2a4f469bbac6e9a025c2ab4a838c57355de76\"}},{\"path\":\"models/any/model.json.part000.txt\",\"pin\":{\"gitBlob\":\"58f057e38bb8a77aa27d632f06f88b19caa47372\",\"bytes\":262144,\"sha256\":\"b024700133122a1a3133ec4b80a5e9aa6c1e4f8e065c0011b04b5f18af72c21e\"}},{\"path\":\"models/any/model.json.part001.txt\",\"pin\":{\"gitBlob\":\"f505a8a5b746f50db7f6c3838708ed13ee830848\",\"bytes\":262144,\"sha256\":\"e01cc73a0c0dde2efc1e292017f6dcb2db9cea8e85d8f5a31b3b749bc16d6d57\"}},{\"path\":\"models/any/model.json.part002.txt\",\"pin\":{\"gitBlob\":\"578ae75772d181ebb0d9b49a9d918d20276ff58c\",\"bytes\":262144,\"sha256\":\"5797c7efbe2865966f0be112e856ea287ee57596bab9600696ae9bb686b49be0\"}},{\"path\":\"models/any/model.json.part003.txt\",\"pin\":{\"gitBlob\":\"0fbd4df9abd33c028ce719c928440b2daea0af91\",\"bytes\":262144,\"sha256\":\"6b144241de2621462e655940524d31ab95535549500d31aacbd956bf9f1cbfaf\"}},{\"path\":\"models/any/model.json.part004.txt\",\"pin\":{\"gitBlob\":\"07f33b61fb1340bec630d0c84772c3ea967a1da4\",\"bytes\":262144,\"sha256\":\"929ede33a19c9b593db4ed296eab23179759e56d35f554956a0c2e9c22625975\"}},{\"path\":\"models/any/model.json.part005.txt\",\"pin\":{\"gitBlob\":\"745254f830e23b0ed6bbe00943f756435a094d54\",\"bytes\":262144,\"sha256\":\"c5f36f086ccdc8ab16fef980461bf92421a762d876d233ab14e7411d310d2646\"}},{\"path\":\"models/any/model.json.part006.txt\",\"pin\":{\"gitBlob\":\"0eed96740fbc9260d8a01bdaceba11dac1706904\",\"bytes\":262144,\"sha256\":\"52eb9810aae872aaa7e3c29633c2d49531b9ac2845214c8a01f9759e7017e233\"}},{\"path\":\"models/any/model.json.part007.txt\",\"pin\":{\"gitBlob\":\"e1802b8ca3e13525638a1a06c87c18acc50490e4\",\"bytes\":262144,\"sha256\":\"dc8dd141ab5325c9cc70b90f1e4c95767669944739345633a72ed3c01a25c0f1\"}},{\"path\":\"models/any/model.json.part008.txt\",\"pin\":{\"gitBlob\":\"f57d8a4bb2fff5aefb9ebf62808b68afadca3b14\",\"bytes\":262144,\"sha256\":\"5823ed970c9f90585b433f233c1085f4a71edd9a8a4a5a6688891db940f07869\"}},{\"path\":\"models/any/model.json.part009.txt\",\"pin\":{\"gitBlob\":\"bea2b980631d86343a295a2f20764a6f1199dc39\",\"bytes\":262144,\"sha256\":\"d6b380a46606b19abbd0da784359bee09abab6b5bbe7454ce8a3ff8ad3ac1d74\"}},{\"path\":\"models/any/model.json.part010.txt\",\"pin\":{\"gitBlob\":\"d82593b274919c294a11b921a92f1106c462bea1\",\"bytes\":262144,\"sha256\":\"0dc167b46022f8ed58df4ea35efaae733cf1428f2e287c60af8aea8031366140\"}},{\"path\":\"models/any/model.json.part011.txt\",\"pin\":{\"gitBlob\":\"a3c9934bbe7833f246824e49af7081db0913b908\",\"bytes\":262144,\"sha256\":\"87a800ac2030cb0fc3c43d2c2e2f662142c39036ff891a5682bf9372270ae1fd\"}},{\"path\":\"models/any/model.json.part012.txt\",\"pin\":{\"gitBlob\":\"46c4b26a25b35078b76079543ae9a663e88222e7\",\"bytes\":262144,\"sha256\":\"536d37bff3f17e074e8f4986c6b8698dfbd0938786955adbc71e432757e9568a\"}},{\"path\":\"models/any/model.json.part013.txt\",\"pin\":{\"gitBlob\":\"9862d34af7a0fad6d12909421bf42edf4f58b524\",\"bytes\":262144,\"sha256\":\"2ba68ffae1f85c3345ffcee1aad07b2591c504f7628364b581141bcff0698666\"}},{\"path\":\"models/any/model.json.part014.txt\",\"pin\":{\"gitBlob\":\"b92417c072328af757a4d9402526ba9e7edeb852\",\"bytes\":262144,\"sha256\":\"726f264d7e6557fb796f5d9147e5ca971ead72a3fa536fc90db7fb73b6aeebc6\"}},{\"path\":\"models/any/model.json.part015.txt\",\"pin\":{\"gitBlob\":\"6e66eb2b3f3e4a88323fc0f13558b0af62b32f91\",\"bytes\":262144,\"sha256\":\"dbb338480fd5d46034fb395ce74d228330824cd81200922068621c17c429b210\"}},{\"path\":\"models/any/model.json.part016.txt\",\"pin\":{\"gitBlob\":\"20168d1b2ad8946d458fbd56f57a0df8cc4a43d5\",\"bytes\":262144,\"sha256\":\"da38a2aa0e44f00ac2d65182bf4edce70f67721439b72c80e786cda1285e0d39\"}},{\"path\":\"models/any/model.json.part017.txt\",\"pin\":{\"gitBlob\":\"51b0a51014155eb92af580e857bb23dc1716a227\",\"bytes\":262144,\"sha256\":\"14b8c4a2f097861f5f834bf7e82d73a8925bac6ef38b1f5f47b7ad3e7417b61a\"}},{\"path\":\"models/any/model.json.part018.txt\",\"pin\":{\"gitBlob\":\"8e4a640f7254bc6024eabfcb34d73ee874847732\",\"bytes\":262144,\"sha256\":\"a14169866a94c456d329f27491133c83a0b225150dde822f001f9ca1483066a2\"}},{\"path\":\"models/any/model.json.part019.txt\",\"pin\":{\"gitBlob\":\"24747049331d39b09dfdfb2034ad7042f96305dc\",\"bytes\":262144,\"sha256\":\"dff749e7360acb490ce4e3e2384aa2e28b823f3fc53978e92f26eea62e058a9b\"}},{\"path\":\"models/any/model.json.part020.txt\",\"pin\":{\"gitBlob\":\"d36befab3028935f05448d45a8b05bd78d24475e\",\"bytes\":262144,\"sha256\":\"af5edfc52c4196654001d8a8dabebe98b8bb2acfc86727e2cdca6727c66909b7\"}},{\"path\":\"models/any/model.json.part021.txt\",\"pin\":{\"gitBlob\":\"ac704df69e19576d0b533c14c3093cb800d05199\",\"bytes\":262144,\"sha256\":\"57f21f9793d200004b7210dda481803a484e5fa4aebbee37352066ea01fe9f04\"}},{\"path\":\"models/any/model.json.part022.txt\",\"pin\":{\"gitBlob\":\"bc4f4d936fe195616d423290751207f05e078d7d\",\"bytes\":262144,\"sha256\":\"123330247f8464beaefa3616cf0236234e49ae35bc1eca7df92d9049f45e622d\"}},{\"path\":\"models/any/model.json.part023.txt\",\"pin\":{\"gitBlob\":\"624212374b28ed6a72d8c767f4a03aa2b4f94984\",\"bytes\":262144,\"sha256\":\"0aa31b92d9d9527ea447152f6c2000be37e8a641b1cfd4b0f8440396655a17f3\"}},{\"path\":\"models/any/model.json.part024.txt\",\"pin\":{\"gitBlob\":\"3a6c065238a720ae449273756f8438cc9b673614\",\"bytes\":187521,\"sha256\":\"722fd6e022744134f9c5ce03abd9518e6082c53569f9dcd4aa654453aacfafcd\"}},{\"path\":\"models/manifest.json\",\"pin\":{\"gitBlob\":\"212e0110490687a47401c2b389b49827e166eb3c\",\"bytes\":43988,\"sha256\":\"f1a6f35179920c876c9112b8e14ab1ca6099beedeb72d9c041959411623cfca8\"}},{\"path\":\"models/sdk/model.json.part000.txt\",\"pin\":{\"gitBlob\":\"d1385ef2ff3b0ec4e9c77ee817d64318ca4b4777\",\"bytes\":262144,\"sha256\":\"40433ae09966c41671f8e9a6093a6c8a314bff84bc45a2c8585f729698b7e343\"}},{\"path\":\"models/sdk/model.json.part001.txt\",\"pin\":{\"gitBlob\":\"0db058fbcece220988fdc74a8ade21032aa7a03a\",\"bytes\":262144,\"sha256\":\"4692ad41dfcdd54044a1de7eb445424c33d7615680f9631395f032bf13e5ed78\"}},{\"path\":\"models/sdk/model.json.part002.txt\",\"pin\":{\"gitBlob\":\"8bc93c326e2bc3e7c2a35b02af52bb42cb6907e6\",\"bytes\":262144,\"sha256\":\"cc5e9af2f4008133ede3bd14e769f681bf4996ac3799748bf3be7321b2af4ecb\"}},{\"path\":\"models/sdk/model.json.part003.txt\",\"pin\":{\"gitBlob\":\"5d5f7eb6fea0583cf3071d3e94c4ec2d502fe1ae\",\"bytes\":262144,\"sha256\":\"b95afd3dbd890ab75374b4fdc67a467910fdb0b320895dbfc22d9e676c6e2cc9\"}},{\"path\":\"models/sdk/model.json.part004.txt\",\"pin\":{\"gitBlob\":\"59d91572a5100005dcc1036391fda2a613881f12\",\"bytes\":262144,\"sha256\":\"55cd901eaaadfc0647bba37db1a037095d81c90344cee81a952cd53af3a87076\"}},{\"path\":\"models/sdk/model.json.part005.txt\",\"pin\":{\"gitBlob\":\"7cefa173b50983f4b6e5fc8a6e9bb6e00e6b5bd7\",\"bytes\":262144,\"sha256\":\"51e213f2fc764f6747450f272168ac5c36d2f538fa3605f99ecff12df98e830b\"}},{\"path\":\"models/sdk/model.json.part006.txt\",\"pin\":{\"gitBlob\":\"27834b364e01abaa9f38a3ea95dcc618da507f46\",\"bytes\":262144,\"sha256\":\"68a51fd85d23240e2b634512cc0d1d1886a028b5de964019eabf644dc95807c8\"}},{\"path\":\"models/sdk/model.json.part007.txt\",\"pin\":{\"gitBlob\":\"89022e43ed5ce2c164d554472fd827f10f7bff77\",\"bytes\":262144,\"sha256\":\"4662291b58dda64957228d42c6d0d3219c910706bb9607681c08a0eb9ec6f544\"}},{\"path\":\"models/sdk/model.json.part008.txt\",\"pin\":{\"gitBlob\":\"d0271837d3a806180d8fee7f11419c11726896bb\",\"bytes\":262144,\"sha256\":\"f797179cb4980e56806e95de768ec558e268d9ca131387b7a024b3dc186d19a6\"}},{\"path\":\"models/sdk/model.json.part009.txt\",\"pin\":{\"gitBlob\":\"5f7adef40558ea78017671c185c8d188274aac2c\",\"bytes\":262144,\"sha256\":\"1d9eab44f6dd40118107f4f26533d45955adebac0893618068dca2cd1c50d30c\"}},{\"path\":\"models/sdk/model.json.part010.txt\",\"pin\":{\"gitBlob\":\"92f3f354692414ad616a47a14379ea9a702a8a37\",\"bytes\":262144,\"sha256\":\"fc46fc5a8a884538dbe54f249804a07870942f87c7247ef6b34b328a2ca22680\"}},{\"path\":\"models/sdk/model.json.part011.txt\",\"pin\":{\"gitBlob\":\"6df9154a003b29cce95b8d91701f28d3d223ca35\",\"bytes\":262144,\"sha256\":\"5f5c3337aa346ec64177b497c9e41a12cabb2bb8f497dba99b3b26b8565bf4fc\"}},{\"path\":\"models/sdk/model.json.part012.txt\",\"pin\":{\"gitBlob\":\"03d3f3976449f2e52d4cdb2ea086852ffa4b43bf\",\"bytes\":262144,\"sha256\":\"0935d311833ca7428bab7bb616545b53bf24723f2f0c797c106bb17aae9adbb8\"}},{\"path\":\"models/sdk/model.json.part013.txt\",\"pin\":{\"gitBlob\":\"86f74813aceede64db49c5d60753421cd47bca19\",\"bytes\":262144,\"sha256\":\"dc52c63ff8c143d31a9fb1dd7f39cae4b4fae8c7a357dcbbbec44495b62a24e2\"}},{\"path\":\"models/sdk/model.json.part014.txt\",\"pin\":{\"gitBlob\":\"4b05a1e8ca2346a7ea124f1ae28d8eeadb4a6ca1\",\"bytes\":262144,\"sha256\":\"e7b1e73b30c088cb0583f49b3ec70ef76b1dcde4d5908e6244d16f1fa13753c5\"}},{\"path\":\"models/sdk/model.json.part015.txt\",\"pin\":{\"gitBlob\":\"a0610dcc0e7244c29e0ae57eeecbfb9e296a2cf9\",\"bytes\":262144,\"sha256\":\"a6e37b183945c3b66357b308333b757b8eb2810ff3813b353e8f57abcc1fdf3e\"}},{\"path\":\"models/sdk/model.json.part016.txt\",\"pin\":{\"gitBlob\":\"ea51a91f8e0d6ceaef8c3ffd51be4d1d24e8e292\",\"bytes\":101091,\"sha256\":\"bdeac4fe3b56dbc817ed7926feb6d7ab92839ec7102ab3428b78f56204c8b85b\"}},{\"path\":\"native56_build_audit.py\",\"pin\":{\"gitBlob\":\"5ca53715507868540f9f4f97d9388c500e3b2f21\",\"bytes\":69815,\"sha256\":\"a47258c21eb4f5cbcb7f17357dc731dfe82287de0016eb7a689c8ff80a6c71c5\"}},{\"path\":\"native56_current_cgo.py\",\"pin\":{\"gitBlob\":\"f73de7ad29756611947ce63a0df9276279c3a302\",\"bytes\":62102,\"sha256\":\"1c81f572a0489707b90449020030221c6232d945b31466f0d2e081f6f2d01a2c\"}},{\"path\":\"native56_event_ledger.py\",\"pin\":{\"gitBlob\":\"5898454b195e54d1a73135677de641c4704c1a61\",\"bytes\":33604,\"sha256\":\"9ad5add0c8db650dcd1a592740f154b45bc5c00a086577f17f29d14f31756edb\"}},{\"path\":\"native56_f9.py\",\"pin\":{\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"bytes\":9527,\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"}},{\"path\":\"native56_generated_main.py\",\"pin\":{\"gitBlob\":\"576cc4f51f599af56c7450a877fc40454aca6272\",\"bytes\":25558,\"sha256\":\"090db43cc43c136ba9b31b1011ecebdae6cffc9253e526ada6448467fd383251\"}},{\"path\":\"native56_gnu8_observation.py\",\"pin\":{\"gitBlob\":\"5dd382c5e3fe755847babc5703f64d70ed2c068a\",\"bytes\":82285,\"sha256\":\"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816\"}},{\"path\":\"native56_loopback_only.py\",\"pin\":{\"gitBlob\":\"f85bdf2f1166488a48a21e61bf50193a51ee87fe\",\"bytes\":36759,\"sha256\":\"771781166fa9a4be787043f5452f0fdb76db373211e6eb521c76fefb28bf590a\"}},{\"path\":\"native56_loopback_qualifier.py\",\"pin\":{\"gitBlob\":\"ad37c552bd711fbfc875c3ba21a2aabbfe6c5f04\",\"bytes\":37568,\"sha256\":\"d12dd6be1f0f62d975d42f91747599c7a91054ea311070d368b35285761052d6\"}},{\"path\":\"native56_models.py\",\"pin\":{\"gitBlob\":\"bbfd6168f044d865e7150718ee08b86d91f118f2\",\"bytes\":58639,\"sha256\":\"272a5a237ca99a22d3812f46b5dfdb51c7a00f02b5098d94934b776e1d458ca3\"}},{\"path\":\"native56_mount_view.py\",\"pin\":{\"gitBlob\":\"3fc57379e74400127a243f55227a1e3d042be5c5\",\"bytes\":55860,\"sha256\":\"2ccc54d6b26d95dbeb8fe265b4544f151fc845ae3929f3e731fe90ad1a646cdc\"}},{\"path\":\"native56_osuser_adapter.py\",\"pin\":{\"gitBlob\":\"cdd1e50ab95cf149c22fba26b8d8e9be105aae68\",\"bytes\":26531,\"sha256\":\"ff76f97d68f531237fa985af6cb53f27444a3349ffefe3a68e08dbd1ce0b2adf\"}},{\"path\":\"native56_osuser_collector.py\",\"pin\":{\"gitBlob\":\"6e56d8a4824b84cb8947411c0e11b9009b629ee2\",\"bytes\":10378,\"sha256\":\"6d36bc2e8b917adcfbc3dde8e6f33767b2eec3670fd14206e3d66969000a8cfe\"}},{\"path\":\"native56_osuser_feeder.py\",\"pin\":{\"gitBlob\":\"71326fa243acd53e4dd8da0581ccc97291874156\",\"bytes\":120867,\"sha256\":\"d900323c1a914c3a26c661f225e66b8f1b3febfbbeb96698a0243209f62dfa00\"}},{\"path\":\"native56_osuser_inputs.py\",\"pin\":{\"gitBlob\":\"d0e742898fc575de135ae0edd3b05938f90b3ee7\",\"bytes\":40147,\"sha256\":\"5f8c3b0cf000e8598977dd3b4350540d83162f3d2b89e038585ed4186fa1769e\"}},{\"path\":\"native56_osuser_original_qualifier.py\",\"pin\":{\"gitBlob\":\"a387c98b75c732a0f119aaf37544a4664f0b0964\",\"bytes\":50550,\"sha256\":\"973fb0deec6b09cf8826a2fc7cff9d22c4d5f0655da20fcdeac519457eff01e9\"}},{\"path\":\"native56_owned_files.py\",\"pin\":{\"gitBlob\":\"730cd446001354d6d202081e190e79c2aef2961d\",\"bytes\":28409,\"sha256\":\"802e9ade666ff8e4659dae83d023ab09f7b28b72c81833ae227b519bb7fb0789\"}},{\"path\":\"native56_owner.py\",\"pin\":{\"gitBlob\":\"13f37cf2e2ac07836f83b76b5a063e5c6a342b7d\",\"bytes\":110213,\"sha256\":\"3695f97694a697a62f33db1cd5a47778e06f29310e7304eb7c41aa0a9b89df96\"}},{\"path\":\"native56_public_inputs.py\",\"pin\":{\"gitBlob\":\"68958fc92225f3a15a65c68042abbff8ae6c601e\",\"bytes\":60503,\"sha256\":\"ceeadaccff68bcde7d6ceeab1808a21046ffb9f0c45948de2e2f211e19e54567\"}},{\"path\":\"native56_release.py\",\"pin\":{\"gitBlob\":\"0bf7b2b14ee4a2816a08d79848511602793a328f\",\"bytes\":29068,\"sha256\":\"c57d37febde29593f0bf0c6e2d262c8309fa71cfcb7c286b3c971e9c32ad5855\"}},{\"path\":\"native56_resources.py\",\"pin\":{\"gitBlob\":\"448c8e9c85a91b7527c7cfa01dd07ac5831524d1\",\"bytes\":64566,\"sha256\":\"c5f4356d2427b662464f88d1cf97404dae451d09ec6ee040b25b07f314146edb\"}},{\"path\":\"native56_sequence.py\",\"pin\":{\"gitBlob\":\"583a7f6e7b7ba036e3c7d6292e2921f950d536c5\",\"bytes\":33490,\"sha256\":\"e6fdddc11174238d0e54424699301615a2ec14df85000a806c78f50d65ca1065\"}},{\"path\":\"native56_source.py\",\"pin\":{\"gitBlob\":\"7a0a3c5ca706cf485c16715a4169426786ece5fc\",\"bytes\":31262,\"sha256\":\"360e9c014b237495f363851008a1b2ab14cd08ca6302280e2642b735d57f14a8\"}},{\"path\":\"original-source-map.json\",\"pin\":{\"gitBlob\":\"1bb7c086f3d28a8e7c2aedee26656a2ba40b71b3\",\"bytes\":369957,\"sha256\":\"3552d6f65350c1eba2e9763c7f9a9daa64ada0335f64020ad585fff4a0e286e4\"}},{\"path\":\"osuser-packet.json\",\"pin\":{\"gitBlob\":\"ef82f7002839ca84a3e958e465fb3037b477e702\",\"bytes\":37630,\"sha256\":\"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5\"}},{\"path\":\"public-inputs.json\",\"pin\":{\"gitBlob\":\"b55215fc297241f59584bda79b8faa07367fcaa8\",\"bytes\":2232148,\"sha256\":\"88ebd14d75d25e17884f9a3c7ead3f05f2fcb73cf572b0e04e367f23591731b5\"}},{\"path\":\"retained-public-inputs.json\",\"pin\":{\"gitBlob\":\"c73e6df109016feb36308aba87b7f3a06f7ccb5a\",\"bytes\":1531070,\"sha256\":\"cddcffcdb4186a791a54a2f69a2c64affc6a888aa67a59c90591e071d787f004\"}},{\"path\":\"sdk-source-map.json\",\"pin\":{\"gitBlob\":\"c8ef22cd5cb1774a1ae4e7ffdcd933381afb3e95\",\"bytes\":166640,\"sha256\":\"9f3915e3d8d8c48dba82d518883126b5ecbdca6200ab0622ae10f8fcfa40442f\"}},{\"path\":\"shared-gnu-packet.json\",\"pin\":{\"gitBlob\":\"3ae427536cdb2de7d72bde27047cfb2973c958e3\",\"bytes\":152926,\"sha256\":\"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1\"}},{\"path\":\"source-map.json\",\"pin\":{\"gitBlob\":\"6a105138f1d6167b06f8bc6fc726205a059dbd98\",\"bytes\":398558,\"sha256\":\"42a84362fc5cbc9dac3ce4862c0df8d2774215a5835657d854e187ba927e0d16\"}}]")
HANDLES = [None] * 32
SCANNER = [None]
FD_FAILED = False
CLOSE_ERRORS = []
STOP = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
OPERATIONS = REQUESTED = RETURNED = PEAK_HANDLES = 0
LIMITS_BEFORE = {}
LIMITS_TEMPORARY = {}
LIMITS_HANDOFF = {}
LIMITS_RESTORED = {}
HANDLERS_BEFORE = {}
UMASK_BEFORE = None
ACTUAL = None
ENTRY_REPORT = None
OWNER_CALLED = False
HOST_STATE_ADMITTED = False

def need(ok, message):
    if not ok:
        raise RuntimeError("Native56 installed entry: " + message)

def check_time():
    global OPERATIONS, PEAK_HANDLES
    need(time.monotonic() < START + SETUP_SECONDS, "one ten-second pre-execution deadline")
    need(OPERATIONS < OPS_CAP, "prospective fixed entry operation bound")
    OPERATIONS += 1
    PEAK_HANDLES = max(PEAK_HANDLES, sum(row is not None for row in HANDLES) +
                      (SCANNER[0] is not None))
    need(not FD_FAILED, "sticky descriptor or scanner custody failure")

def alarm(number, frame):
    raise TimeoutError("Native56 installed entry setup deadline")

def whole_pin(raw):
    need(type(raw) is bytes, "whole exact byte string")
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def plain(value, depth=0):
    need(depth <= 32, "bounded original entry JSON depth")
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is float:
        need(math.isfinite(value), "finite original entry timing")
        return value
    if type(value) in (tuple, list):
        need(len(value) <= 1024, "bounded original entry list")
        return [plain(item, depth + 1) for item in value]
    need(type(value) is dict and len(value) <= 1024 and
         all(type(key) is str for key in value), "bounded string-keyed original entry object")
    return {key: plain(item, depth + 1) for key, item in value.items()}

def canonical(value):
    return json.dumps(plain(value), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")

def unique(pairs):
    value = {}
    for key, item in pairs:
        need(key not in value, "no duplicate JSON keys")
        value[key] = item
    return value

def metadata_identity(value):
    need(type(value) is list and len(value) == 11 and
         all(type(x) is str and x.isascii() and x.isdecimal() and
             1 <= len(x) <= 30 and str(int(x)) == x for x in value),
         "eleven actual canonical decimal metadata fields")
    return list(value)

def pin(value, maximum=CONTROL_FILE_CAP):
    need(type(value) is dict and set(value) == {"gitBlob", "bytes", "sha256"} and
         type(value["bytes"]) is int and 0 < value["bytes"] <= maximum and
         type(value["gitBlob"]) is str and re.fullmatch("[0-9a-f]{40}", value["gitBlob"]) and
         type(value["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", value["sha256"]),
         "complete bounded whole pin")
    return dict(value)

def parse_argument():
    need(sys.argv[:1] == ["-c"] and len(sys.argv) == 2 and
         type(sys.argv[1]) is str and sys.argv[1].isascii() and
         0 < len(sys.argv[1]) <= BINDING_CAP, "one bounded canonical actual-installation argument")
    raw = sys.argv[1].encode("ascii")
    value = json.loads(raw, object_pairs_hook=unique,
        parse_constant=lambda x: (_ for _ in ()).throw(
            RuntimeError("Native56 installed entry: nonfinite JSON")))
    need(canonical(value) == raw, "exact canonical installation argument, without trailing bytes")
    need(type(value) is dict and set(value) == {
        "schema", "originalInstallation", "ancestors", "directories", "files"} and
        value["schema"] == "pinkha-native56-genuine-installation-entry-binding-v1",
        "closed actual installation binding")
    authority = value["originalInstallation"]
    need(type(authority) is dict and set(authority) == {
        "installerSource", "originalProvider", "originalStdout", "rootQualification"},
        "exact original installer provenance pins, externally qualified by Root")
    for key in authority:
        pin(authority[key], 64 * MIB)
    ancestors = value["ancestors"]
    need(type(ancestors) is list and len(ancestors) == len(ANCESTORS),
         "five fixed physical ancestor owners")
    for path, row in zip(ANCESTORS, ancestors):
        need(type(row) is dict and set(row) == {"path", "owner5"} and row["path"] == path and
             type(row["owner5"]) is list and len(row["owner5"]) == 5 and
             all(type(x) is str and x.isascii() and x.isdecimal() and
                 1 <= len(x) <= 30 and str(int(x)) == x for x in row["owner5"]),
             "actual named ancestor owner, no guessed inode")
        need(stat.S_ISDIR(int(row["owner5"][2])), "ancestor is a physical directory")
    need(ancestors[0]["owner5"] == ["2049", "2", "16877", "0", "0"] and
         ancestors[2]["owner5"] == ["2064", "2", "17917", "1001", "1002"],
         "unchanged physical ROOT and development anchors")
    directories = value["directories"]
    need(type(directories) is dict and set(directories) == set(DIRECTORIES),
         "exact four installed directories, including preparation")
    for row in directories.values():
        checked = metadata_identity(row)
        need(checked[0] == "2064" and checked[2:5] == ["16832", "0", "0"],
             "actual private root-owned development directory")
    files = value["files"]
    need(type(files) is list and len(files) == 78, "exact seventy-eight installed file rows")
    expected = {row["path"]: row["pin"] for row in FIXED_FILES}
    need(len(expected) == 75 and sum(row["bytes"] for row in expected.values()) == 19080170,
         "frozen complete seventy-five static source/data declarations")
    need([row.get("path") if type(row) is dict else None for row in files] ==
         sorted(list(expected) + list(DYNAMIC_FILES)), "closed sorted complete installation names")
    for row in files:
        need(type(row) is dict and set(row) == {"path", "pin", "metadata11"},
             "one closed whole-pin/physical file row")
        maximum = ENTRY_FILE_CAP if row["path"] == "native56_entry.py" else CONTROL_FILE_CAP
        declared = pin(row["pin"], maximum)
        if row["path"] in expected:
            need(declared == expected[row["path"]], "unchanged frozen owner/control/data/model pin")
        actual = metadata_identity(row["metadata11"])
        need(actual[0] == "2064" and
             actual[2:7] == ["33152", "0", "0", "1", str(declared["bytes"])],
             "actual single-link private installed file with exact length")
    return value, raw

def limit_pair(pair):
    need(type(pair) in (tuple, list) and len(pair) == 2 and
         all(type(x) is int and (x == resource.RLIM_INFINITY or x >= 0) for x in pair),
         "actual inherited resource pair")
    return tuple(pair)

def apply_temporary_limits():
    wanted = (("CPU", resource.RLIMIT_CPU, 10),
              ("AS", resource.RLIMIT_AS, 256 * MIB),
              ("FSIZE", resource.RLIMIT_FSIZE, 0),
              ("NOFILE", resource.RLIMIT_NOFILE, 32),
              ("CORE", resource.RLIMIT_CORE, 0))
    for name, kind, ceiling in wanted:
        before = limit_pair(resource.getrlimit(kind))
        LIMITS_BEFORE[name] = list(before)
        temporary = (ceiling if before[0] == resource.RLIM_INFINITY else min(before[0], ceiling),
                     before[1])
        # CORE is only lowered; its original higher limit is never restored.
        handoff = (0, 0) if name == "CORE" else before
        if name == "CORE":
            temporary = (0, 0)
        LIMITS_HANDOFF[name] = list(handoff)
        LIMITS_TEMPORARY[name] = list(temporary)
        resource.setrlimit(kind, temporary)
        need(limit_pair(resource.getrlimit(kind)) == temporary,
             "exact temporary soft limit; inherited hard limit is never raised")

def restore_handoff_limits():
    for name, kind in (("CPU", resource.RLIMIT_CPU), ("AS", resource.RLIMIT_AS),
                       ("FSIZE", resource.RLIMIT_FSIZE), ("NOFILE", resource.RLIMIT_NOFILE),
                       ("CORE", resource.RLIMIT_CORE)):
        need(name in LIMITS_TEMPORARY and
             list(limit_pair(resource.getrlimit(kind))) == LIMITS_TEMPORARY[name],
             "same explicitly temporary pair before restoration")
        target = tuple(LIMITS_HANDOFF[name])
        resource.setrlimit(kind, target)
        need(limit_pair(resource.getrlimit(kind)) == target,
             "exact original inherited pair restored, except permanently zero CORE")
        LIMITS_RESTORED[name] = list(target)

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

def open_directory(parent, name, expected, exact):
    check_time()
    before = os.stat(name, dir_fd=parent, follow_symlinks=False)
    need(stat.S_ISDIR(before.st_mode) and
         (full(before) == expected if exact else full(before)[:5] == expected),
         "current no-follow physical directory binding")
    fd = acquire(name, FLAGS, dir_fd=parent)
    check_time()
    need(fd >= 3 and not os.get_inheritable(fd) and
         full(os.fstat(fd)) == full(before) and
         full(os.stat(name, dir_fd=parent, follow_symlinks=False)) == full(before),
         "same named directory before/open/after with a noninheritable descriptor")
    return fd

def locate(row, directory_fds):
    path = row["path"]
    parent, separator, name = path.rpartition("/")
    if not separator:
        parent, name = ".", path
    need(parent in directory_fds and name and "/" not in name and name not in (".", ".."),
         "fixed installed name within the four closed directories")
    return directory_fds[parent], name

def file_metadata(row, directory_fds):
    check_time()
    fd, name = locate(row, directory_fds)
    actual = os.stat(name, dir_fd=fd, follow_symlinks=False)
    need(full(actual) == row["metadata11"] and stat.S_ISREG(actual.st_mode) and
         actual.st_nlink == 1 and stat.S_IMODE(actual.st_mode) == 0o600 and
         actual.st_uid == actual.st_gid == 0, "actual installed full11 and private regular type")
    return full(actual)

def whole_file(row, directory_fds):
    global REQUESTED, RETURNED
    file_metadata(row, directory_fds)
    parent, name = locate(row, directory_fds)
    fd = acquire(name, FILE_FLAGS, dir_fd=parent)
    try:
        check_time()
        need(fd >= 3 and not os.get_inheritable(fd) and
             full(os.fstat(fd)) == row["metadata11"], "same whole-read installed descriptor")
        data = bytearray()
        while True:
            check_time()
            request = min(65536, row["pin"]["bytes"] + 1 - len(data))
            need(request > 0 and REQUESTED + request <= READ_CAP,
                 "prospective entry read/EOF accounting under one cumulative bound")
            REQUESTED += request
            part = os.read(fd, request)
            RETURNED += len(part)
            if not part:
                break
            data.extend(part)
            need(len(data) <= row["pin"]["bytes"], "exact declared payload ceiling")
        raw = bytes(data)
        need(whole_pin(raw) == row["pin"], "complete installed bytes/SHA256/Git identity")
        check_time()
        need(full(os.fstat(fd)) == row["metadata11"] and
             full(os.stat(name, dir_fd=parent, follow_symlinks=False)) == row["metadata11"],
             "whole-read current physical full11 remains exact")
        return raw
    finally:
        release(fd)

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

def current_installation(binding):
    links = []
    root = acquire("/", FLAGS)
    check_time()
    need(root >= 3 and not os.get_inheritable(root) and
         full(os.fstat(root))[:5] == binding["ancestors"][0]["owner5"] and
         full(os.lstat("/"))[:5] == binding["ancestors"][0]["owner5"],
         "actual anchored ROOT descriptor and name")
    previous_fd = root
    for row in binding["ancestors"][1:]:
        name = row["path"].rsplit("/", 1)[1]
        fd = open_directory(previous_fd, name, row["owner5"], False)
        links.append((previous_fd, name, fd, row["owner5"], False))
        previous_fd = fd
    prep_name = PREP.rsplit("/", 1)[1]
    prep = open_directory(previous_fd, prep_name, binding["directories"]["."], True)
    links.append((previous_fd, prep_name, prep, binding["directories"]["."], True))
    directory_fds = {".": prep}
    for path in ("models", "models/any", "models/sdk"):
        parent, separator, name = path.rpartition("/")
        if not separator:
            parent, name = ".", path
        fd = open_directory(directory_fds[parent], name, binding["directories"][path], True)
        directory_fds[path] = fd
        links.append((directory_fds[parent], name, fd, binding["directories"][path], True))
    members = expected_members(binding["files"])
    for path in DIRECTORIES:
        exact_names(directory_fds[path], path, members[path])
    for row in binding["files"]:
        file_metadata(row, directory_fds)
    by_name = {row["path"]: row for row in binding["files"]}
    raw = {}
    for name in ("native56_entry.py", "native56_owner.py", "invocation.json"):
        raw[name] = whole_file(by_name[name], directory_fds)
    # The original Root dispatch must independently join its exact -c body to
    # by_name["native56_entry.py"]["pin"]. A self-reported pin is not that proof.
    need(len(raw["native56_entry.py"]) <= ENTRY_FILE_CAP and
         len(raw["native56_owner.py"]) == 110213, "fixed whole entry/owner source bounds")
    owner_code = compile(raw["native56_owner.py"], OWNER_PATH, "exec",
                         dont_inherit=True, optimize=0)
    check_time()
    for row in binding["files"]:
        file_metadata(row, directory_fds)
    for path in DIRECTORIES:
        exact_names(directory_fds[path], path, members[path])
        check_time()
        need(full(os.fstat(directory_fds[path])) == binding["directories"][path],
             "final complete private directory identity")
    for parent, name, fd, expected, exact in links:
        check_time()
        opened, named = full(os.fstat(fd)), full(os.stat(name, dir_fd=parent, follow_symlinks=False))
        need((opened == expected and named == expected) if exact else
             (opened[:5] == expected and named[:5] == expected),
             "final actual descriptor/name ancestry; shared parents retain owner5 policy")
    check_time()
    need(full(os.fstat(root))[:5] == binding["ancestors"][0]["owner5"] and
         full(os.lstat("/"))[:5] == binding["ancestors"][0]["owner5"],
         "final physical ROOT name and descriptor")
    os.fchdir(prep)
    check_time()
    return owner_code, by_name, members

def cleanup_entry():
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


def setup():
    global ACTUAL, ENTRY_REPORT, UMASK_BEFORE, HOST_STATE_ADMITTED
    need(os.getuid() == os.geteuid() == os.getgid() == os.getegid() == 0 and
         os.uname().nodename == "torah-social" and os.uname().machine == "aarch64",
         "the already authorized root Oracle host")
    need(sys.flags.isolated == 1 and sys.flags.optimize == 0 and
         sys.flags.dont_write_bytecode == 1 and sys.dont_write_bytecode,
         "isolated unoptimized no-bytecode entry")
    need(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0) and
         signal.getsignal(signal.SIGALRM) in (signal.SIG_DFL, signal.SIG_IGN) and
         not signal.pthread_sigmask(signal.SIG_BLOCK, []),
         "no inherited alarm or blocked signal state is displaced")
    HOST_STATE_ADMITTED = True
    binding, binding_raw = parse_argument()
    ACTUAL = binding
    apply_temporary_limits()
    for number in STOP:
        HANDLERS_BEFORE[number] = signal.getsignal(number)
        signal.signal(number, alarm)
    signal.setitimer(signal.ITIMER_REAL, max(0.000001, START + SETUP_SECONDS - time.monotonic()))
    check_time()
    UMASK_BEFORE = os.umask(0o077)
    owner_code, by_name, members = current_installation(binding)
    actual_entry = {
        "schema": "pinkha-native56-installed-entry-binding-v1",
        "preparationMetadata11": list(binding["directories"]["."]),
        "owner": {"path": OWNER_PATH, "pin": dict(by_name["native56_owner.py"]["pin"]),
                  "metadata11": list(by_name["native56_owner.py"]["metadata11"])},
        "entry": {"path": ENTRY_PATH, "pin": dict(by_name["native56_entry.py"]["pin"]),
                  "metadata11": list(by_name["native56_entry.py"]["metadata11"])},
        "configuration": {"path": PREP + "/invocation.json",
                          "pin": dict(by_name["invocation.json"]["pin"]),
                          "metadata11": list(by_name["invocation.json"]["metadata11"])},
        "beganMonotonic": START,
        "mainDeadline": START + MAIN_SECONDS}
    ENTRY_REPORT = {
        "schema": "pinkha-native56-installed-entry-admission-v1",
        "binding": whole_pin(binding_raw),
        "originalInstallation": plain(binding["originalInstallation"]),
        "actualOwnerBinding": plain(actual_entry),
        "currentCompleteFileMetadataProjection": whole_pin(canonical(binding["files"])),
        "currentCompleteDirectoryMetadataProjection": whole_pin(canonical(binding["directories"])),
        "allSeventyEightInstalledFileMetadataExact": True,
        "directoryMembership": {key: len(members[key]) for key in DIRECTORIES},
        "wholeFilesRead": ["native56_entry.py", "native56_owner.py", "invocation.json"],
        "wholeReadBytes": RETURNED, "prospectivelyRequestedReadBytes": REQUESTED,
        "fixedFileDeclarations": 75,
        "otherSeventyFiveFilesAreMetadataOnlyInThisEntry": True,
        "ownerAndIndependentModelReadersStillRequireTheirOwnWholeReads": True,
        "inheritedUmask": UMASK_BEFORE, "establishedUmask": 0o077,
        "initialPID": os.getpid(), "initialPPID": os.getppid(),
        "ownerSourceCompileOnly": True,
        "originalDispatchBodyPinMustIndependentlyEqualPhysicalEntryPin": True,
        "noStandaloneNativeOrPrerequisiteAcceptance": True}
    return owner_code, actual_entry

def finish_setup(error):
    # Cleanup does not depend on the failed work guard. No ambiguous close is
    # retried. The one owned alarm remains armed until bounded cleanup completes.
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        try:
            cleanup_entry()
        except BaseException as current:
            if error is None:
                error = current
        if HANDLERS_BEFORE:
            signal.setitimer(signal.ITIMER_REAL, 0)
            pending = signal.sigpending()
            if signal.SIGALRM in pending:
                # This single wait cannot block: our alarm is already pending
                # and remains blocked in this one-threaded entry.
                need(signal.sigwait({signal.SIGALRM}) == signal.SIGALRM,
                     "consume only the already-pending owned alarm")
                if error is None:
                    error = TimeoutError("Native56 entry alarm expired during cleanup")
            if (pending & {signal.SIGTERM, signal.SIGINT}) and error is None:
                error = RuntimeError("Native56 entry received a pending termination signal")
            for number, handler in HANDLERS_BEFORE.items():
                signal.signal(number, handler)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    if error is None:
        try:
            check_time()
            need(custody()["allClosed"] and not FD_FAILED and not CLOSE_ERRORS,
                 "all original entry descriptors/scanner positively closed before owner execution")
            restore_handoff_limits()
            need(os.umask(0o077) == 0o077, "entry retains its already established private umask")
            need(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0) and
                 signal.getsignal(signal.SIGALRM) in (signal.SIG_DFL, signal.SIG_IGN) and
                 not signal.pthread_sigmask(signal.SIG_BLOCK, []),
                 "unchanged owner receives no raising alarm and no blocked signals")
            check_time()
        except BaseException as current:
            error = current
    return error

def failure_output(error, phase):
    # Refusal of the initial host/signal premises must not overwrite an
    # unowned inherited alarm merely to emit a more detailed failure frame.
    if not HOST_STATE_ADMITTED:
        raise error
    value = {"schema": "pinkha-native56-installed-entry-original-stdout-v1",
             "status": "FAIL_INSTALLED_ENTRY", "phase": phase,
             "error": {"type": type(error).__name__, "message": str(error)[:2048]},
             "ownerCalled": OWNER_CALLED, "custody": custody(),
             "limitsBefore": LIMITS_BEFORE, "limitsTemporary": LIMITS_TEMPORARY,
             "limitsHandoffTarget": LIMITS_HANDOFF, "limitsRestored": LIMITS_RESTORED,
             "currentEntryAdmission": ENTRY_REPORT,
             "originalInstallation": None if ACTUAL is None else ACTUAL["originalInstallation"],
             "runtimeAcceptance": False}
    encoded = canonical(value) + b"\n"
    need(len(encoded) <= 32 * 1024, "bounded original entry failure output")
    # A failure never reaches the owner. This self-only alarm bounds the final
    # failure write; it is not a new work allowance or a successful setup claim.
    remaining = START + SETUP_SECONDS + FAILURE_SECONDS - time.monotonic()
    need(remaining > 0, "absolute entry failure-output deadline")
    signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, remaining)
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()
    need(time.monotonic() < START + SETUP_SECONDS + FAILURE_SECONDS,
         "entry failure output finished before its absolute bound")
    signal.setitimer(signal.ITIMER_REAL, 0)
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    return 1

def main():
    global OWNER_CALLED
    owner_code = actual_entry = None
    error = None
    try:
        owner_code, actual_entry = setup()
    except BaseException as current:
        error = current
    try:
        error = finish_setup(error)
    except BaseException as current:
        error = current if error is None else error
    if error is not None:
        return failure_output(error, "INSTALLATION_ADMISSION")
    need(owner_code is not None and type(actual_entry) is dict and not OWNER_CALLED,
         "one whole verified owner code object and actual installation binding")
    ENTRY_REPORT.update(
        custody=custody(), limitsBefore=plain(LIMITS_BEFORE),
        limitsTemporary=plain(LIMITS_TEMPORARY), limitsRestored=plain(LIMITS_RESTORED),
        setupElapsedSeconds=time.monotonic() - START,
        originalMainDeadline=START + MAIN_SECONDS,
        originalFinalDeadline=START + MAIN_SECONDS + FINAL_SECONDS)
    need(len(canonical(ENTRY_REPORT)) <= 16 * 1024, "complete bounded entry admission receipt")
    scope = {"__name__": "_native56_installed_owner", "__file__": OWNER_PATH,
             "__builtins__": __builtins__}
    sys.argv = [OWNER_PATH]
    OWNER_CALLED = True
    exec(owner_code, scope)
    # The owner's __main__ branch is excluded. This exact public function is
    # called once; it owns every physical prerequisite, child and final close.
    code, owner_result = scope["run_installed_owner"](actual_entry)
    need(type(code) is int and code in (0, 1) and type(owner_result) is dict and
         owner_result.get("schema") == "pinkha-native56-owner-last-stdout-v1",
         "unchanged reviewed owner return API")
    owner_raw = canonical(owner_result) + b"\n"
    need(len(owner_raw) <= 96 * 1024, "unchanged complete owner stdout bound")
    need(os.getpid() == ENTRY_REPORT["initialPID"], "one original Python PID throughout the handoff")
    value = {"schema": "pinkha-native56-installed-entry-original-stdout-v1",
             "status": ("OWNER_RETURNED_ORIGINAL_PROVIDER_QUALIFICATION_REQUIRED"
                        if code == 0 else "OWNER_REPORTED_FAILURE"),
             "entry": ENTRY_REPORT,
             "ownerReturn": {"pin": whole_pin(owner_raw),
                             "canonicalJSONWithLFBase64": base64.b64encode(owner_raw).decode("ascii"),
                             "ownerMainWasInvoked": False},
             "ownerExitCode": code, "samePIDAfterOwner": os.getpid(),
             "ownerReturnedAtMonotonic": time.monotonic(),
             "standaloneRuntimeAcceptance": False}
    encoded = canonical(value) + b"\n"
    need(len(encoded) <= STDOUT_CAP, "bounded complete installed-entry original stdout")
    end = START + (MAIN_SECONDS + FINAL_SECONDS if code == 0 else 1050)
    need(time.monotonic() < end, "unchanged success final deadline or failure-only outer ceiling")
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()
    need(time.monotonic() < end, "original deadline through complete final output")
    return code

if __name__ == "__main__":
    raise SystemExit(main())
