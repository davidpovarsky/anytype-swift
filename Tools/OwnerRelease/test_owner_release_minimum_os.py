"""New minimum-OS checks using synthetic Mach-O fixtures, never signed product acceptance."""
import copy
import importlib.util
from pathlib import Path
import plistlib
import struct
import sys
import tempfile
import unittest

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
_spec=importlib.util.spec_from_file_location("release_minos_contracts",HERE/"release_contracts.py")
K=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(K)

def command_string(command,value):
    raw=value.encode()+b"\0";header=12 if command==0x8000001c else 24
    size=(header+len(raw)+7)//8*8
    prefix=struct.pack("<3I",command,size,header)
    if header==24: prefix+=struct.pack("<3I",0,0,0)
    return prefix+raw+b"\0"*(size-header-len(raw))

def binary(minimum,kind=2,dependencies=(),rpaths=()):
    commands=[struct.pack("<6I",0x32,24,2,K.os_version(minimum),K.os_version("27.0"),0),
              struct.pack("<2I",0x1b,24)+bytes(range(16))]
    commands.extend(command_string(0x8000001c,x) for x in rpaths)
    commands.extend(command_string(command,name) for command,name in dependencies)
    payload=b"".join(commands);offset=32+len(payload)+16
    payload+=struct.pack("<4I",0x1d,16,offset,16)
    return b"\xcf\xfa\xed\xfe"+struct.pack("<7I",0x0100000c,0,kind,len(commands)+1,len(payload),0,0)+payload+b"0"*16

def application(root,shared_minimum="18.4",share_consumes=False):
    app=root/"Fixture.app";app.mkdir();identities={};files={}
    for target in K.TARGETS:
        rel=K.BUNDLE_PATHS[target];directory=app if rel=="." else app/rel
        directory.mkdir(parents=True,exist_ok=True);executable=directory/target
        dependencies=[];rpaths=[]
        if target=="Anytype":
            dependencies=[(0xc,"@rpath/Shared.framework/Shared")];rpaths=["@executable_path/Frameworks"]
        if target=="AnytypeShareExtension" and share_consumes:
            dependencies=[(0xc,"@rpath/Shared.framework/Shared")];rpaths=["@executable_path/../../Frameworks"]
        executable.write_bytes(binary(K.DEPLOYMENT_TARGETS[target],dependencies=dependencies,rpaths=rpaths))
        identities[target]={"path":str(directory),"executable":str(executable),
                            "info":{"MinimumOSVersion":K.DEPLOYMENT_TARGETS[target]}}
    shared=app/"Frameworks/Shared.framework/Shared";shared.parent.mkdir(parents=True)
    shared.write_bytes(binary(shared_minimum,kind=6))
    return app,identities

def inventory(app):
    return K.code_inventory(app,K.DEFAULT_LIMITS)

