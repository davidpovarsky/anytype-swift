import pathlib,json,hashlib,sys,zlib,base64,subprocess,datetime,math,re
v=json.loads(zlib.decompress(base64.b64decode(sys.argv[1])))
b=pathlib.Path('/Users/m1/builds/pinkha-next-pdf-footnote-reservation-255b921a');c=b/'coordination';repo=b/'candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def h(data):return hashlib.sha256(data).hexdigest()
def write(p,x):
 data=json.dumps(x,indent=2,sort_keys=True)+'\n'
 if p.exists():assert p.read_text()==data,str(p)
 else:p.write_text(data)
def g(*args):
 r=subprocess.run(['git','-C',str(repo),*args],capture_output=True,timeout=30);assert r.returncode==0,(args,r.stderr);return r.stdout
source='2970b83ad9b8359d13eeb7a0c44b9fecfca8af95';assert g('rev-parse','HEAD').decode().strip()==source
wr='Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift';fi='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFFootnoteReservationTests.swift'
writer=(repo/wr).read_text();fixture=(repo/fi).read_text()
assert writer.count(v['helper'])==1 and writer.count(v['refinement'])==1
inverse=writer.replace(v['helper'],'',1).replace(v['refinement'],'',1)
assert h(inverse.encode())=='e09ab92055dbe0da787761fc972c6ea71a6cb30582eb52861ebb07b5513e1581'
assert fixture.count(v['method'])==1
fixtureInverse=fixture.replace(v['method'],'',1)
assert h(fixtureInverse.encode())=='4d3b330447bf99ef9469a59079b9c08d1d191ad90ea0d3a678d9a333d9fb0569'
oldFiles=[
'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFLegacyStructure.swift',
'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFBoundedParagraphTests.swift',
'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongBodyParagraphTests.swift',
'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongStyledParagraphTests.swift',
'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongStyledFootnoteTests.swift']
unchanged={}
for p in oldFiles:
 a=g('show','b584894397e60a66a74584e4515e0137c0472bc5:'+p);z=(repo/p).read_bytes();assert a==z
 unchanged[p]={'bytes':len(z),'sha256':h(z),'gitBlob':g('rev-parse',source+':'+p).decode().strip(),'qualifiedBase':'b584894397e60a66a74584e4515e0137c0472bc5','unchangedWholeFile':True}
proof={'schema':'pinkha-note-reservation-original-source-inverse/1','source':source,'writer':{'path':wr,'sha256':sha(repo/wr),'removedHelperSHA256':h(v['helper'].encode()),'removedRefinementSHA256':h(v['refinement'].encode()),'exactOriginalRestoredSHA256':h(inverse.encode())},'fixture':{'path':fi,'sha256':sha(repo/fi),'removedAddedMethodSHA256':h(v['method'].encode()),'exactOriginalTwoMethodsAndHelpersRestoredSHA256':h(fixtureInverse.encode())},'unchangedWholeFiles':unchanged,'noNewAssertionsRelaxed':True}
write(c/'candidate-r3-original-source-inverse.json',proof)
quant={'schema':'pinkha-note-reservation-actual-quantitative-comparison/1','baseline':{},'candidate':{},'originalTolerance':0.05,'nativeRerun':False}
for phase,key in [('baseline-r1','baseline'),('candidate-r3','candidate')]:
 a=b/phase/'artifacts';modes=[]
 for p in sorted(a.glob('*-reservation-witness.json')):
  w=json.loads(p.read_text());actual={bytes.fromhex(x['tokenUTF8']).decode():x for x in w['actual']['locations']};short={bytes.fromhex(x['tokenUTF8']).decode():x for x in w['prefixControl']['locations']}
  comparisons=w['prefixComparisons'];assert len(comparisons)==24 and w['sourceGeometryTolerance']==.05
  mode={'mode':w['mode'],'file':p.name,'sha256':sha(p),'prefixCount':len(comparisons),'prefixOnPage0':sum(x['actualPage']==0 for x in comparisons),'prefixControlAllOnPage0':all(x['controlPage']==0 for x in comparisons),'lateReferencePage':actual['LateAnchor']['page'],'lateNotePage':actual['LateRoot']['page'],'pages':w['actual']['pages']}
  if 'EarlyRoot' in actual:
   mode['earlyNote']={'originalControl':'prefixControl as used by the exact original fixture','actualPage':actual['EarlyRoot']['page'],'controlPage':short['EarlyRoot']['page'],'actualBounds':actual['EarlyRoot']['bounds'],'controlBounds':short['EarlyRoot']['bounds'],'actualLine':actual['EarlyRoot']['lineBounds'],'controlLine':short['EarlyRoot']['lineBounds']}
  if key=='candidate':
   assert mode['prefixOnPage0']==24 and mode['lateReferencePage']==mode['lateNotePage']==1
   for x in comparisons:
    for aa,bb in [('actualBounds','controlBounds'),('actualLine','controlLine')]:assert max(abs(a-b) for a,b in zip(x[aa],x[bb]))<=.05
   if 'earlyNote' in mode:
    x=mode['earlyNote'];assert x['actualPage']==x['controlPage'];assert max(abs(a-b) for a,b in zip(x['actualBounds'],x['controlBounds']))<=.05
  modes.append(mode)
 assert len(modes)==8
 quant[key]['modes']=modes
