#!/usr/bin/python3
"""Independent complete original-source comparison only; no Swift or Mac execution."""
from pathlib import Path
import hashlib,json,re,datetime
E=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/research-participant-spaces-original-source-peer-r1")
P=json.loads((E/"private-source-and-authority-inputs-r1.json").read_text())
entry=P["entry"]
paths=[entry[k]["path"] for k in ("original","source","fixture","inverse","conservation","freeze","originalOwnershipScope")]
paths += [x["path"] for x in entry["originalContracts"]]
S=Path(entry["source"]["path"].split("/candidate/")[0])
paths += [str(S/x) for x in ("docs/README.md","docs/TEST_MATRIX.md","SOURCE_REVIEW_ENTRY_R1.json","SOURCE_DELIVERY_R1.json","complete-public-source-readback-r1.json")]
paths=list(dict.fromkeys(paths))
def meta(path):
 p=Path(path); b=p.read_bytes(); st=p.stat()
 return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"stat":{"dev":st.st_dev,"ino":st.st_ino,"mode":st.st_mode,"mtime_ns":st.st_mtime_ns,"size":st.st_size}}
before={p:meta(p) for p in paths}
for r in [entry[k] for k in ("original","source","fixture","inverse","conservation","freeze","originalOwnershipScope")]+entry["originalContracts"]:
 m=before[r["path"]];assert m["bytes"]==r["bytes"] and m["sha256"]==r["sha256"]
 assert m["gitBlob"]==r["gitBlobSHA"]
inv=json.loads(Path(entry["inverse"]["path"]).read_text())
con=json.loads(Path(entry["conservation"]["path"]).read_text())
old=Path(entry["original"]["path"]).read_text()
new=Path(entry["source"]["path"]).read_text()
fixture=Path(entry["fixture"]["path"]).read_text()
ops=inv["source"]["operations"];assert len(ops)==12
def reconstruct(text,ops,offset,oldkey,newkey):
 chunks=[];cursor=0
 for op in ops:
  at=op[offset]; assert at>=cursor and text[at:at+len(op[oldkey])]==op[oldkey]
  chunks.extend((text[cursor:at],op[newkey]));cursor=at+len(op[oldkey])
 chunks.append(text[cursor:]);return "".join(chunks)
assert reconstruct(old,ops,"beforeOffset","old","new")==new
assert reconstruct(new,ops,"afterOffset","new","old")==old
assert inv["newFixture"]["fullCreation"]==fixture and inv["newFixture"]["baselineAbsent"] is True
protected=[]
for region in con["unchangedFullBodies"]:
 body=region["wholeText"]; assert body and old.count(body)==new.count(body)==1
 b=body.encode();assert len(b)==region["bytes"] and hashlib.sha256(b).hexdigest()==region["sha256"]
 protected.append({k:v for k,v in region.items() if k!="wholeText"})
assert old[:old.index("final class ParticipantSpacesStorage:")]==new[:new.index("actor ParticipantSpacesStorage:")]
factories=re.findall(r"Container\.shared\.([A-Za-z]+)\(\)",old)
assert factories==re.findall(r"Container\.shared\.([A-Za-z]+)\(\)",new)==["spaceViewsStorage","participantsStorage","serverConfigurationStorage","profileStorage"]
expression="combineLatest(spaceViewsStorage.allSpaceViewsPublisher.values, participantsStorage.participantsSequence)"
assert old.count(expression)==new.count(expression)==1
methods=re.findall(r"^    func (test\w+)\(",fixture,re.M)
assert len(methods)==len(set(methods))==15
assert methods==con["fixtureMethods"]
assert "original-source" not in new
gitRows=[]
for r in P["sourceGit"]:
 row=r["row"]; b=r["response"]["content"].encode()
 original=Path(row["path"]).read_bytes()
 assert b==original and len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
 assert blob==row["gitBlobSHA"]==r["response"]["sha"]
 gitRows.append({**row,"gitBlob":blob,"completeBytesExact":True})
scope=P["scope"]
assert scope["ahead_by"]==1 and scope["behind_by"]==0
assert sorted(x["filename"] for x in scope["files"])==sorted(["Anytype/Sources/ServiceLayer/ParticipantSpaceStorage/ParticipantSpacesStorage.swift","AnytypeTests/Services/ParticipantSpacesStorageLifecycleTests.swift"])
assert P["head"]["object"]["sha"]==P["delivery"]["readbackOnlyLeaf"]
pin=json.loads(next(Path(x["path"]).read_text() for x in entry["originalContracts"] if x["repositoryPath"].endswith("Package.resolved")))
asyncpin=next(x for x in pin["pins"] if x["identity"]=="swift-async-algorithms")
assert asyncpin["state"]["revision"]=="4c3ea81f81f0a25d0470188459c6d4bf20cf2f97"
after={p:meta(p) for p in paths};assert before==after
proof={"schema":"independent-original-participant-spaces-source-mechanical/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"product":P["delivery"]["productRef"],"base":entry["base"],"docs":P["delivery"]["docsRef"],"leaf":P["delivery"]["readbackOnlyLeaf"],"completeWholeInverse":{"operations":12,"forward":True,"reverse":True,"newFixtureCreationExact":True},"protectedOriginalBodies":protected,"fourDefaultFactories":factories,"combineLatestExpressionExact":True,"fixtureMethods":methods,"fixtureMethodCount":15,"fixedGitBodies":gitRows,"fixedGitBodyCount":len(gitRows),"fixedGitBytes":sum(r["bytes"] for r in gitRows),"stableWholeInputs":list(before.values()),"stableWholeInputCount":len(before),"stableWholeInputBytes":sum(x["bytes"] for x in before.values()),"allWholeInputsStableAfter":True,"actualProductScope":[{"path":x["filename"],"status":x["status"],"blob":x["sha"]} for x in scope["files"]],"asyncAlgorithmsPin":asyncpin,"Native":"NOT_RUN","Swift":"NOT_RUN","App":"NOT_RUN","producerEdits":False,"MacActions":False,"status":"MECHANICAL_SOURCE_PASS"}
out=E/"independent-complete-original-source-mechanical-review-r1.json"
with out.open("x") as f:json.dump(proof,f,ensure_ascii=False,indent=2);f.write("\n")
print(json.dumps({"status":proof["status"],"operations":12,"genuineMethods":15,"fixedGitBodies":len(gitRows),"fixedGitBytes":proof["fixedGitBytes"],"stableInputs":len(before),"stableBytes":proof["stableWholeInputBytes"],"mechanical":meta(out)},ensure_ascii=False))
