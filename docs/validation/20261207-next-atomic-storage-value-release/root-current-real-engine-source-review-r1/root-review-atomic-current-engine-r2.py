#!/usr/bin/env python3
"""Independent Root complete byte/AST review; never imports or runs runtime programs."""
import ast,datetime,hashlib,json,pathlib,stat,traceback
P=pathlib.Path
A=P('/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim')
N=A/'native-acceptance-source-r3-current-engine-identity'
O=A/'native-outer-r3-current-engine-identity'
R=A/'root-current-real-engine-source-review-r1'
OLD=A/'native-acceptance-source-r2-module-lock'
OLDO=A/'native-outer-r2-module-lock'
OLDID='agent-3f0aa566e5f5467cb3a39b8f30884658'
NEWID='agent-e5f3e53795564c35a8d9e0db3f7368b4'
OWNER='agent-8af61d3d52e94198b2d2a0e250635bbb'
ROOT='agent-47d24eb4e77347f6a89ad79ed46edd17'
CONV='conv-255b921ab603498188a57fe1ea49dfdb'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(p):
    p=P(p);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),str(p)
    return p.read_bytes()
def ident(p):
    p=P(p);b=read(p);return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
def exact(row):
    b=read(row['path']);assert len(b)==row['bytes'] and sha(b)==row['sha256'],row
    if 'gitBlob' in row:assert blob(b)==row['gitBlob'],row
    return b
def functions(b):
    t=b.decode();ls=t.splitlines(keepends=True)
    return {f.name:''.join(ls[f.lineno-1:f.end_lineno]).encode() for f in ast.parse(t).body if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef))}
def offsets(b,token):
    out=[];i=0
    while True:
        i=b.find(token,i)
        if i<0:return out
        out.append(i);i+=len(token)
def snapshot(paths):
    out={}
    for p in sorted(set(map(str,paths))):
        s=P(p).lstat();out[p]={**ident(p),'inode':s.st_ino,'device':s.st_dev,'mode':s.st_mode,'uid':s.st_uid,'gid':s.st_gid,'mtimeNs':s.st_mtime_ns,'ctimeNs':s.st_ctime_ns}
    return out
def jsondiff(a,b,path=''):
    if type(a)!=type(b):return [{'path':path,'before':a,'after':b}]
    if isinstance(a,dict):
        assert set(a)==set(b),('Unexpected JSON keys',path)
        out=[]
        for k in sorted(a):out+=jsondiff(a[k],b[k],path+'/'+k)
        return out
    if isinstance(a,list):
        assert len(a)==len(b),('Unexpected JSON list shape',path)
        out=[]
        for i,(x,y) in enumerate(zip(a,b)):out+=jsondiff(x,y,path+'/'+str(i))
        return out
    return [] if a==b else [{'path':path,'before':a,'after':b}]
