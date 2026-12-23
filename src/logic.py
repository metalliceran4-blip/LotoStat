# -*- coding: utf-8 -*-
"""Calculs statistiques (sans interface)."""
from collections import Counter
from datetime import date as _date, datetime
from math import comb
JOURS=["Lundi","Mardi","Mercredi","Jeudi","Vendredi","Samedi","Dimanche"]
MOIS=["Janvier","Fevrier","Mars","Avril","Mai","Juin","Juillet","Aout","Septembre","Octobre","Novembre","Decembre"]
COMBI=comb(49,5)*10
GROUPE_GRANDS="Grands Lotos"
GRANDS=("Super Loto","Grand Loto","Grand Loto de Noel")
def groupe(jeu):
    """Super Loto, Grand Loto et Grand Loto de Noel sont regroupes ; le Loto reste seul."""
    return GROUPE_GRANDS if jeu in GRANDS else jeu
JOURS_REGULIERS=(0,2,5)  # lundi, mercredi, samedi : tirages Loto classiques depuis 2019
def classer(jeu,date_iso):
    """Categorie exacte d'un tirage d'apres sa date.
    - archive Grand Loto/Noel datee du 24 ou 25 decembre -> Grand Loto de Noel ;
    - tirage range dans l'archive Loto un jour hors lundi/mercredi/samedi (depuis nov. 2019) = tirage special :
      24/25 decembre -> Grand Loto de Noel ; vendredi 13 -> Super Loto ; sinon Grand Loto ;
    - un Loto classique tombant un 25 decembre (lundi/mercredi/samedi) reste un Loto."""
    try: d=_date.fromisoformat(date_iso)
    except Exception: return jeu
    noel=(d.month==12 and d.day in (24,25))
    if jeu in ("Grand Loto","Grand Loto de Noel"):
        return "Grand Loto de Noel" if noel else "Grand Loto"
    if jeu=="Loto" and d>=_date(2019,11,1) and d.weekday() not in JOURS_REGULIERS:
        if noel: return "Grand Loto de Noel"
        if d.weekday()==4 and d.day==13: return "Super Loto"
        return "Grand Loto"
    return jeu
def in_selection(sel,jeu):
    return sel==jeu or groupe(jeu)==sel
def sp(n): return f"{n:,}".replace(","," ")
def analyse(data):
    n=len(data); freq=Counter(); ch=Counter(); ws=0.0
    for i,t in enumerate(data):
        w=0.995**(n-1-i); ws+=w
        for x in t["numbers"]: freq[x]+=w
        ch[t["extra"]]+=w
    return {k:freq.get(k,0)/ws for k in range(1,50)},ch,n
def stat_result(data,jeu,date_iso):
    """Grille la mieux notee sur tout l'historique du jeu STRICTEMENT avant la date."""
    d=[x for x in data if in_selection(jeu,x["jeu"]) and x["format"]=="nouveau" and x["date"]<date_iso]
    if not d: return None
    d.sort(key=lambda x:x["date"])  # tri stable : ordre chronologique meme en regroupant plusieurs jeux
    sc,ch,n=analyse(d)
    best=sorted(sorted(range(1,50),key=lambda x:(sc[x],-x),reverse=True)[:5])
    bc=max(range(1,11),key=lambda x:(ch.get(x,0),-x))
    f_nums=(sum(sc[x] for x in best)/5)/(5/49)
    tot=sum(ch.values()) or 1; f_ch=(ch.get(bc,0)/tot)/(1/10)
    return {"best":best,"bc":bc,"sc":sc,"n":n,"f_nums":f_nums,"f_ch":f_ch}
def facteur_text(r):
    p=100/COMBI
    return [f"Facteur de frequence des 5 numeros : x{r['f_nums']:.2f}",
            f"   (ils sortent en moyenne {abs(r['f_nums']-1)*100:.0f}% {'plus' if r['f_nums']>=1 else 'moins'} souvent que la moyenne)",
            f"Facteur de frequence du numero Chance : x{r['f_ch']:.2f}",
            "Facteur de chance REEL de gagner : x1.00",
            f"   (toute grille a la meme probabilite : 1 sur {sp(COMBI)} = {p:.7f} %)"]
def fr_date(s):
    try:
        d=datetime.strptime(s,"%Y-%m-%d"); return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month-1].lower()} {d.year}"
    except Exception: return s
