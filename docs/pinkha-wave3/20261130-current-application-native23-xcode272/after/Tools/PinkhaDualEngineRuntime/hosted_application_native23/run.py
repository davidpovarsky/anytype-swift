#!/usr/bin/env python3
"""Original Native23 plans on independently admitted current Application products."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import time
import types

sys.dont_write_bytecode = True
import control
import native23_context as N
from application_bridge import CurrentApplicationBridge, original_shared, load_profile_dependencies

BUDGET = 'Tools/PinkhaCurrentProductEditor/basis/mounted_runner.original.py'


def interrupted(number,frame):
    raise RuntimeError('Owned current Native23 interrupted: '+str(number))


class PhaseBudget:
    """Retain original Budget and HostedBudget; expose their existing cleanup mode."""
    def __init__(self,original):self.original_adapter=original;self.finalizing=False
    def __getattr__(self,name):return getattr(self.original_adapter,name)
    def pulse(self,label,cleanup=False):return self.original_adapter.pulse(label,cleanup or self.finalizing)
    def admit_command(self,namespace,label,timeout,cleanup):
        return self.original_adapter.admit_command(namespace,label,timeout,cleanup or self.finalizing)


def source_state(request,controls,source_contract):
    rows={**request['controlFiles'],**source_contract['commonControlFiles'],**source_contract['commonOriginalSources'],
          **source_contract['applicationControlFiles'],N.WORKFLOW:request['workflow'],
          N.READER:N.READER_PIN,N.QUERY_CONTEXT:N.QUERY_PIN,N.QUERY_RUN:N.QUERY_RUN_PIN}
    result={}
    for name,pin in rows.items():result[name]=N.identity(N.read(controls/name,pin,16*N.MIB))
    return result


def retain_sources(common,controls,state,root,pulse):
    rows={}
    for name,pin in state.items():
        raw=N.read(controls/name,pin,16*N.MIB)
        retained=common.put(root/'evidence/control-originals'/name,raw,pulse)
        rows[name]={'original':{'path':str(controls/name),'bytes':pin['bytes'],'sha256':pin['sha256']},
                    'gitBlob':pin['gitBlob'],'retained':retained}
    return common.write(root/'evidence/control-originals.json',rows,pulse)


def retain_fixture_originals(common,fixture,pins,root,pulse):
    """Retain every exact original loaded by the native collectors, including their data."""
    rows={}
    for name,pin in sorted(pins.items()):
        raw=N.read(fixture/name,pin,16*N.MIB)
        retained=common.put(root/'evidence/fixture-originals'/name,raw,pulse)
        rows[name]={'original':{'path':str(fixture/name),'bytes':pin['bytes'],'sha256':pin['sha256']},
                    'gitBlob':pin.get('gitBlob'),'retained':retained}
    return common.write(root/'evidence/fixture-originals.json',rows,pulse)


def inspect(args):
    observed=N.environment();controls=N.physical(Path(observed['workspace'])/'controls-source',True)
    N.require(Path(__file__).resolve()==controls/N.PREFIX/'run.py','Exact current controls path required')
    request,raw,_=N.request_input(args.request,controls)
    output=Path(os.environ['GITHUB_OUTPUT'])
    N.require(output.is_absolute() and output.parent.is_dir(),'Actual Actions output path required')
    with output.open('a') as stream:stream.write('app-source='+request['appSource']['commit']+'\n')
    print(json.dumps({'status':'BOUND_ORIGINAL_INPUTS_NO_RUNTIME','requestSHA256':N.identity(raw)['sha256'],
                      'sourceCommit':request['appSource']['commit'],'plans':request['plans'],'childrenStarted':0}),flush=True)
    return 0


def run(args):
    observed=N.environment();controls=N.physical(Path(observed['workspace'])/'controls-source',True)
    fixture=N.physical(Path(observed['workspace'])/'app-source',True)
    N.require(Path(__file__).resolve()==controls/N.PREFIX/'run.py' and fixture!=controls,
              'Distinct original Application and current control checkouts required')
    request,raw,source_contract=N.request_input(args.request,controls)
    query,C,M,A,U,E,spec=N.dependencies(controls,source_contract)
    root=Path(observed['runnerTemp'])/('pinkha-current-application-native23-'+observed['runID']+'-'+observed['runAttempt'])
    N.require(root.parent.resolve()==root.parent and not os.path.lexists(root),'Fresh exclusive owned runtime root required')
    maximum=N.allocation_envelope(request)
    memory=C.mac_memory();free=shutil.disk_usage(root.parent).free
    numeric={'freeBytes':free,'requiredFreeBytes':N.POLICY['liveFloorBytes']+N.POLICY['concurrentReserveBytes']+maximum,
             'memory':memory,'requiredMemoryBytes':N.POLICY['memoryAdmissionBytes'],'allocationBasis':request['resources']['allocationBasis'],
             'at':time.time(),'downloads':0,'childrenStarted':0}
    print(json.dumps({'numericAdmission':numeric},sort_keys=True),flush=True)
    N.require(free>=numeric['requiredFreeBytes'] and memory['availableBytes']>=numeric['requiredMemoryBytes'],
              'Fresh original live floor/reserve and all original products/clones/devices do not fit')
    budget_module=C.source_module(controls,BUDGET,spec,'native23_original_mounted_budget')
    budget=PhaseBudget(E.HostedBudget(budget_module.Budget(root,request['resources']),observed))
    budget.owned.extend([controls,fixture])
    root.mkdir(mode=0o700);(root/'evidence').mkdir(mode=0o700)
    result={'schema':'pinkha-current-application-native23-runtime-v1','status':'FAIL','startedAt':time.time(),
        'context':observed,'rootWindow':request['rootWindow'],'requestSHA256':N.identity(raw)['sha256'],
        'appSource':request['appSource'],'plans':request['plans'],'lanes':[],'finalizationErrors':[],
        'applicationBuilds':0,'nativeLibraryBuilds':0,'uiRunnerBuilds':0,'packageResolution':0,'companionInvocations':0,
        'declaredLaunchMethods':27,'declaredHistoryMethods':1,'currentSourceDeclarationCount':28,
        'combinedAppBookmarkAcceptance':False,'legacyBuild16ReceiptClaimed':False,'legacy9bReceiptClaimed':False,
        'originalReceiptJSONRewritten':False,'visualReview':'PENDING','physicalDevice':'NOT_RUN',
        'releaseArchive':False,'testFlightUploaded':False,'fullCThroughFOrT2ThroughT6Accepted':False}
    current=queries=originals=native_binding=native_reader=native_proof=before=None
    bridges=[];first=None
    for number in (signal.SIGTERM,signal.SIGINT,signal.SIGALRM):signal.signal(number,interrupted)
    signal.setitimer(signal.ITIMER_REAL,max(.001,budget.deadline-time.monotonic()))
    try:
        C.put(root/'evidence/request.original.json',raw,budget.pulse)
        C.write(root/'evidence/numeric-admission.json',numeric,budget.pulse)
        C.write(root/'evidence/owner.json',{**observed,'rootWindow':request['rootWindow'],
            'ownerKind':'EXCLUSIVE_ACTUAL_RUN_DIRECTORY','policy':N.POLICY,'protectedSimulator':N.PROTECTED},budget.pulse)
        before=source_state(request,controls,source_contract)
        C.write(root/'evidence/control-source-before.json',before,budget.pulse)
        result['controlOriginals']=retain_sources(C,controls,before,root,budget.pulse)
        base=C.source_module(controls,A.BASE_PATH,spec,'native23_current_materialization_base',budget.pulse)
        pin=request['productContract']['controls']['owner']
        owner=base.load_control(dict(pin,path=str(controls/pin['repositoryPath'])),base.OWNER_SHA,
                               'native23_materializer_original73bb',budget.pulse)
        input_end=min(budget.deadline,time.monotonic()+N.POLICY['inputSeconds'])
        def input_pulse(label):
            N.require(time.monotonic()<input_end,'Complete authenticated input deadline: '+label)
            return budget.pulse(label)
        M.configure(root,input_pulse,input_end)
        bound,app_materialization=M.materialize(request,controls,fixture,root,owner)
        native_binding,native_materialization=U.materialize_current_native_ui(
            request,controls,fixture,root,owner,input_pulse,input_end)
        result.update(applicationMaterialization=app_materialization,nativeUIMaterialization=native_materialization,
                      credentialEnvironmentRemovedBeforeAnyChild=C.safe_environment())
        M.DEADLINE=U.DEADLINE=time.monotonic()
        current=A.admit(bound['path'],bound['sha256'],budget.pulse,controls,spec,'native-ui-compiler-input')
        N.require(current['contract']['app']['source']==request['appSource']
                  =={k:current['before'][k] for k in ('commit','tree')},'Literal successful Application source differs')
        app_proof=C.write(root/'evidence/application-admission.json',current['proof'],budget.pulse)
        native_reader=N.load(controls/N.READER,N.READER_PIN,'native23_current_native_ui_reader')
        native_proof=native_reader.admit_current_native_ui(native_binding,current,fixture,budget.pulse)
        native_ref=C.write(root/'evidence/native-ui-admission.json',native_proof,budget.pulse)
        result.update(applicationAdmission=app_proof,nativeUIAdmission=native_ref)
        facts=request['allocationEvidence']
        allocation=current['custody'].json(facts['productAllocationOriginal'])
        N.require(allocation['completeProductsAllocatedBytes']==facts['observedCompleteProductsAllocatedBytes']
                  and allocation['productsInventory']==current['receipt']['productsInventory']
                  and allocation['productsArchive']==current['receipt']['productsArchive']
                  and allocation['artifactIdentities']==facts['artifactIdentities'],
                  'Actual full Application allocation original must match all literal product origins')
        native_custody=current['base'].Originals(native_binding,budget.pulse)
        allocation=native_custody.json(facts['currentNativeUIAllocationOriginal'])
        N.require(allocation['completeProductsAllocatedBytes']==facts['observedNativeUIProductsAllocatedBytes']
                  and allocation['productsInventory']==native_binding['productInventory']
                  and allocation['productsArchive']==native_binding['productsArchive']
                  and allocation['artifactIdentities']==facts['nativeUIArtifactIdentities'],
                  'Actual separate NativeUI allocation original must match all literal product origins')
        queries=N.QueryFacade(query,current['owner'],root/'evidence/owned-input-queries',fixture,budget,observed)
        control_identity=query.git_identity(controls,observed['workflowSourceCommit'],None,queries,'controls-before')
        observed['controlSource']={k:control_identity[k] for k in ('commit','tree')}
        source_identity=query.git_identity(fixture,request['appSource']['commit'],request['appSource']['tree'],queries,'fixture-before')
        N.require(all(source_identity[k]==current['before'][k] for k in ('commit','tree','status')),
                  'Actual clean fixture must equal the whole committed source origin')
        for name,pin in current['before']['files'].items():N.read(fixture/name,pin,max(pin['bytes'],1))
        C.write(root/'evidence/fixture-source-before.json',current['before'],budget.pulse)
        toolchain=N.current_toolchain(controls/N.QUERY_RUN,query,current,queries,request['runtime'])
        toolchain_ref=C.write(root/'evidence/actual-toolchain.json',toolchain,budget.pulse)
        initial_inventory=json.loads(Path(toolchain['runtime']['log']['path']).read_bytes())
        initial_devices={str(d['udid']).upper() for values in initial_inventory['devices'].values() for d in values}
        result['initialDeviceIDs']=sorted(initial_devices)
        witnesses=json.loads(N.read(controls/N.PREFIX/'source_witnesses.json',request['controlFiles'][N.PREFIX+'/source_witnesses.json']))
        for name,pin in witnesses['appFixtureSources'].items():N.read(fixture/name,pin)
        result['fixtureOriginals']=retain_fixture_originals(C,fixture,source_contract['fixtureOriginalSources'],root,budget.pulse)
        originals=original_shared(C,controls,fixture,spec,budget.pulse)
        result['originalSharedDeclarations']=C.write(root/'evidence/original-shared-declarations.json',originals.proof,budget.pulse)
        series_args=types.SimpleNamespace(source=fixture,root=root,bound_contract=Path(bound['path']),
            bound_contract_ref=bound,application_proof_ref=app_proof,native_proof_ref=native_ref,toolchain_ref=toolchain_ref)
        seen_devices=set(initial_devices)
        for index,row in enumerate(request['plans']):
            N.require(all(b.commands is not None and b.commands.closed for b in bridges),
                      'No next lane after unresolved original command custody')
            budget.pulse('lane-admission:'+row['stage'])
            parent=root/'lanes'/(str(index).zfill(2)+'-'+row['stage']);parent.mkdir(mode=0o700,parents=True)
            runtime,materialization=control.materialize(fixture,parent/'control')
            profile,declarations=control.selected_profile(fixture)
            if index==0:dependencies=load_profile_dependencies(fixture,profile,controls,source_contract)
            bridge=CurrentApplicationBridge(series_args,request,current,A,native_binding,native_reader,native_proof,
                originals,profile,dependencies,runtime,row,budget,observed,toolchain,seen_devices)
            bridge.lane=parent/'execution';bridges.append(bridge)
            runtime.CURRENT_APPLICATION_BRIDGE=bridge
            argv=[str(runtime.__file__),'--main-root',str(root),'--main-evidence',str(bridge.main_evidence),
                  '--source-root',str(fixture),'--ui-build',str(bridge.ui_build),'--output',str(bridge.lane),
                  '--stage',row['stage'],'--retain-owned-simulator','--shared-admission',bound['path'],
                  '--shared-admission-sha256',bound['sha256'],'--shared-controller-sha256',N.READER_PIN['sha256'],
                  '--native-ui-proof-sha256',native_ref['sha256']]
            if row['cell'] is not None:
                cell=parent/'original-cell.json';control.exclusive(cell,row['cell'])
                kind='rtl' if row['stage']=='rtl' else 'styled' if row['stage'].startswith('styled-') else 'accessibility'
                argv+=['--'+kind+'-cell',str(cell),'--'+kind+'-cell-sha256',control.regular(cell)['sha256']]
            C.write(parent/'source-reuse.json',{'runtime':materialization,'profile':declarations,
                'actualInternalArgv':argv,'currentApplicationSource':request['appSource'],'originalInputsRewritten':False},budget.pulse)
            old_argv=sys.argv
            try:
                sys.argv=argv;runtime.main()
            finally:
                sys.argv=old_argv
                path=bridge.lane/'receipt.json'
                if path.is_file() and not path.is_symlink():
                    original=path.read_bytes();record=json.loads(original)
                    result['lanes'].append({'stage':row['stage'],'originalReceipt':{'path':str(path),
                        'bytes':len(original),'sha256':N.identity(original)['sha256']},'status':record['status'],
                        'testsExecuted':record.get('testsExecuted'),'counts':record.get('counts'),
                        'ownedSimulator':record.get('ownedSimulator'),'ownedSimulatorRetention':record.get('ownedSimulatorRetention')})
            N.require(bridge.commands is not None and bridge.commands.closed,'Original lane process custody unresolved')
        result['status']='PASS_SELECTED_ORIGINAL_CURRENT_APPLICATION_NATIVE23_PLANS_VISUAL_REVIEW_PENDING'
    except BaseException as exc:
        first=exc;result.setdefault('firstFailure',{'type':type(exc).__name__,'message':str(exc)})
    finally:
        budget.finalizing=True
        budget.original.cleanup_deadline=min(budget.cleanup_deadline,time.monotonic()+N.POLICY['cleanupSeconds'])
        signal.setitimer(signal.ITIMER_REAL,max(.001,budget.cleanup_deadline-time.monotonic()))
        closed=all(b.commands is None or b.commands.closed for b in bridges)
        try:
            if current is not None:
                result['applicationReadback']=A.recheck(current)
                result['applicationCustodyReadback']=current['custody'].recheck()
                if native_proof is not None:
                    actual=native_reader.admit_current_native_ui(native_binding,current,fixture,budget.pulse)
                    N.require(actual==native_proof,'Original NativeUI proof changed')
                for name,pin in current['before']['files'].items():N.read(fixture/name,pin,max(pin['bytes'],1))
                C.write(root/'evidence/fixture-source-after.json',current['before'],budget.pulse)
            if originals is not None:
                originals.unchanged()
                for name,pin in source_contract['fixtureOriginalSources'].items():N.read(fixture/name,pin,16*N.MIB)
            if before is not None:
                after=source_state(request,controls,source_contract)
                N.require(before==after,'Whole executing control source changed')
                C.write(root/'evidence/control-source-after.json',after,budget.pulse)
            if queries is not None:
                queries.closed()
                N.require(closed,'Unresolved c249 custody forbids final Git commands')
                queries.cleanup=True
                result['fixtureIdentityAfter']=query.git_identity(fixture,request['appSource']['commit'],request['appSource']['tree'],queries,'fixture-after')
                result['controlIdentityAfter']=query.git_identity(controls,observed['controlSource']['commit'],observed['controlSource']['tree'],queries,'controls-after')
        except BaseException as exc:
            result['finalizationErrors'].append({'type':type(exc).__name__,'message':str(exc)})
            result.setdefault('firstFailure',result['finalizationErrors'][-1]);result['status']='FAIL'
        if not closed:result['status']='FAIL';result.setdefault('firstFailure',{'type':'OwnedCustody','message':'Original c249 registry unresolved'})
        query_closed=(queries is None or set(queries.original.groups)<=queries.original.absent_groups)
        if not query_closed:
            result['status']='FAIL';result.setdefault('firstFailure',{'type':'OwnedQueryCustody','message':'Original73bb query registry unresolved'})
        result.update(finishedAt=time.time(),ownedOriginalCommandCustodyClosed=closed and query_closed,
            originalNativeLaneCommandCustodyClosed=closed,originalQueryCommandCustodyClosed=query_closed,
            readOnlyCommands=queries.rows if queries is not None else [],directCommandCount=budget.direct,
            commandAdmissionRows=budget.command_rows,minimumFreeBytes=budget.minimum,
            maximumOwnedAllocatedBytes=budget.max_allocated,minimumMemoryAvailableBytes=budget.minimum_memory,
            memoryObservations=budget.memory_observations,ownedDeviceIDs=sorted({x for b in bridges for x in b.owned_devices}),
            originalProcessGroupsReprobedAfterAbsence=False,unobservedDescendantClosureClaimed=False)
        if result['status'].startswith('PASS') and len(result['lanes'])!=len(request['plans']):
            result['status']='FAIL'
            failure={'type':'IncompleteOriginalReceipts','message':'Every selected original lane must have its own terminal receipt'}
            result['finalizationErrors'].append(failure);result.setdefault('firstFailure',failure)
        try:
            reference=C.write(root/'evidence/receipt.json',result,budget.pulse)
            print(json.dumps({'status':result['status'],'receipt':reference,'firstFailure':result.get('firstFailure'),
                'laneCount':len(result['lanes']),'applicationBuilds':0,'uiRunnerBuilds':0},sort_keys=True),flush=True)
        except BaseException as exc:
            result['status']='FAIL';print(json.dumps({'status':'FAIL_TERMINAL_RETENTION',
                'firstFailure':result.get('firstFailure'),'retentionFailure':str(exc)},sort_keys=True),flush=True)
        signal.setitimer(signal.ITIMER_REAL,0)
    return 0 if result['status'].startswith('PASS_') else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request',type=Path,required=True)
    parser.add_argument('--inspect-request',action='store_true')
    args=parser.parse_args()
    return inspect(args) if args.inspect_request else run(args)


if __name__=='__main__':
    raise SystemExit(main())
