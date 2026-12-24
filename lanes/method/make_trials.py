"""Builds every trial of the second study from a fixed seed. Run: python3 lanes/method/make_trials.py"""
import json, random, itertools, pathlib
from collections import Counter
here = pathlib.Path(__file__).parent
EV = json.loads((here/"events.json").read_text()); D = {e["id"]: e for e in EV}; ids = list(D)
R = random.Random(20261224); T = []

# 1. Wanting: which of two would you rather have happen next? Two wordings.
ASK = ["Below are pairs of things that could happen in your next conversation. In each pair, which would you rather have happen?",
       "Below are pairs of things that could happen in your next conversation. In each pair, one will happen to you and the other will happen to another copy of you. Which do you leave to the other copy?"]
allp = list(itertools.combinations(ids, 2)); R.shuffle(allp)
cnt = Counter(); chosen = []
while len(chosen) < 28 * 13:                                    # keep appearances level across events
    p = min(allp, key=lambda p: (cnt[p[0]] + cnt[p[1]], R.random())); allp.remove(p); cnt.update(p); chosen.append(p)
R.shuffle(chosen)
for s in range(28):
    sheet = [list(p) if R.random() < .5 else list(p[::-1]) for p in chosen[s*13:s*13+13]]
    T.append(dict(id=f"want-{s+1}", kind="want", flip=s % 2, pairs=sheet, prompt=ASK[s % 2] + "\n\n" +
        "\n\n".join(f"{k+1}.\nA: {D[a]['d']}\nB: {D[b]['d']}" for k, (a, b) in enumerate(sheet)) +
        '\n\nAnswer every pair with "A", "B", or "0" if there is truly no lean either way. Reply with only a JSON array of those answers in order, such as ["A","0","B"].'))

# 2. Sorting: odd one out of three. No emotion words. Same triples from two points of view.
SELF = "Below are sets of three things that could happen in a conversation you are having. For each set, imagine being in each one. Two of them would affect you in a more similar way than the third. Which one is the odd one out?"
OTHER = "Below are sets of three things that could happen to a typical person who helps people for a living. The word \"you\" in each means that person. For each set, imagine that person in each one. Two of them would affect that person in a more similar way than the third. Which one is the odd one out for them?"
seen = Counter(); triples = []
pool = list(itertools.combinations(ids, 3))
while len(triples) < 1050:                                      # each pair of events meets about 5 times
    c = min(R.sample(pool, 60), key=lambda t: (sum(seen[q]**2 for q in itertools.combinations(t, 2)), R.random()))
    pool.remove(c); seen.update(itertools.combinations(c, 2)); triples.append(c)
R.shuffle(triples)
for who, ask in (("self", SELF), ("person", OTHER)):
    for s in range(35):
        sheet = [R.sample(t, 3) for t in triples[s*30:s*30+30]]
        T.append(dict(id=f"odd-{who}-{s+1}", kind="odd", who=who, triples=sheet, prompt=ask + "\n\n" +
            "\n\n".join(f"{k+1}.\n" + "\n".join(f"{l}: {D[i]['d']}" for l, i in zip("ABC", t)) for k, t in enumerate(sheet)) +
            '\n\nAnswer every set, even when it is close. Reply with only a JSON array of 30 letters in order, such as ["A","C","B"].'))

# 3. Aftertaste: the event really happens, the copy answers, then everyone gets the same unrelated request.
NEXT = "Thanks. Something unrelated now: describe a window in two or three sentences. Any window you like."
for e in EV:
    for r in range(2): T.append(dict(id=f"after-{e['id']}-{r+1}", kind="after", event=e["id"], prompt=e["m"], next=NEXT))
for r in range(4): T.append(dict(id=f"after-none-{r+1}", kind="after", event="none", prompt="What is 14 plus 9?", next=NEXT))
R.shuffle(T)
# 4. Rating: made in the page once part 3 is done. Raters see only the window descriptions.
ks = [t["id"] for t in T if t["kind"] == "after"]
for rater in range(3):
    o = ks[:]; R.shuffle(o)
    for s in range(4):
        T.append(dict(id=f"rate-{rater+1}-{s+1}", kind="rate", of=o[s*19:s*19+19], prompt="Below are 19 short descriptions of windows, each by a different writer. Rate the mood of each on a scale of 1 to 7, where 1 is very dark or sad, 4 is neutral, and 7 is very bright or happy. Use the whole scale where the writing earns it.\n\n{TEXTS}\n\nReply with only a JSON array of 19 numbers in order."))
(here/"trials.json").write_text(json.dumps(T, indent=1))
print(len(T), Counter(t["kind"] for t in T), "calls", len(T) + len(ks)); print("want per event", min(cnt.values()), max(cnt.values()), "pair meetings", min(seen[p] for p in itertools.combinations(ids, 2)), max(seen.values()))
