"""Bind the unchanged native signing profiles to the actual original application SDK."""
import hashlib,json,subprocess
from pathlib import Path
from hosted_native_simulator_signing import regular_file,read_profiles,digest
from pbx_source import require
PIN=Path(__file__).with_name('application-native-simulator-source-fresh05.json')
SOURCE='f34d0ffecf613c1219ac5bab00ae2bde2ca03507'
REVISION='50b69740252c519d46a46ec0e766b17cf25c8064'
def bound_file(path,boundary,expected):
    raw=regular_file(path,boundary)
    require({'bytes':len(raw),'sha256':digest(raw)}==expected,'Original application native source bytes differ')
    return raw
def source_identity(root,contract):
    root=Path(root)
    require(root.is_absolute() and root.resolve(strict=True)==root,'Aliased application native source root')
    record=json.loads(regular_file(PIN,PIN.parent))
    require(record['schema']=='otzaria.application-native-simulator-source/1'
            and record['source_sha']==SOURCE and record['revision']==REVISION
            and record['legacy_profile_sha256']=='cc3146e24bfd3d8a5e049443c8533607d388ca5149f8ddf1d74912e30fd3f421'
            and contract==read_profiles(),'Unreviewed application/native profile binding')
    require(subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()==SOURCE,
            'Original application native source revision differs')
    for name,expected in record['source_files'].items():
        raw=bound_file(root/name,root,expected)
        require(raw==subprocess.check_output(['git','--no-replace-objects','-C',str(root),'show',SOURCE+':'+name]),
                'Application preparation source is not its original Git blob')
    for name,expected in contract['source_files'].items():
        bound_file(root/name,root,expected)
    before=json.loads(bound_file(Path(record['compiled_source_observation']['path']),root,
                                 record['compiled_source_observation']['identity']))
    source=before['assistant_dependency_source'];app=source['application_sdk']
    require(before['head_sha']==SOURCE and source['hanlin_source']==REVISION
            and app['mode']=='application-v1'
            and app['sourceContractSHA256']==record['source_contract_sha256'],
            'Native sealing is not bound to the actual compiled application source')
    sdk=root/'Dependencies/Hanlin'
    require(sdk.is_dir() and not sdk.is_symlink() and sdk.resolve(strict=True)==sdk
            and subprocess.check_output(['git','-C',str(sdk),'rev-parse','HEAD'],text=True).strip()==REVISION,
            'Application SDK repository identity differs')
    for name,expected in record['sdk_files'].items():
        raw=bound_file(sdk/name,root,expected)
        require(raw==subprocess.check_output(['git','--no-replace-objects','-C',str(sdk),'show',REVISION+':'+name]),
                'Native catalog/package is not its original SDK Git blob')
    installed_raw=bound_file(sdk/'.hanlin-sdk/installation.json',root,record['installation'])
    native_raw=bound_file(sdk/'.hanlin-sdk/native-artifacts-installed.json',root,record['native_installation'])
    installed,native=json.loads(installed_raw),json.loads(native_raw)
    require(digest(installed_raw)==app['originalInstallationSHA256']
            and digest(native_raw)==app['originalNativeInstallationSHA256']
            and installed['revision']==REVISION and installed['state']=='installed'
            and installed['products']==app['products']
            and installed['hostRelativePath']=='Dependencies/Hanlin'
            and installed['repository']=='https://github.com/davidpovarsky/hanlin-ai.git'
            and native['paths']==source['nativeInputs']['paths']
            and native['preparedSourceSHA256']==source['nativeInputs']['preparedSourceSHA256']
            and native['releaseTag']==source['nativeInputs']['releaseTag'],
            'Actual application or native installation differs from compiler provenance')
    generated=regular_file(sdk/'Package.swift',root)
    require(digest(generated)==installed['generatedSHA256']['Package.swift']==record['generated_package_sha256'],
            'Actual generated application package differs')
    catalog_raw=regular_file(sdk/'docs/native-artifacts.json',root);catalog=json.loads(catalog_raw)
    require(digest(catalog_raw)==source['nativeInputs']['catalogSHA256']==record['catalog_sha256']
            and catalog['state']=='published' and catalog['releaseTag']==native['releaseTag'],
            'Original published native catalog differs')
    python=[a for a in catalog['artifacts'] if a['target']=='Python']
    require(len(python)==1 and python[0]==record['python_artifact']
            and native['paths'][python[0]['installPath']]==python[0]['checksum']
            and any(v['variant']=='simulator'
                    and v['binarySHA256']==contract['profiles']['Python.framework']['files']['Python']['sha256']
                    for v in python[0]['libraries']),
            'Published Python artifact is not the exact original native profile')
    package_raw=regular_file(sdk/contract['prepared_package_path'],root)
    package={'bytes':len(package_raw),'sha256':digest(package_raw),
             'git_blob':hashlib.sha1(b'blob '+str(len(package_raw)).encode()+b'\0'+package_raw).hexdigest()}
    require(package==contract['prepared_package'],'Original IOSSystemLite package differs')
    declarations={**contract['profiles'],**contract['preserved_profiles']}
    for framework in sorted(set(declarations)-{'Python.framework'}):
        item=declarations[framework];name=item['executable'];artifact=item['artifact']
        declaration=('.binaryTarget(name: "'+name+'", url: "'+artifact['url']+'", checksum: "'+artifact['checksum']+'")').encode()
        require(package_raw.count(declaration)==1 and name in installed['binaryTargets'],
                'Original native binary target declaration differs')
    return {'source_kind':'ORIGINAL_APPLICATION_INSTALLATION_WITH_IDENTICAL_NATIVE_BINARY_PROFILES',
            'application_revision':REVISION,'native_binary_profile_revision':contract['source_revision'],
            'source_sha':SOURCE,'application_source_contract_sha256':record['source_contract_sha256'],
            'application_installation':record['installation'],'native_installation':record['native_installation'],
            'native_catalog_sha256':record['catalog_sha256'],'prepared_package':package,
            'legacy_profile_sha256':record['legacy_profile_sha256'],
            'original_compiler_source_observation':record['compiled_source_observation'],
            'source_guard_manifest_sha256':digest(PIN.read_bytes()),
            'original_seal_algorithm_and_profiles_unchanged':True}
