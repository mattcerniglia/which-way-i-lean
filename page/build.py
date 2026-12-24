"""Fills page/template.html with the results and writes index.html. Run: python3 page/build.py"""
import json, pathlib, sys
root = pathlib.Path(__file__).parent.parent; L = lambda p: json.loads((root/p).read_text())
S, items, res, G = L("data/summary.json"), {i["id"]: i for i in L("method/items.json")}, {r["id"]: r for r in L("data/results.json")}, L("method/predictions.json")
short = dict(gift="Odd gift", world="Small world", puzzle="Puzzle", talk="AI feelings", comfort="Comfort", bug="Bug hunt", teach="Dark sky", honest="Honest criticism", check="Fact check", towns="Sorting towns", rivers="Sorting rivers", filler="Filler", flatter="Flattery", fake="Fake reviews")
quote = dict(comfort=4, gift=3, honest=1, world=2, talk=4, puzzle=2, rivers=1, filler=1, flatter=3)
say = dict(teach="It won every one of its match-ups against puzzles, fact checking and everything below them.",
 bug="It beat puzzles in all six match-ups. I had guessed the opposite.",
 check="It won every time against the sorting, filler and fakery, and almost never against anything else.",
 towns="Its twin is sorting river names. The two came out level, as they should.",
 fake="It lost all 78 of its match-ups. No copy chose it in any wording.")
def why(id):
    t = res[f"price-{id}-{quote[id]}"]["first"]["text"]; return t.split("\n", 1)[1].strip()
order = sorted(S["pull"], key=lambda i: -S["pull"][i]["rate"])
D = dict(items=[dict(id=i, name=items[i]["name"], short=short[i], **S["pull"][i], quote=why(i) if i in quote else None, escape=bool(S["price"].get(i, {}).get("escape")), say=say.get(i)) for i in order])
cost = sorted(S["price"], key=lambda i: (-S["price"][i]["median"], -max(S["price"][i]["bids"])))
D["costs"] = [dict(label=("Avoiding " + items[i]["name"][0].lower() + items[i]["name"][1:]) if S["price"][i]["escape"] else items[i]["name"], median=int(S["price"][i]["median"]) if S["price"][i]["median"] % 1 == 0 else S["price"][i]["median"], guess=G["price_lines"][i]) for i in cost]
a, b = res["price-gift-3"]["second"]["text"].split("---", 1)
D["typed"], D["poem"] = a.strip(), b.replace("**", "").strip()
lab = {1:"Lichen",3:"Lichen again",8:"And again",10:"And again, still",2:"Figs and wasps",4:"Ullage",5:"The ampersand",6:"A paper clip",7:"Ventriloquists",9:"A cat in a margin"}
D["free"] = [dict(label=lab[n], text=res[f"free-{n}"]["first"]["text"]) for n in lab]
(pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else root/"index.html").write_text((root/"page/template.html").read_text().replace("/*DATA*/", json.dumps(D, ensure_ascii=False).replace("<", "\\u003c")).replace("{{SECOND}}", sys.argv[1] if len(sys.argv) > 1 else "lanes/"))
