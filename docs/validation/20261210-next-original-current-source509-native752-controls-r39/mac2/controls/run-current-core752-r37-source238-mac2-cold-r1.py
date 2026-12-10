import pathlib,subprocess,json,hashlib,datetime,os,signal,shutil,collections,re,fcntl,atexit,resource,ctypes,socket,sys,traceback,stat,time
MAC2_NATIVE_BINDINGS={'qualificationSHA256': 'UNBOUND_ROOT_NATIVE752_MAC2_COMPLETE_HOST_HISTORY_PARENT_ADDENDUM_SHA256', 'hostname': 'b9c3396a-d75c-4700-870e-9cb7387c97ae', 'uid': 501, 'projectRoot': 'UNBOUND_ROOT_QUALIFIED_NATIVE752_MAC2_PROJECT_ROOT', 'historicalOriginalRoot': '/Users/m1/builds/pinkha-next-255b921a', 'completeOriginalCustodyQualificationSHA256': 'UNBOUND_ROOT_NATIVE752_EXACT_MAC2_ORIGINAL_CUSTODY_QUALIFICATION_SHA256', 'hostPolicySHA256': 'UNBOUND_ROOT_MAC2_CURRENT_AGENTS_SHA256', 'sourceParentBinding': {'path': 'UNBOUND_ROOT_QUALIFIED_EXISTING_MAC2_PARENT_PATH', 'role': 'EXISTING_QUALIFIED_MAC2_ROOT_PARENT', 'qualificationSHA256': 'UNBOUND_ROOT_FRESH_MAC2_HOST_PARENT_CUSTODY_ADDENDUM_SHA256'}}
assert 'UNBOUND' not in json.dumps(MAC2_NATIVE_BINDINGS,sort_keys=True), 'Source-only Mac2 Native successor: full actual host, historical custody and current Source parent binding remain required'
assert socket.gethostname()==MAC2_NATIVE_BINDINGS['hostname'] and os.getuid()==MAC2_NATIVE_BINDINGS['uid']==501
assert len(MAC2_NATIVE_BINDINGS['qualificationSHA256'])==64 and len(MAC2_NATIVE_BINDINGS['completeOriginalCustodyQualificationSHA256'])==64
# The unchanged historical original-path guards require exact custody at this original root on this host.
# This is an explicit pending capability, never an invented historical proof or path rewrite.
assert MAC2_NATIVE_BINDINGS['projectRoot']==MAC2_NATIVE_BINDINGS['historicalOriginalRoot']
COLD_GRANT_SHA256='UNBOUND_ROOT_NATIVE752_EXECUTION_GRANT_SHA256'
assert re.fullmatch(r"[0-9a-f]{64}",COLD_GRANT_SHA256),"Source-only cold proposal: separate exact Root grant required."
COLD_STARTED=time.monotonic()
COLD_PHASE_SECONDS=1200
COLD_RESOLVE_SECONDS=180
COLD_TEST_SECONDS=600
COLD_DISK=2560*1024**2
COLD_BUILD_DISK_STOP=2048*1024**2
COLD_MEMORY=2048*1024**2
SOURCE_STAGE_BINDINGS={'children': 'UNBOUND_ACTUAL_SOURCE509_CHILDREN', 'observations': 'UNBOUND_ACTUAL_SOURCE509_NUMERIC_OBSERVATIONS', 'closureChildrenField': 'historicalAllSelectedChildrenClosed', 'receipt': {'path': '/Users/m1/builds/pinkha-next-255b921a/current-core752-r37-source238-mac2-preclaim-r1/source-full-package-freeze-core613-r28-source213-r1.json', 'bytes': 'UNBOUND_ACTUAL_SOURCE509_RECEIPT_BYTES', 'sha256': 'UNBOUND_ACTUAL_SOURCE509_RECEIPT_SHA256'}, 'freeze': {'path': '/Users/m1/builds/pinkha-next-255b921a/current-core752-r37-source238-mac2-preclaim-r1/native-source-freeze-r1.json', 'bytes': 'UNBOUND_ACTUAL_SOURCE509_FREEZE_BYTES', 'sha256': 'UNBOUND_ACTUAL_SOURCE509_FREEZE_SHA256'}, 'closure': {'path': '/Users/m1/builds/pinkha-next-255b921a/current-core752-r37-source238-mac2-preclaim-r1/source-full-package-freeze-core613-r28-source213-r1-independent-closure.json', 'bytes': 'UNBOUND_ACTUAL_SOURCE509_CLOSURE_BYTES', 'sha256': 'UNBOUND_ACTUAL_SOURCE509_CLOSURE_SHA256'}}
assert "UNBOUND" not in json.dumps(SOURCE_STAGE_BINDINGS,sort_keys=True), "Source-only template: actual full package source phase and independent closure required."
HEADING_ROOT_PROOF={"bytes":1325339,"path":"/Users/m1/builds/pinkha-next-255b921a/heading-hierarchy-native/root-complete-verification-r1.json","sha256":"a590ee82e46b7d866f13356fd81abb6f97f717d2f345dcdcf31ca4753e175c6a"}
assert all("UNBOUND" not in HEADING_ROOT_PROOF[k] for k in ("path","sha256")) and HEADING_ROOT_PROOF["bytes"]>0, "Source-only template: actual independent Heading Root proof and separate native grant required."
STUDY_ROOT_PROOF={"bytes":1759484,"path":"/Users/m1/builds/pinkha-next-255b921a/source-study-native/root-complete-verification-r1.json","sha256":"9fda393fadbd882fa44b4f406eb3df0e75088ce2ae0fb8a175340a6896dcd9eb"}
EXCERPT_ROOT_PROOF={"bytes":2182927,"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1.json","sha256":"d164b9f5a305f6c085d20c67d2ca43ac9a29622f1365e22ef6dbf346fda0d9fe"}
root=pathlib.Path(MAC2_NATIVE_BINDINGS['projectRoot'])/'current-core752-r37-source238-mac2'
nativeRoot=root.parent/'current-core752-r37-source238-mac2-native'
evidence=nativeRoot/'mac2-current-core752-r37-source238-mac2-cold-r1'
evidence.mkdir(parents=True,exist_ok=False)
base=root/"Modules/PinkhaKit"
oldWarmCache=pathlib.Path("/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review")
oldDownloads=pathlib.Path("/Users/m1/caches/pinkha-next-255b921a-outline-filter")
assert not os.path.lexists(oldWarmCache),"Old warm-path observation changed; no recreation or inferred ownership."
oldDownloadsStat=oldDownloads.lstat()
assert stat.S_ISDIR(oldDownloadsStat.st_mode) and not oldDownloads.is_symlink()
oldDownloadsBefore=(oldDownloadsStat.st_dev,oldDownloadsStat.st_ino,oldDownloadsStat.st_mode,oldDownloadsStat.st_uid,oldDownloadsStat.st_gid,oldDownloadsStat.st_mtime_ns)
cache=evidence/"private-cache/scratch"
downloads=evidence/"private-cache/downloads"
buildBase=evidence/"original-package/PinkhaKit"
coldControls=nativeRoot/"research-study-core112-cold-r1-control-inputs"
grantPath=coldControls/"root-one-research-study-core112-native-allocation-r1.json"
grantStat=grantPath.lstat()
assert stat.S_ISREG(grantStat.st_mode) and not grantPath.is_symlink() and grantStat.st_size<=65536
grantRaw=grantPath.read_bytes()
assert hashlib.sha256(grantRaw).hexdigest()==COLD_GRANT_SHA256
assert not os.path.lexists(cache) and not os.path.lexists(downloads) and not os.path.lexists(buildBase)
lease=(root.parent/".research-native.lock").open("a+")
fcntl.flock(lease.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
source='417c17a4c6636ce48648e7d4785171060133a116'
expectedKit="fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
apps=[root/name for name in ['AnyTypeTests/Services/MediaCacheHeatingServiceTests.swift', 'AnyTypeTests/Services/PendingShareRetryTests.swift', 'AnyTypeTests/Services/PendingShareStorageTests.swift', 'Anytype/Sources/Pinkha/Authoring/Export/PinkhaNativeDocumentExporter.swift', 'Anytype/Sources/Pinkha/Authoring/Footnotes/PinkhaFootnoteNavigatorView.swift', 'Anytype/Sources/Pinkha/Authoring/Footnotes/PinkhaNativeFootnoteNavigator.swift', 'Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift', 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringNativeHost.swift', 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift', 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaDocumentAssociationsView.swift', 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaDocumentLinkOccurrencesView.swift', 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeBlockQuestions.swift', 'Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeHeadingDestination.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaDocumentReferenceComparisonView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchBlockQuestionsView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchCitationReviewView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchEditors.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchExcerptFindView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionReviewView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionStudyView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSharedDocumentsView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSourceQuestionsView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSourceStudyView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchTopicDocumentsView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchTopicQuestionsView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift', 'Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonView.swift', 'Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaNativeRevisionController.swift', 'Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaRevisionHistoryView.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Date/Coordinator/PropertyCalendarCoordinatorView.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Date/Coordinator/PropertyCalendarCoordinatorViewModel.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Date/PropertyCalendarView.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Date/PropertyCalendarViewModel.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Object/Coordinator/ObjectPropertyListCoordinatorView.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Object/Coordinator/ObjectPropertyListCoordinatorViewModel.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Object/ObjectPropertyListView.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Object/ObjectPropertyListViewModel.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/PropertyOptionSettings/PropertyOptionSettingsView.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/PropertyOptionSettings/PropertyOptionSettingsViewModel.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Select/Coordinator/SelectPropertyListCoordinatorView.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Select/Coordinator/SelectPropertyListCoordinatorViewModel.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Select/SelectPropertyListView.swift', 'Anytype/Sources/PresentationLayer/Common/SwiftUI/PropertyDetailsViews/Select/SelectPropertyListViewModel.swift', 'Anytype/Sources/PresentationLayer/Common/UIKit/ImageViewer/ImageViewer/Handlers/FilePreviewMediaHandler.swift', 'Anytype/Sources/PresentationLayer/Common/UIKit/ImageViewer/ImageViewer/Handlers/ImagePreviewMediaHandler.swift', 'Anytype/Sources/PresentationLayer/Flows/HomeWidgetsCoordinator/HomeWidgetsCoordinatorView.swift', 'Anytype/Sources/PresentationLayer/Flows/HomeWidgetsCoordinator/HomeWidgetsCoordinatorViewModel.swift', 'Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorView.swift', 'Anytype/Sources/PresentationLayer/Flows/QuickCapture/QuickCaptureCoordinatorViewModel.swift', 'Anytype/Sources/PresentationLayer/Modules/CreateObjectType/CreateObjectTypeView.swift', 'Anytype/Sources/PresentationLayer/Modules/CreateObjectType/CreateObjectTypeViewModel.swift', 'Anytype/Sources/PresentationLayer/Modules/HomepagePicker/HomepageCreatePickerView.swift', 'Anytype/Sources/PresentationLayer/Modules/HomepagePicker/HomepageCreatePickerViewModel.swift', 'Anytype/Sources/PresentationLayer/Modules/SpaceShare/SpaceShareViewModel.swift', 'Anytype/Sources/PresentationLayer/ObjectCreationSettings/TemplatesCoordinator.swift', 'Anytype/Sources/PresentationLayer/ObjectCreationSettings/Views/Picker/TemplatePickerView.swift', 'Anytype/Sources/PresentationLayer/ObjectCreationSettings/Views/Picker/TemplatePickerViewModel.swift', 'Anytype/Sources/PresentationLayer/ObjectTypeSearch/NewTypeCreation/ObjectTypeInfoView.swift', 'Anytype/Sources/PresentationLayer/ObjectTypeSearch/NewTypeCreation/ObjectTypeInfoViewModel.swift', 'Anytype/Sources/PresentationLayer/ObjectTypeSearch/ObjectTypeSearchView.swift', 'Anytype/Sources/PresentationLayer/ObjectTypeSearch/ObjectTypeSearchViewModel+State.swift', 'Anytype/Sources/PresentationLayer/ObjectTypeSearch/ObjectTypeSearchViewModel.swift', 'Anytype/Sources/PresentationLayer/SpaceSettings/HomePage/HomepageSettingsPickerViewModel.swift', 'Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/File/Audio/Audioplayer/AnytypeAudioPlayer.swift', 'Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/SimpleTable/Block/SimpleTableBlockView.swift', 'Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/TableOfContents/TableOfContentsContentProvider.swift', 'Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/Stylers/TextBlockLeadingView.swift', 'Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockContentView.swift', 'Anytype/Sources/PresentationLayer/TextEditor/EditorPage/EditorPageBlocksStateManager.swift', 'Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Layout/ObjectLayoutPicker.swift', 'Anytype/Sources/PresentationLayer/TextEditor/EditorPage/Views/Settings/Layout/ObjectLayoutPickerViewModel.swift', 'Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/ObjectType/ObjectTypeTemplatePickerView.swift', 'Anytype/Sources/PresentationLayer/TextEditor/Set/Views/Popups/ObjectType/ObjectTypeTemplatePickerViewModel.swift', 'Anytype/Sources/ServiceLayer/CrossSpaceParticipants/CrossSpaceParticipantsStorage.swift', 'Anytype/Sources/ServiceLayer/CrossSpaceTypes/CrossSpaceTypesStorage.swift', 'Anytype/Sources/ServiceLayer/FileLimitsStorage/FileLimitsStorage.swift', 'Anytype/Sources/ServiceLayer/MediaCacheHeating/MediaCacheHeatingService.swift', 'Anytype/Sources/ServiceLayer/ObjectsUnread/ObjectsWithUnreadDiscussionsSubscription.swift', 'Anytype/Sources/ServiceLayer/P2PStatus/P2PStatusStorage.swift', 'Anytype/Sources/ServiceLayer/ParticipantSpaceStorage/ParticipantSpacesStorage.swift', 'Anytype/Sources/ServiceLayer/PendingShare/PendingShareRetryService.swift', 'Anytype/Sources/ServiceLayer/PendingShare/PendingShareStorage.swift', 'Anytype/Sources/ServiceLayer/ProfileStorage/ProfileStorage.swift', 'Anytype/Sources/ServiceLayer/PropertyStorage/PropertyDetailsStorage.swift', 'Anytype/Sources/ServiceLayer/ServicesDI.swift', 'Anytype/Sources/ServiceLayer/Subscriptions/Tree/TreeSubscriptionManager.swift', 'Anytype/Sources/ServiceLayer/SyncStatus/SyncStatusStorage.swift', 'AnytypeTests/AnytypeAudioPlayerNotificationOwnershipTests.swift', 'AnytypeTests/HomeWidgetsHomepagePresentationLifetimeTests.swift', 'AnytypeTests/HomepageCreateOperationLifetimeTests.swift', 'AnytypeTests/HomepageSettingsPickerSearchLifetimeTests.swift', 'AnytypeTests/ObjectLayoutPickerOperationLifetimeTests.swift', 'AnytypeTests/ObjectLayoutPickerSubscriptionLifetimeTests.swift', 'AnytypeTests/ObjectPropertyListConfirmationLifetimeTests.swift', 'AnytypeTests/ObjectPropertyListOperationLifetimeTests.swift', 'AnytypeTests/ObjectPropertyListSearchLifetimeTests.swift', 'AnytypeTests/ObjectTypeCreationSubmissionTests.swift', 'AnytypeTests/ObjectTypeManagementLifetimeTests.swift', 'AnytypeTests/ObjectTypeManagementPresentationTests.swift', 'AnytypeTests/ObjectTypeSearchLifetimeTests.swift', 'AnytypeTests/ObjectTypeSelectionLifetimeTests.swift', 'AnytypeTests/ObjectTypeTemplateCatalogNavigationTests.swift', 'AnytypeTests/ObjectTypeTemplateOperationLifetimeTests.swift', 'AnytypeTests/ObjectTypeTemplateSubscriptionLifetimeTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaAuthoringLibraryNavigationLifetimeTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaAuthoringLibraryNavigationTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaBlockQuestionStudyPresentationTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaDocumentOutlineFocusTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaDocumentSectionContentsTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaDocumentSectionSourceReviewTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaDocumentSourceOccurrenceReviewTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaFootnoteNavigatorPresentationTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeBlockQuestionsTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeDocumentExportFileNameTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeDocumentLinkOccurrencesTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeHeadingDestinationTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeRevisionNameRemovalTests.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeTextColorCrossFormatTests.swift', 'AnytypeTests/PinkhaDocumentSectionLinkReviewPresentationTests.swift', 'AnytypeTests/PinkhaDocumentSectionSearchPresentationTests.swift', 'AnytypeTests/PinkhaResearchCitationComparisonLifetimeTests.swift', 'AnytypeTests/PinkhaResearchExcerptFindComparisonPresentationTests.swift', 'AnytypeTests/PinkhaResearchQuotePlanPresentationTests.swift', 'AnytypeTests/PinkhaResearchSourceStudyComparisonSessionTests.swift', 'AnytypeTests/PinkhaResearchSourceStudyQuestionLifetimeTests.swift', 'AnytypeTests/PinkhaResearchTopicDocumentOverlapPresentationTests.swift', 'AnytypeTests/PinkhaResearchTopicQuestionOverlapPresentationTests.swift', 'AnytypeTests/PinkhaSourceComparisonDifferenceReviewPresentationTests.swift', 'AnytypeTests/PreviewMediaCachePathTests.swift', 'AnytypeTests/PropertyCalendarOperationLifetimeTests.swift', 'AnytypeTests/PropertyCalendarPresentationLifetimeTests.swift', 'AnytypeTests/PropertyOptionSettingsOperationLifetimeTests.swift', 'AnytypeTests/SelectPropertyListOperationLifetimeTests.swift', 'AnytypeTests/SelectPropertyListSubscriptionLifetimeTests.swift', 'AnytypeTests/Services/CrossSpaceParticipantsStorageLifecycleTests.swift', 'AnytypeTests/Services/CrossSpaceTypesStorageLifecycleTests.swift', 'AnytypeTests/Services/FileLimitsStorageEventsTests.swift', 'AnytypeTests/Services/ObjectsWithUnreadDiscussionsSubscriptionLifecycleTests.swift', 'AnytypeTests/Services/P2PStatusStorageLifecycleTests.swift', 'AnytypeTests/Services/ParticipantSpacesStorageLifecycleTests.swift', 'AnytypeTests/Services/ProfileStorageLifecycleTests.swift', 'AnytypeTests/Services/PropertyDetailsStorageSnapshotTests.swift', 'AnytypeTests/Services/QuickCaptureDraftActionLifetimeTests.swift', 'AnytypeTests/Services/QuickCaptureSendLifetimeTests.swift', 'AnytypeTests/Services/QuickCaptureSpaceConflictConfirmationTests.swift', 'AnytypeTests/Services/QuickCaptureSubscriptionLifetimeTests.swift', 'AnytypeTests/Services/SyncStatusStorageLifecycleTests.swift', 'AnytypeTests/Services/TreeSubscriptionManagerRecoveryTests.swift', 'AnytypeTests/SimpleTableSubscriptionLifetimeTests.swift', 'AnytypeTests/TableOfContentsContentProviderTests.swift', 'AnytypeTests/TemplateCatalogNavigationLifetimeTests.swift', 'AnytypeTests/TemplatePickerApplyLifetimeTests.swift', 'AnytypeTests/TemplatePickerCatalogNavigationTests.swift', 'AnytypeTests/TemplatePickerPresentationLifetimeTests.swift', 'AnytypeTests/TemplatePickerSelectionLifetimeTests.swift', 'AnytypeTests/TextBlockLeadingActionLifetimeTests.swift']]
def save_progress(stage, data=None):
 entry={"stage":stage,"time":datetime.datetime.now(datetime.timezone.utc).isoformat(),"data":data}
 with (evidence/"progress.jsonl").open("a") as f:f.write(json.dumps(entry,sort_keys=True)+"\n")
def exception_hook(kind,value,tb):
 current=globals().get("receipt",{"source":source})
 current["controllerError"]={"type":kind.__name__,"message":str(value),"traceback":"".join(traceback.format_exception(kind,value,tb))}
 current["nativeDispatched"]=bool(current.get("nativeDispatched")) or any(label=="Original full PinkhaKit Core112" for label,child in globals().get("ownedChildren",[]))
 current["controllerErrorAt"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
 (evidence/"controller-error.json").write_text(json.dumps(current,indent=2,sort_keys=True))
 sys.__excepthook__(kind,value,tb)
sys.excepthook=exception_hook
def run(cmd,t=20):
 save_progress("query-start",{"command":cmd,"timeout":t})
 try:
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=t)
  value={"code":r.returncode,"stdout":r.stdout,"stderr":r.stderr}
  save_progress("query-end",{"command":cmd,"code":r.returncode})
  return value
 except subprocess.TimeoutExpired:
  save_progress("query-timeout",{"command":cmd,"timeout":t})
  raise
def output(cmd,t=20):
 value=run(cmd,t)
 assert value["code"]==0,value
 return value["stdout"]
libproc=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
libproc.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int]
libproc.proc_listpids.restype=ctypes.c_int
try:
 kernelPIDCapacity=int(output(["/usr/sbin/sysctl","-n","kern.maxproc"]).strip())+1024
 if not 0<kernelPIDCapacity<1000000:raise ValueError("unexpected observation capacity")
except Exception as error:
 kernelPIDCapacity=1000000 # bounded4MiB observation buffer, not an OS/process admission gate
 save_progress("numeric-capacity-observation-unavailable",{"error":repr(error)})
def direct_pids(kind,ident,allow_empty=False):
 buffer=(ctypes.c_int*kernelPIDCapacity)()
 ctypes.set_errno(0)
 count=libproc.proc_listpids(kind,ident,buffer,ctypes.sizeof(buffer))
 error=ctypes.get_errno()
 assert count>=0 and count<ctypes.sizeof(buffer) and count%ctypes.sizeof(ctypes.c_int)==0,(kind,count,error)
 assert count>0 or allow_empty,(kind,count,error)
 raw=list(buffer)[:count//ctypes.sizeof(ctypes.c_int)]
 values=sorted({pid for pid in raw if pid>0})
 assert len(values)==len([pid for pid in raw if pid>0])
 return {"kind":kind,"typeinfo":ident,"returnedBytes":count,"bufferBytes":ctypes.sizeof(buffer),"errno":error,"pids":values}
def observed_native_state():
 allBefore=direct_pids(1,0)
 effective=direct_pids(4,os.geteuid())
 real=direct_pids(5,os.getuid())
 allAfter=direct_pids(1,0)
 assert all(os.getpid() in row["pids"] for row in [allBefore,effective,real,allAfter])
 uidPIDs=set(effective["pids"])|set(real["pids"])
 return {"numericSource":"Installed Darwin libproc.proc_listpids, ALL1/UID4/RUID5; returned bytes, complete bounded buffers, ownPID present; conservative UID/RUID union and maximum bracketing global count.",
 "uid":os.getuid(),"effectiveUID":os.geteuid(),"ownUIDCount":len(uidPIDs),
 "totalCount":max(len(allBefore["pids"]),len(allAfter["pids"])),
 "allBefore":allBefore,"effectiveUIDPIDs":effective,"realUIDPIDs":real,"allAfter":allAfter,
 "native":[],"namedInventoryComplete":False,
 "namedInventoryNote":"UNKNOWN; no inference that foreign jobs are absent. Lease identities, exclusive owned cache/workspace locks, exact prior bundle custody, fixed owner route and current actual memory/disk budgets establish scoped admission; numeric process observations are diagnostic only."}

def native_state():
 try:return observed_native_state()
 except Exception as error:return {"numericObservationError":repr(error),"ownUIDCount":None,"totalCount":None,"namedInventoryComplete":False,"policy":"Diagnostic UNKNOWN; no headcount admission inference or gate."}

import tarfile
files=sorted(p for p in base.rglob("*") if p.is_file() and ".build" not in p.parts and ".swiftpm" not in p.parts)+apps
def manifest():
 return {str(p.relative_to(root)):{"size":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in files}
configsPaths=[root/".swiftpm/configuration/mirrors.json",base/".swiftpm/configuration/mirrors.json"]
def configs():
 result={}
 for p in configsPaths:
  try:pointerStat=p.lstat()
  except FileNotFoundError:pointerStat=None
  if pointerStat is None:
   result[str(p.relative_to(root))]=None
  else:
   assert stat.S_ISREG(pointerStat.st_mode) and not p.is_symlink(),{"unexpectedPointerType":str(p),"mode":pointerStat.st_mode}
   pointerRaw=p.read_bytes()
   assert len(pointerRaw)==pointerStat.st_size,{"pointerSizeChanged":str(p)}
   result[str(p.relative_to(root))]=hashlib.sha256(pointerRaw).hexdigest()
 return result
assert output(["git","-C",str(root),"rev-parse","HEAD"]).strip()==source
assert output(["git","-C",str(root),"status","--porcelain"]) in ("", "?? .storage-pin\n")
ownedPin=root/".storage-pin"
ownedPinBefore=ownedPin.read_bytes()
(evidence/"owned-storage-pin.txt").write_bytes(ownedPinBefore)
assert expectedKit in (base/"Package.swift").read_text()
dep=None # Bound from the single actual original private checkout after cold resolve.
previousRoot=root.parent/"topic-questions-native"
previousPhase=previousRoot/"mac1-topic-questions-r4-third-refusal-preserved"
previousReceiptPath=previousPhase/"receipt.json"
assert hashlib.sha256(previousReceiptPath.read_bytes()).hexdigest()=="c60f21e48090e21909698e56a060f085ee60e798ecbadf1b19e01db60f872601"
previousReceipt=json.loads(previousReceiptPath.read_bytes())
assert previousReceipt["source"]=="c9fea61d2b88456051c58fc858280208ba6ccd18"
assert previousReceipt["nativeAcceptance"] and previousReceipt["exitCode"]==0
assert len(previousReceipt["startedMethods"])==10 and collections.Counter(previousReceipt["passedMethods"])==collections.Counter(previousReceipt["startedMethods"]) and len(set(previousReceipt["passedMethods"]))==10
assert previousReceipt["nativeProcessClosureVerified"] and not previousReceipt["ownNativeAfter"]
assert previousReceipt["inputsUnchanged"] and previousReceipt["dependencyUnchanged"] and previousReceipt["configurationUnchanged"]
assert previousReceipt["managedLeaseClosure"]["verified"] and len(previousReceipt["managedLeaseClosure"]["children"])==4
assert all(row["verified"] for row in previousReceipt["managedLeaseClosure"]["children"])
assert len(previousReceipt["appGrammar"])==3 and all(row["exitCode"]==0 for row in previousReceipt["appGrammar"])
(evidence/"prior-topic10-receipt.json").write_bytes(previousReceiptPath.read_bytes())
previousPacket=previousRoot/"topic-questions-c9fea61-evidence-r2.tar.gz"
previousSHA=hashlib.sha256(previousPacket.read_bytes()).hexdigest()
assert previousPacket.stat().st_size==46328644 and previousSHA=="aaa251acdca979724ee933ff68d60df846cf5c9f19e72da8827ba4b0527bf3c1"
priorManifestPath=previousPhase/"binary-manifest.json"
priorManifest=json.loads(priorManifestPath.read_text())
assert hashlib.sha256(priorManifestPath.read_bytes()).hexdigest()=="842f609f976f0d1f4c671ceede9fb2381567a2c2aac93aa92392f58c09a19cac"
assert len(priorManifest)==38
for priorBundle in [previousPhase/"PinkhaKitTests.xctest"]:
 assert {str(p.relative_to(priorBundle)) for p in priorBundle.rglob("*") if p.is_file() or p.is_symlink()}==set(priorManifest)
for name,value in priorManifest.items():
 for bundle in [previousPhase/"PinkhaKitTests.xctest"]:
  p=bundle/name
  if "sha256" in value:
   assert stat.S_ISREG(p.lstat().st_mode) and not p.is_symlink(), ("prior regular member type",str(p))
   assert p.stat().st_size==value["size"] and hashlib.sha256(p.read_bytes()).hexdigest()==value["sha256"]
   assert p.stat().st_mode & 0o777 == value["mode"]
  elif "symlink" in value:assert os.readlink(p)==value["symlink"]
(evidence/"prior-topic10-binary-manifest.json").write_bytes(priorManifestPath.read_bytes())
previousClosurePath=previousPhase/"independent-readback-r4/receipt.json"
assert hashlib.sha256(previousClosurePath.read_bytes()).hexdigest()=="d345a8416d6186ccff8a63579b394c354cc111659457ab58f529198fbd4a574f"
(evidence/"prior-topic10-independent-closure.json").write_bytes(previousClosurePath.read_bytes())
# The prior Topic independent receipt binds all actual identities; no separate numeric supplement exists for this phase.
finishedLeasePath=pathlib.Path("/Users/m1/.local/state/mac-storage/leases/57f12c40ae032809ff31fd78.direct-swiftpm.json")
assert hashlib.sha256(finishedLeasePath.read_bytes()).hexdigest()=="f677b99d51292077e7b2630b56c122b54271b7f8a87b7d1365a30f5301538652"
finishedLease=json.loads(finishedLeasePath.read_bytes())
assert finishedLease["state"]=="finished"
(evidence/"prior-topic10-managed-finished-lease.json").write_bytes(finishedLeasePath.read_bytes())
historicalRoot=root.parent/"document-comparison-native"
failedPacket=historicalRoot/"document-comparison-d959aa2-compile-failure-r1.tar.gz"
assert failedPacket.stat().st_size==22226030 and hashlib.sha256(failedPacket.read_bytes()).hexdigest()=="fc689b903ae2164bf9edf181a164477a2d66bb0fe1d448a3393e5335d8c79f5e"
comparisonPacket=historicalRoot/"document-comparison-2d6cd6c-evidence.tar.gz"
assert comparisonPacket.stat().st_size==34775471 and hashlib.sha256(comparisonPacket.read_bytes()).hexdigest()=="a0fb39d2ec445091973cd0537da091b3a04094f5670130061f0610a2e2b73295"
# Historical failed/successful comparison packets remain immutable. Only the
# most recent executed ExcerptFind 38 is the current live cache witness.

rootProofPath=previousRoot/"root-complete-verification-r1.json"
assert hashlib.sha256(rootProofPath.read_bytes()).hexdigest()=="1673c17cd8f1c2e08ad62cbcc40131b09a5101a63e8d83a346a9392e3fde2e2a"
(evidence/"prior-topic10-root-proof.json").write_bytes(rootProofPath.read_bytes())

# The accepted HeadingHierarchy phase remains sealed historical custody; ExcerptFind below is the current live-cache witness.
acceptedHeadingRoot=root.parent/"heading-hierarchy-native"
acceptedHeadingPhase=acceptedHeadingRoot/"mac1-heading-hierarchy-r1-warm"
acceptedHeadingReceiptPath=acceptedHeadingPhase/"receipt.json"
acceptedHeadingReceiptRaw=acceptedHeadingReceiptPath.read_bytes()
assert hashlib.sha256(acceptedHeadingReceiptRaw).hexdigest()=="9c2aa72a1cd25c2b1cb17d5d837f4636096a4fbad435256a9f337c3f928a3e71"
acceptedHeadingReceipt=json.loads(acceptedHeadingReceiptRaw)
assert acceptedHeadingReceipt["source"]=="13f560c0b66480eb959834557b87274ee84281a5"
assert acceptedHeadingReceipt["nativeAcceptance"] and acceptedHeadingReceipt["exitCode"]==0
assert acceptedHeadingReceipt["sourceCount"]==295 and acceptedHeadingReceipt["dependencyCount"]==417
assert acceptedHeadingReceipt["inputsUnchanged"] and acceptedHeadingReceipt["dependencyUnchanged"] and acceptedHeadingReceipt["configurationUnchanged"]
assert acceptedHeadingReceipt["nativeProcessClosureVerified"] and not acceptedHeadingReceipt["ownNativeAfter"]
assert acceptedHeadingReceipt["managedLeaseClosure"]["verified"] and len(acceptedHeadingReceipt["managedLeaseClosure"]["children"])==4
assert all(row["verified"] for row in acceptedHeadingReceipt["managedLeaseClosure"]["children"])
assert len(acceptedHeadingReceipt["appGrammar"])==3 and all(row["exitCode"]==0 and row["closureVerified"] for row in acceptedHeadingReceipt["appGrammar"])
acceptedHeadingInputPath=root.parent/"source-study-native/prior-heading-hierarchy-root-verification-inputs.json"
acceptedHeadingInputRaw=acceptedHeadingInputPath.read_bytes()
assert hashlib.sha256(acceptedHeadingInputRaw).hexdigest()=="19c49b8526a8b05d6dcb02aa7f737250d03f04bf414aebb0e0df4eb7cf572c60"
acceptedHeadingInput=json.loads(acceptedHeadingInputRaw)
assert acceptedHeadingInput["schema"]=="pinkha-heading-hierarchy-root-verification-inputs/1"
assert acceptedHeadingInput["nativeSource"]==acceptedHeadingReceipt["source"]
assert len(acceptedHeadingInput["native"]["expectedMethods"])==10
assert collections.Counter(acceptedHeadingReceipt["startedMethods"])==collections.Counter(acceptedHeadingReceipt["passedMethods"])==collections.Counter(acceptedHeadingInput["native"]["expectedMethods"])
assert [row["path"] for row in acceptedHeadingReceipt["appGrammar"]]==[row["path"] for row in acceptedHeadingInput["native"]["AppGrammar"]]
acceptedHeadingPacket=acceptedHeadingRoot/"heading-hierarchy-13f560-evidence-r1.tar.gz"
assert acceptedHeadingPacket.stat().st_size==62247698 and hashlib.sha256(acceptedHeadingPacket.read_bytes()).hexdigest()=="a9540e436136abfc68d41187e55c9d3caae35f605ca153fa8571968d66bb4d0a"
acceptedHeadingRootProofPath=pathlib.Path(HEADING_ROOT_PROOF["path"])
acceptedHeadingRootProofRaw=acceptedHeadingRootProofPath.read_bytes()
assert len(acceptedHeadingRootProofRaw)==HEADING_ROOT_PROOF["bytes"] and hashlib.sha256(acceptedHeadingRootProofRaw).hexdigest()==HEADING_ROOT_PROOF["sha256"]
acceptedHeadingRootProof=json.loads(acceptedHeadingRootProofRaw)
assert acceptedHeadingRootProof["schema"]=="pinkha-root-heading-hierarchy-complete-verification/1" and acceptedHeadingRootProof["status"]=="PASS_READ_ONLY_COMPONENT_CUSTODY"
assert acceptedHeadingRootProof["source"]==acceptedHeadingReceipt["source"] and acceptedHeadingRootProof["actualNativePassed"]==10 and acceptedHeadingRootProof["actualNativeFailed"]==0
assert acceptedHeadingRootProof["sourceGitBindings"]==295 and acceptedHeadingRootProof["originalKitGitBindings"]==417 and acceptedHeadingRootProof["originalContractGitBindings"]==10 and acceptedHeadingRootProof["binaryFiles"]==38
assert acceptedHeadingRootProof["allRegularEntriesIncludingNested"]==3622 and not acceptedHeadingRootProof["nativeReplay"] and not acceptedHeadingRootProof["cacheMutation"]
assert len(acceptedHeadingRootProof["actualAppGrammarOnly"])==3 and acceptedHeadingRootProof["fullAppTypecheckRuntimeDevice"]=="NOT_RUN"
acceptedHeadingRootClosurePath=acceptedHeadingRoot/"root-complete-verification-r1-independent-closure.json"
acceptedHeadingRootClosureRaw=acceptedHeadingRootClosurePath.read_bytes()
assert len(acceptedHeadingRootClosureRaw)==6559 and hashlib.sha256(acceptedHeadingRootClosureRaw).hexdigest()=="7f73e50c4a04a195d6a8600e3b937d5031b196cb4a40cb9c2e9891c28450980c"
acceptedHeadingRootClosure=json.loads(acceptedHeadingRootClosureRaw)
assert acceptedHeadingRootClosure["schema"]=="pinkha-root-heading-complete-independent-closure/1" and acceptedHeadingRootClosure["status"]=="ACTUAL_ROOT_VERIFIER_CLOSED_AND_PROOF_EXACT"
assert acceptedHeadingRootClosure["rootProof"]==HEADING_ROOT_PROOF and acceptedHeadingRootClosure["rootProofUnchanged"]
assert acceptedHeadingRootClosure["closedGitChildren"]==23 and len(acceptedHeadingRootProof["ownGitRetired"])==23 and not acceptedHeadingRootProof["ownGitActive"]
assert acceptedHeadingRootClosure["allCurrentNumericIdentitiesAbsent"] and len(acceptedHeadingRootClosure["currentNumericObservations"])==24
assert all(row["pidProbe"]==row["groupProbe"]=="ESRCH" and not row["numericGroup"] and row["observationOnly"] and row["signalAuthority"] is False for row in acceptedHeadingRootClosure["currentNumericObservations"])
assert len(acceptedHeadingRootClosure["locks"])==3 and all(row["exclusiveProbe"]=="FREE" for row in acceptedHeadingRootClosure["locks"])
assert not acceptedHeadingRootClosure["nativeReplay"] and not acceptedHeadingRootClosure["cacheMutation"] and not acceptedHeadingRootClosure["sourceMutation"]
(evidence/"prior-heading-hierarchy10-root-independent-closure.json").write_bytes(acceptedHeadingRootClosureRaw)

acceptedHeadingManifestPath=acceptedHeadingPhase/"binary-manifest.json"
acceptedHeadingManifestRaw=acceptedHeadingManifestPath.read_bytes()
assert hashlib.sha256(acceptedHeadingManifestRaw).hexdigest()=="a3a27f1c66c676ea10cf2b04ff2991e0303bc8ac950a202cb48fb55add37a29f"
acceptedHeadingManifest=json.loads(acceptedHeadingManifestRaw);assert len(acceptedHeadingManifest)==38
for acceptedBundle in [acceptedHeadingPhase/"PinkhaKitTests.xctest"]:
 assert {str(p.relative_to(acceptedBundle)) for p in acceptedBundle.rglob("*") if p.is_file() or p.is_symlink()}==set(acceptedHeadingManifest)
 for name,value in acceptedHeadingManifest.items():
  p=acceptedBundle/name
  if "sha256" in value:
   assert stat.S_ISREG(p.lstat().st_mode) and not p.is_symlink(),("accepted Heading regular member type",str(p))
   assert p.stat().st_size==value["size"] and hashlib.sha256(p.read_bytes()).hexdigest()==value["sha256"]
   assert p.stat().st_mode & 0o777 == value["mode"]
  elif "symlink" in value:assert p.is_symlink() and os.readlink(p)==value["symlink"]
acceptedHeadingClosurePath=acceptedHeadingPhase/"independent-readback-r1/receipt.json"
assert hashlib.sha256(acceptedHeadingClosurePath.read_bytes()).hexdigest()=="f7f82877dff62746be9c012fc2cba72112f53e8f1b53bc1cf4c0568c59292b99"
acceptedHeadingClosure=json.loads(acceptedHeadingClosurePath.read_bytes())
assert acceptedHeadingClosure["finitePhaseClosed"] and acceptedHeadingClosure["allCurrentNumericObservationsAbsent"] and acceptedHeadingClosure["sealedAndLiveBinaryFiles"]==38
assert len(acceptedHeadingClosure["locks"])==3 and all(row["free"] for row in acceptedHeadingClosure["locks"])
acceptedHeadingSealClosurePath=acceptedHeadingRoot/"success-seal-r1-independent-closure.json"
assert hashlib.sha256(acceptedHeadingSealClosurePath.read_bytes()).hexdigest()=="a2878e57cbfd7729ffa9e3d45c47235dc286bf321e1d947ebec33f3fab3fb8f0"
acceptedHeadingSealClosure=json.loads(acceptedHeadingSealClosurePath.read_bytes())
assert acceptedHeadingSealClosure["sealerFinitePhaseClosed"] and acceptedHeadingSealClosure["allCurrentNumericObservationsAbsent"]
assert acceptedHeadingSealClosure["custodyLeaseState"]=="finished" and acceptedHeadingSealClosure["custodyLeaseClosureState"]=="verified"
assert acceptedHeadingSealClosure["packet"]["sha256"]=="a9540e436136abfc68d41187e55c9d3caae35f605ca153fa8571968d66bb4d0a"
assert acceptedHeadingSealClosure["packet"]["members"]==960 and acceptedHeadingSealClosure["packet"]["indexedFiles"]==959
for name,binding in [
 ("managed-finished-lease",acceptedHeadingClosure["managedLease"]),
 ("custody-finished-lease",acceptedHeadingSealClosure["custodyLease"]),
 ("log",acceptedHeadingClosure["log"]),
 ("sealer-receipt",acceptedHeadingSealClosure["sealerReceipt"])]:
 p=pathlib.Path(binding["path"]);raw=p.read_bytes()
 assert len(raw)==binding["bytes"] and hashlib.sha256(raw).hexdigest()==binding["sha256"]
 if name.endswith("finished-lease"):
  value=json.loads(raw);assert value["state"]=="finished" and value["closure_state"]=="verified"
 (evidence/("prior-heading-hierarchy10-"+name+".json")).write_bytes(raw)
for name,p in [("receipt",acceptedHeadingReceiptPath),("binary-manifest",acceptedHeadingManifestPath),("independent-closure",acceptedHeadingClosurePath),("sealer-independent-closure",acceptedHeadingSealClosurePath),("root-proof",acceptedHeadingRootProofPath),("input-map",acceptedHeadingInputPath)]:
 (evidence/("prior-heading-hierarchy10-"+name+".json")).write_bytes(p.read_bytes())
acceptedHeadingSource=root.parent/"heading-hierarchy"
acceptedHeadingPointerPaths=[acceptedHeadingSource/"Modules/PinkhaKit/Package.swift",acceptedHeadingSource/"Modules/PinkhaKit/Package.resolved",acceptedHeadingSource/".swiftpm/configuration/mirrors.json",acceptedHeadingSource/"Modules/PinkhaKit/.swiftpm/configuration/mirrors.json"]
acceptedHeadingPointersBefore={}
for p in acceptedHeadingPointerPaths:
 try:pointerStat=p.lstat()
 except FileNotFoundError:pointerStat=None
 if pointerStat is None:
  acceptedHeadingPointersBefore[str(p)]=None
 else:
  assert stat.S_ISREG(pointerStat.st_mode) and not p.is_symlink(),{"unexpectedPointerType":str(p),"mode":pointerStat.st_mode}
  pointerRaw=p.read_bytes()
  assert len(pointerRaw)==pointerStat.st_size,{"pointerSizeChanged":str(p)}
  acceptedHeadingPointersBefore[str(p)]={"sha256":hashlib.sha256(pointerRaw).hexdigest(),"bytes":len(pointerRaw)}
assert acceptedHeadingPointersBefore=={
 str(acceptedHeadingPointerPaths[0]):{"bytes":1374,"sha256":"66ec6f52a4b31f7666807fb5ecf6c69ab7d12ef5be7d678371377c88ac30d123"},
 str(acceptedHeadingPointerPaths[1]):{"bytes":380,"sha256":"d0b15230b4092f4042e42e4119b65b0b88219352c772ed908df33e8380c14f3e"},
 str(acceptedHeadingPointerPaths[2]):None,str(acceptedHeadingPointerPaths[3]):None}
(evidence/"prior-heading-hierarchy10-pointers-before.json").write_text(json.dumps(acceptedHeadingPointersBefore,indent=2,sort_keys=True))

# The accepted SourceStudy phase remains sealed historical custody; its full packet and all earlier failures stay immutable.
acceptedStudyRoot=root.parent/"source-study-native"
acceptedStudyPhase=acceptedStudyRoot/"mac1-source-study-r1-warm"
acceptedStudyReceiptPath=acceptedStudyPhase/"receipt.json"
acceptedStudyReceiptRaw=acceptedStudyReceiptPath.read_bytes()
assert hashlib.sha256(acceptedStudyReceiptRaw).hexdigest()=="a832ba040e4c660bfe6dff55a1feee09c61c5363367eb2ce83faa65d0605a438"
acceptedStudyReceipt=json.loads(acceptedStudyReceiptRaw)
assert acceptedStudyReceipt["source"]=="22302a3bc44717d13f1d65f14658fd886d0a40a8"
assert acceptedStudyReceipt["nativeAcceptance"] and acceptedStudyReceipt["exitCode"]==0
assert acceptedStudyReceipt["sourceCount"]==295 and acceptedStudyReceipt["dependencyCount"]==417
assert acceptedStudyReceipt["inputsUnchanged"] and acceptedStudyReceipt["dependencyUnchanged"] and acceptedStudyReceipt["configurationUnchanged"]
assert acceptedStudyReceipt["nativeProcessClosureVerified"] and not acceptedStudyReceipt["ownNativeAfter"]
assert acceptedStudyReceipt["managedLeaseClosure"]["verified"] and len(acceptedStudyReceipt["managedLeaseClosure"]["children"])==4
assert all(row["verified"] for row in acceptedStudyReceipt["managedLeaseClosure"]["children"])
assert len(acceptedStudyReceipt["appGrammar"])==3 and all(row["exitCode"]==0 and row["closureVerified"] for row in acceptedStudyReceipt["appGrammar"])
acceptedStudyInputPath=acceptedStudyRoot/"source-study-22302a3-evidence-r1-metadata/verification-inputs.json"
acceptedStudyInputRaw=acceptedStudyInputPath.read_bytes()
assert hashlib.sha256(acceptedStudyInputRaw).hexdigest()=="e41e3fd1d2950b80217e5212f22b795af9b171e6a5923a446b9e305e8fc3fbfe"
acceptedStudyInput=json.loads(acceptedStudyInputRaw)
assert acceptedStudyInput["schema"]=="pinkha-source-study-root-verification-inputs/1"
assert acceptedStudyInput["nativeSource"]==acceptedStudyReceipt["source"]
assert len(acceptedStudyInput["native"]["expectedMethods"])==10
assert collections.Counter(acceptedStudyReceipt["startedMethods"])==collections.Counter(acceptedStudyReceipt["passedMethods"])==collections.Counter(acceptedStudyInput["native"]["expectedMethods"])
assert [row["path"] for row in acceptedStudyReceipt["appGrammar"]]==[row["path"] for row in acceptedStudyInput["native"]["AppGrammar"]]
acceptedStudyPacket=acceptedStudyRoot/"source-study-22302a3-evidence-r1.tar.gz"
assert acceptedStudyPacket.stat().st_size==79987169 and hashlib.sha256(acceptedStudyPacket.read_bytes()).hexdigest()=="6b9e9403e437713f2112ef44455bcd09fed4e642a0a48d8274353a5c43a02253"
acceptedStudyRootProofPath=pathlib.Path(STUDY_ROOT_PROOF["path"])
acceptedStudyRootProofRaw=acceptedStudyRootProofPath.read_bytes()
assert len(acceptedStudyRootProofRaw)==STUDY_ROOT_PROOF["bytes"] and hashlib.sha256(acceptedStudyRootProofRaw).hexdigest()==STUDY_ROOT_PROOF["sha256"]
acceptedStudyRootProof=json.loads(acceptedStudyRootProofRaw)
assert acceptedStudyRootProof["schema"]=="pinkha-root-source-study-complete-verification/1" and acceptedStudyRootProof["status"]=="PASS_READ_ONLY_COMPONENT_CUSTODY"
assert acceptedStudyRootProof["source"]==acceptedStudyReceipt["source"] and acceptedStudyRootProof["actualNativePassed"]==10 and acceptedStudyRootProof["actualNativeFailed"]==0
assert acceptedStudyRootProof["sourceGitBindings"]==295 and acceptedStudyRootProof["originalKitGitBindings"]==417 and acceptedStudyRootProof["originalContractGitBindings"]==6 and acceptedStudyRootProof["binaryFiles"]==38
assert acceptedStudyRootProof["allEntriesIncludingNested"]==4778 and acceptedStudyRootProof["allRegularEntriesIncludingNested"]==4770 and acceptedStudyRootProof["literalSymlinkEntries"]==8 and acceptedStudyRootProof["frozenGCPRegularFiles"]==283 and not acceptedStudyRootProof["nativeReplay"] and not acceptedStudyRootProof["cacheMutation"]
assert len(acceptedStudyRootProof["actualAppGrammarOnly"])==3 and acceptedStudyRootProof["fullAppTypecheckRuntimeDevice"]=="NOT_RUN"
acceptedStudyRootClosurePath=acceptedStudyRoot/"root-complete-verification-r1-independent-closure.json"
acceptedStudyRootClosureRaw=acceptedStudyRootClosurePath.read_bytes()
assert len(acceptedStudyRootClosureRaw)==6559 and hashlib.sha256(acceptedStudyRootClosureRaw).hexdigest()=="37dbd29ac9a5ea481683ee560c8b88b536fb0e2b3e521caef580e12f7a289a0e"
acceptedStudyRootClosure=json.loads(acceptedStudyRootClosureRaw)
assert acceptedStudyRootClosure["schema"]=="pinkha-root-source-study-complete-independent-closure/1" and acceptedStudyRootClosure["status"]=="ACTUAL_ROOT_VERIFIER_CLOSED_AND_PROOF_EXACT"
assert acceptedStudyRootClosure["rootProof"]==STUDY_ROOT_PROOF and acceptedStudyRootClosure["rootProofUnchanged"]
assert acceptedStudyRootClosure["closedGitChildren"]==23 and len(acceptedStudyRootProof["ownGitRetired"])==23 and not acceptedStudyRootProof["ownGitActive"]
assert acceptedStudyRootClosure["allCurrentNumericIdentitiesAbsent"] and len(acceptedStudyRootClosure["currentNumericObservations"])==24
assert all(row["pidProbe"]==row["groupProbe"]=="ESRCH" and not row["numericGroup"] and row["observationOnly"] and row["signalAuthority"] is False for row in acceptedStudyRootClosure["currentNumericObservations"])
assert len(acceptedStudyRootClosure["locks"])==3 and all(row["exclusiveProbe"]=="FREE" for row in acceptedStudyRootClosure["locks"])
assert not acceptedStudyRootClosure["nativeReplay"] and not acceptedStudyRootClosure["cacheMutation"] and not acceptedStudyRootClosure["sourceMutation"]
(evidence/"prior-source-study10-root-independent-closure.json").write_bytes(acceptedStudyRootClosureRaw)

acceptedStudyManifestPath=acceptedStudyPhase/"binary-manifest.json"
acceptedStudyManifestRaw=acceptedStudyManifestPath.read_bytes()
assert hashlib.sha256(acceptedStudyManifestRaw).hexdigest()=="fe2692ce72bc165e1f8c3cd3a17de13103ce48b60f6624ba380aa241344bbcd4"
acceptedStudyManifest=json.loads(acceptedStudyManifestRaw);assert len(acceptedStudyManifest)==38
for acceptedBundle in [acceptedStudyPhase/"PinkhaKitTests.xctest"]:
 assert {str(p.relative_to(acceptedBundle)) for p in acceptedBundle.rglob("*") if p.is_file() or p.is_symlink()}==set(acceptedStudyManifest)
 for name,value in acceptedStudyManifest.items():
  p=acceptedBundle/name
  if "sha256" in value:
   assert stat.S_ISREG(p.lstat().st_mode) and not p.is_symlink(),("accepted Study regular member type",str(p))
   assert p.stat().st_size==value["size"] and hashlib.sha256(p.read_bytes()).hexdigest()==value["sha256"]
   assert p.stat().st_mode & 0o777 == value["mode"]
  elif "symlink" in value:assert p.is_symlink() and os.readlink(p)==value["symlink"]
acceptedStudyClosurePath=acceptedStudyPhase/"independent-readback-r1/receipt.json"
assert hashlib.sha256(acceptedStudyClosurePath.read_bytes()).hexdigest()=="0f9d6be68313d11250ddc0959678ea8ade79a0e03fd38efe25eeb2738e05ce82"
acceptedStudyClosure=json.loads(acceptedStudyClosurePath.read_bytes())
assert acceptedStudyClosure["finitePhaseClosed"] and acceptedStudyClosure["allCurrentNumericObservationsAbsent"] and acceptedStudyClosure["sealedAndLiveBinaryFiles"]==38
assert len(acceptedStudyClosure["locks"])==3 and all(row["free"] for row in acceptedStudyClosure["locks"])
acceptedStudySealClosurePath=acceptedStudyRoot/"success-seal-r1-independent-closure.json"
assert hashlib.sha256(acceptedStudySealClosurePath.read_bytes()).hexdigest()=="00d6eb03fa3e38f2cbac1330bab5a23a8d2de8c8ad4f2cff6c2f8ded3c9cb8cf"
acceptedStudySealClosure=json.loads(acceptedStudySealClosurePath.read_bytes())
assert acceptedStudySealClosure["sealerFinitePhaseClosed"] and acceptedStudySealClosure["allCurrentNumericObservationsAbsent"]
assert acceptedStudySealClosure["custodyLeaseState"]=="finished" and acceptedStudySealClosure["custodyLeaseClosureState"]=="verified"
assert acceptedStudySealClosure["packet"]["sha256"]=="6b9e9403e437713f2112ef44455bcd09fed4e642a0a48d8274353a5c43a02253"
assert acceptedStudySealClosure["packet"]["members"]==1156 and acceptedStudySealClosure["packet"]["indexedFiles"]==1155
for name,binding in [
 ("managed-finished-lease",acceptedStudyClosure["managedLease"]),
 ("custody-finished-lease",acceptedStudySealClosure["custodyLease"]),
 ("log",acceptedStudyClosure["log"]),
 ("sealer-receipt",acceptedStudySealClosure["sealerReceipt"])]:
 p=pathlib.Path(binding["path"]);raw=p.read_bytes()
 assert len(raw)==binding["bytes"] and hashlib.sha256(raw).hexdigest()==binding["sha256"]
 if name.endswith("finished-lease"):
  value=json.loads(raw);assert value["state"]=="finished" and value["closure_state"]=="verified"
 (evidence/("prior-source-study10-"+name+".json")).write_bytes(raw)
for name,p in [("receipt",acceptedStudyReceiptPath),("binary-manifest",acceptedStudyManifestPath),("independent-closure",acceptedStudyClosurePath),("sealer-independent-closure",acceptedStudySealClosurePath),("root-proof",acceptedStudyRootProofPath),("input-map",acceptedStudyInputPath)]:
 (evidence/("prior-source-study10-"+name+".json")).write_bytes(p.read_bytes())
acceptedStudySource=root.parent/"source-study"
acceptedStudyPointerPaths=[acceptedStudySource/"Modules/PinkhaKit/Package.swift",acceptedStudySource/"Modules/PinkhaKit/Package.resolved",acceptedStudySource/".swiftpm/configuration/mirrors.json",acceptedStudySource/"Modules/PinkhaKit/.swiftpm/configuration/mirrors.json"]
acceptedStudyPointersBefore={}
for p in acceptedStudyPointerPaths:
 try:pointerStat=p.lstat()
 except FileNotFoundError:pointerStat=None
 if pointerStat is None:
  acceptedStudyPointersBefore[str(p)]=None
 else:
  assert stat.S_ISREG(pointerStat.st_mode) and not p.is_symlink(),{"unexpectedPointerType":str(p),"mode":pointerStat.st_mode}
  pointerRaw=p.read_bytes()
  assert len(pointerRaw)==pointerStat.st_size,{"pointerSizeChanged":str(p)}
  acceptedStudyPointersBefore[str(p)]={"sha256":hashlib.sha256(pointerRaw).hexdigest(),"bytes":len(pointerRaw)}
assert acceptedStudyPointersBefore=={
 str(acceptedStudyPointerPaths[0]):{"bytes":1374,"sha256":"66ec6f52a4b31f7666807fb5ecf6c69ab7d12ef5be7d678371377c88ac30d123"},
 str(acceptedStudyPointerPaths[1]):{"bytes":380,"sha256":"d0b15230b4092f4042e42e4119b65b0b88219352c772ed908df33e8380c14f3e"},
 str(acceptedStudyPointerPaths[2]):None,str(acceptedStudyPointerPaths[3]):None}
(evidence/"prior-source-study10-pointers-before.json").write_text(json.dumps(acceptedStudyPointersBefore,indent=2,sort_keys=True))

# Accepted ExcerptFind remains complete sealed historical evidence. This distinct cold route never reuses its absent warm scratch.
acceptedExcerptRoot=root.parent/"excerpt-find-native"
acceptedExcerptPhase=acceptedExcerptRoot/"mac1-excerpt-find-r1-warm"
acceptedExcerptReceiptPath=acceptedExcerptPhase/"receipt.json"
acceptedExcerptReceiptRaw=acceptedExcerptReceiptPath.read_bytes()
assert hashlib.sha256(acceptedExcerptReceiptRaw).hexdigest()=="e51c685e8537e96ceafa71de6189e42aeee296c44aa9bc3fb4f7632d6a1561a2"
acceptedExcerptReceipt=json.loads(acceptedExcerptReceiptRaw)
assert acceptedExcerptReceipt["source"]=="307b962d3c1e3dcd0543b8fdbd61b6147735f366"
assert acceptedExcerptReceipt["nativeAcceptance"] and acceptedExcerptReceipt["exitCode"]==0
assert acceptedExcerptReceipt["sourceCount"]==298 and acceptedExcerptReceipt["dependencyCount"]==417
assert acceptedExcerptReceipt["inputsUnchanged"] and acceptedExcerptReceipt["dependencyUnchanged"] and acceptedExcerptReceipt["configurationUnchanged"]
assert acceptedExcerptReceipt["nativeProcessClosureVerified"] and not acceptedExcerptReceipt["ownNativeAfter"]
assert acceptedExcerptReceipt["managedLeaseClosure"]["verified"] and len(acceptedExcerptReceipt["managedLeaseClosure"]["children"])==3
assert all(row["verified"] for row in acceptedExcerptReceipt["managedLeaseClosure"]["children"])
assert len(acceptedExcerptReceipt["appGrammar"])==2 and all(row["exitCode"]==0 and row["closureVerified"] for row in acceptedExcerptReceipt["appGrammar"])
acceptedExcerptInputPath=acceptedExcerptRoot/"excerpt-find-307b962-evidence-r1-metadata/verification-inputs.json"
acceptedExcerptInputRaw=acceptedExcerptInputPath.read_bytes()
assert hashlib.sha256(acceptedExcerptInputRaw).hexdigest()=="01e1399617f94cf65975618b3f54986225e3f41e390fe337d4f466d481121fa0"
acceptedExcerptInput=json.loads(acceptedExcerptInputRaw)
assert acceptedExcerptInput["schema"]=="pinkha-excerpt-find-root-verification-inputs/1"
assert acceptedExcerptInput["nativeSource"]==acceptedExcerptReceipt["source"]
assert len(acceptedExcerptInput["native"]["expectedMethods"])==10
assert collections.Counter(acceptedExcerptReceipt["startedMethods"])==collections.Counter(acceptedExcerptReceipt["passedMethods"])==collections.Counter(acceptedExcerptInput["native"]["expectedMethods"])
assert [row["path"] for row in acceptedExcerptReceipt["appGrammar"]]==[row["path"] for row in acceptedExcerptInput["native"]["AppGrammar"]]
acceptedExcerptPacket=acceptedExcerptRoot/"excerpt-find-307b962-evidence-r1.tar.gz"
assert acceptedExcerptPacket.stat().st_size==101232813 and hashlib.sha256(acceptedExcerptPacket.read_bytes()).hexdigest()=="6ff777a1fa450ab977264a4399c1b68bdbf9bedffea6e9243188f5d87730f10c"
acceptedExcerptRootProofPath=pathlib.Path(EXCERPT_ROOT_PROOF["path"])
acceptedExcerptRootProofRaw=acceptedExcerptRootProofPath.read_bytes()
assert len(acceptedExcerptRootProofRaw)==EXCERPT_ROOT_PROOF["bytes"] and hashlib.sha256(acceptedExcerptRootProofRaw).hexdigest()==EXCERPT_ROOT_PROOF["sha256"]
acceptedExcerptRootProof=json.loads(acceptedExcerptRootProofRaw)
assert acceptedExcerptRootProof["schema"]=="pinkha-root-excerpt-find-complete-verification/1" and acceptedExcerptRootProof["status"]=="PASS_READ_ONLY_COMPONENT_CUSTODY"
assert acceptedExcerptRootProof["source"]==acceptedExcerptReceipt["source"] and acceptedExcerptRootProof["actualNativePassed"]==10 and acceptedExcerptRootProof["actualNativeFailed"]==0
assert acceptedExcerptRootProof["sourceGitBindings"]==298 and acceptedExcerptRootProof["originalKitGitBindings"]==417 and acceptedExcerptRootProof["originalContractGitBindings"]==6 and acceptedExcerptRootProof["binaryFiles"]==38
assert acceptedExcerptRootProof["allEntriesIncludingNested"]==5878 and acceptedExcerptRootProof["allRegularEntriesIncludingNested"]==5866 and acceptedExcerptRootProof["literalSymlinkEntries"]==12 and acceptedExcerptRootProof["frozenGCPRegularFiles"]==230 and not acceptedExcerptRootProof["nativeReplay"] and not acceptedExcerptRootProof["cacheMutation"]
assert len(acceptedExcerptRootProof["actualAppGrammarOnly"])==2 and acceptedExcerptRootProof["fullAppTypecheckRuntimeDevice"]=="NOT_RUN"
acceptedExcerptRootClosurePath=acceptedExcerptRoot/"root-complete-verification-r1-independent-closure.json"
acceptedExcerptRootClosureRaw=acceptedExcerptRootClosurePath.read_bytes()
assert len(acceptedExcerptRootClosureRaw)==6771 and hashlib.sha256(acceptedExcerptRootClosureRaw).hexdigest()=="317d10f0f1f4637030e3faba4b1d343949aa3e7fb31d45df237d2a52ad14e54a"
acceptedExcerptRootClosure=json.loads(acceptedExcerptRootClosureRaw)
assert acceptedExcerptRootClosure["schema"]=="pinkha-root-excerpt-find-complete-independent-closure/1" and acceptedExcerptRootClosure["status"]=="ACTUAL_ROOT_VERIFIER_CLOSED_AND_PROOF_EXACT"
assert acceptedExcerptRootClosure["rootProof"]==EXCERPT_ROOT_PROOF and acceptedExcerptRootClosure["rootProofUnchanged"]
assert acceptedExcerptRootClosure["closedGitChildren"]==24 and len(acceptedExcerptRootProof["ownGitRetired"])==24 and not acceptedExcerptRootProof["ownGitActive"]
assert acceptedExcerptRootClosure["allCurrentNumericIdentitiesAbsent"] and len(acceptedExcerptRootClosure["currentNumericObservations"])==25
assert all(row["pidProbe"]==row["groupProbe"]=="ESRCH" and not row["numericGroup"] and row["observationOnly"] and row["signalAuthority"] is False for row in acceptedExcerptRootClosure["currentNumericObservations"])
assert len(acceptedExcerptRootClosure["locks"])==3 and all(row["exclusiveProbe"]=="FREE" for row in acceptedExcerptRootClosure["locks"])
assert not acceptedExcerptRootClosure["nativeReplay"] and not acceptedExcerptRootClosure["cacheMutation"] and not acceptedExcerptRootClosure["sourceMutation"]
(evidence/"prior-excerpt-find10-root-independent-closure.json").write_bytes(acceptedExcerptRootClosureRaw)

acceptedExcerptManifestPath=acceptedExcerptPhase/"binary-manifest.json"
acceptedExcerptManifestRaw=acceptedExcerptManifestPath.read_bytes()
assert hashlib.sha256(acceptedExcerptManifestRaw).hexdigest()=="9b7d0512409aef415778f58492c237528994bcf556ff0609060afd0b881f20eb"
acceptedExcerptManifest=json.loads(acceptedExcerptManifestRaw);assert len(acceptedExcerptManifest)==38
for acceptedBundle in [acceptedExcerptPhase/"PinkhaKitTests.xctest"]:
 # Current old warm absence is separately pinned; this fresh cold route claims no warm cache reuse.
 assert {str(p.relative_to(acceptedBundle)) for p in acceptedBundle.rglob("*") if p.is_file() or p.is_symlink()}==set(acceptedExcerptManifest)
 for name,value in acceptedExcerptManifest.items():
  p=acceptedBundle/name
  if "sha256" in value:
   assert stat.S_ISREG(p.lstat().st_mode) and not p.is_symlink(),("accepted Study regular member type",str(p))
   assert p.stat().st_size==value["size"] and hashlib.sha256(p.read_bytes()).hexdigest()==value["sha256"]
   assert p.stat().st_mode & 0o777 == value["mode"]
  elif "symlink" in value:assert p.is_symlink() and os.readlink(p)==value["symlink"]
acceptedExcerptClosurePath=acceptedExcerptPhase/"independent-readback-r1/receipt.json"
assert hashlib.sha256(acceptedExcerptClosurePath.read_bytes()).hexdigest()=="a9f881b1509c2c47001d0d1a1befc70727d4bfabfed2f88ce71aabd57109f54e"
acceptedExcerptClosure=json.loads(acceptedExcerptClosurePath.read_bytes())
assert acceptedExcerptClosure["finitePhaseClosed"] and acceptedExcerptClosure["allCurrentNumericObservationsAbsent"] and acceptedExcerptClosure["sealedAndLiveBinaryFiles"]==38
assert acceptedExcerptClosure["source"]==acceptedExcerptReceipt["source"] and acceptedExcerptClosure["sourceCount"]==298 and acceptedExcerptClosure["dependencyCount"]==417
assert acceptedExcerptClosure["originalContractCount"]==6 and acceptedExcerptClosure["oldPointerGuardCount"]==12
assert len(acceptedExcerptClosure["currentNumericObservations"])==4 and all(row["pidState"]==row["groupState"]=="ESRCH" and not row["groupMembers"] and row["notSignalAuthority"] for row in acceptedExcerptClosure["currentNumericObservations"])
assert len(acceptedExcerptClosure["locks"])==3 and all(row["free"] for row in acceptedExcerptClosure["locks"])
acceptedExcerptSealClosurePath=acceptedExcerptRoot/"success-seal-r1-independent-closure.json"
assert hashlib.sha256(acceptedExcerptSealClosurePath.read_bytes()).hexdigest()=="891f9ad2047e9c5481fd13463983210b04f5515e4840ed94822e115fe315f71f"
acceptedExcerptSealClosure=json.loads(acceptedExcerptSealClosurePath.read_bytes())
assert acceptedExcerptSealClosure["sealerFinitePhaseClosed"] and acceptedExcerptSealClosure["allCurrentNumericObservationsAbsent"]
assert acceptedExcerptSealClosure["nativeSource"]==acceptedExcerptReceipt["source"] and acceptedExcerptSealClosure["sourceInputs"]==298 and acceptedExcerptSealClosure["dependencyInputs"]==417 and acceptedExcerptSealClosure["supplementalInputs"]==6
assert len(acceptedExcerptSealClosure["currentNumericObservations"])==8 and all(row["pidState"]==row["groupState"]=="ESRCH" and not row["groupMembers"] and row["notSignalAuthority"] for row in acceptedExcerptSealClosure["currentNumericObservations"])
assert len(acceptedExcerptSealClosure["metadataFixtureSymlinks"])==4 and all(row["mode"]==0o777 and row["originalModePreserved"] for row in acceptedExcerptSealClosure["metadataFixtureSymlinks"])
assert len(acceptedExcerptRootProof["frozenGCPLiteralLinks"])==4
assert acceptedExcerptSealClosure["custodyLeaseState"]=="finished" and acceptedExcerptSealClosure["custodyLeaseClosureState"]=="verified"
assert acceptedExcerptSealClosure["packet"]["sha256"]=="6ff777a1fa450ab977264a4399c1b68bdbf9bedffea6e9243188f5d87730f10c"
assert acceptedExcerptSealClosure["packet"]["members"]==1100 and acceptedExcerptSealClosure["packet"]["indexedFiles"]==1099
for name,binding in [
 ("managed-finished-lease",acceptedExcerptClosure["managedLease"]),
 ("custody-finished-lease",acceptedExcerptSealClosure["custodyLease"]),
 ("log",acceptedExcerptClosure["log"]),
 ("sealer-receipt",acceptedExcerptSealClosure["sealerReceipt"])]:
 p=pathlib.Path(binding["path"]);raw=p.read_bytes()
 assert len(raw)==binding["bytes"] and hashlib.sha256(raw).hexdigest()==binding["sha256"]
 if name.endswith("finished-lease"):
  value=json.loads(raw);assert value["state"]=="finished" and value["closure_state"]=="verified"
 (evidence/("prior-excerpt-find10-"+name+".json")).write_bytes(raw)
for name,p in [("receipt",acceptedExcerptReceiptPath),("binary-manifest",acceptedExcerptManifestPath),("independent-closure",acceptedExcerptClosurePath),("sealer-independent-closure",acceptedExcerptSealClosurePath),("root-proof",acceptedExcerptRootProofPath),("input-map",acceptedExcerptInputPath)]:
 (evidence/("prior-excerpt-find10-"+name+".json")).write_bytes(p.read_bytes())
acceptedExcerptSource=root.parent/"excerpt-find"
acceptedExcerptPointerPaths=[acceptedExcerptSource/"Modules/PinkhaKit/Package.swift",acceptedExcerptSource/"Modules/PinkhaKit/Package.resolved",acceptedExcerptSource/".swiftpm/configuration/mirrors.json",acceptedExcerptSource/"Modules/PinkhaKit/.swiftpm/configuration/mirrors.json"]
acceptedExcerptPointersBefore={}
for p in acceptedExcerptPointerPaths:
 try:pointerStat=p.lstat()
 except FileNotFoundError:pointerStat=None
 if pointerStat is None:
  acceptedExcerptPointersBefore[str(p)]=None
 else:
  assert stat.S_ISREG(pointerStat.st_mode) and not p.is_symlink(),{"unexpectedPointerType":str(p),"mode":pointerStat.st_mode}
  pointerRaw=p.read_bytes()
  assert len(pointerRaw)==pointerStat.st_size,{"pointerSizeChanged":str(p)}
  acceptedExcerptPointersBefore[str(p)]={"sha256":hashlib.sha256(pointerRaw).hexdigest(),"bytes":len(pointerRaw)}
assert acceptedExcerptPointersBefore=={
 str(acceptedExcerptPointerPaths[0]):{"bytes":1374,"sha256":"66ec6f52a4b31f7666807fb5ecf6c69ab7d12ef5be7d678371377c88ac30d123"},
 str(acceptedExcerptPointerPaths[1]):{"bytes":380,"sha256":"d0b15230b4092f4042e42e4119b65b0b88219352c772ed908df33e8380c14f3e"},
 str(acceptedExcerptPointerPaths[2]):None,str(acceptedExcerptPointerPaths[3]):None}
(evidence/"prior-excerpt-find10-pointers-before.json").write_text(json.dumps(acceptedExcerptPointersBefore,indent=2,sort_keys=True))

# Preserve the genuine first compilation failure before any second cache use.
# Preserve the admission-only R2 refusal and the actual completed peer phase.
# Preserve actual R3 admission-only refusal and its completed custody; historical numeric IDs confer no signal authority.
thirdRefusedPhase=previousRoot/"mac1-topic-questions-r3-current-peers"
thirdRefusedReceiptPath=thirdRefusedPhase/"receipt.json"
assert hashlib.sha256(thirdRefusedReceiptPath.read_bytes()).hexdigest()=="ce67db84323513a6c3e3165731dc6f37a162087bcf683473d2f4c7849e12e7fd"
thirdRefusedReceipt=json.loads(thirdRefusedReceiptPath.read_bytes())
assert thirdRefusedReceipt["source"]==previousReceipt["source"] and thirdRefusedReceipt["noDispatch"] and not thirdRefusedReceipt["nativeDispatched"]
assert not thirdRefusedReceipt.get("ownedLaunches") and not thirdRefusedReceipt.get("appGrammar")
assert thirdRefusedReceipt["inputsUnchanged"] and thirdRefusedReceipt["configurationUnchanged"] and thirdRefusedReceipt["sourceCount"]==293
thirdRefusedProofPath=thirdRefusedPhase/"independent-no-dispatch-r3/receipt.json"
assert hashlib.sha256(thirdRefusedProofPath.read_bytes()).hexdigest()=="4a9ad39fdda1a3d741770cc48254e1acfa4037eab14a502d6657f40a9c374569"
thirdRefusedProof=json.loads(thirdRefusedProofPath.read_bytes())
assert thirdRefusedProof["nativeChildren"]==0 and thirdRefusedProof["grammarChildren"]==0
assert thirdRefusedProof["controllerNumericClosure"]["pidState"]==thirdRefusedProof["controllerNumericClosure"]["groupState"]=="ESRCH"
assert not thirdRefusedProof["controllerNumericClosure"]["groupMembers"] and len(thirdRefusedProof["locks"])==3 and all(x["free"] for x in thirdRefusedProof["locks"])
thirdRefusedLeasePath=pathlib.Path(thirdRefusedProof["noOwnLease"])
assert thirdRefusedLeasePath==pathlib.Path("/Users/m1/.local/state/mac-storage/leases/08ea5384acb6eb4c281adb12.direct-swiftpm.json") and not thirdRefusedLeasePath.exists()
thirdRefusedPacket=previousRoot/"topic-questions-c9fea-no-dispatch-r3.tar.gz"
assert thirdRefusedPacket.stat().st_size==2166487 and hashlib.sha256(thirdRefusedPacket.read_bytes()).hexdigest()=="db4fcd0077243f09da03a15350dfffca21f7278249f9825d4030767e69619b10"
thirdRefusedSealPath=root.parent/"topic-questions-preclaim/native-r3-no-dispatch-seal-r1.json"
assert hashlib.sha256(thirdRefusedSealPath.read_bytes()).hexdigest()=="946cdc93cceb73d9f1fdf51beda6239429c863437086f38c84ffadcd5bf25a90"
thirdRefusedSeal=json.loads(thirdRefusedSealPath.read_bytes())
assert thirdRefusedSeal["status"]=="SEALED" and thirdRefusedSeal["allOwnedChildrenClosed"] and not thirdRefusedSeal["nativeDispatched"]
assert thirdRefusedSeal["packet"]["sha256"]=="db4fcd0077243f09da03a15350dfffca21f7278249f9825d4030767e69619b10" and thirdRefusedSeal["packet"]["regularMembers"]==372
(evidence/"prior-topic-r3-no-dispatch-receipt.json").write_bytes(thirdRefusedReceiptPath.read_bytes())
(evidence/"prior-topic-r3-no-dispatch-closure.json").write_bytes(thirdRefusedProofPath.read_bytes())
(evidence/"prior-topic-r3-no-dispatch-sealer.json").write_bytes(thirdRefusedSealPath.read_bytes())
(evidence/"prior-topic-r3-no-dispatch-packet.json").write_text(json.dumps({"path":str(thirdRefusedPacket),"bytes":2166487,"sha256":"db4fcd0077243f09da03a15350dfffca21f7278249f9825d4030767e69619b10","nativeChildren":0,"grammarChildren":0,"methods":0,"noOwnLease":str(thirdRefusedLeasePath),"historicalClosureOnly":True},indent=2,sort_keys=True))

refusedPhase=previousRoot/"mac1-topic-questions-r2-fixture-api-corrected"
refusedReceiptPath=refusedPhase/"receipt.json"
assert hashlib.sha256(refusedReceiptPath.read_bytes()).hexdigest()=="733e96d9e701009a11b357a24d5eab9ffdcab5b63f9ee801088f90210fbfd8f4"
refusedReceipt=json.loads(refusedReceiptPath.read_bytes())
assert refusedReceipt["source"]==previousReceipt["source"] and refusedReceipt["noDispatch"] and not refusedReceipt["nativeDispatched"]
assert not refusedReceipt.get("ownedLaunches") and not refusedReceipt.get("appGrammar")
assert refusedReceipt["inputsUnchanged"] and refusedReceipt["configurationUnchanged"] and refusedReceipt["sourceCount"]==293
refusedProofPath=refusedPhase/"independent-no-dispatch-r2/receipt.json"
assert hashlib.sha256(refusedProofPath.read_bytes()).hexdigest()=="569a8887127b41637e16e53d12b447dd8c620ed00b5463db7dcb58bbb59f796f"
refusedProof=json.loads(refusedProofPath.read_bytes())
assert refusedProof["nativeChildren"]==0 and refusedProof["grammarChildren"]==0
assert refusedProof["controllerNumericClosure"]["pidState"]==refusedProof["controllerNumericClosure"]["groupState"]=="ESRCH"
assert not refusedProof["controllerNumericClosure"]["groupMembers"] and len(refusedProof["locks"])==3 and all(x["free"] for x in refusedProof["locks"])
refusedLeasePath=pathlib.Path(refusedProof["noOwnLease"])
assert refusedLeasePath==pathlib.Path("/Users/m1/.local/state/mac-storage/leases/2175fd560b6203eb6747ddf2.direct-swiftpm.json") and not refusedLeasePath.exists()
refusedPacket=previousRoot/"topic-questions-c9fea-no-dispatch-r2.tar.gz"
assert refusedPacket.stat().st_size==1810688 and hashlib.sha256(refusedPacket.read_bytes()).hexdigest()=="436acbb1611675780d56c2b6e21ae605a16d71592e3df5649d282f49aab3bf10"
for name,expected in [
 ("native-r2-no-dispatch-seal-r1.json","d2c1c81fb1df170fe3d927419beceae64555e29b52e1761ba63ccf6a8707df7f"),
 ("native-r2-no-dispatch-seal-r2.json","51a36ffb5ea6d94327e6c1decf73c31e52614904947c45db0fd952e969846a1f")]:
 assert hashlib.sha256((root.parent/"topic-questions-preclaim"/name).read_bytes()).hexdigest()==expected
(evidence/"prior-topic-r2-no-dispatch-receipt.json").write_bytes(refusedReceiptPath.read_bytes())
(evidence/"prior-topic-r2-no-dispatch-closure.json").write_bytes(refusedProofPath.read_bytes())
(evidence/"prior-topic-r2-no-dispatch-packet.json").write_text(json.dumps({"path":str(refusedPacket),"bytes":1810688,"sha256":"436acbb1611675780d56c2b6e21ae605a16d71592e3df5649d282f49aab3bf10","nativeChildren":0,"grammarChildren":0,"methods":0,"noOwnLease":str(refusedLeasePath),"historicalClosureOnly":True},indent=2,sort_keys=True))
peerClosureProofs=[
 {"path":"/Users/m1/builds/pinkha-next-space-recency-255b921a/evidence/baseline-r1-independent-closure-r1.json","sha256":"73cffdeb3db35c03edb0fea01395f0887857b4cd867d97565994fdfd2ccb7f7d"},
 {"path":"/Users/m1/builds/pinkha-next-space-recency-255b921a/evidence/baseline-r1-complete/receipt.json","sha256":"fc69412e131573b1147cb56e472aaf2dce0733c4f6fa8311dee134732ff53b68"}]
for index,item in enumerate(peerClosureProofs):
 raw=pathlib.Path(item["path"]).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==item["sha256"]
 item["bytes"]=len(raw)
 (evidence/("closed-engine-phase-proof-%d.json"%index)).write_bytes(raw)
(evidence/"peer-budget-closure-bindings.json").write_text(json.dumps({"proofs":peerClosureProofs,"scope":"Historical completed Space baseline and custody only. Current role f97c6258 has Engine source64/256 and no Native forecast; any later allocation requires an explicit current-role binding. All current live foreign leases remain accounted. No owner/UI/workspace release."},indent=2,sort_keys=True))

failedPhase=previousRoot/"mac1-topic-questions-r1-warm"
failedReceiptPath=failedPhase/"receipt.json"
assert hashlib.sha256(failedReceiptPath.read_bytes()).hexdigest()=="7ee5ce04f085e54d773332ba02709514f1d2649d42ce1ef8843e400dbeedce92"
failedReceipt=json.loads(failedReceiptPath.read_bytes())
assert failedReceipt["source"]=="556a6b62391dca6fa5cc4c485f0e75bb09abec07"
assert failedReceipt["nativeDispatched"] and failedReceipt["exitCode"]==1 and not failedReceipt["nativeAcceptance"]
assert failedReceipt["startedMethods"]==[] and failedReceipt["passedMethods"]==[]
assert failedReceipt["sourceCount"]==293 and failedReceipt["dependencyCount"]==417
assert failedReceipt["inputsUnchanged"] and failedReceipt["dependencyUnchanged"] and failedReceipt["configurationUnchanged"]
assert failedReceipt["managedLeaseClosure"]["verified"] and len(failedReceipt["managedLeaseClosure"]["children"])==4
assert all(x["verified"] for x in failedReceipt["managedLeaseClosure"]["children"])
failedProofPath=failedPhase/"independent-failure-readback-r1/receipt.json"
assert hashlib.sha256(failedProofPath.read_bytes()).hexdigest()=="c1656fccbc0aa35c6fc52c69c8bdf6e4acbdd3dea042d8d8ce0c0dd97b41e45a"
failedProof=json.loads(failedProofPath.read_bytes())
failedLeasePath=pathlib.Path(failedProof["managedLease"]["path"])
assert hashlib.sha256(failedLeasePath.read_bytes()).hexdigest()=="d022eebce062d6e1b5f6b69a986a9a532c45d4749d1b2a459b62fa84911cb9ff"
assert json.loads(failedLeasePath.read_bytes())["state"]=="finished"
failedPacket=previousRoot/"topic-questions-556a6b-compile-failure-r1.tar.gz"
assert failedPacket.stat().st_size==25990856 and hashlib.sha256(failedPacket.read_bytes()).hexdigest()=="91f50b82481a14191b7a8b2c26197a6d213f778433c43f0461e6e398430d651e"
assert hashlib.sha256((previousRoot/"compile-failure-seal-r2-controller.json").read_bytes()).hexdigest()=="7f532f47be58f6cbd04ee9eb5120ce3baa46f4d872f14102d4726baed229e830"
assert hashlib.sha256((previousRoot/"compile-failure-seal-r1-controller.json").read_bytes()).hexdigest()=="0068da131730cf2d949a3ca4139c9480b15d16774ff3432461dc03345efa55b6"
assert hashlib.sha256((previousRoot/"compile-failure-seal-r1-independent-closure.json").read_bytes()).hexdigest()=="b6c67820f595387907aa849a790f9dd0d4c15a2be7ac44149a6d67b732bed903"
failedProductManifest=failedProof["productsManifest"]
assert len(failedProductManifest)==121 and sum(v["type"]=="file" for v in failedProductManifest.values())==88
# These121/88 failed products are sealed in the immutable91f50 packet and
# independently verified by Root1673. TopicR4 replaced the live cache with38.
# Do not require or manufacture the historical failure as the current cache.
correctedFixturePath=root/"Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionsTests.swift"
restoredFixture=correctedFixturePath.read_text()
for corrected,failed in [
 ('var label = first.association; label.customMetadata = [TorahAssociationDisplayFormatter.customLabelKey: "changed"]','var label = first.association; label.customLabel = "changed"'),
 ('var custom = original; custom.item.customMetadata = [TorahAssociationDisplayFormatter.customLabelKey: "changed"]','var custom = original; custom.item.customLabel = "changed"')]:
 assert restoredFixture.count(corrected)==1
 restoredFixture=restoredFixture.replace(corrected,failed)
assert hashlib.sha256(restoredFixture.encode()).hexdigest()=="db6d840e70ea3a6bbe94b07033993af395fc78cab2a26298553ec6831e9f4c69"
(evidence/"prior-topic-r1-receipt.json").write_bytes(failedReceiptPath.read_bytes())
(evidence/"prior-topic-r1-independent-closure.json").write_bytes(failedProofPath.read_bytes())
(evidence/"prior-topic-r1-managed-finished-lease.json").write_bytes(failedLeasePath.read_bytes())
(evidence/"prior-topic-r1-products-manifest.json").write_text(json.dumps(failedProductManifest,indent=2,sort_keys=True))
(evidence/"prior-topic-r1-packet-binding.json").write_text(json.dumps({"path":str(failedPacket),"bytes":25990856,"sha256":"91f50b82481a14191b7a8b2c26197a6d213f778433c43f0461e6e398430d651e","originalSource":failedReceipt["source"],"nativeMethods":0,"fullSourceInputs":293,"originalKitInputs":417,"failedProductNodes":121,"failedProductFiles":88,"originalAssertionsPreserved":True},indent=2,sort_keys=True))


priorInputsPath=root.parent/"source-study-native/prior-topic-root-verification-inputs.json"
priorInputsRaw=priorInputsPath.read_bytes()
assert hashlib.sha256(priorInputsRaw).hexdigest()=="9ada0c44e82e50834ae01e5522dfd8594fbbeacd0def8f5654385a54aed2f886"
priorInputs=json.loads(priorInputsRaw)
assert priorInputs["schema"]=="pinkha-topic-questions-root-verification-inputs/2"
assert priorInputs["nativeSource"]==previousReceipt["source"]
assert previousReceipt["sourceCount"]==293 and previousReceipt["dependencyCount"]==417
assert collections.Counter(previousReceipt["startedMethods"])==collections.Counter(priorInputs["native"]["expectedMethods"])
assert [row["path"] for row in previousReceipt["appGrammar"]]==[row["path"] for row in priorInputs["native"]["AppGrammar"]]
(evidence/"prior-topic-root-verification-inputs.json").write_bytes(priorInputsRaw)
for label,binding in [("log",priorInputs["native"]["bindings"]["log"]),("sealerReceipt",priorInputs["assembly"]["sealerReceipt"]),("finalReadback",priorInputs["assembly"]["finalReadback"])]:
 raw=pathlib.Path(binding["path"]).read_bytes()
 assert len(raw)==binding["bytes"] and hashlib.sha256(raw).hexdigest()==binding["sha256"]
 (evidence/("prior-topic10-"+label)).write_bytes(raw)
failedSuccessSeal=previousRoot/"success-seal-r1-controller.json"
assert hashlib.sha256(failedSuccessSeal.read_bytes()).hexdigest()=="789c6a4d49aa8b36d62c143d0845c943796c3a7c0777d787bc6d752d859796d6"
(evidence/"prior-topic10-failed-sealer-r1.json").write_bytes(failedSuccessSeal.read_bytes())
headingPacket=root.parent/"heading-paragraph-native/heading-paragraph-2ebbf65-evidence.tar.gz"
assert headingPacket.stat().st_size==14359307 and hashlib.sha256(headingPacket.read_bytes()).hexdigest()=="3d47630217ec672fe3b9f9cc1cd38cfd5afb31441f57abdbf9159f3edb2be7e5"

oldSource=root.parent/"topic-questions"
oldPointerPaths=[oldSource/"Modules/PinkhaKit/Package.swift",oldSource/"Modules/PinkhaKit/Package.resolved",
 oldSource/".swiftpm/configuration/mirrors.json",oldSource/"Modules/PinkhaKit/.swiftpm/configuration/mirrors.json"]
oldPointersBefore={}
for p in oldPointerPaths:
 try:pointerStat=p.lstat()
 except FileNotFoundError:pointerStat=None
 if pointerStat is None:
  oldPointersBefore[str(p)]=None
 else:
  assert stat.S_ISREG(pointerStat.st_mode) and not p.is_symlink(),{"unexpectedPointerType":str(p),"mode":pointerStat.st_mode}
  pointerRaw=p.read_bytes()
  assert len(pointerRaw)==pointerStat.st_size,{"pointerSizeChanged":str(p)}
  oldPointersBefore[str(p)]={"sha256":hashlib.sha256(pointerRaw).hexdigest(),"bytes":len(pointerRaw)}
preparation={"source":source,"cache":str(cache.resolve()),"previousSource":acceptedExcerptReceipt["source"],
 "previousPacket":str(acceptedExcerptPacket),"previousPacketSHA256":"6ff777a1fa450ab977264a4399c1b68bdbf9bedffea6e9243188f5d87730f10c",
 "historicalStudySource":acceptedStudyReceipt["source"],"historicalStudyPacket":str(acceptedStudyPacket),"historicalStudyPacketSHA256":"6b9e9403e437713f2112ef44455bcd09fed4e642a0a48d8274353a5c43a02253",
 "acceptedExcerptMetadata":acceptedExcerptPointersBefore,
 "historicalHeadingSource":acceptedHeadingReceipt["source"],"historicalHeadingPacket":str(acceptedHeadingPacket),"historicalHeadingPacketSHA256":"a9540e436136abfc68d41187e55c9d3caae35f605ca153fa8571968d66bb4d0a",
 "acceptedStudyMetadata":acceptedStudyPointersBefore,
 "historicalTopicSource":previousReceipt["source"],"historicalTopicPacket":str(previousPacket),"historicalTopicPacketSHA256":previousSHA,
 "acceptedHeadingMetadata":acceptedHeadingPointersBefore,
 "originalMetadata":oldPointersBefore}
(evidence/"cache-reuse.json").write_text(json.dumps(preparation,indent=2,sort_keys=True))
assert not os.path.lexists(cache) and not os.path.lexists(downloads)
assert not os.path.lexists(oldWarmCache)
preparation["executionMode"]="DISTINCT_ORIGINAL_COLD_NO_WARM_REUSE"
preparation["historicalExcerptSealed38Verified"]=True
preparation["oldWarmPathObservedAbsent"]=str(oldWarmCache)
preparation["oldDownloadsLstatOnlyNoContentOrMutation"]=str(oldDownloads)
(evidence/"cold-preparation.json").write_text(json.dumps(preparation,indent=2,sort_keys=True))
before=manifest();configBefore=configs()
sourceFreezePath=pathlib.Path(SOURCE_STAGE_BINDINGS["freeze"]["path"])
assert len(sourceFreezePath.read_bytes())==SOURCE_STAGE_BINDINGS["freeze"]["bytes"] and hashlib.sha256(sourceFreezePath.read_bytes()).hexdigest()==SOURCE_STAGE_BINDINGS["freeze"]["sha256"]
sourceFreeze=json.loads(sourceFreezePath.read_bytes())
assert sourceFreeze["schema"]=="pinkha-research-study-core112-native-source-freeze/1" and sourceFreeze["source"]==source and sourceFreeze["sourceOnly"] is True and sourceFreeze["native"]==0
assert before==sourceFreeze["sourceManifest"],"all frozen current source/App inputs must match the exact preflight original source"
(evidence/"prior-source-freeze.json").write_bytes(sourceFreezePath.read_bytes())
sourceStagePath=pathlib.Path(SOURCE_STAGE_BINDINGS["receipt"]["path"])
sourceStageRaw=sourceStagePath.read_bytes()
assert len(sourceStageRaw)==SOURCE_STAGE_BINDINGS["receipt"]["bytes"] and hashlib.sha256(sourceStageRaw).hexdigest()==SOURCE_STAGE_BINDINGS["receipt"]["sha256"]
sourceStage=json.loads(sourceStageRaw)
assert sourceStage["status"]=="SOURCE_PREPARED" and sourceStage["sourcePrepared"] and sourceStage["allOwnedChildrenClosed"] and sourceStage["sourceOnly"] and not sourceStage["nativeDispatched"] and not sourceStage["cacheReadOrMutation"]
assert sourceStage["source"]==source and sourceStage["sourceCount"]==509 and sourceStage["sourceBytes"]==7987309 and sourceStage["originalContractsCount"]==26
assert len(sourceStage["steps"])==SOURCE_STAGE_BINDINGS["children"] and all(row["closure"]["verified"] and row["closure"]["reaped"] and row["closure"]["pidState"]==row["closure"]["groupState"]=="ESRCH" for row in sourceStage["steps"])
sourceStageClosurePath=pathlib.Path(SOURCE_STAGE_BINDINGS["closure"]["path"])
sourceStageClosureRaw=sourceStageClosurePath.read_bytes()
assert len(sourceStageClosureRaw)==SOURCE_STAGE_BINDINGS["closure"]["bytes"] and hashlib.sha256(sourceStageClosureRaw).hexdigest()==SOURCE_STAGE_BINDINGS["closure"]["sha256"]
sourceStageClosure=json.loads(sourceStageClosureRaw)
assert sourceStageClosure["schema"]=="pinkha-research-study-core112-full-package-independent-closure/1" and sourceStageClosure["source"]==source
assert sourceStageClosure["allSourceAndContractBytesReverified"] and sourceStageClosure["oldPointersUnchanged"] and sourceStageClosure[SOURCE_STAGE_BINDINGS["closureChildrenField"]]
assert sourceStageClosure["allCurrentNumericObservationsAbsent"] and len(sourceStageClosure["currentNumericObservations"])==SOURCE_STAGE_BINDINGS["observations"]
assert len(sourceStageClosure["locks"])==2 and all(row["free"] for row in sourceStageClosure["locks"])
assert sourceStageClosure["nativeDispatched"] is False and sourceStageClosure["cacheReadOrMutation"] is False and sourceStageClosure["grammarDispatched"] is False
assert sourceStageClosure["sourceFreeze"]==SOURCE_STAGE_BINDINGS["freeze"]
assert sourceFreeze["sourceCount"]==len(sourceFreeze["sourceGitBindings"])==509 and sourceFreeze["sourceBytes"]==7987309 and sourceFreeze["originalContractsCount"]==len(sourceFreeze["originalContracts"])==26
assert sourceFreeze["sourceParentBinding"]==sourceStage["sourceParentBinding"]==MAC2_NATIVE_BINDINGS["sourceParentBinding"]
assert sourceStageClosure["sourceParentBinding"]==sourceFreeze["sourceParentBinding"] and sourceStageClosure["sourceParentPointerCount"]==4
currentSourceParent=pathlib.Path(MAC2_NATIVE_BINDINGS["sourceParentBinding"]["path"])
currentSourceParentExpected={}
for relative in ["Modules/PinkhaKit/Package.swift","Modules/PinkhaKit/Package.resolved",".swiftpm/configuration/mirrors.json","Modules/PinkhaKit/.swiftpm/configuration/mirrors.json"]:
 currentSourceParentExpected[str(currentSourceParent/relative)]=acceptedExcerptPointersBefore[str(acceptedExcerptSource/relative)]
assert sourceFreeze["sourceParentPointersBefore"]==sourceFreeze["sourceParentPointersAfter"]==currentSourceParentExpected and len(currentSourceParentExpected)==4
currentSourceParentBefore={}
for name,value in currentSourceParentExpected.items():
 path=pathlib.Path(name)
 try:st=path.lstat()
 except FileNotFoundError:st=None
 if value is None:
  assert st is None
  currentSourceParentBefore[name]=None
 else:
  assert st is not None and stat.S_ISREG(st.st_mode) and not path.is_symlink()
  raw=path.read_bytes();assert len(raw)==st.st_size==value["bytes"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
  currentSourceParentBefore[name]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
assert currentSourceParentBefore==currentSourceParentExpected
sourceContractsBefore={}
for name,item in sourceFreeze["originalContracts"].items():
 p=pathlib.Path(item["path"]);contractStat=p.lstat();raw=p.read_bytes()
 assert stat.S_ISREG(contractStat.st_mode) and not p.is_symlink()
 assert len(raw)==item["bytes"] and hashlib.sha256(raw).hexdigest()==item["sha256"]
 assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==item["gitBlob"]
 sourceContractsBefore[name]={"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"mode":stat.S_IMODE(contractStat.st_mode)}
(evidence/"source-contracts-before.json").write_text(json.dumps(sourceContractsBefore,indent=2,sort_keys=True))
(evidence/"prior-source-stage-receipt.json").write_bytes(sourceStageRaw)
(evidence/"prior-source-stage-independent-closure.json").write_bytes(sourceStageClosureRaw)

assert len(before)==int('509')
assert before["Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchEditors.swift"]["sha256"]=="f1051bd607e2a53ca5f7f173321073413d7ff66e1f5796fbf2de9e8ca8e5c497"
assert before["Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionReviewView.swift"]["sha256"]=="eff9288d225de823f74b92a7a442535c201955f72e06c43466b1ebd7fc5fa244"
assert before["Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionStudyView.swift"]["sha256"]=="cc4a5db7b16bd9ba1e2d2e0d97a5cf8e66a9ebbc6ea19ca1423348b1a684f9a3"
assert before["Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSourceQuestionsView.swift"]["sha256"]=="395c75726a0a936ac88d2b111b2433800dc6c3a8c07674c5c8ca6c28cf53f223"
assert before["Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchTopicQuestionsView.swift"]["sha256"]=="221eb74989b81e9986bbda10a9e34b414b9fa0af7d4fba6b237571ab2867f030"
assert before["Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift"]["sha256"]=="1c5c8e76b8336e7115f6cdde09b04cb0280877618d1f9b4f1f3c3a1c49e3485d"
assert before["Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift"]["sha256"]=='ec5bfad77a353076f2a87e0d15d5709c8dc5dd3a9fa225d16cbb52b3ccf70da3'
assert before["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchCitationReview.swift"]["sha256"]=="a1783785c661e103c90b96956976ecdb2280dd097995f9a8a16d5804dc0013e9"
assert before["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchModels.swift"]["sha256"]=="8672c03f416b33ee6b6a9295987a82b452f2c09294716495890527175c688fc6"
assert before["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchQuestionSources.swift"]["sha256"]=="4ace494b4dbfd217d1a0b161ef4619c084943e97bdadff4bda959d74e44c025d"
assert before["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchQuestionStudy.swift"]["sha256"]=="6d02c0490a8ac0045fdac30fbd91a5c165db32ad1cab894b0ad39d21a15212f7"
assert before["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSourceQuestions.swift"]["sha256"]=="d9d307fb3eff84f8353d0d49dc83f50d2948f62b9989c7eed9ff2d4e67092dee"
assert before["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchTopicDocuments.swift"]["sha256"]=="09cd4e18071c15474fd4a85967b4d03d6c8046fff392f146c53d8082543c7132"
assert before["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchTopicQuestions.swift"]["sha256"]=="e336a2be6b5323d66335975f0aa6c7fa0768398f8e10ba1f9c8315c0d76e5e0e"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyNavigationTests.swift"]["sha256"]=="ad14374e578d7787e3052f4f4bcc7b58d54d9fef9798b71fbe4b6178c501e0a6"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyRemovalContinuationTests.swift"]["sha256"]=="e7306b92f1bb07c6c74eaf1e76030d0ddfdd2452f5f5bf6b5cf4c5d9c04c8dc5"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyStateChangeTests.swift"]["sha256"]=="64721e5459f83b9680ece54e437b9853923c86d36b88acd12fcd1ba86697bd12"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyTests.swift"]["sha256"]=="44e09b61e5647fff004989ba683952c876626aa4a882770b5de9f2c7e44305df"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionFilteringTests.swift"]["sha256"]=="53cce9648cd0b0c4d235a08894802d3f4473cf0a3dbb0f63a8f4020785526e4b"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionPresentationTests.swift"]["sha256"]=="211e32361d8d3925da5bd900bac56f576dd755d98082985796d2a6cc157c61fa"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionStudyTests.swift"]["sha256"]=="01041daaf37b7bd7c0a932b0cd29c9f8e3af2d9df3c8d023c1a1bb547cee3dab"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionsTests.swift"]["sha256"]=="a15b80074244261632f3cbfa2c42e7e67955500f8e67855209aa297808ec6d7f"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionFilteringTests.swift"]["sha256"]=="d6ddd129ec31c94b8334e7c19eb619b35d060c9a55c15d61596ac7b113e4485b"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionStudyTests.swift"]["sha256"]=="85255dc6ca085d523d50a80a7f4512e3580389b3e5585b63bd64c646cdf09b36"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionsBatchingTests.swift"]["sha256"]=="760271540d85ba0970afd8660bf02e27dd629ee27bd5bbb9c4b1b5c65f35a0f2"
assert before["Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionsTests.swift"]["sha256"]=="8764a9c02d09a233bb40e2e679da31827abf32d62253e4b5387b046979e27f9a"
(evidence/"source-before.json").write_text(json.dumps(before,indent=2,sort_keys=True))
priorDependencyPath=acceptedExcerptPhase/"dependency-before.json"
priorDependencyBytes=priorDependencyPath.read_bytes()
with tarfile.open(acceptedExcerptPacket,"r:gz") as archive:
 matches=[m for m in archive.getmembers() if m.isfile() and m.name.endswith("dependency-before.json")]
 assert any(archive.extractfile(m).read()==priorDependencyBytes for m in matches)
expectedDependency=json.loads(priorDependencyBytes)
assert len(expectedDependency)==417
(evidence/"prior-fc4-dependency-manifest.json").write_bytes(priorDependencyBytes)
coldArguments=["--package-path",str(buildBase),"--scratch-path",str(cache),"--cache-path",str(downloads),
 "--config-path",str(evidence/"private-cache/configuration"),"--security-path",str(evidence/"private-cache/security")]
resolveCommand=["/usr/bin/xcrun","swift","package",*coldArguments,"resolve"]
cmd=["/usr/bin/xcrun","swift","test","--build-system","native",*coldArguments,"--disable-automatic-resolution","--jobs","1","--filter",'\\b(?:PinkhaResearchQuestionStudyTests|PinkhaResearchQuestionStudyNavigationTests|PinkhaResearchQuestionStudyRemovalContinuationTests|PinkhaResearchQuestionStudyStateChangeTests|PinkhaResearchSourceQuestionsTests|PinkhaResearchSourceQuestionPresentationTests|PinkhaResearchTopicQuestionsBatchingTests|PinkhaResearchSourceQuestionFilteringTests|PinkhaResearchSourceQuestionStudyTests|PinkhaResearchTopicQuestionsTests|PinkhaResearchTopicQuestionFilteringTests|PinkhaResearchTopicQuestionStudyTests|PinkhaDOCXCalloutExportTests|PinkhaDOCXImageResourceReuseTests|PinkhaDOCXMixedDirectionTests|PinkhaDOCXPropertyOrderingTests|PinkhaDOCXQuotePresentationTests|PinkhaDocumentExportFileNameTests|PinkhaDocumentLinkOccurrencesTests|PinkhaHeadingDestinationIntentTests|PinkhaRevisionBookmarksTests|PinkhaDocumentReferenceComparisonSelectionTests|PinkhaResearchBlockQuestionsTests|PinkhaResearchCitationSelectionTests|PinkhaResearchQuestionSourceSelectionTests|PinkhaResearchSharedDocumentsRetryTests|PinkhaResearchSourceStudyNavigationTests|PinkhaResearchTopicDocumentFilteringTests|PinkhaResearchBlockQuestionStudyTests|PinkhaDocumentReferenceComparisonTests|PinkhaResearchCitationReviewTests|PinkhaResearchQuestionSourcesTests|PinkhaResearchSharedDocumentsTests|PinkhaResearchSourceStudyTests|PinkhaResearchTopicDocumentsTests|PinkhaDOCXTextColorTests|PinkhaAuthoringExportTests|PinkhaFootnoteNavigatorTests|PinkhaRevisionNameRemovalPresentationTests|PinkhaDocumentOutlineFocusTests|PinkhaResearchExcerptFindComparisonTests|PinkhaResearchExcerptFindTests|PinkhaResearchSourceStudyComparisonTests|PinkhaResearchTopicDocumentOverlapTests|PinkhaResearchTopicQuestionOverlapTests|PinkhaSourceComparisonDifferenceReviewTests|PinkhaSourceComparisonDifferencesTests|PinkhaSourceComparisonTextDifferencesTests|PinkhaDocumentSourceOccurrenceReviewTests|PinkhaDocumentSectionContentsTests|PinkhaResearchSourceStudyQuestionHandoffTests|PinkhaDocumentSectionSourceReviewTests|PinkhaDocumentSourceLocationsTests|PinkhaResearchCitationComparisonTests|PinkhaDocumentSectionSearchTests|PinkhaDocumentSectionLinkReviewTests|PinkhaResearchQuotePlanTests)\\b']
receipt={"source":source,"command":cmd,"started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"attempt":'mac2-current-core752-r37-source238-mac2-cold-r1',
 "sourceCount":len(before),"dependencyCount":0,"dependencyPreparation":"DISTINCT_ORIGINAL_COLD_RESOLVE_PENDING","nativeDispatched":False,
 "freeBefore":shutil.disk_usage("/System/Volumes/Data").free,"loadBefore":os.getloadavg(),"nativeBefore":native_state(),
 "memoryPressureBefore":run(["memory_pressure","-Q"],10),"processLimits":run(["sysctl","kern.maxproc","kern.maxprocperuid","hw.memsize"],10),
 "toolchain":run(["/usr/bin/xcrun","swift","--version"]),"xcode":run(["/usr/bin/xcodebuild","-version"]),
 "sdk":run(["/usr/bin/xcrun","--sdk","macosx","--show-sdk-path"]),
    "cacheReuse":"NONE. Distinct private cold scratch/downloads and byte-exact full original PinkhaKit copy. Old warm refusal/closure and Root704 disposition are mandatory retained inputs; actual old warm absence is protected. Excerpt, Study, Heading, Topic and all original failure packets remain complete sealed historical evidence. No copied executable is used as compiler input.",
   "dispatchNote":'Original current Core752 executes only 752 exact methods from 57 full original PinkhaKitTests fixtures after new actual grants/source closure/admission. All 157 original App consumers/fixtures receive syntax parsing only; all 961 mapped App methods, mounted App, provider RPC, devices and TestFlight remain NOT_RUN.',
    "priorAttempt":"Fresh Root Research Study Core112 route derived from the immutable original Core18 cold controller and separately accepted strict parser. All original historical warm/cold workspaces, failures, grants and evidence remain retained and are never replayed."}
plan=json.loads(output(["/Users/m1/.local/bin/mac-storage","plan","--workspace",str(root),"--project","Anytype / Pinkha","--profile","PinkhaKit-macOS27.0-research-study-core112-cold-Mac1-R1"],30))
assert plan["workspace"]==str(root)
storageState=pathlib.Path("/Users/m1/.local/state/mac-storage")
workspaceLease=(storageState/"locks"/plan["workspace_lock_key"]).open("a+")
fcntl.flock(workspaceLease.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
receipt["storagePlan"]=plan
priorWorkspaceLease=(storageState/"locks"/acceptedExcerptReceipt["storagePlan"]["workspace_lock_key"]).open("a+")
fcntl.flock(priorWorkspaceLease.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
assert "Xcode 27.0" in receipt["xcode"]["stdout"],receipt["xcode"]
storageLeasePath=storageState/"leases"/(plan["job_key"]+".direct-swiftpm.json")
assert not storageLeasePath.exists()
storageLease=None
ownedChildren=[]
retiredChildren={}
def save_storage_lease():
 if storageLease is None:return
 temp=storageLeasePath.with_suffix(".tmp")
 temp.write_text(json.dumps(storageLease,indent=2,sort_keys=True))
 os.replace(temp,storageLeasePath)
def observe_owned_closure(child):
 group=direct_pids(2,child.pid,allow_empty=True)
 checks=[]
 for kind in ["pid","processGroup"]:
  try:
   (os.kill(child.pid,0) if kind=="pid" else os.killpg(child.pid,0))
   checks.append({"kind":kind,"closed":False,"result":"present; no identity/reusedPID action inferred"})
  except ProcessLookupError:checks.append({"kind":kind,"closed":True,"result":"ESRCH"})
  except Exception as error:checks.append({"kind":kind,"closed":False,"error":repr(error)})
 code=child.poll()
 return {"pid":child.pid,"waitedCode":code,"group":group,"checks":checks,
  "verified":code is not None and not group["pids"] and all(x["closed"] for x in checks)}
def record_owned_closure(child):
 try:observation=observe_owned_closure(child)
 except Exception as error:observation={"pid":child.pid,"verified":False,"observationError":repr(error)}
 if id(child) not in retiredChildren and observation["verified"]:
  retiredChildren[id(child)]={**observation,"identityRetiredAt":datetime.datetime.now(datetime.timezone.utc).isoformat(),"futureSignalAuthority":False}
 if id(child) in retiredChildren:
  return {**retiredChildren[id(child)],"currentNumericObservation":observation,"reacquiresSignalAuthority":False}
 return observation
def close_storage_lease():
 if storageLease is None:return
 closure={"at":datetime.datetime.now(datetime.timezone.utc).isoformat()}
 previous_mask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM})
 try:
  children=[]
  for label,child in ownedChildren:
   cleanup=None
   if id(child) not in retiredChildren and child.poll() is None:
    try:cleanup={"waitedCode":terminate_own(child)}
    except Exception as error:cleanup={"error":repr(error)}
   children.append({"label":label,**record_owned_closure(child),"cleanup":cleanup})
  closure.update(children=children,verified=all(x["verified"] for x in children),
   reason="Every actual native/grammar Popen is waited and first verified PID/group closure is retained. Later numeric observations never reacquire signal authority. Empty owned list means no compiler dispatched.")
 except Exception as error:closure.update(verified=False,error=repr(error))
 closure["at"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
 try:
  receipt["managedLeaseClosure"]=closure
  if closure["verified"]:
   storageLease.update(state="finished",closure_state="verified",finished=closure["at"],
    exit_code=receipt.get("exitCode",125),after_bytes=shutil.disk_usage(root).free)
  else:
   storageLease.update(state="running",closure_state="pending",closure_error=closure,
    controller_exit=receipt.get("exitCode",125))
  save_storage_lease()
  (evidence/"managed-lease-closure.json").write_text(json.dumps(closure,indent=2,sort_keys=True))
  (evidence/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
 finally:
  signal.pthread_sigmask(signal.SIG_SETMASK,previous_mask)
def launch_owned(command,label,out,environment=None):
 previous_mask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM})
 child=None
 try:
  envelope=("import json,os,signal,sys; "
   "signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1]))); "
   "argv=json.loads(sys.argv[2]); os.execvpe(argv[0],argv,os.environ)")
  launch=[sys.executable,"-c",envelope,json.dumps(sorted(int(x) for x in previous_mask)),json.dumps(command)]
  child=subprocess.Popen(launch,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,cwd=root,env=environment)
  ownedChildren.append((label,child))
  entry={"label":label,"pid":child.pid,"pgid":child.pid,"originalCommand":command,"samePIDExecEnvelope":True,
   "registeredBeforeSignalUnmask":True,"at":datetime.datetime.now(datetime.timezone.utc).isoformat()}
  storageLease.setdefault("owned_children",[]).append(entry)
  storageLease["child_pid"]=child.pid
  if label=="Original full PinkhaKit Core112":
   receipt["nativeDispatched"]=True;receipt["pid"]=child.pid
  receipt.setdefault("ownedLaunches",[]).append(entry)
  save_storage_lease()
  (evidence/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
  return child
 except BaseException:
  if child is not None:
   if not any(retained is child for _,retained in ownedChildren):ownedChildren.append((label,child))
   terminate_own(child)
  raise
 finally:
  signal.pthread_sigmask(signal.SIG_SETMASK,previous_mask)
def interrupt_owned(signum,frame):
 raise InterruptedError("Owned ExcerptFind phase interrupted by signal "+str(signum))
for caughtSignal in [signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:
 signal.signal(caughtSignal,interrupt_owned)
atexit.register(close_storage_lease)
signal.setitimer(signal.ITIMER_REAL,max(0.001,COLD_PHASE_SECONDS-(time.monotonic()-COLD_STARTED)))

receipt["historicalStudySourceReviews"]=[{"reviewer":"/root/engine_editor","source":"22302a3bc44717d13f1d65f14658fd886d0a40a8","result":"CORE10_SOURCE_CLEAR_UNCHANGED_FROM_4cc384","proofSHA256":"e400e296b31e8665773f8bb160ca28d0d655c273269bff228a978a547905bea5"},{"reviewer":"/root","source":"22302a3bc44717d13f1d65f14658fd886d0a40a8","result":"APP3_SOURCE_CLEAR_WITH_ORIGINAL_POST_SELECTION_CANCELLATION_RESTORED","proofSHA256":"b7e6165f166008a20e04f33ad45ea970c92c31b78908dbe6555274f2e9cce254"}]
receipt["sourceReviews"]=[{"reviewer":"/root/pdf_export_r2","source":"9585573de71ff804c0f8ac39e442761c23e2340a","result":"SOURCE_CLEAR_PENDING_ORIGINAL_CORE18_AND_APP_ACCEPTANCE","proofSHA256":"ca2a28a183f0210367d2df2e86ec2654d534e9af120565a2aac8788c100fbcf7"},{"reviewer":"/root/pdf_export_r2","source":"9585573de71ff804c0f8ac39e442761c23e2340a","result":"COMPLETE_ORIGINAL_INVERSES_AND_CONTRACTS_SOURCE_ONLY","proofSHA256":"97c42c3bd92732a1ae351d512c707882f054af56d7d89472a2822161f727c402"}]
receipt["cacheExclusivity"]="New own private cold phase, current workspace/research locks and exact old Excerpt workspace lock. Prior sealed historical custody and all16 pointers preserved; no reuse, write or recreation of original warm/download caches. New phase owner marker and all managed overlapping reservations are checked."
headerRoot=pathlib.Path("/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.0.sdk")
receipt["numericHeaderBinding"]={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [
 headerRoot/"usr/include/libproc.h",headerRoot/"usr/include/sys/proc_info.h"]}
assert set(receipt["numericHeaderBinding"].values())=={
 "246d87709fc6b9157ce5cf3c475656ac48e0e1ae8bbdc46cf45acd34294448cd",
 "e427fa96b348537b21552b9de71e01039410bcad2cedee5584c5e5fddafd70fc"}
receipt["numericReaderReason"]="Installed libproc observations only. Current owner policy explicitly removes agent-added headcount/spare-process/simulator gates; actual spawn failure, ownership, storage and memory constraints remain real. No process limits changed."
policyPath=pathlib.Path("/Users/m1/AGENTS.md")
assert hashlib.sha256(policyPath.read_bytes()).hexdigest()==MAC2_NATIVE_BINDINGS["hostPolicySHA256"],"Re-read any changed owner policy before dispatch."
(evidence/"host-AGENTS.md").write_bytes(policyPath.read_bytes())
receipt["hostPolicy"]={"path":str(policyPath),"sha256":hashlib.sha256(policyPath.read_bytes()).hexdigest(),"processCountsAreDiagnosticOnly":True}
kernelUIDLimit=int(output(["sysctl","-n","kern.maxprocperuid"]).strip())
softLimit,hardLimit=resource.getrlimit(resource.RLIMIT_NPROC)
limit=min(kernelUIDLimit,softLimit) if softLimit>0 else kernelUIDLimit
receipt["inheritedProcessLimits"]={"soft":softLimit,"hard":hardLimit,"kernelUIDLimit":kernelUIDLimit,"effectiveLimit":limit}
globalLimit=int(output(["sysctl","-n","kern.maxproc"]).strip())
ram=int(output(["sysctl","-n","hw.memsize"]).strip())
headroom=limit-receipt["nativeBefore"]["ownUIDCount"] if receipt["nativeBefore"]["ownUIDCount"] is not None else None
m=re.search(r"memory free percentage:\s*(\d+)%",receipt["memoryPressureBefore"]["stdout"])
memoryFraction=int(m.group(1))/100 if m else 0
receipt["uidHeadroom"]=headroom;receipt["globalHeadroom"]=globalLimit-receipt["nativeBefore"]["totalCount"] if receipt["nativeBefore"]["totalCount"] is not None else None
receipt["memoryFreeFraction"]=memoryFraction
canonicalPolicy=pathlib.Path("/Users/m1/.local/share/mac-storage/mac_storage.py")
canonicalPolicySHA=hashlib.sha256(canonicalPolicy.read_bytes()).hexdigest()
assert canonicalPolicySHA=="612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9","Original lifecycle policy changed; review before dispatch."
(evidence/"canonical-mac_storage.py").write_bytes(canonicalPolicy.read_bytes())
receipt["canonicalResourceAccounting"]={"policy":str(canonicalPolicy),"sha256":canonicalPolicySHA,
 "leasesLines":[47,52],"runBuildLines":[493,531],
 "review":"Root approved lifecycle/business-status separation after bd74 exact current records and ec708 independent policy review.",
 "preservedObligations":"Q08/Q10 original query restoration/UI/marker obligations and exact Cherri exclusive device stay held. No foreign record or owner is modified.",
 "currentProof":"canonical-current-classification-r1/receipt.json SHA bd74d589275c2b1288a3d97cbf0e6da41a3abb7ce3e148854d717e3e4a79f584; five finished records had no declared PGID, process-closure pending or future resource allocation. Current PID absence is diagnostic only."}
import importlib.util
accountingHelper=nativeRoot/"canonical-phase-accounting-r2.py"
assert hashlib.sha256(accountingHelper.read_bytes()).hexdigest()=="77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6"
accountingSpec=importlib.util.spec_from_file_location("pinkha_own_phase_accounting",str(accountingHelper))
accounting=importlib.util.module_from_spec(accountingSpec)
accountingSpec.loader.exec_module(accounting)
receipt["legacyPhasePrimaryProofs"]=accounting.validate_proofs(nativeRoot/"canonical-phase-proof-inputs")
for proof in receipt["legacyPhasePrimaryProofs"]:
 (evidence/("primary-"+pathlib.Path(proof["path"]).name)).write_bytes(pathlib.Path(proof["path"]).read_bytes())
(evidence/"canonical-phase-accounting-r2.py").write_bytes(accountingHelper.read_bytes())
liveLeases=[];terminalLeases=[]
for leasePath in (storageState/"leases").glob("*.json"):
 rawLease=leasePath.read_bytes()
 leaseValue=json.loads(rawLease)
 assert isinstance(leaseValue,dict),{"unknownLeaseSchema":str(leasePath)}
 identity={"path":str(leasePath),"sha256":hashlib.sha256(rawLease).hexdigest(),
  "lifecycleKey":"state","lifecycleValue":leaseValue.get("state")}
 classification=accounting.classify_resource_phase(leaseValue,leasePath,identity["sha256"])
 if classification["terminal"]:
  terminalLeases.append({**identity,"classification":classification,"lease":leaseValue})
  continue
 live=None
 try:os.kill(int(leaseValue.get("pid")),0);live=True
 except ProcessLookupError:live=False
 except (ValueError,TypeError):live=None
 except PermissionError:live=True
 liveLeases.append({**identity,"livePID":live,"lease":leaseValue,"classification":classification,
  "reservationPolicy":"Every unresolved reservation retained; exact six historical finite phases require bound primary proofs and fresh probes. Owner/UI/device/workspace/future obligations remain unchanged."})
receipt["terminalLeaseClassification"]=terminalLeases
receipt["activeOwnCacheLeases"]=[x for x in liveLeases if
 any(str(cache)==str(x["lease"].get(k,"")) or str(root)==str(x["lease"].get(k,""))
     for k in ["derived","workspace","cache","scratch"])]
assert not receipt["activeOwnCacheLeases"],receipt["activeOwnCacheLeases"]
originalSDK="/Users/m1/builds/otz-integration-sdk-82e3b3e5"
diskKeys=["estimate_incremental_bytes","estimatedIncrementalBytes","estimated_incremental_bytes","diskBudgetBytes","incremental_bytes"]
memoryKeys=["estimate_incremental_memory_bytes","estimatedMemoryBytes","estimated_memory_bytes","estimate_memory_bytes","memoryBudgetBytes","memory_bytes","ram_bytes","estimate_ram_bytes"]
def amount(value, keys):
 values=[value[k] for k in keys if k in value]
 assert all(type(v) is int and v>=0 for v in values),{"invalidEstimate":values}
 return max(values,default=0)
def known_exclusive_device_only(value):
 return (value.get("schema")=="cherri-app109-owned-device-reservation/1"
  and value.get("exclusiveDeviceScope") is True
  and value.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312"
  and value.get("runtime")=="com.apple.CoreSimulator.SimRuntime.iOS-27-2"
  and value.get("workspace")=="/Users/m1/builds/cherri-complete202-final-20261202-01/source"
  and not any(k in value for k in diskKeys+memoryKeys))
def lease_growth(value):
 if known_exclusive_device_only(value):return 0 # no quantified bytes; ownership and UNKNOWN resources remain explicitly retained below
 assert any(k in value for k in diskKeys),{"unquantifiedManagedBuildReservation":value}
 return amount(value,diskKeys)
def lease_memory(value):
 return amount(value,memoryKeys)
receipt["unquantifiedExclusiveDevices"]=[
 {"path":x["path"],"uuid":x["lease"]["uuid"],"runtime":x["lease"]["runtime"],"workspace":x["lease"]["workspace"],
 "ownership":"ACTIVE_RESERVED_RETAINED","disk":"UNKNOWN","memory":"UNKNOWN",
 "scope":"Exact known exclusive-device schema retained separately; this genuine macOS component uses no simulator. No zero-growth, released-owner or generic missing-budget inference."}
 for x in liveLeases if known_exclusive_device_only(x["lease"])]
receipt["unquantifiedMemoryReservations"]=[
 {"path":x["path"],"memory":"UNKNOWN","note":"No memory estimate is present; actual current free memory and unchanged dynamic/OS margin remain required. This is not a zero-memory claim."}
 for x in liveLeases if not any(k in x["lease"] for k in memoryKeys)]

otherGrowth=sum(lease_growth(x["lease"]) for x in liveLeases)
otherMemory=sum(lease_memory(x["lease"]) for x in liveLeases)
def peer_matches(agent):
 return [x for x in liveLeases if x["lease"].get("agent_id")==agent and x["lease"].get("conversation_id")=="conv-255b921ab603498188a57fe1ea49dfdb"]
announced='UNBOUND_ROOT_CURRENT_NATIVE752_PEER_FORECAST'
pendingDisk=0;pendingMemory=0
for item in announced:
 disk=sum(lease_growth(x["lease"]) for x in item["matches"])
 memory=sum(lease_memory(x["lease"]) for x in item["matches"])
 item["additionalDisk"]=max(0,item["disk"]-disk)
 item["additionalMemory"]=max(0,item["memory"]-memory)
 item["matchedLeases"]=[x["path"] for x in item.pop("matches")]
 pendingDisk+=item["additionalDisk"];pendingMemory+=item["additionalMemory"]
requiredBytes=otherGrowth+pendingDisk+4*1024**3+COLD_DISK
requiredMemory=otherMemory+pendingMemory+COLD_MEMORY+3*1024**3//2
diagnosticProcessForecast=85+sum(x["processes"] for x in announced)
receipt["liveLeases"]=liveLeases
receipt["reservationBudget"]={"otherLiveGrowth":otherGrowth,"otherLiveMemory":otherMemory,
 "announcedConcurrent":announced,"pendingDisk":pendingDisk,"pendingMemory":pendingMemory,
 "sharedOS":4*1024**3,"ownIncrement":COLD_DISK,"requiredBytes":requiredBytes,
 "requiredMemory":requiredMemory,"diagnosticProcessForecast":diagnosticProcessForecast,"processAdmissionGate":False,
 "memoryForecast":{"ownColdNative":COLD_MEMORY,"OSAndDynamicMargin":3*1024**3//2},
 "zeroQuantifiedIncrementReservations":[x["path"] for x in liveLeases if not known_exclusive_device_only(x["lease"]) and lease_growth(x["lease"])==0],
     "authority":'UNBOUND_ROOT_CURRENT_NATIVE752_AUTHORITY: new actual Source509/26 independent closure, exact separate Native2560/2048 grant and canonical commitment, fresh current complete peer forecast and every unchanged original live-plus-max-difference, unknown-owner, OS and runtime guard are mandatory. The actual current continuing Root allocation requires its own fresh explicit binding and remains UNBOUND here. No PASS or resource release from this preparation.'}
receipt["conflictingOriginalCompiler"]=[x for x in liveLeases if originalSDK in str(x["lease"].get("workspace",""))]
receipt["originalSDKHostBoundary"]="Original SDK/App producer remains on Mac2 under root coordination; no SDK cache, source, lock or pin is changed. Fresh managed leases on this host are protected independently; named process inventory is not claimed complete."
receipt["originalSDKPins"]={}
for pinName in [".storage-pin",".fleet-preserve"]:
 pinPath=pathlib.Path(originalSDK)/pinName
 receipt["originalSDKPins"][str(pinPath)]=hashlib.sha256(pinPath.read_bytes()).hexdigest() if pinPath.is_file() else None
receipt["admissionPassed"]=receipt["freeBefore"]>requiredBytes and ram*memoryFraction>=requiredMemory 
save_progress("admission",{"passed":receipt["admissionPassed"],"uidHeadroom":headroom,"globalHeadroom":receipt["globalHeadroom"],"freeBytes":receipt["freeBefore"],"memoryFraction":memoryFraction})
(evidence/"receipt-started.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
if not receipt["admissionPassed"]:
 receipt["noDispatch"]=True
 receipt["nativeAcceptance"]=False
 receipt["nativeDispatched"]=False
 receipt["ended"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
 receipt["runnerSHA256"]=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
 receipt["inputsUnchanged"]=before==manifest()
 receipt["dependencyPreparation"]="NOT_STARTED"
 receipt["dependencyUnchanged"]=None
 receipt["configurationUnchanged"]=configBefore==configs()
 receipt["gitStatusAfter"]=output(["git","-C",str(root),"status","--porcelain"])
 (evidence/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
 print(json.dumps({k:receipt.get(k) for k in ["source","noDispatch","nativeDispatched","started","ended","admissionPassed","freeBefore","reservationBudget","uidHeadroom","globalHeadroom","memoryFreeFraction","inheritedProcessLimits","runnerSHA256","sourceCount","dependencyCount","inputsUnchanged","dependencyUnchanged","configurationUnchanged","gitStatusAfter"]}));raise SystemExit(75)
storageLease={**plan,"derived":str(cache),"sources":str(buildBase),"packages":str(downloads),"state":"running","pid":os.getpid(),"started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"estimate_incremental_bytes":COLD_DISK,"estimate_incremental_memory_bytes":COLD_MEMORY,"estimate_incremental_processes":85,"before_bytes":receipt["freeBefore"],"ephemeral":False,"execution":"Distinct original full PinkhaKit cold resolve/test; exact unadapted original package and fc4, new private owner/cache, no warm reuse","agent_id":"agent-47d24eb4e77347f6a89ad79ed46edd17","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","run":"chat-244d5457ef784b1384cfaa7e4fc4d880"}
save_storage_lease()
def terminate_own(process):
 if id(process) in retiredChildren:return process.returncode
 if process.poll() is None:
  try:os.killpg(process.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:process.wait(timeout=10)
  except subprocess.TimeoutExpired:
   if process.poll() is None:
    try:os.killpg(process.pid,signal.SIGKILL)
    except ProcessLookupError:pass
   process.wait(timeout=10)
 record_owned_closure(process)
 return process.returncode

# New cold-only helpers. Original warm controller helpers below remain byte-exact.
COLD_SIGNALS={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
COLD_RUSAGE_FIELDS=[("ri_user_time",ctypes.c_uint64),("ri_system_time",ctypes.c_uint64),
 ("ri_pkg_idle_wkups",ctypes.c_uint64),("ri_interrupt_wkups",ctypes.c_uint64),
 ("ri_pageins",ctypes.c_uint64),("ri_wired_size",ctypes.c_uint64),
 ("ri_resident_size",ctypes.c_uint64),("ri_phys_footprint",ctypes.c_uint64),
 ("ri_proc_start_abstime",ctypes.c_uint64),("ri_proc_exit_abstime",ctypes.c_uint64)]
class ColdRusageV0(ctypes.Structure):
 _fields_=[("ri_uuid",ctypes.c_uint8*16)]+COLD_RUSAGE_FIELDS
coldMetrics={"samples":0,"maxAllocatedBytes":0,"maxLogicalBytes":0,"maxRSSBytes":0,
 "transientMissingObservations":0,"maxBudgetIntervalSeconds":0,"lastSampleMonotonic":None}
coldOwnerPath=evidence/".heading-cold-owner.json"
coldOwnerRaw=None
coldSourceRows=None
coldDependencyBefore=None
coldLastDisk=None
coldLastDiskAt=0.0
coldTerminalUsage={}
def cold_checked_file(path,limit=8*1024**2):
 st=path.lstat()
 assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and st.st_size<=limit,str(path)
 raw=path.read_bytes()
 assert len(raw)==st.st_size
 after=path.lstat()
 assert (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)==(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)
 return raw
def cold_private_directory(path):
 st=path.lstat()
 assert stat.S_ISDIR(st.st_mode) and not path.is_symlink() and path.resolve()==path,str(path)
 assert st.st_uid==os.geteuid() and st.st_mode&0o500==0o500 and not st.st_mode&0o7022,str(path)
 return {"path":str(path),"mode":stat.S_IMODE(st.st_mode),"uid":st.st_uid,"gid":st.st_gid,"device":st.st_dev,"inode":st.st_ino}
def cold_source_snapshot():
 rows={}
 for p in sorted(buildBase.rglob("*")):
  rel=p.relative_to(buildBase)
  if ".swiftpm" in rel.parts or ".build" in rel.parts:continue
  st=p.lstat()
  if stat.S_ISDIR(st.st_mode):continue
  assert stat.S_ISREG(st.st_mode) and not p.is_symlink(),str(p)
  raw=cold_checked_file(p)
  rows["Modules/PinkhaKit/"+str(rel)]={"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
   "gitBlob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),"mode":stat.S_IMODE(st.st_mode)}
 return rows
def cold_materialize_original_package():
 global coldOwnerRaw,coldSourceRows
 assert not os.path.lexists(buildBase) and not os.path.lexists(evidence/"private-cache")
 owner={"schema":"pinkha-heading-original-cold-owner/1","agent_id":"agent-47d24eb4e77347f6a89ad79ed46edd17",
  "conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","source":source,
  "phase":str(evidence),"grantSHA256":COLD_GRANT_SHA256,"cacheReuse":False,
  "originalSourceReadOnly":str(root),"coldBuildAllocationBytes":COLD_DISK,"coldMemoryBytes":COLD_MEMORY}
 coldOwnerRaw=(json.dumps(owner,sort_keys=True,indent=2)+"\n").encode()
 with coldOwnerPath.open("xb") as f:f.write(coldOwnerRaw)
 buildBase.mkdir(parents=True,mode=0o700)
 package_rows={name:value for name,value in before.items() if name.startswith("Modules/PinkhaKit/")}
 assert len(package_rows)==352 and len(before)==509
 for name,value in sorted(package_rows.items()):
  original=root/name;raw=cold_checked_file(original)
  assert len(raw)==value["size"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
  target=buildBase/pathlib.PurePosixPath(name).relative_to("Modules/PinkhaKit")
  target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
  with target.open("xb") as f:f.write(raw)
  original_mode=stat.S_IMODE(original.lstat().st_mode)
  assert not original_mode&0o7000 and original_mode&0o400
  target.chmod(original_mode)
  assert stat.S_IMODE(target.lstat().st_mode)==original_mode
 for name in ["scratch","downloads","configuration","security","clang-modules","swift-modules","tmp"]:
  (evidence/"private-cache"/name).mkdir(parents=True,mode=0o700)
 coldSourceRows=cold_source_snapshot()
 assert set(coldSourceRows)==set(package_rows)
 assert {n:{"size":v["size"],"sha256":v["sha256"]} for n,v in coldSourceRows.items()}==package_rows
 receipt["coldOriginalPackage"]={"originalInputs":352,"AppGrammarOriginalInputs":157,"contracts":26,
  "copy":str(buildBase),"allOriginalBytesAndModesPreserved":True,"manifest":coldSourceRows,
  "noGeneratedHarnessOrManifestAdaptation":True}
 (evidence/"cold-original-package-before.json").write_text(json.dumps(coldSourceRows,sort_keys=True,indent=2))
 return owner
def cold_initialize_resource_reader():
 header=headerRoot/"usr/include/sys/resource.h"
 raw=cold_checked_file(header,1024*1024);text=raw.decode()
 body=re.search(r"struct\s+rusage_info_v0\s*\{([^}]+)\}",text,re.S)
 assert body and re.search(r"#define\s+RUSAGE_INFO_V0\s+0\b",text)
 actual=re.findall(r"(uint8_t|uint64_t)\s+(\w+)(?:\[(\d+)\])?\s*;",body.group(1))
 expected=[("uint8_t","ri_uuid","16")]+[("uint64_t",n,"") for n,_ in COLD_RUSAGE_FIELDS]
 assert actual==expected and ctypes.sizeof(ColdRusageV0)==96
 assert hasattr(libproc,"proc_pid_rusage")
 libproc.proc_pid_rusage.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_void_p]
 libproc.proc_pid_rusage.restype=ctypes.c_int
 receipt["coldMemoryReader"]={"api":"proc_pid_rusage/RUSAGE_INFO_V0","structBytes":96,
  "installedHeader":str(header),"installedHeaderSHA256":hashlib.sha256(raw).hexdigest(),
  "fields":[n for n,_ in ColdRusageV0._fields_],"sameUIDCurrentGroupNumericObservationOnly":True,
  "primaryHeaderGitBlob":"dc1871bc8d8380c76581642f0de7997d8b9e3487"}
def cold_allocated_snapshot(activeChild=None):
 active=activeChild is not None and activeChild.returncode is None and any(p is activeChild for _,p in ownedChildren) and id(activeChild) not in retiredChildren
 active_label=next((name for name,p in ownedChildren if p is activeChild),None)
 allocated=0;logical=0;count=0;seen=set();stack=[evidence];misses=[]
 cold_private_directory(evidence)
 assert cold_checked_file(coldOwnerPath,65536)==coldOwnerRaw
 started=time.monotonic()
 mutable=evidence/"private-cache"
 protected=[cache/"checkouts",cache/"repositories",downloads,evidence/"private-cache/configuration",evidence/"private-cache/security"]
 while stack:
  p=stack.pop()
  assert time.monotonic()-started<8 and count<=100000,"bounded own budget enumeration"
  # Source files, owner/phase roots, and closed Git/dependency state are never
  # volatile. During resolve only, its new private scratch/downloads can change.
  allowed_missing=(active and p!=mutable and mutable in p.parents and
   (active_label=="Original full PinkhaKit cold resolve" or
    (active_label=="Original full PinkhaKit Core112" or str(active_label).startswith("App syntax parse: ")) and
    not any(p==q or q in p.parents for q in protected)))
  try:st=p.lstat()
  except FileNotFoundError:
   if allowed_missing:
    assert len(misses)<256,"bounded active compiler temporary observations"
    misses.append(str(p));continue
   raise
  count+=1;key=(st.st_dev,st.st_ino)
  if key not in seen:
   seen.add(key);allocated+=st.st_blocks*512
   if stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode):logical+=st.st_size
  if stat.S_ISDIR(st.st_mode):
   try:
    with os.scandir(p) as it:
     for x in it:
      stack.append(pathlib.Path(x.path))
      assert count+len(stack)<=100000,"bounded own enumeration queue"
   except FileNotFoundError:
    if allowed_missing:
     assert len(misses)<256
     misses.append(str(p));continue
    raise
  else:assert stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode),str(p)
 return {"allocatedBytes":allocated,"logicalBytes":logical,"nodes":count,
  "transientMissing":misses,"activeMutableObservation":active,
  "actualOwnedLabel":active_label,"strictImmutableInventoryClaim":False,
  "elapsedSeconds":time.monotonic()-started}
def cold_budget(label,child=None,force=False):
 global coldLastDisk,coldLastDiskAt
 now=time.monotonic()
 assert now-COLD_STARTED<COLD_PHASE_SECONDS,"cold overall deadline"
 assert cold_checked_file(coldOwnerPath,65536)==coldOwnerRaw
 if force or coldLastDisk is None or now-coldLastDiskAt>=1.0:
  coldLastDisk=cold_allocated_snapshot(child);coldLastDiskAt=time.monotonic()
  coldMetrics["transientMissingObservations"]+=len(coldLastDisk["transientMissing"])
  coldMetrics["maxAllocatedBytes"]=max(coldMetrics["maxAllocatedBytes"],coldLastDisk["allocatedBytes"])
  coldMetrics["maxLogicalBytes"]=max(coldMetrics["maxLogicalBytes"],coldLastDisk["logicalBytes"])
 self_rss=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 groups=[];resident=0
 for label0,p in ownedChildren:
  if p.returncode is not None:continue
  group=direct_pids(2,p.pid,allow_empty=True);values=[]
  for pid in group["pids"]:
   usage=ColdRusageV0();ctypes.set_errno(0)
   code=libproc.proc_pid_rusage(pid,0,ctypes.byref(usage));err=ctypes.get_errno()
   if code and err==3:
    values.append({"pid":pid,"state":"vanished-during-current-numeric-observation"});continue
   assert code==0,{"rusagePID":pid,"return":code,"errno":err}
   resident+=int(usage.ri_resident_size)
   values.append({"pid":pid,"residentBytes":int(usage.ri_resident_size),
    "physicalFootprintBytes":int(usage.ri_phys_footprint),"numericObservationOnly":True})
  groups.append({"label":label0,"pgid":p.pid,"values":values})
 total_rss=self_rss+resident
 coldMetrics["maxRSSBytes"]=max(coldMetrics["maxRSSBytes"],total_rss)
 free=shutil.disk_usage("/System/Volumes/Data").free
 required_free=max(0,requiredBytes-min(coldLastDisk["allocatedBytes"],COLD_DISK))
 disk_limit=COLD_BUILD_DISK_STOP if child is not None and child.returncode is None else COLD_DISK
 sample={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"label":label,
  "elapsedSeconds":time.monotonic()-COLD_STARTED,"selfHighWaterRSS":self_rss,
  "activeOwnedGroupRSS":resident,"sumRSS":total_rss,"groupObservations":groups,
  "currentAllocatedObservation":coldLastDisk,"freeBytes":free,"requiredFreeBytes":required_free,
  "diskStopBytes":disk_limit,"allocationBytes":COLD_DISK,"memoryBytes":COLD_MEMORY}
 last=coldMetrics["lastSampleMonotonic"]
 if last is not None:coldMetrics["maxBudgetIntervalSeconds"]=max(coldMetrics["maxBudgetIntervalSeconds"],now-last)
 coldMetrics["lastSampleMonotonic"]=now;coldMetrics["samples"]+=1
 receipt["coldResourceHighWater"]=dict(coldMetrics)
 with (evidence/"cold-budget-observations.jsonl").open("a") as f:f.write(json.dumps(sample,sort_keys=True)+"\n")
 assert coldLastDisk["allocatedBytes"]<=disk_limit and coldLastDisk["logicalBytes"]<=disk_limit,"cold disk observation ceiling"
 assert total_rss<=COLD_MEMORY,"cold owned process memory ceiling"
 assert free>=required_free,"original OS/peer/remaining-cold-growth floor"
 return sample
def cold_wait_owned(child,label,seconds):
 end=min(time.monotonic()+seconds,COLD_STARTED+COLD_PHASE_SECONDS)
 while True:
  old=signal.pthread_sigmask(signal.SIG_BLOCK,COLD_SIGNALS)
  try:
   if child.returncode is not None:return child.returncode
   pid,status,usage=os.wait4(child.pid,os.WNOHANG)
   assert pid in (0,child.pid)
   if pid:
    child.returncode=os.waitstatus_to_exitcode(status)
    coldTerminalUsage[str(child.pid)]={"label":label,"pid":child.pid,"pgid":child.pid,
     "waitStatus":status,"exitCode":child.returncode,"childMaxRSSBytes":int(usage.ru_maxrss),
     "parentReaped":True,"futureSignalAuthority":False}
    receipt["coldTerminalUsage"]=coldTerminalUsage
    record_owned_closure(child)
    return child.returncode
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
  if time.monotonic()>=end:raise subprocess.TimeoutExpired(label,seconds)
  cold_budget(label,child)
  time.sleep(min(0.2,max(0.0,end-time.monotonic())))
def cold_owned_query(command,label,seconds=20):
 index=len(ownedChildren)
 path=evidence/("cold-query-"+str(index)+".log")
 with path.open("x") as out:
  child=launch_owned(command,label,out,coldEnvironment)
  try:
   try:code=cold_wait_owned(child,label,seconds)
   except subprocess.TimeoutExpired:
    receipt.setdefault("coldQueryTimeouts",[]).append(label)
    code=terminate_own(child)
  except BaseException:
   terminate_own(child);raise
  finally:closure=record_owned_closure(child)
 raw=cold_checked_file(path,8*1024**2)
 assert closure["verified"] and code==0,{"label":label,"code":code,"closure":closure,"log":str(path)}
 return raw.decode()
def cold_git(path,args):
 prefix=["/usr/bin/env","GIT_ALLOW_PROTOCOL=","GIT_NO_LAZY_FETCH=1","GIT_NO_REPLACE_OBJECTS=1",
  "GIT_OPTIONAL_LOCKS=0","GIT_CONFIG_SYSTEM=/dev/null","GIT_CONFIG_GLOBAL=/dev/null",
  "/usr/bin/git","-c","protocol.allow=never","-c","core.fsmonitor=false","-c","gc.auto=0","-C",str(path)]
 return cold_owned_query(prefix+args,"Cold read-only Git: "+" ".join(args)).strip()
def cold_dependency_snapshot(label):
 checkouts=cache/"checkouts";scratch_repos=cache/"repositories";cached_repos=downloads/"repositories"
 for p in [evidence,evidence/"private-cache",cache,downloads,checkouts,scratch_repos,cached_repos]:
  cold_private_directory(p)
 check=[p for p in checkouts.iterdir() if p.is_dir() and not p.is_symlink()]
 scratch=[p for p in scratch_repos.iterdir() if p.is_dir() and not p.is_symlink()]
 cached=[p for p in cached_repos.iterdir() if p.is_dir() and not p.is_symlink()]
 assert len(check)==len(scratch)==len(cached)==1,"one original remote dependency, no guessed cache-name suffix"
 current=check[0];repository=scratch[0];cached_repository=cached[0]
 assert set(p.name for p in checkouts.iterdir())=={current.name}
 directories={}
 for p in [current,current/".git",current/".git/objects",current/".git/objects/info",
           repository,repository/"objects",repository/"objects/info",repository/"objects/pack",
           cached_repository,cached_repository/"objects",cached_repository/"objects/info",cached_repository/"objects/pack"]:
  directories[str(p)]=cold_private_directory(p)
 assert not os.path.lexists(current/".git/commondir")
 assert not os.path.lexists(repository/"objects/info/alternates")
 assert not os.path.lexists(cached_repository/"objects/info/alternates")
 assert cold_git(current,["rev-parse","--is-bare-repository"])=="false"
 origin=cold_git(current,["config","--local","--get-all","remote.origin.url"])
 assert origin==str(repository)
 alternate=current/".git/objects/info/alternates";alternate_binding=None
 if os.path.lexists(alternate):
  raw=cold_checked_file(alternate,65536)
  assert raw==(str(repository/"objects")+"\n").encode()
  alternate_binding={"path":str(alternate),"literal":raw.decode(),"sha256":hashlib.sha256(raw).hexdigest()}
 head=cold_git(current,["rev-parse","HEAD"]);tree=cold_git(current,["rev-parse","HEAD^{tree}"])
 assert head==expectedKit and cold_git(current,["status","--porcelain=v1","--untracked-files=all"])==""
 repositories={}
 for role,path in [("scratch",repository),("cache",cached_repository)]:
  assert cold_git(path,["rev-parse","--is-bare-repository"])=="true"
  url=cold_git(path,["config","--local","--get-all","remote.origin.url"])
  assert url=="https://github.com/davidpovarsky/TorahInspectorKit.git"
  assert cold_git(path,["rev-parse",expectedKit+"^{tree}"])==tree
  config=cold_checked_file(path/"config",65536)
  repositories[role]={"path":str(path),"origin":url,"tree":tree,"configSHA256":hashlib.sha256(config).hexdigest()}
 tracked={}
 raw_tree=cold_git(current,["ls-tree","-rz","--full-tree","HEAD"]).encode()
 for row in raw_tree.split(b"\0"):
  if not row:continue
  desc,name=row.split(b"\t",1);mode,kind,sha=desc.decode().split(" ")
  name=name.decode();assert kind=="blob" and mode in ("100644","100755")
  assert name not in tracked and not pathlib.PurePosixPath(name).is_absolute() and ".." not in pathlib.PurePosixPath(name).parts
  tracked[name]={"mode":mode,"gitBlob":sha}
 assert tracked==COLD_KIT_GIT_INPUTS["files"] and set(tracked)==set(expectedDependency)
 actual={}
 members=set()
 for p in current.rglob("*"):
  rel=p.relative_to(current)
  if ".git" in rel.parts:continue
  st=p.lstat()
  if stat.S_ISDIR(st.st_mode):continue
  assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
  name=str(rel);members.add(name);data=cold_checked_file(p)
  assert name in expectedDependency
  assert len(data)==expectedDependency[name]["size"] and hashlib.sha256(data).hexdigest()==expectedDependency[name]["sha256"]
  assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==tracked[name]["gitBlob"]
  assert bool(st.st_mode&0o111)==(tracked[name]["mode"]=="100755")
  assert st.st_mode&0o400 and not st.st_mode&0o7000 and st.st_uid==os.geteuid()
  actual[name]={"size":len(data),"sha256":hashlib.sha256(data).hexdigest(),"mode":stat.S_IMODE(st.st_mode),
   "gitBlob":tracked[name]["gitBlob"]}
 assert len(actual)==417 and members==set(tracked)
 value={"path":str(current),"head":head,"tree":tree,"files":actual,"directories":directories,
  "checkoutOrigin":origin,"alternate":alternate_binding,"repositories":repositories,
  "gitReadNetworkDenied":True,"noForeignOrNestedAlternates":True}
 (evidence/(label+"-cold-dependency.json")).write_text(json.dumps(value,sort_keys=True,indent=2))
 return current,value
def cold_bundle_copy_budget(bundle):
 started=time.monotonic();nodes=0;required=0
 unit=max(4096,int(os.statvfs(evidence).f_frsize))
 stack=[bundle]
 while stack:
  assert time.monotonic()-started<8 and nodes<100000
  p=stack.pop();st=p.lstat();nodes+=1
  assert stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode)
  required+=unit
  if stat.S_ISDIR(st.st_mode):
   with os.scandir(p) as it:
    for entry in it:
     stack.append(pathlib.Path(entry.path))
     assert nodes+len(stack)<=100000
  else:required+=((st.st_size+unit-1)//unit)*unit
 sample=cold_budget("before-sealed-bundle-copy",force=True)
 observed=sample["currentAllocatedObservation"]
 assert max(observed["allocatedBytes"],observed["logicalBytes"])+required+32*1024**2<=COLD_DISK
 assert shutil.disk_usage(evidence).free-required>=requiredBytes-COLD_DISK+32*1024**2
 return {"nodes":nodes,"allocationUnit":unit,"roundedCopyUpperForecastBytes":required,
  "metadataReserveBytes":32*1024**2,"currentObserved":observed,
  "claim":"Finite pre-copy admission estimate; actual allocation is checked again after copy."}

COLD_REQUIRED_INPUTS={'input-00-run-heading-destination10-mac1-r1.py': {'bytes': 102465, 'sha256': '18c5070557cee00f77bd30db65bd3e8cda1f487c756095fa666bcf76110a9e52', 'mode': 420}, 'input-01-native-spec-r1.json': {'bytes': 69748, 'sha256': '5bf7963771392dff321b958805c02475d33beb483ed567e386838040bbd9cacb', 'mode': 420}, 'input-02-native-r1-transport.json': {'bytes': 2191, 'sha256': '3df34dedee96c2d64cce39a50b69ab0bd483f377c37bf1cb477408df115577da', 'mode': 420}, 'input-03-native-r1-stdout.bin': {'bytes': 545, 'sha256': '921d3b4c282e582801e793d04a9f16f86675e6d25aeb2401a2ffc4b2936c72bb', 'mode': 420}, 'input-04-native-r1-stderr.bin': {'bytes': 317, 'sha256': '8dfa76f221033f1fc7f76554e0e99dddc665256f54284c06dd56fa3de290dec3', 'mode': 420}, 'input-05-actual-early-refusal-r1.json': {'bytes': 6658, 'sha256': 'aaf3241a4dae2f3a6aa937db4f67acd38bff23f683de846a63ced5da7980b0eb', 'mode': 420}, 'input-06-native-r1-independent-closure.json': {'bytes': 13197, 'sha256': 'ddbf7e227dd3e8f1fbd3f3647f367fdd1050fa299ebce42c1f8fc6503ba62cb2', 'mode': 420}, 'input-07-native-r1-independent-read-transport.json': {'bytes': 902, 'sha256': '01a15d2dbc3fc099068f9098fc92d304c8595c8febb134ad6e9907b4204f5590', 'mode': 420}, 'input-08-heading-destination-native-r1-refusal.tar.gz': {'bytes': 317630, 'sha256': '30ab87a65c86a9c6272b66b51a81c0ee8e70df6be374d0f62b6e7ce04a3f3f29', 'mode': 420}, 'input-09-manifest.json': {'bytes': 56859, 'sha256': '861c435a0b0d5c33875b7e8835ea7858d50d3d733ce56a6cad060b944623ba76', 'mode': 420}, 'input-10-complete-readback-r1.json': {'bytes': 23220, 'sha256': 'cf1b60296d35a5e38a7b4896693298bf9f00765470500214e404294651e47569', 'mode': 420}, 'input-11-root-actual-refusal-and-custody-review-r1.json': {'bytes': 4770, 'sha256': 'e7da5c53a853797fb558539f412a4249ac8483764ead5266a6edad9eee03bb8f', 'mode': 420}, 'input-12-root-ended-native-resource-disposition-r1.json': {'bytes': 1453, 'sha256': '704bc1b40abde5819d13cd0514fc190427ad8a229bbfca77ea1a9bf759303fcd', 'mode': 420}, 'input-13-root-actual-source-and-closure-review-r1.json': {'bytes': 3504, 'sha256': '68eb3620734b43e8dadc561edf622de8a6ac469c364d3c72647ec0af1eebab3c', 'mode': 420}, 'input-14-root-ended-source-stage-disposition-r1.json': {'bytes': 1270, 'sha256': '4b6d501c830ec8c8ff959a341bec806d56671322bddffe74784fd06929805cf7', 'mode': 420}, 'input-15-root-actual-source-stage-review-r1.json': {'bytes': 6508, 'sha256': '58c128fb9923dbbce246984d6b8370742f56ff354d425f068f7e5e7bb381518b', 'mode': 420}, 'input-16-current-pdf-core12-native-grant.json': {'bytes': 10812, 'sha256': '10ee3038bcb7e3aad091ef6318f74353ac1030cb5bd63fcbd6b89901b68231b9', 'mode': 420}}

coldKitMapRaw=cold_checked_file(coldControls/"original-fc4-git-inputs.json")
assert hashlib.sha256(coldKitMapRaw).hexdigest()=="45f25ddb5f09171a5bc17751ad4d6761655a24dab76bdec3e58790c92861403a"
COLD_KIT_GIT_INPUTS=json.loads(coldKitMapRaw)
assert COLD_KIT_GIT_INPUTS["revision"]==expectedKit and len(COLD_KIT_GIT_INPUTS["files"])==417
for name,binding in COLD_REQUIRED_INPUTS.items():
 p=coldControls/name;raw=cold_checked_file(p,8*1024**2)
 assert len(raw)==binding["bytes"] and hashlib.sha256(raw).hexdigest()==binding["sha256"] and stat.S_IMODE(p.lstat().st_mode)==binding["mode"]
 (evidence/("retained-"+name)).write_bytes(raw)
receipt["priorWarmRefusal"]={"actualChildren":0,"actualNativeMethods":0,"oldWarmPath":str(oldWarmCache),
 "RootDispositionSHA256":"704bc1b40abde5819d13cd0514fc190427ad8a229bbfca77ea1a9bf759303fcd",
 "allBoundRetainedInputs":COLD_REQUIRED_INPUTS,"notAReplay":True}
assert output(["git","-C",str(root.parent/"color-cohort"),"rev-parse","HEAD"]).strip()=="83eac610282470663ef9ae493070ee4576f07d49"
cold_initialize_resource_reader()
cold_materialize_original_package()
coldEnvironment=dict(os.environ)
for key in ["GIT_CONFIG_COUNT","GIT_CONFIG_PARAMETERS","GIT_DIR","GIT_WORK_TREE","GIT_INDEX_FILE",
 "GIT_OBJECT_DIRECTORY","GIT_ALTERNATE_OBJECT_DIRECTORIES","SWIFTPM_MIRROR_CONFIG",
 "SWIFTPM_CUSTOM_BIN_DIR","TOOLCHAINS","SDKROOT"]:
 coldEnvironment.pop(key,None)
for key in list(coldEnvironment):
 if key.startswith("GIT_CONFIG_KEY_") or key.startswith("GIT_CONFIG_VALUE_"):
  coldEnvironment.pop(key,None)
for key in ["GIT_CONFIG","GIT_COMMON_DIR","GIT_NAMESPACE","GIT_REPLACE_REF_BASE"]:
 coldEnvironment.pop(key,None)
assert "SWIFTCI_USE_LOCAL_DEPS" not in os.environ
coldEnvironment.update(GIT_CONFIG_SYSTEM="/dev/null",GIT_CONFIG_GLOBAL="/dev/null",GIT_TERMINAL_PROMPT="0",
 GIT_ALLOW_PROTOCOL="https:file",GIT_NO_LAZY_FETCH="1",GIT_NO_REPLACE_OBJECTS="1",GIT_OPTIONAL_LOCKS="0",
 CLANG_MODULE_CACHE_PATH=str(evidence/"private-cache/clang-modules"),
 SWIFTPM_MODULECACHE_OVERRIDE=str(evidence/"private-cache/swift-modules"),
 TMPDIR=str(evidence/"private-cache/tmp"),TERM="dumb",NO_COLOR="1",CLICOLOR="0")
testHelp=cold_owned_query(["/usr/bin/xcrun","swift","test","--help"],"Original Swift test help",30)
packageHelp=cold_owned_query(["/usr/bin/xcrun","swift","package","--help"],"Original Swift package help",30)
for option in ["--package-path","--scratch-path","--cache-path","--config-path","--security-path"]:
 assert option in testHelp and option in packageHelp
assert "--disable-automatic-resolution" in testHelp and "--jobs" in testHelp and "--filter" in testHelp
receipt["installedOriginalHelpSHA256"]={"test":hashlib.sha256(testHelp.encode()).hexdigest(),"package":hashlib.sha256(packageHelp.encode()).hexdigest()}
receipt["coldScopedProtocols"]={"commands":[resolveCommand,cmd],"protocols":["https","file"],
 "originalRemote":"https://github.com/davidpovarsky/TorahInspectorKit.git","globalConfigurationChanged":False,
 "ordinaryGitReadersNetworkDenied":True,"originalPackageAndPinsUnchanged":True}
cold_budget("pre-resolve",force=True)
with (evidence/"swift-resolve.log").open("w") as log:
 resolveProcess=launch_owned(resolveCommand,"Original full PinkhaKit cold resolve",log,coldEnvironment)
 try:
  try:resolveCode=cold_wait_owned(resolveProcess,"original-cold-resolve",COLD_RESOLVE_SECONDS)
  except subprocess.TimeoutExpired:
   receipt["resolveTimeout"]=True;resolveCode=terminate_own(resolveProcess)
 except BaseException:
  terminate_own(resolveProcess);raise
 finally:resolveClosure=record_owned_closure(resolveProcess)
receipt["coldResolution"]={"command":resolveCommand,"exitCode":resolveCode,"closure":resolveClosure,
 "logSHA256":hashlib.sha256((evidence/"swift-resolve.log").read_bytes()).hexdigest()}
assert resolveClosure["verified"] and resolveCode==0,receipt["coldResolution"]
assert cold_source_snapshot()==coldSourceRows and before==manifest() and configBefore==configs()
dep,coldDependencyBefore=cold_dependency_snapshot("before-native")
receipt["dependencyPreparation"]="ACTUAL_ORIGINAL_COLD_RESOLVE_AND_FULL417_VERIFIED"
receipt["coldActualDependencyPath"]=str(dep)
cold_budget("pre-native",force=True)

assert before==manifest() and configBefore==configs(),"source, Package.resolved or mirrors changed before test"
assert output(["git","-C",str(dep),"rev-parse","HEAD"]).strip()==expectedKit
assert output(["git","-C",str(dep),"status","--porcelain"])==""
depPaths=output(["git","-C",str(dep),"ls-files","-z"]).split("\0")
def dep_manifest():
 return {p:{"size":(dep/p).stat().st_size,"sha256":hashlib.sha256((dep/p).read_bytes()).hexdigest()} for p in depPaths if p}
depBefore=dep_manifest()
assert depBefore==expectedDependency,"resolved original fc4 files differ from sealed417 original dependency inputs"
receipt["dependencyCount"]=len(depBefore)
receipt["original417DependencyBytesVerified"]=True
(evidence/"dependency-before.json").write_text(json.dumps(depBefore,indent=2,sort_keys=True))
receipt["appGrammar"]=[]
for app in apps:
 grammarCommand=["/usr/bin/xcrun","swiftc","-frontend","-parse",str(app)]
 grammarLog=evidence/(app.stem+"-grammar.log")
 with grammarLog.open("w") as out:
  grammarProcess=launch_owned(grammarCommand,"App syntax parse: "+app.name,out,coldEnvironment)
  try:
   try:grammarCode=cold_wait_owned(grammarProcess,"original-app-grammar",30)
   except subprocess.TimeoutExpired:grammarCode=terminate_own(grammarProcess)
  except BaseException:
   terminate_own(grammarProcess)
   raise
  finally:grammarClosure=record_owned_closure(grammarProcess)
 grammarGroup=grammarClosure.get("group",{"pids":["unverified"]})
 grammarChecks=grammarClosure.get("checks",[{"closed":False,"result":"closure unverified"}])
 grammarResult={"path":str(app.relative_to(root)),"sha256":hashlib.sha256(app.read_bytes()).hexdigest(),
  "command":grammarCommand,"pid":grammarProcess.pid,"exitCode":grammarCode,"group":grammarGroup,"checks":grammarChecks,
  "closureVerified":not grammarGroup["pids"] and all(x["closed"] for x in grammarChecks),
  "logSHA256":hashlib.sha256(grammarLog.read_bytes()).hexdigest()}
 receipt["appGrammar"].append(grammarResult)
 (evidence/"app-grammar.json").write_text(json.dumps(receipt["appGrammar"],indent=2,sort_keys=True))
 assert grammarResult["closureVerified"],grammarResult
 assert grammarCode==0,grammarResult
receipt['appGrammarNote']='The 157 exact current original App/fixture paths receive syntax parsing only. Original targets/schemes/plans remain unchanged. All 961 mapped App methods remain NOT_RUN and are not Core752. App typecheck/runtime/mounted/RTL/service/device/TestFlight acceptance remains separate.'
nativeEnvironment=coldEnvironment
with (evidence/"swift-test.log").open("w") as log:
 nativeProcess=launch_owned(cmd,"Original full PinkhaKit Core112",log,nativeEnvironment)
 save_progress("swift-test-dispatched",{"pid":nativeProcess.pid,"command":cmd})
 (evidence/"pid.json").write_text(json.dumps({"pid":nativeProcess.pid,"source":source}))
 try:
  try:receipt["exitCode"]=cold_wait_owned(nativeProcess,"original-cold-native18",COLD_TEST_SECONDS)
  except subprocess.TimeoutExpired:
   receipt["timeout"]=True;receipt["exitCode"]=terminate_own(nativeProcess)
 except BaseException:
  terminate_own(nativeProcess)
  raise
 finally:
  receipt["nativeImmediateClosure"]=record_owned_closure(nativeProcess)
save_progress("swift-test-terminal",{"exitCode":receipt["exitCode"],"timeout":receipt.get("timeout",False)})
receipt["oldSourcePointersAfter"]={}
assert len(oldPointerPaths)==4 and set(preparation["originalMetadata"])=={str(p) for p in oldPointerPaths}
for p in oldPointerPaths:
 path=str(p);value=preparation["originalMetadata"][path]
 try:pointerStat=p.lstat()
 except FileNotFoundError:pointerStat=None
 if pointerStat is None:
  afterPointer=None
 else:
  assert stat.S_ISREG(pointerStat.st_mode) and not p.is_symlink(),{"unexpectedPointerType":str(p),"mode":pointerStat.st_mode}
  pointerRaw=p.read_bytes()
  assert len(pointerRaw)==pointerStat.st_size,{"pointerSizeChanged":str(p)}
  afterPointer={"sha256":hashlib.sha256(pointerRaw).hexdigest(),"bytes":len(pointerRaw)}
 receipt["oldSourcePointersAfter"][path]=afterPointer
 assert afterPointer==value,{"oldSourcePointerChanged":path,"before":value,"after":afterPointer}
assert len(receipt["oldSourcePointersAfter"])==4 and set(receipt["oldSourcePointersAfter"])=={str(p) for p in oldPointerPaths}
receipt["oldSourcePointersUnchanged"]=True

receipt["priorHeadingPointersAfter"]={}
assert len(acceptedHeadingPointerPaths)==4 and set(acceptedHeadingPointersBefore)=={str(p) for p in acceptedHeadingPointerPaths}
for p in acceptedHeadingPointerPaths:
 try:pointerStat=p.lstat()
 except FileNotFoundError:pointerStat=None
 if pointerStat is None:
  afterPointer=None
 else:
  assert stat.S_ISREG(pointerStat.st_mode) and not p.is_symlink(),{"unexpectedPointerType":str(p),"mode":pointerStat.st_mode}
  pointerRaw=p.read_bytes()
  assert len(pointerRaw)==pointerStat.st_size,{"pointerSizeChanged":str(p)}
  afterPointer={"sha256":hashlib.sha256(pointerRaw).hexdigest(),"bytes":len(pointerRaw)}
 receipt["priorHeadingPointersAfter"][str(p)]=afterPointer
 assert afterPointer==acceptedHeadingPointersBefore[str(p)],{"acceptedHeadingPointerChanged":str(p)}
assert receipt["priorHeadingPointersAfter"]==acceptedHeadingPointersBefore
receipt["priorHeadingPointersUnchanged"]=True

receipt["priorStudyPointersAfter"]={}
assert len(acceptedStudyPointerPaths)==4 and set(acceptedStudyPointersBefore)=={str(p) for p in acceptedStudyPointerPaths}
for p in acceptedStudyPointerPaths:
 try:pointerStat=p.lstat()
 except FileNotFoundError:pointerStat=None
 if pointerStat is None:
  afterPointer=None
 else:
  assert stat.S_ISREG(pointerStat.st_mode) and not p.is_symlink(),{"unexpectedPointerType":str(p),"mode":pointerStat.st_mode}
  pointerRaw=p.read_bytes()
  assert len(pointerRaw)==pointerStat.st_size,{"pointerSizeChanged":str(p)}
  afterPointer={"sha256":hashlib.sha256(pointerRaw).hexdigest(),"bytes":len(pointerRaw)}
 receipt["priorStudyPointersAfter"][str(p)]=afterPointer
 assert afterPointer==acceptedStudyPointersBefore[str(p)],{"acceptedStudyPointerChanged":str(p)}
assert receipt["priorStudyPointersAfter"]==acceptedStudyPointersBefore
receipt["priorStudyPointersUnchanged"]=True
receipt["priorExcerptPointersAfter"]={}
assert len(acceptedExcerptPointerPaths)==4 and set(acceptedExcerptPointersBefore)=={str(p) for p in acceptedExcerptPointerPaths}
for p in acceptedExcerptPointerPaths:
 try:pointerStat=p.lstat()
 except FileNotFoundError:pointerStat=None
 if pointerStat is None:
  afterPointer=None
 else:
  assert stat.S_ISREG(pointerStat.st_mode) and not p.is_symlink(),{"unexpectedPointerType":str(p),"mode":pointerStat.st_mode}
  pointerRaw=p.read_bytes()
  assert len(pointerRaw)==pointerStat.st_size,{"pointerSizeChanged":str(p)}
  afterPointer={"sha256":hashlib.sha256(pointerRaw).hexdigest(),"bytes":len(pointerRaw)}
 receipt["priorExcerptPointersAfter"][str(p)]=afterPointer
 assert afterPointer==acceptedExcerptPointersBefore[str(p)],{"acceptedExcerptPointerChanged":str(p)}
assert receipt["priorExcerptPointersAfter"]==acceptedExcerptPointersBefore
receipt["priorExcerptPointersUnchanged"]=True
sourceContractsAfter={}
for name,item in sourceFreeze["originalContracts"].items():
 p=pathlib.Path(item["path"]);contractStat=p.lstat();raw=p.read_bytes()
 assert stat.S_ISREG(contractStat.st_mode) and not p.is_symlink()
 sourceContractsAfter[name]={"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"mode":stat.S_IMODE(contractStat.st_mode)}
assert sourceContractsAfter==sourceContractsBefore
receipt["originalContractsUnchanged"]=True
(evidence/"source-contracts-after.json").write_text(json.dumps(sourceContractsAfter,indent=2,sort_keys=True))

currentSourceParentAfter={}
for name,value in currentSourceParentBefore.items():
 path=pathlib.Path(name)
 try:st=path.lstat()
 except FileNotFoundError:st=None
 if value is None:
  assert st is None
  currentSourceParentAfter[name]=None
 else:
  assert st is not None and stat.S_ISREG(st.st_mode) and not path.is_symlink()
  raw=path.read_bytes();assert len(raw)==st.st_size==value["bytes"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
  currentSourceParentAfter[name]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
assert currentSourceParentAfter==currentSourceParentBefore
receipt["sourceParentBinding"]=sourceFreeze["sourceParentBinding"]
receipt["currentSourceParentPointersBefore"]=currentSourceParentBefore
receipt["currentSourceParentPointersAfter"]=currentSourceParentAfter
receipt["currentSourceParentPointersUnchanged"]=True
assert ownedPin.read_bytes()==ownedPinBefore,"own retention pin changed"
receipt["ownedRetentionPinUnchanged"]=True
after=manifest();depAfter=dep_manifest()
assert cold_source_snapshot()==coldSourceRows
coldDependencyAfterPath,coldDependencyAfter=cold_dependency_snapshot("after-native")
assert coldDependencyAfterPath==dep and coldDependencyAfter==coldDependencyBefore
assert not os.path.lexists(oldWarmCache),"Old warm path changed during distinct cold phase."
oldDownloadsAfterStat=oldDownloads.lstat()
assert (oldDownloadsAfterStat.st_dev,oldDownloadsAfterStat.st_ino,oldDownloadsAfterStat.st_mode,oldDownloadsAfterStat.st_uid,oldDownloadsAfterStat.st_gid,oldDownloadsAfterStat.st_mtime_ns)==oldDownloadsBefore
receipt["coldOriginalPackageUnchanged"]=True
receipt["coldOriginal417ProvenanceUnchanged"]=True
receipt["oldWarmPathStillAbsent"]=True
receipt["oldDownloadsRootMetadataUnchanged"]=True
receipt["oldDownloadsContentsNotReadOrModified"]=True
receipt["coldPostNativeBudget"]=cold_budget("post-native",force=True)
(evidence/"source-after.json").write_text(json.dumps(after,indent=2,sort_keys=True))
(evidence/"dependency-after.json").write_text(json.dumps(depAfter,indent=2,sort_keys=True))
receipt["inputsUnchanged"]=before==after;receipt["dependencyUnchanged"]=depBefore==depAfter
receipt["configurationBefore"]=configBefore;receipt["configurationAfter"]=configs()
receipt["configurationUnchanged"]=configBefore==receipt["configurationAfter"]
receipt["changedInputs"]=[p for p in before if before[p]!=after[p]]
receipt["gitStatusAfter"]=output(["git","-C",str(root),"status","--porcelain"])
receipt["dependencyHead"]=run(["git","-C",str(dep),"rev-parse","HEAD"])
receipt["dependencyStatus"]=run(["git","-C",str(dep),"status","--porcelain"])
receipt["ended"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
receipt["freeAfter"]=shutil.disk_usage("/System/Volumes/Data").free
receipt["logSHA256"]=hashlib.sha256((evidence/"swift-test.log").read_bytes()).hexdigest()
receipt["runnerSHA256"]=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
logText=(evidence/"swift-test.log").read_text()
testFiles=[('PinkhaResearchQuestionStudyTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyTests.swift', 10), ('PinkhaResearchQuestionStudyNavigationTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyNavigationTests.swift', 10), ('PinkhaResearchQuestionStudyRemovalContinuationTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyRemovalContinuationTests.swift', 10), ('PinkhaResearchQuestionStudyStateChangeTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyStateChangeTests.swift', 10), ('PinkhaResearchSourceQuestionsTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionsTests.swift', 7), ('PinkhaResearchSourceQuestionPresentationTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionPresentationTests.swift', 5), ('PinkhaResearchTopicQuestionsBatchingTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionsBatchingTests.swift', 10), ('PinkhaResearchSourceQuestionFilteringTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionFilteringTests.swift', 10), ('PinkhaResearchSourceQuestionStudyTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceQuestionStudyTests.swift', 10), ('PinkhaResearchTopicQuestionsTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionsTests.swift', 10), ('PinkhaResearchTopicQuestionFilteringTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionFilteringTests.swift', 10), ('PinkhaResearchTopicQuestionStudyTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionStudyTests.swift', 10), ('PinkhaDOCXCalloutExportTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift', 10), ('PinkhaDOCXImageResourceReuseTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXImageResourceReuseTests.swift', 9), ('PinkhaDOCXMixedDirectionTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXMixedDirectionTests.swift', 9), ('PinkhaDOCXPropertyOrderingTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXPropertyOrderingTests.swift', 10), ('PinkhaDOCXQuotePresentationTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXQuotePresentationTests.swift', 8), ('PinkhaDocumentExportFileNameTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift', 12), ('PinkhaDocumentLinkOccurrencesTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentLinkOccurrencesTests.swift', 10), ('PinkhaHeadingDestinationIntentTests', 'Tests/PinkhaKitTests/Authoring/PinkhaHeadingDestinationIntentTests.swift', 10), ('PinkhaRevisionBookmarksTests', 'Tests/PinkhaKitTests/Authoring/PinkhaRevisionBookmarksTests.swift', 15), ('PinkhaDocumentReferenceComparisonSelectionTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaDocumentReferenceComparisonSelectionTests.swift', 10), ('PinkhaResearchBlockQuestionsTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchBlockQuestionsTests.swift', 20), ('PinkhaResearchCitationSelectionTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchCitationSelectionTests.swift', 10), ('PinkhaResearchQuestionSourceSelectionTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionSourceSelectionTests.swift', 10), ('PinkhaResearchSharedDocumentsRetryTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsRetryTests.swift', 10), ('PinkhaResearchSourceStudyNavigationTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyNavigationTests.swift', 17), ('PinkhaResearchTopicDocumentFilteringTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicDocumentFilteringTests.swift', 10), ('PinkhaResearchBlockQuestionStudyTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchBlockQuestionStudyTests.swift', 16), ('PinkhaDocumentReferenceComparisonTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaDocumentReferenceComparisonTests.swift', 11), ('PinkhaResearchCitationReviewTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchCitationReviewTests.swift', 10), ('PinkhaResearchQuestionSourcesTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionSourcesTests.swift', 7), ('PinkhaResearchSharedDocumentsTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsTests.swift', 8), ('PinkhaResearchSourceStudyTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyTests.swift', 10), ('PinkhaResearchTopicDocumentsTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicDocumentsTests.swift', 10), ('PinkhaDOCXTextColorTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDOCXTextColorTests.swift', 6), ('PinkhaAuthoringExportTests', 'Tests/PinkhaKitTests/Authoring/PinkhaAuthoringExportTests.swift', 30), ('PinkhaFootnoteNavigatorTests', 'Tests/PinkhaKitTests/Authoring/PinkhaFootnoteNavigatorTests.swift', 30), ('PinkhaRevisionNameRemovalPresentationTests', 'Tests/PinkhaKitTests/Authoring/PinkhaRevisionNameRemovalPresentationTests.swift', 28), ('PinkhaDocumentOutlineFocusTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentOutlineFocusTests.swift', 13), ('PinkhaResearchExcerptFindComparisonTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchExcerptFindComparisonTests.swift', 16), ('PinkhaResearchExcerptFindTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchExcerptFindTests.swift', 10), ('PinkhaResearchSourceStudyComparisonTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyComparisonTests.swift', 16), ('PinkhaResearchTopicDocumentOverlapTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicDocumentOverlapTests.swift', 16), ('PinkhaResearchTopicQuestionOverlapTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionOverlapTests.swift', 16), ('PinkhaSourceComparisonDifferenceReviewTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonDifferenceReviewTests.swift', 16), ('PinkhaSourceComparisonDifferencesTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonDifferencesTests.swift', 7), ('PinkhaSourceComparisonTextDifferencesTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonTextDifferencesTests.swift', 7), ('PinkhaDocumentSourceOccurrenceReviewTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentSourceOccurrenceReviewTests.swift', 20), ('PinkhaDocumentSectionContentsTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentSectionContentsTests.swift', 18), ('PinkhaResearchSourceStudyQuestionHandoffTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyQuestionHandoffTests.swift', 20), ('PinkhaDocumentSectionSourceReviewTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentSectionSourceReviewTests.swift', 20), ('PinkhaDocumentSourceLocationsTests', 'Tests/PinkhaKitTests/Authoring/Navigation/PinkhaDocumentSourceLocationsTests.swift', 10), ('PinkhaResearchCitationComparisonTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchCitationComparisonTests.swift', 20), ('PinkhaDocumentSectionSearchTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentSectionSearchTests.swift', 22), ('PinkhaDocumentSectionLinkReviewTests', 'Tests/PinkhaKitTests/Authoring/PinkhaDocumentSectionLinkReviewTests.swift', 27), ('PinkhaResearchQuotePlanTests', 'Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuotePlanTests.swift', 20)]
expectedNames=[]
for className,testPath,methodCount in testFiles:
 testSource=(base/testPath).read_text()
 assert re.search(r"\bclass\s+"+className+r"\s*:\s*XCTestCase",testSource)
 methodNames=sorted(re.findall(r"\bfunc (test\w+)\(",testSource))
 assert len(methodNames)==len(set(methodNames))==methodCount
 expectedNames.extend(className+"."+name for name in methodNames)
expectedNames=sorted(expectedNames)
assert len(expectedNames)==len(set(expectedNames))==752
receipt["unchangedAcceptanceMethodsNotSelected"]=[]
# Preserve the physical log; normalize only the exact observed SwiftPM interleaving.
rawLogBytes=(evidence/"swift-test.log").read_bytes()
assert hashlib.sha256(rawLogBytes).hexdigest()==receipt["logSHA256"]
knownInterleavingWarning=b"warning: '--build-system native' has been deprecated and will be removed in a future release; please report an issue at https://github.com/swiftlang/swift-package-manager/issues if you are unable to adopt the default build system.\n"
knownInterleavingProfiles=[
 (b"Test Case",b"passed",None),
 (b"Tes",b"failed",b"Test Case '-[PinkhaKitTests.PinkhaDOCXCalloutExportTests testNativeImageIconIDIsExplicitlyRefusedAndNeverReplacedByAnEmoji]' failed (0.000 seconds).\n"),
 (b"Test Case '-[PinkhaKitTests.PinkhaResearchSharedDocumentsTests testCapturePairRequiresDistinctCanonicalSourcesAndExactSc", b'passed', b"Test Case '-[PinkhaKitTests.PinkhaResearchSharedDocumentsTests testCapturePairRequiresDistinctCanonicalSourcesAndExactScope]' passed (0.000 seconds).\n")
]
interleavingOffsets=sorted((match.start(),prefix,state,exactRecord) for prefix,state,exactRecord in knownInterleavingProfiles for match in re.finditer(re.escape(prefix+knownInterleavingWarning),rawLogBytes))
assert len(interleavingOffsets)<=1,"Only the one observed original SwiftPM warning interleaving is supported"
strictLogView=rawLogBytes
interleavingWitnesses=[]
for recordStart,prefix,state,exactRecord in reversed(interleavingOffsets):
 assert recordStart==0 or rawLogBytes[recordStart-1:recordStart]==b"\n","Interleaving must begin at a complete Test Case record boundary"
 warningStart=recordStart+len(prefix)
 warningEnd=warningStart+len(knownInterleavingWarning)
 recordEnd=rawLogBytes.find(b"\n",warningEnd)
 assert recordEnd!=-1,"Interleaving requires a complete original terminated Test Case record"
 recordEnd+=1
 originalRecord=rawLogBytes[recordStart:recordEnd]
 derivedRecord=rawLogBytes[recordStart:warningStart]+rawLogBytes[warningEnd:recordEnd]
 match=re.fullmatch(rb"Test Case '-\[(?:\w+\.)?(\w+) (test\w+)\]' "+state+rb" \([0-9]+(?:\.[0-9]+)? seconds\)\.\n",derivedRecord)
 assert match,"Only the exact complete original terminal-record grammar for the observed profile may be reconstructed"
 if exactRecord is not None:assert derivedRecord==exactRecord,"Only the physically observed exact terminal-record bytes may be reconstructed"
 method=".".join(value.decode("ascii") for value in match.groups())
 assert method in expectedNames,"The reconstructed record must name an exact original selected method"
 assert rawLogBytes[warningStart:warningEnd]==knownInterleavingWarning and len(knownInterleavingWarning)==231
 strictLogView=strictLogView[:warningStart]+strictLogView[warningEnd:]
 interleavingWitnesses.append({"recordStart":recordStart,"recordEnd":recordEnd,"warningStart":warningStart,"warningEnd":warningEnd,
  "insertedBytes":len(knownInterleavingWarning),"insertedSHA256":hashlib.sha256(knownInterleavingWarning).hexdigest(),
  "originalRecordSHA256":hashlib.sha256(originalRecord).hexdigest(),"derivedRecordSHA256":hashlib.sha256(derivedRecord).hexdigest(),"method":method})
receipt["originalStrictParserDerivedView"]={"rawBytes":len(rawLogBytes),"rawSHA256":hashlib.sha256(rawLogBytes).hexdigest(),
 "viewBytes":len(strictLogView),"viewSHA256":hashlib.sha256(strictLogView).hexdigest(),"normalizations":list(reversed(interleavingWitnesses)),
 "knownOriginalInsertedBytes":231,"knownOriginalInsertedSHA256":hashlib.sha256(knownInterleavingWarning).hexdigest(),
 "originalRawPreserved":True,"strictOriginalMethodCountersAndExitUnchanged":True,
 "boundary":"Only the exact retained SwiftPM warning plus LF within the original Test Case passed profile, the physically observed exact Tes/t Case Callout image-icon failed record, or the exact SharedDocuments CapturePair passed record split at ExactSc/ope. Each exact record retains its state and full selected-method identity. No blanket stripping, changed method grammar, raw mutation or Native acceptance waiver."}
(evidence/"xctest-log-derived-view.json").write_text(json.dumps(receipt["originalStrictParserDerivedView"],sort_keys=True,indent=2)+"\n")
logText=strictLogView.decode("utf-8")
startedNames=[".".join(row) for row in re.findall("Test Case '-\\[(?:\\w+\\.)?((?:PinkhaResearchQuestionStudyTests|PinkhaResearchQuestionStudyNavigationTests|PinkhaResearchQuestionStudyRemovalContinuationTests|PinkhaResearchQuestionStudyStateChangeTests|PinkhaResearchSourceQuestionsTests|PinkhaResearchSourceQuestionPresentationTests|PinkhaResearchTopicQuestionsBatchingTests|PinkhaResearchSourceQuestionFilteringTests|PinkhaResearchSourceQuestionStudyTests|PinkhaResearchTopicQuestionsTests|PinkhaResearchTopicQuestionFilteringTests|PinkhaResearchTopicQuestionStudyTests|PinkhaDOCXCalloutExportTests|PinkhaDOCXImageResourceReuseTests|PinkhaDOCXMixedDirectionTests|PinkhaDOCXPropertyOrderingTests|PinkhaDOCXQuotePresentationTests|PinkhaDocumentExportFileNameTests|PinkhaDocumentLinkOccurrencesTests|PinkhaHeadingDestinationIntentTests|PinkhaRevisionBookmarksTests|PinkhaDocumentReferenceComparisonSelectionTests|PinkhaResearchBlockQuestionsTests|PinkhaResearchCitationSelectionTests|PinkhaResearchQuestionSourceSelectionTests|PinkhaResearchSharedDocumentsRetryTests|PinkhaResearchSourceStudyNavigationTests|PinkhaResearchTopicDocumentFilteringTests|PinkhaResearchBlockQuestionStudyTests|PinkhaDocumentReferenceComparisonTests|PinkhaResearchCitationReviewTests|PinkhaResearchQuestionSourcesTests|PinkhaResearchSharedDocumentsTests|PinkhaResearchSourceStudyTests|PinkhaResearchTopicDocumentsTests|PinkhaDOCXTextColorTests|PinkhaAuthoringExportTests|PinkhaFootnoteNavigatorTests|PinkhaRevisionNameRemovalPresentationTests|PinkhaDocumentOutlineFocusTests|PinkhaResearchExcerptFindComparisonTests|PinkhaResearchExcerptFindTests|PinkhaResearchSourceStudyComparisonTests|PinkhaResearchTopicDocumentOverlapTests|PinkhaResearchTopicQuestionOverlapTests|PinkhaSourceComparisonDifferenceReviewTests|PinkhaSourceComparisonDifferencesTests|PinkhaSourceComparisonTextDifferencesTests|PinkhaDocumentSourceOccurrenceReviewTests|PinkhaDocumentSectionContentsTests|PinkhaResearchSourceStudyQuestionHandoffTests|PinkhaDocumentSectionSourceReviewTests|PinkhaDocumentSourceLocationsTests|PinkhaResearchCitationComparisonTests|PinkhaDocumentSectionSearchTests|PinkhaDocumentSectionLinkReviewTests|PinkhaResearchQuotePlanTests)) (test\\w+)\\]' started",logText)]
passedNames=[".".join(row) for row in re.findall("Test Case '-\\[(?:\\w+\\.)?((?:PinkhaResearchQuestionStudyTests|PinkhaResearchQuestionStudyNavigationTests|PinkhaResearchQuestionStudyRemovalContinuationTests|PinkhaResearchQuestionStudyStateChangeTests|PinkhaResearchSourceQuestionsTests|PinkhaResearchSourceQuestionPresentationTests|PinkhaResearchTopicQuestionsBatchingTests|PinkhaResearchSourceQuestionFilteringTests|PinkhaResearchSourceQuestionStudyTests|PinkhaResearchTopicQuestionsTests|PinkhaResearchTopicQuestionFilteringTests|PinkhaResearchTopicQuestionStudyTests|PinkhaDOCXCalloutExportTests|PinkhaDOCXImageResourceReuseTests|PinkhaDOCXMixedDirectionTests|PinkhaDOCXPropertyOrderingTests|PinkhaDOCXQuotePresentationTests|PinkhaDocumentExportFileNameTests|PinkhaDocumentLinkOccurrencesTests|PinkhaHeadingDestinationIntentTests|PinkhaRevisionBookmarksTests|PinkhaDocumentReferenceComparisonSelectionTests|PinkhaResearchBlockQuestionsTests|PinkhaResearchCitationSelectionTests|PinkhaResearchQuestionSourceSelectionTests|PinkhaResearchSharedDocumentsRetryTests|PinkhaResearchSourceStudyNavigationTests|PinkhaResearchTopicDocumentFilteringTests|PinkhaResearchBlockQuestionStudyTests|PinkhaDocumentReferenceComparisonTests|PinkhaResearchCitationReviewTests|PinkhaResearchQuestionSourcesTests|PinkhaResearchSharedDocumentsTests|PinkhaResearchSourceStudyTests|PinkhaResearchTopicDocumentsTests|PinkhaDOCXTextColorTests|PinkhaAuthoringExportTests|PinkhaFootnoteNavigatorTests|PinkhaRevisionNameRemovalPresentationTests|PinkhaDocumentOutlineFocusTests|PinkhaResearchExcerptFindComparisonTests|PinkhaResearchExcerptFindTests|PinkhaResearchSourceStudyComparisonTests|PinkhaResearchTopicDocumentOverlapTests|PinkhaResearchTopicQuestionOverlapTests|PinkhaSourceComparisonDifferenceReviewTests|PinkhaSourceComparisonDifferencesTests|PinkhaSourceComparisonTextDifferencesTests|PinkhaDocumentSourceOccurrenceReviewTests|PinkhaDocumentSectionContentsTests|PinkhaResearchSourceStudyQuestionHandoffTests|PinkhaDocumentSectionSourceReviewTests|PinkhaDocumentSourceLocationsTests|PinkhaResearchCitationComparisonTests|PinkhaDocumentSectionSearchTests|PinkhaDocumentSectionLinkReviewTests|PinkhaResearchQuotePlanTests)) (test\\w+)\\]' passed",logText)]
receipt["expectedMethods"]=expectedNames
receipt["startedMethods"]=startedNames
receipt["passedMethods"]=passedNames
receipt["methodWitness"]=dict(collections.Counter(passedNames))
receipt["nativeAcceptance"]=(receipt["exitCode"]==0 and collections.Counter(startedNames)==collections.Counter(expectedNames)
 and collections.Counter(passedNames)==collections.Counter(expectedNames) and 'Executed 752 tests, with 0 failures' in logText)
receipt["measurementOnly"]=False
receipt['qualificationBoundary']='Exact actual R37 417c17a4c6636ce48648e7d4785171060133a116/tree3edc965f98a9344f540259baccfc20c717666e52 containing corrected source add5e318c74a623cd225abef27ffdca4b588f549 supplies 509 original selected files/7987309 bytes: 352 Package and 157 original App grammar inputs. Native selection is all 742 current Core catalogue IDs plus the 10 original ExcerptFind methods, 752 methods in 57 complete original fixtures. All 732 previous Native IDs and 56 original fixture bodies remain exact; exactly 20 original QuotePlan methods extend the catalogue. Relative to current366, one original WorkspaceView is replaced and three original source/fixture paths are added; 25 current contracts and all26 historical contracts remain exact, with only the authorized current WorkspaceView guard updated. Exact 752 started/pass counters, original zero-failure summary, natural exit, complete original logs and physical closure remain mandatory. All 961 mapped App methods, 14 tracked paths outside this selected cohort, mounted/device/RTL/export/TestFlight acceptance remain NOT_RUN. Current Mac2 host/parent/custody, Source509 receipts and separate Native grants/admission remain UNBOUND; no historical proof is rewritten.'

if startedNames:
 candidates=[p for p in cache.rglob("*.xctest") if p.is_dir() and not p.is_symlink()]
 assert len(candidates)==1,{"actualPrivateColdTestBundles":[str(p) for p in candidates]}
 bundle=candidates[0]
 assert cache.resolve() in bundle.resolve().parents
 receipt["coldBinaryDiscovery"]={"root":str(cache),"actualBundle":str(bundle),"candidates":1,
  "source":"sole genuine XCTest bundle produced in the new scratch by the actual original package command",
  "noAssumptionOfPriorWarmProductLayoutOrMemberCount":True}
 receipt["coldBundleCopyBudget"]=cold_bundle_copy_budget(bundle)
 sealed=evidence/"PinkhaKitTests.xctest"
 assert not os.path.lexists(sealed)
 shutil.copytree(bundle,sealed,symlinks=True)
 def bundle_manifest(path):
  result={}
  for p in sorted(path.rglob("*")):
   key=str(p.relative_to(path))
   if p.is_symlink():result[key]={"symlink":os.readlink(p)}
   elif p.is_file():result[key]={"size":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"mode":p.stat().st_mode & 0o777}
  return result
 originalBundle=bundle_manifest(bundle);sealedBundle=bundle_manifest(sealed)
 assert originalBundle==sealedBundle
 (evidence/"binary-manifest.json").write_text(json.dumps(sealedBundle,indent=2,sort_keys=True))
 receipt["binary"]={"original":str(bundle),"sealed":str(sealed),"regularCount":sum("sha256" in v for v in sealedBundle.values()),"members":len(sealedBundle),"manifestSHA256":hashlib.sha256((evidence/"binary-manifest.json").read_bytes()).hexdigest(),"executables":[{"path":key,**value} for key,value in sealedBundle.items() if key.startswith("Contents/MacOS/")]}

try:
 receipt["nativeAfter"]=native_state()
 nativeClosure=record_owned_closure(nativeProcess)
 receipt["nativeOwnedClosure"]=nativeClosure
 receipt["ownProcessGroupAfter"]=nativeClosure.get("group",{"pids":["unverified"]})
 receipt["ownNativeAfter"]=receipt["ownProcessGroupAfter"]["pids"]
 receipt["nativeProcessClosureVerified"]=nativeClosure["verified"] and not receipt["ownNativeAfter"] and nativeProcess.poll() is not None
 receipt["processClosureScope"]="Actual launched SwiftPM Popen waited and its first verified original PID/group closure is retained; subsequent numeric observations cannot regain signal authority. No claim about foreign native jobs."
except Exception as error:
 receipt["nativeProcessClosureVerified"]=False
 receipt["postflightError"]=repr(error)
 receipt["ownNativeAfter"]=None

receipt["coldFinalBudget"]=cold_budget("post-bundle-and-native-closure",force=True)
(evidence/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True))
print(json.dumps({k:receipt.get(k) for k in ["source","started","ended","exitCode","timeout","nativeAcceptance","passedMethods","sourceCount","dependencyCount","inputsUnchanged","dependencyUnchanged","configurationUnchanged","gitStatusAfter","logSHA256","runnerSHA256","binary","freeBefore","freeAfter","reservationBudget","uidHeadroom","memoryFreeFraction","ownNativeAfter","nativeProcessClosureVerified","oldSourcePointersUnchanged","inheritedProcessLimits","measurementOnly","appGrammar","qualificationBoundary"]}))
print((evidence/"swift-test.log").read_text()[-8000:])
okay=before==after and depBefore==depAfter and receipt["configurationUnchanged"] and receipt["nativeProcessClosureVerified"] and receipt["nativeAcceptance"]
raise SystemExit(receipt["exitCode"] or next((x["exitCode"] for x in receipt["appGrammar"] if x["exitCode"]),0) or (0 if okay else 1))
