import pathlib,json,hashlib,re,stat,datetime
E=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-docx-mixed-direction-original-source-peer-r1")
S=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-docx-mixed-direction-preclaim-r1/source-r1")
P=S.parent
BASELINE="2bd7197c74b19afb68b47ec727b9e4936ff3fdcf"
CANDIDATE="60f1fb67d2183060a2df6fe0b122d4d0c8c10c48"
DOCS="6e0e35d04ed37b006615b9e310ff6f3e81bb1c9d"
PARENT="9dea70bb8afa866e74859393967340e16698bf53"
LEAF="4b210a70e8c2a4b56bfe5585b6ffe17d9315e3e2"
PREFIX="docs/validation/20261209-next-docx-mixed-direction/"
reads={}
def meta(b):
 return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def stable(path):
 p=pathlib.Path(path);a=p.lstat()
 assert stat.S_ISREG(a.st_mode),(p,"not regular")
 assert a.st_size<=4*1024*1024,(p,"oversize")
 b=p.read_bytes();z=p.lstat()
 assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns),(p,"changed")
 assert len(b)==a.st_size
 row={"path":str(p),**meta(b)}
 if str(p) in reads:assert reads[str(p)]==row,(p,"cross-read changed")
 reads[str(p)]=row
 return b
def checked(row):
 b=stable(row["path"]);m=meta(b)
 for k in ["bytes","sha256","gitBlob"]:
  if k in row:assert m[k]==row[k],(row["path"],k,m[k],row[k])
 return b
entry=json.loads(stable(S/"docs/source-review-entry-r1.json"))
assert meta(stable(S/"docs/source-review-entry-r1.json"))["sha256"]=="59a30844155a16076d8e07f3b1131d35a720364026b9282e83f978120218667c"
conservation=json.loads(checked(entry["conservation"]))
inverse=json.loads(checked(entry["wholeInverse"]))
protected=[]
for row in conservation["protectedOriginals"]:
 b=checked(row);protected.append({"path":row["path"],**meta(b)})
assert len(protected)==26 and sum(r["bytes"] for r in protected)==2400165
publicPacket=json.loads(stable(E/"complete-fixed-public-git-bodies-r1.private.json"))
public=[]
for item in publicPacket:
 q=item["request"];r=item["response"]
 assert r.get("encoding","utf-8")=="utf-8",q
 b=r["content"].encode("utf-8")
 if q["ref"]==BASELINE:p=S/"baseline"/q["path"]
 elif q["ref"]==CANDIDATE:p=S/"candidate"/q["path"]
 elif q["ref"]==DOCS:
  assert q["path"].startswith(PREFIX)
  p=S/"docs"/q["path"][len(PREFIX):]
 elif q["ref"]==PARENT:p=P/"original"/q["path"]
 else:raise AssertionError(q)
 assert b==stable(p),(q,"full body mismatch")
 assert meta(b)["gitBlob"]==r["sha"],(q,"Git blob mismatch")
 public.append({**q,"localPath":str(p),**meta(b),"completeBodyEqual":True})
