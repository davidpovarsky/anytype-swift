import pathlib,json,hashlib,stat,sys,datetime
out=pathlib.Path(sys.argv[1])
blocks=json.loads((out/'pointer-guard-probe-blocks-r2.json').read_text())
runner=(out/'run-source-study10-mac1-r2-pointer-types.py').read_text()
parent=(out.parent/'native-r1/run-source-study10-mac1-r1.py').read_text()
assert hashlib.sha256(parent.encode()).hexdigest()=='2b0a9ac56f3696f1287f1205536e27816d5c09a3c81e1802d6aa9885ffcb557e'
for block in blocks.values():
 assert block['after'] in runner and block['before'] in parent or (block['result']=='oldPointersBefore' and block['before'].split('=',1)[1] in parent and block['after'] in runner)
fixture=out/'pointer-refusal-fixtures';fixture.mkdir(exist_ok=False)
rows=[]
for site,block in blocks.items():
 for kind in ['regular','absent','dangling_symlink','identical_bytes_symlink','directory']:
  case=fixture/site/kind;case.mkdir(parents=True,exist_ok=False);subject=case/'pointer';payload=b'original-shaped pointer witness\n'
  if kind=='regular':subject.write_bytes(payload)
  elif kind=='dangling_symlink':subject.symlink_to('missing-target')
  elif kind=='identical_bytes_symlink':
   (case/'target').write_bytes(payload);subject.symlink_to('target')
  elif kind=='directory':subject.mkdir()
  paths=[subject]
  for index in range(3):
   q=case/('other-'+str(index));q.write_bytes(payload+str(index).encode());paths.append(q)
  expected={}
  for q in paths:
   if q==subject and kind in ['absent','dangling_symlink','directory']:expected[str(q)]=None
   else:
    raw=q.read_bytes();expected[str(q)]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
  def namespace():
   return {'pathlib':pathlib,'hashlib':hashlib,'stat':stat,'oldPointerPaths':paths,'acceptedHeadingPointerPaths':paths,'acceptedHeadingPointersBefore':dict(expected),'preparation':{'originalMetadata':dict(expected)},'receipt':{'oldSourcePointersAfter':{},'priorHeadingPointersAfter':{}}}
  outcomes={}
  for label in ['before','after']:
   ns=namespace()
   try:
    exec(compile(block[label],'<actual-'+site+'-'+label+'>','exec'),ns,ns)
    value=ns[block['result']] if block['kind']=='before' else ns['receipt'][block['result']]
    outcomes[label]={'accepted':True,'value':value,'equalsExpectedBytes':value==expected}
   except (AssertionError,IsADirectoryError) as error:
    outcomes[label]={'accepted':False,'errorType':type(error).__name__,'error':str(error)}
  if kind in ['regular','absent']:
   assert outcomes['after']['accepted'] and outcomes['after']['equalsExpectedBytes'],(site,kind,outcomes)
  else:
   assert outcomes['after']['accepted'] is False and outcomes['after']['errorType']=='AssertionError',(site,kind,outcomes)
  if kind in ['dangling_symlink','identical_bytes_symlink']:
   assert outcomes['before']['accepted'] and outcomes['before']['equalsExpectedBytes'],(site,kind,outcomes)
  try:mode=subject.lstat().st_mode
  except FileNotFoundError:mode=None
  rows.append({'site':site,'case':kind,'path':str(subject),'lstatMode':mode,'isSymlink':subject.is_symlink(),'pathExists':subject.exists(),'trueAbsent':mode is None,'old':outcomes['before'],'corrected':outcomes['after'],'guardBytesSHA256':hashlib.sha256(block['after'].encode()).hexdigest()})
r={'schema':'pinkha-source-study-pointer-guard-focused-probe/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'result':'PASS_GCP_CONTROLLER_GUARDS_ONLY','runnerSHA256':hashlib.sha256(runner.encode()).hexdigest(),'parentSHA256':hashlib.sha256(parent.encode()).hexdigest(),'fourActualGuardSites':list(blocks),'cases':rows,'observations':len(rows),'oldFalseAcceptancesDemonstrated':sum(x['case'] in ['dangling_symlink','identical_bytes_symlink'] for x in rows),'regularAndTrueAbsenceControls':sum(x['case'] in ['regular','absent'] for x in rows),'nativeInvocations':0,'macAction':False,'originalSourceCacheOrPointersTouched':False,'syntheticFixtureRoot':str(fixture)}
p=out/'pointer-guard-focused-probe-r2.json';assert not p.exists();p.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
print(json.dumps({'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'observations':len(rows),'oldFalseAcceptancesDemonstrated':r['oldFalseAcceptancesDemonstrated'],'result':r['result']}))
