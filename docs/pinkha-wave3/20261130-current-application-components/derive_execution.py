import ast,pathlib
P=pathlib.Path(__file__).resolve().parent;O=P/'originals';D=P/'after/Tools/PinkhaDualEngineRuntime/hosted_application_components'
def node(raw,name):
 t=ast.parse(raw);n=next(n for n in t.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name==name)
 return ''.join(raw.splitlines(True)[n.lineno-1:n.end_lineno])
old=(O/'Tools/PinkhaCurrentProductEditor/hosted_editor_runtime.py').read_text()
header='''"""Original bounded owners and simulator methods in a new explicit component route."""
from __future__ import annotations
import copy, hashlib, json, os, plistlib, re, shutil, time
from pathlib import Path
from types import SimpleNamespace
from context import require, physical, stable, write, MIB, GIB, FLOOR, RESERVE, PROTECTED, DEVELOPER, mac_memory
'''
s=header+'\n\n'.join(node(old,n) for n in ['DescriptorShared','reference','HostedBudget','HostedCommands','clone_current_products','qualify_fixture'])+'\n'
s=s.replace('self.policy["maximumCommandsPerJob"] == 128','self.policy["maximumCommandsPerJob"] == 256')
s=s.replace('if argv == ["xcodebuild", "-version"] or argv == ["swift", "--version"]:', 'if argv in (["xcodebuild", "-version"], ["swift", "--version"], ["xcodebuild", "-help"]):')
s=s.replace('require(wanted == [self.selection["preparationSelector"]] or wanted == self.selection["selectors"],\n                    "Exact original preparation or four editor methods required")', 'require(wanted == self.selection["invocationSelectors"],\n                    "Only this exact original component lane may enumerate or execute")')
s=s.replace('self.cwd / "evidence/lanes/editor"','self.cwd / "evidence/lanes"')
s=s.replace('len(argv) == 6 and not self.created and argv[3] == self.selection["ownedName"]', 'len(argv) == 6 and not any(v.get("ownedName") == self.selection["ownedName"] for v in self.created.values()) and argv[3] == self.selection["ownedName"]')
s=s.replace('label = "editor-created-before-first-boot"','label = self.selection["lane"] + "-created-before-first-boot"')
s=s.replace('self.created[udid].update(qualified=True, path=str(directory),','self.created[udid].update(qualified=True, path=str(directory), ownedName=argv[3],')
s=s.replace('self.selection["deviceLanguage"]','"en"').replace('self.selection["deviceLocale"]','"en_US"')
s=s.replace('"original-editor-method"','"original-component-method"')
# Two old direct runtime observations have genuine producer commands. The SDK
# build is joined to the actual compiled App plist, never a fabricated third log.
tool=node(old,'actual_toolchain')
tool=tool[:tool.index('    selector = originals.selected(')]
tool+='    return inventory, observed\n'
s+='\n'+tool+'\n'
(D/'execution.py').write_text(s)
context=(D/'context.py').read_text();original_context=(O/'Tools/PinkhaCurrentProductEditor/hosted_editor_context.py').read_text()
if '\ndef mac_memory(' not in context:
 (D/'context.py').write_text(context+'\n\n'+node(original_context,'mac_memory')+'\n')
print('Source-only execution derivation; no candidate imports.')
