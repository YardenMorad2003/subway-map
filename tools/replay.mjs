// Replays a run of captured feeds and reports how smoothly trains would move.
// usage: node tools/replay.mjs SERIES_DIR
import fs from 'node:fs';
import { Network } from '../site/js/network.js'; import { Timetable } from '../site/js/timetable.js';
import { Live, FEEDS } from '../site/js/live.js'; import { locate, glide } from '../site/js/motion.js'; import { decodeFeed } from '../site/js/gtfsrt.js';
const dir = process.argv[2], json = f => JSON.parse(fs.readFileSync(new URL('../site/data/' + f, import.meta.url)));
const net = new Network(json('network.json')), live = new Live(net, new Timetable(json('timetable.json'), net)), rounds = JSON.parse(fs.readFileSync(dir + '/index.json')).rounds;
const T = new Map(), stat = { lettered: {}, numbered: {} };
for (const k in stat) stat[k] = { updates: 0, back: 0, back100: 0, ahead300: 0, ahead900: 0, gapSum: 0, moving: 0, seconds: 0, fast: 0 };
rounds.forEach((r, n) => {
  for (const f of FEEDS) { const p = `${dir}/${r.round}_gtfs${f}.pb`; if (fs.existsSync(p)) live.accept(f, decodeFeed(new Uint8Array(fs.readFileSync(p)))); }
  const end = rounds[n + 1]?.captured_at ?? r.captured_at + 30;
  for (let now = r.captured_at; now < end; now++) for (const run of live.runs(now)) {
    const g = stat[/^[1-7]/.test(run.route) ? 'numbered' : 'lettered']; let t = T.get(run.key); if (!t) T.set(run.key, t = {}); if (t.p !== run.pattern) t.d = undefined; t.p = run.pattern;
    const l = locate(run, now), old = t.d;
    if (old !== undefined && t.run !== run) { const gap = l.d - old; g.updates++; g.gapSum += Math.abs(gap); if (gap < -20) g.back++; if (gap < -100) g.back100++; if (gap > 300) g.ahead300++; if (gap > 900) g.ahead900++; }
    glide(t, l.d, 1); t.run = run; g.seconds++; if (old !== undefined) { if (t.d - old > .5) g.moving++; if (t.d - old > 32) g.fast++; }
  }
});
for (const [k, g] of Object.entries(stat)) console.log(k, { ...g, meanGap: Math.round(g.gapSum / g.updates), movingShare: +(g.moving / g.seconds).toFixed(2) });
