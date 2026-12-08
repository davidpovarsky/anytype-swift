from pathlib import Path
import json,hashlib,re
E=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-docx-original-property-order-read-r1/source-r1")
entry=json.loads((E/"source-review-entry-r1.json").read_text())
def full(m):
 b=Path(m["path"]).read_bytes()
 assert len(b)==m["bytes"] and hashlib.sha256(b).hexdigest()==m["sha256"],m["path"]
 return b.decode()
inv=json.loads(full(entry["writerWholeInverse"]))
old=full(inv["baseline"]);new=full(inv["candidate"])
w=old
for op in inv["operations"]:
 assert w.count(op["old"])==1
 w=w.replace(op["old"],op["new"],1)
assert w==new
w=new
for op in reversed(inv["operations"]):
 assert w.count(op["new"])==1
 w=w.replace(op["new"],op["old"],1)
assert w==old
g=json.loads(full(entry["goldenWholeInverse"]));a=json.loads(full(entry["goldenAuthority"]))
assert g["operation"]["old"]==a["exactOperation"]["old"] and g["operation"]["new"]==a["exactOperation"]["new"]
go=full(g["original"]);gb=full(g["baseline"]);gc=full(g["candidate"]);op=g["operation"]
assert go.count(op["old"])==1 and gc.count(op["new"])==1
assert go.replace(op["old"],op["new"],1)==gc==gb
assert gc.replace(op["new"],op["old"],1)==go
assert [x for x in go.splitlines() if "XCTAssert" in x]==[x for x in gc.splitlines() if "XCTAssert" in x]
cons=json.loads(full(entry["conservation"]))
for r in cons["protectedOriginals"]:full(r)
fixture=full(entry["newFixture"])
assert (E/"baseline/Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXPropertyOrderingTests.swift").read_text()==fixture
methods=re.findall(r"^\s*func (test\w+)\(",fixture,re.M)
assert len(methods)==len(set(methods))==10
contract=json.loads(full(entry["primarySchemaContract"]))
schema=json.loads(full(contract["completeOriginalSchema"]))
types={t["ClassName"]:t for t in schema["Types"] if t.get("ClassName") in ["SectionProperties","ParagraphProperties","RunProperties"]}
def leaves(n):
 return ([n["Name"].split("/")[-1]] if "Name" in n else [])+sum((leaves(c) for c in n.get("Items",[])),[])
orders={}
for prop,label in [("ParagraphProperties","paragraphPropertyOrder"),("RunProperties","runPropertyOrder")]:
 declared=re.search(r"private static let "+label+r" = \[(.*?)\n    \]",fixture,re.S).group(1)
 actual=re.findall(r'"(w:[^"]+)"',declared)
 canonical=leaves(types[prop]["Particle"])
 positions=[canonical.index(x) for x in actual]
 assert positions==sorted(set(positions))
 orders[prop]={"declaredCount":len(actual),"schemaPositions":positions}
sec=leaves(types["SectionProperties"]["Particle"]);assert sec.index("w:footnotePr")<sec.index("w:pgSz")<sec.index("w:pgMar")
print(json.dumps({"writerWholeForwardReverse":True,"writerOperations":4,"goldenWholeForwardReverse":True,"goldenOperations":1,"allGoldenAssertionLinesExact":True,"bothFixturesIdenticalBaselineCandidate":True,"newMethods":methods,"protectedFullBodies":len(cons["protectedOriginals"]),"protectedBytes":sum(x["bytes"] for x in cons["protectedOriginals"]),"officialSchemaFullHash":contract["completeOriginalSchema"]["sha256"],"fixtureOrders":orders,"sectionOrderExact":True,"Native":"NOT_RUN"}))
