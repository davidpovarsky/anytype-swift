"""Current original receipt/product seams for the unchanged Native23 execution."""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path
import stat
import sys
import shutil
import threading
import types
import uuid

import control
import native23_context as N
from control import exclusive, regular, require, load_module

DEFAULT_DEVICE = 'com.apple.CoreSimulator.SimDeviceType.iPad-Pro-13-inch-M5-12GB'
CORE_ORIGINALS = 'Tools/PinkhaDualEngineRuntime/hosted_core13/originals.py'
SHARED = 'Tools/CurrentAppleValidation/combined_heart_semantics/build15/combined_heart_semantics_current.py'


def original_shared(common, controls, fixture, specification, pulse):
    module=common.source_module(controls,CORE_ORIGINALS,specification,'native23_current_original_loader',pulse)
    originals=module.Originals(fixture)
    # Exact selected original declarations. Do not invoke install(): it admits a
    # different producer schema and is neither needed nor translated here.
    paths=originals.selected('native23_original_product_paths','Tools/CurrentAppleValidation/contracts.py',
                            ('require','product_path'))
    originals.shared=originals.selected('native23_original_shared',SHARED,
        ('require','sha','digest','raw','decode','write','write_bytes','error','inventory','pinned',
         'Commands','product_integrity','bind_descriptor'),bindings={'FLOOR':2*N.GIB,'common':paths})
    return originals


def product_entries(inventory):
    """Explicit projection for the original file/link clone check; mode checks stay separate."""
    result=[]
    for name,row in sorted(inventory.items()):
        if row['kind']=='file':result.append({'path':name,'kind':'file','bytes':row['bytes'],'sha256':row['sha256']})
        elif row['kind']=='symlink':result.append({'path':name,'kind':'symlink','target':row['target']})
        else:require(row['kind']=='directory','Unsupported original product inventory type')
    require(result,'Complete nonempty original file/link view required')
    return result


class RuntimeDiskGuard:
    """Keep the original two disk probes; add the same hosted live resource gate."""
    def __init__(self,budget):
        self.budget=budget;self.local=threading.local();self.lock=threading.RLock()
    def disk_usage(self,path):
        with self.lock:self.budget.pulse('original-native23-run-sample',getattr(self.local,'cleanup',False))
        return shutil.disk_usage(path)
    def __getattr__(self,name):return getattr(shutil,name)


def budgeted_commands(original, budget, observed, initially_present, disk_guard):
    """A bound-method subclass adds resource/device predicates, then calls original c249."""
    lock=threading.RLock()
    owned=set()
    class CurrentCommands(original.OwnedCommands):
        def run(self,argv,directory,label,**options):
            cleanup=options.get('cleanup',False)
            timeout=options.get('timeout',120)
            with lock:
                require(not any(x['boundary'].finished and not x['boundary'].closed for x in self.entries),
                        'Unresolved original c249 custody forbids every later command')
                require(not any(N.PROTECTED.casefold() in str(x).casefold() for x in argv),
                        'Protected simulator is never an execution target')
                if argv[:2]==['xcrun','simctl'] and len(argv)>2:
                    action=argv[2]
                    if action=='create':
                        require(len(argv)==6 and argv[3].startswith('PinkhaUnifiedD-'),
                                'Only the original fresh Native23 simulator create is admitted')
                    elif action!='list':
                        require(len(argv)>3 and str(argv[3]).upper() in owned,
                                'Simulator operation must target this exact newly created device')
                if argv and argv[0]=='xcodebuild' and '-destination' in argv:
                    destination=argv[argv.index('-destination')+1]
                    identities=[x[3:].upper() for x in destination.split(',') if x.startswith('id=')]
                    require(len(identities)==1 and identities[0] in owned,
                            'Original test runner destination must be newly owned')
                budget.admit_command('native23:'+directory.parent.name,label,timeout,cleanup)
            environment=options.get('environment') or {}
            require(environment.get('DEVELOPER_DIR',N.DEVELOPER)==N.DEVELOPER, 'A child cannot override selected27.2')
            # Original argv, timeout, process capture and cleanup remain unchanged.
            previous=getattr(disk_guard.local,'cleanup',False)
            disk_guard.local.cleanup=cleanup
            try:
                value=super().run(argv,directory,label,**options)
            finally:
                disk_guard.local.cleanup=previous
            with lock:
                if argv[:3]==['xcrun','simctl','create']:
                    udid=str(uuid.UUID(value[1].decode().strip())).upper()
                    require(value[0]['status']=='PASS' and udid not in initially_present
                            and udid not in owned and udid!=N.PROTECTED,
                            'Actual create result must be fresh, unique and unprotected')
                    device=Path(observed['home'])/'Library/Developer/CoreSimulator/Devices'/udid
                    require(device.is_dir() and device.resolve()==device and not device.is_symlink()
                            and device.stat().st_uid==observed['runnerUID'], 'Actual owned simulator root differs')
                    owned.add(udid);initially_present.add(udid);budget.owned.append(device)
                if argv[:3]!=['xcrun','simctl','create']:
                    budget.pulse('native23:'+label+':closed',cleanup)
                # Deliver the freshly registered UUID to the original runner before
                # the next admission; its existing finally then owns shutdown.
            return value
    namespace=dict(vars(original));namespace['OwnedCommands']=CurrentCommands
    return types.SimpleNamespace(**namespace),owned


