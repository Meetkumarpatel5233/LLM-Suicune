import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import catalog
import verify_integrity


class TestCatalogAndIntegrity(unittest.TestCase):
    def test_load_all_catalog_valid(self):
        loaded = catalog.load_catalog(ROOT, suite="all")
        self.assertGreaterEqual(len(loaded.probes), 12)
        self.assertEqual(len(loaded.catalog_sha256), 64)

    def test_duplicate_json_key_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "dup.json"
            p.write_text('{"a": 1, "a": 2}', encoding="utf-8")
            with self.assertRaises(catalog.CatalogError):
                catalog.load_strict_json(p)

    def test_manifest_detects_tampering(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            manifest = base / "MANIFEST.sha256"
            for rel in verify_integrity.TRACKED_FILES:
                f = base / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(f"original:{rel}\n", encoding="utf-8")
            verify_integrity.generate_manifest(base, manifest)
            ok, errs = verify_integrity.verify_manifest(base, manifest)
            self.assertTrue(ok, errs)

            (base / "runner.py").write_text("tampered\n", encoding="utf-8")
            ok2, errs2 = verify_integrity.verify_manifest(base, manifest)
            self.assertFalse(ok2)
            self.assertTrue(any("runner.py" in e for e in errs2))


if __name__ == "__main__":
    unittest.main()
