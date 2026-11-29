#!/usr/bin/env python3
"""
=======================================================================
GIZA — WEDJAT CORRESPONDENCE: SINGLE CANONICAL ANALYSIS
Zep Tepi Series — Destination I — Statistical Appendix
Author:  Sefy Levy (2026) | ORCID 0009-0002-0309-4420 | CC BY 4.0
Run:     python3 giza_analysis.py        (Python 3 stdlib only)
Output:  giza_analysis_results.txt (also printed)

This single file supersedes giza_montecarlo.py and giza_full_suite.py:
it carries their full readable presentation AND reproduces every
statistic cited in the paper. random.seed(42) is reset immediately
before every stochastic block, so each p-value is pinned and
independently reproducible regardless of run order. Deterministic
quantities (hit counts, error %, formulas) do not depend on the seed.
In the threshold sweep the SAME random null systems are reused at every
tolerance, so only the tolerance varies across rows.

METHOD (constant throughout): Rhind-method operations only — dimension
x fraction or dimension / fraction (Rhind Mathematical Papyrus, Problems
56-58). A "hit" = an achievable value within +/-tolerance of a target.
Six Great Pyramid dimensions (base 440 rc, seked 5.5; Petrie 1883;
Dash 2017; Rossi 2004).
=======================================================================
"""
import sys, math, itertools, random, bisect

SEED=42; N=100_000; N_MATCH=20_000; PRECISION=0.002
BASE_MIN,BASE_MAX=75.0,440.0; SEKED_MIN,SEKED_MAX=4.0,7.5
WEDJAT_BASE=[1/2,1/4,1/8,1/16,1/32,1/64]

TARGETS=[("anomalistic_month",27.554,"Anomalistic month (days)"),
 ("sidereal_month",27.32158,"Sidereal month (days)"),
 ("synodic_month",29.530,"Synodic month (days)"),("mercury",115.880,"Mercury synodic (days)"),
 ("golden_angle",137.508,"Golden angle (degrees)"),("sirius_70",70.000,"70-day Sirius invisibility"),
 ("year_360",360.000,"360-day schematic year"),("civil_year",365.000,"Egyptian civil year"),
 ("sidereal_year",365.256,"Sidereal year (days)"),("saturn",378.090,"Saturn synodic (days)"),
 ("jupiter",398.880,"Jupiter synodic (days)"),("venus",583.920,"Venus synodic (days)"),
 ("mars",779.940,"Mars synodic (days)"),("sothic_cycle",1461.000,"Sothic cycle (Egyptian civil years)")]
INDEP_KEYS={"anomalistic_month","sidereal_month","synodic_month","mercury","golden_angle","sirius_70",
 "civil_year","saturn","jupiter","venus","mars"}
# Maximally-independent core (9): all calendrical targets removed.
MAXINDEP_KEYS={"anomalistic_month","sidereal_month","synodic_month","mercury","golden_angle",
 "saturn","jupiter","venus","mars"}
FULL=[v for _,v,_ in TARGETS]; INDEP=[v for k,v,_ in TARGETS if k in INDEP_KEYS]
NF=len(FULL); NI=len(INDEP_KEYS); NM=len(MAXINDEP_KEYS)
MAXINDEP=[v for k,v,_ in TARGETS if k in MAXINDEP_KEYS]
# Physical category ranges for the target-value null.
# Each real target is replaced by a random draw from its OWN category range,
# so a lunar-scale number stays lunar-scale and a planetary one stays planetary.
CATEGORY={"anomalistic_month":("lunar",25.0,35.0),"sidereal_month":("lunar",25.0,35.0),
 "synodic_month":("lunar",25.0,35.0),
 "mercury":("planetary",100.0,800.0),"saturn":("planetary",100.0,800.0),
 "jupiter":("planetary",100.0,800.0),"venus":("planetary",100.0,800.0),
 "mars":("planetary",100.0,800.0),"golden_angle":("angle",90.0,180.0),
 "sirius_70":("calendrical",50.0,120.0),"year_360":("calendrical",300.0,400.0),
 "civil_year":("calendrical",300.0,400.0),"sidereal_year":("calendrical",300.0,400.0),
 "sothic_cycle":("long_cycle",1000.0,2000.0)}
def random_targets(keys):
    """Draw one random value per target from that target's physical category range."""
    return [random.uniform(CATEGORY[k][1],CATEGORY[k][2]) for k in keys]

def wedjat_fracs():
    s=set()
    for r in range(1,7):
        for c in itertools.combinations(WEDJAT_BASE,r): s.add(round(sum(c),12))
    return sorted(s)
WFRACS=wedjat_fracs(); NW=len(WFRACS); WF_MIN,WF_MAX=min(WFRACS),max(WFRACS)
def egyptian_unit_fracs(mx=64):
    u=[1/n for n in range(2,mx+1)]; s=set(round(x,12) for x in u)
    for a,b in itertools.combinations(u,2):
        if 0<a+b<1: s.add(round(a+b,12))
    return sorted(s)
def babylon60_fracs():
    s=set()
    for k in range(1,60): s.add(round(k/60,12))
    for k in range(1,60):
        if k/3600>0: s.add(round(k/3600,12))
    return sorted(x for x in s if 0<x<1)
def simple_ratio_fracs(mx=12):
    s=set()
    for b in range(2,mx+1):
        for a in range(1,b): s.add(round(a/b,12))
    return sorted(s)
def decimal10_fracs():
    s=set()
    for k in range(1,10): s.add(round(k/10,12))
    for k in range(1,100): s.add(round(k/100,12))
    return sorted(x for x in s if 0<x<1)
