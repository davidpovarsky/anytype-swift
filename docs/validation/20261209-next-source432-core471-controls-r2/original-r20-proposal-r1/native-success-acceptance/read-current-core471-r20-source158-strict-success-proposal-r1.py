import pathlib,json,hashlib,stat,os,datetime,signal,time,socket,ctypes,fcntl,base64,gzip
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
START=time.monotonic()
def interrupted(sig,frame):raise TimeoutError("Bounded cold preflight refusal read")
signal.signal(signal.SIGALRM,interrupted);signal.alarm(90)
ROOT=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a")
N=ROOT/"current-core471-r20-source158-native";P=N/"mac1-current-core471-r20-source158-cold-r1"
def regular(p,limit=32*1024**2):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size<=limit,str(p)
 b=p.read_bytes();a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns)==(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns)
 assert len(b)==s.st_size
 return b,s
def bind(p):
 b,s=regular(p);return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,"mtimeNs":s.st_mtime_ns}
import re
for name,sha in [("run-current-core471-r20-source158-mac1-cold-r1.py","UNBOUND_ACTUAL_R20_SOURCE158_R1_NATIVE_RUNNER_SHA256"),("native-spec-current-core471-r20-source158-cold-r1.json","UNBOUND_ACTUAL_R20_SOURCE158_R1_NATIVE_SPEC_SHA256")]:
 assert bind(N/name)["sha256"]==sha
