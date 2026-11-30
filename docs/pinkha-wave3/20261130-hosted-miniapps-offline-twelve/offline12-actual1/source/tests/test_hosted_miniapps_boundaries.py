"""New pure hosted-boundary cases; no App, simulator, network or child runs.

The owned test root must be supplied by a separately reviewed finite wrapper.
These cases do not confer product, transport, signature or native acceptance.
"""
from __future__ import annotations
import sys
sys.dont_write_bytecode=True
import copy
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import hosted_context as context
import hosted_inputs as inputs
import hosted_runtime as runtime


class ReachedOwnedExtractor(Exception):
    pass


class NeverChild:
    def __init__(self):
        self.calls=[]
        self.owned_uuid=None
    def run(self,*args,**kwargs):
        self.calls.append((args,kwargs))
        raise ReachedOwnedExtractor(args)


class HostedBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value=os.environ.get('PINKHA_HOSTED_MINIAPPS_TEST_ROOT')
        if not value:
            raise RuntimeError('Explicit separately owned pure-test root required')
        cls.root=Path(value).resolve(strict=True)
        if not cls.root.is_dir() or cls.root.is_symlink():
            raise RuntimeError('Physical existing pure-test root required')
        (cls.root/'tmp').mkdir(mode=0o700)

    def request(self,profile='mounted-eight',binaries=1):
        return {'profile':profile,'resources':{'phaseSeconds':19800,'cleanupSeconds':600,
            'maximumDirectCommands':256,'inputSeconds':1800,'controllerReserveSeconds':300},
            'qualifiedAppMachOInventory':{f'Frameworks/fixture-{i}':{'bytes':32,'sha256':'a'*64} for i in range(binaries)}}

    def owner(self,groups=(),absent=()):
        class Original:
            def __init__(self):
                self.commands=SimpleNamespace(groups=list(groups),absent_groups=set(absent),environment={
                    'DEVELOPER_DIR':'/Applications/Xcode.app/Contents/Developer','PATH':'original-path','TMPDIR':'owned-tmp'})
                self.invocations=[]
            def run(self,*args,**kwargs):
                self.invocations.append((args,kwargs))
                return ('literal-log',{'status':'PASS_COMMAND'})
        budget=SimpleNamespace(blocked=None,deadline=time.monotonic()+300,cleanup_deadline=time.monotonic()+900,
                               pulse=lambda *a,**k:None,begin_cleanup=lambda:None)
        original=Original()
        return original,budget

    def calls(self,original,budget):
        return runtime.HostedCalls(original,budget,self.root,self.root/'fixture',(),
                                   '/Applications/Xcode_27.app/Contents/Developer')

    def test_complete_journey_keeps_original_timeouts_and_accounts_for_owner_closure(self):
        actual=runtime.timing_admission(self.request())
        self.assertEqual(actual['declaredChildTimeoutSum'],14610)
        self.assertEqual(actual['directCommands'],74)
        self.assertEqual(actual['originalOwnerClosureAllowanceSeconds'],396)
        self.assertEqual(actual['totalAdmittedSeconds'],17106)
        self.assertFalse(actual['originalRuntimeTimeoutsChanged'])
        with self.assertRaisesRegex(ValueError,'does not fit'):
            runtime.timing_admission(self.request(binaries=80))
        for profile in ('heart-files-and-isolation','any-files-and-account-isolation'):
            self.assertLess(runtime.timing_admission(self.request(profile))['totalAdmittedSeconds'],19800)

    def test_unbound_inventory_cannot_activate_or_assume_small_product(self):
        request=self.request()
        for value in (None,{},[] ):
            request['qualifiedAppMachOInventory']=value
            with self.assertRaisesRegex(ValueError,'unbound'):
                runtime.timing_admission(request)

    def test_capacity_counts_whole_originals_and_both_product_clones(self):
        basis={key:65536 for key in ('originalPackedArtifacts','wholeExpandedArtifactMembers',
            'completeAppProductsAndClone','completeCompanionAndClone','ownedSimulator',
            'allXCResultsAndAttachments','allPrivateWitnesses','checkoutsAndControls','receiptsAndTransport')}
        basis['wholeExpandedArtifactMembers']=131072
        basis['checkoutsAndControls']=basis['receiptsAndTransport']=64*1024**2
        req={'resources':{'allocationBasis':basis,'maximumOwnedBytes':sum(basis.values()),
                         'allocationStatus':'ROOT_BOUND_ACTUAL_PRODUCTS_AND_EXPLICIT_RUNTIME_CAPS'},
             'inputs':{'artifacts':{role:{'download':{'bytes':16},'members':[{'bytes':16}]} for role in
                       ('appEvidence','appProducts','companionEvidence')},
                       'productTar':{'members':[{'bytes':16384}]},'companionZip':{'members':[{'bytes':16384}]}}}
        self.assertEqual(runtime.allocation_admission(req),sum(basis.values()))
        basis['completeCompanionAndClone']-=1
        req['resources']['maximumOwnedBytes']=sum(basis.values())
        with self.assertRaisesRegex(ValueError,'independent clones'):
            runtime.allocation_admission(req)

    def test_original_child_owner_changes_only_bound_developer_and_owned_tmp(self):
        original,budget=self.owner()
        previous=dict(original.commands.environment)
        wrapped=self.calls(original,budget)
        self.assertEqual(original.commands.environment,
                         dict(previous,DEVELOPER_DIR='/Applications/Xcode_27.app/Contents/Developer',TMPDIR=str(self.root/'tmp')))
        self.assertTrue(wrapped.environmentBinding['otherValuesUnchanged'])
        self.assertTrue(wrapped.environmentBinding['temporaryRootIncludedInOwnedBudget'])
        self.assertEqual(original.invocations,[])

    def test_transport_credential_is_refused_before_child_owner_use(self):
        original,budget=self.owner()
        original.commands.environment['PINKHA_COMPANION_ACTIONS_READ_TOKEN']='unit-not-a-credential'
        with self.assertRaisesRegex(ValueError,'removed before'):
            self.calls(original,budget)
        self.assertEqual(original.invocations,[])

    def test_full_timeout_refuses_instead_of_silently_shortening_command(self):
        original,budget=self.owner()
        wrapped=self.calls(original,budget)
        budget.deadline=time.monotonic()+85
        with self.assertRaisesRegex(ValueError,'Full unchanged command timeout'):
            wrapped.run(['xcodebuild','-version'],'xcode-version',60)
        self.assertEqual(original.invocations,[])
        budget.deadline=time.monotonic()+100
        wrapped.run(['xcodebuild','-version'],'xcode-version',60)
        self.assertEqual(original.invocations[0][0][2],60)

    def test_unresolved_original_group_blocks_every_later_child_without_reprobe(self):
        original,budget=self.owner(groups=(12345,))
        wrapped=self.calls(original,budget)
        with self.assertRaisesRegex(ValueError,'unresolved original group'):
            wrapped.run(['xcodebuild','-version'],'xcode-version',60)
        self.assertEqual(original.invocations,[])
        self.assertEqual(original.commands.groups,[12345])
        self.assertEqual(original.commands.absent_groups,set())

    def test_companion_cannot_fall_back_to_anytype_workflow_token(self):
        row={'url':'https://api.github.com/repos/davidpovarsky/hanlin-ai/actions/artifacts/42/zip',
             'bytes':16,'sha256':'a'*64}
        origin={'repository':'davidpovarsky/hanlin-ai','artifactId':42,'artifactBytes':16,'artifactSHA256':'a'*64,
                'credentialAuthority':'ROOT_QUALIFIED_EXISTING_HANLIN_READ_ROUTE',
                'credentialSourceReference':{'unitFixture':True}}
        with patch.dict(os.environ,{'GH_TOKEN':'unit-not-a-credential'},clear=True), \
             patch.object(inputs.urllib.request,'build_opener',side_effect=AssertionError('Network is forbidden')):
            with self.assertRaisesRegex(ValueError,'read credential required'):
                inputs.download_artifact('companionEvidence',row,origin)

    def fixture_zip(self,directory):
        path=directory/'original-companion.zip'
        declarations=[('HanlinMiniApps.app/',stat.S_IFDIR|0o755,b''),
                      ('HanlinMiniApps.app/fixture.txt',stat.S_IFREG|0o644,b'pure fixture bytes')]
        with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_STORED) as bundle:
            for name,mode,body in declarations:
                info=zipfile.ZipInfo(name);info.create_system=3;info.external_attr=mode<<16
                bundle.writestr(info,body)
        with zipfile.ZipFile(path) as bundle:
            members=[{'path':item.filename,'mode':item.external_attr>>16,'bytes':item.file_size,
                      'CRC':item.CRC,'sha256':hashlib.sha256(bundle.read(item)).hexdigest()} for item in bundle.infolist()]
        spec={'rootName':'HanlinMiniApps.app','rootMode':0o755,'members':members}
        manifest={'app_relative_path':'HanlinMiniApps.app','app_files':{'fixture.txt':{
            'kind':'file','bytes':18,'mode':0o644,'sha256':hashlib.sha256(b'pure fixture bytes').hexdigest()}}}
        return path,spec,manifest

    def test_whole_companion_zip_reaches_only_exact_original_extractor_after_preflight(self):
        with tempfile.TemporaryDirectory(dir=self.root) as name:
            folder=Path(name);archive,spec,manifest=self.fixture_zip(folder);calls=NeverChild()
            with patch.object(inputs,'remaining',return_value=60):
                with self.assertRaises(ReachedOwnedExtractor):
                    inputs.companion_products(archive,spec,folder/'new',manifest,None,calls)
            self.assertEqual(calls.calls,[((['ditto','-x','-k',str(archive),str(folder/'new')],
                                          'companion-extract',180),{})])
            self.assertFalse((folder/'new').exists())

    def test_companion_content_mode_case_alias_and_link_parent_drift_stop_before_extraction(self):
        with tempfile.TemporaryDirectory(dir=self.root) as name:
            folder=Path(name);archive,spec,manifest=self.fixture_zip(folder)
            variants=[]
            changed=copy.deepcopy(spec);changed['members'][1]['sha256']='b'*64;variants.append(changed)
            changed=copy.deepcopy(spec);changed['members'][1]['mode']=stat.S_IFREG|0o600;variants.append(changed)
            changed=copy.deepcopy(spec);changed['members'].append(dict(changed['members'][1],path='HanlinMiniApps.app/FIXTURE.txt'));variants.append(changed)
            changed=copy.deepcopy(spec);changed['members'][1].update(path='HanlinMiniApps.app/linked',mode=stat.S_IFLNK|0o777)
            changed['members'].append(dict(changed['members'][1],path='HanlinMiniApps.app/linked/child',mode=stat.S_IFREG|0o644));variants.append(changed)
            for candidate in variants:
                calls=NeverChild()
                with self.subTest(candidate=candidate),patch.object(inputs,'remaining',return_value=60):
                    with self.assertRaises(ValueError):
                        inputs.companion_products(archive,candidate,folder/'new',manifest,None,calls)
                    self.assertEqual(calls.calls,[])
                    self.assertFalse((folder/'new').exists())

    def test_protected_or_preexisting_uuid_never_becomes_cleanup_owned(self):
        with tempfile.TemporaryDirectory(dir=self.root) as name:
            calls=NeverChild();value=runtime.Runtime({}, {'home':name,'runnerUID':os.getuid()},Path(name),None,calls,Path(name))
            for candidate,prior in [(context.PROTECTED,set()),('11111111-1111-4111-8111-111111111111',{'11111111-1111-4111-8111-111111111111'})]:
                with self.assertRaisesRegex(ValueError,'newly created unowned'):
                    value.verify_new_device(calls,candidate,'owned',{'identifier':'unit'},prior)
                self.assertIsNone(calls.owned_uuid)
                self.assertEqual(calls.calls,[])

    def test_later_companion_aggregate_failure_is_retained_without_app_success_relabel(self):
        source='a'*40
        row={'origin':{'repository':'davidpovarsky/hanlin-ai','runID':'42','attempt':1,'artifactID':'43'},
             'runBody':{'id':42,'head_sha':source,'status':'completed','conclusion':'failure','run_attempt':1},
             'metadataBody':{'id':43,'workflow_run':{'id':42,'head_sha':source},'expired':False,
                             'size_in_bytes':16,'digest':'sha256:'+'b'*64,'name':'app-split-42'},
             'download':{'bytes':16,'sha256':'b'*64},'name':'app-split-42'}
        before=copy.deepcopy(row)
        self.assertEqual(inputs.origin_checked(row,source,'companionEvidence'),row['origin'])
        self.assertEqual(row,before)
        app=copy.deepcopy(row);app['origin']['repository']='davidpovarsky/anytype-swift'
        with self.assertRaisesRegex(ValueError,'successful App'):
            inputs.origin_checked(app,source,'appEvidence')


if __name__=='__main__':
    unittest.main()
