"""Derive exact inactive UI02 data/source followers; never import consumers."""
from pathlib import Path
import copy
import json
import re
from derive_retention import HERE, BASE, identity, encoded, save, literal_inverse

EDITOR = 'Tools/PinkhaCurrentProductEditor/current_editor_admission.py'
REQUESTS = 'Tools/PinkhaCurrentProductEditor/requests/'
APP = 'Tools/PinkhaHostedAcceptance/application-request.json'
STAGE1 = 'PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift'

def original_json_encoder(raw):
    value=json.loads(raw)
    for ascii_escapes in (False, True):
        def encode(item, ascii_escapes=ascii_escapes):
            return (json.dumps(item,ensure_ascii=ascii_escapes,indent=2)+'\n').encode()
        if encode(value)==raw: return encode
    raise AssertionError('Original JSON formatting must be preserved exactly')

def leaves(a, b, path=''):
    if type(a) is not type(b): return [{'path':path,'before':a,'after':b}]
    if isinstance(a,dict):
        result=[]
        for key in sorted(set(a)|set(b)):
            if key not in a or key not in b: result.append({'path':path+'/'+key,'before':a.get(key),'after':b.get(key)})
            else: result.extend(leaves(a[key],b[key],path+'/'+key))
        return result
    if isinstance(a,list):
        if len(a)!=len(b): return [{'path':path,'before':a,'after':b}]
        return [r for n,(x,y) in enumerate(zip(a,b)) for r in leaves(x,y,path+'/'+str(n))]
    return [] if a==b else [{'path':path,'before':a,'after':b}]

def declarations(raw):
    text=raw.decode(); lines=text.splitlines(keepends=True)
    starts=[(i,re.match(r'^(?P<indent> *)def (?P<name>\w+)\(',line))
            for i,line in enumerate(lines)]
    starts=[(i,m) for i,m in starts if m]
    result={}
    for i,m in starts:
        indent=len(m['indent']);end=len(lines)
        for n in range(i+1,len(lines)):
            line=lines[n]
            if line.strip() and not line.lstrip().startswith('#') and len(line)-len(line.lstrip())<=indent:
                end=n;break
        name=m['name'];assert name not in result,name
        result[name]=''.join(lines[i:end]).rstrip().encode()
    return result

