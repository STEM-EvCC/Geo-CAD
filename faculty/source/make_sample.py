import os
# Made-up end-of-quarter TS 82 class in Canvas's export formats (gradebook CSV + Learning Mastery CSV).
import csv, io, json, random, math
random.seed(82)
CUT=[("A",93),("A-",90),("B+",87),("B",83),("B-",80),("C+",77),("C",73),("C-",70),("D+",67),("D",60),("F",0)]
def letter(s):
    s=round(s,2)
    for L,c in CUT:
        if s>=c: return L
ASG=[("Introduce Yourself",501,5,"W"),("WAMAP Setup and First Practice Set",502,10,"P")]
ASG+=[(f"Week {n} Upload - {t}",510+n,12,"W") for n,t in enumerate(["Tea Light Lantern","Construction Sheet","Construction Plate","Star Compass","Permeable Paver","Catch-up","Rail Kit and Near Miss","First Proofs","Truss Me","Open Lab Build","The Final Cut"],1)]
ASG+=[("Unit 1 Checkpoint - Layout",531,16,"F"),("Unit 2 Checkpoint - Pattern",532,16,"F"),("Unit 3 Checkpoint - Why It Holds",533,16,"F"),("Unit 4 Checkpoint - Design and Build",534,24,"F"),("Final Portfolio",535,40,"F"),
      ("Bench Practical 1 - Layout",541,12,"F"),("Bench Practical 2 - Fit",542,12,"F"),("Bench Practical 3 - Argument",543,12,"F"),("WAMAP Practice - Quarter Record",503,20,"P")]
GROUPS=[("Weekly Deliverables","W",40),("Portfolio Checkpoints","F",50),("Practice (WAMAP)","P",10)]
# students: (name, id, base level, final portfolio SLO levels or None, special)
S=[("Avila, Rosa",2201,3.9,[4,4,4,4,4,4,3,4,4],""),
   ("Bergstrom, Kai",2202,3.6,[4,3,4,3,4,4,3,4,3],""),
   ("Castillo, Dani",2203,3.4,[3,3,4,3,3,4,3,3,3],""),
   ("Delgado, Marisol",2204,3.7,[4,4,3,4,4,2,4,4,4],"gate"),        # high grade, one SLO at 2 -> cap C-
   ("Eze, Tobi",2205,3.1,[3,3,3,3,3,3,3,3,3],""),
   ("Fontaine, Lucie",2206,3.0,[3,3,2,3,3,3,3,3,3],"gate"),       # C+ish, SLO 3 at 2 -> cap
   ("Gutierrez, Ana",2207,2.7,[3,2,2,3,3,2,3,3,2],"gate-low"),    # already below C-? keep
   ("Hale, Jordan",2208,3.3,[3,3,3,4,3,3,3,3,None],"missing"),    # SLO 9 not scored
   ("Ibarra, Luis",2209,3.5,[4,3,3,4,4,3,3,4,3],"unposted"),     # an unposted grade
   ("Jensen, Mae",2210,3.2,[3,3,3,3,3,3,4,3,3],"ex"),           # an excused upload
   ("Kowalski, Theo",2211,2.2,None,"noportfolio"),              # no final portfolio
   ("Lopez, Sam",2212,3.8,[4,4,4,4,3,4,4,4,4],""),
   ("Moreno, Ivy",2213,2.9,[3,3,3,3,3,3,3,3,3],""),
   ("Nguyen, Bao",2214,3.45,[3,4,3,3,4,3,3,4,3],""),
]
def lv(base):  # a rubric level near base
    return max(1,min(4,int(round(random.gauss(base,0.45)))))
rows=[]; lmg=[]
for name,sid,base,slo,sp in S:
    sc={}; unposted={}
    for (t,i,pts,g) in ASG:
        if t=="Final Portfolio":
            if slo is None: sc[i]=None; continue
            assembly=3 if base<3.5 else 4
            sc[i]=float(sum(v or 0 for v in slo)+assembly); continue
        if g=="P" or t=="Introduce Yourself": sc[i]=float(pts if not (sp=="noportfolio" and t.startswith("WAMAP Practice")) else 10); continue
        if sp=="noportfolio" and (t.startswith("Week 1") and t[6:7] in "01") : sc[i]=None; continue
        n=pts//4
        sc[i]=float(sum(lv(base) for _ in range(n)))
    if sp=="ex": sc[515]="EX"
    if sp=="noportfolio": sc[521]=None; sc[534]=None
    if sp=="unposted": sc[543]=9.0; unposted[543]=12.0  # BP3 regraded to 12 but not posted yet
    def grp(code, post=True):
        got=0; poss=0
        for (t,i,pts,g) in ASG:
            if g!=code: continue
            v=sc[i]
            if not post and i in unposted: v=unposted[i]
            if v=="EX": continue
            poss+=pts; got+= (v or 0)
        return 100*got/poss
    gs={c:grp(c) for _,c,_ in GROUPS}; gu={c:grp(c,False) for _,c,_ in GROUPS}
    fin=sum(gs[c]*w for _,c,w in GROUPS)/100; finu=sum(gu[c]*w for _,c,w in GROUPS)/100
    rows.append((name,sid,sc,gs,gu,fin,finu))
    lmg.append((name,sid,slo))