assert len(public)==15 and sum(r["bytes"] for r in public[:13])==316993
writerBefore=b'            if TorahAssociationDisplayFormatter.containsHebrew(text) { properties += "<w:rtl/><w:lang w:bidi=\\"he-IL\\"/>" }\n'
writerAfter=b'''            if TorahAssociationDisplayFormatter.containsHebrew(text) {
                // OOXML 17.3.2.30 excludes strong LTR text from this run
                // override. Keep native boundaries and let Unicode bidi resolve
                // mixed text; retain the original complex-script formatting.
                if text.range(of: #"\\p{Bidi_Class=L}"#, options: .regularExpression) == nil {
                    properties += "<w:rtl/>"
                }
                properties += "<w:lang w:bidi=\\"he-IL\\"/>"
            }
'''
assert len(inverse["chains"])==3
assert [len(c["operations"]) for c in inverse["chains"]]==[1,5,1]
assert inverse["chains"][0]["operations"][0]["before"].encode()==writerBefore
assert inverse["chains"][0]["operations"][0]["after"].encode()==writerAfter
chains=[]
for c in inverse["chains"]:
 candidate=checked(c["candidate"])
 original=b"" if c.get("originalAbsent") else checked(c["original"])
 value=original;operations=[]
 for op in c["operations"]:
  before,after=op["before"].encode(),op["after"].encode()
  assert meta(value)["bytes"]==op["inputBytes"] and meta(value)["sha256"]==op["inputSHA256"]
  if not before:
   assert not value and c.get("originalAbsent")
   value=after
  else:
   assert value.count(before)==1,(c["repoPath"],"ambiguous forward")
   value=value.replace(before,after,1)
  assert meta(value)["bytes"]==op["outputBytes"] and meta(value)["sha256"]==op["outputSHA256"]
  operations.append({"before":meta(before),"after":meta(after),"result":meta(value)})
 assert value==candidate
 for op in reversed(c["operations"]):
  before,after=op["before"].encode(),op["after"].encode()
  assert value.count(after)==1,(c["repoPath"],"ambiguous reverse")
  value=value.replace(after,before,1)
 assert value==original
 chains.append({"repoPath":c["repoPath"],"original":meta(original),"candidate":meta(candidate),"operations":operations,"wholeForwardEqual":True,"wholeReverseEqual":True})
scope=entry["scope"]
w=checked(entry["candidate"])
wb=checked(entry["baseline"])
assert wb==checked(inverse["chains"][0]["original"])
assert wb.count(writerBefore)==1 and w==wb.replace(writerBefore,writerAfter,1)
# A whole-file inverse establishes every byte outside the exact original run block.
runStart=b"        func run(_ text: String, styles: PinkhaAuthoringInlineStyle,"
nextStart=b"        private func levels(numbered: Bool)"
i,j=wb.index(runStart),wb.index(nextStart)
ic,jc=w.index(runStart),w.index(nextStart)
assert wb[:i]==w[:ic] and wb[j:]==w[jc:]
assert b"<w:rtl" not in w[w.index(b"    private static var styles:"):]
for p in scope[1:]:assert stable(S/"baseline"/p)==stable(S/"candidate"/p)
old=checked(inverse["chains"][1]["original"])
current=checked(inverse["chains"][1]["candidate"])
new=checked(inverse["chains"][2]["candidate"])
def methods(b):
 t=b.decode()
 found=list(re.finditer(r"(?ms)^    func (test\w+)\([^\n]*.*?^    }\n",t))
 out={m.group(1):m.group(0).encode() for m in found}
 assert len(out)==len(found)
 return out