def main():
    before=(HERE/'before'/EDITOR).read_bytes()
    assert identity(before)['gitBlob']=='4ba18eb07a7f34e8bc9ec65cf69c34ee652d0a60'
    old='''    "PinkhaStage1Acceptance/Tests/PinkhaTorahQuoteAcceptanceUITests.swift":
        "66c18c084ed66baf9b58d45b094e985127e77f8b627fc924f67be7201125f219",
}
'''
    new=old+'''# UI02 changes only the current Application Stage1 expectation source.
# The complete packages-v1 witness dictionary and validator stay unchanged.
REQUIRED_APPLICATION_EDITOR_SOURCES = {
    **REQUIRED_EDITOR_SOURCES,
    "PinkhaStage1Acceptance/Tests/PinkhaStage1AcceptanceUITests.swift":
        "4a88371fc0f14ac24b55cbf7270a227434385468abca6d8b235cdd17cc38dd1f",
}
'''
    text=before.decode();assert text.count(old)==1;text=text.replace(old,new,1)
    old_line='    application_base = dict(globals(), REQUIRED_MOUNTED_SOURCES=REQUIRED_EDITOR_SOURCES)'
    new_line='''    application_base = dict(globals(), REQUIRED_MOUNTED_SOURCES=(
        REQUIRED_APPLICATION_EDITOR_SOURCES if source_mode == "application-v1" else REQUIRED_EDITOR_SOURCES))'''
    assert text.count(old_line)==1;text=text.replace(old_line,new_line,1)
    after=text.encode()
    pairs=[];selected=[]
    def record(path, old_raw, new_raw, purpose):
        ref=save('after/'+path,new_raw)
        pairs.append({'path':path,'mode':'100644','purpose':purpose,
            'before':identity(old_raw),'after':identity(new_raw),
            'operations':literal_inverse(old_raw,new_raw),
            'wholeForwardExact':True,'wholeInverseExact':True})
        selected.append({'path':path,'mode':'100644','type':'blob','sha':ref['gitBlob'],
                         'bytes':ref['bytes'],'sha256':ref['sha256']})
        return ref
    admission=record(EDITOR,before,after,'Exact current Application Stage1 successor; all legacy source checks retained')
    a,b=declarations(before),declarations(after)
    assert set(a)==set(b)
    changed=[k for k in a if a[k]!=b[k]]
    assert changed==['admit'],changed
    old_dict=before[before.index(b'REQUIRED_EDITOR_SOURCES = {'):before.index(b'\ndef require(')]
    assert old_dict.rstrip() in after
    assert a['source_and_resolution']==b['source_and_resolution']
    source_selected=json.loads((HERE.parent/'ui02-content-alignment-prepared1/selected-tree-elements.json').read_text())
    stage=next(x for x in source_selected if x['path']==STAGE1)
    json_changes=[]
    for filename in ['current-editor.application.inactive.json','current-editor.inactive.json']:
        path=REQUESTS+filename;raw=(HERE/'before'/path).read_bytes();value=json.loads(raw)
        encode=original_json_encoder(raw)
        old_value=copy.deepcopy(value)
        assert value['ready'] is False and value['productContract']['ready'] is False
        expected=identity(before)
        assert value['controlFiles']['current_editor_admission.py']==expected
        for row in [value['controlFiles']['current_editor_admission.py'],value['productContract']['controls']['admission']]:
            assert all(row[k]==expected[k] for k in expected)
            row.update(identity(after))
        if filename=='current-editor.application.inactive.json':
            assert value['sourceMode']=='application-v1'
            source=next(x for x in value['selection']['sources'] if x['path']==STAGE1)
            assert source['gitBlob']=='9e1766d81529f1716f13ffb8a5f146dc4ade8e43'
            source.update({'bytes':stage['bytes'],'sha256':stage['sha256'],'gitBlob':stage['sha']})
        else:
            assert value['selection']==old_value['selection']
        diff=leaves(old_value,value)
        allowed={'/controlFiles/current_editor_admission.py/'+k for k in expected}
        allowed|={'/productContract/controls/admission/'+k for k in expected}
        if filename=='current-editor.application.inactive.json':
            allowed|={'/selection/sources/1/'+k for k in expected}
        assert {r['path'] for r in diff}==allowed
        json_changes.append({'path':path,'leafChanges':diff,'ready':False,
            'allOtherFieldsUnchanged':True,'legacySelectionUnchanged':filename=='current-editor.inactive.json'})
        record(path,raw,encode(value),'Inactive exact transitive reader pins'+(' and current UI02 Stage1 witness' if filename=='current-editor.application.inactive.json' else '; legacy source selection whole'))
    raw=(HERE/'before'/APP).read_bytes();value=json.loads(raw);encode=original_json_encoder(raw)
    old_value=copy.deepcopy(value)
    trees=json.loads((HERE/'module-tree-followers.json').read_text())['roots']
    assert len(value['moduleTrees'])==29
    for name,row in trees.items():
        assert value['moduleTrees'][name]==row['before'];value['moduleTrees'][name]=row['after']
    value['readyForBuild']=False
    diff=leaves(old_value,value)
    assert {r['path'] for r in diff}=={'/moduleTrees/'+x for x in trees}|{'/readyForBuild'}
    json_changes.append({'path':APP,'leafChanges':diff,'readyForBuild':False,
        'moduleRootsChanged':2,'moduleRootsUnchanged':27,'allOtherFieldsUnchanged':True,
        'note':'Source proposal only. Root must compose only these exact two module roots with any separately reviewed 27.2 producer request; this historical request is not activated.'})
    record(APP,raw,encode(value),'Two exact UI02 module roots; explicit inactive build request')
    save('source-follower-inverse.json',encoded({'schema':'pinkha-ui02-source-pins-inverse-v1',
        'baseCommit':BASE,'pairs':pairs,'jsonLeafChanges':json_changes,
        'unchangedFunctions':[k for k in a if a[k]==b[k]],'changedFunctions':changed,
        'legacyRequiredSourcesWhole':True,'legacySourceAndResolutionWhole':True,
        'originalAssertionsAndValidatorsRemoved':0,'newCodeDefinitions':0,
        'runtimeExecuted':False,'compilerOrASTExecuted':False}))
    selected.insert(0,{'path':'docs/any-engine-port/SOURCE_REFACTOR_MAP.json','mode':'100644','type':'blob',
        **{('sha' if k=='gitBlob' else k):v for k,v in identity((HERE/'after/docs/any-engine-port/SOURCE_REFACTOR_MAP.json').read_bytes()).items()}})
    save('selected-tree-elements.json',encoded(selected))
    print(json.dumps({'selected':selected,'changedMethods':changed,'unchangedMethods':len(a)-1,
        'literalSplices':sum(len(p['operations']) for p in pairs),'jsonLeaves':sum(len(x['leafChanges']) for x in json_changes),
        'testsExecuted':0,'allCandidateReadyFalse':True}))

if __name__=='__main__': main()
