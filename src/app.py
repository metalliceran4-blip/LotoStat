# -*- coding: utf-8 -*-
"""LotoStats - interface type application FDJ, tirage statistique par date, mises a jour des tirages
et du logiciel (GitHub Releases). Le Loto est un jeu de hasard : aucune analyse ne predit les tirages."""
import calendar, csv, json, logging, os, queue, sys, threading, random, tkinter as tk
from tkinter import filedialog, messagebox, ttk
from collections import Counter
from datetime import datetime, date
import fdj_update as fu, updater, version
from logic import backtest, COMBI, JOURS, MOIS, sp, stat_result, facteur_text, fr_date, groupe, in_selection, GROUPE_GRANDS

def resource_path(name):
    here=os.path.dirname(os.path.abspath(__file__))
    for b in (getattr(sys,"_MEIPASS",None),here,os.path.join(here,"..","data"),os.path.join(here,"..","assets")):
        if b and os.path.exists(os.path.join(b,name)): return os.path.join(b,name)
    return os.path.join(here,name)
# Donnees utilisateur dans %APPDATA% : "C:\Program Files" n'est pas inscriptible sans droits admin
APP_DIR=os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"),"LotoStats")
os.makedirs(APP_DIR,exist_ok=True)
LOG_FILE=os.path.join(APP_DIR,"lotostats.log")
logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",handlers=[logging.FileHandler(LOG_FILE,encoding="utf-8")])
logging.info("Demarrage LotoStats %s (depot=%s)",version.__version__,version.REPO)
USER_FILE=os.path.join(APP_DIR,"donnees_loto_utilisateur.json")
SET_FILE=os.path.join(APP_DIR,"reglages_loto.json")
JEUX_FULL=["Loto","Super Loto","Grand Loto","Grand Loto de Noel"]
JEUX=["Loto",GROUPE_GRANDS]   # Super Loto + Grand Loto + Grand Loto de Noel regroupes
JEU_COL={"Grands Lotos":"#7b2d8b","Loto":"#00b9f1","Super Loto":"#7b2d8b","Grand Loto":"#f5a300","Grand Loto de Noel":"#d71920"}
THEMES={
 "FDJ App":{"bg":"#f2f3f8","card":"#ffffff","top":"#262a85","text":"#1b1d4a","muted":"#6b6f99","chance":"#e63946","nav":"#ffffff","field":"#e6e8f4","accent":"#262a85"},
 "Nuit":{"bg":"#0b1020","card":"#161d33","top":"#1a2347","text":"#e5e7eb","muted":"#94a3b8","chance":"#ef4444","nav":"#111827","field":"#1f2937","accent":"#38bdf8"},
 "Clair":{"bg":"#ffffff","card":"#f4f6fb","top":"#e2001a","text":"#111827","muted":"#6b7280","chance":"#e2001a","nav":"#f4f6fb","field":"#e5e7eb","accent":"#e2001a"},
 "Violet":{"bg":"#1a1033","card":"#2a1b4d","top":"#3b2a66","text":"#ede9fe","muted":"#c4b5fd","chance":"#f472b6","nav":"#2a1b4d","field":"#3b2a66","accent":"#a78bfa"},
}
PRIX=2.20; TRJ=0.5435

def load_all():
    with open(resource_path("donnees_loto.json"),"r",encoding="utf-8") as f: d=json.load(f)
    user=[]
    if os.path.exists(USER_FILE):
        with open(USER_FILE,"r",encoding="utf-8") as f: user=json.load(f)
    merged,_=fu.merge(d,user); return merged,user
def save_user(r):
    with open(USER_FILE,"w",encoding="utf-8") as f: json.dump(r,f,ensure_ascii=False)
def load_settings():
    try:
        with open(SET_FILE,"r",encoding="utf-8") as f: return json.load(f)
    except Exception: return {"auto":True,"auto_app":True,"derniere_maj":""}
def save_settings(s):
    with open(SET_FILE,"w",encoding="utf-8") as f: json.dump(s,f)

