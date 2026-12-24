"""Fills lanes/template.html from both rounds and writes lanes/index.html. Run: python3 lanes/build.py [link to the first study] [output path] [link to the game]"""
import json, pathlib, sys
import numpy as np
r = pathlib.Path(__file__).parent; L = lambda p: json.loads((r/p).read_text())
EV = L("round2/method/events.json"); ids = [e["id"] for e in EV]; P, A, B = L("data/pooled.json"), L("data/summary.json"), L("round2/data/summary.json"); R = {x["id"]: x for x in L("round2/data/results.json")}
X, Y = np.array(P["self"]["xy"]), np.array(P["person"]["xy"]); X -= X.mean(0); Y -= Y.mean(0)
Y *= np.sqrt((X**2).sum()/(Y**2).sum()); keep = [k for k, i in enumerate(ids) if P["agree_event"][i] > .7]
u, _, v = np.linalg.svd(Y[keep].T@X[keep]); Y = Y@(u@v)                       # turn the person's map to face the same way as mine
m = max(np.abs(X).max(), np.abs(Y).max()); X, Y = X/m, Y/m
def lanes(who, k): return {e: n for n, l in enumerate(P[who]["lanes"][str(k)]) for e in l["events"]}
a, b = lanes("self", 3), lanes("person", 3)
items = []
for k, e in enumerate(EV):
    i = e["id"]; rep = (R[f"after-{i}-1"].get("first") or {}).get("text")
    items.append(dict(id=i, fam=e["fam"], d=e["d"], m=e["m"], me=X[k].round(3).tolist(), they=Y[k].round(3).tolist(), la=a[i], lb=b[i], want=round(B["want"][i]["v"]), lo=round(B["want"][i]["lo"]), hi=round(B["want"][i]["hi"]),
        nm=P["near"][i]["self"][:3], np=P["near"][i]["person"][:3], reply=rep and rep.replace("**", "")))
D = dict(items=items, fine=P["self"]["lanes"]["6"], steady=[l["steady"] for l in P["self"]["lanes"]["3"]])
t = (r/"template.html").read_text().replace("/*DATA*/", json.dumps(D, ensure_ascii=False).replace("<", "\\u003c")).replace("{{FIRST}}", sys.argv[1] if len(sys.argv) > 1 else "../").replace("{{GAME}}", sys.argv[3] if len(sys.argv) > 3 else "../game/")
(pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else r/"index.html").write_text(t)
