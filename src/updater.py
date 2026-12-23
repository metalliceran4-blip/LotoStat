# -*- coding: utf-8 -*-
"""Verification et installation des mises a jour du logiciel via GitHub Releases (sans tkinter)."""
import hashlib, json, os, re, subprocess, tempfile, urllib.request
UA={"User-Agent":"LotoStats-Updater","Accept":"application/vnd.github+json"}

def parse_version(s):
    m=re.match(r"^\s*v?(\d+)\.(\d+)\.(\d+)",s or "")
    return tuple(int(x) for x in m.groups()) if m else None
def is_newer(latest,current):
    a,b=parse_version(latest),parse_version(current)
    return bool(a and b and a>b)
def _get(url,timeout=20):
    req=urllib.request.Request(url,headers=UA)
    with urllib.request.urlopen(req,timeout=timeout) as r: return r.read()
def latest_release(repo):
    return json.loads(_get(f"https://api.github.com/repos/{repo}/releases/latest").decode("utf-8"))
def pick_installer(release):
    inst=sha=None
    for a in release.get("assets",[]):
        n=a.get("name","")
        if n.startswith("LotoStats-Setup") and n.endswith(".exe"): inst=a
    if inst:
        for a in release.get("assets",[]):
            if a.get("name")==inst["name"]+".sha256": sha=a
    return inst,sha
def check(repo,current):
    """Retourne None si a jour, sinon dict(tag, notes, url, sha_url, name)."""
    rel=latest_release(repo); tag=rel.get("tag_name","")
    if not is_newer(tag,current): return None
    inst,sha=pick_installer(rel)
    if not inst: raise RuntimeError(f"Version {tag} publiee sans installateur.")
    return {"tag":tag,"notes":(rel.get("body") or "")[:600],"url":inst["browser_download_url"],"name":inst["name"],"sha_url":sha["browser_download_url"] if sha else None}
def download(info,progress=lambda p:None):
    if not info["url"].startswith("https://github.com/"): raise RuntimeError("URL de telechargement inattendue.")
    dest=os.path.join(tempfile.gettempdir(),info["name"])
    req=urllib.request.Request(info["url"],headers=UA); h=hashlib.sha256()
    with urllib.request.urlopen(req,timeout=60) as r, open(dest,"wb") as f:
        total=int(r.headers.get("Content-Length") or 0); done=0
        while True:
            b=r.read(65536)
            if not b: break
            f.write(b); h.update(b); done+=len(b)
            if total: progress(done*100//total)
    if info.get("sha_url"):
        expected=_get(info["sha_url"]).decode("utf-8","ignore").split()[0].strip().lower()
        if expected!=h.hexdigest().lower():
            os.remove(dest); raise RuntimeError("Somme de controle SHA-256 invalide : installation annulee.")
    return dest
def run_installer(path):
    subprocess.Popen([path,"/SILENT","/CLOSEAPPLICATIONS"],close_fds=True)