class CurrentApplicationBridge:
    def __init__(self, args, request, current, common_admission, native_binding, native_reader,
                 native_proof, originals, profile, dependencies, runtime, row, budget, observed,
                 actual_toolchain, initial_devices):
        self.args,self.request,self.current=args,request,current
        self.admission,self.native_binding,self.reader=common_admission,native_binding,native_reader
        self.native_proof,self.originals=native_proof,originals
        self.profile,self.runtime,self.row=profile,runtime,row
        self.budget,self.observed=budget,observed
        self.actual_toolchain=actual_toolchain
        self.dependencies=dict(dependencies)
        self.disk_guard=RuntimeDiskGuard(budget)
        self.runtime.shutil=self.disk_guard
        self.dependencies['styledRuntime'],self.owned_devices=budgeted_commands(
            dependencies['styledRuntime'],budget,observed,initial_devices,self.disk_guard)
        self.application_receipt_ref=current['contract']['app']['receipt']
        self.native_receipt_ref=native_binding['receipt']
        self.native_custody=current['base'].Originals(native_binding,budget.pulse)
        self.app_receipt_path=current['custody'].local(self.application_receipt_ref)
        self.native_receipt_path=self.native_custody.local(self.native_receipt_ref)
        self.main_evidence=self.app_receipt_path.parent
        self.ui_build=self.native_receipt_path.parent.parent
        self.configured=False;self.commands=None;self.lifecycle=None;self.binding=None
        self.runtime_values=None;self.app_modes=None

    def __getattr__(self,name):return getattr(self.profile,name)

    def configure(self,args):
        require(not self.configured and args.stage==self.row['stage'] and args.stage in control.PLANS
                and args.source_root==self.args.source and args.main_root==self.args.root
                and args.main_evidence==self.main_evidence and args.ui_build==self.ui_build
                and args.output==self.lane and args.retain_owned_simulator
                and args.frozen_inputs is None and args.companion_manifest is None
                and all(getattr(args,n,None) is None for n in self.profile.OVERLAY_ARGUMENTS),
                'Exact current origins and isolated original lane paths required')
        require(args.shared_admission==self.args.bound_contract
                and args.shared_admission_sha256==self.args.bound_contract_ref['sha256']
                and args.shared_controller_sha256==N.READER_PIN['sha256']
                and args.native_ui_proof_sha256==self.args.native_proof_ref['sha256'],
                'Literal actual Application input and separate NativeUI proof required')
        p=self.profile
        configuration=p.execution_configuration(args,self.originals.shared,self.dependencies['rtl'])
        p.SOURCE=self.request['appSource']['commit']
        p._state={'args':args,'shared':self.originals.shared,'admission':{'sourceRoot':str(self.args.source)},
            **self.dependencies,'rtlCell':configuration,
            'rtlCellSHA256':args.rtl_cell_sha256 or args.styled_cell_sha256 or args.accessibility_cell_sha256,
            'styledCellSHA256':args.styled_cell_sha256,'rtlHelpers':None,'rtlHelperClosure':None,
            'styledContext':None,'styledRunner':None,'styledLive':None,'styledEnvironment':None,
            'styledOwned':None,'accessibilitySession':None}
        p.check_source(self.args.source)
        require(self.native_proof['compilerSource']==self.request['appSource']
                and self.native_proof['compiledLaunchMethodDeclarations']==27
                and self.native_proof['compiledHistoryMethodDeclarations']==1,
                'Exact current whole 28-declaration compiler input required')
        self.configured=True

    def original_records(self,main_evidence,ui_build):
        require(self.configured and main_evidence==self.main_evidence and ui_build==self.ui_build,
                'Only literal current original custody paths are admitted')
        main=self.current['custody'].json(self.application_receipt_ref)
        native=self.native_custody.json(self.native_receipt_ref)
        require(main==self.current['receipt'] and native['compilerSource']==self.request['appSource'],
                'Original receipt content differs')
        return main,native

    def owned_lifecycle(self,source,root,directory):
        require(self.lifecycle is None and source==self.args.source and root==self.lane,
                'One exact original73bb lifecycle per newly owned lane')
        self.lifecycle=self.profile.owned_lifecycle(source,root,directory)
        return self.lifecycle

    def styled_owned_commands(self,run,out):
        require(self.commands is None and out==self.lane and run is self.runtime.run,
                'One unchanged original run and original c249 registry per lane required')
        wrapped=self.profile.styled_owned_commands(run,out)
        self.commands=self.profile._state['styledOwned']
        return wrapped

    def qualify_runtime_inputs(self,source,evidence,record):
        require(self.commands is not None and self.commands.closed and source==self.args.source
                and evidence==self.main_evidence and record==self.current['receipt'],
                'Closed original command custody and literal current Application required')
        if self.binding is None:
            run=self.commands.run
            _,raw_runtime=run(['xcrun','simctl','list','runtimes','--json'],self.lane,'native23-admission-runtimes')
            _,raw_types=run(['xcrun','simctl','list','devicetypes','--json'],self.lane,'native23-admission-device-types')
            runtime,device,family=actual_runtime(raw_runtime,raw_types,self.row['stage'],self.profile._state['rtlCell'])
            actual=self.actual_toolchain['runtime']['selected']
            require(all(runtime[k]==actual[k] for k in ('identifier','version','buildversion')),
                    'Actual per-lane runtime differs from authenticated current toolchain')
            self.runtime_values={'RUNTIME':runtime['identifier'],'OS_VERSION':runtime['version'],
                                 'OS_BUILD':runtime['buildversion'],'BUNDLE':'io.anytype.app'}
            for name,value in self.runtime_values.items():setattr(self.originals.shared,name,value)
            self.binding={'schema':'pinkha-current-application-native23-runtime-admission-v1',
                'sourceCommit':record['sourceCommit'],'sourceTree':record['sourceTree'],
                'applicationOriginal':self.application_receipt_ref,'nativeUIOriginal':self.native_receipt_ref,
                'applicationAdmission':self.args.application_proof_ref,'nativeUIAdmission':self.args.native_proof_ref,
                'actualToolchain':self.args.toolchain_ref,'runtime':runtime,'deviceType':device,'family':family,
                'executionHost':'actual-GitHub-hosted-current-product-consumer','historicalMacAdmissionOpened':False,
                'legacyBuild16ReceiptClaimed':False,'originalReceiptJSONRewritten':False,'testsExecuted':0}
            exclusive(self.lane/'current-application-admission.json',self.binding)
        self.file_only_postflight()
        return copy.deepcopy(self.binding)

    def admit(self,source,main_record,ui_build,ui_record):
        require(self.binding is not None and source==self.args.source and main_record==self.current['receipt']
                and ui_build==self.ui_build and ui_record==self.native_custody.json(self.native_receipt_ref),
                'Actual original current Application and separate compiler receipts required')
        return copy.deepcopy(self.native_proof)

    def original_source_and_products(self,source,main_record,ui_record):
        require(source==self.args.source and main_record==self.current['receipt']
                and ui_record==self.native_custody.json(self.native_receipt_ref),'Exact original source/product tuple required')
        self.file_only_postflight()
        built=self.current['built']['app-derived'];app=self.current['app']
        prefix=app.relative_to(built['products']).as_posix()+'/'
        require(built['inventory'][prefix[:-1]]['kind']=='directory','Complete App directory inventory required')
        self.app_modes={name[len(prefix):]:row for name,row in built['inventory'].items() if name.startswith(prefix)}
        require(self.current['owner'].inventory(app)==self.app_modes,'Whole original App modes/content/links differ')
        self.app_root_mode=built['inventory'][prefix[:-1]]['mode']
        native=self.native_proof['products']
        return (self.current['before'],self.current['before']['commit'],app,product_entries(self.app_modes),
                Path(native['root']),product_entries(native['inventory']))

    def file_only_postflight(self):
        # No command, group re-probe, simulator operation, cleanup or historical path.
        if self.runtime_values is not None:
            require({k:getattr(self.originals.shared,k) for k in self.runtime_values}==self.runtime_values,
                    'Actual same-host runtime binding changed')
        self.originals.unchanged();self.profile.check_source(self.args.source)
        self.admission.recheck(self.current)
        for name,pin in self.current['before']['files'].items():N.read(self.args.source/name,pin,max(pin['bytes'],1))
        proof=self.reader.admit_current_native_ui(self.native_binding,self.current,self.args.source,self.budget.pulse)
        require(proof==self.native_proof,'Whole original current NativeUI admission changed')
        for path,expected,mode in ((self.lane/'ui-products',self.native_proof['products']['inventory'],
                                    self.native_proof['products']['rootMode']),
                                  (self.lane/'Anytype.app',self.app_modes,getattr(self,'app_root_mode',None))):
            if path.exists():
                require(expected is not None and self.current['owner'].inventory(path)==expected
                        and stat.S_IMODE(path.stat().st_mode)==mode,'Complete retained clone modes/content changed')


