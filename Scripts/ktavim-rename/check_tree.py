#!/usr/bin/env python3
"""Check tracked product sources, package layout, project graph and localization."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import plistlib
import re
import sys
import xml.etree.ElementTree as ET

from rename import ROOT, Plan, scope, archived
from swift_scan import scan, masked

# Apple SDK, Swift compiler, system modules and products of external packages.
SYSTEM = set("""
AVFoundation AVKit AppKit AudioToolbox CRT Combine CompilerPluginSupport CoreFoundation
CoreGraphics CoreImage CoreMedia CoreText CoreTransferable CoreVideo CryptoKit Darwin Dispatch
Foundation FoundationModels FoundationNetworking FoundationXML Glibc ImageIO Intents
LocalAuthentication MediaPlayer MetricKit MobileCoreServices NaturalLanguage Network
NotificationCenter OSLog ObjectiveC Observation PDFKit PackageDescription PhotosUI QuickLook
SafariServices Security Social StoreKit Swift SwiftUI Testing TipKit UIKit UniformTypeIdentifiers
UserNotifications VisionKit WidgetKit XCTest _PhotosUI_SwiftUI dnssd os AppIntents
""".split())
EXTERNAL = set("""
AI_Hanlin AmplitudeSwift AnyCryptoSwift AsyncAlgorithms Cache Collections ConfettiSwiftUI Crypto
DeviceKit Factory FirebaseCore FirebaseMessaging FloatingPanel Highlightr Kingfisher Logging Markdown
OrderedCollections Pulse PulseProxy PulseUI QRCode Sentry SharedSettingsKit ShimmerSwift
SwiftCompilerPlugin SwiftEntryKit SwiftProtobuf SwiftStreamingMarkdown SwiftSyntax SwiftSyntaxMacros
SwiftSyntaxMacrosTestSupport WrappingHStack ZIPFoundation TorahInspectorCore TorahInspectorUI
OtzariaSharedCorpus OtzariaSharedZayit MiniAppsConsumerPlanner
HanlinAgentActivityCore HanlinAgentCore HanlinChatCore HanlinChatUI HanlinExternalBridge
HanlinExternalBridgeUI HanlinHostContracts HanlinMiniAppsBridge HanlinMiniAppsPicker
HanlinPersistenceAdapters HanlinPlatformContracts HanlinPresentationKit HanlinScriptUI HanlinTorahTools
""".split())
HARNESS = set("""
OriginalFileDownloadValidation OriginalItemProviderFileValidation OriginalMediaCacheHeatingComponent
OriginalPendingShareValidation OriginalQuickCaptureMoveValidation OriginalQuickCaptureStorageValidation
OriginalServerConfigurationValidation OriginalSpaceFileUploadValidation OriginalSpaceRecencyComponent
OriginalVideoPreviewComponent PinkhaAnyOriginalEditor PinkhaFootnoteGlyphComponent
""".split())


def openstep(s):
    """OpenStep ASCII property list grammar used by Xcode."""
    pattern = re.compile(r'\s+|//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|[{}()=;,]|[\w./$+:<>-]+', re.S)
    tokens = []
    i = 0
    while i < len(s):
        m = pattern.match(s, i)
        if not m:
            raise ValueError(f'bad token at {s[i:i+35]!r}')
        t = m[0]
        if not t.isspace() and not t.startswith(('//', '/*')):
            tokens.append(t)
        i = m.end()
    tokens.reverse()

    def take(t):
        if not tokens or tokens.pop() != t:
            raise ValueError(f'expected {t}')

    def value():
        t = tokens.pop()
        if t == '{':
            result = {}
            while tokens[-1] != '}':
                k = value()
                take('=')
                result[k] = value()
                take(';')
            take('}')
            return result
        if t == '(':
            items = []
            while tokens[-1] != ')':
                items.append(value())
                if tokens[-1] != ')':
                    take(',')
            take(')')
            return items
        if t in '})=;,':
            raise ValueError('unexpected ' + t)
        return t[1:-1].replace(r'\"', '"') if t.startswith('"') else t
    result = value()
    if tokens or not isinstance(result, dict):
        raise ValueError('invalid project')
    return result


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate JSON key')
    return result


def calls(s, code, pattern):
    for m in re.finditer(pattern + r'\s*\(', code):
        level = 1
        for token in re.finditer('[()]', code[m.end():]):
            level += 1 if token[0] == '(' else -1
            if not level:
                yield m[1], s[m.end():m.end()+token.start()]
                break
        else:
            raise ValueError(f'unclosed call {m[0]}')


class Checks:
    def __init__(self, root):
        self.root = root
        self.errors = []
        self.dependencies = set()
        self.modules = set()
        self.tables = defaultdict(set)
        self.loc = set()
        self.namespaces = set()
        self.imports = {}
        self.counts = Counter()
        self.sources = {}
        self.products = set()
        self.references = []
        self.projects = {}
        self.schemes = []

    def exists(self, ref, path, directory=False):
        self.counts['paths'] += 1
        if (path.is_dir() if directory else path.exists()):
            return
        target = path.resolve().relative_to(self.root) if path.resolve().is_relative_to(self.root) else path
        if re.fullmatch(r'Dependencies/(?:Hanlin(?:/Package.swift)?|(?:Managed\w*)?Middleware/Lib\.(?:xc)?framework)|'
                        r'Modules/(?:Ktavim|Pinkha)AnyRuntime/(?:Vendor/any.xcframework|Acceptance/NotebookManagedClient)', str(target)):
            self.dependencies.add(str(target))
        else:
            self.errors.append(f'{ref}: missing {target}')

    def project(self, p, s):
        base = (self.root / p).parent.parent
        objects = openstep(s)['objects']
        self.projects[(self.root / p).parent] = objects
        parents = {}
        for uid, obj in objects.items():
            for child in obj.get('children', []):
                if child not in objects:
                    self.errors.append(f'{p}: unknown child {child}')
                parents[child] = uid
            for field in ('fileRef', 'productReference', 'baseConfigurationReference', 'productRef'):
                if field in obj and obj[field] not in objects:
                    self.errors.append(f'{p}: dangling {field} {obj[field]}')

        def location(uid):
            obj = objects[uid]
            folder = base
            if obj.get('sourceTree', '<group>') == '<group>' and uid in parents:
                folder = location(parents[uid])
            return folder / obj.get('path', '')

        for uid, obj in objects.items():
            isa = obj['isa']
            if isa == 'XCLocalSwiftPackageReference':
                self.exists(p, base / obj['relativePath'] / 'Package.swift')
            if isa == 'PBXNativeTarget':
                self.modules.add(obj['name'])
            if isa in ('PBXFileReference', 'PBXFileSystemSynchronizedRootGroup', 'PBXGroup') and 'path' in obj:
                if obj.get('sourceTree') not in ('SDKROOT', 'BUILT_PRODUCTS_DIR', 'DEVELOPER_DIR'):
                    self.exists(p, location(uid))
            if isa == 'XCSwiftPackageProductDependency' and 'package' in obj:
                package = objects[obj['package']]
                if package['isa'] == 'XCLocalSwiftPackageReference' and 'Hanlin' != Path(package['relativePath']).name:
                    self.references.append((p, obj['productName']))

    def package(self, p, s):
        base = (self.root / p).parent
        spans = list(scan(s))
        code = masked(s, spans)
        s = ''.join(' '*(b-a) if k == 'comment' else s[a:b] for k,a,b in spans)
        for m in re.finditer(r'\bpath\s*:\s*"([^"]+)"', s):
            self.exists(p, base / m[1], True)
        for variable in re.findall(r'\bpath\s*:\s*(\w+)', s):
            if variable == 'managedCompleteRuntime':
                for path in re.findall(r'"([^"]+\.xcframework)"', s):
                    self.exists(p, base / path, True)
            else:
                self.dependencies.add(f'{p} environment path {variable}')
        for kind, body in calls(s, code, r'\.(target|testTarget|executableTarget|binaryTarget|macro|systemLibrary|library|executable|package|product)'):
            name = re.search(r'^\s*name:\s*"([^"]+)"', body)
            if kind == 'package':
                path = re.search(r'path:\s*"([^"]+)"', body)
                if path:
                    self.exists(p, base / path[1] / 'Package.swift')
                continue
            if not name:
                self.errors.append(f'{p}: unresolved {kind} name')
                continue
            name = name[1]
            if kind in ('library', 'executable'):
                self.products.add(name)
                continue
            if kind == 'product':
                if name.startswith(('Pinkha', 'Ktavim')):
                    self.references.append((p, name))
                continue
            self.modules.add(name)
            if kind == 'binaryTarget':
                continue
            path = re.search(r'\bpath:\s*"([^"]+)"', body)
            folder = base / (path[1] if path else ('Tests' if kind == 'testTarget' else 'Sources') + '/' + name)
            self.exists(p, folder, True)
            for resource in re.findall(r'\.(?:copy|process)\("([^"]+)"', body):
                self.exists(p, folder / resource)

    def generated(self, p, s):
        # SwiftGen uses nested enums. Keep the complete qualified name, including the leaf.
        stack = []
        for line in s.splitlines():
            if m := re.match(r'(\s*)public enum (\w+)', line):
                stack = stack[:len(m[1])//2] + [m[2]]
                self.namespaces.add('.'.join(stack))
            if m := re.match(r'(\s*)public static (?:let|func|var) \x60?(\w+)', line):
                self.loc.add('.'.join(stack[:len(m[1])//2] + [m[2]]))
            if m := re.search(r'Loc\.tr\("([^"]+)", ("(?:\\.|[^"\\])*")', line):
                self.lookup(p, m[1], json.loads(m[2]))

    def lookup(self, p, table, key):
        self.counts['keys'] += 1
        if key not in self.tables.get(table, ()):
            self.errors.append(f'{p}: {table} missing key {key!r}')

    def swift(self, p, s):
        # Strip comments and strings for symbol lookups. Do not treat Python in test fixtures as imports.
        spans = list(scan(s))
        code = masked(s, spans)
        for imp in re.findall(r'(?m)^[ \t]*(?:(?:@\w+(?:\([^)]*\))?|public|internal|private|package)\s+)*import[ \t]+(?:(?:class|struct|func|protocol|enum|var|let)\s+)?(\w+)', code):
            self.imports[imp] = p
        if p.endswith('/Strings.swift') and 'enum Loc ' in s:
            return
        for m in re.finditer(r'\bLoc(?:\.\w+)+', code):
            self.counts['Loc'] += 1
            if m[0] not in self.namespaces and not any(m[0] == key or m[0].startswith(key+'.') for key in self.loc_by_leaf.get(m[0].split('.')[1], [])):
                self.errors.append(f'{p}: unresolved {m[0]}')
        local = dict(re.findall(
            r'func\s+(\w+)\(_ key: String\.LocalizationValue[^{}]*\{\s*(?:return\s+)?'
            r'(?:AnytypeText\()?String\(localized:\s*key,\s*table:\s*"(\w+)"', s))
        for name, wrapper in re.findall(
                r'func\s+(\w+)\(_ key: String\.LocalizationValue[^{}]*\{\s*(?:return\s+)?(\w+)\.text\(key', s):
            if wrapper in self.wrappers:
                local[name] = self.wrappers[wrapper]
        if p.endswith('SemanticAnchorUI.swift'):
            for key in re.findall(r'^\s*case \w+ = "([^"]+)"', s, re.M):
                self.lookup(p, Path(p).stem.replace('UI','s'), key)
        for k,a,b in spans:
            if k != 'literal':
                continue
            value = s[a:b]
            prefix = s[max(0,a-250):a-1]
            if 'table' in prefix and re.search(r'\btable(?:Name)?:\s*$', prefix) and (
                    'localized' in prefix or 'NSLocalizedString' in prefix or value.startswith(('Ktavim','Pinkha'))):
                if value not in self.tables:
                    self.errors.append(f'{p}: missing table {value}')
                match = re.search(r'(?:localized:|localizedString\(forKey:|NSLocalizedString\()\s*"([^"\n]+)"[^()]*$', prefix)
                if match:
                    self.lookup(p, value, match[1])
            if '\\(' in s[b:b+2] or '\\' in value:
                continue
            if not prefix.rstrip().endswith('('):
                continue
            m = re.search(r'\b(\w+)\.(?:text|string)\(\s*$', prefix)
            if m and m[1] in self.wrappers:
                self.lookup(p, self.wrappers[m[1]], value)
            if local and (m := re.search(r'(?<![\w.])(\w+)\(\s*$', prefix)):
                if m[1] in local:
                    self.lookup(p, local[m[1]], value)
            if prefix.endswith('HeartAuthoringStrings.sidebar('):
                self.lookup(p, 'PinkhaAuthoringSidebar' if 'Pinkha' in prefix else 'KtavimAuthoringSidebar', value)
            if p.endswith('HanlinStrings.swift') and prefix.endswith('named('):
                self.lookup(p, Path(p).stem.removesuffix('Strings'), value)
        if p.endswith(('/KtavimName.swift','/PinkhaName.swift')):
            for name in re.findall(r'^\s*case (\w+)', code, re.M):
                self.lookup(p, Path(p).stem+'s', 'name.'+name)

    def read(self, p):
        file = self.root / p
        suffix = file.suffix
        if file.is_symlink():
            self.exists(p, file)
            return
        if not file.exists():
            self.errors.append(f'missing {p}')
            return
        self.counts[suffix] += 1
        if suffix in ('.xcstrings', '.json', '.xctestplan', '.resolved'):
            data = json.loads(file.read_bytes(), object_pairs_hook=unique)
            if suffix == '.xcstrings':
                self.tables[file.stem].update(data['strings'])
        elif suffix in ('.plist', '.entitlements'):
            plistlib.loads(file.read_bytes())
        elif suffix in ('.xcscheme', '.xcworkspacedata', '.storyboard', '.xib'):
            xml = ET.parse(file)
            if suffix == '.xcworkspacedata':
                for item in xml.iter('FileRef'):
                    location = item.get('location','')
                    if location.startswith('group:'):
                        self.exists(p, file.parents[1] / location[6:])
            for item in xml.iter('BuildableReference'):
                container = item.get('ReferencedContainer', '').removeprefix('container:')
                if container.endswith('.xcodeproj'):
                    project = file.parents[3] / container
                    self.exists(p, project)
                    self.schemes.append((p, project, item))
        elif suffix == '.pbxproj':
            self.project(p, file.read_text())
        elif file.name == 'Package.swift':
            self.package(p, file.read_text())
        elif suffix == '.swift':
            self.sources[p] = file.read_text()

    def run(self, plan, base=False):
        self.errors.extend(plan.errors)
        if not base:
            self.errors.extend('old path '+p for p in plan.moves)
            self.errors.extend('old content '+p for p in plan.edits)
        for p in plan.paths:
            if (scope(p) and not archived(p)) or (self.root / p).is_symlink():
                try:
                    self.read(p)
                except (ValueError, KeyError, IndexError, TypeError, ET.ParseError, plistlib.InvalidFileException) as e:
                    self.errors.append(f'{p}: {e}')
        for p, project, item in self.schemes:
            target = self.projects.get(project.resolve(), {}).get(item.get('BlueprintIdentifier'), {})
            if not target or target.get('name') != item.get('BlueprintName'):
                self.errors.append(f'{p}: unknown scheme target {item.get("BlueprintName")}')
        for p, name in self.references:
            if name not in self.products:
                self.errors.append(f'{p}: missing product {name}')
        self.wrappers = {'KtavimAuthoringStrings':'KtavimAuthoringSidebar',
                         'KtavimHeartAuthoringStrings':'KtavimHeartAuthoring',
                         'AnyNativeImportedPropertyDisplay':'KtavimImportedProperties',
                         'AnyHostCopy':'KtavimAnyHost', 'AnyNativeDocumentCopy':'KtavimAnyNativeDocument',
                         'KtavimMigrationText':'KtavimMigration','KtavimText':'KtavimTexts'}
        if base:
            self.wrappers = {k.replace('Ktavim','Pinkha'):v.replace('Ktavim','Pinkha') for k,v in self.wrappers.items()}
        for p,s in self.sources.items():
            if p.endswith('/Strings.swift') and 'enum Loc ' in s:
                self.generated(p, s)
        for s in self.sources.values():
            for extension in re.finditer(r'\bextension\s+(Loc(?:\.\w+)+)\s*\{(.*?)^}', s, re.M | re.S):
                if extension[1] in self.namespaces:
                    for name in re.findall(r'static (?:func|let|var) (\w+)', extension[2]):
                        self.loc.add(extension[1]+'.'+name)
        self.loc_by_leaf = defaultdict(list)
        for loc in self.loc:
            self.loc_by_leaf[loc.split('.')[1]].append(loc)
        for p,s in self.sources.items():
            try:
                self.swift(p, s)
            except ValueError as e:
                self.errors.append(f'{p}: {e}')
        for name, p in self.imports.items():
            if name in HARNESS:
                self.dependencies.add('test harness ' + name)
            elif name not in self.modules | SYSTEM | EXTERNAL:
                self.errors.append(f'{p}: unresolved import {name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--base', action='store_true', help='compare structural checks before renaming')
    parser.add_argument('--source-only', action='store_true', help='report uninstalled external dependencies separately')
    args = parser.parse_args()
    checks = Checks(args.root.resolve())
    checks.run(Plan(checks.root), args.base)
    for name in sorted(checks.dependencies):
        print('External:', name)
    for error in checks.errors:
        print('ERROR', error)
    print({k:checks.counts[k] for k in ['.swift','.plist','.pbxproj','.xcscheme','.json','.xcstrings','paths','Loc','keys']})
    print(f'{len(checks.imports)} imports, {len(checks.errors)} errors, {len(checks.dependencies)} external requirements')
    return bool(checks.errors or (checks.dependencies and not args.source_only))


if __name__ == '__main__':
    sys.exit(main())
