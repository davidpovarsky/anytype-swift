import pathlib,json,hashlib,difflib,re
R=pathlib.Path(__file__).parent
basis=json.loads((R/'primary-source-basis.json').read_text());rows={x['path']:x for x in basis['rows']}
def identity(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def funcs(s):
    found={}
    for m in re.finditer(r'(?m)^([ \t]*)(?:@(?:Test|MainActor)\s+)*(?:(?:private|fileprivate|public|internal|nonisolated|static|class|mutating|override|final)\s+)*func\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:<[^\n]*>)?\s*\(',s):
        start=m.start(); brace=s.find('{',m.end()); i=brace;depth=0; state='code';block=0
        while i<len(s):
            c=s[i];n=s[i:i+2]
            if state=='line':
                if c=='\n':state='code'
            elif state=='block':
                if n=='/*':block+=1;i+=1
                elif n=='*/':block-=1;i+=1;state='code' if block==0 else 'block'
            elif state=='string':
                if c=='\\':i+=1
                elif c=='"':state='code'
            elif state=='triple':
                if s[i:i+3]=='"""':state='code';i+=2
            else:
                if n=='//':state='line';i+=1
                elif n=='/*':state='block';block=1;i+=1
                elif s[i:i+3]=='"""':state='triple';i+=2
                elif c=='"':state='string'
                elif c=='{':depth+=1
                elif c=='}':
                    depth-=1
                    if depth==0:
                        name=m.group(2);key=name;counter=2
                        while key in found:key=name+'#'+str(counter);counter+=1
                        found[key]={'body':s[start:i+1],'line':s.count('\n',0,start)+1,'endLine':s.count('\n',0,i)+1};break
            i+=1
        else:raise RuntimeError('Cannot bound source declaration '+m.group(2))
    return found
pairs=[];selection=[];diff=[];method_proofs=[]
for f in sorted((R/'after').rglob('*.swift')):
    p=f.relative_to(R/'after').as_posix();a=(R/'before'/p).read_bytes();b=f.read_bytes();old=identity(a);new=identity(b)
    assert old=={k:rows[p][k] for k in old},p
    aa=a.decode();bb=b.decode();al=aa.splitlines(True);bl=bb.splitlines(True);ao=[0];bo=[0]
    for x in al:ao.append(ao[-1]+len(x.encode()))
    for x in bl:bo.append(bo[-1]+len(x.encode()))
    ops=[]
    for tag,i,j,k,l in difflib.SequenceMatcher(None,al,bl,autojunk=False).get_opcodes():
        if tag=='equal':continue
        ops.append({'beforeByteStart':ao[i],'afterByteStart':bo[k],'beforeLines':[i+1,j],'afterLines':[k+1,l],'before':''.join(al[i:j]),'after':''.join(bl[k:l])})
    reconstructed=a
    for op in reversed(ops):
        x=op['beforeByteStart'];before=op['before'].encode();after=op['after'].encode();assert reconstructed[x:x+len(before)]==before
        reconstructed=reconstructed[:x]+after+reconstructed[x+len(before):]
    assert reconstructed==b
    restored=b
    for op in reversed(ops):
        x=op['afterByteStart'];before=op['before'].encode();after=op['after'].encode();assert restored[x:x+len(after)]==after
        restored=restored[:x]+before+restored[x+len(after):]
    assert restored==a
    pairs.append({'path':p,'modeBefore':'100644','modeAfter':'100644','before':old,'after':new,'beforeText':aa,'afterText':bb,'operations':ops,'wholeForwardEqualsAfter':True,'wholeInverseEqualsBefore':True})
    selection.append({'path':p,'mode':'100644','type':'blob','sha':new['gitBlob'],'bytes':new['bytes'],'sha256':new['sha256']})
    diff.extend(difflib.unified_diff(al,bl,fromfile='a/'+p,tofile='b/'+p))
    fs,ft=funcs(aa),funcs(bb);common=set(fs)&set(ft);changed=sorted(k for k in common if fs[k]['body']!=ft[k]['body']);unchanged=sorted(common-set(changed))
    method_proofs.append({'path':p,'beforeCount':len(fs),'afterCount':len(ft),'unchangedCount':len(unchanged),'unchanged':[{ 'name':k,'beforeLine':fs[k]['line'],'afterLine':ft[k]['line'],'sha256':hashlib.sha256(fs[k]['body'].encode()).hexdigest()} for k in unchanged],'changed':[{'name':k,'beforeLines':[fs[k]['line'],fs[k]['endLine']],'afterLines':[ft[k]['line'],ft[k]['endLine']]} for k in changed],'added':[{'name':k,'afterLines':[ft[k]['line'],ft[k]['endLine']]} for k in sorted(set(ft)-set(fs))],'removed':sorted(set(fs)-set(ft)),'proofScope':'Literal bounded Swift function declaration equality only; not Swift AST, typecheck or execution'})
assert len(pairs)==7
assert not any(x['removed'] for x in method_proofs)
assert sum(len(x['added']) for x in method_proofs)==4
# The Heart change is exactly comment-only; its original entire code is otherwise retained.
p='Anytype/Sources/Pinkha/RTL/PinkhaTextDirectionUIKitAdapter.swift';x=next(x for x in pairs if x['path']==p);assert len(x['operations'])==1
op=x['operations'][0];assert all(line.lstrip().startswith('//') for line in (op['before']+op['after']).splitlines())
# Exact preservation of the native return keeps explicit base direction authoritative.
p='Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeWritingPolicy.swift';x=next(x for x in pairs if x['path']==p)
ret='return .init(baseWritingDirection: explicitDirection ?? decision.baseWritingDirection,\n                     alignment: decision.alignment)';assert ret in x['beforeText'] and ret in x['afterText']
# The original selected UIKit/Stage1 test names remain present; no new file/membership selection.
for p in ['AnyTypeTests/Pinkha/PinkhaTextDirectionUIKitAdapterTests.swift','PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift']:
 x=next(x for x in pairs if x['path']==p);assert re.findall(r'(?m)^\s*func (test\w+)\(',x['beforeText'])==re.findall(r'(?m)^\s*func (test\w+)\(',x['afterText'])
inv={'schema':'pinkha-ui02-whole-source-inverse-v1','repository':basis['repository'],'baseCommit':basis['commit'],'pairs':pairs,'pairCount':len(pairs),'spliceCount':sum(len(x['operations']) for x in pairs),'completeBodiesIncluded':True,'allWholeForwardsAndInverses':True,'sourceExecution':False}
proof={'schema':'pinkha-ui02-static-source-qualification-v1','status':'PASS_WHOLE_SOURCE_MECHANICS_NOT_RUNTIME','baseCommit':basis['commit'],'changedPaths':len(pairs),'splices':inv['spliceCount'],'allBeforeBodiesMatchPrimaryGitSHA256':True,'allWholeForwardInverse':True,'functionDeclarationProofs':method_proofs,'unchangedDeclarations':sum(x['unchangedCount'] for x in method_proofs),'changedDeclarations':sum(len(x['changed']) for x in method_proofs),'addedDeclarations':4,'removedDeclarations':0,'heartAdapterCodeByteIdenticalExceptTwoCommentLines':True,'nativeExplicitBaseDirectionReturnWhole':True,'allStage1FixtureTextAndGestureColdCaretCodeOutsideListedSplicesPreserved':True,'allOriginalTestSelectorNamesPreserved':True,'testsRun':0,'swiftASTRun':0,'compilerRun':0,'simulatorRun':0,'refsChanged':0,'semanticReview':'See source-review.json; static reconstruction is not acceptance.'}
for name,obj in [('full-source-inverse.json',inv),('static-qualification.json',proof),('selected-tree-elements.json',selection)]: (R/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
(R/'source.patch').write_text(''.join(diff))
print(json.dumps({'changedPaths':len(pairs),'splices':inv['spliceCount'],'unchangedDeclarations':proof['unchangedDeclarations'],'changed':[{ 'path':x['path'],'changed':[z['name'] for z in x['changed']],'added':[z['name'] for z in x['added']]} for x in method_proofs],'afterimages':selection},ensure_ascii=False))