kg=[]
for p in sorted((b/'candidate-r3/artifacts').glob('*-keep-group-witness.json')):
 w=json.loads(p.read_text());assert w['sourceGeometryTolerance']==.05
 for x in w['comparisons']:
  assert x['controlPage']==0 and x['actualPage']==(1 if x['token'] in ['KeepHeading','LateAnchor','BodyTail','LateRoot'] else 0)
  assert max(abs(a-b) for a,b in zip(x['actualLine'],x['controlLine']))<=.05
 kg.append({'file':p.name,'sha256':sha(p),'mode':w['mode'],'comparedMarkers':len(w['comparisons']),'wholeGroupPreserved':True})
assert len(kg)==4;quant['candidate']['keepGroupModes']=kg
spec=json.loads((b/'candidate-r3-final-spec.json').read_text());refs=spec['additionalInputFiles']
root=repo/'docs/validation/20261206-next-pdf-long-styled-footnote'
manifestName=next(n for n,x in refs.items() if x['sha256']=='ed0d532e4290c8d2afc801a52054d56ced68b1b6700efb2c130e3b452317a504')
oracle=json.loads((repo/manifestName).read_text());pairs=[];glyphLines=0;maxOriginDelta=0.0
for binding in oracle['cases']:
 originalPath=root/binding['file'];assert sha(originalPath)==binding['sha256']
 original=json.loads(originalPath.read_text());name=original['name']
 candidatePath=b/'candidate-r3/artifacts'/('footnote-candidate-original-comparison-'+name+'.json')
 measured=json.loads(candidatePath.read_text())
 assert len(measured['geometries'])==len(original['geometries'])
 for gi,(a,o) in enumerate(zip(measured['geometries'],original['geometries'])):
  assert a['width']==o['width'] and a['height']==o['height'] and a['actualPlanningHeight']==o['originalPlanningHeight']
  assert len(a['pages'])==len(o['pages'])
  for pi,(ap,op) in enumerate(zip(a['pages'],o['pages'])):
   assert ap['range']==op['range'] and ap['changedRGBABytes']==0 and ap['pixelTolerance']==0
   assert len(ap['lines'])==len(op['lines'])
   for al,ol in zip(ap['lines'],op['lines']):
    al=dict(al);ol=dict(ol);ao=al.pop('origin');oo=ol.pop('origin')
    assert json.dumps(al,sort_keys=True,separators=(',',':'),ensure_ascii=False)==json.dumps(ol,sort_keys=True,separators=(',',':'),ensure_ascii=False)
    assert len(ao)==len(oo)==2 and all(math.isfinite(x) for x in ao+oo)
    delta=max(abs(x-y) for x,y in zip(ao,oo));assert delta<=1e-6;maxOriginDelta=max(maxOriginDelta,delta);glyphLines+=1
   bitmap=op['nativeBitmap'];originalBitmap=root/bitmap['file'];candidateBitmap=b/'candidate-r3/artifacts'/ap['actualBitmapFile']
   assert sha(originalBitmap)==bitmap['compressedSHA256'] and sha(candidateBitmap)==ap['actualCompressedSHA256']
   decoder=zlib.decompressobj(-15);originalRaw=decoder.decompress(originalBitmap.read_bytes(),bitmap['rawBytes']+1)
   assert decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
   decoder=zlib.decompressobj(-15);candidateRaw=decoder.decompress(candidateBitmap.read_bytes(),bitmap['rawBytes']+1)
   assert decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
   assert originalRaw==candidateRaw and len(originalRaw)==bitmap['rawBytes']
   assert h(originalRaw)==bitmap['rawSHA256']==ap['originalRawSHA256']==ap['actualRawSHA256']
   pairs.append({'name':name,'geometry':gi,'page':pi,'originalReference':str(originalBitmap.relative_to(repo)),'originalCompressedSHA256':sha(originalBitmap),'candidateArtifact':candidateBitmap.name,'candidateCompressedSHA256':sha(candidateBitmap),'rawBytes':len(originalRaw),'rawSHA256':h(originalRaw),'changedRGBABytes':0,'pixelTolerance':0,'range':ap['range'],'originalCase':binding['file'],'originalCaseSHA256':binding['sha256'],'candidateComparison':candidatePath.name,'candidateComparisonSHA256':sha(candidatePath)})
assert len(pairs)==23
quant['candidate']['originalBitmapPairs']=pairs;quant['candidate']['exactOriginalNativeLineRecords']=glyphLines
quant['candidate']['maxOriginalAbsoluteOriginDelta']=maxOriginDelta;quant['candidate']['originalOriginTolerance']=1e-6
write(c/'candidate-r3-actual-quantitative-comparison.json',quant)
print(json.dumps({'sourceInverse':str(c/'candidate-r3-original-source-inverse.json'),'sourceInverseSHA256':sha(c/'candidate-r3-original-source-inverse.json'),'quantitative':str(c/'candidate-r3-actual-quantitative-comparison.json'),'quantitativeSHA256':sha(c/'candidate-r3-actual-quantitative-comparison.json'),'modes':8,'keepGroupModes':4,'bitmapPairs':len(pairs),'glyphLines':glyphLines,'maxOriginDelta':maxOriginDelta,'earlyNote':[{'phase':k,'mode':m['mode'],'actualY':m['earlyNote']['actualBounds'][1],'controlY':m['earlyNote']['controlBounds'][1]} for k in ['baseline','candidate'] for m in quant[k]['modes'] if 'earlyNote' in m]}))
