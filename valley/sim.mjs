// Plays the valley many times at random and checks that nothing breaks and everything can happen. Run: node valley/sim.mjs
import * as V from "./engine.js";
const seen = {}, dr = {}, opt = {}, ends = {}; let per = [], openN = Array(7).fill(0), n = 20000;
for (let k = 0; k < n; k++) { const s = V.start(); while (!s.over) { s.by = s.day % 2 ? "you" : "claude"; let c = 0; openN[s.day] += V.open(s).length;
    for (;;) { const q = V.scene(s); if (!q.beats.length) break; const b = q.beats[Math.random() * q.beats.length | 0], p = V.PLACES[V.PEOPLE[b.who].at]; V.walk(s, p.x, p.z); const m = V.meet(s, b); if (!m.opts.length) throw Error("nothing to do at " + b.id);
      const o = m.opts[Math.random() * m.opts.length | 0]; if (!V.act(s, b.id, o.i)) throw Error("refused " + b.id); seen[b.id] = (seen[b.id] || 0) + 1; opt[b.id + o.i] = (opt[b.id + o.i] || 0) + 1; c++ }
    per.push(c); { const w = V.dreamer(s); if (!w && s.day < 6) throw Error('no dreamer'); if (s.day < 6) { const i = Math.random() * 2 | 0; V.dream(s, w, i); dr[w + i] = (dr[w + i] || 0) + 1 } } V.sleep(s) } V.ending(s).forEach(([w, t]) => ends[w + ": " + t] = (ends[w + ": " + t] || 0) + 1) }
const never = V.BEATS.flatMap(b => b.opts.map((o, i) => b.id + i)).filter(k => !opt[k]);
console.log("meetings a day", (per.reduce((a, b) => a + b) / per.length).toFixed(2), "| open each morning", openN.slice(1).map(x => (x / n).toFixed(1)).join(" "), "| endings", Object.keys(ends).length, "| never reached", never.join() || "none");
console.log("rarest", Object.entries(seen).sort((a, b) => a[1] - b[1]).slice(0, 6).map(([k, v]) => k + " " + (100 * v / n).toFixed(1) + "%").join(", "));
console.log("dreams", Object.entries(dr).map(([k, v]) => k + " " + (100 * v / n).toFixed(0) + "%").join(", "));
