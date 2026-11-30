"""Six new pure source boundaries; no App, original suite, Darwin or transport run.

The external pure owner must first authenticate the complete fixture-inputs map,
set the exact owned root and refuse every process/network audit event. This file
does not grant execution authority or turn synthetic tiny tar data into products.
"""
from __future__ import annotations
import ast
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import sys
import tarfile
import tempfile
import time
import types
import unittest

PREFIX = "Tools/PinkhaDualEngineRuntime/hosted_application_components"
OWNER_SHA = "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"

def identity(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "gitBlob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

class ApplicationComponentBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(os.environ["PINKHA_APPLICATION_COMPONENT_FIXTURE_ROOT"])
        assert cls.root.is_absolute() and cls.root.resolve()==cls.root and cls.root.is_dir()
        cls.inputs=cls.root/"inputs"
        cls.plan=json.loads((cls.inputs/"fixture-inputs.json").read_bytes())
        assert cls.plan["schema"]=="pinkha-application-component-pure-fixture-inputs-v1"
        for name,pin in cls.plan["files"].items():
            p=cls.inputs/name
            assert p.resolve()==p and p.is_file() and not p.is_symlink()
            assert identity(p.read_bytes())==pin
        cls.modules=[]
        def load(name,file):
            assert name not in sys.modules
            spec=importlib.util.spec_from_file_location(name,cls.inputs/file)
            module=importlib.util.module_from_spec(spec)
            sys.modules[name]=module;cls.modules.append((name,module))
            spec.loader.exec_module(module)
            return module
        cls.C=load("context","candidate/context.py")
        cls.L=load("component_source_lineage_pure_fixture","candidate/source_lineage.py")
        cls.N=load("component_native_ui_materializer_pure_fixture","candidate/current_native_ui_materialize.py")
        raw=(cls.inputs/"original/owned73bb.original.py").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==OWNER_SHA
        tree=ast.parse(raw)
        names=("require","digest","inventory")
        nodes=[next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name) for name in names]
        scope={"Path":Path,"hashlib":hashlib,"os":os,"stat":stat}
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),
                     "unchanged-original73bb-inventory", "exec"),scope)
        cls.owner=types.SimpleNamespace(inventory=scope["inventory"])
        cls.lineage_raw=(cls.inputs/"candidate/test-source-lineage.json").read_bytes()
        cls.lineage=json.loads(cls.lineage_raw)
        assert len(cls.lineage["rows"])==4
        cls.temporary=cls.root/"temporary"
        cls.temporary.mkdir(mode=0o700)

    @classmethod
    def tearDownClass(cls):
        for name,module in reversed(cls.modules):
            if sys.modules.get(name) is module:del sys.modules[name]

    def workspace(self,raw=None):
        temporary=tempfile.TemporaryDirectory(dir=self.temporary)
        self.addCleanup(temporary.cleanup)
        root=Path(temporary.name);controls=root/"controls";source=root/"source"
        line=controls/PREFIX/"test-source-lineage.json"
        line.parent.mkdir(parents=True)
        raw=self.lineage_raw if raw is None else raw
        line.write_bytes(raw)
        for name in self.lineage["rows"]:
            p=source/name;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes((self.inputs/"current-tests"/name).read_bytes())
        return root,source,self.L.TestSourceLineage(controls,{"testSourceLineage":identity(raw)},lambda _:None)

    def test_exact_four_current_sources_restore_only_in_memory(self):
        _,source,reader=self.workspace()
        methods=0
        for name,row in self.lineage["rows"].items():
            before=(source/name).read_bytes()
            restored=reader.declaration_view(source,name,row["before"]["sha256"])
            self.assertEqual(identity(restored),{k:row["before"][k] for k in ("bytes","sha256","gitBlob")})
            self.assertEqual((source/name).read_bytes(),before)
            self.assertEqual(reader.current_hash(name,row["before"]["sha256"]),row["after"]["sha256"])
            methods+=len(row["selectedMethodSpans"])
        self.assertEqual(methods,12)
        self.assertEqual(len(reader.observations),4)

    def test_changed_current_source_is_refused(self):
        _,source,reader=self.workspace()
        name,row=next(iter(self.lineage["rows"].items()))
        path=source/name;raw=path.read_bytes();path.write_bytes(raw+b"\n")
        with self.assertRaises(ValueError):reader.declaration_view(source,name,row["before"]["sha256"])

    def test_changed_selected_method_span_is_refused(self):
        data=copy.deepcopy(self.lineage)
        name,row=next(iter(data["rows"].items()))
        span=next(iter(row["selectedMethodSpans"].values()))
        span["sha256"]="0"*64
        raw=(json.dumps(data,sort_keys=True)+"\n").encode()
        _,source,reader=self.workspace(raw)
        with self.assertRaisesRegex(ValueError,"Original selected test body changed"):
            reader.declaration_view(source,name,row["before"]["sha256"])

    def native_input(self):
        artifacts={}
        for index,role in enumerate(("nativeUIEvidence","nativeUIProducts")):
            artifacts[role]={"origin":{"runID":"42","attempt":1,"artifactID":100+index}}
        artifacts["nativeUIProducts"]["members"]=[{"path":"native-ui-products.tar","directory":False}]
        source={"commit":"1"*40,"tree":"2"*40}
        return {"appSource":source,"nativeUIInputs":{"artifacts":artifacts},
          "currentNativeUI":{"schema":"pinkha-current-application-native-ui-product-input-v1","ready":True,
           "custody":{"entries":{}},"productsRoot":None,"productPrefix":"native-ui/derived/Build/Products",
           "compilerSource":copy.deepcopy(source),"controlSource":{"commit":"3"*40,"tree":"4"*40},
           "artifactOrigins":{k:copy.deepcopy(r["origin"]) for k,r in artifacts.items()}}}

    def test_native_ui_mixed_run_refuses_before_materialization(self):
        root,_,_=self.workspace();request=self.native_input()
        request["nativeUIInputs"]["artifacts"]["nativeUIProducts"]["origin"]["runID"]="43"
        with self.assertRaisesRegex(ValueError,"Two distinct NativeUI artifacts"):
            self.N.materialize_current_native_ui(request,root,root,root,None,lambda _:None,time.monotonic()+1)
        self.assertFalse((root/"current-native-ui").exists())

    def test_app_product_archive_cannot_replace_native_ui_archive(self):
        root,_,_=self.workspace();request=self.native_input()
        request["nativeUIInputs"]["artifacts"]["nativeUIProducts"]["members"][0]["path"]="app-products.tar"
        with self.assertRaisesRegex(ValueError,"one original product tar"):
            self.N.materialize_current_native_ui(request,root,root,root,None,lambda _:None,time.monotonic()+1)
        self.assertFalse((root/"current-native-ui").exists())

    def test_one_native_ui_family_keeps_original_inventory_and_modes(self):
        root,_,_=self.workspace();original=root/"tiny-original";original.mkdir(mode=0o755);original.chmod(0o755)
        (original/"Fixture.xctestrun").write_bytes(b"synthetic pure boundary only\n")
        (original/"Fixture.xctestrun").chmod(0o640)
        inventory=self.owner.inventory(original)
        archive=root/"tiny-products.tar"
        prefix="native-ui/derived/Build/Products"
        with tarfile.open(archive,"w:gz",format=tarfile.PAX_FORMAT) as output:
            output.add(original,arcname=prefix,recursive=True)
        with tarfile.open(archive,"r:gz") as source:
            members=[{"name":x.name,"kind":"directory" if x.isdir() else "file","bytes":x.size,
                      "mode":x.mode,"linkname":x.linkname,"paxHeaders":x.pax_headers} for x in source]
        self.N.configure(root,lambda _:None,time.monotonic()+5)
        actual=self.N.tar_products(archive,{"members":members,"prefix":prefix,"rootMode":0o755},
                                   root/"materialized",inventory,self.owner)
        self.assertEqual(actual,root/"materialized"/prefix)
        self.assertEqual(self.owner.inventory(actual),inventory)
        self.assertEqual(stat.S_IMODE(actual.stat().st_mode),0o755)
        self.assertEqual((actual/"Fixture.xctestrun").read_bytes(),b"synthetic pure boundary only\n")

if __name__=="__main__":unittest.main()