dispatchBytes,_=regular(N/"controller-current-core471-r20-source158-cold-r1-dispatch.json",16384);dispatch=json.loads(dispatchBytes)
assert dispatch["pid"]==dispatch["pgid"]=="UNBOUND_ACTUAL_R20_SOURCE158_R1_NATIVE_CONTROLLER_PID" and dispatch["source"]=="UNBOUND_ROOT_ACTUAL_NORMAL_MERGE_SOURCE158"
assert dispatch["runnerSHA256"]=="UNBOUND_ACTUAL_R20_SOURCE158_R1_NATIVE_RUNNER_SHA256" and dispatch["specSHA256"]=="UNBOUND_ACTUAL_R20_SOURCE158_R1_NATIVE_SPEC_SHA256"
assert dispatch["rootReviewSHA256"]=="UNBOUND_ACTUAL_R20_SOURCE158_R1_NATIVE_GRANT_SHA256"
ps=P.lstat();assert stat.S_ISDIR(ps.st_mode) and not P.is_symlink() and ps.st_uid==os.geteuid()
directChildren=sorted(x.name for x in P.iterdir())
selectedNames=['receipt.json', 'managed-lease-closure.json', 'cold-budget-observations.jsonl', 'swift-test.log', 'swift-resolve.log', 'progress.jsonl', 'source-before.json', 'source-contracts-before.json', 'cold-original-package-before.json', 'before-native-cold-dependency.json', 'dependency-before.json', 'prior-fc4-dependency-manifest.json', 'app-grammar.json', 'cold-preparation.json', '.heading-cold-owner.json', 'pid.json', 'MediaCacheHeatingServiceTests-grammar.log', 'PendingShareRetryTests-grammar.log', 'PendingShareStorageTests-grammar.log', 'PinkhaNativeDocumentExporter-grammar.log', 'PinkhaFootnoteNavigatorView-grammar.log', 'PinkhaNativeFootnoteNavigator-grammar.log', 'PinkhaAuthoringCoordinator-grammar.log', 'PinkhaAuthoringSidebar-grammar.log', 'PinkhaDocumentLinkOccurrencesView-grammar.log', 'PinkhaNativeBlockQuestions-grammar.log', 'PinkhaNativeHeadingDestination-grammar.log', 'PinkhaDocumentReferenceComparisonView-grammar.log', 'PinkhaResearchBlockQuestionsView-grammar.log', 'PinkhaResearchCitationReviewView-grammar.log', 'PinkhaResearchEditors-grammar.log', 'PinkhaResearchQuestionReviewView-grammar.log', 'PinkhaResearchQuestionStudyView-grammar.log', 'PinkhaResearchSharedDocumentsView-grammar.log', 'PinkhaResearchSourceQuestionsView-grammar.log', 'PinkhaResearchSourceStudyView-grammar.log', 'PinkhaResearchTopicDocumentsView-grammar.log', 'PinkhaResearchTopicQuestionsView-grammar.log', 'PinkhaResearchWorkspaceModel-grammar.log', 'PinkhaResearchWorkspaceView-grammar.log', 'PinkhaNativeRevisionController-grammar.log', 'PinkhaRevisionHistoryView-grammar.log', 'FilePreviewMediaHandler-grammar.log', 'ImagePreviewMediaHandler-grammar.log', 'QuickCaptureCoordinatorView-grammar.log', 'QuickCaptureCoordinatorViewModel-grammar.log', 'CreateObjectTypeView-grammar.log', 'CreateObjectTypeViewModel-grammar.log', 'SpaceShareViewModel-grammar.log', 'ObjectTypeInfoView-grammar.log', 'ObjectTypeInfoViewModel-grammar.log', 'ObjectTypeSearchView-grammar.log', 'ObjectTypeSearchViewModel+State-grammar.log', 'ObjectTypeSearchViewModel-grammar.log', 'HomepageSettingsPickerViewModel-grammar.log', 'AnytypeAudioPlayer-grammar.log', 'SimpleTableBlockView-grammar.log', 'TableOfContentsContentProvider-grammar.log', 'TextBlockLeadingView-grammar.log', 'TextBlockContentView-grammar.log', 'EditorPageBlocksStateManager-grammar.log', 'CrossSpaceParticipantsStorage-grammar.log', 'CrossSpaceTypesStorage-grammar.log', 'FileLimitsStorage-grammar.log', 'MediaCacheHeatingService-grammar.log', 'ObjectsWithUnreadDiscussionsSubscription-grammar.log', 'P2PStatusStorage-grammar.log', 'ParticipantSpacesStorage-grammar.log', 'PendingShareRetryService-grammar.log', 'PendingShareStorage-grammar.log', 'ProfileStorage-grammar.log', 'PropertyDetailsStorage-grammar.log', 'ServicesDI-grammar.log', 'TreeSubscriptionManager-grammar.log', 'SyncStatusStorage-grammar.log', 'AnytypeAudioPlayerNotificationOwnershipTests-grammar.log', 'HomepageSettingsPickerSearchLifetimeTests-grammar.log', 'ObjectTypeCreationSubmissionTests-grammar.log', 'ObjectTypeSearchLifetimeTests-grammar.log', 'ObjectTypeSelectionLifetimeTests-grammar.log', 'PinkhaBlockQuestionStudyPresentationTests-grammar.log', 'PinkhaFootnoteNavigatorPresentationTests-grammar.log', 'PinkhaNativeBlockQuestionsTests-grammar.log', 'PinkhaNativeDocumentExportFileNameTests-grammar.log', 'PinkhaNativeDocumentLinkOccurrencesTests-grammar.log', 'PinkhaNativeHeadingDestinationTests-grammar.log', 'PinkhaNativeRevisionNameRemovalTests-grammar.log', 'PinkhaNativeTextColorCrossFormatTests-grammar.log', 'PreviewMediaCachePathTests-grammar.log', 'CrossSpaceParticipantsStorageLifecycleTests-grammar.log', 'CrossSpaceTypesStorageLifecycleTests-grammar.log', 'FileLimitsStorageEventsTests-grammar.log', 'ObjectsWithUnreadDiscussionsSubscriptionLifecycleTests-grammar.log', 'P2PStatusStorageLifecycleTests-grammar.log', 'ParticipantSpacesStorageLifecycleTests-grammar.log', 'ProfileStorageLifecycleTests-grammar.log', 'PropertyDetailsStorageSnapshotTests-grammar.log', 'QuickCaptureDraftActionLifetimeTests-grammar.log', 'QuickCaptureSendLifetimeTests-grammar.log', 'QuickCaptureSpaceConflictConfirmationTests-grammar.log', 'QuickCaptureSubscriptionLifetimeTests-grammar.log', 'SyncStatusStorageLifecycleTests-grammar.log', 'TreeSubscriptionManagerRecoveryTests-grammar.log', 'SimpleTableSubscriptionLifetimeTests-grammar.log', 'TableOfContentsContentProviderTests-grammar.log', 'TextBlockLeadingActionLifetimeTests-grammar.log', 'ObjectTypeTemplatePickerView-grammar.log', 'ObjectTypeTemplatePickerViewModel-grammar.log', 'ObjectTypeTemplateOperationLifetimeTests-grammar.log', 'ObjectTypeTemplateSubscriptionLifetimeTests-grammar.log', 'ObjectLayoutPicker-grammar.log', 'ObjectLayoutPickerViewModel-grammar.log', 'ObjectLayoutPickerOperationLifetimeTests-grammar.log', 'ObjectLayoutPickerSubscriptionLifetimeTests-grammar.log', 'PinkhaDocumentOutlineFocusTests-grammar.log', 'prior-source-freeze.json', 'source-after.json', 'source-contracts-after.json', 'dependency-after.json', 'after-native-cold-dependency.json', 'binary-manifest.json']
assert len(selectedNames)==len(set(selectedNames))==121 and set(selectedNames)<=set(directChildren)
nodes=[{"relative":".","mode":stat.S_IMODE(ps.st_mode),"uid":ps.st_uid,"gid":ps.st_gid,"device":ps.st_dev,"inode":ps.st_ino,
 "mtimeNs":ps.st_mtime_ns,"type":"directory","children":directChildren}]
