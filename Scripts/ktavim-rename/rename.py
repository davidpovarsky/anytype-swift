#!/usr/bin/env python3
"""Plan the whole tree before making the first move."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
import tempfile

from swift_scan import scan, computed, masked, Conformances, sites

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = re.compile('Pinkha|pinkha|PINKHA')
WORD = re.compile(r'\b\w*(?:Pinkha|pinkha|PINKHA)\w*')
TYPE = re.compile(r'\b(?:class|actor|enum|struct|protocol|typealias)\s+(\w+)')
PRODUCT = re.compile(r'(?:Any[Tt]ype[\w.]*|Modules|NativeApp|(?:Pinkha|Ktavim)Stage1Acceptance)$')
ARCHIVE = {'Tools', 'Validation', 'Evidence', 'evidence', 'docs', 'Documentation'}
PROJECT = {'.pbxproj', '.xcworkspacedata', '.xcscheme', '.xctestplan'}
CONFIG = {'.yml', '.yaml', '.stencil', '.xcconfig'}
FROZEN = ('Modules/ProtobufMessages/', 'Modules/PinkhaHeart/')
MAPPING = dict(Pinkha='Ktavim', pinkha='ktavim', PINKHA='KTAVIM')


# Indirect call sites use custom controls, string fragments and test selectors.
INDIRECT_UI = {
    ('AnyHeartNativeSourceReviewView.swift', 'count(id'): {
        'pinkha-hierarchy',
        'pinkha-issues',
        'pinkha-source-documents',
    },
    ('AnytypeComprehensiveAcceptanceUITests.swift', 'let editorIdentity ='): {
        'pinkha-ui27-editor:',
    },
    ('AnytypeComprehensiveAcceptanceUITests.swift', 'let identifier ='): {
        'pinkha-ui27-editor:',
    },
    ('HanlinHostAdapterTests.swift', 'let identifier ='): {
        'pinkha.hanlin.consent.',
    },
    ('HanlinNativeAcceptanceUITests.swift', 'let identifier ='): {
        'pinkha-ui27-editor:',
        'pinkha.hanlin.consent.create-page',
        'pinkha.hanlin.consent.read-context',
    },
    ('HanlinNativeAcceptanceUITests.swift', 'let originalEditor ='): {
        'pinkha-ui27-editor:',
    },
    ('HanlinSaveMessageSetupUITests.swift', 'case "heart": openIdentifier ='): {
        'pinkha.hanlin.open',
    },
    ('HanlinSelectionAcceptanceUITests.swift', 'let id ='): {
        'pinkha-ui27-editor:',
    },
    ('HanlinSelectionAcceptanceUITests.swift', 'let identifier ='): {
        'pinkha.hanlin.consent.read-context',
    },
    ('NativeLaunchTests.swift', 'let createID ='): {
        'pinkha.sharing.createInvitation',
    },
    ('NativeLaunchTests.swift', 'let shareID ='): {
        'pinkha.sharing.shareInvitation',
    },
    ('ObjectTypeSearchView.swift', 'SearchBar(textFieldAccessibilityIdentifier'): {
        'pinkha-object-type-search-field',
    },
    ('PinkhaAuthoringAcceptanceUITests.swift', 'let id ='): {
        'pinkha-ui27-editor:',
    },
    ('PinkhaAuthoringAcceptanceUITests.swift', 'let prefix ='): {
        'pinkha-ui27-editor:',
        'pinkha.footnotes.note.',
    },
    ('PinkhaAuthoringAcceptanceUITests.swift', 'let rowID ='): {
        'pinkha-footnote-navigator-row-',
    },
    ('PinkhaAuthoringAcceptanceUITests.swift', 'private let bodyPrefix ='): {
        'pinkha.stage1.body.',
    },
    ('PinkhaAuthoringCoordinator.swift', '.init('): {
        'pinkha.authoring.open.',
    },
    ('PinkhaAuthoringCoordinator.swift', 'PinkhaSheetHeader(closeIdentifier'): {
        'pinkha.authoring.export.close',
    },
    ('PinkhaAuthoringSidebar.swift', 'PinkhaInspectorHeader(closeID'): {
        'pinkha.authoring.section.links.review.close',
    },
    ('PinkhaAuthoringSidebar.swift', 'PinkhaInspectorPager(nextID'): {
        'pinkha.authoring.search.next',
        'pinkha.authoring.section.links.next',
    },
    ('PinkhaAuthoringSidebar.swift', 'PinkhaInspectorPager(positionID'): {
        'pinkha.authoring.search.position',
    },
    ('PinkhaAuthoringSidebar.swift', 'PinkhaInspectorPager(previousID'): {
        'pinkha.authoring.search.previous',
        'pinkha.authoring.section.links.previous',
    },
    ('PinkhaAuthoringSidebar.swift', 'SearchBar(textFieldAccessibilityIdentifier'): {
        'pinkha.authoring.outline.filter',
        'pinkha.authoring.search.query',
    },
    ('PinkhaAuthoringSidebar.swift', 'actionRow(identifier'): {
        'pinkha.authoring.backlinks.open',
        'pinkha.authoring.links.destinations.begin',
        'pinkha.authoring.open.',
        'pinkha.authoring.section.links.review.begin',
        'pinkha.authoring.section.search',
        'pinkha.authoring.sources.refresh',
    },
    ('PinkhaAuthoringSidebar.swift', 'chapterLinkButton(identifier'): {
        'pinkha.authoring.section.links.destination.',
        'pinkha.authoring.section.links.destinations',
        'pinkha.authoring.section.links.occurrence.',
        'pinkha.authoring.section.links.open',
        'pinkha.authoring.section.links.reveal',
    },
    ('PinkhaAuthoringSidebar.swift', 'libraryRow(identifier'): {
        'pinkha.authoring.library.recent-edit',
        'pinkha.authoring.library.recent-open',
        'pinkha.authoring.library.search',
        'pinkha.authoring.openNativeLibrary',
    },
    ('PinkhaAuthoringSidebar.swift', 'reviewPanel(cancelID'): {
        'pinkha.authoring.chapter.move.cancel',
        'pinkha.authoring.heading.destination.cancel',
        'pinkha.authoring.heading.hierarchy.cancel',
        'pinkha.authoring.heading.move.cancel',
        'pinkha.authoring.heading.paragraph.cancel',
        'pinkha.authoring.search.whole-document',
        'pinkha.authoring.section.clear',
    },
    ('PinkhaAuthoringSidebar.swift', 'reviewPanel(identifier'): {
        'pinkha.authoring.chapter.move.review',
        'pinkha.authoring.heading.destination.review',
        'pinkha.authoring.heading.hierarchy.review',
        'pinkha.authoring.heading.move.review',
        'pinkha.authoring.heading.paragraph.review',
        'pinkha.authoring.search.scope',
        'pinkha.authoring.section.contents',
    },
    ('PinkhaAuthoringSidebar.swift', 'reviewSubject(identifier'): {
        'pinkha.authoring.chapter.move.title',
        'pinkha.authoring.heading.destination.title',
        'pinkha.authoring.heading.hierarchy.title',
        'pinkha.authoring.heading.move.title',
        'pinkha.authoring.heading.paragraph.title',
    },
    ('PinkhaDocumentAssociationsView.swift', '.id('): {
        'pinkha.authoring.sources.originalOccurrenceReview',
    },
    ('PinkhaDocumentAssociationsView.swift', 'PinkhaInspectorPager(nextID'): {
        'pinkha.authoring.sources.nextOccurrence',
    },
    ('PinkhaDocumentAssociationsView.swift', 'PinkhaInspectorPager(positionID'): {
        'pinkha.authoring.sources.occurrencePosition',
    },
    ('PinkhaDocumentAssociationsView.swift', 'PinkhaInspectorPager(previousID'): {
        'pinkha.authoring.sources.previousOccurrence',
    },
    ('PinkhaDocumentAssociationsView.swift', 'proxy.scrollTo('): {
        'pinkha.authoring.sources.originalOccurrenceReview',
    },
    ('PinkhaDocumentLinkOccurrencesView.swift', 'PinkhaInspectorHeader(closeID'): {
        'pinkha.authoring.links.destinations.close',
    },
    ('PinkhaDocumentLinkOccurrencesView.swift', 'PinkhaInspectorPager(nextID'): {
        'pinkha.authoring.links.occurrence.next',
    },
    ('PinkhaDocumentLinkOccurrencesView.swift', 'PinkhaInspectorPager(previousID'): {
        'pinkha.authoring.links.occurrence.previous',
    },
    ('PinkhaDocumentReferenceComparisonView.swift', 'PinkhaStudySearchField(identifier'): {
        'pinkha-document-comparison-query',
    },
    ('PinkhaEngineSceneView.swift', 'PinkhaSettingsChoice(accessibilityPrefix'): {
        'pinkha.engine',
        'pinkha.sources.engine',
    },
    ('PinkhaEngineSceneView.swift', 'PinkhaSheetHeader(closeIdentifier'): {
        'pinkha.engine.migration.close-review',
        'pinkha.engine.migration.confirm-cancel',
        'pinkha.engine.settings.close',
    },
    ('PinkhaFootnoteNavigatorView.swift', 'PinkhaSheetHeader(closeIdentifier'): {
        'pinkha-footnote-navigator-close',
    },
    ('PinkhaFootnoteNavigatorView.swift', 'PinkhaSheetRefreshButton(accessibilityIdentifier'): {
        'pinkha-footnote-navigator-refresh',
    },
    ('PinkhaFootnoteNavigatorView.swift', 'movementButton(identifier'): {
        'pinkha-footnote-navigator-next',
        'pinkha-footnote-navigator-previous',
    },
    ('PinkhaHanlinApplicationCatalog.swift', 'PinkhaHanlinRetryState(retryIdentifier'): {
        'pinkha.hanlin.settings.retry',
    },
    ('PinkhaHanlinApplicationCatalog.swift', 'var retryIdentifier: String ='): {
        'pinkha.hanlin.retry',
    },
    ('PinkhaHanlinConsentController.swift', 'let identifier ='): {
        'pinkha.hanlin.consent.',
    },
    ('PinkhaImportedDocumentsView.swift', 'PinkhaSheetHeader(closeIdentifier'): {
        'pinkha.imported-documents.close',
    },
    ('PinkhaImportedDocumentsView.swift', 'PinkhaSheetRefreshButton(accessibilityIdentifier'): {
        'pinkha.imported-documents.reload',
    },
    ('PinkhaNativeBlockQuestions.swift', 'SelectionOptionsItemViewModel(id'): {
        'pinkha-block-questions',
    },
    ('PinkhaNativeFootnotes.swift', 'PinkhaSheetHeader(closeIdentifier'): {
        'pinkha.footnotes.close',
    },
    ('PinkhaNativeFootnotes.swift', 'PinkhaSheetRefreshButton(accessibilityIdentifier'): {
        'pinkha.footnotes.refresh',
    },
    ('PinkhaQuickIdeaCapture.swift', 'PinkhaSheetHeader(closeIdentifier'): {
        'pinkha.capture.close',
    },
    ('PinkhaReferenceRecognitionView.swift', '.id('): {
        'pinkha.recognition.excerpt',
    },
    ('PinkhaReferenceRecognitionView.swift', 'PinkhaSheetHeader(closeIdentifier'): {
        'pinkha.recognition.close',
    },
    ('PinkhaReferenceRecognitionView.swift', 'proxy.scrollTo('): {
        'pinkha.recognition.excerpt',
    },
    ('PinkhaResearchBlockQuestionsView.swift', 'PinkhaStudySearchField(identifier'): {
        'pinkha-block-questions-query',
    },
    ('PinkhaResearchExcerptFindView.swift', 'PinkhaStudySearchField(identifier'): {
        'pinkha-excerpt-find-query',
    },
    ('PinkhaResearchQuestionStudyView.swift', 'PinkhaStudySearchField(identifier'): {
        'pinkha-question-study-filter-query',
    },
    ('PinkhaResearchSourceQuestionsView.swift', 'PinkhaStudySearchField(identifier'): {
        'pinkha-source-questions-query',
    },
    ('PinkhaResearchTopicDocumentsView.swift', 'PinkhaStudySearchField(identifier'): {
        'pinkha-topic-documents-search',
    },
    ('PinkhaResearchTopicQuestionsView.swift', 'PinkhaStudySearchField(identifier'): {
        'pinkha-topic-questions-query',
    },
    ('PinkhaRevisionHistoryView.swift', 'PinkhaSheetHeader(closeIdentifier'): {
        'pinkha.history.close',
        'pinkha.history.naming.cancel',
        'pinkha.history.preview.close',
    },
    ('PinkhaRevisionHistoryView.swift', 'PinkhaSheetRefreshButton(accessibilityIdentifier'): {
        'pinkha.history.refresh',
    },
    ('PinkhaRevisionHistoryView.swift', 'changeSide(identifier'): {
        'pinkha.history.change.after.',
        'pinkha.history.change.before.',
    },
    ('PinkhaSourceComparisonView.swift', 'PinkhaStudySearchField(identifier'): {
        'pinkha-comparison-find-query',
        'pinkha-difference-review-query',
    },
    ('PinkhaSpaceMembersView.swift', 'SharingSheet(closeIdentifier'): {
        'pinkha.sharing.join.close',
        'pinkha.sharing.members.close',
    },
    ('PinkhaStage1AcceptanceUITests.swift', 'let editorIdentifier ='): {
        'pinkha-ui27-editor:',
    },
    ('PinkhaStage1AcceptanceUITests.swift', 'let identity ='): {
        'pinkha-properties-type-value:',
    },
    ('PinkhaT5NativeAcceptanceUITests.swift', 'let identifier ='): {
        'pinkha-ui27-editor:',
    },
    ('PinkhaT5NativeAcceptanceUITests.swift', 'let prefix ='): {
        'pinkha-ui27-editor:',
    },
    ('PinkhaT5NativeAcceptanceUITests.swift', 'private let bodyPrefix ='): {
        'pinkha.stage1.body.',
    },
    ('PinkhaTorahQuoteAcceptanceUITests.swift', 'let id ='): {
        'pinkha-ui27-editor:',
    },
    ('PinkhaTorahQuoteAcceptanceUITests.swift', 'private let bodyPrefix ='): {
        'pinkha.stage1.body.',
    },
}


def replace(text):
    return OLD.sub(lambda m: MAPPING[m[0]], text)


def git(root, *args, **options):
    return subprocess.check_output(['git', '-c', 'index.threads=1', '-C', str(root), *args], **options)


def tracked(root):
    return git(root, 'ls-files', '-z').decode().split('\0')[:-1]


def scope(p):
    return bool(PRODUCT.fullmatch(p.split('/')[0]) or p == 'Package.swift')


def archived(p):
    return bool(ARCHIVE.intersection(p.split('/')))


def mapped(p):
    if not scope(p) or p.startswith(FROZEN + ('PinkhaStage1Acceptance/',)):
        return p
    parts = p.split('/')
    for i, part in enumerate(parts):
        if (part.endswith(('.pb.swift', '.proto', '.go', '.xcframework')) or part in ARCHIVE
                or (part == 'Fixtures' and parts[-1].endswith(('.pdf', '.json')))):
            break
        if not part.startswith('PINKHA_') and part != 'PinkhaStage1AcceptancePreparationTests.swift':
            parts[i] = replace(part)
    return '/'.join(parts)


def preflight(root, paths):
    """Compare every path component. An ignored directory can also obstruct git mv."""
    seen = {}
    checked = set()
    for p in paths:
        before = after = ''
        for old, new in zip(p.split('/'), mapped(p).split('/')):
            before = (before + '/' + old).lstrip('/')
            after = (after + '/' + new).lstrip('/')
            if before in checked:
                continue
            checked.add(before)
            key = unicodedata.normalize('NFD', after).casefold()
            if key in seen and seen[key] != before and (before != after or mapped(seen[key]) != seen[key]):
                raise ValueError(f'collision: {before} and {seen[key]} -> {after}')
            seen[key] = before
            if old != new:
                folder = root / Path(before).parent
                if any(unicodedata.normalize('NFD', n).casefold() ==
                       unicodedata.normalize('NFD', new).casefold() for n in os.listdir(folder)):
                    raise ValueError(f'target exists: {after}')


class Rules:
    def __init__(self):
        self.exact = {}
        self.patterns = defaultdict(list)
        for rule in json.loads((HERE / 'protected.json').read_text()):
            if 'pattern' in rule:
                self.patterns[rule['kind']].append(re.compile(rule['pattern']))
            else:
                self.exact[rule['kind'], rule['value']] = rule['category']

    def protects(self, kind, value):
        return (kind, value) in self.exact or any(r.fullmatch(value) for r in self.patterns[kind])


def digest(data):
    return hashlib.sha256(data).hexdigest()


PDF_INPUTS = {
    'PinkhaPDFHebrewPunctuationReferenceTests.swift': {
        'Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift',
        'Tests/PinkhaKitTests/PinkhaPDFHebrewPunctuationTests.swift',
        'Tests/PinkhaKitTests/PinkhaPDFLongBodyParagraphTests.swift'},
    'PinkhaPDFNumberedRootContextTests.swift': {
        'Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift',
        'PinkhaPDFLongNumberedRootFootnoteTests.swift'},
}

SINK = re.compile(r'hash|digest|signature|sha\d+|hmac|sign\b|userdefaults|keychain|'
                  r'appstorage|scenestorage|persist|encode|decode|metadata|payload|'
                  r'wire|request|httpheader|^headers?$|serialize|archive|send\b|write\b|save\b', re.I)


def sensitive(frames, prefix):
    for name, op, label, *_ in frames:
        if op == '{' and not re.fullmatch(r'(?:[\w.]+\.)?(?:digest|hash|sign|encode|persist|write|send)', name, re.I):
            continue
        if (SINK.search(name.removeprefix('Pinkha')) or SINK.search(label) or
                label in {'forKey', 'suiteName', 'domain', 'subsystem', 'storageKey'}):
            return True
    binding = re.search(r'\b(\w+)\s*=\s*[^=]*$', prefix.split(';')[-1])
    return binding and re.search('digest|hash|metadata|wire|payload|storage|request|signature', binding[1], re.I)


def catalog_keys(source):
    """Offsets of direct members of the top-level xcstrings strings object."""
    decoder = json.JSONDecoder()

    def fields(start):
        i = start + 1
        while True:
            i = re.compile(r'[\s,]*').match(source, i).end()
            if source[i] == '}':
                return
            key, end = decoder.raw_decode(source, i)
            value = re.compile(r'\s*:\s*').match(source, end).end()
            yield key, i, value
            _, i = decoder.raw_decode(source, value)

    for field, _, start in fields(source.index('{')):
        if field == 'strings':
            return {offset for _, offset, _ in fields(start)}
    return set()


def manifest(frames, prefix, value):
    if not re.fullmatch(r'(?:(?:\.\.|Tests|Sources|Resources)/)*(?:Pinkha[A-Z]\w*|pinkha-[\w-]+-probe)(?:/[\w.-]+)*', value):
        return False
    if not frames:
        return False
    name, op, label, *_ = frames[-1]
    if op == '[':
        if len(frames) == 1 or frames[-2][1] == '{':
            return re.match(r'(?:let |var )?(?:runtime|test)Dependencies\b.*?=\s*\[', prefix)
        name, _, label, *_ = frames[-2]
        if label not in {'targets', 'dependencies', 'sources'}:
            return False
    return (name in {'Package', '.package', '.target', '.testTarget', '.library', '.product',
                     '.executable', '.executableTarget', '.binaryTarget', '.plugin'}
            and label in {'name', 'package', 'path', 'targets', 'dependencies', 'sources'})


def selector(frames, prefix, source):
    if re.search(r'\baccessibilityIdentifier\s*==$', prefix):
        return True
    if not frames:
        return False
    name, op, label, _, index = frames[-1]
    if op == '[' and name.rsplit('.', 1)[-1] in {
            'buttons', 'staticTexts', 'textFields', 'secureTextFields', 'textViews', 'otherElements'}:
        return True
    if label == 'identifier' and (name.endswith('.matching') or name == 'chatButton'):
        return True
    if any(fn == 'NSPredicate' and i > 0 and 'identifier' in source[max(0, pos-320):pos]
           for fn, _, _, pos, i in frames):
        return True
    return not index and name in {'tap', 'element', 'closeTool', 'menuControl', 'nativeAction',
                                  'tapUniqueButton', 'waitForUniqueButton', 'blockIdentifier.hasPrefix'}


class Plan:
    def __init__(self, root):
        self.root = root
        self.paths = tracked(root)
        self.rules = Rules()
        self.files = {}
        self.values = defaultdict(Counter)
        self.errors = []
        self.types = set()
        self.ids = set()
        conformances = Conformances()
        codes = {}
        self.ui = set()
        self.tables = set()
        self.modules = {q.split("/")[1] for q in self.paths if q.startswith("Modules/") and q.endswith("/Package.swift")}
        self.keys = set()
        self.edits = {}
        self.moves = {p: mapped(p) for p in self.paths if mapped(p) != p}
        for p in self.paths:
            file = root / p
            if file.is_symlink():
                target = os.readlink(file)
                dest = os.path.normpath(os.path.join(os.path.dirname(p), target))
                if os.path.isabs(dest):
                    dest = os.path.relpath(dest, root)
                new = os.path.relpath(mapped(dest), os.path.dirname(mapped(p)))
                if not file.exists():
                    self.errors.append(f'dangling symlink {p} -> {target}')
                elif os.path.normpath(os.path.join(os.path.dirname(mapped(p)), target)) != (
                        str(root / mapped(dest)) if os.path.isabs(target) else mapped(dest)):
                    if not scope(p) or archived(p):
                        self.errors.append(f'would dangle: {p} -> {target} (needs {new})')
                    elif new != target:
                        self.edits[p] = new
                continue
            if not scope(p) or archived(p):
                continue
            if not file.is_file():
                self.errors.append('missing ' + p)
                continue
            if file.suffix == '.xcstrings':
                self.tables.add(file.stem)
            data = file.read_bytes()
            branded = b'pinkha' in data.lower()
            if file.suffix == '.swift' and not branded and re.search(rb'\b(?:extension|protocol|typealias|class)\s', data):
                source = data.decode()
                conformances.add(masked(source, scan(source)))
            if not branded:
                continue
            if self.rules.protects('frozen', p):
                # Immutable wire fixtures and provenance can contain binary, escaped or nested values.
                self.keep(p, 'bytes', digest(data))
                for v in re.findall(rb'[\w./:-]*[Pp][Ii][Nn][Kk][Hh][Aa][\w./:-]*', data):
                    self.keep(p, 'frozen', v.decode())
                continue
            if file.suffix == '.md':
                continue
            s = data.decode()
            spans = []
            if file.suffix == '.swift':
                try:
                    spans = list(scan(s))
                    codes[p] = masked(s, spans)
                    conformances.add(codes[p])
                except ValueError as e:
                    raise ValueError(f'{p}: {e}') from e
            if file.suffix == '.xcstrings':
                keys = json.loads(s)['strings']
                for key in keys:
                    if key.startswith(('Pinkha.', 'pinkha.')):
                        if replace(key) in keys:
                            raise ValueError(f'{p}: key collision {key}')
                        self.keys.add(key)
            self.files[p] = s, spans
        for p, (s, spans) in self.files.items():
            if spans:
                errors = []
                for owner, kind, name, value in computed(s, spans, conformances, errors, codes[p]):
                    self.ids.add(name)
                    self.keep(p, 'derived', f'{replace(owner)}.{kind} {name}={value}')
                self.errors.extend(f'{p}: {error}' for error in errors)
        # Resolve app producers before authorizing selectors in test bundles.
        for p in sorted(self.files, key=lambda path: 'Test' in path):
            s, spans = self.files[p]
            if spans:
                self.code = codes[p]
                self.calls = dict(sites(s, spans, codes[p]))
                result = ''.join(self.swift(p, s, k, a, b) for k, a, b in spans)
            else:
                result = self.other(p, s)
            if result != s:
                self.edits[p] = result

    def produced(self, value):
        if value == 'pinkha.authoring.export.':
            return all(value + ext in self.ui for ext in ('docx', 'pdf'))
        if value in {'pinkha.engine.select.', 'pinkha.engine.select.any',
                     'pinkha.engine.select.heart', 'pinkha.engine.selector'}:
            return 'pinkha.engine' in self.ui
        return value in self.ui or any(key.endswith(('.', '-', ':')) and value.startswith(key)
                                       for key in self.ui)

    def keep(self, p, kind, v):
        self.values[mapped(p)][kind + ':' + v] += 1
        return v

    def unknown(self, p, s, a, value):
        self.errors.append(f'{p}:{s.count(chr(10),0,a)+1} unclassified {value!r}')
        return self.keep(p, 'unknown', value)

    def swift(self, p, s, kind, a, b):
        part = s[a:b]
        if not OLD.search(part):
            return part
        if kind == 'comment':
            return part
        if kind == 'code':
            def identifier(m):
                name = m[0]
                if p.startswith('PinkhaStage1Acceptance/') and name not in self.modules:
                    return self.keep(p, 'identifier', name)
                if name in self.ids or self.rules.protects('identifier', name):
                    return self.keep(p, 'identifier', name)
                return replace(name)
            for name in TYPE.findall(part):
                if not p.startswith("PinkhaStage1Acceptance/") and OLD.search(name) and name not in self.ids and not self.rules.protects('identifier', name):
                    self.types.add((p, name))
            return WORD.sub(identifier, part)
        frames = self.calls.get(a, [])
        name, op, label, start, index = frames[-1] if frames else ('', '', '', a, 0)
        call = name.rsplit('.', 1)[-1]
        file = Path(p).name
        prefix = s[s.rfind('\n', 0, a)+1:a].lstrip().rstrip('"#').rstrip()
        context = name + op + label if op in ('(', '[') else prefix
        if len(part) > 320 and self.rules.protects('embedded', digest(part.encode())):
            self.keep(p, 'embedded', digest(part.encode()))
            for token in re.findall(r'[\w./:-]+', part):
                if OLD.search(token):
                    self.keep(p, 'embedded-token', token)
            return part
        protected = self.rules.protects('literal', part)
        if sensitive(frames, prefix):
            return self.keep(p, kind, part) if protected else self.unknown(p, s, a, part)
        # Only these call sites disambiguate a protected spelling.
        if (part == 'pinkha.engine' and label == 'accessibilityPrefix' and
                call == 'PinkhaSettingsChoice'):
            self.ui.add(part)
            return replace(part)
        if (label == 'category' and re.fullmatch(r'\s*category\s*:\s*', self.code[start:a])
                and name in {'Logger', 'OSLog', 'os_log', 'OSLog.Logger',
                                             'os.Logger', 'os.OSLog', 'os.os_log'}
                and re.fullmatch(r'Pinkha[\w.]*', part) and (not protected or part == 'Pinkha')):
            return replace(part)
        if p == 'NativeApp/UITests/NativeLaunchTests.swift' and selector(frames, prefix, s) and self.rules.protects('external-selector', part):
            return self.keep(p, 'external-selector', part)
        if protected:
            return self.keep(p, kind, part)
        if file == 'Package.swift' and manifest(frames, prefix, part):
            return replace(part)
        if (part in self.keys and (name == 'Loc.tr' and index == 1 and not label
                or name == 'String' and label == 'localized'
                or file == 'PinkhaHanlinStrings.swift' and name == 'named' and not index)):
            return replace(part)
        if part in self.tables and (
                label == 'table' and call in {'String', 'localizedString'}
                or label == 'tableName' and call == 'NSLocalizedString'
                or label == 'forResource' and name == 'Bundle.main.path'
                or file == 'PinkhaSidebarWordingTests.swift' and
                any(fn == 'Test' and arg == 'arguments' for fn, _, arg, *_ in frames)):
            return replace(part)
        if file in PDF_INPUTS and part in PDF_INPUTS[file] and (
                call == 'appendingPathComponent' or (name == '' and op == '(' and not index)):
            return replace(part)
        # A preserved view identity is still present after the source file moves.
        original = file.replace('Ktavim', 'Pinkha')
        indirect = part in INDIRECT_UI.get((original, context), ())
        if context == '.init(':
            indirect = indirect and len(frames) >= 2 and frames[-2][:3] == ('UIAction', '(', 'identifier')
        if indirect and self.rules.protects('view-identity', part) and context in {
                '.id(', 'proxy.scrollTo(', '.init(', 'SelectionOptionsItemViewModel(id'}:
            return self.keep(p, 'view-identity', part)
        producer = (call == 'accessibilityIdentifier' and op == '(' and not index and not label
                    or re.search(r'\baccessibilityIdentifier\s*=$', prefix))
        if producer or (indirect and 'Test' not in p):
            self.ui.add(part)
            return replace(part)
        if 'Test' in p and (indirect or selector(frames, prefix, s)) and self.produced(part):
            return replace(part)
        return self.unknown(p, s, a, part)

    def other(self, p, s):
        suffix = Path(p).suffix
        if suffix == '.xcstrings':
            entries = catalog_keys(s)

            def key(m):
                if m.start() in entries and m[1] in self.keys:
                    return replace(m[0])
                return self.unknown(p, s, m.start(), m[0])
            return re.sub(r'"([^"\n]*(?:Pinkha|pinkha|PINKHA)[^"\n]*)"', key, s)
        if suffix == '.resolved':
            # Remote URLs, branch names, revisions and originHash are never local product names.
            def pin(m):
                name = m[2]
                if m[1] == 'identity' and any(name == Path(q).name.lower()
                                              for q in (self.root / 'Modules').iterdir()):
                    return replace(m[0])
                return self.unknown(p, s, m.start(), m[0])
            return re.sub(r'"(\w+)"\s*:\s*"([^"\n]*(?:Pinkha|pinkha|PINKHA)[^"\n]*)"', pin, s)
        if suffix in PROJECT | CONFIG:
            # Bundle IDs can contain a target name on the same line as PRODUCT_NAME.
            def token(m):
                value = m[0]
                signing = re.search(r'(?:PRODUCT_BUNDLE_IDENTIFIER|PROVISIONING_PROFILE_SPECIFIER|'
                                    r'DEVELOPMENT_TEAM)\s*=\s*[^;\n]*$', s[max(0,m.start()-180):m.start()])
                if p.startswith('PinkhaStage1Acceptance/') and not any(
                        module in value for module in self.modules if OLD.search(module)):
                    return self.keep(p, 'project', value)
                if signing or self.rules.protects('project', value) or value.startswith('PINKHA_'):
                    return self.keep(p, 'project', value)
                if re.search(r'(?:Pinkha[A-Z]\w*|(?:^|/)Pinkha(?:/|$)|^pinkha-any-(?:host|integration)-probe$)', value):
                    return replace(value)
                return self.unknown(p, s, m.start(), value)
            return re.sub(r'[\w./-]*(?:Pinkha|pinkha|PINKHA)[\w./-]*', token, s)
        self.unknown(p, s, 0, 'unsupported format ' + p)
        return s

    def report(self):
        print(f'{len(self.moves)} tracked paths moved, {len(self.edits)} files edited '
              f'(including links), {len(self.types)} Swift type declarations renamed, '
              f'{sum(c.total() for c in self.values.values())} protected occurrences, '
              f'{len(self.errors)} issues')
        for error in self.errors:
            print(error)

    def apply(self):
        if self.errors:
            raise ValueError('cannot apply an unclassified plan')
        # Git can move a whole subtree at once. Only basename changes need separate calls.
        moves = set()
        for p, target in self.moves.items():
            old, new = p.split('/'), target.split('/')
            for i, name in enumerate(new):
                if name != old[i]:
                    moves.add((i, '/'.join(new[:i] + [old[i]]), '/'.join(new[:i+1])))
        # Rewriting the full repository index for each basename costs most of
        # the run. Use git mv with a private index, then publish the paths once.
        if moves:
            directory = git(self.root, 'rev-parse', '--absolute-git-dir').decode().strip()
            with tempfile.TemporaryDirectory(dir=directory) as work:
                env = dict(os.environ, GIT_INDEX_FILE=str(Path(work) / 'index'))
                rows = {}
                for record in git(self.root, 'ls-files', '--stage', '-z').split(b'\0')[:-1]:
                    header, path = record.split(b'\t', 1)
                    if path.decode() in self.moves:
                        rows[path] = header
                if len(rows) != len(self.moves):
                    raise ValueError('index changed during planning')
                git(self.root, 'update-index', '-z', '--index-info', env=env,
                    input=b''.join(h + b'\t' + p + b'\0' for p, h in rows.items()))
                for _, src, dst in sorted(moves):
                    git(self.root, 'mv', '--', src, dst, env=env)
                staged = git(self.root, 'ls-files', '--stage', '-z', env=env)
                zero = b'0' * len(next(iter(rows.values())).split()[1])
                remove = b''.join(b'0 ' + zero + b'\t' + p + b'\0' for p in rows)
                git(self.root, 'update-index', '-z', '--index-info', input=remove + staged)
        for p, text in self.edits.items():
            target = self.root / mapped(p)
            if target.is_symlink():
                target.unlink()
                target.symlink_to(text)
            else:
                target.write_bytes(text.encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--check', '--dry-run', action='store_true')
    action.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    if git(root, 'rev-parse', '--show-toplevel').decode().strip() != str(root):
        raise ValueError('expected repository root')
    dirty = git(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all')
    if dirty:
        # Only recognize the exact output of our previous apply, without staging edits.
        stamp = Path(git(root, 'rev-parse', '--absolute-git-dir').decode().strip()) / 'ktavim-apply'
        if stamp.exists() and stamp.read_text() == fingerprint(root, dirty):
            print('Already applied. 0 paths moved, 0 files edited, 0 types renamed.')
            return 0
        raise ValueError('dirty working tree')
    plan = Plan(root)
    preflight(root, plan.paths)
    plan.report()
    if plan.errors:
        return 1
    if args.apply and (plan.moves or plan.edits):
        plan.apply()
        stamp = Path(git(root, 'rev-parse', '--absolute-git-dir').decode().strip()) / 'ktavim-apply'
        stamp.write_text(fingerprint(root, git(root, 'status', '--porcelain=v1', '-z', '--untracked-files=all')))
    return 0


def fingerprint(root, status):
    return digest(status + git(root, 'rev-parse', 'HEAD') +
                  git(root, 'diff', '--no-ext-diff', '--no-renames', '--binary', 'HEAD'))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
