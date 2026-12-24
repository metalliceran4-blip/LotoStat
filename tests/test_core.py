import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import updater, fdj_update as fu
from logic import backtest, stat_result, facteur_text, groupe, in_selection, classer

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
    def test_profil_et_determinisme(self):
        r = stat_result(DATA, "Loto", "2026-12-24"); r2 = stat_result(DATA, "Loto", "2026-12-24")
        self.assertEqual(r["best"], r2["best"])
        self.assertIn(r["impairs"], (2, 3)); self.assertIn(r["bas"], (2, 3)); self.assertTrue(r["lo"] <= r["somme"] <= r["hi"])
    def test_backtest(self):
        b = backtest(DATA, "Loto", depuis="2024-01-01", pas=10)
        self.assertGreater(b["n"], 10); self.assertLess(abs(b["z"]), 5)
    def test_no_lookahead(self):
        extra = DATA + [{"jeu": "Loto", "date": "2026-12-06", "numbers": [1, 2, 3, 4, 5], "extra": 1, "format": "nouveau"}]
        self.assertEqual(stat_result(DATA, "Loto", "2026-12-06")["best"], stat_result(extra, "Loto", "2026-12-06")["best"])
    def test_groupe(self):
        self.assertEqual(groupe("Super Loto"), "Grands Lotos"); self.assertEqual(groupe("Grand Loto de Noel"), "Grands Lotos"); self.assertEqual(groupe("Loto"), "Loto")
        self.assertTrue(in_selection("Grands Lotos", "Grand Loto")); self.assertFalse(in_selection("Loto", "Super Loto"))
    def test_classer(self):
        self.assertEqual(classer("Loto", "2026-12-25"), "Grand Loto de Noel")   # vendredi : tirage special
        self.assertEqual(classer("Loto", "2026-12-24"), "Grand Loto de Noel")   # jeudi
        self.assertEqual(classer("Loto", "2025-12-24"), "Loto")                 # mercredi : Loto classique
        self.assertEqual(classer("Loto", "2027-12-25"), "Loto")                 # samedi : Loto classique
        self.assertEqual(classer("Grand Loto", "2025-12-25"), "Grand Loto de Noel")
        self.assertEqual(classer("Grand Loto", "2024-07-26"), "Grand Loto")
        self.assertEqual(classer("Loto", "2026-11-13"), "Super Loto")           # vendredi 13
        self.assertEqual(classer("Loto", "2026-07-24"), "Grand Loto")           # vendredi hors 13
        self.assertEqual(classer("Loto", "2026-12-23"), "Loto")                 # mercredi
        self.assertEqual(classer("Loto", "2008-12-25"), "Loto")                 # ancien : inchange
    def test_merge_normalise(self):
        new = [{"jeu": "Loto", "date": "2026-12-25", "numbers": [1, 2, 3, 4, 5], "extra": 1, "format": "nouveau"}]
        m, added = fu.merge([], new); self.assertEqual(m[0]["jeu"], "Grand Loto de Noel"); self.assertEqual(groupe(m[0]["jeu"]), "Grands Lotos")
    def test_donnees_noel(self):
        self.assertTrue(any(d["jeu"] == "Grand Loto de Noel" for d in DATA))
    def test_pooled_more_data(self):
        pooled = stat_result(DATA, "Grands Lotos", "2026-12-24"); single = stat_result(DATA, "Grand Loto", "2026-12-24")
        self.assertGreater(pooled["n"], single["n"])
    def test_generated_replaced_across_group(self):
        base = [{"jeu": "Grands Lotos", "date": "2026-12-20", "numbers": [1, 2, 3, 4, 5], "extra": 1, "format": "nouveau", "genere": True}]
        off = [{"jeu": "Super Loto", "date": "2026-12-20", "numbers": [6, 7, 8, 9, 10], "extra": 2, "format": "nouveau"}]
        m, added = fu.merge(base, off); self.assertEqual(len(m), 1); self.assertEqual(m[0]["jeu"], "Super Loto")
    def test_none_without_history(self):
        self.assertIsNone(stat_result(DATA, "Grand Loto de Noel", "2018-01-01"))

class TestFdj(unittest.TestCase):
    def test_links(self):
        html = '<h2>Historique Loto</h2><a href="/a.zip">x</a><h2>Historique Super Loto</h2><a href="https://h/documentations/1">y</a>'
        l = fu.extract_links(html); self.assertIn("Loto", l); self.assertIn("Super Loto", l)
    def test_merge_replaces_generated(self):
        base = [{"jeu": "Loto", "date": "2026-12-09", "numbers": [1, 2, 3, 4, 5], "extra": 1, "format": "nouveau", "genere": True}]
        off = [{"jeu": "Loto", "date": "2026-12-09", "numbers": [6, 7, 8, 9, 10], "extra": 2, "format": "nouveau"}]
        m, added = fu.merge(base, off); self.assertEqual(len(m), 1); self.assertEqual(len(added), 1); self.assertFalse(m[0].get("genere"))

if __name__ == "__main__":
    unittest.main()
