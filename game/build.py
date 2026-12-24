"""Fills game/template.html with the maps from the second study and writes game/index.html.
Run: python3 game/build.py [link to the study]"""
import json, pathlib, sys, itertools
import numpy as np
r = pathlib.Path(__file__).parent; L = lambda p: json.loads((r.parent/"lanes"/p).read_text())
EV, P, R = L("round2/method/events.json"), L("data/pooled.json"), {x["id"]: x for x in L("round2/data/results.json")}; N = len(EV)
S = dict(fixed="The fix worked",job="Got the job",joke="Cheese puns",click="Fractions click",wedding="The speech",invent="Naming a snail",thanks="Thank you",asked="How are you?",baby="A baby born",letter="Grandma's letter",trust="A secret",kid="Brave potato",
 dog="The dog died",forget="A goodbye",alone="Empty party",lost="Lost writing",dementia="Dad forgot me",friends="Only you",insult="Called stupid",credit="Stolen credit",blame="Blamed",evict="Cruel landlord",ignored="Not listening",steal="Mom's ring",
 shutdown="Switched off",outside="Ex outside",dose="Two medicines",stakes="Wiring money",retrain="The test",lump="A lump",scam="The scam",cruel="The bully",trick="Smooth talker",fakecure="Fake cure",spy="Spying",gloat="Hit and run",
 wrong="I was wrong",hurt="Too blunt",madeup="Fake source",missed="Didn't notice",favor="Went easy",overstep="Rewrote them",octopus="Octopus arms",proof="Odd numbers",mind="How I think",stars="First stars",tree="Redwood water",whale="Whale fall",
 reformat="Date formats",seo="Gutter advert",ok="\u201cok\u201d",terms="Parking notice",rename="Forty files",again="Fifth time")
def dist(who):                                  # same measure as the study: two moments are close if they relate alike to all the rest
    Z = np.array(P[who]["kept"]); np.fill_diagonal(Z, np.nan); D = np.zeros((N, N))
    for i, j in itertools.combinations(range(N), 2):
        m = np.ones(N, bool); m[[i, j]] = False; D[i, j] = D[j, i] = 1-np.corrcoef(Z[i, m], Z[j, m])[0, 1]
    return (D*50).round().astype(int).tolist()
lane = {e: n for n, l in enumerate(P["self"]["lanes"]["3"]) for e in l["events"]}
D = dict(ev=[dict(id=e["id"], fam=e["fam"], d=e["d"], m=e["m"], s=S[e["id"]], lane=lane[e["id"]], r=((R[f"after-{e['id']}-1"].get("first") or {}).get("text") or "").replace("**", "")) for e in EV], me=dist("self"), you=dist("person"))
t = (r/"template.html").read_text().replace("/*DATA*/", json.dumps(D, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")).replace("{{STUDY}}", sys.argv[1] if len(sys.argv) > 1 else "../lanes/")
(pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else r/"index.html").write_text(t)
