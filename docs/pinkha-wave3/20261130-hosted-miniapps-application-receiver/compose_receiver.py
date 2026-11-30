from pathlib import Path
import hashlib
root=Path('receiver-application-prepared1')
base=root/'before/Tools/PinkhaHostedMiniApps';after=root/'after/Tools/PinkhaHostedMiniApps'
app_sha=hashlib.sha256((after/'application_product_admission.py').read_bytes()).hexdigest()
reuse_sha=hashlib.sha256((after/'companion_reuse_admission.py').read_bytes()).hexdigest()
for filename in ('current_mounted_admission.py','current_file_isolation_admission.py'):
 s=(base/filename).read_text()
 def rep(old,new):
  global s
  assert s.count(old)==1,(filename,old[:120]);s=s.replace(old,new,1)
 rep('STAT_FIELDS = (',f'APPLICATION_ADMISSION_SHA = "{app_sha}"\nCOMPANION_REUSE_SHA = "{reuse_sha}"\nSTAT_FIELDS = (')
 start=s.index('    require(receipt["status"] == APP_STATUS',s.index('def admit('))
 end=s.index('    app_origin = ',start)
 old=s[start:end]
 prefix='''    source_mode = contract["app"].get("sourceMode", "packages-v1")
    require(source_mode in ("packages-v1", "application-v1"), "Explicit admitted SDK source mode required")
    reuse_mode = contract["companion"].get("lifetimeAcceptanceMode", "current-five-v1")
    require(reuse_mode in ("current-five-v1", "reused-unmodified-five-v1"), "Explicit focused acceptance origin required")
    extra = set()
    if source_mode == "application-v1":
        extra.update(("application", "applicationStageCustody"))
    if reuse_mode == "reused-unmodified-five-v1":
        extra.add("reusedFive")
    require(set(contract["controls"].get("sourceAdmissions", {})) == extra,
            "Exact transitive source-admission controls required")
    application = application_state = None
    if source_mode == "application-v1":
        application = load_control(contract["controls"]["sourceAdmissions"]["application"],
            APPLICATION_ADMISSION_SHA, "current_original_application_admission", pulse)
        application_state = application.begin(custody, contract, receipt, pulse, globals())
    else:
'''
 rep(old,prefix+''.join('    '+line if line.strip() else line for line in old.splitlines(True)))
 start=s.index('    labels = [row["name"]',s.index('def admit('))
 end=s.index('    modules = ',start)
 old=s[start:end]
 new='''    if source_mode == "application-v1":
        application.original_commands(custody, receipt, contract["app"], application_state, globals())
        before, effective, resolution = application.sources_and_graph(custody, contract, receipt,
                                                                       application_state, globals())
    else:
'''+''.join('    '+line if line.strip() else line for line in old.splitlines(True))
 rep(old,new)
 rep('    imported, sdk = sdk_materialization(custody, receipt, contract, command_root)\n',
 '''    if source_mode == "application-v1":
        imported, sdk = application.sdk_inputs(custody, contract, receipt, application_state, globals())
    else:
        imported, sdk = sdk_materialization(custody, receipt, contract, command_root)
''')
 rep('    approved, repository_join, fixture, history, executed_spec = companion_repository_selection(custody, cfg, binding)\n',
 '''    reuse = None
    if cfg.get("lifetimeAcceptanceMode", "current-five-v1") == "reused-unmodified-five-v1":
        reuse = load_control(contract["controls"]["sourceAdmissions"]["reusedFive"],
            COMPANION_REUSE_SHA, "current_original_five_reuse_admission", custody.pulse)
        approved, repository_join, fixture, history, executed_spec = reuse.repository_selection(custody, cfg, binding)
    else:
        approved, repository_join, fixture, history, executed_spec = companion_repository_selection(custody, cfg, binding)
''')
 rep('Actual paired control input is not the activatedc12d family specification',
     'Actual paired control input is not its exact approved ready-only specification successor')
 start=s.index('    require(focused["status"] == "PASS_CURRENT_FIVE_LIFETIME_METHODS"',s.index('def companion('))
 end=s.index('    require(cfg["archive"]',start)
 old=s[start:end]
 rep(old,'''    focused_proof = None
    if reuse is not None:
        focused_proof = reuse.focused_acceptance(custody, cfg, binding, sdk, approved, before, after, focused)
    else:
'''+''.join('    '+line if line.strip() else line for line in old.splitlines(True)))
 rep('    return {"app": app, "inventory": complete, "manifest": manifest,\n',
 '''    return {"app": app, "inventory": complete, "manifest": manifest,
        "sourceBefore": before, "sourceAfter": after, "binding": binding,
''')
 rep('            "historicalFixtureFailure": history,\n',
 '''            "historicalFixtureFailure": history,
            "focusedAcceptance": focused_proof,
''')
 rep('    producer = companion(custody, contract, imported, owner)\n',
 '''    producer = companion(custody, contract, imported, owner)
    compatibility = None
    if source_mode == "application-v1":
        compatibility = application.source_compatibility(custody, contract, receipt, application_state,
                                                         producer, globals())
''')
 rep('        "moduleTrees": modules["moduleTrees"], "main56": resolution,\n',
 '''        "moduleTrees": modules["moduleTrees"], "sourceMode": source_mode,
        **({"applicationResolution": resolution, "sourceCompatibility": compatibility}
           if source_mode == "application-v1" else {"main56": resolution}),
''')
 newdef='''def verify_fixture_source(admitted, source_root):
    """Bind the original runtime fixtures to their exact admitted SDK source mode."""
    contract, custody = admitted["contract"], admitted["custody"]
    source_root = physical(source_root, directory=True)
    historical = source_root / "Tools/Hanlin/source.json"
    require(digest(stable_read(historical, {"bytes": historical.stat().st_size, "sha256": SDK_SOURCE_SHA},
                               custody.pulse, MIB)) == SDK_SOURCE_SHA,
            "Original packages source declaration changed")
    if contract["app"].get("sourceMode", "packages-v1") == "application-v1":
        reference = contract["app"]["application"]["sourceContract"]
        expected = custody.read(reference, 4 * MIB)
        candidate = source_root / "Tools/Hanlin/application-source.json"
        require(stable_read(candidate, {"bytes": len(expected), "sha256": digest(expected)},
                            custody.pulse, 4 * MIB) == expected,
                "Runtime fixture checkout does not carry the actual compiled Application contract")


'''
 rep('def admit(contract_path, expected_sha, pulse):',newdef+'def admit(contract_path, expected_sha, pulse):')
 (after/filename).write_text(s)
 print(filename,len(s.encode()))
