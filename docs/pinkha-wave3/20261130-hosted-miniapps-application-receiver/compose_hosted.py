from pathlib import Path
r=Path('receiver-application-prepared1');base=r/'before/Tools/PinkhaHostedMiniApps';after=r/'after/Tools/PinkhaHostedMiniApps'
def compose(name,ops):
 s=(base/name).read_text()
 for old,new in ops:
  assert s.count(old)==1,(name,old[:100]);s=s.replace(old,new,1)
 (after/name).write_text(s)
 print(name,len(s.encode()),len(ops))
compose('hosted_context.py',[
('    rows = value["controlFiles"]\n','''    source_mode = value["productContract"]["app"].get("sourceMode", "packages-v1")
    reuse_mode = value["productContract"]["companion"].get("lifetimeAcceptanceMode", "current-five-v1")
    require(source_mode in ("packages-v1", "application-v1")
            and value.get("sourceMode", "packages-v1") == source_mode
            and reuse_mode in ("current-five-v1", "reused-unmodified-five-v1"),
            "Explicit original Application/packages and focused receipt modes required")
    if source_mode == "application-v1":
        app = value["productContract"]["app"]
        require(reuse_mode == "reused-unmodified-five-v1"
                and isinstance(app.get("application"), dict)
                and isinstance(app["application"].get("inputSpecification"), dict)
                and isinstance(app["application"].get("sourceContract"), dict)
                and isinstance(app["application"].get("sourceWitnesses"), dict)
                and isinstance(value["productContract"].get("sourceCompatibilityProof"), dict)
                and isinstance(value["productContract"].get("compatibilityPrimarySources"), dict)
                and len(value["productContract"]["compatibilityPrimarySources"]) == 2
                and all(isinstance(row, dict) for row in value["productContract"]["compatibilityPrimarySources"].values())
                and (value["productContract"]["sdk"]["applicationRevision"] !=
                     "31e2b2e15ed7498cf9555235290abed8d5cb616f" or
                     isinstance(value["productContract"].get("sourceCompatibilityInstallerFollower"), dict)),
                "Full actual Application graph/source and explicit companion compatibility are unbound")
    rows = value["controlFiles"]
'''),
('    require(isinstance(rows, dict) and set(rows) == required_controls,\n','''    extra = {}
    if source_mode == "application-v1":
        extra.update(application=PREFIX + "/application_product_admission.py",
                     applicationStageCustody=PREFIX + "/application_stage_custody.py")
    if reuse_mode == "reused-unmodified-five-v1":
        extra["reusedFive"] = PREFIX + "/companion_reuse_admission.py"
    source_admissions = value["productContract"]["controls"].get("sourceAdmissions", {})
    require(set(source_admissions) == set(extra)
            and all(source_admissions[key]["repositoryPath"] == path for key, path in extra.items()),
            "Exact new transitive admission sources must be explicit")
    required_controls.update(extra.values())
    require(isinstance(rows, dict) and set(rows) == required_controls,
''')])
compose('hosted_inputs.py',[
('    archive_files, copies, catalog, providers = {}, {}, {}, {}\n','''    source_mode = request["productContract"]["app"].get("sourceMode", "packages-v1")
    require(source_mode in ("packages-v1", "application-v1"), "Explicit original product source mode required")
    archive_files, copies, catalog, providers = {}, {}, {}, {}
'''),
('''        expected_name = ("pinkha-current-native-evidence-" if role == "appEvidence"
                         else "pinkha-current-native-products-") + str(origin["runID"]) + "-" + str(origin["attempt"])
''','''        if source_mode == "application-v1":
            prefix = "pinkha-application-evidence-" if role == "appEvidence" else "pinkha-application-products-"
        else:
            prefix = "pinkha-current-native-evidence-" if role == "appEvidence" else "pinkha-current-native-products-"
        expected_name = prefix + str(origin["runID"]) + "-" + str(origin["attempt"])
'''),
('    control_rows += [(contract["controls"]["helpers"], key) for key in contract["controls"]["helpers"]]\n',
 '''    control_rows += [(contract["controls"]["helpers"], key) for key in contract["controls"]["helpers"]]
    control_rows += [(contract["controls"]["sourceAdmissions"], key)
                     for key in contract["controls"].get("sourceAdmissions", {})]
''')])
for name in ('run_hosted_mounted.py','run_hosted_files.py'):
 compose(name,[
 ('        source_controls.update({"helper:" + name: row for name, row in contract["controls"]["helpers"].items()})\n',
 '''        source_controls.update({"helper:" + name: row for name, row in contract["controls"]["helpers"].items()})
        source_controls.update({"source-admission:" + name: row
                                for name, row in contract["controls"].get("sourceAdmissions", {}).items()})
'''),
 ('''        require(sha(raw(fixture_source / "Tools/Hanlin/source.json")) == gate.SDK_SOURCE_SHA,
                "Runtime-boundary source pin differs from the actual compiled import")
''','''        gate.verify_fixture_source(admitted, fixture_source)
''')])
