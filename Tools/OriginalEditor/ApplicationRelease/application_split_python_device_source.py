"""Bind the original Python device profile to the actual installed SDK50b source."""
import json
from pathlib import Path
from hosted_native_simulator_signing import regular_file,read_profiles,digest
from application_split_native_source_identity import source_identity as application_identity
from pbx_source import require
def source_identity(root,contract):
    root=Path(root)
    from application_split_python_device_export import read_profile
    require(contract==read_profile(root),'Original Python device profile was retargeted')
    identity=application_identity(root,read_profiles())
    sdk=root/'Dependencies/Hanlin'
    catalog_raw=regular_file(sdk/'docs/native-artifacts.json',root)
    catalog=json.loads(catalog_raw)
    require(digest(catalog_raw)==identity['native_catalog_sha256']
            and catalog['state']=='published','Original published Python device catalog differs')
    selected=[row for row in catalog['artifacts'] if row['target']=='Python']
    require(len(selected)==1,'Ambiguous original Python device artifact')
    artifact=selected[0]
    native=json.loads(regular_file(sdk/'.hanlin-sdk/native-artifacts-installed.json',root))
    require(native['paths'][artifact['installPath']]==artifact['checksum']
            and native['releaseTag']==catalog['releaseTag'],
            'Original Python device artifact was not actually installed')
    device=[row for row in artifact['libraries'] if row['platform']=='ios' and row.get('variant') is None]
    require(device==[{'architectures':['arm64'],'binary':'ios-arm64/Python.framework/Python',
        'binarySHA256':contract['profile']['files']['Python']['sha256'],
        'identifier':'ios-arm64','platform':'ios','variant':None}],
        'Original Python device member differs from the canonical source declaration')
    path=sdk/contract['prepared_framework_path']
    require(path.is_dir() and not path.is_symlink() and path.resolve(strict=True)==path,
            'Prepared original Python device path is aliased')
    from application_split_python_device_export import observe_original
    metadata,files,selection=observe_original(path,contract['profile'])
    expected={name:row['sha256'] for name,row in contract['profile']['files'].items()}
    require({name:digest(raw) for name,raw in files.items()}==expected and len(files)==287,
            'Actual prepared Python device membership or bytes differ')
    return {**identity,'prepared_framework_path':contract['prepared_framework_path'],
        'matched_prepared_source_files':len(files),
        'actual_prepared_directory_modes':{name:row['mode'] for name,row in metadata.items() if row['kind']=='directory'},
        'upstream_zip_directory_modes_presumed':False,
        'selected_original_signature':selection['proof']['original_selected_signature'],
        'device_archive':{**{key:artifact[key] for key in ['bytes','checksum','url']},
            'catalog_source':catalog['sourceCommit']},
        'native_profile_device_archive':contract['artifact'],
        'archive_identity_transferred':False,
        'qualification_scope':'ALL_287_ORIGINAL_DEVICE_FRAMEWORK_FILES_AND_ORIGINAL_SELECTED_ARM64_BYTES',
        'sdk_accepted':False}
