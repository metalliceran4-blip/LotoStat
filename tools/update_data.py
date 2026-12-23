# -*- coding: utf-8 -*-
"""Met a jour data/donnees_loto.json depuis les archives FDJ. Affiche le nombre de nouveaux tirages."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import fdj_update as fu

PATH = os.path.join(HERE, "..", "data", "donnees_loto.json")

def main(fetch=fu.fetch_updates):
    with open(PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    rows, errs = fetch(print)
    for e in errs: print("AVERTISSEMENT :", e)
    if not rows:
        print("NOUVEAUX=0"); return 0
    merged, added = fu.merge(data, rows)
    if added:
        merged.sort(key=lambda x: (x["jeu"], x["date"]))
        with open(PATH, "w", encoding="utf-8") as f: json.dump(merged, f, ensure_ascii=False)
    print(f"NOUVEAUX={len(added)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
