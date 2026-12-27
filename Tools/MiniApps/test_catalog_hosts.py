"""Guard the UIKit call sites that the portable catalog tests cannot execute."""
from pathlib import Path
import re
import unittest


UI = Path(__file__).resolve().parents[2] / "Modules/PinkhaAnyHanlin/Sources/PinkhaHanlinUI"


class CatalogHostWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (UI / "PinkhaMiniAppsPresentation.swift").read_text(encoding="utf-8")
        cls.code = " ".join(re.sub(r"//[^\n]*|/\*.*?\*/", "", source, flags=re.S).split())

    def test_picker_returns_host_catalog(self):
        picker = self.code.split("let picker = MiniAppPicker(", 1)[1].split("onManagePackages:", 1)[0]
        self.assertRegex(picker, r"embeddedCatalog: \{ [^}]*"
                         r"let items = try await HanlinExternalMiniAppView\.embeddedCatalog\(\) "
                         r"return PinkhaMiniAppsHostNames\.pickerCatalog\(items\) \},")

    def test_manage_lists_all_packages_and_imports_for_anytype(self):
        self.assertIn("onManagePackages: { _ = onOpen(nil) }", self.code)
        destination = self.code.split("func makeDestination(", 1)[1].split("func makeResult(", 1)[0]
        self.assertRegex(destination, r"PinkhaMiniAppsCatalogPresentation\(\s*appearance: [^,]+, host: nil,")
        self.assertIn("content = HanlinExternalMiniAppView.embeddedPackageManagement("
                      "host: host, importHost: PinkhaMiniAppsHostNames.catalogHost)", self.code)

    def test_settings_lists_for_anytype(self):
        settings = self.code.split("func catalog(", 1)[1].split("func makeDestination(", 1)[0]
        self.assertRegex(settings, r"PinkhaMiniAppsCatalogPresentation\(\s*appearance: [^,]+, "
                         r"host: PinkhaMiniAppsHostNames\.catalogHost\)")


if __name__ == "__main__":
    unittest.main()