class ReleaseMinimumOSTests(unittest.TestCase):
    def test_actual_load_commands_are_parsed_and_malformed_name_is_refused(self):
        with tempfile.TemporaryDirectory(dir=HERE) as d:
            p=Path(d)/"Fixture";raw=binary("18.4",dependencies=[(0x80000018,"@rpath/Shared.framework/Shared")],
                                         rpaths=["@executable_path/Frameworks"])
            p.write_bytes(raw);row=K.macho(p)[0]
            self.assertEqual(row["minimumOS"],K.os_version("18.4"))
            self.assertEqual(row["dependencies"],[{"path":"@rpath/Shared.framework/Shared",
                "command":0x80000018,"weak":True}])
            self.assertEqual(row["rpaths"],["@executable_path/Frameworks"])
            bad=bytearray(raw);offset=32
            while struct.unpack_from("<I",bad,offset)[0]!=0x80000018:
                offset+=struct.unpack_from("<I",bad,offset+4)[0]
            struct.pack_into("<I",bad,offset+8,8);p.write_bytes(bad)
            with self.assertRaisesRegex(ValueError,"string offset"): K.macho(p)

    def test_main_only_native_framework_does_not_raise_extension_support(self):
        with tempfile.TemporaryDirectory(dir=HERE) as d:
            app,ids=application(Path(d));proof=K.binary_minimum_os_check(app,ids,inventory(app))
            self.assertTrue(proof["allEmbeddedBinariesAccounted"])
            self.assertIn("Frameworks/Shared.framework/Shared",proof["targets"]["Anytype"]["binaries"])
            self.assertNotIn("Frameworks/Shared.framework/Shared",proof["targets"]["AnytypeShareExtension"]["binaries"])
            self.assertEqual(proof["targets"]["AnytypeShareExtension"]["minimumOSVersion"],"17.0")
            self.assertFalse(proof["staticArchiveMemberCompatibilityClaimed"])

    def test_shared_framework_checks_its_real_extension_consumer(self):
        with tempfile.TemporaryDirectory(dir=HERE) as d:
            app,ids=application(Path(d),share_consumes=True)
            with self.assertRaisesRegex(ValueError,"AnytypeShareExtension -> Frameworks/Shared"):
                K.binary_minimum_os_check(app,ids,inventory(app))
            (app/"Frameworks/Shared.framework/Shared").write_bytes(binary("17.0",kind=6))
            proof=K.binary_minimum_os_check(app,ids,inventory(app))
            self.assertIn("Frameworks/Shared.framework/Shared",
                          proof["targets"]["AnytypeShareExtension"]["binaries"])
            ids["AnytypeWidgetExtension"]["info"]["MinimumOSVersion"]="27.0"
            with self.assertRaisesRegex(ValueError,"Target declaration changed"):
                K.binary_minimum_os_check(app,ids,inventory(app))

    def test_unproven_code_missing_link_and_escape_refuse_before_acceptance(self):
        with tempfile.TemporaryDirectory(dir=HERE) as d:
            app,ids=application(Path(d));original=app/"Anytype"
            orphan=app/"Frameworks/Orphan.dylib";orphan.write_bytes(binary("17.0",kind=6))
            with self.assertRaisesRegex(ValueError,"no proven executable consumer"):
                K.binary_minimum_os_check(app,ids,inventory(app))
            orphan.unlink()
            original.write_bytes(binary("27.0",dependencies=[(0x80000018,"@rpath/Missing.dylib")],
                                        rpaths=["@executable_path/Frameworks"]))
            with self.assertRaisesRegex(ValueError,"Missing embedded dependency"):
                K.binary_minimum_os_check(app,ids,inventory(app))
            original.write_bytes(binary("27.0",dependencies=[(0xc,"@loader_path/../../outside.dylib")]))
            with self.assertRaisesRegex(ValueError,"escapes the application"):
                K.binary_minimum_os_check(app,ids,inventory(app))

    def test_transitive_shared_dependency_uses_extension_minimum(self):
        with tempfile.TemporaryDirectory(dir=HERE) as d:
            app,ids=application(Path(d),shared_minimum="17.0",share_consumes=True)
            shared=app/"Frameworks/Shared.framework/Shared"
            shared.write_bytes(binary("17.0",kind=6,dependencies=[(0xc,"@loader_path/../Leaf.dylib")]))
            leaf=app/"Frameworks/Leaf.dylib";leaf.write_bytes(binary("18.4",kind=6))
            with self.assertRaisesRegex(ValueError,"AnytypeShareExtension -> Frameworks/Leaf"):
                K.binary_minimum_os_check(app,ids,inventory(app))
            leaf.write_bytes(binary("17.0",kind=6))
            proof=K.binary_minimum_os_check(app,ids,inventory(app))
            self.assertIn("Frameworks/Leaf.dylib",proof["targets"]["AnytypeShareExtension"]["binaries"])

if __name__=="__main__":
    unittest.main()
