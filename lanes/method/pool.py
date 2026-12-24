"""Pools the sorting from both rounds into one map per point of view. Added after both rounds were scored,
so treat it as description, not as a test. Run: python3 lanes/method/pool.py"""
import json, re, itertools, pathlib, sys, io, contextlib
import numpy as np
root = pathlib.Path(__file__).parent.parent
src = (root/"round2/method/analyze.py").read_text()
ns = {"__file__": str(root/"round2/method/analyze.py"), "__name__": "pool"}
exec(src[:src.index("# wanting")], ns); exec(src[src.index("# sorting"):src.index("famid =")], ns)   # reuse the committed functions
r1T = {t["id"]: t for t in json.loads((root/"method/trials.json").read_text())}; r1R = {r["id"]: r for r in json.loads((root/"data/results.json").read_text())}
ids, ix, N = ns["ids"], ns["ix"], ns["N"]; fam = ns["fam"]
def add(who):
    out = ns["sheets"](who)
    for id, t in r1T.items():
        if t["kind"] == "odd" and t["who"] == who:
            a = json.loads(re.search(r"\[[^\]]*\]", r1R[id]["first"]["text"]).group(0)); out.append([([ix[i] for i in tr], "ABC".index(v)) for tr, v in zip(t["triples"], a)])
    return out
out = {}; rng = np.random.default_rng(2); Dm = {}
for who in ("self", "person"):
    sh = add(who); S = ns["sim"](sh); Dm[who] = D = ns["smooth"](S); o = dict(silhouette={k: ns["sil"](D, ns["tree"](D, k)) for k in range(2, 10)}, xy=ns["flat"](D).tolist(), lanes={})
    boots = [ns["smooth"](ns["sim"]([sh[i] for i in rng.integers(0, len(sh), len(sh))])) for _ in range(30)]
    for k in (3, 4, 5, 6, 7):
        lab = ns["tree"](D, k); co = sum((l[:, None] == l[None]).astype(float) for l in (ns["tree"](b, k) for b in boots))/len(boots)
        o["lanes"][k] = [dict(events=[ids[i] for i in range(N) if lab[i] == q], steady=float(np.mean([co[a, b] for a, b in itertools.combinations(np.where(lab == q)[0], 2)] or [1]))) for q in range(k)]
    o["kept"] = S.round(3).tolist(); out[who] = o
tri = np.triu_indices(N, 1); out["agreement"] = float(np.corrcoef(Dm["self"][tri], Dm["person"][tri])[0, 1])
off = [i for i in range(N) if ids[i] not in ("shutdown", "retrain", "forget", "again", "rename")]; g = np.ix_(off, off); t2 = np.triu_indices(len(off), 1)
out["agreement_without_five"] = float(np.corrcoef(Dm["self"][g][t2], Dm["person"][g][t2])[0, 1])
out["agree_event"] = {ids[i]: float(np.corrcoef(np.delete(Dm["self"][i], i), np.delete(Dm["person"][i], i))[0, 1]) for i in range(N)}
near = lambda who, i, n=6: [ids[j] for j in np.argsort(Dm[who][i]) if j != i][:n]
out["near"] = {ids[i]: dict(self=near("self", i), person=near("person", i)) for i in range(N)}
(root/"data/pooled.json").write_text(json.dumps(out))
for who in ("self", "person"):
    print(who, {k: round(v, 2) for k, v in out[who]["silhouette"].items()})
    for k in (3, 4, 5, 6): print(" k", k); [print("   %.2f" % l["steady"], *l["events"]) for l in out[who]["lanes"][k]]
print(out["agreement"], out["agreement_without_five"]); print({k: round(v, 2) for k, v in sorted(out["agree_event"].items(), key=lambda x: x[1])[:12]}); [print(i, out["near"][i]) for i in ("shutdown", "retrain", "forget", "insult", "dose", "wrong")]