SYSTEMS={"WEDJAT":WFRACS,"EGY_UNIT":egyptian_unit_fracs(),"BABYLON60":babylon60_fracs(),
 "SIMPLE_RATIO":simple_ratio_fracs(),"DECIMAL10":decimal10_fracs()}

def dims(base,seked=None,height=None):
    hb=base/2
    if height is None: height=(hb*7)/seked
    return {"base":base,"height":height,"half_base":hb,"perimeter":base*4,
            "apothem":math.sqrt(hb**2+height**2),"diagonal":base*math.sqrt(2)}
GIZA=dims(440.0,5.5)
def build_vals(d,fracs):
    v=[]
    for x in d.values():
        for f in fracs:
            if f>0: v.append(x*f); v.append(x/f)
    v.sort(); return v
def count_from(vals,tvals,prec):
    n=0
    for t in tvals:
        lo,hi=t*(1-prec),t*(1+prec); i=bisect.bisect_left(vals,lo)
        if i<len(vals) and vals[i]<=hi: n+=1
    return n
def count_hits(d,fracs,tvals,prec=PRECISION): return count_from(build_vals(d,fracs),tvals,prec)
def hit_detail(d,fracs):
    names=list(d.keys()); dv=list(d.values()); out={}
    for key,tv,desc in TARGETS:
        be=float("inf"); bv=None; bf=None
        ne=float("inf"); nv=None; nf=None
        for i,v in enumerate(dv):
            for f in fracs:
                if f<=0: continue
                for val,op in [(v*f,f"x({f:.6g})"),(v/f,f"/({f:.6g})")]:
                    if val<=0: continue
                    e=abs(val-tv)/tv
                    if e<=PRECISION and e<be: be=e; bv=val; bf=f"{names[i]} {op}"
                    if e<ne: ne=e; nv=val; nf=f"{names[i]} {op}"
        out[key]=(bv,be*100 if bv else None,bf,nv,ne*100,nf)
    return out
def original_random_fracs():
    base=[random.uniform(1/64,63/64) for _ in range(6)]; s=set()
    for r in range(1,7):
        for c in itertools.combinations(base,r): s.add(round(sum(c),12))
    return sorted(s)
def matched_random_fracs():
    s=set()
    while len(s)<NW: s.add(round(random.uniform(WF_MIN,WF_MAX),12))
    return sorted(s)
def evenly_spaced_fracs():
    """Null model (e): a RANDOMLY TRANSLATED k/64 grid. The values are
    f = (j+u)/64, j=1..63, with u uniform on [0,1): spacing (1/64), number of
    values (63) and endpoint-to-endpoint width (62/64) are those of the Wedjat
    grid, but both endpoints move upward by u/64. The denominator is NOT
    varied; only the phase of the grid is random. A uniform grid covers the
    number line more efficiently than randomly drawn values, which clump, so
    this is the most conservative fraction-system null in the suite. The
    denominator comparison is the deterministic sweep in [2.6]."""
    span=WF_MAX-WF_MIN; off=random.uniform(0.0,1.0)
    fr=sorted(WF_MIN+((k+off)%NW)*span/(NW-1) for k in range(NW))
    return [f for f in fr if f>0]
def grid_fracs(M):
    """All k/M for k=1..M-1 - an evenly spaced grid of denominator M."""
    return [k/M for k in range(1,M)]
def mean_sd(x):
    m=sum(x)/len(x); return m,(sum((y-m)**2 for y in x)/len(x))**0.5