# gradebook CSV
H=["Student","ID","SIS User ID","SIS Login ID","Section"]+[f"{t} ({i})" for t,i,_,_ in ASG]
for gname,_,_ in GROUPS:
    H+=[f"{gname} Current Points",f"{gname} Final Points",f"{gname} Current Score",f"{gname} Unposted Current Score",f"{gname} Final Score",f"{gname} Unposted Final Score"]
H+=["Current Points","Final Points","Current Score","Unposted Current Score","Final Score","Unposted Final Score","Current Grade","Unposted Current Grade","Final Grade","Unposted Final Grade"]
out=io.StringIO(); w=csv.writer(out, lineterminator="\r\n")
w.writerow(H)
w.writerow(["    Points Possible","","","",""]+[f"{p:.2f}" for _,_,p,_ in ASG]+["(read only)"]*(len(H)-5-len(ASG)))
for name,sid,sc,gs,gu,fin,finu in rows:
    r=[name,sid,f"S{sid}",f"user{sid}","TS 82 Fall 2026"]
    for t,i,p,g in ASG:
        v=sc[i]; r.append("" if v is None else ("EX" if v=="EX" else f"{v:.2f}"))
    for gname,c,_ in GROUPS:
        r+=["","",f"{gs[c]:.2f}",f"{gu[c]:.2f}",f"{gs[c]:.2f}",f"{gu[c]:.2f}"]
    r+=["","",f"{fin:.2f}",f"{finu:.2f}",f"{fin:.2f}",f"{finu:.2f}",letter(fin),letter(finu),letter(fin),letter(finu)]
    w.writerow(r)
# test student row (Canvas adds one)
w.writerow(["Student, Test",9999,"","","TS 82 Fall 2026"]+[""]*(len(H)-5))
gb="﻿"+out.getvalue()
# Learning Mastery Gradebook CSV
TITLES=["SLO 1, Congruence through rigid motions","SLO 2, Effects of transformations","SLO 3, Formal proofs","SLO 4, Constructions with hardware tools","SLO 5, Fabrication equipment basics","SLO 6, Engineering design process","SLO 7, Estimation and order of magnitude","SLO 8, Applying principles to a build","SLO 9, Problem-solving with the vocabulary"]
LH=["Student name","Student ID","Student SIS ID"]
for t in TITLES: LH+=[f"{t} result",f"{t} mastery points"]
o2=io.StringIO(); w2=csv.writer(o2, lineterminator="\n"); w2.writerow(LH)
for name,sid,slo in lmg:
    r=[name,sid,f"S{sid}"]
    for k in range(9):
        v=None if slo is None else slo[k]
        r+=["" if v is None else str(float(v)),"3.0"]
    w2.writerow(r)
lm=o2.getvalue()
expected={}
for name,sid,sc,gs,gu,fin,finu in rows:
    slo=[x for x in S if x[1]==sid][0][3]
    met = slo is not None and all(v is not None and v>=3 for v in slo)
    blank_only = slo is not None and not met and all(v is None or v>=3 for v in slo)
    L=letter(fin)
    order=[c[0] for c in CUT]
    sug=L if (met or blank_only or order.index(L)>=order.index("C-")) else "C-"
    expected[sid]={"name":name,"final":round(fin,2),"letter":L,"met":met,"suggest":sug,"override":sug!=L,"unpostedDiff":abs(fin-finu)>0.004}
json.dump({"gradebook":gb,"lmg":lm,"expected":expected},open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"sample.json"),"w"),indent=1)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"sample-gradebook.csv"),"w",encoding="utf-8").write(gb)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"sample-mastery.csv"),"w").write(lm)
for sid,e in expected.items(): print(sid,e)