def put(p,d):
    b=(json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    with P(p).open('xb') as f:f.write(b)
    return ident(p)
def main():
    fr=ident(N/'whole-source-inverse-and-control-freeze-r1.json')
    assert fr['sha256']=='6077ff41aaebed9ac9258a4b519a01ca3e4042ac91d8bf77cc69a2d718fa5da2'
    f=json.loads(read(fr['path']))
    pr=ident(N/'complete-public-source-readback-r1.json');assert pr['sha256']=='189304f791743ca70b89a26b2343139364d5a2171918ba53959e894cb9a94712'
    pub=json.loads(read(pr['path']))
    gi=ident(R/'complete-fixed-git-inputs-r1.json');assert gi['sha256']=='3ddf1d5a768a716a9ceb1d8890cdba972df5bd1e8b341f7e410dbc8d810b6fe5'
    g=json.loads(read(gi['path']));assert len(g)==6
    previous=ident(A/'root-module-lock-successor-source-review-r1/root-complete-source-review-r1.json')
    assert previous['sha256']=='a838bcf721717837840b451277dd61bbe5513dd4c5124afe16d6eb2171306525'
    protected=[r['path'] for r in f['allFrozenControls']+f['oldOriginalInventory']]
    protected += [fr['path'],pr['path'],gi['path'],previous['path']]
    protected += [f['originalAuthorHelperProof'][k]['path'] for k in ['original','successor']]
    protected += [f['sampler'][k]['path'] for k in ['original','successor']]
    protected += [r['sourcePath'] for r in pub['fullPublicReadback']['rows']]
    before=snapshot(protected)
    assert len(f['allFrozenControls'])==42 and len(f['oldOriginalInventory'])==144
    for row in f['allFrozenControls']+f['oldOriginalInventory']:exact(row)
    assert sum(r['bytes'] for r in f['allFrozenControls'])==1368275
    inverses=[];identityCount=0
    for row in f['wholeSourceInverses']:
        original=exact(row['original']);new=exact(row['successor']);current=original
        for step in row['steps']:
            old=step['old'].encode();replacement=step['new'].encode()
            assert len(current)==step['beforeBytes'] and sha(current)==step['beforeSHA256']
            assert offsets(current,old)==step['oldByteOffsets'] and current.count(old)==step['occurrences']
            following=current.replace(old,replacement)
            assert len(following)==step['afterBytes'] and sha(following)==step['afterSHA256']
            assert offsets(following,replacement)==step['newByteOffsets']
            if step['old']==OLDID:
                assert step['new']==NEWID;identityCount+=step['occurrences']
            current=following
        assert current==new
        for step in reversed(row['steps']):
            old=step['old'].encode();replacement=step['new'].encode()
            assert len(current)==step['afterBytes'] and sha(current)==step['afterSHA256']
            for at in reversed(step['newByteOffsets']):
                assert current[at:at+len(replacement)]==replacement
                current=current[:at]+old+current[at+len(replacement):]
            assert len(current)==step['beforeBytes'] and sha(current)==step['beforeSHA256']
        assert current==original
        inverses.append({'original':row['original'],'successor':row['successor'],'steps':len(row['steps']),'completeForwardAndIndexedInverse':True})
    assert len(inverses)==42 and identityCount==10
    functionResults=[]
    for row in f['functionProofs']:
        profile=row['profile'];name=row['file'];native=name=='run_original_anytypecore_baseline.py'
        op=(OLD if native else OLDO)/profile/name
        np=(N if native else O)/profile/name
        original=functions(read(op));new=functions(read(np))
        assert set(original)==set(new) and len(new)==row['total']
        changed=[k for k in original if original[k]!=new[k]]
        assert changed==(['validate_controls'] if native else []),(profile,name,changed)
        for q in row['allFunctions']:
            k=q['name'];assert sha(original[k])==q['originalSHA256'] and sha(new[k])==q['successorSHA256']
            assert (original[k]==new[k])==q['rawUnchanged']
        assert sum(original[k]==new[k] for k in original)==row['rawUnchanged']
        if native:
            pairs=row['validateControlsExactlyFourConstants'];assert len(pairs)==4
            oldconst=[n.value for n in ast.walk(ast.parse(original['validate_controls'])) if isinstance(n,ast.Constant)]
            newconst=[n.value for n in ast.walk(ast.parse(new['validate_controls'])) if isinstance(n,ast.Constant)]
            assert len(oldconst)==len(newconst)
            delta=[{'old':x,'new':y} for x,y in zip(oldconst,newconst) if type(x)!=type(y) or x!=y]
            assert delta==pairs
            assert sum(q=={'old':OLDID,'new':NEWID} for q in pairs)==2
            restored=new['validate_controls']
            for pair in {json.dumps(x,sort_keys=True) for x in pairs}:
                pair=json.loads(pair);restored=restored.replace(pair['new'].encode(),pair['old'].encode())
            assert restored==original['validate_controls']
            assert sha(new['allocated_owned_bytes'])=='c6761ff7a9474acf2219df40361779907eecb303ead595ed9663e58710e27d30'
            assert sha(new['capacity'])=='415a62a53eae2b27c92234a571b3d263aaa366071aadbeb538b413bf8aa14e88'
        functionResults.append({'profile':profile,'file':name,'total':len(new),'changed':changed,'allWholeFunctionHashesRecomputed':True})
    assert len(functionResults)==12
    author=f['originalAuthorHelperProof'];oa=functions(exact(author['original']));na=functions(exact(author['successor']))
    names=[r['name'] for r in author['allHelpers']];assert len(names)==len(set(names))==13
    assert all(k in oa and k in na and oa[k]==na[k] for k in names)
    assert set(oa)-set(names)=={'own_pairs'} and set(na)-set(names)=={'own_pairs','source_path_pairs','numerical_constants'}
    for row in author['allHelpers']:assert sha(na[row['name']])==row['sha256'] and len(na[row['name']])==row['bytes']
    assert exact(f['sampler']['original'])==exact(f['sampler']['successor'])
    semantics=[]
    for row in f['jsonSemanticChanges']:
        native=row['file']=='native-spec.json'
        op=(OLD if native else OLDO)/row['profile']/row['file']
        np=(N if native else O)/row['profile']/row['file']
        actual=jsondiff(json.loads(read(op)),json.loads(read(np)))
        assert actual==sorted(row['allSemanticChanges'],key=lambda q:q['path']),(row,actual)
        semantics.append({'profile':row['profile'],'file':row['file'],'exactAllSemanticChanges':actual})
    pubrows=pub['fullPublicReadback']['rows'];assert len(pubrows)==75 and not pub['fullPublicReadback']['failures']
    for row in pubrows:
        b=read(row['sourcePath'])
        assert len(b)==row['expectedBytes']==row['actualBytes']
        assert sha(b)==row['expectedSHA256']==row['actualSHA256']
        assert blob(b)==row['expectedGitBlob']==row['actualGitBlob'] and row['wholeBodyRetrieved'] and row['exact']
    assert sum(q['expectedBytes'] for q in pubrows)==2009065
    direct=[]
    for row in g:
        b=row['body']['content'].encode();req=row['request'];local=read(req['local'])
        assert b==local and sha(b)==req['sha256'] and blob(b)==row['body']['sha']
        if req.get('gitBlob'):assert blob(b)==req['gitBlob']
        direct.append({**req,'bytes':len(b),'gitBlob':blob(b),'fullFixedPublicBodyEqualsLocal':True})
    profileResults={}
    for profile in ['baseline','candidate']:
        d=f['profiles'][profile];s=json.loads(exact(d['nativeSpec']));c=exact(d['controller'])
        alloc=json.loads(exact(d['allocationTemplate']));launch=json.loads(exact(d['launchTemplate']))
        assert (O/profile/'native-spec.json').read_bytes()==(N/profile/'native-spec.json').read_bytes()
        assert s['controllerSHA256']==sha(c) and s['source']==d['source']
        assert s['executionBinding'] is None and all(x is None for x in s['sourceReview'].values())
        assert s['methods']==10 and len(s['expectedCases'])==10 and s['jobs']==1 and s['simulator'] is False
        assert s['resultPolicy']['candidateAuthorized'] is False
        assert alloc['authorized'] is False and alloc['rootAuthorizationReference'] is None and alloc['rootSourceReviewSHA256'] is None
        assert launch['nativeAllocation'] is False and launch['allocationSHA256'] is None and launch['executionBinding'] is None
        assert launch['rootAuthorizationReference'] is None and launch['rootSourceReviewSHA256'] is None
        assert alloc['candidateAuthorized']==launch['candidateAuthorized']==(profile=='candidate')
        assert alloc['agent_id']==launch['agent_id']==OWNER and alloc['run']==launch['run']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
        assert alloc['conversation_id']==launch['conversation_id']==CONV
        assert OLDID not in c.decode() and OLDID not in json.dumps(s) and OLDID not in json.dumps(launch)
        assert s['peers']==launch['peers'] and {x['agent_id'] for x in s['peers']}=={ROOT,NEWID,'agent-30674a23edc04dc3b3771c6d255c64dd'}
        engine=[x for x in s['peers'] if x['agent_id']==NEWID][0];assert (engine['diskBytes'],engine['memoryBytes'])==(64*1024**2,256*1024**2)
        assert (s['nativeDiskBytes'],s['nativeMemoryBytes'])==(2560*1024**2,2048*1024**2)
        assert s['qualifiedRootHEAD']=='83eac610282470663ef9ae493070ee4576f07d49'
        assert not P(launch['allocationGCPPath']).exists() and not P(launch['gcpExecutionDirectory']).exists()
        assert not (O/profile/'launch-spec.json').exists()
        boundInputs=[]
        for inp in s['inputs']:
            p=N/profile/'inputs'/inp['path']
            if inp['bytes'] is None:
                assert profile=='candidate' and inp['path']=='accepted-baseline-disposition.json' and inp['sha256'] is None and not p.exists()
            else:
                b=read(p);assert len(b)==inp['bytes'] and sha(b)==inp['sha256'];boundInputs.append(ident(p))
        pkg=json.loads(read(N/profile/'inputs/original-package-inputs.json'))
        originalBodies={x['path']:x['content'].encode() for x in pkg['originalBodies']}
        assert len(originalBodies)==68
        fixture=pkg['newIdenticalFixture'];fixtureBody=fixture['content'].encode()
        assert sha(fixtureBody)=='a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946' and len(fixtureBody)==27334
        bodies=dict(originalBodies);bodies[fixture['path']]=fixtureBody
        if profile=='candidate':
            replacement=pkg['candidateOnlyReplacement'];bodies[replacement['path']]=replacement['content'].encode()
            assert s['baselinePrerequisite'] is None and launch['baselinePrerequisite'] is None
            assert alloc['baselineDispositionSHA256'] is None and alloc['baselineActualMethods'] is None
        rows=pkg[profile+'Files'];assert set(rows)==set(bodies) and len(bodies)==69
        for path,b in bodies.items():
            row=rows[path];assert len(b)==row['bytes'] and sha(b)==row['sha256'] and blob(b)==row['gitBlob']
        assert sum(map(len,bodies.values()))==pkg[profile+'PackageBytes']==s['originalPackage']['phaseBytes']
        dep=read(N/profile/'inputs/original-dependency-git-map.json');assert sha(dep)=='f63e585e4308c82276910f8a1a9ea6d1fca0e715e3a64a40341519d78b5bd82c'
        dep=json.loads(dep);assert (dep['trackedEntries'],dep['regularFiles'],dep['literalSymlinks'])==(1028,1026,2)
        assert len(dep['consumedPins'])==3
        app=json.loads(read(N/profile/'inputs/original-App-Package.resolved'));assert len(app['pins'])==80
        assert all(pin in app['pins'] for pin in dep['consumedPins'].values())
        profileResults[profile]={'source':s['source'],'controller':d['controller'],'nativeSpec':d['nativeSpec'],'outer':d['outer'],'allocationTemplate':d['allocationTemplate'],'launchTemplate':d['launchTemplate'],'boundInputs':boundInputs,'methods':s['expectedCases'],'wholePackageFiles':69,'wholePackageBytes':sum(map(len,bodies.values())),'fixtureSHA256':sha(fixtureBody),'allOriginalPinsAndDependenciesUnchanged':True,'candidateMarkerOnly':profile=='candidate','actualAuthorization':False,'actualExecutionBinding':None,'candidateQualifiedBaseline':None,'futureCurrentHeading2624_2304AndAnyEngineNativeMustBeBound':True}
    after=snapshot(protected);assert before==after
    result={'schema':'pinkha-root-current-real-engine-complete-source-review/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':ROOT,'conversation':CONV,'status':'SOURCE_CLEAR_NOT_NATIVE','sourceFreeze':fr,'priorAcceptedWholeRootReview':previous,'sourceCommit':'b07cdcb9688cfb485538a15ddf14c35f927b1b07','readbackCommit':'bca6b6ab7a4a4d1880760bdbe106ecf7bca92120','originalProductAndNativeOwner':OWNER,'sourceEditor':NEWID,'fixedPublicIntake':gi,'sixIndependentFullPublicBodies':direct,'producer75FullPublicRowsRecomputedAgainstLocalBodies':{'files':75,'bytes':2009065,'proof':pr},'wholeSourceInverses':inverses,'exactEngineIdentityReplacements':identityCount,'wholeFunctionReview':functionResults,'jsonSemanticChanges':semantics,'originalAuthor13HelpersExact':True,'sampler5709BytesExact':True,'profiles':profileResults,'allProtectedBodiesStableBeforeAfter':before,'actual':{'generatedProgramsExecuted':0,'MacCommands':0,'NativeTests':0,'SwiftCommands':0,'XcodeCommands':0,'AppTests':0,'resourceRelease':False},'remaining':['Separate exact Root review binding and full publication','Fresh actual peer allocation/ownership and canonical capacity including held Heading','Actual sole baseline allocation then qualified baseline before separate candidate','Original App/product acceptance remains open']}
    whole=put(R/'root-complete-source-review-r1.json',result);outs=[]
    for profile in ['baseline','candidate']:
        for kind,oldDir,newDir,name in [('controller',OLD,N,'root-controller-source-review-r1.json'),('outer',OLDO,O,'root-whole-outer-source-review-r1.json')]:
            d=json.loads(read(oldDir/profile/name))
            d.update(schema='pinkha-root-atomic-exact-source-review-binding/2',wholeSourceReview=whole,sourceFreezeSHA256=fr['sha256'],controller=f['profiles'][profile]['controller'],nativeSpec=f['profiles'][profile]['nativeSpec'],retainedPreviousWholeRootReview=previous,currentEnginePeer=NEWID,currentPeerBindingStillRequired=True,currentNativeAuthorization=False,noAllocationRelease=True)
            outs.append(put(newDir/profile/name,d))
    print(json.dumps({'wholeReview':whole,'bindings':outs,'protectedFiles':len(before),'inverses':42,'frozenControls':42,'oldFiles':144,'independentPublicBodies':6,'producerPublicFilesRecomputed':75,'Native':0},sort_keys=True))
try:main()
except BaseException as e:
    p=R/('root-review-diagnostic-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S')+'.json')
    d={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc(),'runtimeProgramsImportedOrExecuted':False,'runtimeModified':False,'Native':0}
    print(json.dumps({'diagnostic':put(p,d),'failure':d}));raise
