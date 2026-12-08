"""Closed source admission for two exact original simulator framework exports."""
import hashlib,json,subprocess
from pathlib import Path
from hosted_native_simulator_signing import regular_file,read_profiles as legacy_profiles
from application_split_native_source_identity import source_identity as application_identity
from pbx_source import require
SOURCE='917570b6e00a86235f62261ea31e4f0277f0a42d'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def source_identity(root,contract,products):
    root,products=Path(root),Path(products)
    derived=products.parents[2]
    require(products.resolve(strict=True)==products and products.name.endswith('-iphonesimulator')
            and products.parent.name=='Products' and products.parent.parent.name=='Build'
            and derived.parent.parent==root/'build','Unowned additional native compiler products')
    require(contract['source_revision']==SOURCE
            and set(contract['profiles'])=={'TNSWidgets.framework','llama.framework'}
            and contract['schema']=='otzaria.pinned-additional-native-simulator-export-seals/1',
            'Unknown additional native seal profile')
    identity=application_identity(root,legacy_profiles())
    lock_path=root/'Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
    lock_raw=regular_file(lock_path,root);lock=json.loads(lock_raw)
    require(digest(lock_raw)==contract['original_lock_sha256'] and len(lock['pins'])==79,
            'Original native framework dependency lock differs')
    proofs={}
    for name,profile in contract['profiles'].items():
        source=profile['original_source'];kind=source['kind']
        if kind=='ORIGINAL_HANLIN_PUBLISHED_NATIVE_ARTIFACT':
            sdk=root/'Dependencies/Hanlin'
            catalog_raw=regular_file(sdk/'docs/native-artifacts.json',root);catalog=json.loads(catalog_raw)
            require(digest(catalog_raw)==identity['native_catalog_sha256']==source['catalog_sha256'],
                    'Additional original native catalog differs')
            rows=[a for a in catalog['artifacts'] if a['target']==source['target']]
            require(len(rows)==1 and rows[0]==source['artifact'],
                    'Original additional native artifact identity differs')
            source_root=sdk/source['relative_path']
            require(any(a.get('variant')=='simulator'
                        and a['binarySHA256']==profile['files'][profile['executable']]['sha256']
                        for a in rows[0]['libraries']),
                    'Original native binary is not the canonical simulator slice')
        elif kind=='ORIGINAL_LOCKED_PACKAGE_LOCAL_BINARY_TARGET':
            pin=[a for a in lock['pins'] if a['identity']==source['package_identity']]
            require(len(pin)==1 and pin[0]['state']['revision']==source['revision']
                    and pin[0]['location']==source['repository'],'Original local binary package pin differs')
            checkout=derived/'SourcePackages/checkouts'/source['checkout_name']
            require(checkout.resolve(strict=True)==checkout
                    and subprocess.check_output(['git','-C',str(checkout),'rev-parse','HEAD'],text=True).strip()==source['revision'],
                    'Original local binary checkout differs')
            workspace=json.loads(regular_file(derived/'SourcePackages/workspace-state.json',root))
            matches=[a for a in workspace['object']['dependencies']
                     if a['packageRef']['identity'].lower()==source['package_identity']]
            require(len(matches)==1 and matches[0]['state']['checkoutState']['revision']==source['revision'],
                    'Actual original compiler package graph differs')
            for path,expected in source['tracked_files'].items():
                raw=regular_file(checkout/path,root)
                blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
                require({'bytes':len(raw),'sha256':digest(raw),'git_blob':blob}==expected
                        and subprocess.check_output(['git','-C',str(checkout),'rev-parse',source['revision']+':'+path],text=True).strip()==blob,
                        'Original local binary is not its locked Git blob')
            source_root=checkout/source['relative_path']
        else:raise ValueError('Unknown original native binary source')
        from application_split_additional_native_seals import observe_original
        metadata,files=observe_original(source_root,profile)
        proofs[name]={'source':str(source_root),'source_identity':source,
                      'files':profile['files'],'original_members':len(files)}
    return {'source_kind':'TWO_EXACT_ORIGINAL_NATIVE_SIMULATOR_PROFILES',
            'source_sha':SOURCE,'application':identity,'original_lock_sha256':digest(lock_raw),
            'sources':proofs,'original_nonsignature_algorithms_reused':True}
