# -*- coding: utf-8 -*-
"""Mise a jour des tirages depuis les archives officielles FDJ (sans tkinter)."""
import csv, html, io, re, urllib.request, zipfile
from datetime import datetime
from logic import groupe, classer
PAGES=["https://www.fdj.fr/jeux-de-tirage/loto/historique"]
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) LotoStats/1.0"}
def _jeu_from_heading(h):
    h=h.lower()
    if "super" in h: return "Super Loto"
    if "no" in h and "grand" in h: return "Grand Loto de Noel"
    if "grand" in h: return "Grand Loto"
    return "Loto"
def extract_links(page_html):
    out={}
    heads=[(m.start(),_jeu_from_heading(m.group(1))) for m in re.finditer(r"historique(?:\s|&nbsp;|<[^>]+>)+(super(?:\s|&nbsp;)+loto|grand(?:\s|&nbsp;)+loto(?:\s|&nbsp;)+de(?:\s|&nbsp;)+no[eë]l|grand(?:\s|&nbsp;)+loto|loto)",page_html,re.I)]
    for m in re.finditer(r'href=["\']([^"\']+)["\']',page_html,re.I):
        u=html.unescape(m.group(1))
        if not (".zip" in u.lower() or "documentations" in u.lower() or "service-draw-info" in u.lower()): continue
        prev=[j for p,j in heads if p<m.start()]
        jeu=prev[-1] if prev else "Loto"
        if u.startswith("//"): u="https:"+u
        elif u.startswith("/"): u="https://www.fdj.fr"+u
        out.setdefault(jeu,[])
        if u not in out[jeu]: out[jeu].append(u)
    return out
def http_get(url,timeout=25):
    req=urllib.request.Request(url,headers=UA)
    with urllib.request.urlopen(req,timeout=timeout) as r: return r.read()
def _pd(s):
    s=(s or "").strip()
    for fmt in ("%d/%m/%Y","%Y%m%d"):
        try: return datetime.strptime(s,fmt).strftime("%Y-%m-%d")
        except Exception: pass
    return None
def parse_zip_bytes(data,jeu):
    rows=[]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            if not n.lower().endswith(".csv"): continue
            raw=z.read(n)
            try: txt=raw.decode("utf-8-sig")
            except UnicodeDecodeError: txt=raw.decode("latin-1")
            for r in csv.DictReader(io.StringIO(txt),delimiter=";"):
                d=_pd(r.get("date_de_tirage"))
                if not d: continue
                if (r.get("boule_6") or "").strip(): nb,ek,fmt=6,"boule_complementaire","ancien"
                else: nb,ek,fmt=5,"numero_chance","nouveau"
                v=[(r.get(f"boule_{i}") or "").strip() for i in range(1,nb+1)]
                e=(r.get(ek) or "").strip()
                if all(x.isdigit() for x in v) and e.isdigit():
                    rows.append({"jeu":classer(jeu,d),"date":d,"numbers":[int(x) for x in v],"extra":int(e),"format":fmt})
    return rows
def normaliser(rows):
    """Range chaque tirage officiel dans sa bonne categorie (les grilles generees ne sont pas touchees)."""
    out=[]
    for r in rows:
        if not r.get("genere"):
            j=classer(r["jeu"],r["date"])
            if j!=r["jeu"]: r=dict(r,jeu=j)
        out.append(r)
    return out
def merge(existing,new_rows):
    existing=normaliser(existing); new_rows=normaliser(new_rows)
    official={(groupe(r["jeu"]),r["date"]) for r in new_rows if not r.get("genere")}
    base=[r for r in existing if not (r.get("genere") and (groupe(r["jeu"]),r["date"]) in official)]
    seen={(r["jeu"],r["date"],tuple(r["numbers"]),r["extra"]) for r in base}
    added=[]
    for r in new_rows:
        k=(r["jeu"],r["date"],tuple(r["numbers"]),r["extra"])
        if k not in seen: seen.add(k); base.append(r); added.append(r)
    base.sort(key=lambda x:(x["date"],x["jeu"]))
    return base,added
def fetch_updates(log=lambda s:None):
    rows=[]; errs=[]; links={}
    for p in PAGES:
        try:
            page=http_get(p).decode("utf-8","replace")
            for j,u in extract_links(page).items(): links.setdefault(j,[]).extend(u)
        except Exception as e: errs.append(f"Page {p} : {e}")
    if not links:
        errs.append("Aucun lien d'archive trouve sur la page FDJ (page dynamique ou modifiee). Utilise l'import manuel d'une archive ZIP.")
        return rows,errs
    for jeu,urls in links.items():
        for u in urls[:1]:
            try:
                log(f"Telechargement {jeu}..."); rows+=parse_zip_bytes(http_get(u),jeu)
            except Exception as e: errs.append(f"{jeu} : {e}")
    return rows,errs
