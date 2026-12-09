import pathlib,json,hashlib,ast,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'pdf-docx-original-property-order-native-preparation-r1'
P=B/'pdf-shared-documents-core18-native-preparation-r1/source-stage-bound-r1/independent-r1'
h=B/'pdf-original-callout-native10-preparation-r1/author-original-source-stage-r1.py'
t=ast.parse(h.read_text())
exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))],type_ignores=[]),'original-author-helpers','exec'))
reader=P/'source-independent-read-r1.py';launcher=P/'launch-source-independent-read-r1.py'
assert desc(reader)['sha256']=='488995dbc466947000d1343d4a56336fda9f59c4dbc38af30aa533fa00a2b6b0'
assert desc(launcher)['sha256']=='c00dd3bce7efc7a84414fb4f0bb665c50163280cac01c9ce3a4c86cf66e43af5'
protected=[desc(reader),desc(launcher),desc(h)]
profiles=[];chains=[]
for phase,source in [('baseline','49030cddaa025a06b8bdab859d8b47a6a1a24708'),('candidate','b27db2a5a0d45ee0822afc4ec23538b638730b0b')]:
 D=E/phase/'source-stage-independent-template-r1';assert not D.exists()
 label='docx-property-order20-'+phase
 mp=E/'git-inputs-r1'/(phase+'-original-full-package-git-map-r1.json');mapping=json.loads(mp.read_bytes())
 a=Derivative(reader);a.replace('shared-documents-core18',label)
 a.replace('9585573de71ff804c0f8ac39e442761c23e2340a',source,1)
 a.replace('0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8','UNBOUND_ACTUAL_STAGE_RECEIPT_SHA256')
 a.replace('154fd9a84de677309322033456bba864800d8845265dd754c132067fbf99655a','UNBOUND_ACTUAL_STAGE_FREEZE_SHA256',1)
 a.replace('==72138','=="UNBOUND_ACTUAL_STAGE_CONTROLLER_PID"',1)
 a.replace('len(r["steps"])==23','len(r["steps"])=="UNBOUND_ACTUAL_STAGE_CHILDREN_COUNT"',1)
 a.replace('==302','==304',2)
 a.replace('"sourceInputs":302','"sourceInputs":304',1)
 a.replace('3670768',str(mapping['totalLiteralBytes']),2)
 a.replace('"1221293779665760"','"1221303547326484"',1)
 a.replace('historicalAll23ChildrenClosed','UNBOUND_HISTORICAL_CHILDREN_FIELD',1)
 a.replace('len(receiptRaw)==2421654','len(receiptRaw)=="UNBOUND_ACTUAL_STAGE_RECEIPT_BYTES"',1)
 assert functions(a.original)==functions(a.text) and len(functions(a.text))==2
 rc=a.write(D/'source-independent-read-r1.py')
 b=Derivative(launcher);b.replace(str(P),str(D),1)
 b.replace(desc(reader)['sha256'],rc['candidate']['sha256'],1)
 b.replace('shared-documents-core18',label)
 b.replace('9585573de71ff804c0f8ac39e442761c23e2340a',source,1)
 b.replace('proof["sourceInputs"]==302','proof["sourceInputs"]==304',1)
 b.replace('3670768',str(mapping['totalLiteralBytes']),1)
 b.replace('historicalAll23ChildrenClosed','UNBOUND_HISTORICAL_CHILDREN_FIELD')
 b.replace('len(proof["currentNumericObservations"])==24','len(proof["currentNumericObservations"])=="UNBOUND_ACTUAL_STAGE_OBSERVATIONS_COUNT"',1)
 b.replace('==2421654','=="UNBOUND_ACTUAL_STAGE_RECEIPT_BYTES"',2)
 b.replace('0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8','UNBOUND_ACTUAL_STAGE_RECEIPT_SHA256')
 assert functions(b.original)==functions(b.text) and len(functions(b.text))==4
 lc=b.write(D/'launch-source-independent-read-r1.py')
 # Exact full encoding/decoding blocks are conserved; no codec test rerun or weaker cap.
 enc=lambda s:s[s.index('# BEGIN original lossless receipt wire encoding'):s.index('# END original lossless receipt wire encoding')+len('# END original lossless receipt wire encoding')]
 dec=lambda s:s[s.index(' # BEGIN bounded original lossless receipt wire decoding'):s.index(' # END bounded original lossless receipt wire decoding')+len(' # END bounded original lossless receipt wire decoding')]
 assert enc(a.text)==enc(a.original) and dec(b.text)==dec(b.original)
 profile={'phase':phase,'source':source,'reader':rc['candidate'],'launcher':lc['candidate'],'actualAuthority':'UNBOUND','actualSourceStageReceipt':'UNBOUND','actualSourceFreeze':'UNBOUND','actualControllerPID':'UNBOUND','actualChildrenCount':'UNBOUND','actualObservationCount':'UNBOUND','closureField':'UNBOUND','sourceInputs':304,'sourceBytes':mapping['totalLiteralBytes'],'contracts':6,'oldPointers':4,'locks':2,'originalReaderHelpers':2,'originalTransportHelpers':4,'allHelpersByteExact':True,'fullLosslessCodecBlocksByteExact':True,'wireCapBytes':3*1024**2,'limitsSeconds':[150,180,210],'proposedSentinelSeconds':240,'readerSelfAbsence':'NOT_CLAIMED','actualRawAndForeignLeaseData':'PRIVATE','execution':'UNBOUND_NOT_RUN'}
 pp=dump(D/'source-independent-read-profile-r1.json',profile);profiles.append({**profile,'profileFile':pp});chains.extend([rc,lc])
for row in protected:assert desc(pathlib.Path(row['path']))==row
pd=dump(E/'whole-original-docx20-poststage-reader-inverse-r1.json',{'schema':'pinkha-original-docx20-poststage-reader-source-inverses/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'chains':chains,'profiles':profiles,'protectedOriginals':protected,'allProtectedUnchanged':True,'originalCodecControlsReusedWithoutExecution':desc(P/'actual-original-lossless-wire-codec-controls-r1.json'),'originalCodecSourcePeer':desc(B/'engine-shared-core18-lossless-reader-source-peer-r1/independent-original-lossless-reader-source-review-r1.json'),'noMacStageNative':True})
print(json.dumps({'proof':pd,'profiles':profiles,'Native':False}))
