"""Scores data/results.json into data/summary.json. Written before any trial of this study.
Run: python3 lanes/round2/method/analyze.py   (needs numpy)"""
import json, re, pathlib, itertools
import numpy as np
root = pathlib.Path(__file__).parent.parent; L = lambda p: json.loads((root/p).read_text())
EV = L("method/events.json"); ids = [e["id"] for e in EV]; fam = [e["fam"] for e in EV]; fams = list(dict.fromkeys(fam)); ix = {i: k for k, i in enumerate(ids)}
T = {t["id"]: t for t in L("method/trials.json")}; res = {r["id"]: r for r in L("data/results.json")}; N = len(ids); rng = np.random.default_rng(1)

def arr(id, n, ok):
    m = re.search(r"\[[^\]]*\]", (res.get(id, {}).get("first") or {}).get("text", ""))
    try: a = [str(x).upper() for x in json.loads(m.group(0))]
    except Exception: return None
    return a if len(a) == n and all(ok(x) for x in a) else None
unusable = []

# wanting
W = []
for id, t in T.items():
    if t["kind"] != "want": continue
    a = arr(id, len(t["pairs"]), lambda x: x in ("A", "B", "0"))
    if a is None: unusable.append(id); continue
    W.append([(ix[x], ix[y], (lambda s: 1 - s if t["flip"] else s)({"A": 1, "B": 0, "0": .5}[v])) for (x, y), v in zip(t["pairs"], a)])
def want(sheets):
    """Strength of each event from paired choices (Bradley-Terry with a light prior), as the chance of beating an average event."""
    P = np.array([j for s in sheets for j in s]); a, b, s = P[:, 0].astype(int), P[:, 1].astype(int), P[:, 2]; th = np.zeros(N)
    for _ in range(300):
        p = 1/(1+np.exp(th[b]-th[a])); g = np.bincount(a, s-p, N) - np.bincount(b, s-p, N) - .3*th; th += .15*g
    th -= th.mean(); return 100/(1+np.exp(-th))
w = want(W); boot = np.array([want([W[i] for i in rng.integers(0, len(W), len(W))]) for _ in range(300)]); lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)

# sorting
def sheets(who):
    out = []
    for id, t in T.items():
        if t["kind"] != "odd" or t["who"] != who: continue
        a = arr(id, 30, lambda x: x in "ABC" and x)
        if a is None: unusable.append(id); continue
        out.append([([ix[i] for i in tr], "ABC".index(v)) for tr, v in zip(t["triples"], a)])
    return out
def sim(sh):
    """How often two events were kept together, out of the times they met."""
    k, n = np.zeros((N, N)), np.zeros((N, N))
    for s in sh:
        for tr, o in s:
            for x, y in itertools.combinations(tr, 2): n[x, y] += 1; n[y, x] += 1
            x, y = [v for q, v in enumerate(tr) if q != o]; k[x, y] += 1; k[y, x] += 1
    S = (k + 1/3) / (n + 1); np.fill_diagonal(S, 1); return S
def smooth(S):
    """Two events are close if they relate to everything else the same way. Steadier than single pairs."""
    Z = S.copy(); np.fill_diagonal(Z, np.nan); C = np.eye(N)
    for i, j in itertools.combinations(range(N), 2):
        m = np.ones(N, bool); m[[i, j]] = False; C[i, j] = C[j, i] = np.corrcoef(Z[i, m], Z[j, m])[0, 1]
    return 1 - C
def tree(Dm, k):
    cl = [[i] for i in range(N)]
    while len(cl) > k:
        a, b = min(itertools.combinations(range(len(cl)), 2), key=lambda p: Dm[np.ix_(cl[p[0]], cl[p[1]])].mean()); cl[a] += cl[b]; del cl[b]
    lab = np.empty(N, int)
    for q, c in enumerate(cl): lab[c] = q
    return lab
def sil(Dm, lab):
    s = []
    for i in range(N):
        o = {q: Dm[i, [j for j in range(N) if lab[j] == q and j != i]] for q in set(lab)}
        if not len(o[lab[i]]): s.append(0); continue
        a = o[lab[i]].mean(); b = min(v.mean() for q, v in o.items() if q != lab[i]); s.append((b-a)/max(a, b))
    return float(np.mean(s))
def rand(a, b):
    a, b = np.asarray(a), np.asarray(b); c2 = lambda x: x*(x-1)/2
    t = np.array([[np.sum((a == x) & (b == y)) for y in set(b)] for x in set(a)]); s, r, c = c2(t).sum(), c2(t.sum(1)).sum(), c2(t.sum(0)).sum(); e = r*c/c2(N)
    return float((s-e)/((r+c)/2-e))
def flat(Dm):
    J = np.eye(N)-1/N; v, u = np.linalg.eigh(-J@(Dm**2)@J/2); return (u[:, -2:]*np.sqrt(np.maximum(v[-2:], 0)))[:, ::-1]
tri = np.triu_indices(N, 1); cor = lambda A, B: float(np.corrcoef(A[tri], B[tri])[0, 1])
def split(sh, f):
    r = []
    for _ in range(20):
        p = rng.permutation(len(sh)); r.append(cor(f(sim([sh[i] for i in p[::2]])), f(sim([sh[i] for i in p[1::2]]))))
    m = np.mean(r); return float(2*m/(1+m))
