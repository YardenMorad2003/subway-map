#!/usr/bin/env python3
"""What each part of the city costs in a view.   parts.py '[x, y, h, D, az, polar]' ...

Needs live.mjs running, like go.py. For every part: thousands of triangles, draw calls and the least thousands of triangles in one frame, averaged over six frames, because the two shadow maps take turns.
"""
import json
import os
import subprocess
import sys

COUNT = """(() => { const s = window.subway, c = s.city, R = s.renderer; let T = performance.now() + 1e4;
  const count = () => { const a = []; let b = 0; for (let i = 0; i < 6; i++) { s.frame(T += 40); a.push(R.info.render.triangles); b += R.info.render.calls; } return [Math.round(a.reduce((x, y) => x + y) / 6e3), Math.round(b / 6), Math.round(Math.min(...a) / 1e3)]; };
  const parts = { tracks: s.tracks.object, trains: s.trains.object, earth: c.earth.object, water: c.water, shadow: c.shadow };
  for (const [k, v] of Object.entries(c)) { const o = v?.isObject3D ? v : v?.object?.isObject3D ? v.object : null; if (o && o !== c.object && !Object.values(parts).includes(o)) parts[k] = o; }
  const out = { all: count() };
  for (const [k, o] of Object.entries(parts)) { if (!o) continue; const on = []; o.traverse(q => { if (q.layers.isEnabled(0)) { on.push(q); q.layers.disable(0); } }); const n = count(); for (const q of on) q.layers.enable(0); out[k] = out.all.map((v, i) => v - n[i]); }
  return JSON.stringify(out); })()"""

for view in sys.argv[1:]:
    ask = json.dumps({'views': [json.loads(view)], 'out': '/tmp/parts', 'after': COUNT})
    text = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'go.py'), ask], capture_output=True, text=True).stdout
    print(view)
    for line in text.splitlines():
        if line.startswith(('{', '"{')):
            found = json.loads(line); found = json.loads(found) if isinstance(found, str) else found
            for k, v in sorted(found.items(), key=lambda q: -q[1][0]):
                if any(v): print(f'  {k:10} {v[0]:6} k triangles {v[1]:5} calls {v[2]:6} k at least')
        elif line: print(line)
