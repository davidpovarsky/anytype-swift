"""Preserving source derivation for the distinct genuine NativeUI family."""
from pathlib import Path
P=Path(__file__).resolve().parent
D=P/'after/Tools/PinkhaDualEngineRuntime/hosted_application_components'
text=(D/'materialize.py').read_text().split('\ndef materialize(request, controls, fixture, root, owner):',1)[0]
def replace(old,new):
 global text
 assert text.count(old)==1,old[:100]
 text=text.replace(old,new,1)
replace('Finite original App evidence/products materialization for the hosted editor.','Finite original NativeUI evidence/products materialization for current components.')
replace('Only reviewed exact members of the two genuine App artifacts are retained.','Only reviewed exact members of the two genuine NativeUI artifacts are retained.')
replace('ROLE_CAPS = {"appEvidence": 512 * MIB, "appProducts": 2 * GIB + 32 * MIB, "previousWindow": 2 * MIB}',
        'ROLE_CAPS = {"nativeUIEvidence": 512 * MIB, "nativeUIProducts": 2 * GIB + 32 * MIB}')
replace('role in ("appEvidence", "appProducts", "previousWindow")','role in ("nativeUIEvidence", "nativeUIProducts")')
replace('"Fixed actual current product or preceding job artifact role required"','"Exactly the two genuine current NativeUI artifact roles required"')
replace('"Qualified original successful App run required"','"Qualified original successful NativeUI control run required"')
start=text.index('    require(set(inventory) == {"app-derived", "ui-derived"}')
end=text.index('    require(set(expected) == set(known)',start)
text=text[:start]+'''    require(isinstance(inventory, dict) and 0 < len(inventory) <= 100000,
            "Complete original NativeUI inventory dictionary required")
    prefix = "native-ui/derived/Build/Products"
    require(specification["prefix"] == prefix and type(specification["rootMode"]) is int,
            "One exact separate NativeUI product family required")
    known = {prefix: {"kind": "directory", "mode": specification["rootMode"]}}
    for name, row in inventory.items():
        known[prefix + "/" + relative(name)] = row
'''+text[end:]
replace('                role = name.split("/", 1)[0]\n                owner_root = destination / prefixes[role]',
        '                owner_root = destination / prefix')
start=text.index('    products = {}\n    for role, prefix in prefixes.items():')
text=text[:start]+'''    root = physical(destination / prefix, True)
    require(owner.inventory(root) == inventory and stat.S_IMODE(root.stat().st_mode) == specification["rootMode"],
            "Complete original NativeUI product inventory/root mode differs")
    return root
'''
append=(P/'native_materializer_body.txt').read_text()
(D/'current_native_ui_materialize.py').write_text(text+append)
print('NATIVE_UI_SOURCE_DERIVED_NOT_IMPORTED',len((text+append).encode()))