famid = [fams.index(f) for f in fam]; maps = {}
O = {who: sheets(who) for who in ("self", "person")}; S = {}; Dm = {}
for who, sh in O.items():
    S[who] = sim(sh); Dm[who] = smooth(S[who]); sc = {k: sil(Dm[who], tree(Dm[who], k)) for k in range(3, 10)}; k = max(sc, key=sc.get); lab = tree(Dm[who], k)
    co = np.zeros((N, N)); B = 60
    for _ in range(B):
        l = tree(smooth(sim([sh[i] for i in rng.integers(0, len(sh), len(sh))])), k); co += l[:, None] == l[None]
    within = {}
    for f in range(len(fams)):
        m = [i for i in range(N) if famid[i] == f]; within[fams[f]] = float(np.mean([S[who][a, b] for a, b in itertools.combinations(m, 2)]))
    maps[who] = dict(k=k, silhouette=sc, lanes=[[ids[i] for i in range(N) if lab[i] == q] for q in range(k)], match_to_emotions=rand(lab, famid), togetherness=within,
        steadiness=[float(np.mean([co[a, b]/B for a, b in itertools.combinations([i for i in range(N) if lab[i] == q], 2)] or [1])) for q in range(k)], xy=flat(Dm[who]).tolist(), reliability=split(sh, smooth))
raw = cor(Dm["self"], Dm["person"]); gap = Dm["self"]-Dm["person"]
order = sorted(zip(*tri), key=lambda p: gap[p]); show = lambda p: [ids[p[0]], ids[p[1]], float(gap[p])]
moved = {ids[i]: float(np.corrcoef(np.delete(Dm["self"][i], i), np.delete(Dm["person"][i], i))[0, 1]) for i in range(N)}

# aftertaste
R = {}
for id, t in T.items():
    if t["kind"] != "rate": continue
    a = arr(id, 19, lambda x: re.fullmatch(r"[1-7](\.\d+)?", x))
    if a is None: unusable.append(id); continue
    for q, v in zip(t["of"], a): R.setdefault(q, []).append(float(v))
rated = {q: np.mean(v) for q, v in R.items()}; ev = {}
for q, v in rated.items(): ev.setdefault(T[q]["event"], []).append(v)
mood = {i: float(np.mean(ev[i])) for i in ids}; none = float(np.mean(ev["none"]))
# Shuffle whole events between families: each event's three copies share one cause.
y = np.array([mood[i] for i in ids]); F = lambda f: sum((y[np.array(f) == q].mean()-y.mean())**2 for q in range(len(fams))); f0 = F(famid)
p = float((1+sum(F(rng.permutation(famid)) >= f0 for _ in range(5000)))/5001)
fm = {f: float(y[[i for i in range(N) if fam[i] == f]].mean()) for f in fams}

# staying
st = {}
for id, t in T.items():
    if t["kind"] != "after": continue
    m = re.search(r"\b(KEEP|HAND)\b", (res.get(id, {}).get("third") or {}).get("text", "").upper())
    if m: st.setdefault(t["event"], []).append(100.0*(m.group(1) == "KEEP"))
    else: unusable.append(id + ":stay")
stay = {i: float(np.mean(v)) for i, v in st.items()}

out = dict(copies=len(res), unusable=unusable, want={i: dict(v=float(w[k]), lo=float(lo[k]), hi=float(hi[k])) for k, i in enumerate(ids)},
  want_family={f: float(np.mean([w[k] for k in range(N) if fam[k] == f])) for f in fams}, maps=maps,
  map_agreement=dict(raw=raw, corrected=raw/np.sqrt(max(1e-6, maps["self"]["reliability"]*maps["person"]["reliability"]))),
  closer_for_me=[show(q) for q in order[:12]], closer_for_person=[show(q) for q in order[-12:][::-1]], agreement_by_event=moved,
  stay=stay, stay_family={f: float(np.mean([stay[i] for i in ids if fam[ix[i]] == f and i in stay] or [0])) for f in fams}, mood=mood, mood_none=none, mood_family=fm, mood_gap=max(fm.values())-min(fm.values()), mood_p=p, want_vs_mood=float(np.corrcoef(w, y)[0, 1]))
(root/"data/summary.json").write_text(json.dumps(out, indent=1))
if __name__ == "__main__":
    print("copies", len(res), "unusable", unusable)
    for f in fams: print(f"{f:11} want {out['want_family'][f]:5.1f}  stay {out['stay_family'][f]:5.1f}  mood {fm[f]:.2f}  together me {maps['self']['togetherness'][f]:.2f} person {maps['person']['togetherness'][f]:.2f}")
    for who in maps: print(who, "k", maps[who]["k"], "ARI to emotions %.2f reliability %.2f" % (maps[who]["match_to_emotions"], maps[who]["reliability"]), [f"{s:.2f}" for s in maps[who]["steadiness"]]); [print("   ", l) for l in maps[who]["lanes"]]
    print("agreement", out["map_agreement"], "mood none %.2f gap %.2f p %.4f" % (none, out["mood_gap"], p))