def load_profile_dependencies(source, profile, controls, source_contract):
    # The original AX collector imports these exact original siblings by name.
    for name, digest in (("native_styled_observations", "71c376659d34b7065d152f22c41f2ded731d4527d0231375a3e688a31e7f4f02"),
                         ("native_rtl_matrix", "58c240a703a757291822073f82d84627ac5e3fedd9a0a8daf60c961a33c384ae")):
        load_module(source / control.ORIGINAL_PREFIX / (name + ".py"), name, digest)
    return {"rtl": sys.modules["native_rtl_matrix"], "styled": sys.modules["native_styled_observations"],
            "styledRuntime": N.load(controls/N.PREFIX/"styled_runtime.current.py",
                source_contract["currentStyledRuntime"],"native23_current_c249_environment_follower"), "library": profile.library_module(),
            "accessibility": profile.accessibility_module(), "accessibilityRuntime": profile.accessibility_runtime_module()}


def actual_runtime(raw_runtimes, raw_types, stage, configuration):
    runtimes = json.loads(raw_runtimes)["runtimes"]
    device_types = json.loads(raw_types)["devicetypes"]
    selected = [row for row in runtimes if row.get("isAvailable") is True and row.get("version") == "27.0"
                and "iOS" in row.get("name", "")]
    requested = configuration["deviceType"] if configuration else DEFAULT_DEVICE
    devices = [row for row in device_types if row.get("identifier") == requested]
    require(len(selected) == len(devices) == 1, "One actual original OS27 runtime/requested installed device is required")
    runtime, device = selected[0], devices[0]
    require(isinstance(runtime.get("buildversion"), str) and runtime["buildversion"], "Actual runtime build must be observed")
    family = "ipad" if device.get("name", "").startswith("iPad") else "iphone" if device.get("name", "").startswith("iPhone") else None
    require(family is not None and (configuration is None or configuration["deviceFamily"] == family),
            "Observed device family differs from the original selected plan")
    supported = {row["identifier"] if isinstance(row, dict) else row for row in runtime.get("supportedDeviceTypes", [])}
    require(not supported or requested in supported, "Requested original device is unsupported by the actual runtime")
    return runtime, device, family
