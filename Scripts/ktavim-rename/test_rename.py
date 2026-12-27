import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import check_tree
import rename
from swift_scan import scan
from verify_protected import compare


class RenameTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        rename.git(self.root, 'init', '-q')

    def add(self, p, text):
        file = self.root / p
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
        rename.git(self.root, 'add', '--', p)
        return file

    def plan(self):
        plan = rename.Plan(self.root)
        rename.preflight(self.root, plan.paths)
        return plan

    def test_lexer(self):
        p = 'Anytype/PinkhaPage.swift'
        source = r'''/* nested /* " */ Pinkha */
struct PinkhaPage { // Pinkha
 let key = "pinkha.app.selected-engine.v1", value = PinkhaPage.self
 let raw = ##"pinkha-anchor:\##(PinkhaPage.make("pinkhaHeart"))"##
 let text = """
 \(PinkhaPage.make(#"pinkhaHeart"#))
 """
 let message = "escaped \" \(pinkhaWork())"
 let test = /Pinkha[()]/
}
'''
        self.assertEqual(''.join(source[a:b] for _,a,b in scan(source)), source)
        self.add(p, source)
        plan = self.plan()
        text = plan.edits[p]
        self.assertIn('"pinkha.app.selected-engine.v1", value = KtavimPage.self', text)
        self.assertIn(r'pinkha-anchor:\##(KtavimPage.make("pinkhaHeart"))', text)
        self.assertIn(r'\(KtavimPage.make(#"pinkhaHeart"#))', text)
        self.assertIn('ktavimWork()', text)
        self.assertIn('/Pinkha[()]/', text)
        self.assertEqual(len(plan.errors), 1)

    def test_unknown(self):
        p = 'Anytype/test.swift'
        self.add(p, 'let pinkhaName = #"pinkha.neverReviewed"#')
        plan = self.plan()
        self.assertIn('pinkha.neverReviewed', plan.errors[0])
        self.assertEqual(plan.edits[p], 'let ktavimName = #"pinkha.neverReviewed"#')

    def test_localization_and_id(self):
        self.add('Modules/Loc/Workspace.xcstrings', '{"strings":{"Pinkha.Key":{}}}')
        self.add('Modules/Loc/Strings.swift', 'enum Pinkha { static let name = Loc.tr("Workspace", "Pinkha.Key") }')
        self.add('Anytype/a.swift', 'a.accessibilityIdentifier("pinkha.new")\nlet b = Logger(category: "Pinkha")')
        self.add('AnyTypeTests/t.swift', 'app.buttons["pinkha.new"]\nlet folder = "Pinkha"')
        plan = self.plan()
        self.assertFalse(plan.errors)
        for path in ('Modules/Loc/Workspace.xcstrings','Modules/Loc/Strings.swift'):
            self.assertIn('Ktavim.Key', plan.edits[path])
        self.assertIn('category: "Ktavim"', plan.edits['Anytype/a.swift'])
        self.assertIn('["ktavim.new"]\nlet folder = "Pinkha"', plan.edits['AnyTypeTests/t.swift'])

    def test_dirty(self):
        path = self.add('Anytype/Pinkha.swift', 'struct Pinkha {}')
        result = subprocess.run([sys.executable, rename.__file__, '--root', self.root, '--apply'],
                                text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('dirty', result.stderr)
        self.assertEqual(path.read_text(), 'struct Pinkha {}')

    def test_casefold_directory_collision(self):
        src = self.add('Modules/PinkhaNew/A.swift', '')
        self.add('Modules/kTAVIMnew/B.swift', '')
        with self.assertRaisesRegex(ValueError, 'exists|collision'):
            self.plan()
        self.assertTrue(src.exists())

    def test_two_sources_same_destination(self):
        self.add('Anytype/PinkhaABC.swift', '')
        self.add('Anytype/Pinkhaabc.swift', '')
        with self.assertRaisesRegex(ValueError, 'collision|exists'):
            self.plan()

    def test_existing_target(self):
        self.add('Anytype/Pinkha.swift', '')
        existing = self.root/'Anytype/Ktavim.swift'
        existing.write_text('keep me')
        with self.assertRaisesRegex(ValueError, 'exists'):
            self.plan()
        self.assertEqual(existing.read_text(), 'keep me')

    def test_move_link_and_recheck(self):
        self.add('Modules/PinkhaNew/Sources/PinkhaNew/PinkhaPage.swift',
                 'struct PinkhaPage { let k = "pinkhaHeart" }')
        self.add('Modules/PinkhaNew/Package.swift',
                 'let p = Package(name: "PinkhaNew", targets: [.target(name: "PinkhaNew")])')
        link = self.root/'Anytype/PinkhaPage.swift'
        link.parent.mkdir()
        link.symlink_to('../Modules/PinkhaNew/Sources/PinkhaNew/PinkhaPage.swift')
        rename.git(self.root, 'add', str(link))
        original = self.plan()
        self.assertFalse(original.errors)
        original.apply()
        new = self.root/'Anytype/KtavimPage.swift'
        self.assertTrue(new.is_symlink() and new.exists())
        self.assertIn('KtavimPage', new.read_text())
        second = self.plan()
        self.assertFalse(second.edits or second.moves or second.errors)
        self.assertFalse(list(compare(original.values, second.values)))

    def test_cases_properties_and_abi(self):
        source = ('enum PinkhaKind: String, CaseIterable { case pinkhaHeart, pinkhaOther }\n'
                  'enum Item: Codable { case pinkhaNode(pinkhaId: String) }\n'
                  'struct Item2: Codable { let pinkhaValue: String }\n'
                  'enum CodingKeys: String, CodingKey { case pinkhaValue }\n'
                  'let pinkhaResult = Lib.ServicePinkhaTorahCutoverRead()\n'
                  '#if PINKHA_CI\nlet v = Anytype_PinkhaTorahCutover()\n#endif')
        p = 'Anytype/Pinkha.swift'
        file = self.add(p, source)
        initial = self.plan()
        self.assertEqual(initial.edits[p], source.replace('PinkhaKind','KtavimKind').replace('pinkhaResult','ktavimResult'))
        for change in ['pinkhaHeart = "ktavimHeart"', 'ktavimHeart']:
            file.write_text(source.replace('pinkhaHeart', change))
            errors = list(compare(initial.values, self.plan().values))
            self.assertTrue(any('derived:' in e for e in errors))

    def test_file_counts_do_not_cancel(self):
        a = self.add('Anytype/A.swift','let x = "pinkhaHeart"\n'*2)
        b = self.add('Anytype/B.swift','let y = "pinkhaHeart"\n')
        before = self.plan()
        a.write_text('let x = "pinkhaHeart"\n')
        b.write_text('let y = "pinkhaHeart"\n'*2)
        self.assertEqual(len(list(compare(before.values, self.plan().values))), 2)

    def test_protobuf_name_and_bytes(self):
        path = 'Modules/PinkhaEngine/Sources/Generated/pinkha_rpc.pb.swift'
        f = self.add(path, 'struct Anytype_PinkhaRPC {}')
        plan = self.plan()
        self.assertNotIn(path, plan.edits)
        self.assertTrue(plan.moves[path].endswith('/pinkha_rpc.pb.swift'))
        f.write_text('struct Anytype_KtavimRPC {}')
        self.assertTrue(list(compare(plan.values, self.plan().values)))

    def test_signing_and_products_on_one_line(self):
        p = 'NativeApp/a.xcodeproj/project.pbxproj'
        self.add(p,'PRODUCT_BUNDLE_IDENTIFIER = org.PinkhaTools; PRODUCT_NAME = PinkhaTools;')
        self.assertEqual(self.plan().edits[p], 'PRODUCT_BUNDLE_IDENTIFIER = org.PinkhaTools; PRODUCT_NAME = KtavimTools;')

    def test_future_manifest_and_sensitive_context(self):
        p = 'Modules/PinkhaFuture/Package.swift'
        self.add(p, 'let package = Package(name: "PinkhaFuture")\nlet message = "PinkhaUnknown"')
        self.add('Anytype/a.swift', 'a.accessibilityIdentifier("pinkha.reused")\n'
                 'let x = SHA256.hash(data: Data("pinkha.reused".utf8))')
        plan = self.plan()
        self.assertIn('Package(name: "KtavimFuture")', plan.edits[p])
        self.assertIn('"PinkhaUnknown"', plan.edits[p])
        self.assertIn('Data("pinkha.reused".utf8)', plan.edits['Anytype/a.swift'])
        self.assertEqual(len(plan.errors), 2)

    def test_reserved_anchor_overrides_ui_rule(self):
        self.add('Anytype/a.swift','a.accessibilityIdentifier("pinkha.semanticAnchor.capture")')
        plan = self.plan()
        self.assertFalse(plan.errors or plan.edits)

    def test_catalog_collision(self):
        self.add('Modules/Loc/Workspace.xcstrings', '{"strings":{"Pinkha.Key":{},"Ktavim.Key":{}}}')
        with self.assertRaisesRegex(ValueError, 'key collision'):
            self.plan()

    def test_tree_errors(self):
        self.add('Modules/App/Package.swift', 'let x = Package(targets: [.target(name: "KtavimMissing")])')
        self.add('Anytype/a.swift', 'import KtavimMissingImport\nlet a = Loc.Ktavim.missing\n'
                 'let b = String(localized: "missing", table: "KtavimNew")')
        self.add('Anytype/KtavimNew.xcstrings', '{"strings":{"another":{}}}')
        self.add('Anytype/a.plist', 'not a plist')
        self.add('Anytype/a.json', '[}')
        self.add('Anytype/a.xcscheme', '<Scheme>')
        self.add('Anytype.xcodeproj/project.pbxproj',
                 '{ objects = { a = {isa = PBXFileReference; path = "bad path.swift"; }; }; }')
        c = check_tree.Checks(self.root)
        c.run(self.plan())
        errors = '\n'.join(c.errors)
        for expected in ['Sources/KtavimMissing', 'KtavimMissingImport', 'Loc.Ktavim.missing',
                         'missing key', 'a.plist', 'a.json', 'a.xcscheme', 'bad path.swift']:
            self.assertIn(expected, errors)
        with self.assertRaises(ValueError):
            check_tree.openstep('{ objects = { a = 1 } }')


if __name__ == '__main__':
    unittest.main()