total=0
for name in selectedNames:
 assert time.monotonic()-START<85
 p=P/name;b,s=regular(p,16*1024**2);total+=len(b);assert total<=32*1024**2,"selected metadata/log bytes, not full phase size"
 nodes.append({"relative":name,"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,
  "mtimeNs":s.st_mtime_ns,"type":"file","bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"contentBase64":base64.b64encode(b).decode()})
byName={x["relative"]:x for x in nodes};assert len(byName)==len(nodes)==122
selectedJSON={}
for name in selectedNames:
 if name.endswith(".json"):
  selectedJSON[name]=json.loads(base64.b64decode(byName[name]["contentBase64"],validate=True))
receipt=selectedJSON["receipt.json"];managedClosure=selectedJSON["managed-lease-closure.json"]
assert "controller-error.json" not in directChildren and "controllerError" not in receipt
assert receipt["source"]==dispatch["source"] and receipt["attempt"]=="mac1-current-core471-r20-source158-cold-r1"
assert receipt["runnerSHA256"]==dispatch["runnerSHA256"]
assert receipt["nativeDispatched"] is True and receipt["exitCode"]==0 and receipt.get("timeout") in (None,False)
assert receipt["nativeAcceptance"] is True and receipt["nativeProcessClosureVerified"] is True and receipt["ownNativeAfter"]==[]
assert receipt["sourceCount"]==432 and receipt["dependencyCount"]==417
assert all(receipt[x] is True for x in ["inputsUnchanged","dependencyUnchanged","configurationUnchanged",
 "oldSourcePointersUnchanged","priorHeadingPointersUnchanged","priorStudyPointersUnchanged","priorExcerptPointersUnchanged",
 "originalContractsUnchanged","ownedRetentionPinUnchanged","coldOriginalPackageUnchanged","coldOriginal417ProvenanceUnchanged",
 "oldWarmPathStillAbsent","oldDownloadsRootMetadataUnchanged"])
assert receipt["changedInputs"]==[] and receipt["configurationBefore"]==receipt["configurationAfter"]
assert receipt["logSHA256"]=="UNBOUND_ACTUAL_R20_SOURCE158_R1_NATIVE_RAW_LOG_SHA256"
assert receipt["managedLeaseClosure"]==managedClosure and managedClosure["verified"] is True
launches=receipt["ownedLaunches"];assert 1<=len(launches)<=256
assert all(isinstance(x["pid"],int) and x["pid"]>1 and x["pgid"]==x["pid"] for x in launches)
assert len({x["pid"] for x in launches})==len(launches)
closureRows=managedClosure["children"]
assert len(closureRows)==len(launches) and {x["pid"] for x in closureRows}=={x["pid"] for x in launches}
assert all(x["verified"] and x["waitedCode"] is not None and not x["group"]["pids"] and all(c["closed"] for c in x["checks"]) for x in closureRows)
nativeLaunches=[x for x in launches if x["label"]=="Original full PinkhaKit Core112"];assert len(nativeLaunches)==1
assert nativeLaunches[0]["pid"]==receipt["pid"]==selectedJSON["pid.json"]["pid"]
nativeClosure=next(x for x in closureRows if x["pid"]==receipt["pid"])
assert nativeClosure["waitedCode"]==0 and receipt["nativeOwnedClosure"]["verified"] is True
assert receipt["nativeOwnedClosure"]["pid"]==receipt["pid"] and receipt["nativeOwnedClosure"]["waitedCode"]==0
assert receipt["nativeImmediateClosure"]["pid"]==receipt["pid"] and receipt["nativeImmediateClosure"]["verified"] is True
plan=receipt["storagePlan"]
key=plan["job_key"];wk=plan["workspace_lock_key"]
assert pathlib.PurePosixPath(key).name==key and pathlib.PurePosixPath(wk).name==wk and plan["workspace"]==str(ROOT/"current-core471-r20-source158")
managed=pathlib.Path("/Users/m1/.local/state/mac-storage/leases")/(key+".direct-swiftpm.json")
managedRaw,_=regular(managed,1024**2);managedValue=json.loads(managedRaw);managedBinding=bind(managed)
assert managedValue["pid"]=="UNBOUND_ACTUAL_R20_SOURCE158_R1_NATIVE_CONTROLLER_PID" and managedValue["state"]=="finished" and managedValue["closure_state"]=="verified"
assert managedValue["workspace"]==str(ROOT/"current-core471-r20-source158") and managedValue["owned_children"]==launches
owner=selectedJSON[".heading-cold-owner.json"]
assert owner["schema"]=="pinkha-heading-original-cold-owner/1" and owner["phase"]==str(P) and owner["source"]==dispatch["source"]
assert owner["agent_id"]=="agent-47d24eb4e77347f6a89ad79ed46edd17" and owner["grantSHA256"]==dispatch["rootReviewSHA256"] and owner["cacheReuse"] is False
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True);lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
buf=(ctypes.c_int*1000000)();observations=[]
for pid in ["UNBOUND_ACTUAL_R20_SOURCE158_R1_NATIVE_CONTROLLER_PID"]+[x["pid"] for x in launches]:
 assert time.monotonic()-START<85
 observation={"pid":pid,"pgid":pid,"notSignalAuthority":True}
 for label,fn in (("pidState",os.kill),("groupState",os.killpg)):
  try:fn(pid,0);observation[label]="PRESENT"
  except ProcessLookupError:observation[label]="ESRCH"
  except PermissionError:observation[label]="EPERM"
 n=lib.proc_listpids(2,pid,buf,ctypes.sizeof(buf));assert 0<=n<ctypes.sizeof(buf) and n%4==0
 observation["groupMembers"]=[x for x in list(buf)[:n//4] if x>0]
 assert observation["pidState"]==observation["groupState"]=="ESRCH" and not observation["groupMembers"]
 observations.append(observation)
prior=ROOT/"excerpt-find-native/mac1-excerpt-find-r1-warm/receipt.json";priorRaw,_=regular(prior)
assert hashlib.sha256(priorRaw).hexdigest()=="e51c685e8537e96ceafa71de6189e42aeee296c44aa9bc3fb4f7632d6a1561a2"
priorKey=json.loads(priorRaw)["storagePlan"]["workspace_lock_key"];assert pathlib.PurePosixPath(priorKey).name==priorKey
locks=[]
for p in [ROOT/".research-native.lock",pathlib.Path("/Users/m1/.local/state/mac-storage/locks")/wk,pathlib.Path("/Users/m1/.local/state/mac-storage/locks")/priorKey]:
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
 with p.open("rb") as f:fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f.fileno(),fcntl.LOCK_UN)
 locks.append({"path":str(p),"free":True})
freeze=selectedJSON["prior-source-freeze.json"]
assert byName["prior-source-freeze.json"]["bytes"]=="UNBOUND_ACTUAL_R20_SOURCE158_R1_SOURCE_FREEZE_BYTES" and byName["prior-source-freeze.json"]["sha256"]=="UNBOUND_ACTUAL_R20_SOURCE158_R1_SOURCE_FREEZE_SHA256"
source=selectedJSON["source-before.json"];assert len(source)==432 and source==freeze["sourceManifest"]==selectedJSON["source-after.json"]
sourceBindings={}
for rel,row in source.items():
 parts=pathlib.PurePosixPath(rel);assert not parts.is_absolute() and ".." not in parts.parts
 p=ROOT/"current-core471-r20-source158"/parts;b,s=regular(p,8*1024**2)
 assert len(b)==row["size"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 sourceBindings[rel]={"size":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":stat.S_IMODE(s.st_mode)}
contracts=selectedJSON["source-contracts-before.json"];assert len(contracts)==len(freeze["originalContracts"])==26 and set(contracts)==set(freeze["originalContracts"])
assert contracts==selectedJSON["source-contracts-after.json"]
for name,row in contracts.items():
 expected=freeze["originalContracts"][name];p=pathlib.Path(row["path"]);assert p.is_absolute() and ".." not in p.parts
 b,s=regular(p,8*1024**2)
 assert row["path"]==expected["path"] and len(b)==row["bytes"]==expected["bytes"]
 assert hashlib.sha256(b).hexdigest()==row["sha256"]==expected["sha256"] and stat.S_IMODE(s.st_mode)==row["mode"]
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==expected["gitBlob"]
copyRows=selectedJSON["cold-original-package-before.json"]
assert len(copyRows)==333 and set(copyRows)=={n for n in source if n.startswith("Modules/PinkhaKit/")}
for rel,row in copyRows.items():
 p=P/"original-package/PinkhaKit"/pathlib.PurePosixPath(rel).relative_to("Modules/PinkhaKit");b,s=regular(p,8*1024**2)
 assert len(b)==row["size"]==source[rel]["size"] and hashlib.sha256(b).hexdigest()==row["sha256"]==source[rel]["sha256"]
 assert stat.S_IMODE(s.st_mode)==row["mode"] and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==row["gitBlob"]
dependency=selectedJSON["before-native-cold-dependency.json"];dep=pathlib.Path(dependency["path"])
assert dependency==selectedJSON["after-native-cold-dependency.json"]
assert dep==pathlib.Path(receipt["coldActualDependencyPath"]) and dep.parent==P/"private-cache/scratch/checkouts"
assert dep.resolve()==dep and dependency["head"]=="fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
depRows=selectedJSON["dependency-before.json"]
assert len(depRows)==len(dependency["files"])==417 and depRows==selectedJSON["prior-fc4-dependency-manifest.json"]==selectedJSON["dependency-after.json"]
kitRaw,_=regular(N/"research-study-core112-cold-r1-control-inputs/original-fc4-git-inputs.json",1024**2)
assert hashlib.sha256(kitRaw).hexdigest()=="45f25ddb5f09171a5bc17751ad4d6761655a24dab76bdec3e58790c92861403a"
kit=json.loads(kitRaw);assert kit["revision"]==dependency["head"] and set(kit["files"])==set(depRows)==set(dependency["files"])
depMembers=set();stack=[dep];walked=0
while stack:
 assert time.monotonic()-START<85 and walked<4096
 p=stack.pop();st=p.lstat();walked+=1;rel=p.relative_to(dep)
 if rel.parts and rel.parts[0]==".git":continue
 assert not p.is_symlink()
 if stat.S_ISDIR(st.st_mode):stack.extend(p.iterdir());continue
 assert stat.S_ISREG(st.st_mode)
 name=str(rel);assert name in depRows;depMembers.add(name);b,s=regular(p,8*1024**2)
 assert len(b)==depRows[name]["size"]==dependency["files"][name]["size"]
 assert hashlib.sha256(b).hexdigest()==depRows[name]["sha256"]==dependency["files"][name]["sha256"]
 assert stat.S_IMODE(s.st_mode)==dependency["files"][name]["mode"]
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==kit["files"][name]["gitBlob"]==dependency["files"][name]["gitBlob"]
 assert bool(s.st_mode&0o111)==(kit["files"][name]["mode"]=="100755")
assert depMembers==set(depRows)
pointerGroups=selectedJSON["cold-preparation.json"];pointers={}
for name in ["originalMetadata","acceptedHeadingMetadata","acceptedStudyMetadata","acceptedExcerptMetadata"]:
 group=pointerGroups[name];assert len(group)==4
 for path,expected in group.items():
  assert path not in pointers;p=pathlib.Path(path)
  try:st=p.lstat()
  except FileNotFoundError:st=None
  if st is None:actual=None
  else:
   b,s=regular(p,8*1024**2);actual={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
  assert actual==expected;pointers[path]=actual
assert len(pointers)==16
for beforeName,afterName in [("originalMetadata","oldSourcePointersAfter"),("acceptedHeadingMetadata","priorHeadingPointersAfter"),
 ("acceptedStudyMetadata","priorStudyPointersAfter"),("acceptedExcerptMetadata","priorExcerptPointersAfter")]:
 assert pointerGroups[beforeName]==receipt[afterName]
assert not os.path.lexists(pathlib.Path("/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review"))
budgetRaw=base64.b64decode(byName["cold-budget-observations.jsonl"]["contentBase64"],validate=True)
samples=[json.loads(x) for x in budgetRaw.splitlines() if x];assert samples
last=samples[-1];observed=last["currentAllocatedObservation"];limit=last["diskStopBytes"]
assert last["label"]=="post-bundle-and-native-closure" and limit==2560*1024**2
assert receipt["coldFinalBudget"]==last and receipt["coldResourceHighWater"]["samples"]==len(samples)
assert all(x["diskStopBytes"] in (2048*1024**2,2560*1024**2) and x["allocationBytes"]==2560*1024**2 and x["memoryBytes"]==2048*1024**2 for x in samples)
assert all(x["currentAllocatedObservation"]["allocatedBytes"]<=x["diskStopBytes"] and x["currentAllocatedObservation"]["logicalBytes"]<=x["diskStopBytes"] and x["sumRSS"]<=x["memoryBytes"] and x["freeBytes"]>=x["requiredFreeBytes"] for x in samples)
assert receipt["coldResourceHighWater"]["maxAllocatedBytes"]==max(x["currentAllocatedObservation"]["allocatedBytes"] for x in samples)
assert receipt["coldResourceHighWater"]["maxLogicalBytes"]==max(x["currentAllocatedObservation"]["logicalBytes"] for x in samples)
assert receipt["coldResourceHighWater"]["maxRSSBytes"]==max(x["sumRSS"] for x in samples)
apps=selectedJSON["app-grammar.json"];assert apps==receipt["appGrammar"] and len(apps)==99
expectedApps=['AnyTypeTests/Services/MediaCacheHeatingServiceTests.swift', 'AnyTypeTests/Services/PendingShareRetryTests.swift', 'AnyTypeTests/Services/PendingShareStorageTests.swift', 'Anytype/Sources/Pinkha/Authoring/Export/PinkhaNativeDocumentExporter.swift', 'Anytype/Sources/Pinkha/Authoring/Footnotes/PinkhaFootnoteNavigatorView.swift', 'Anytype/Sources/Pinkha/Authoring/Footnotes/PinkhaNativeFootnoteNavigator.swift', 'Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift', 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift', 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaDocumentLinkOccurrencesView.swift', 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeBlockQuestions.swift', 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeHeadingDestination.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaDocumentReferenceComparisonView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchBlockQuestionsView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchCitationReviewView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchEditors.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionReviewView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionStudyView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSharedDocumentsView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSourceQuestionsView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSourceStudyView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchTopicDocumentsView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchTopicQuestionsView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift', 'Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaNativeRevisionController.swift', 'Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaRevisionHistoryView.swift', 'Anytype/Sources/PresentationLayer/Common/UIKit/ImageViewer/ImageViewer/Handlers/FilePreviewMediaHandler.swift', 'Anytype/Sources/PresentationLayer/Common/UIKit/ImageViewer/ImageViewer/Handlers/ImagePreviewMediaHandler.swift', 'Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorView.swift', 'Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorViewModel.swift', 'Anytype/Sources/PresentationLayer/Modules/CreateObjectType/CreateObjectTypeView.swift', 'Anytype/Sources/PresentationLayer/Modules/CreateObjectType/CreateObjectTypeViewModel.swift', 'Anytype/Sources/PresentationLayer/Modules/SpaceShare/SpaceShareViewModel.swift', 'Anytype/Sources/PresentationLayer/ObjectTypeSearch/NewTypeCreation/ObjectTypeInfoView.swift', 'Anytype/Sources/PresentationLayer/ObjectTypeSearch/NewTypeCreation/ObjectTypeInfoViewModel.swift', 'Anytype/Sources/PresentationLayer/ObjectTypeSearch/ObjectTypeSearchView.swift', 'Anytype/Sources/PresentationLayer/ObjectTypeSearch/ObjectTypeSearchViewModel+State.swift', 'Anytype/Sources/PresentationLayer/ObjectTypeSearch/ObjectTypeSearchViewModel.swift', 'Anytype/Sources/PresentationLayer/SpaceSettings/HomePage/HomepageSettingsPickerViewModel.swift', 'Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/File/Audio/Audioplayer/AnytypeAudioPlayer.swift', 'Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/SimpleTable/Block/SimpleTableBlockView.swift', 'Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/TableOfContents/TableOfContentsContentProvider.swift', 'Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/Stylers/TextBlockLeadingView.swift', 'Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockContentView.swift', 'Anytype/Sources/PresentationLayer/TextEditor/EditorPage/EditorPageBlocksStateManager.swift', 'Anytype/Sources/ServiceLayer/CrossSpaceParticipants/CrossSpaceParticipantsStorage.swift', 'Anytype/Sources/ServiceLayer/CrossSpaceTypes/CrossSpaceTypesStorage.swift', 'Anytype/Sources/ServiceLayer/FileLimitsStorage/FileLimitsStorage.swift', 'Anytype/Sources/ServiceLayer/MediaCacheHeating/MediaCacheHeatingService.swift', 'Anytype/Sources/ServiceLayer/ObjectsUnread/ObjectsWithUnreadDiscussionsSubscription.swift', 'Anytype/Sources/ServiceLayer/P2PStatus/P2PStatusStorage.swift', 'Anytype/Sources/ServiceLayer/ParticipantSpaceStorage/ParticipantSpacesStorage.swift', 'Anytype/Sources/ServiceLayer/PendingShare/PendingShareRetryService.swift', 'Anytype/Sources/ServiceLayer/PendingShare/PendingShareStorage.swift', 'Anytype/Sources/ServiceLayer/ProfileStorage/ProfileStorage.swift', 'Anytype/Sources/ServiceLayer/PropertyStorage/PropertyDetailsStorage.swift', 'Anytype/Sources/ServiceLayer/ServicesDI.swift', 'Anytype/Sources/ServiceLayer/Subscriptions/Tree/TreeSubscriptionManager.swift', 'Anytype/Sources/ServiceLayer/SyncStatus/SyncStatusStorage.swift', 'AnytypeTests/AnytypeAudioPlayerNotificationOwnershipTests.swift', 'AnytypeTests/HomepageSettingsPickerSearchLifetimeTests.swift', 'AnytypeTests/ObjectTypeCreationSubmissionTests.swift', 'AnytypeTests/ObjectTypeSearchLifetimeTests.swift', 'AnytypeTests/ObjectTypeSelectionLifetimeTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaBlockQuestionStudyPresentationTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaFootnoteNavigatorPresentationTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeBlockQuestionsTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeDocumentExportFileNameTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeDocumentLinkOccurrencesTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeHeadingDestinationTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeRevisionNameRemovalTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeTextColorCrossFormatTests.swift', 'AnytypeTests/PreviewMediaCachePathTests.swift', 'AnytypeTests/Services/CrossSpaceParticipantsStorageLifecycleTests.swift', 'AnytypeTests/Services/CrossSpaceTypesStorageLifecycleTests.swift', 'AnytypeTests/Services/FileLimitsStorageEventsTests.swift', 'AnytypeTests/Services/ObjectsWithUnreadDiscussionsSubscriptionLifecycleTests.swift', 'AnytypeTests/Services/P2PStatusStorageLifecycleTests.swift', 'AnytypeTests/Services/ParticipantSpacesStorageLifecycleTests.swift', 'AnytypeTests/Services/ProfileStorageLifecycleTests.swift', 'AnytypeTests/Services/PropertyDetailsStorageSnapshotTests.swift', 'AnytypeTests/Services/QuickCaptureDraftActionLifetimeTests.swift', 'AnytypeTests/Services/QuickCaptureSendLifetimeTests.swift', 'AnytypeTests/Services/QuickCaptureSpaceConflictConfirmationTests.swift', 'AnytypeTests/Services/QuickCaptureSubscriptionLifetimeTests.swift', 'AnytypeTests/Services/SyncStatusStorageLifecycleTests.swift', 'AnytypeTests/Services/TreeSubscriptionManagerRecoveryTests.swift', 'AnytypeTests/SimpleTableSubscriptionLifetimeTests.swift', 'AnytypeTests/TableOfContentsContentProviderTests.swift', 'AnytypeTests/TextBlockLeadingActionLifetimeTests.swift', 'Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/ObjectType/ObjectTypeTemplatePickerView.swift', 'Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/ObjectType/ObjectTypeTemplatePickerViewModel.swift', 'AnytypeTests/ObjectTypeTemplateOperationLifetimeTests.swift', 'AnytypeTests/ObjectTypeTemplateSubscriptionLifetimeTests.swift', 'Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Layout/ObjectLayoutPicker.swift', 'Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Layout/ObjectLayoutPickerViewModel.swift', 'AnytypeTests/ObjectLayoutPickerOperationLifetimeTests.swift', 'AnytypeTests/ObjectLayoutPickerSubscriptionLifetimeTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaDocumentOutlineFocusTests.swift']
assert [x["path"] for x in apps]==expectedApps and all(x["exitCode"]==0 and x["closureVerified"] for x in apps)
for row in apps:
 name=pathlib.PurePosixPath(row["path"]).stem+"-grammar.log"
 assert byName[name]["sha256"]==row["logSHA256"] and source[row["path"]]["sha256"]==row["sha256"]
logText=base64.b64decode(byName["swift-test.log"]["contentBase64"],validate=True).decode()
testFiles=[('PinkhaResearchQuestionStudyTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyTests.swift', 10), ('PinkhaResearchQuestionStudyNavigationTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyNavigationTests.swift', 10), ('PinkhaResearchQuestionStudyRemovalContinuationTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyRemovalContinuationTests.swift', 10), ('PinkhaResearchQuestionStudyStateChangeTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyStateChangeTests.swift', 10), ('PinkhaResearchSourceQuestionsTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionsTests.swift', 7), ('PinkhaResearchSourceQuestionPresentationTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionPresentationTests.swift', 5), ('PinkhaResearchTopicQuestionsBatchingTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionsBatchingTests.swift', 10), ('PinkhaResearchSourceQuestionFilteringTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionFilteringTests.swift', 10), ('PinkhaResearchSourceQuestionStudyTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionStudyTests.swift', 10), ('PinkhaResearchTopicQuestionsTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionsTests.swift', 10), ('PinkhaResearchTopicQuestionFilteringTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionFilteringTests.swift', 10), ('PinkhaResearchTopicQuestionStudyTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionStudyTests.swift', 10), ('PinkhaDOCXCalloutExportTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift', 10), ('PinkhaDOCXImageResourceReuseTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXImageResourceReuseTests.swift', 9), ('PinkhaDOCXMixedDirectionTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXMixedDirectionTests.swift', 9), ('PinkhaDOCXPropertyOrderingTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXPropertyOrderingTests.swift', 10), ('PinkhaDOCXQuotePresentationTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXQuotePresentationTests.swift', 8), ('PinkhaDocumentExportFileNameTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift', 12), ('PinkhaDocumentLinkOccurrencesTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentLinkOccurrencesTests.swift', 10), ('PinkhaHeadingDestinationIntentTests', 'Tests/PinkhaKitTests/Authoring/PinkhaHeadingDestinationIntentTests.swift', 10), ('PinkhaRevisionBookmarksTests', 'Tests/PinkhaKitTests/Authoring/PinkhaRevisionBookmarksTests.swift', 15), ('PinkhaDocumentReferenceComparisonSelectionTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaDocumentReferenceComparisonSelectionTests.swift', 10), ('PinkhaResearchBlockQuestionsTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchBlockQuestionsTests.swift', 20), ('PinkhaResearchCitationSelectionTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchCitationSelectionTests.swift', 10), ('PinkhaResearchQuestionSourceSelectionTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionSourceSelectionTests.swift', 10), ('PinkhaResearchSharedDocumentsRetryTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsRetryTests.swift', 10), ('PinkhaResearchSourceStudyNavigationTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyNavigationTests.swift', 17), ('PinkhaResearchTopicDocumentFilteringTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicDocumentFilteringTests.swift', 10), ('PinkhaResearchBlockQuestionStudyTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchBlockQuestionStudyTests.swift', 16), ('PinkhaDocumentReferenceComparisonTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaDocumentReferenceComparisonTests.swift', 11), ('PinkhaResearchCitationReviewTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchCitationReviewTests.swift', 10), ('PinkhaResearchQuestionSourcesTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionSourcesTests.swift', 7), ('PinkhaResearchSharedDocumentsTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsTests.swift', 8), ('PinkhaResearchSourceStudyTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyTests.swift', 10), ('PinkhaResearchTopicDocumentsTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicDocumentsTests.swift', 10), ('PinkhaDOCXTextColorTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXTextColorTests.swift', 6), ('PinkhaAuthoringExportTests', 'Tests/PinkhaKitTests/Authoring/PinkhaAuthoringExportTests.swift', 30), ('PinkhaFootnoteNavigatorTests', 'Tests/PinkhaKitTests/Authoring/PinkhaFootnoteNavigatorTests.swift', 30), ('PinkhaRevisionNameRemovalPresentationTests', 'Tests/PinkhaKitTests/Authoring/PinkhaRevisionNameRemovalPresentationTests.swift', 28), ('PinkhaDocumentOutlineFocusTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentOutlineFocusTests.swift', 13)]
expectedNames=[]
for className,testPath,methodCount in testFiles:
 testRaw,_=regular(ROOT/"current-core471-r20-source158/Modules/PinkhaKit"/testPath,1024**2)
 assert re.search(r"\bclass\s+"+className+r"\s*:\s*XCTestCase",testRaw.decode())
 names=sorted(re.findall(r"\bfunc (test\w+)\(",testRaw.decode()));assert len(names)==len(set(names))==methodCount
 expectedNames.extend(className+"."+name for name in names)
expectedNames=sorted(expectedNames);assert len(expectedNames)==len(set(expectedNames))==471
observedMethods={state:[".".join(row) for row in re.findall(r"Test Case '-\[(?:\w+\.)?(\w+) (test\w+)\]' "+state,logText)] for state in ["started","passed","failed"]}
assert all(name in expectedNames for rows in observedMethods.values() for name in rows)
assert sorted(observedMethods["started"])==sorted(observedMethods["passed"])==expectedNames and observedMethods["failed"]==[]
assert "Executed 471 tests, with 0 failures (0 unexpected)" in logText
assert receipt["expectedMethods"]==expectedNames and receipt["startedMethods"]==observedMethods["started"] and receipt["passedMethods"]==observedMethods["passed"]
assert receipt["methodWitness"]=={name:1 for name in expectedNames}
assert byName["swift-test.log"]["sha256"]==receipt["logSHA256"]
assert byName["binary-manifest.json"]["sha256"]==receipt["binary"]["manifestSHA256"]
assert len(selectedJSON["binary-manifest.json"])==receipt["binary"]["members"]==receipt["binary"]["regularCount"]==4
assert receipt["binary"]["sealed"]==str(P/"PinkhaKitTests.xctest")
assert pathlib.Path(receipt["binary"]["original"]).is_relative_to(P/"private-cache/scratch")
# This selected-file read binds the original binary manifest without copying or accepting full binary/cache custody.
assert receipt["coldResolution"]["exitCode"]==0 and receipt["coldResolution"]["closure"]["verified"]
assert receipt["coldResolution"]["logSHA256"]==byName["swift-resolve.log"]["sha256"]
# Recheck only the selected original direct files and their containing namespace.
# Full private-cache hashing, sparse extents, xattrs and archive custody remain pending.
for row in nodes:
 p=P/pathlib.PurePosixPath(row["relative"]);s=p.lstat()
 assert (s.st_dev,s.st_ino,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns)==(row["device"],row["inode"],row["mode"],row["uid"],row["gid"],row["mtimeNs"])
 if row["type"]=="directory":assert sorted(x.name for x in p.iterdir())==row["children"]
 else:
  b,_=regular(p,16*1024**2);assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
assert bind(managed)==managedBinding and regular(managed,1024**2)[0]==managedRaw
document={"schema":"pinkha-current-core471-r20-source158-cold-native-terminal-read/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "phase":str(P),"source":dispatch["source"],"dispatch":dispatch,"dispatchBinding":bind(N/"controller-current-core471-r20-source158-cold-r1-dispatch.json"),
 "dispatchRawBase64":base64.b64encode(dispatchBytes).decode(),"currentNumericObservations":observations,
 "allCurrentNumericObservationsAbsent":True,"locks":locks,"managedLeaseBinding":managedBinding,
 "managedLeaseRawBase64":base64.b64encode(managedRaw).decode(),"managedLeaseFinished":True,
 "phaseNodes":nodes,"selectedNodeCount":len(nodes),"selectedFileCount":len(selectedNames),"selectedLogicalBytes":total,
 "fullPhaseInventoryComplete":False,"fullPrivateCacheCustodyComplete":False,
 "sourceInputsRehashed":432,"originalContractsRehashed":26,"originalColdCopyRowsRehashed":333,"originalDependencyFilesRehashed":417,
 "sourceBindings":sourceBindings,"pointerBindings":pointers,"nativeDispatched":True,"nativeWaitedCode":nativeClosure["waitedCode"],
 "grammarDispatched":True,"appGrammar":apps,"observedTestMethods":observedMethods,"expectedTestMethods":expectedNames,
 "actualTestCounts":{"observedStarted":len(observedMethods["started"]),"observedPassed":len(observedMethods["passed"]),"observedFailed":len(observedMethods["failed"]),"completionQualified":True},
 "nativeAcceptance":True,"controllerError":None,"budgetSampleCount":len(samples),"lastBudgetSample":last,
 "whichCeilingsExceeded":{"allocated":observed["allocatedBytes"]>limit,"logical":observed["logicalBytes"]>limit},
 "coldResourceHighWater":receipt["coldResourceHighWater"],"historicalAllOwnedChildrenClosed":True,
 "phaseAndOriginalsReadOnly":True,"processObservationNotSignalAuthority":True,
 "qualificationBoundary":"Complete selected actual original successful receipt/budget/full raw log bytes; all471 exact class-qualified original-package methods from40 complete fixtures and99 original App grammar exits verified, actual registered children/controller numeric absence and three locks,432 source/26 contracts/333 copied original inputs/417 dependency files and16 pointers. Exact starts=passes=471, no failed method, and the exact471-tests/zero-failures/zero-unexpected suite are required; no skipped selected method can replace a required passed record. No raw-log normalization or historical18/17 or27/26 anomaly acceptance. Full phase/binary/archive/xattr/sparse custody remains pending; full App typecheck/mounted/device/TestFlight remain NOT_RUN."}
metadataOnly={k:v for k,v in document.items() if k not in {"phaseNodes","dispatchRawBase64","managedLeaseRawBase64"}}
assert len(json.dumps(metadataOnly,sort_keys=True).encode())<=4*1024**2,"bounded diagnostic metadata"
raw=(json.dumps(document,sort_keys=True,separators=(",",":"))+"\n").encode();assert len(raw)<=48*1024**2
compressed=gzip.compress(raw,mtime=0);assert len(compressed)<=49*1024**2
signal.alarm(0)
print(json.dumps({"schema":"pinkha-current-core471-r20-source158-cold-native-terminal-read-transport/1","rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),
 "gzipBytes":len(compressed),"gzipSHA256":hashlib.sha256(compressed).hexdigest(),"gzipBase64":base64.b64encode(compressed).decode(),
 "selectedNodes":len(nodes),"selectedFiles":len(selectedNames),"selectedLogicalBytes":total,"controllerPID":"UNBOUND_ACTUAL_R20_SOURCE158_R1_NATIVE_CONTROLLER_PID",
 "allCurrentNumericObservationsAbsent":True,"allThreeLocksFree":True,"nativeDispatched":True,"fullPrivateCacheCustodyComplete":False},sort_keys=True))
