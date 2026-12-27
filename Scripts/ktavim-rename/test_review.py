"""Regressions from the independent review. Run against a copy of the old scripts too."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import rename
import verify_protected as verify


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        rename.git(self.root, 'init', '-q')

    def put(self, source, path='Anytype/File.swift'):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(source)
        rename.git(self.root, 'add', path)
        return file

    def plan(self):
        return rename.Plan(self.root)

    def test_metadata_prefix_and_selector(self):
        path = 'Anytype/File.swift'
        self.put('let metadataKey = "pinkha.engine"\nPinkhaSettingsChoice(accessibilityPrefix: "pinkha.engine")')
        plan = self.plan()
        self.assertFalse(plan.errors)
        self.assertIn('metadataKey = "pinkha.engine"', plan.edits[path])
        self.assertIn('accessibilityPrefix: "ktavim.engine"', plan.edits[path])

    def test_ui_cannot_authorize_storage_or_other_uses(self):
        self.put('view.accessibilityIdentifier("pinkha.dup")\nlet key = "pinkha.dup"\n'
                 'UserDefaults.standard.set(true, forKey: "pinkha.dup")')
        self.assertEqual(len(self.plan().errors), 2)

    def test_indirect_requires_call(self):
        self.put('Record(identifier: "pinkha-authoring")\nRecord(identifier: "pinkha-document-comparison-query")')
        self.assertEqual(len(self.plan().errors), 2)

    def test_catalog_is_not_permission(self):
        self.put('{"strings":{"Pinkha.Key":{}}}', 'Modules/Loc/PinkhaTable.xcstrings')
        self.put('let wire = ["Pinkha.Key", "PinkhaTable"]')
        self.assertEqual(len(self.plan().errors), 2)

    def test_logger_and_nested_sinks(self):
        self.put('Logger(subsystem: "app", category: "PinkhaGood")\n'
                 'Record(category: "PinkhaPrivate")\ndigest(Record(category: "PinkhaPrivate"))\n'
                 'SHA256.hash(\n Data(),\n Logger(category: "PinkhaPrivate"))\n'
                 'send(metadata: [view.accessibilityIdentifier("pinkha.reused")])')
        plan = self.plan()
        self.assertEqual(len(plan.errors), 4)
        self.assertIn('"KtavimGood"', plan.edits['Anytype/File.swift'])

    def test_associated_labels(self):
        self.put('enum E: Codable { case saved(\n pinkhaID: Int,\n pinkhaName: String\n ) }')
        self.assertFalse(self.plan().edits)

    def test_alias_refinement(self):
        self.put('typealias Wire = Swift.Codable\nprotocol A: Wire {}\nprotocol B: A, Sendable {}',
                 'Modules/App/Protocols.swift')
        self.put('struct S: B { let pinkhaToken: String }')
        self.assertFalse(self.plan().edits)

    def test_conditional_extension(self):
        self.put('typealias Stored = Encodable\nextension Box: Stored where T: Stored {}',
                 'Modules/App/Ext.swift')
        self.put('struct Box<T> { let pinkhaPayload: T }')
        self.assertFalse(self.plan().edits)

    def test_generic_conformance(self):
        self.put('protocol Stream<T>: Decodable {}\nstruct Box<T>: Stream { var pinkhaBody: T }')
        self.assertFalse(self.plan().edits)

    def test_unknown_conformance(self):
        self.put('struct Box<T>: External.Unavailable { let pinkhaUnknown: T }')
        plan = self.plan()
        self.assertTrue(plan.errors)
        self.assertFalse(plan.edits)

    def test_both_directions(self):
        self.assertTrue(list(verify.compare({}, {'File': {'literal:pinkhaHeart': 1}})))

    def mutation(self, before, after):
        f = self.put(before)
        base = self.plan()
        snapshot = dict(commit='test', files=base.values)
        if hasattr(verify, 'inventory'):
            snapshot.update(verify.inventory(base))
        path = self.root / 'test.json'
        path.write_text(json.dumps(snapshot))
        f.write_text(after)
        result = subprocess.run([sys.executable, verify.__file__, '--root', self.root,
                                 '--snapshot', path], text=True, capture_output=True)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertNotIn('Traceback', result.stderr)

    def test_swap(self):
        self.mutation('let a = "pinkhaWritingDirection", b = "pinkhaTextAlignment"',
                      'let a = "pinkhaTextAlignment", b = "pinkhaWritingDirection"')

    def test_unknown_after_snapshot(self):
        self.mutation('let a = 1', 'let a = 1\nlet key = "pinkha.unknown"')

    def test_wrong_positive_rule(self):
        self.mutation('let metadataKey = "unchanged.wire"', 'let metadataKey = "ktavim.wire"')

    def test_stage_identity(self):
        self.put('class PinkhaCustomAcceptanceUITests {}', 'PinkhaStage1Acceptance/Tests/PinkhaCustomAcceptanceUITests.swift')
        self.put('struct PinkhaStage1AcceptancePreparationTests {}')
        self.put('name = PinkhaStage1AcceptanceUITests;', 'PinkhaStage1Acceptance/PinkhaStage1Acceptance.xcodeproj/project.pbxproj')
        plan = self.plan()
        self.assertFalse(plan.moves or plan.edits or plan.errors)

    def test_documented_domains(self):
        notes = (rename.HERE / 'path-dependents.md').read_text()
        for marker in ['TorahSourceJSONGuardError', 'PinkhaPropertyPickerSelectionError',
                       'AnyDestinationNativeContentTests.swift:17']:
            self.assertIn(marker, notes)

    def test_pinned_sources(self):
        notes = (rename.HERE / 'path-dependents.md').read_text()
        for marker in ['PinkhaPDFHebrewPunctuationTests.swift', 'PinkhaPDFLongBodyParagraphTests.swift',
                       'PinkhaPDFLongNumberedRootFootnoteTests.swift']:
            self.assertIn(marker, notes)

    def test_external_pairs(self):
        notes = (rename.HERE / 'path-dependents.md').read_text()
        for marker in ['SDK06PendingSelectionTag.swift:5', 'PinkhaTextDirectionUIKitAdapter.swift:183',
                       'sdk06_tagged_selector.py:22', 't5_native_ui_r08.py:120']:
            self.assertIn(marker, notes)

    def test_interrupted_move(self):
        self.put('struct PinkhaExample {}', 'Modules/PinkhaExample/File.swift')
        plan = self.plan()
        original = rename.git

        def interrupt(root, *args, **kwargs):
            result = original(root, *args, **kwargs)
            if args[0] == 'mv':
                raise InterruptedError()
            return result
        with patch.object(rename, 'git', interrupt):
            with self.assertRaises(InterruptedError):
                plan.apply()
        self.assertTrue((self.root / 'Modules/KtavimExample/File.swift').is_file())
        self.assertIn('Modules/PinkhaExample/File.swift', rename.tracked(self.root))
        self.assertTrue(rename.git(self.root, 'status', '--porcelain'))
        self.assertIn('git worktree add --detach', (rename.HERE / 'README.md').read_text())

    def test_excluded_link(self):
        self.put('struct PinkhaExample {}', 'Modules/PinkhaExample.swift')
        (self.root / 'Tools').mkdir()
        for name in ['Review', 'Other']:
            link = self.root / 'Tools' / name
            link.symlink_to('../Modules/PinkhaExample.swift')
            rename.git(self.root, 'add', str(link))
        plan = self.plan()
        self.assertEqual(len(plan.errors), 2)
        self.assertFalse(plan.edits.keys() & {'Tools/Review', 'Tools/Other'})

    def test_protected_comments(self):
        self.put('/// Application Support/Pinkha and pinkha.parent, pinkha.order\nstruct PinkhaItem {}')
        self.assertIn('Support/Pinkha and pinkha.parent, pinkha.order', self.plan().edits['Anytype/File.swift'])

    def test_external_selector_is_not_a_localization_lookup(self):
        self.put('{"strings":{"pinkha.hanlin.connect":{}}}', 'Modules/Loc/PinkhaHanlin.xcstrings')
        self.put('String(localized: "pinkha.hanlin.connect", table: "PinkhaHanlin")')
        test = 'NativeApp/UITests/NativeLaunchTests.swift'
        self.put('app.buttons["pinkha.hanlin.connect"]', test)
        plan = self.plan()
        self.assertFalse(plan.errors)
        self.assertIn('"ktavim.hanlin.connect"', plan.edits['Anytype/File.swift'])
        self.assertNotIn(test, plan.edits)

    def test_view_identity_and_accessibility_are_distinct(self):
        path = 'Anytype/PinkhaReferenceRecognitionView.swift'
        self.put('.id("pinkha.recognition.excerpt")\n.accessibilityIdentifier("pinkha.recognition.excerpt")', path)
        plan = self.plan()
        self.assertFalse(plan.errors)
        self.assertEqual(plan.edits[path], '.id("pinkha.recognition.excerpt")\n.accessibilityIdentifier("ktavim.recognition.excerpt")')
        plan.apply()
        self.assertFalse(self.plan().errors)

    def test_event_logger_is_not_oslog(self):
        self.put('EventLogger(category: "Pinkha")\nOSLog(subsystem: "a", category: "Pinkha")')
        self.assertEqual(self.plan().edits['Anytype/File.swift'],
                         'EventLogger(category: "Pinkha")\nOSLog(subsystem: "a", category: "Ktavim")')

    def test_selector_without_producer_blocks(self):
        self.put('app.buttons["pinkha.engine.selector"]', 'AnytypeTests/UI.swift')
        plan = self.plan()
        self.assertTrue(plan.errors)
        self.assertFalse(plan.edits)

    def test_independent_inventory_rejects_misclassified_ui(self):
        f = self.put('view.accessibilityIdentifier("pinkha.never.approved")')
        plan = self.plan()
        self.assertFalse(plan.errors)
        # A new positive rule without an independent approval must fail verification.
        self.mutation(f.read_text(), plan.edits['Anytype/File.swift'])

    def test_catalog_metadata_is_not_a_translation_key(self):
        self.put('{"strings":{"Pinkha.Key":{"extra":{"Pinkha.Key":"a"}}}}',
                 'Modules/Loc/Workspace.xcstrings')
        plan = self.plan()
        self.assertEqual(len(plan.errors), 1)
        self.assertIn('"extra":{"Pinkha.Key"', plan.edits['Modules/Loc/Workspace.xcstrings'])

    def test_cycle_is_not_a_resolved_protocol(self):
        self.put('typealias A = B\ntypealias B = A\nstruct S: A { let pinkhaX: Int }')
        plan = self.plan()
        self.assertTrue(plan.errors)
        self.assertFalse(plan.edits)

    def test_multiline_logger_and_wire_argument(self):
        self.put('Logger(category:\n"PinkhaDebug")\n'
                 'UserDefaults.standard.set(Logger(category: "PinkhaDebug"), forKey: "x")\n'
                 'os_log(category: "PinkhaDebug")\n'
                 'encode(\nLogger(category: "PinkhaDebug")\n)')
        plan = self.plan()
        self.assertEqual(len(plan.errors), 2)
        self.assertEqual(plan.edits['Anytype/File.swift'].count('"KtavimDebug"'), 2)

    def test_batch_index(self):
        self.put('', 'Modules/PinkhaX/PinkhaY.swift')
        plan = self.plan()
        index = self.root / '.git/index'
        initial = index.read_bytes()
        seen = []
        real = subprocess.check_output

        def record(command, **kwargs):
            if 'mv' in command:
                seen.append(index.read_bytes() == initial)
            return real(command, **kwargs)
        with patch.object(subprocess, 'check_output', record):
            plan.apply()
        self.assertEqual(seen, [True, True])
        self.assertEqual(rename.tracked(self.root), ['Modules/KtavimX/KtavimY.swift'])
