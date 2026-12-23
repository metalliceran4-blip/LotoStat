import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import updater, fdj_update as fu
from logic import stat_result, facteur_text

DATA = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "donnees_loto.json"), encoding="utf-8"))

class TestUpdater(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(updater.parse_version("v1.2.3"), (1, 2, 3))
        self.assertIsNone(updater.parse_version("abc"))
    def test_newer(self):
        self.assertTrue(updater.is_newer("v1.0.10", "1.0.9"))
        self.assertFalse(updater.is_newer("v1.0.0", "1.0.0"))
        self.assertFalse(updater.is_newer("v0.9.9", "1.0.0"))
    def test_pick_installer(self):
        rel = {"assets": [{"name": "LotoStats-portable-1.0.1.zip"}, {"name": "LotoStats-Setup-1.0.1.exe", "browser_download_url": "u"}, {"name": "LotoStats-Setup-1.0.1.exe.sha256", "browser_download_url": "s"}]}
        inst, sha = updater.pick_installer(rel)
        self.assertEqual(inst["name"], "LotoStats-Setup-1.0.1.exe"); self.assertEqual(sha["browser_download_url"], "s")

class TestLogic(unittest.TestCase):
    def test_grid_valid(self):
        r = stat_result(DATA, "Loto", "2026-12-06")
        self.assertEqual(len(set(r["best"])), 5); self.assertTrue(all(1 <= x <= 49 for x in r["best"])); self.assertTrue(1 <= r["bc"] <= 10)
        self.assertIn("x1.00", "\n".join(facteur_text(r)))
    def test_no_lookahead(self):
        extra = DATA + [{"jeu": "Loto", "date": "2026-12-06", "numbers": [1, 2, 3, 4, 5], "extra": 1, "format": "nouveau"}]
        self.assertEqual(stat_result(DATA, "Loto", "2026-12-06")["best"], stat_result(extra, "Loto", "2026-12-06")["best"])
    def test_none_without_history(self):
        self.assertIsNone(stat_result(DATA, "Grand Loto de Noel", "2026-12-24"))

class TestFdj(unittest.TestCase):
    def test_links(self):
        html = '<h2>Historique Loto</h2><a href="/a.zip">x</a><h2>Historique Super Loto</h2><a href="https://h/documentations/1">y</a>'
        l = fu.extract_links(html); self.assertIn("Loto", l); self.assertIn("Super Loto", l)
    def test_merge_replaces_generated(self):
        base = [{"jeu": "Loto", "date": "2026-12-10", "numbers": [1, 2, 3, 4, 5], "extra": 1, "format": "nouveau", "genere": True}]
        off = [{"jeu": "Loto", "date": "2026-12-10", "numbers": [6, 7, 8, 9, 10], "extra": 2, "format": "nouveau"}]
        m, added = fu.merge(base, off); self.assertEqual(len(m), 1); self.assertEqual(len(added), 1); self.assertFalse(m[0].get("genere"))

if __name__ == "__main__":
    unittest.main()