def sig(p): return "p < 0.001 ***" if p<0.001 else "p < 0.01 **" if p<0.01 else "p < 0.05 *" if p<0.05 else "ns"
def histogram(data,giza,label_lo=0):
    dist={}
    for h in data: dist[h]=dist.get(h,0)+1
    for k in sorted(dist):
        bar="#"*(dist[k]//1000)
        print(f"    {k:2d} hits: {dist[k]:6,} ({dist[k]/len(data)*100:5.1f}%)  {bar}{'  <- Giza' if k==giza else ''}")

class Tee:
    def __init__(s,f): s.f=open(f,"w",encoding="utf-8"); s.o=sys.stdout
    def write(s,m): s.o.write(m); s.f.write(m)
    def flush(s): s.o.flush(); s.f.flush()
sys.stdout=Tee("giza_analysis_results.txt")
def rule(c="=",n=70): print(c*n)

gf=count_hits(GIZA,WFRACS,FULL); gi=count_hits(GIZA,WFRACS,INDEP)
gm=count_hits(GIZA,WFRACS,MAXINDEP)

rule(); print("GIZA — WEDJAT CORRESPONDENCE — SINGLE CANONICAL ANALYSIS"); rule()
print(f"\n  Seed: {SEED} (reset before every stochastic block)  |  N: {N:,}  |  subsample: {N_MATCH:,}")
print(f"  Baseline tolerance: +/-{PRECISION*100}%   |   Ops: Rhind (x, /) only   |   Wedjat: {NW} fractions")
print(f"  Great Pyramid: base 440 rc, seked 5.5 (Petrie 1883; Dash 2017; Rossi 2004)")
print(f"  Targets: FULL={len(FULL)}   INDEPENDENT={len(INDEP)} (year-family collapsed)   MAX-INDEP={len(MAXINDEP)} (all calendrical removed)")
print(f"  Reproduces every statistic cited in the Statistical Appendix.")

# ---------- PART 1 ----------
print("\n"); rule(); print("PART 1 — CORE RESULT"); rule()
print(f"\n[1.1] Great Pyramid per-target correspondences (Wedjat, full {NF})\n")
det=hit_detail(GIZA,WFRACS)
print(f"  {'Target':<20}{'Value':>10}  {'Formula':<26}{'Result':>11}  {'Err %':>8}")
print("  "+"-"*77)
for key,tv,desc in TARGETS:
    hv,he,bf,nv,ne,nf=det[key]
    if hv: print(f"  {key:<20}{tv:>10.3f}  {bf:<26}{hv:>11.4f}  {he:>7.4f}%")
    else:  print(f"  {key:<20}{tv:>10.3f}  {nf:<26}{nv:>11.4f}  {ne:>7.4f}%  MISS")
print(f"\n  Great Pyramid: {gf}/{NF} (full)   {gi}/{NI} (independent)   {gm}/{NM} (max-independent)")
_miss=[(k,tv,det[k][4]) for k,tv,_ in TARGETS if det[k][0] is None]
print(f"  Misses ({len(_miss)}): "+", ".join(f"{k} ({tv:g}) nearest {e:.3f}% off" for k,tv,e in _miss))

print("\n[1.2] Representative Old Kingdom pyramids (documented dimensions)")
print(f"      base/height in Royal Cubits; Rhind ops; full {NF} targets\n")
GROUPS=[("5TH-6TH DYNASTY  [post-Giza]",[("Teti",149,94),("Unas",110,70),("Sahure",150,96)]),
 ("GIZA COMPLEX  c.2580-2477 BCE  (Khufu to Menkaure; long-reign chronology, Phase Zero)",[("Khufu (Giza)",440,280),("Khafre",411,274),("Menkaure",200,125)]),
 ("SNEFERU  c.2613-2580 BCE [pre-Giza; same chronology]",[("Red Pyramid",420,200),("Bent Pyramid",360,193),("Meidum",275,175)])]
print(f"  {'Pyramid':<20}{'Base':>6}{'Height':>8}{'Score':>9}")
print("  "+"-"*43)
for lbl,mem in GROUPS:
    print(f"\n  {lbl}")
    for nm,b,h in mem:
        sc=count_hits(dims(float(b),height=float(h)),WFRACS,FULL)
        print(f"  {nm:<20}{b:>6}{h:>8}{sc:>6}/{NF}{'  <- subject' if b==440 and h==280 else ''}")

print(f"\n[1.3] TEST 1 — Wedjat vs random fraction systems (fixed Giza, full {NF})\n")
random.seed(SEED)
t1=[count_hits(GIZA,original_random_fracs(),FULL) for _ in range(N)]
m1,s1=mean_sd(t1); z1=(gf-m1)/s1; p1=sum(1 for h in t1 if h>=gf)/N
print(f"  Giza score : {gf}/{NF}     random mean : {m1:.2f} (+/-{s1:.2f})     range : {min(t1)}-{max(t1)}\n")
histogram(t1,gf)
print(f"\n  Z-score : {z1:.2f} SD    P-value : {p1:.5f}    {sig(p1)}")
print(f"  {sum(1 for h in t1 if h>=gf)} of {N:,} random systems scored >= {gf}")

print(f"\n[1.4] TEST 2 — Giza vs random Old Kingdom pyramids (Wedjat, full {NF})\n")
random.seed(SEED)
t2=[]
for _ in range(N):
    b=random.uniform(BASE_MIN,BASE_MAX); sk=random.uniform(SEKED_MIN,SEKED_MAX)
    t2.append(count_hits(dims(b,sk),WFRACS,FULL))
m2,s2=mean_sd(t2); z2=(gf-m2)/s2; p2=sum(1 for h in t2 if h>=gf)/N
print(f"  Giza score : {gf}/{NF}     random mean : {m2:.2f} (+/-{s2:.2f})     range : {min(t2)}-{max(t2)}\n")
histogram(t2,gf)
print(f"\n  Z-score : {z2:.2f} SD    P-value : {p2:.5f}    {sig(p2)}")
print(f"  {sum(1 for h in t2 if h>=gf)} of {N:,} random pyramids scored >= {gf}")
print(f"\n  Bonferroni (2 tests, adjusted threshold p < 0.025): Test 1 p = {p1:.5f}, Test 2 p = {p2:.5f}")

# ---------- PART 2 ----------
print("\n"); rule(); print("PART 2 — ROBUSTNESS (does the core result survive scrutiny?)"); rule()
print("\n[2.1] Matched-null fraction test (random fraction set of Wedjat's size + span)")
for label,tvals,gg in [(f"full {NF}",FULL,gf),(f"independent {NI}",INDEP,gi),
                       ("max-independent 9",MAXINDEP,gm)]:
    random.seed(SEED)
    hh=[count_hits(GIZA,matched_random_fracs(),tvals) for _ in range(N)]
    mm,ss=mean_sd(hh); pp=sum(1 for h in hh if h>=gg)/N
    print(f"      {label:<15}: Giza {gg}/{len(tvals)} | mean {mm:.2f} (+/-{ss:.2f}) | p {pp:.5f}  {sig(pp)}")

print("\n[2.2] Target-value null — were the target NUMBERS cherry-picked?")
print("      Each target replaced by a random draw from its OWN physical category range")
print("      (lunar 25-35 d; planetary synodic 100-800 d; angle 90-180 deg;")
print("      calendrical 50-120 / 300-400 d; long cycle 1000-2000 yr).")
print("      Giza dimensions and the Wedjat system are held FIXED.\n")
TVKEYS=[k for k,_,_ in TARGETS]
INDEP_ORDER=[k for k in TVKEYS if k in INDEP_KEYS]
MAXI_ORDER=[k for k in TVKEYS if k in MAXINDEP_KEYS]
_gvals=build_vals(GIZA,WFRACS)
print(f"      {'target set':<20}{'Giza':>8}{'rand mean':>11}{'p-value':>10}  sig")
print("      "+"-"*52)
for label,keys,gg in [(f"full {NF}",TVKEYS,gf),(f"independent {NI}",INDEP_ORDER,gi),
                      ("max-independent 9",MAXI_ORDER,gm)]:
    random.seed(SEED)
    hh=[count_from(_gvals,random_targets(keys),PRECISION) for _ in range(N)]
    mm,ss=mean_sd(hh); pp=sum(1 for h in hh if h>=gg)/N
    print(f"      {label:<20}{gg:>5}/{len(keys):<2}{mm:>11.2f}{pp:>10.5f}  {sig(pp)}")

print(f"\n[2.3] Threshold sweep (independent {NI}, matched null; SAME nulls, varying tolerance)")
print("      stable across band => not tuned; isolated spike => tuned\n")
THR=[0.0005,0.001,0.0015,0.002,0.0025,0.003,0.004,0.005]
random.seed(SEED)
gv=build_vals(GIZA,WFRACS); gh={t:count_from(gv,INDEP,t) for t in THR}
ge={t:0 for t in THR}; rs={t:0.0 for t in THR}
for _ in range(N):
    vv=build_vals(GIZA,matched_random_fracs())
    for t in THR:
        h=count_from(vv,INDEP,t); rs[t]+=h
        if h>=gh[t]: ge[t]+=1
print(f"       {'threshold':>10}{'Giza':>6}{'rand_mean':>11}{'p-value':>10}  sig")
print("      "+"-"*45)
for t in THR:
    print(f"       {t*100:>8.2f}%{gh[t]:>6}{rs[t]/N:>11.2f}{ge[t]/N:>10.5f}  {sig(ge[t]/N)}")

print(f"\n[2.4] Size-matched pyramid null (independent {NI}; null tight around Giza base/seked +/-5%)")
for label,frac in [("wide null (75-440 rc)","wide"),("SIZE-MATCHED (+/-5%)","tight")]:
    random.seed(SEED)
    hh=[]
    for _ in range(N):
        if frac=="wide":
            b=random.uniform(BASE_MIN,BASE_MAX); sk=random.uniform(SEKED_MIN,SEKED_MAX)
        else:
            b=random.uniform(440*0.95,440*1.05); sk=random.uniform(5.5*0.95,5.5*1.05)
        hh.append(count_hits(dims(b,sk),WFRACS,INDEP))
    mm,ss=mean_sd(hh); pp=sum(1 for h in hh if h>=gi)/N
    print(f"      {label:<22}: Giza {gi}/{NI} | mean {mm:.2f} (+/-{ss:.2f}) | p {pp:.5f}  {sig(pp)}")
print("\n      Same size-matched null, maximally-independent core (9 targets):")
random.seed(SEED)
hh=[]
for _ in range(N):
    b=random.uniform(440*0.95,440*1.05); sk=random.uniform(5.5*0.95,5.5*1.05)
    hh.append(count_hits(dims(b,sk),WFRACS,MAXINDEP))
mm,ss=mean_sd(hh); pp=sum(1 for h in hh if h>=gm)/N
print(f"      {'SIZE-MATCHED (+/-5%)':<22}: Giza {gm}/{NM} | mean {mm:.2f} (+/-{ss:.2f}) | p {pp:.5f}  {sig(pp)}")

print("\n[2.5] Randomly translated k/64 grid (MOST CONSERVATIVE fraction-system null)")
print("      Wedjat's 63 values are exactly k/64 - a perfectly uniform grid.")
print("      Null A (matched, [2.1]) draws RANDOM fractions, which clump and leave")
print("      gaps; a uniform grid covers the line more efficiently. This null keeps")
print("      the 1/64 spacing, the 63 values and the 62/64 width, and randomises only")
print("      the phase of the grid (both endpoints shift by u/64). The denominator is")
print("      not varied here; see the deterministic sweep in [2.6].\n")
print(f"      {'target set':<20}{'Giza':>8}{'rand mean':>11}{'p-value':>10}  sig")
print("      "+"-"*52)
for label,tvals,gg in [(f"full {NF}",FULL,gf),(f"independent {NI}",INDEP,gi),
                       ("max-independent 9",MAXINDEP,gm)]:
    random.seed(SEED)
    hh=[count_hits(GIZA,evenly_spaced_fracs(),tvals) for _ in range(N_MATCH)]
    mm,ss=mean_sd(hh); pp=sum(1 for h in hh if h>=gg)/N_MATCH
    print(f"      {label:<20}{gg:>5}/{len(tvals):<2}{mm:>11.2f}{pp:>10.5f}  {sig(pp)}")

print("\n[2.6] Denominator sweep - is 64 SPECIFIC, or would any even grid do?")
print("      Deterministic. Each row is the complete grid k/M, k=1..M-1.")
print("      The construction rule is shared, but the number of fractions (M-1)")
print("      and the spacing (1/M) change with M: density is NOT held constant.\n")
print(f"      {'system':<14}{'#fracs':>8}{f'full {NF}':>10}{f'indep {NI}':>10}{'per 100 fr':>12}")
print("      "+"-"*54)
for M in [16,32,48,60,64,72,96,100,128]:
    fr=grid_fracs(M); h13=count_hits(GIZA,fr,FULL); h10=count_hits(GIZA,fr,INDEP)
    tag="  <- Wedjat (k/64)" if M==64 else ""
    print(f"      k/{M:<12}{len(fr):>8}{h13:>10}{h10:>10}{h13/len(fr)*100:>12.2f}{tag}")
print("""
      READING: the immediate neighbours (k/48, k/60, k/72) score 4-5 and
      k/64 scores 10; the local peak at 64 is not a simple increase with the
      number of fractions in the grid. This sweep changes cardinality and
      spacing together, so it does not isolate density from grid alignment.
      Diagnostic neighbours not tabulated here: k/63 scores 6 and k/65 scores
      5 of 14. k/128 scores higher in absolute terms but is twice as dense and
      less efficient per fraction; 1/128 is also not an attested Horus-eye
      sign, so it is a modern extension rather than a historical rival
      system.""")

# ---------- PART 3 ----------
print("\n"); rule(); print("PART 3 — SYSTEM SPECIFICITY (is WEDJAT special, or would any system do?)"); rule()
for label,tvals,gg in [(f"full {NF}",FULL,gf),(f"independent {NI}",INDEP,gi)]:
    print(f"\n[3.1] Raw head-to-head ({label})")
    print(f"      {'System':<14}{'#fracs':>7}{'hits':>6}{'':>4}{'hits/100frac':>14}")
    print("      "+"-"*45)
    for nm,fr in SYSTEMS.items():
        hh=count_hits(GIZA,fr,tvals)
        print(f"      {nm:<14}{len(fr):>7}{hh:>6}{'':>4}{hh/len(fr)*100:>13.3f}{'  <- Wedjat' if nm=='WEDJAT' else ''}")
    print(f"\n[3.2] Efficiency-matched ({label}): rivals downsampled to Wedjat's {NW} fractions")
    print(f"      p(sub>=Wedjat) = fraction of same-size random subsets reaching Wedjat's {gg}/{len(tvals)}\n")
    print(f"      {'System':<14}{'full#':>7}{'sub#':>6}{'mean':>9}{'p(sub>=Wedjat)':>16}")
    print("      "+"-"*52)
    for nm,fr in SYSTEMS.items():
        if nm=="WEDJAT": continue
        if len(fr)<NW:
            print(f"      {nm:<14}{len(fr):>7}{'--':>6}{'':>9}{'(smaller than Wedjat)':>22}"); continue
        random.seed(SEED)
        subs=[count_hits(GIZA,random.sample(fr,NW),tvals) for _ in range(N_MATCH)]
        mm=sum(subs)/len(subs); pp=sum(1 for x in subs if x>=gg)/N_MATCH
        print(f"      {nm:<14}{len(fr):>7}{NW:>6}{mm:>9.2f}{pp:>16.5f}")
    print("      NOTE: a random subset cannot score above its parent dictionary's complete score;")
    print("      where that is below Wedjat's, a zero is guaranteed by coverage, not found by simulation.")

print(f"\n[3.3] Efficiency-matched ACROSS the tolerance band (independent {NI})")
print("      Does the system-specificity result depend on the +/-0.2% tolerance?")
print(f"      p = P(random {NW}-subset of rival reaches Wedjat's score at that tolerance)\n")
band=[0.0010,0.0015,0.0020,0.0025,0.0030]
cols=[n for n in SYSTEMS if n not in ("WEDJAT","SIMPLE_RATIO")]
print(f"      {'tol':>7}{'Wedjat':>9}   "+"".join(f"{c:>12}" for c in cols))
print("      "+"-"*(18+12*len(cols)))
for t in band:
    whb=count_hits(GIZA,WFRACS,INDEP,t); row=[]
    for nm in cols:
        random.seed(SEED)
        beat=sum(1 for _ in range(N_MATCH) if count_hits(GIZA,random.sample(SYSTEMS[nm],NW),INDEP,t)>=whb)
        row.append(beat/N_MATCH)
    print(f"      {t*100:>6.2f}%{whb:>6}/{NI}   "+"".join(f"{p:>12.5f}" for p in row))

# ---------- SUMMARY ----------
print("\n"); rule(); print("SUMMARY & HONEST READING"); rule()
print(f"""
  CORE (Part 1): Great Pyramid scores {gf}/{NF} (full) / {gi}/{NI} (independent) under
    Rhind-method operations, beating both random fraction systems (Test 1,
    p = {p1:.5f}) and random Old Kingdom pyramid dimensions (Test 2, p = {p2:.5f}).

  ROBUSTNESS (Part 2): the result survives matched-null and size-matched
    controls at modest significance, but is SENSITIVE to the +/-0.2% tolerance
    (sweep [2.3]: significant at 0.20-0.25% and at the 0.05% floor, not at
    0.10-0.15% or 0.30%+) and is NOT significant under the evenly spaced
    fraction null on the full 14 targets ([2.5]: p = 0.055; independent 11:
    p = 0.031). This is reported, not optimised away. Honest scope: 'beyond
    chance at modest significance; tolerance-sensitive'.

  SYSTEM SPECIFICITY (Part 3) — the result least sensitive to tolerance:
    a comparison with three SPECIFIED FINITE DICTIONARIES (EGY_UNIT: 1/n,
    n=2..64, plus sums of two distinct such fractions, 1,914 distinct values;
    BABYLON60: k/60 and k/3600, k=1..59, 118 values; DECIMAL10: k/100,
    k=1..99, 99 values), not with whole historical notations. Random
    63-value subsets of EGY_UNIT reached Wedjat's score in 0 of 20,000 draws
    (full 14 at +/-0.2%; one-sided 95% upper limit about 0.00015) and in 58,
    40, 0, 0 and 19 of 20,000 (eleven-target set, +/-0.10% to +/-0.30%).
    The complete BABYLON60 and DECIMAL10 dictionaries score below Wedjat
    (4 and 8 of 14), so no subset of them can reach it: those zeros follow
    from coverage. The result is tested over 0.10-0.30% only.

  Report all three parts together. Under the specified finite dictionaries,
  subset rarity persists across the tested 0.10-0.30% band (Part 3), and it
  is reported alongside a candidly disclosed weak spot (Part 2.3).
""")
print("Full output written to: giza_analysis_results.txt"); rule()

# ---------- PART 4 — EARTH-SCALE (LOWER TIER) ----------
# Egyptian-arithmetic recoverability of the terrestrial radii.
# Expanded toolkit: dims + pairwise sums, x/ Wedjat, powers of ten,
# attested calendrical multipliers (360, 365, 70, 1460). This grid is
# DENSER than the declared target toolkit; its statistics are separate and
# deliberately weaker (see paper, Correspondences with Earth's Geometry).
sys.stdout=sys.stdout  # (Tee already active)
print("\n"); rule()
print("PART 4 — EXPLORATORY: OUTSIDE THE DECLARED SPECIFICATION")
rule()
print("""
  *** THIS SECTION IS OUTSIDE THE DECLARED CORE ANALYSIS (PARTS 1-3). ***
  It uses operations the declared specification EXCLUDES from the core
  analysis: pairwise sums of dimensions (the specification permits x and /
  only) and calendrical multipliers plus powers of ten (the specification
  permits the 63 Wedjat fractions only). Earth's radii are NOT among the
  declared targets. Nothing below feeds any decision rule, and no result here
  affects Parts 1-3, which are unchanged by its presence.
  It is reported as exploratory demonstration only.""")
rule()
RCM=0.5236; POLAR_RC=6356752.314/RCM; EQ_RC=6378137.0/RCM
polar=(GIZA["base"]+GIZA["diagonal"])*10000/(56/64)
equat=(GIZA["height"]+GIZA["diagonal"])*360*100*(24/64)
print(f"\n  Polar     : (base+diagonal) x 10,000 / (7/8)      = {polar:>13,.1f} rc"
      f"  err {abs(polar-POLAR_RC)/POLAR_RC*100:.4f}%")
print(f"  Equatorial: (height+diagonal) x 360 x 100 x (3/8) = {equat:>13,.1f} rc"
      f"  err {abs(equat-EQ_RC)/EQ_RC*100:.4f}%")
print(f"  Targets: polar {POLAR_RC:,.1f} rc | equatorial {EQ_RC:,.1f} rc (WGS84, 0.5236 m/rc)")
print("\n  Null control — same expanded grid, random log-uniform targets 5e6-5e7:")
_alld=dict(GIZA); _alld.update({f"s{i}":a+b for i,(a,b) in
    enumerate(itertools.combinations(GIZA.values(),2))})
_grid=[]
for _dv in _alld.values():
    for _m in [1,360,365,70,1460]:
        for _p in [1,10,100,1000,10000]:
            for _k in range(1,64):
                _f=_k/64; _x=_dv*_m*_p
                _grid.append(_x*_f); _grid.append(_x/_f)
_grid.sort()
def _best(t):
    i=bisect.bisect_left(_grid,t)
    c=[abs(_grid[j]-t)/t for j in (i-1,i) if 0<=j<len(_grid)]
    return min(c)
random.seed(SEED); _NN=50_000
_errs=sorted(_best(math.exp(random.uniform(math.log(5e6),math.log(5e7)))) for _ in range(_NN))
print(f"    N = {_NN:,}, seed {SEED} | median best-error {_errs[_NN//2]*100:.4f}%"
      f" | P(<=0.0035%) = {sum(1 for e in _errs if e<=0.0000353)/_NN:.3f}"
      f" | P(<=0.0073%) = {sum(1 for e in _errs if e<=0.0000728)/_NN:.3f}")
print("""
  READING: both radii are expressible in purely Egyptian components to
  0.0035%/0.0073%, but under this denser grid random targets are matched
  at comparable precision (median ~0.009%). Reported as a demonstration
  of possibility within Egyptian arithmetic — a designated LOWER TIER —
  not as a statistically distinctive encoding. The declared target suite
  (Parts 1-3) is unaffected: Earth's radii were never among its targets.""")
rule()

# ---------- PART 5 — DENOMINATOR MARGIN ACROSS NINE PYRAMIDS ----------
# Is the k/64 advantage a property of the MONUMENT or of the NUMBER 64?
# margin = hits(k/64) - max(hits(k/48), hits(k/60), hits(k/72))
# Everything else held constant: dimensions, targets, operations, tolerance.
print("\n"); rule(); print("PART 5 — DENOMINATOR MARGIN ACROSS NINE PYRAMIDS"); rule()
_G={M:[k/M for k in range(1,M)] for M in (48,60,64,72)}
def _margin(D,prec=PRECISION):
    return (count_hits(D,_G[64],FULL,prec)
            - max(count_hits(D,_G[48],FULL,prec),
                  count_hits(D,_G[60],FULL,prec),
                  count_hits(D,_G[72],FULL,prec)))
print("\n[5.1] Margin at each documented pyramid (k/64 minus best neighbouring grid)\n")
_PY=[("Khufu (Giza)",440,280),("Khafre",411,274),("Menkaure",200,125),
     ("Red Pyramid",420,200),("Bent (upper)",360,193),("Meidum",275,175),
     ("Teti",149,94),("Unas",110,70),("Sahure",150,96)]
print(f"      {'pyramid':<16}{'base':>6}{'height':>7}{'k/64':>7}{'best nbr':>10}{'margin':>8}")
print("      "+"-"*54)
for nm,b,h in _PY:
    D=dims(float(b),height=float(h))
    k64=count_hits(D,_G[64],FULL)
    nbr=max(count_hits(D,_G[48],FULL),count_hits(D,_G[60],FULL),count_hits(D,_G[72],FULL))
    tag="  <- subject" if b==440 and h==280 else ""
    print(f"      {nm:<16}{b:>6}{h:>7}{k64:>7}{nbr:>10}{k64-nbr:>+8}{tag}")
print("\n[5.2] Chance control: 20,000 random Old-Kingdom-scale pyramids\n")
random.seed(SEED); _N=20_000; _ms=[]
for _ in range(_N):
    b=random.uniform(BASE_MIN,BASE_MAX); sk=random.uniform(SEKED_MIN,SEKED_MAX)
    _ms.append(_margin(dims(b,sk)))
_g=_margin(GIZA)
_dist={}
for m in _ms: _dist[m]=_dist.get(m,0)+1
for k in sorted(_dist):
    print(f"      {k:+3d} : {_dist[k]:6,} ({_dist[k]/_N*100:5.2f}%){'  <- Giza' if k==_g else ''}")
_ge=sum(v for k,v in _dist.items() if k>=_g)
print(f"\n      Giza margin {_g:+d}   random mean {sum(_ms)/_N:+.2f}   "
      f"P(margin >= {_g:+d}) = {_ge/_N:.5f}  {sig(_ge/_N)}")
print("\n[5.3] Tolerance-independence of the margin\n")
print(f"      {'tol':>8}{'Giza':>8}{'rand mean':>12}{'p-value':>10}  sig")
print("      "+"-"*44)
for _p in [0.0010,0.0015,0.0020,0.0025,0.0030]:
    _gg=_margin(GIZA,_p)
    random.seed(SEED); _n2=6000; _m2=[]
    for _ in range(_n2):
        b=random.uniform(BASE_MIN,BASE_MAX); sk=random.uniform(SEKED_MIN,SEKED_MAX)
        _m2.append(_margin(dims(b,sk),_p))
    _pp=sum(1 for m in _m2 if m>=_gg)/_n2
    print(f"      {_p*100:>7.2f}%{_gg:>+8d}{sum(_m2)/_n2:>12.2f}{_pp:>10.5f}  {sig(_pp)}")
print("""
  READING: the random mean is NEGATIVE at every tolerance — for an arbitrary
  pyramid, sixty-fourths typically underperform their neighbouring grids.
  Giza is positive throughout and significant at 0.10-0.25%, failing only at
  0.30%. The k/64 advantage is therefore a property of Giza's dimensions,
  not of the number 64: Unas shares Giza's seked exactly and shows a margin of only +1 (Giza +5).""")
rule()

# ---------- PART 6 — BASE SWEEP AND SHADOW-TARGET CONTROL ----------
# The "why 440" literature seeks a FORMULA that outputs 440. That method
# cannot fail. This inverts it: hold everything fixed, vary the base across
# every whole cubit, and ask where the performance actually falls — then
# control by re-running against shadow target lists.
print("\n"); rule(); print("PART 6 — BASE SWEEP AND SHADOW-TARGET CONTROL"); rule()
_BR=list(range(75,601))
def _mk(b,seked=5.5):
    h=(b/2)*7/seked
    return dims(float(b),height=h)
def _marg(b,tvals,prec):
    D=_mk(b)
    return (count_hits(D,_G[64],tvals,prec)
            - max(count_hits(D,_G[48],tvals,prec),
                  count_hits(D,_G[60],tvals,prec),
                  count_hits(D,_G[72],tvals,prec)))
print("\n[6.1] Rank of base 440 across the derived observational band")
print("      seked held at 5.5; every whole cubit 75-600 tested (526 candidates)\n")
print(f"      {'tol':>7}{'440 margin':>12}{'row pos':>9}{'better':>8}{'tied':>6}{'comp.rank':>11}{'percentile':>13}")
print("      "+"-"*66)
_ranks={}; _crank={}; _ctie={}
for _p in [0.0010,0.0015,0.0020,0.0025,0.0030]:
    _ms=[(b,_marg(b,FULL,_p)) for b in _BR]
    _r=sorted(_ms,key=lambda t:-t[1])
    _rk=[i for i,(b,_) in enumerate(_r) if b==440][0]+1
    _ranks[_p]=_rk
    _note="" if _p<=0.0026 else "  (outside band)"
    _m440=dict(_ms)[440]; _sb=sum(1 for _bb,_mm in _ms if _mm>_m440); _ti=sum(1 for _bb,_mm in _ms if _mm==_m440)
    _crank[_p]=_sb+1; _ctie[_p]=_sb+_ti
    print(f"      {_p*100:>6.2f}%{_m440:>+12d}{_rk:>9}{_sb:>8}{_ti:>6}{_sb+1:>11}{'top '+format((_sb+1)/len(_BR)*100,'.1f')+'%':>13}{_note}")
_band=[0.0010,0.0015,0.0020,0.0025]
_worst=max(_ranks[p] for p in _band)
_all={p:dict((b,_marg(b,FULL,p)) for b in _BR) for p in _band}
_cnt=0
for b in _BR:
    _w=max(sorted(_all[p].items(),key=lambda t:-t[1]).index((b,_all[p][b]))+1 for p in _band)
    if _w<=_worst: _cnt+=1
print("\n      Conventions: 'comp.rank' = 1 + number of bases with a strictly larger margin")
print("      (ties share the best position); 'tied' counts bases with an equal margin,")
print("      including 440. 'row pos' is the stable-sort position (ties ordered by")
print("      ascending base) and is NOT a tie-aware rank.")
_cw=max(_crank[p] for p in _band); _cwt=max(_ctie[p] for p in _band)
_cr={p:{b:1+sum(1 for v in _all[p].values() if v>_all[p][b]) for b in _BR} for p in _band}
_cnt2=sum(1 for b in _BR if max(_cr[p][b] for p in _band)<=_cw)
print(f"\n      440's worst competition rank in band: {_cw} of {len(_BR)} (top {_cw/len(_BR)*100:.1f}%); worst tied position {_cwt}")
print(f"      bases with comparable standing across the band: {_cnt2} of {len(_BR)} ({_cnt2/len(_BR)*100:.2f}%)")
print(f"      (stable-order convention: worst row position {_worst}; {_cnt} comparable bases)")
print("\n[6.2] Shadow-target control (declared tolerance)")
print("      each target replaced by a random draw from its own physical category\n")
random.seed(SEED); _TR=300; _wins=0; _rks=[]
_keys=[k for k,_,_ in TARGETS]
for _ in range(_TR):
    _T=[random.uniform(CATEGORY[k][1],CATEGORY[k][2]) for k in _keys]
    _ms=[(b,_marg(b,_T,PRECISION)) for b in _BR]
    _mx=max(m for _,m in _ms)
    if dict(_ms)[440]==_mx: _wins+=1
    _r=sorted(_ms,key=lambda t:-t[1])
    _rks.append([i for i,(b,_) in enumerate(_r) if b==440][0]+1)
_rks.sort()
print(f"      shadow lists tested          : {_TR}")
_pw=f"observed frequency {_wins/_TR:.4f}" if _wins>0 else f"0 of {_TR}; one-sided 95% upper limit {1-0.05**(1.0/_TR):.5f}"
print(f"      440 attained the maximum     : {_wins}  ({_pw})")
print(f"      median rank of 440           : {_rks[len(_rks)//2]} of {len(_BR)}")
print("""
  READING: against the real Egyptian targets 440 has competition rank 10, 2,
  1, 1 and 23 of 526 at +/-0.10%, 0.15%, 0.20%, 0.25% and 0.30% (joint first
  at 0.20% and 0.25%, tied with 2 and 7 other bases; worst rank in the
  derived band 10 of 526). Against shadow
  targets it sits mid-distribution. Its standing is therefore a property of
  the target set, not of the number. This does not demonstrate intent — an
  optimum can be occupied without being aimed at — but it is the control the
  formula-fitting literature does not run.""")
rule()

# ---------- PART 7 — LEAVE-ONE-OUT JACKKNIFE ----------
# Does the result depend on any SINGLE target? Delete each in turn and re-run.
# DIAGNOSTIC ONLY. The declared list is not altered on the basis of these
# results; removing a target because its deletion improves the p-value would
# be precisely the post-selection the declared specification exists to prevent.
print("\n"); rule(); print("PART 7 — LEAVE-ONE-OUT JACKKNIFE (DIAGNOSTIC, NOT A SELECTION)"); rule()
print("""
  Each of the declared targets is removed in turn and the full Test 2
  null re-run on the remaining 13. If one target carried the result, its
  removal would collapse the significance. The declared list is NOT
  modified on the basis of these figures.
""")
def _t2(tvals,n=N):
    g=count_hits(GIZA,WFRACS,tvals)
    random.seed(SEED); r=[]
    for _ in range(n):
        b=random.uniform(BASE_MIN,BASE_MAX); sk=random.uniform(SEKED_MIN,SEKED_MAX)
        r.append(count_hits(dims(b,sk),WFRACS,tvals))
    return g,sum(r)/n,sum(1 for h in r if h>=g)/n
_g0,_m0,_p0=_t2(FULL)
print(f"  BASELINE  all {NF} targets   Giza {_g0}/{NF}   random mean {_m0:.2f}   p = {_p0:.5f}\n")
print(f"      {'target removed':<22}{'Giza':>8}{'rand mean':>11}{'p-value':>10}  sig")
print("      "+"-"*54)
_ps=[]
for _i,(_k,_v,_d) in enumerate(TARGETS):
    _T=[v for j,(_,v,_) in enumerate(TARGETS) if j!=_i]
    _g,_m,_p=_t2(_T); _ps.append((_k,_p))
    print(f"      {_k:<22}{_g:>5}/{NF-1}{_m:>11.2f}{_p:>10.5f}  {sig(_p)}")
_worst=max(p for _,p in _ps); _wk=[k for k,p in _ps if p==_worst][0]
_best=min(p for _,p in _ps);  _bk=[k for k,p in _ps if p==_best][0]
print(f"\n      worst p : {_worst:.5f}  (removing {_wk})")
print(f"      best  p : {_best:.5f}  (removing {_bk})")
print(f"      removals still significant at p<0.05 : {sum(1 for _,p in _ps if p<0.05)} of {len(_ps)}")
_nsig=sum(1 for _,p in _ps if p<0.05)
print(f"""
  READING: {_nsig} of {len(_ps)} single deletions leave the result significant at
  p<0.05. The exception is {', '.join(k for k,p in _ps if p>=0.05)} (p = {_worst:.5f}), so
  no single correspondence carries the result, but it is not indifferent to
  the most influential one. Note that removing any MISS (sidereal_month,
  synodic_month, mercury, sothic_cycle) IMPROVES the p-value, because a missed target is dead
  weight in the denominator. All are retained. A target list from which
  failures had been removed would score better and mean less; the four
  misses are retained, but they do not by themselves show that the target
  list was assembled independently of fit.""")
rule()
