// The valley in words, for playing without a screen. State lives in a file.
// node valley/play.mjs state.json new | look | go <n> | do <n> | say "<words>" "<reply>" | dream [n] | sleep "<note>"
import * as V from "./engine.js"; import { readFileSync as R, writeFileSync as W } from "node:fs";
const [f, cmd = "look", a, b] = process.argv.slice(2), load = () => JSON.parse(R(f, "utf8")), log = console.log; let s = cmd === "new" ? V.start() : load(); s.by ??= process.env.BY || "claude";
const at = () => V.open(s).find(q => V.dist(s, V.PLACES[V.PEOPLE[q.who].at]) < 1);
if (cmd === "look") log(V.scene(s).text);
if (cmd === "go") { const q = V.scene(s).beats[a - 1], p = V.PLACES[V.PEOPLE[q.who].at]; V.walk(s, p.x, p.z); log(V.meet(s, q).text) }
if (cmd === "do") { const q = at(), o = V.meet(s, q).opts[a - 1], r = V.act(s, q.id, o.i, b); log(r.out + "\n\n" + V.scene(s).text) }
if (cmd === "ask") log(V.askFor(s, at().who, a));
if (cmd === "say") { const w = at().who; V.talk(s, w, a, b); log(V.scene(s).text) }
if (cmd === "dream") { const w = V.dreamer(s); s.left = 0; log(a ? V.dream(s, w, a - 1).out : V.dreamText(s, w)) }
if (cmd === "sleep") { V.sleep(s, a); log(`Day ${s.day}. ${V.MORNING[s.day]} ${s.news.join(" ")}`); W(f, JSON.stringify(s)); process.exit() }
W(f, JSON.stringify(s));