class CalPopup(tk.Toplevel):
    """Calendrier style Windows."""
    def __init__(self,app,var):
        super().__init__(app); self.var=var; th=self.th=app.th
        self.title("Calendrier"); self.resizable(False,False); self.configure(bg=th["card"]); self.transient(app)
        try: d=datetime.strptime(var.get().strip(),"%Y-%m-%d").date()
        except Exception: d=date.today()
        self.sel=d; self.y,self.m=d.year,d.month; self.view="days"
        self.geometry(f"+{app.winfo_pointerx()}+{app.winfo_pointery()}"); self.render()
        try: self.grab_set()
        except Exception: pass
    def b(self,p,t,c,w=3,bg=None,fg=None,bold=False):
        return tk.Button(p,text=t,command=c,width=w,relief="flat",bg=bg or self.th["field"],fg=fg or self.th["text"],activebackground=self.th["accent"],activeforeground="white",font=("Segoe UI",10,"bold" if bold else "normal"),cursor="hand2")
    def render(self):
        for w in self.winfo_children(): w.destroy()
        th=self.th; head=tk.Frame(self,bg=th["card"]); head.pack(fill="x",padx=8,pady=(8,4))
        self.b(head,"«",lambda:self.shift(-12)).pack(side="left",padx=1); self.b(head,"‹",lambda:self.shift(-1)).pack(side="left",padx=1)
        self.b(head,f"{MOIS[self.m-1]} {self.y}",self.toggle,w=16,bold=True).pack(side="left",padx=4)
        self.b(head,"›",lambda:self.shift(1)).pack(side="left",padx=1); self.b(head,"»",lambda:self.shift(12)).pack(side="left",padx=1)
        grid=tk.Frame(self,bg=th["card"]); grid.pack(padx=8,pady=4)
        if self.view=="months":
            for i,mn in enumerate(MOIS):
                self.b(grid,mn[:4],lambda i=i:self.set_month(i+1),w=7,bg=th["accent"] if i+1==self.m else None,fg="white" if i+1==self.m else None).grid(row=i//3,column=i%3,padx=2,pady=2)
        else:
            for c,dn in enumerate("LMMJVSD"): tk.Label(grid,text=dn,bg=th["card"],fg=th["muted"],width=4,font=("Segoe UI",9,"bold")).grid(row=0,column=c)
            today=date.today()
            for r,week in enumerate(calendar.Calendar(0).monthdayscalendar(self.y,self.m),1):
                for c,day in enumerate(week):
                    if not day: continue
                    dd=date(self.y,self.m,day); s=(dd==self.sel); t=(dd==today)
                    self.b(grid,str(day),lambda d=day:self.pick(d),w=4,bg=th["accent"] if s else None,fg="white" if s else (th["chance"] if t else None),bold=s or t).grid(row=r,column=c,padx=1,pady=1)
        foot=tk.Frame(self,bg=th["card"]); foot.pack(fill="x",padx=8,pady=(4,8))
        self.b(foot,"Aujourd'hui",self.today,w=12,bg=th["accent"],fg="white").pack(side="left"); self.b(foot,"Fermer",self.destroy,w=8).pack(side="right")
    def shift(self,n): t=self.y*12+(self.m-1)+n; self.y,self.m=t//12,t%12+1; self.render()
    def toggle(self): self.view="months" if self.view=="days" else "days"; self.render()
    def set_month(self,m): self.m=m; self.view="days"; self.render()
    def pick(self,d): self.var.set(f"{self.y:04d}-{self.m:02d}-{d:02d}"); self.destroy()
    def today(self): self.var.set(date.today().strftime("%Y-%m-%d")); self.destroy()

class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title(f"LotoStats {version.__version__}"); self.geometry("520x900"); self.minsize(420,720)
        self.tn=tk.StringVar(value="FDJ App"); self.th=THEMES["FDJ App"]
        self.data,self.user=load_all(); self.settings=load_settings()
        t=date.today().strftime("%Y-%m-%d")
        self.jeu=tk.StringVar(value="Loto"); self.jeu_add=tk.StringVar(value="Loto"); self.fj=tk.StringVar(value="Tous les jeux"); self.fd=tk.StringVar()
        self.date=tk.StringVar(value=t); self.pdate=tk.StringVar(value=t); self.sdate=tk.StringVar(value=t)
        self.chance=tk.StringVar(); self.nums=[tk.StringVar() for _ in range(5)]
        self.second=tk.BooleanVar(value=False); self.cout2=tk.StringVar(value="0")
        self.n7=[tk.StringVar() for _ in range(7)]; self.n7opt=tk.BooleanVar(value=False)
        self.n7p=tk.StringVar(value="2"); self.n7g=tk.StringVar(value="0")
        self.auto=tk.BooleanVar(value=bool(self.settings.get("auto",True)))
        self.auto_app=tk.BooleanVar(value=bool(self.settings.get("auto_app",True)))
        self.status=tk.StringVar(value="Pret."); self.q=queue.Queue(); self.busy=False
        self.tab="a"; self.balls=[]; self.anim=False; self.last=None; self.last_errs=[]; self.pending=None
        st=ttk.Style(self); st.theme_use("clam"); st.configure("Treeview",rowheight=26,borderwidth=0)
        try: self.iconbitmap(resource_path("lotostats.ico"))
        except Exception: pass
        self.build(); self.after(300,self.poll)
        if self.auto.get(): self.after(1200,self.update_online)
        if self.auto_app.get(): self.after(2500,lambda:self.check_app(False))

    # ----- mise a jour des tirages -----
    def update_online(self):
        if self.busy: return
        self.busy=True; self.status.set("Mise a jour des tirages...")
        def work():
            try: rows,errs=fu.fetch_updates(lambda s:self.q.put(("log",s))); self.q.put(("done",rows,errs))
            except Exception as e: self.q.put(("done",[],[str(e)]))
        threading.Thread(target=work,daemon=True).start()
    def apply_update(self,rows,errs):
        self.busy=False; self.last_errs=errs
        for e in errs: logging.warning("Tirages : %s",e)
        if rows:
            self.data,added=fu.merge(self.data,rows)
            if added: self.user,_=fu.merge(self.user,added); save_user(self.user)
            self.settings["derniere_maj"]=datetime.now().strftime("%Y-%m-%d %H:%M"); save_settings(self.settings)
            self.status.set(f"Tirages mis a jour : {len(added)} nouveau(x)."+(f" ({len(errs)} avertissement(s))" if errs else "")); self.build()
        else: self.status.set("Mise a jour des tirages impossible : "+(errs[0] if errs else "aucune donnee"))
    def import_zip(self):
        paths=filedialog.askopenfilenames(filetypes=[("Archives FDJ","*.zip"),("CSV","*.csv")])
        if not paths: return
        total=[]
        for p in paths:
            try:
                name=os.path.basename(p).lower(); j=self.jeu.get()
                if j==GROUPE_GRANDS: j="Grand Loto"
                if "super" in name: j="Super Loto"
                elif "grand" in name and "noel" in name: j="Grand Loto de Noel"
                elif "grand" in name: j="Grand Loto"
                if p.lower().endswith(".zip"): total+=fu.parse_zip_bytes(open(p,"rb").read(),j)
                else:
                    import zipfile,io
                    b=io.BytesIO()
                    with zipfile.ZipFile(b,"w") as z: z.writestr("x.csv",open(p,"rb").read())
                    total+=fu.parse_zip_bytes(b.getvalue(),j)
            except Exception as e: messagebox.showerror("Erreur",f"{os.path.basename(p)} : {e}")
        if total: self.apply_update(total,[])
        else: messagebox.showwarning("Import","Aucun tirage lu.")
    def toggle_auto(self): self.settings["auto"]=bool(self.auto.get()); self.settings["auto_app"]=bool(self.auto_app.get()); save_settings(self.settings)

    # ----- mise a jour du logiciel (GitHub Releases) -----
    def check_app(self,manual):
        if not version.REPO:
            if manual: messagebox.showinfo("Mises a jour","Version de developpement : aucun depot GitHub configure.\nLes versions publiees par GitHub Actions verifient automatiquement les mises a jour.")
            return
        self.status.set("Recherche d'une mise a jour du logiciel...")
        def work():
            try: self.q.put(("app",updater.check(version.REPO,version.__version__),manual,None))
            except Exception as e: self.q.put(("app",None,manual,str(e)))
        threading.Thread(target=work,daemon=True).start()
    def on_app_check(self,info,manual,err):
        if err:
            logging.error("Verification logiciel : %s",err)
            self.status.set("Verification du logiciel impossible."); 
            if manual: messagebox.showwarning("Mises a jour",f"Verification impossible :\n{err}")
            return
        if not info:
            self.status.set(f"Logiciel a jour (version {version.__version__}).")
            if manual: messagebox.showinfo("Mises a jour",f"Vous utilisez la derniere version ({version.__version__}).")
            return
        self.status.set(f"Version {info['tag']} disponible.")
        if messagebox.askyesno("Mise a jour disponible",f"Version {info['tag']} disponible (actuelle : {version.__version__}).\n\n{info['notes']}\n\nTelecharger et installer maintenant ?\n(L'application va se fermer puis se relancer.)"):
            self.status.set("Telechargement de la mise a jour...")
            def work():
                try: self.q.put(("appdl",updater.download(info,lambda p:self.q.put(("log",f"Telechargement : {p}%"))),None))
                except Exception as e: self.q.put(("appdl",None,str(e)))
            threading.Thread(target=work,daemon=True).start()
    def poll(self):
        try:
            while True:
                m=self.q.get_nowait()
                if m[0]=="log": self.status.set(m[1])
                elif m[0]=="done": self.apply_update(m[1],m[2])
                elif m[0]=="app": self.on_app_check(m[1],m[2],m[3])
                elif m[0]=="bt": self.show_backtest(m[1],m[2])
                elif m[0]=="appdl":
                    if m[2]: logging.error("Telechargement mise a jour : %s",m[2]); messagebox.showerror("Mise a jour",m[2]); self.status.set("Echec de la mise a jour.")
                    else: updater.run_installer(m[1]); self.destroy(); return
        except queue.Empty: pass
        self.after(300,self.poll)

    # ----- widgets -----
    def btn(self,p,t,c,bg=None,fg="white"):
        return tk.Button(p,text=t,command=c,bg=bg or self.th["accent"],fg=fg,relief="flat",font=("Segoe UI",10,"bold"),pady=8,padx=12,cursor="hand2",activebackground=self.th["field"],activeforeground=self.th["text"])
    def ent(self,p,v,w): return tk.Entry(p,textvariable=v,width=w,bg=self.th["field"],fg=self.th["text"],insertbackground=self.th["text"],relief="flat",font=("Segoe UI",11),justify="center")
    def datefield(self,p,var):
        f=tk.Frame(p,bg=p.cget("bg")); self.ent(f,var,11).pack(side="left")
        tk.Button(f,text="📅",command=lambda:CalPopup(self,var),relief="flat",bg=self.th["accent"],fg="white",font=("Segoe UI",11),cursor="hand2",padx=6).pack(side="left",padx=4); return f
    def lbl(self,p,t,size=10,bold=False,muted=False,bg=None):
        return tk.Label(p,text=t,bg=bg or self.th["bg"],fg=self.th["muted"] if muted else self.th["text"],font=("Segoe UI",size,"bold" if bold else "normal"))
    def radio(self,p,t,var,val): return tk.Radiobutton(p,text=t,variable=var,value=val,bg=self.th["card"],fg=self.th["text"],selectcolor=self.th["field"],activebackground=self.th["card"],activeforeground=self.th["text"],font=("Segoe UI",9))
    def check(self,p,t,var,cmd=None): return tk.Checkbutton(p,text=t,variable=var,command=cmd,bg=self.th["card"],fg=self.th["text"],selectcolor=self.th["field"],activebackground=self.th["card"],activeforeground=self.th["text"],font=("Segoe UI",10,"bold"))
    def ball(self,parent,txt,color,size=34):
        c=tk.Canvas(parent,width=size,height=size,bg=parent.cget("bg"),highlightthickness=0)
        c.create_oval(2,2,size-2,size-2,fill=color,outline=""); c.create_text(size/2,size/2,text=txt,fill="white",font=("Segoe UI",int(size*0.33),"bold")); return c
    def balls_row(self,parent,nums,extra,color):
        row=tk.Frame(parent,bg=parent.cget("bg"))
        for n in nums: self.ball(row,f"{n}",color).pack(side="left",padx=3)
        if extra is not None:
            tk.Label(row,text="chance",bg=parent.cget("bg"),fg=self.th["muted"],font=("Segoe UI",7)).pack(side="left",padx=(8,2)); self.ball(row,f"{extra}",self.th["chance"]).pack(side="left",padx=2)
        return row

    # ----- structure -----
    def build(self):
        for w in self.winfo_children():
            if not isinstance(w,tk.Toplevel): w.destroy()
        th=self.th; self.configure(bg=th["bg"])
        top=tk.Frame(self,bg=th["top"],height=58); top.pack(side="top",fill="x"); top.pack_propagate(False)
        tk.Label(top,text="FDJ",bg=th["top"],fg="white",font=("Segoe UI",20,"bold italic")).pack(side="left",padx=16)
        tk.Label(top,text=f"LotoStats  v{version.__version__}",bg=th["top"],fg="#9ad8ff",font=("Segoe UI",11)).pack(side="left")
        tk.Button(top,text="⟳ Tirages",command=self.update_online,bg="#dfe6ff",fg="#262a85",relief="flat",font=("Segoe UI",9,"bold"),cursor="hand2").pack(side="right",padx=10)
        cb=ttk.Combobox(top,textvariable=self.tn,values=list(THEMES.keys()),state="readonly",width=8); cb.pack(side="right"); cb.bind("<<ComboboxSelected>>",lambda e:self.change_theme())
        bar=tk.Frame(self,bg=th["card"],height=24); bar.pack(side="top",fill="x"); bar.pack_propagate(False)
        tk.Label(bar,textvariable=self.status,bg=th["card"],fg=th["muted"],font=("Segoe UI",8),anchor="w").pack(side="left",padx=12)
        tk.Label(bar,text=f"{len(self.data)} tirages",bg=th["card"],fg=th["muted"],font=("Segoe UI",8,"bold")).pack(side="right",padx=12)
        nav=tk.Frame(self,bg=th["nav"],height=64); nav.pack(side="bottom",fill="x"); nav.pack_propagate(False)
        for k,t,ic in [("a","Tirage","●"),("c","Analyse","❖"),("r","Résultats","◎"),("h","Historique","↺"),("m","Mon espace","☺")]:
            sel=(k==self.tab)
            tk.Button(nav,text=f"{ic}\n{t}",command=lambda k=k:self.go(k),relief="flat",bg=th["nav"],fg=th["accent"] if sel else th["muted"],font=("Segoe UI",9,"bold" if sel else "normal"),activebackground=th["field"],cursor="hand2",borderwidth=0).pack(side="left",fill="both",expand=True)
        self.body=tk.Frame(self,bg=th["bg"]); self.body.pack(fill="both",expand=True)
        {"a":self.p_tirage,"c":self.p_analyse,"r":self.p_resultats,"h":self.p_hist,"m":self.p_espace}[self.tab]()
    def change_theme(self): self.th=THEMES[self.tn.get()]; self.build()
    def go(self,k): self.tab=k; self.anim=False; self.build()
    def scroll_body(self):
        cv=tk.Canvas(self.body,bg=self.th["bg"],highlightthickness=0); sb=ttk.Scrollbar(self.body,orient="vertical",command=cv.yview)
        inner=tk.Frame(cv,bg=self.th["bg"]); inner.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")))
        win=cv.create_window((0,0),window=inner,anchor="nw"); cv.configure(yscrollcommand=sb.set)
        cv.bind("<Configure>",lambda e:cv.itemconfig(win,width=e.width)); cv.bind_all("<MouseWheel>",lambda e:cv.yview_scroll(int(-e.delta/120),"units"))
        cv.pack(side="left",fill="both",expand=True); sb.pack(side="right",fill="y"); return inner
    def card(self,parent,jeu,txt):
        col=JEU_COL.get(jeu,self.th["accent"]); wrap=tk.Frame(parent,bg=self.th["bg"]); wrap.pack(fill="x",padx=14,pady=8)
        head=tk.Frame(wrap,bg=col); head.pack(fill="x")
        tk.Label(head,text=jeu.upper(),bg=col,fg="white",font=("Segoe UI",12,"bold italic")).pack(side="left",padx=12,pady=6)
        tk.Label(head,text=txt,bg=col,fg="white",font=("Segoe UI",9,"bold")).pack(side="right",padx=12)
        body=tk.Frame(wrap,bg=self.th["card"],padx=12,pady=12); body.pack(fill="x"); return body,col
    def jeu_choice(self,p,var=None,values=None):
        r=tk.Frame(p,bg=self.th["card"]); r.pack(fill="x")
        for j in (values or JEUX): self.radio(r,j,var or self.jeu,j).pack(side="left",padx=4)

    # ----- pages -----
    def p_tirage(self):
        inner=self.scroll_body()
        self.lbl(inner,"Tirage statistique",18,True).pack(anchor="w",padx=16,pady=(12,0))
        self.lbl(inner,"Logique consensus : frequence + recence + retard, profil typique. Se recalcule a chaque nouveau tirage.",9,muted=True).pack(anchor="w",padx=16)
        body,col=self.card(inner,self.jeu.get(),"Machine de tirage"); self.jeu_choice(body)
        r=tk.Frame(body,bg=self.th["card"]); r.pack(fill="x",pady=8)
        self.lbl(r,"Date du tirage :",bg=self.th["card"]).pack(side="left",padx=(0,6)); self.datefield(r,self.sdate).pack(side="left")
        self.cv=tk.Canvas(body,height=190,bg=self.th["card"],highlightthickness=0); self.cv.pack(fill="x"); self.cv.bind("<Configure>",lambda e:self.draw(self.balls or None))
        b=tk.Frame(body,bg=self.th["card"]); b.pack(fill="x",pady=6)
        self.btn(b,"Lancer le tirage",self.launch).pack(side="left",padx=(0,6)); self.btn(b,"Ajouter a l'historique",self.add_last,"#00953b").pack(side="left")
        self.res=tk.Label(body,text="",bg=self.th["card"],fg=self.th["text"],font=("Consolas",9),justify="left",anchor="w"); self.res.pack(anchor="w",pady=4)
        if self.last: self.res.config(text=self.last["txt"])
    def p_analyse(self):
        inner=self.scroll_body(); self.lbl(inner,"Analyse",18,True).pack(anchor="w",padx=16,pady=(12,0))
        body,col=self.card(inner,self.jeu.get(),"Analyse par date"); self.jeu_choice(body)
        r2=tk.Frame(body,bg=self.th["card"]); r2.pack(fill="x",pady=8)
        self.lbl(r2,"Date :",bg=self.th["card"]).pack(side="left",padx=(0,6)); self.datefield(r2,self.pdate).pack(side="left")
        self.btn(body,"Calculer la grille la plus probable",self.proba).pack(fill="x",pady=2)
        self.btn(body,"Ajouter cette grille au tirage choisi",self.add_best,"#00953b").pack(fill="x",pady=2)
        self.pbox=tk.Frame(body,bg=self.th["card"]); self.pbox.pack(fill="x",pady=6)
        self.pt=tk.Text(body,height=16,bg=self.th["field"],fg=self.th["text"],font=("Consolas",9),relief="flat"); self.pt.pack(fill="x")
        bv,_=self.card(inner,"Loto","Verification historique")
        self.lbl(bv,"Compare la logique au hasard sur les tirages passes (grille calculee avec le seul passe).",9,muted=True,bg=self.th["card"]).pack(anchor="w")
        self.btn(bv,"Lancer la verification (jeu choisi)",self.run_backtest).pack(fill="x",pady=4)
        self.bt=tk.Text(bv,height=8,bg=self.th["field"],fg=self.th["text"],font=("Consolas",9),relief="flat"); self.bt.pack(fill="x")
        body2,_=self.card(inner,"Grand Loto de Noel","Option 2nd tirage")
        self.check(body2,"Activer 2nd tirage",self.second,self.conseil).pack(anchor="w")
        r3=tk.Frame(body2,bg=self.th["card"]); r3.pack(fill="x",pady=4)
        self.lbl(r3,"Surcout eventuel (EUR) :",bg=self.th["card"]).pack(side="left"); self.ent(r3,self.cout2,5).pack(side="left",padx=6); self.btn(r3,"Recalculer",self.conseil).pack(side="left")
        self.sec=tk.Text(body2,height=9,bg=self.th["field"],fg=self.th["text"],font=("Consolas",9),relief="flat"); self.sec.pack(fill="x",pady=4); self.conseil()
        body3,_=self.card(inner,"Super Loto","NUMERO7"); self.lbl(body3,"7 chiffres (0 a 9) :",bg=self.th["card"],bold=True).pack(anchor="w")
        r4=tk.Frame(body3,bg=self.th["card"]); r4.pack(fill="x",pady=4)
        for v in self.n7: self.ent(r4,v,3).pack(side="left",padx=2)
        self.check(body3,"Option + ou - 1 (mise x2)",self.n7opt).pack(anchor="w")
        r6=tk.Frame(body3,bg=self.th["card"]); r6.pack(fill="x")
        self.lbl(r6,"Mise (EUR):",bg=self.th["card"]).pack(side="left"); self.ent(r6,self.n7p,4).pack(side="left",padx=4)
        self.lbl(r6,"Gain 1er/dernier (EUR):",bg=self.th["card"]).pack(side="left"); self.ent(r6,self.n7g,4).pack(side="left",padx=4)
        self.btn(body3,"Evaluer la rentabilite",self.evaln7).pack(fill="x",pady=4)
        self.nt=tk.Text(body3,height=12,bg=self.th["field"],fg=self.th["text"],font=("Consolas",9),relief="flat"); self.nt.pack(fill="x")
        self.nt.insert("1.0","Hypothese : chiffres 0 a 9 (a verifier dans le reglement FDJ).")
    def p_resultats(self):
        inner=self.scroll_body(); self.lbl(inner,"Résultats",18,True).pack(anchor="w",padx=16,pady=(12,0))
        self.lbl(inner,f"Derniere mise a jour des tirages : {self.settings.get('derniere_maj') or 'jamais'}",9,muted=True).pack(anchor="w",padx=16)
        for jeu in JEUX:
            rows=[d for d in self.data if in_selection(jeu,d["jeu"]) and not d.get("genere")]
            if not rows:
                body,col=self.card(inner,jeu,"aucune donnee"); self.lbl(body,"Aucun tirage enregistre.",10,muted=True,bg=self.th["card"]).pack(anchor="w"); continue
            last=max(rows,key=lambda r:r["date"])
            body,col=self.card(inner,jeu,fr_date(last["date"])+("" if last["jeu"]==jeu else f" - {last['jeu']}"))
            self.balls_row(body,last["numbers"],last["extra"] if last["format"]=="nouveau" else None,col).pack(anchor="w")
            self.lbl(body,f"{len(rows)} tirages dans l'historique"+(" (Super Loto + Grand Loto + Grand Loto de Noel)" if jeu==GROUPE_GRANDS else ""),9,muted=True,bg=self.th["card"]).pack(anchor="w",pady=(8,0))
        self.lbl(inner,"Jouer comporte des risques : endettement, isolement, dependance. Appel 09 74 75 13 13 (non surtaxe).",8,muted=True).pack(padx=16,pady=14)
    def p_hist(self):
        f=tk.Frame(self.body,bg=self.th["bg"],padx=12,pady=10); f.pack(fill="both",expand=True); self.lbl(f,"Historique",18,True).pack(anchor="w")
        fl=tk.Frame(f,bg=self.th["bg"]); fl.pack(fill="x",pady=6)
        cb=ttk.Combobox(fl,textvariable=self.fj,values=["Tous les jeux"]+JEUX,state="readonly",width=16); cb.pack(side="left"); cb.bind("<<ComboboxSelected>>",lambda e:self.fill_tree())
        self.datefield(fl,self.fd).pack(side="left",padx=6); self.btn(fl,"Filtrer",self.fill_tree).pack(side="left"); self.btn(fl,"X",self.reset,"#667085").pack(side="left",padx=4)
        self.cnt=self.lbl(f,"",9,muted=True); self.cnt.pack(anchor="w")
        self.tree=ttk.Treeview(f,columns=("date","jeu","numeros","extra"),show="headings")
        for c,t,w in [("date","Date",90),("jeu","Jeu",90),("numeros","Numeros",170),("extra","Ch.",40)]: self.tree.heading(c,text=t); self.tree.column(c,width=w,anchor="center")
        sc=ttk.Scrollbar(f,orient="vertical",command=self.tree.yview); self.tree.configure(yscrollcommand=sc.set)
        self.tree.pack(side="left",fill="both",expand=True); sc.pack(side="right",fill="y"); self.fill_tree()
    def p_espace(self):
        inner=self.scroll_body(); self.lbl(inner,"Mon espace",18,True).pack(anchor="w",padx=16,pady=(12,0))
        b0,_=self.card(inner,"Loto","Logiciel")
        self.lbl(b0,f"Version installee : {version.__version__}",11,True,bg=self.th["card"]).pack(anchor="w")
        self.lbl(b0,f"Depot : {version.REPO or '(non configure - version de developpement)'}",9,muted=True,bg=self.th["card"]).pack(anchor="w",pady=2)
        self.check(b0,"Verifier les mises a jour du logiciel au demarrage",self.auto_app,self.toggle_auto).pack(anchor="w")
        self.btn(b0,"Rechercher une mise a jour du logiciel",lambda:self.check_app(True)).pack(fill="x",pady=4)
        self.btn(b0,"Ouvrir le journal des erreurs (lotostats.log)",self.open_log,"#667085").pack(fill="x",pady=2)
        body0,_=self.card(inner,"Loto","Mise a jour des tirages")
        self.check(body0,"Mise a jour automatique des tirages au demarrage",self.auto,self.toggle_auto).pack(anchor="w")
        self.lbl(body0,f"Derniere mise a jour : {self.settings.get('derniere_maj') or 'jamais'}",9,muted=True,bg=self.th["card"]).pack(anchor="w",pady=4)
        self.btn(body0,"⟳ Mettre a jour les tirages (archives FDJ)",self.update_online).pack(fill="x",pady=2)
        self.btn(body0,"Importer une archive ZIP/CSV FDJ",self.import_zip,"#667085").pack(fill="x",pady=2)
        self.btn(body0,"Voir les details des erreurs",lambda:messagebox.showinfo("Details","\n".join(self.last_errs) if self.last_errs else "Aucune erreur."),"#667085").pack(fill="x",pady=2)
        body,_=self.card(inner,"Loto","Ajouter un tirage"); self.jeu_choice(body,self.jeu_add,JEUX_FULL)
        r2=tk.Frame(body,bg=self.th["card"]); r2.pack(fill="x",pady=6); self.datefield(r2,self.date).pack(side="left")
        r3=tk.Frame(body,bg=self.th["card"]); r3.pack(fill="x",pady=4)
        for v in self.nums: self.ent(r3,v,3).pack(side="left",padx=2)
        tk.Label(r3,text="+",bg=self.th["card"],fg=self.th["muted"]).pack(side="left"); self.ent(r3,self.chance,3).pack(side="left",padx=2)
        self.btn(body,"Ajouter le tirage",self.add).pack(fill="x",pady=2); self.btn(body,"Exporter CSV",self.export,"#667085").pack(fill="x",pady=2)
        b2,_=self.card(inner,GROUPE_GRANDS,"Statistiques du jeu choisi"); self.jeu_choice(b2); self.btn(b2,"Calculer",self.stats).pack(fill="x",pady=2)
        self.st=tk.Text(b2,height=18,bg=self.th["field"],fg=self.th["text"],font=("Consolas",9),relief="flat"); self.st.pack(fill="x")
        self.lbl(inner,f"Donnees utilisateur : {APP_DIR}",8,muted=True).pack(padx=16,pady=(8,0))
        self.lbl(inner,f"Journal : {LOG_FILE}",8,muted=True).pack(padx=16)
        self.lbl(inner,"Jouer comporte des risques : endettement, isolement, dependance.",8,muted=True).pack(padx=16,pady=12)

    # ----- logique -----
    def valid_date(self,s):
        try: datetime.strptime(s,"%Y-%m-%d"); return True
        except Exception: messagebox.showerror("Erreur","Date invalide. Utilise le calendrier ou le format AAAA-MM-JJ."); return False
    def result_text(self,jeu,d,r):
        return "\n".join([f"{jeu} - {fr_date(d)}"]+(["Regroupement : Super Loto + Grand Loto + Grand Loto de Noel"] if jeu==GROUPE_GRANDS else [])+[f"Base : {r['n']} tirages anterieurs (tout l'historique)","","Grille : "+" - ".join(f"{x:02d}" for x in r["best"])+f"  +  Chance {r['bc']}",""]+facteur_text(r)+["","Logique : consensus de 3 indicateurs (frequence totale, frequence recente,","retard) + profil typique. Ce n'est pas une prediction :","chaque tirage est independant."])
    def launch(self):
        d=self.sdate.get().strip()
        if not self.valid_date(d): return
        r=stat_result(self.data,self.jeu.get(),d)
        if not r: self.res.config(text=f"Aucun tirage au format actuel avant le {d} pour {self.jeu.get()}."); return
        if self.anim: return
        self.pending=(self.jeu.get(),d,r); self.anim=True; self.balls=[]; self.draw(); self.animate(); self.after(2200,self.finish)
    def finish(self):
        self.anim=False
        if not hasattr(self,"cv") or not self.pending: return
        try:
            jeu,d,r=self.pending; self.last={"jeu":jeu,"date":d,"r":r,"txt":self.result_text(jeu,d,r)}
            w=self.cv.winfo_width(); h=self.cv.winfo_height(); col=JEU_COL.get(jeu,"#00b9f1")
            self.draw([{"n":str(n),"x":w*(i+1)/7,"y":h/2,"vx":0,"vy":0,"c":col} for i,n in enumerate(r["best"])]+[{"n":str(r["bc"]),"x":w*6/7,"y":h/2,"vx":0,"vy":0,"c":self.th["chance"]}])
            self.res.config(text=self.last["txt"])
        except Exception: pass
    def add_last(self):
        if not self.last: messagebox.showinfo("Info","Lance d'abord un tirage."); return
        self.insert_grid(self.last["jeu"],self.last["date"],self.last["r"])
    def insert_grid(self,jeu,d,r):
        if any(groupe(t["jeu"])==groupe(jeu) and t["date"]==d for t in self.data):
            if not messagebox.askyesno("Remplacer ?",f"Un tirage {jeu} existe deja au {d}. Le remplacer par cette grille ?"): return
            self.data=[t for t in self.data if not(groupe(t["jeu"])==groupe(jeu) and t["date"]==d)]; self.user=[t for t in self.user if not(groupe(t["jeu"])==groupe(jeu) and t["date"]==d)]
        rec={"jeu":jeu,"date":d,"numbers":r["best"],"extra":r["bc"],"format":"nouveau","genere":True}
        self.data.append(rec); self.user.append(rec); save_user(self.user); self.data.sort(key=lambda x:(x["date"],x["jeu"]))
        messagebox.showinfo("Ajoute",f"{jeu} - {fr_date(d)}\n"+" - ".join(f"{x:02d}" for x in r["best"])+f"  +  {r['bc']}\n(remplace par le tirage officiel a la prochaine mise a jour)")
    def proba(self):
        d=self.pdate.get().strip()
        if not self.valid_date(d): return
        for w in self.pbox.winfo_children(): w.destroy()
        self.pt.delete("1.0","end"); r=stat_result(self.data,self.jeu.get(),d)
        if not r: self.pt.insert("1.0",f"Aucun tirage au format actuel avant le {d} pour {self.jeu.get()}."); return
        self.balls_row(self.pbox,r["best"],r["bc"],JEU_COL[self.jeu.get()]).pack(anchor="w")
        L=[self.result_text(self.jeu.get(),d,r),"","Top 10 numeros :"]+[f"  {x:02d} : score {r['sc'][x]:+.2f}" for x in sorted(range(1,50),key=lambda x:(r["sc"][x],-x),reverse=True)[:10]]
        self.pt.insert("1.0","\n".join(L))
    def add_best(self):
        d=self.pdate.get().strip()
        if not self.valid_date(d): return
        r=stat_result(self.data,self.jeu.get(),d)
        if not r: messagebox.showerror("Erreur","Aucun tirage anterieur pour ce jeu."); return
        self.insert_grid(self.jeu.get(),d,r); self.proba()
    def run_backtest(self):
        jeu=self.jeu.get(); self.bt.delete("1.0","end"); self.bt.insert("1.0","Calcul en cours (10 a 20 secondes)...")
        def work():
            try: r=backtest(self.data,jeu,pas=2)
            except Exception as e: r=None; logging.exception("backtest")
            self.q.put(("bt",jeu,r))
        threading.Thread(target=work,daemon=True).start()
    def open_log(self):
        try: os.startfile(LOG_FILE)
        except Exception as e: messagebox.showinfo("Journal",f"Fichier : {LOG_FILE}\n({e})")
    def show_backtest(self,jeu,r):
        try:
            self.bt.delete("1.0","end")
            if not r: self.bt.insert("1.0","Pas assez de tirages pour ce jeu."); return
            self.bt.insert("1.0","\n".join([f"{jeu} - {r['n']} tirages testes (1 sur 2 depuis nov. 2019)","",f"Bons numeros par tirage : {r['moyenne']:.3f}",f"Attendu au hasard       : {r['attendu']:.3f}",f"Numero Chance trouve     : {r['chance']*100:.1f}% (hasard : 10%)",f"Ecart : {r['z']:+.2f} ecart-type","","Entre -2 et +2 : indiscernable du hasard." if abs(r['z'])<2 else "Ecart notable : a verifier sur un autre echantillon."]))
        except Exception: pass
    def conseil(self):
        try: ex=float(self.cout2.get().replace(",",".")) if self.second.get() else 0.0
        except Exception: ex=0.0
        ev=PRIX*TRJ
        t=[f"Mise estimee : {PRIX+ex:.2f} EUR",f"TRJ Loto : {TRJ*100:.2f}%",f"Gain moyen espere : {ev:.2f} EUR pour {PRIX:.2f} EUR",f"Perte moyenne : {PRIX-ev:.2f} EUR",""]
        t+=(["2nd tirage ACTIVE : chance supplementaire de petits gains.",f"1er rang : 1 sur {sp(COMBI)}","CONCLUSION : jouer n'est PAS beneficiaire en moyenne."] if self.second.get() else ["2nd tirage DESACTIVE.",f"1er rang : 1 sur {sp(COMBI)}","CONCLUSION : jouer n'est pas beneficiaire en moyenne."])
        self.sec.delete("1.0","end"); self.sec.insert("1.0","\n".join(t))
    def evaln7(self):
        self.nt.delete("1.0","end")
        try:
            nums=[int(v.get()) for v in self.n7]
            if not all(0<=n<=9 for n in nums): raise ValueError("7 chiffres entre 0 et 9.")
            m=float(self.n7p.get().replace(",",".")); g=float(self.n7g.get().replace(",","."))
        except Exception as e: messagebox.showerror("Erreur",str(e)); return
        if self.n7opt.get(): m*=2
        p7=1/10**7; p1=1-(1-1/10)**2; ev=500000*p7+g*p1
        self.nt.insert("1.0","\n".join([f"Combinaison : {''.join(map(str,nums))}",f"Mise : {m:.2f} EUR","",f"P(7 dans l'ordre) = 1 sur {sp(10**7)}",f"P(premier OU dernier) = {p1*100:.1f}%","",f"Esperance totale : {ev:.4f} EUR pour {m:.2f} EUR",f"Rendement : {ev/m*100:.1f}%","","CONCLUSION : tres peu probable de gagner ;","tant que le rendement < 100%, jouer n'est pas rentable."]))
    def draw(self,balls=None):
        c=self.cv; c.delete("all"); w=c.winfo_width(); h=c.winfo_height()
        if w<10: return
        c.create_oval(10,8,w-10,h-8,fill=self.th["field"],outline=self.th["accent"],width=3)
        cols=[JEU_COL["Loto"],"#e63946","#f5a300","#00953b","#7b2d8b","#d71920"]
        if not balls: balls=[{"n":str(i+1),"x":random.uniform(50,w-50),"y":random.uniform(35,h-35),"vx":random.uniform(-4,4),"vy":random.uniform(-4,4),"c":cols[i%6]} for i in range(16)]
        for b in balls:
            c.create_oval(b["x"]-15,b["y"]-15,b["x"]+15,b["y"]+15,fill=b["c"],outline="white",width=2); c.create_text(b["x"],b["y"],text=b["n"],fill="white",font=("Segoe UI",9,"bold"))
        self.balls=balls
    def animate(self):
        if not self.anim or not hasattr(self,"cv"): return
        try: w=self.cv.winfo_width(); h=self.cv.winfo_height()
        except Exception: return
        for b in self.balls:
            b["x"]+=b["vx"]; b["y"]+=b["vy"]
            if b["x"]<35 or b["x"]>w-35: b["vx"]*=-1
            if b["y"]<30 or b["y"]>h-30: b["vy"]*=-1
        self.draw(self.balls); self.after(25,self.animate)
    def fill_tree(self):
        self.tree.delete(*self.tree.get_children()); rows=self.data
        if self.fj.get()!="Tous les jeux": rows=[r for r in rows if in_selection(self.fj.get(),r["jeu"])]
        if self.fd.get().strip(): rows=[r for r in rows if r["date"]==self.fd.get().strip()]
        for t in reversed(rows): self.tree.insert("","end",values=(t["date"],t["jeu"]+(" *" if t.get("genere") else "")," ".join(f"{n:02d}" for n in t["numbers"]),t["extra"]))
        self.cnt.config(text=f"{len(rows)} tirage(s)  (* = grille generee)")
    def reset(self): self.fj.set("Tous les jeux"); self.fd.set(""); self.fill_tree()
    def add(self):
        try:
            d=self.date.get().strip(); datetime.strptime(d,"%Y-%m-%d")
            nums=sorted(set(int(v.get()) for v in self.nums)); ch=int(self.chance.get())
            if len(nums)!=5 or not all(1<=n<=49 for n in nums): raise ValueError("5 numeros uniques entre 1 et 49.")
            if not 1<=ch<=10: raise ValueError("Numero Chance entre 1 et 10.")
            r={"jeu":self.jeu_add.get(),"date":d,"numbers":nums,"extra":ch,"format":"nouveau"}
            self.data,_=fu.merge(self.data,[r]); self.user,_=fu.merge(self.user,[r]); save_user(self.user); messagebox.showinfo("Ajoute",f"Tirage ajoute : {d}")
        except Exception as e: messagebox.showerror("Erreur",str(e))
    def stats(self):
        d=[x for x in self.data if in_selection(self.jeu.get(),x["jeu"]) and x["format"]=="nouveau"]; self.st.delete("1.0","end")
        if not d: self.st.insert("1.0","Aucun tirage au format actuel pour ce jeu."); return
        fr=Counter(); last={}
        for i,t in enumerate(d):
            for n in t["numbers"]: fr[n]+=1; last[n]=i
        self.st.insert("1.0","\n".join([f"{self.jeu.get()} | {len(d)} tirages","N  | sorties | retard"]+[f"{n:02d} | {fr.get(n,0):7d} | {len(d)-1-last.get(n,-1):6d}" for n in range(1,50)]))
    def export(self):
        p=filedialog.asksaveasfilename(defaultextension=".csv",initialfile="historique_loto.csv")
        if not p: return
        with open(p,"w",newline="",encoding="utf-8") as f:
            w=csv.writer(f); w.writerow(["date","jeu","numeros","extra","format"])
            for t in self.data: w.writerow([t["date"],t["jeu"],"-".join(map(str,t["numbers"])),t["extra"],t["format"]])
        messagebox.showinfo("Export","Export termine.")