om,cm,nm=methods(old),methods(current),methods(new)
assert len(om)==len(cm)==10 and len(nm)==9
assert om.keys()==cm.keys()
changed=[n for n in om if om[n]!=cm[n]]
assert changed==["testEveryOriginalInlineTraitCombinationRetainsPresenceColorAndCompleteText","testCombinedHebrewFormattingKeepsUnicodeTabsLineBreaksAndExactRGB"],changed
fixtureMethods=[{"name":n,"original":meta(om[n]),"current":meta(cm[n]),"equal":om[n]==cm[n]} for n in om]
assert len([r for r in fixtureMethods if r["equal"]])==8
assert len(re.findall(rb"\bXCTAssert\w*\s*\(",old))==len(re.findall(rb"\bXCTAssert\w*\s*\(",current))==93
assert b"for mask in 0..<32" in current and b"XCTAssertEqual(paragraphs.count, 128)" in current
assert b"@testable import PinkhaKit" in new and b"PinkhaDOCXExport.parts(" in new
assert b"let count = 512" in new and b'path != "word/document.xml"' in new
callout=next(r for r in protected if r["path"].startswith(str(P/"original")) and r["path"].endswith("PinkhaDOCXCalloutExportTests.swift"))
assert callout["sha256"]=="df2142dc7090c5fadab40a7fe1d3fd94e273cbc3602cd1eda70535dcb2e17057"
formatter=next(r for r in protected if r["path"].endswith("TorahAssociationDisplayFormatter.swift"))
f=stable(formatter["path"])
assert b"value.unicodeScalars.contains { (0x0590...0x05FF).contains(Int($0.value)) }" in f
schemaRow=next(r for r in protected if r["path"].endswith("official-wordprocessingml-schema.json"))
schema=json.loads(stable(schemaRow["path"]))
runType=next(t for t in schema["Types"] if t.get("Name")=="w:CT_RPr/w:rPr" and t.get("ClassName")=="RunProperties")
schemaNames=[c["Name"].split("/")[-1] for c in runType["Children"]]
assert schemaNames.index("w:rtl")<schemaNames.index("w:lang")
authority=json.loads(stable(E/"fresh-original-peer-authority-and-inputs-r1.private.json"))
def api(x):return json.loads(x["content"]) if isinstance(x.get("content"),str) else x
graphs=authority["graphs"]
expected={"baseline":(BASELINE,PARENT,sorted(scope[1:])),"candidate":(CANDIDATE,BASELINE,[scope[0]]),"docs":(DOCS,CANDIDATE,sorted([r["path"] for r in public if r["ref"]==DOCS]))}
graphProof=[]
for label,(sha,parent,paths) in expected.items():
 a=api(graphs[label]);assert a["sha"]==sha and [r["sha"] for r in a["parents"]]==[parent]
 assert sorted(r["filename"] for r in a["files"])==sorted(paths)
 graphProof.append({"label":label,"sha":sha,"parent":parent,"files":[{"path":r["filename"],"status":r["status"]} for r in a["files"]]})
leaf=api(authority["gitLeaf"]);assert leaf["sha"]==LEAF and [r["sha"] for r in leaf["parents"]]==[DOCS]
assert len(leaf["files"])==1 and leaf["files"][0]["status"]=="added" and "readback" in leaf["files"][0]["filename"]
assert api(graphs["branch"])["object"]["sha"]==LEAF
result={"schema":"pinkha.engine.independent.original-docx-mixed-direction-mechanical/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"sourceOnly":True,
 "allChecksPassed":True,"Native":False,"SwiftExecuted":False,"runtimeTestsExecuted":0,
 "fixedPublicBodies":public,"fixedPublicBodyCount":len(public),"fixedPublicBytes":sum(r["bytes"] for r in public),
 "producerThirteenBodies":13,"producerThirteenBytes":sum(r["bytes"] for r in public[:13]),
 "wholeChains":chains,"protectedOriginals":protected,"protectedOriginalCount":len(protected),"protectedOriginalBytes":sum(r["bytes"] for r in protected),
 "existingFixtureMethods":fixtureMethods,"eightOriginalMethodsExact":True,"existingAssertions93ExactCount":True,
 "newMethods":[{"name":n,**meta(b)} for n,b in nm.items()],"fixtureBaselineCandidateExact":True,
 "allWriterBytesOutsideRunExact":True,"onlyOneRunPropertyBlockChanged":True,
 "originalCalloutGolden":callout,"originalHebrewClassifier":formatter,
 "officialSchema":{**schemaRow,"runPropertySequence":schemaNames},
 "normalCommitGraph":graphProof,"leaf":LEAF,"currentBranchEqual":True,
 "fullStableReads":list(reads.values()),"fullStableReadCount":len(reads),
 "limits":["Source bytes and identities checked only; no Swift build, runtime test, Word rendering, performance measurement, App, capture, PDF or device qualification."]}
data=(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
target=E/"independent-whole-original-source-mechanical-r1.json"
with target.open("xb") as f:f.write(data)
print(json.dumps({"resultPath":str(target),**meta(data),"publicBodies":len(public),"publicBytes":sum(r["bytes"] for r in public),"protected":len(protected),"stableReads":len(reads),"sourceOnly":True,"allChecksPassed":True}))
