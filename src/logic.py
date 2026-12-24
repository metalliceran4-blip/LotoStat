# -*- coding: utf-8 -*-
"""Calculs statistiques (sans interface)."""
from collections import Counter
from itertools import combinations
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
def _z(vals):
    m=sum(vals)/len(vals); sd=(sum((v-m)**2 for v in vals)/len(vals))**0.5
    return [(v-m)/sd if sd>1e-12 else 0.0 for v in vals]
def _profil_ok(c,lo,hi):
    return sum(x%2 for x in c) in (2,3) and sum(1 for x in c if x<=24) in (2,3) and lo<=sum(c)<=hi
def stat_result(data,jeu,date_iso):
    """Logique consensus : 3 indicateurs (frequence totale, frequence recente, retard) combines a poids egaux,
    puis meilleure grille parmi les 15 meilleurs numeros respectant le profil typique des tirages historiques
    (2-3 impairs, 2-3 numeros <= 24, somme dans la plage centrale 10%-90%). Historique STRICTEMENT avant la date."""
    d=[x for x in data if in_selection(jeu,x["jeu"]) and x["format"]=="nouveau" and x["date"]<date_iso]
    if not d: return None
    d.sort(key=lambda x:x["date"])  # tri stable : ordre chronologique meme en regroupant plusieurs jeux
    n=len(d)
    cnt=[0]*64; wf=[0.0]*64; last=[-1]*64; cch=[0]*64; wch=[0.0]*64; lch=[-1]*64; sums=[]
    for i,t in enumerate(d):
        w=0.995**(n-1-i)
        for x in t["numbers"]: cnt[x]+=1; wf[x]+=w; last[x]=i
        cch[t["extra"]]+=1; wch[t["extra"]]+=w; lch[t["extra"]]=i
        sums.append(sum(t["numbers"]))
    zf=_z([float(cnt[x]) for x in range(1,50)]); zw=_z([wf[x] for x in range(1,50)]); zr=_z([float(n-1-last[x]) for x in range(1,50)])
    score={x:(zf[x-1]+zw[x-1]+zr[x-1])/3 for x in range(1,50)}
    ss=sorted(sums); lo=ss[int(0.10*(len(ss)-1))]; hi=ss[int(0.90*(len(ss)-1))]
    cands=sorted(range(1,50),key=lambda x:(-score[x],x))[:15]
    best=None; bs=None
    for c in combinations(cands,5):
        if not _profil_ok(c,lo,hi): continue
        ts=sum(score[x] for x in c)
        if bs is None or ts>bs: best=c; bs=ts
    best=sorted(best) if best else sorted(cands[:5])
    cz=[_z([float(cch[x]) for x in range(1,11)]),_z([wch[x] for x in range(1,11)]),_z([float(n-1-lch[x]) for x in range(1,11)])]
    cs={x:(cz[0][x-1]+cz[1][x-1]+cz[2][x-1])/3 for x in range(1,11)}
    bc=sorted(range(1,11),key=lambda x:(-cs[x],x))[0]
    conf=sum(1 for t in d if _profil_ok(t["numbers"],lo,hi))/n
    f_nums=(sum(cnt[x] for x in best)/5/n)/(5/49); f_ch=(cch[bc]/n)/(1/10)
    return {"best":best,"bc":bc,"sc":score,"n":n,"f_nums":f_nums,"f_ch":f_ch,
            "somme":sum(best),"impairs":sum(x%2 for x in best),"bas":sum(1 for x in best if x<=24),"conf":conf,"lo":lo,"hi":hi}
def facteur_text(r):
    p=100/COMBI
    return [f"Profil : somme {r['somme']} (plage typique {r['lo']}-{r['hi']}), {r['impairs']} impairs, {r['bas']} numeros <= 24",
            f"   (ce profil est celui de {r['conf']*100:.0f}% des tirages historiques)",
            f"Facteur de frequence des 5 numeros : x{r['f_nums']:.2f}",
            f"   (ils sortent en moyenne {abs(r['f_nums']-1)*100:.0f}% {'plus' if r['f_nums']>=1 else 'moins'} souvent que la moyenne)",
            f"Facteur de frequence du numero Chance : x{r['f_ch']:.2f}",
            "Facteur de chance REEL de gagner : x1.00",
            f"   (toute grille a la meme probabilite : 1 sur {sp(COMBI)} = {p:.7f} %)"]
def backtest(data,jeu,depuis="2019-11-04",pas=1,progress=None):
    """Compare la logique au hasard : pour chaque tirage, grille calculee avec le seul passe."""
    cible=sorted([x for x in data if in_selection(jeu,x["jeu"]) and x["format"]=="nouveau" and x["date"]>=depuis],key=lambda x:x["date"])[::max(1,pas)]
    hits=0; chance=0; n=0
    for k,t in enumerate(cible):
        r=stat_result(data,jeu,t["date"])
        if not r: continue
        hits+=len(set(r["best"])&set(t["numbers"])); chance+=int(r["bc"]==t["extra"]); n+=1
        if progress and k%20==0: progress(k,len(cible))
    if n==0: return None
    mean=hits/n; att=25/49; var=5*(5/49)*(44/49)*(44/48); z=(mean-att)/((var/n)**0.5)
    return {"n":n,"moyenne":mean,"attendu":att,"chance":chance/n,"z":z}
def fr_date(s):
    try:
        d=datetime.strptime(s,"%Y-%m-%d"); return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month-1].lower()} {d.year}"
    except Exception: return s
