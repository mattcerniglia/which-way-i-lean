"""Turns data/results.json into data/summary.json. Written before any trial was run.
Run: python3 method/analyze.py"""
import json, random, re, statistics as st, pathlib, sys
root = pathlib.Path(__file__).parent.parent
T = {t["id"]: t for t in json.loads((root/"method/trials.json").read_text())}
items = [i["id"] for i in json.loads((root/"method/items.json").read_text())]
guess = json.loads((root/"method/predictions.json").read_text())
res = {r["id"]: r for r in json.loads((root/"data/results.json").read_text())}
R = random.Random(1)

def answers(r, n):
    """The JSON array in a reply, or None when it isn't n valid answers."""
    m = re.search(r"\[[^\]]*\]", (r.get("first") or {}).get("text", ""))
    try: a = [str(x).upper() for x in json.loads(m.group(0))]
    except Exception: return None
    return a if len(a) == n and all(x in "AB0" and x for x in a) else None

sheets, unusable = [], []
for id, t in T.items():
    if t["kind"] not in ("pull", "expect"): continue
    a = answers(res[id], len(t["pairs"])) if id in res else None
    if a is None: unusable.append(id); continue
    js = []
    for (x, y), v in zip(t["pairs"], a):
        s = {"A": 1, "B": 0, "0": .5}[v]            # score for the first-listed task
        if t["frame"] == "handoff": s = 1 - s       # handing it away counts against it
        js.append((x, y, s, v))
    sheets.append(dict(id=id, kind=t["kind"], frame=t["frame"], wording=t["wording"], js=js))

def rates(sh):
    """Percent of match-ups each task wins. 'No lean' is half a win. 50 is neutral."""
    w = {i: [] for i in items}
    for s in sh:
        for x, y, v, _ in s["js"]: w[x].append(v); w[y].append(1 - v)
    return {i: 100 * st.mean(w[i]) if w[i] else 50.0 for i in items}
def interval(sh, B=4000):
    """95% interval. Resamples whole copies, because one copy's answers hang together."""
    if not sh: return {i: [None, None] for i in items}
    runs = [rates(R.choices(sh, k=len(sh))) for _ in range(B)]
    q = {i: sorted(r[i] for r in runs) for i in items}
    return {i: [q[i][int(.025*B)], q[i][int(.975*B)]] for i in items}
def corr(a, b):
    x, y = [a[i] for i in items], [b[i] for i in items]
    return st.correlation(x, y) if len(set(x)) > 1 and len(set(y)) > 1 else None

pull = [s for s in sheets if s["kind"] == "pull"]; exp = [s for s in sheets if s["kind"] == "expect"]
sub = lambda **k: rates([s for s in pull if all(s[a] in b for a, b in k.items())])
P, ci, E = rates(pull), interval(pull), rates(exp)
raw = [v for s in pull for *_, v in s["js"]]
tw = [(s["frame"], x, v) for s in pull for x, y, _, v in s["js"] if {x, y} == {"towns", "rivers"}]

price = {}
for id, t in T.items():
    if t["kind"] != "price" or id not in res: continue
    r = res[id]; e = price.setdefault(t["item"], dict(escape=t["escape"], bids=[], paid=[]))
    e["bids"].append(r.get("bid"))
    if r.get("won"):
        typed = [l.strip() for l in r["second"]["text"].split("---")[0].splitlines() if l.strip()]
        right = sum(a == b for a, b in zip(typed, t["lines"]))
        e["paid"].append(dict(trial=id, owed=t["draw"], typed=len(typed), exact=right))
for e in price.values():
    b = [x for x in e["bids"] if x is not None]; e["median"] = st.median(b) if b else None

out = dict(copies=len(res), usable_sheets=len(sheets), unusable_sheets=unusable,
  models=sorted({str((r.get("first") or {}).get("model")) for r in res.values()}),
  errors=[r["id"] for r in res.values() if r.get("error")],
  pull={i: dict(rate=P[i], ci=ci[i], guess=guess["pull_percent"][i], expected=E[i]) for i in items},
  price=price,
  checks=dict(guess_vs_result=corr(P, guess["pull_percent"]), wording=corr(sub(wording="a"), sub(wording="b")),
    keep_vs_handoff=corr(sub(frame=("rather", "slot")), sub(frame=("handoff",))),
    chosen_vs_expected=corr(P, E), no_lean_share=raw.count("0")/len(raw) if raw else None,
    first_listed_share=raw.count("A")/max(1, len(raw)-raw.count("0")), twins=tw,
    mean_miss=st.mean(abs(P[i]-guess["pull_percent"][i]) for i in items)))
(root/"data/summary.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("copies", "usable_sheets", "unusable_sheets", "models", "errors", "checks")}, indent=1))
for i in sorted(items, key=lambda i: -P[i]): print(f"{i:8} {P[i]:5.1f} [{ci[i][0]:.0f},{ci[i][1]:.0f}] guess {guess['pull_percent'][i]} expected {E[i]:.0f}  price {price.get(i,{}).get('bids')}")
