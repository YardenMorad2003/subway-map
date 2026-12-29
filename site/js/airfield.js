// The ground of the three big airports as one sees it from the air: slabs of concrete, asphalt taxiways with their shoulders and yellow lines, runways with rubber, numbers and lamps, and the lines that lead a plane to its stand.
//
// Where all of it lies is real (OpenStreetMap, see tools/works/fields.py). Slabs, stains, patches and the exact tone of the pavement are made up. planes.js draws a plainer version for phones and for the plain look.
import * as THREE from 'three';
import { floored, shared } from './railway.js';
import { AIR } from './light.js';
import { pairs } from './flights.js';

export const NOISE = 'float dice(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); } float cloudy(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(dice(i), dice(i + vec2(1., 0.)), f.x), mix(dice(i + vec2(0., 1.)), dice(i + 1.), f.x), f.y); }';
const APRON = 0, SHOULDER = 1, TAXI = 2, INNER = 3, CENTRE = 4, RUNWAY = 5, LEAD = 6, PAINT = 7, BAR = 8, BOX = 9, STAIN = 10;
/** Digits and letters of runway numbers as strokes on a field 6 wide and 18 high, thicker than they look, since one reads them from far behind. */
const GLYPHS = { 0: '1,0 5,0 6,2 6,16 5,18 1,18 0,16 0,2 1,0', 1: '1,14 3,18 3,0', 2: '0,14 0,16 1,18 5,18 6,16 6,12 0,2 0,0 6,0', 3: '0,16 1,18 5,18 6,16 6,11 5,9.5 2,9.5|5,9.5 6,8 6,2 5,0 1,0 0,2', 4: '5,0 5,18 0,6 6.6,6', 5: '6,18 0,18 0,10 5,10 6,8.5 6,2 5,0 1,0 0,2', 6: '6,16 5,18 1,18 0,16 0,2 1,0 5,0 6,2 6,8 5,10 0,10', 7: '0,18 6,18 2,0', 8: '1,0 5,0 6,2 6,8 5,9.5 6,11 6,16 5,18 1,18 0,16 0,11 1,9.5 5,9.5|1,9.5 0,8 0,2 1,0', 9: '0,2 1,0 5,0 6,2 6,16 5,18 1,18 0,16 0,10 1,8 6,8', L: '0,18 0,0 6,0', R: '0,0 0,18 5,18 6,16 6,11 5,9 0,9|3.4,9 6,0' };

class Sheet {
  constructor() { this.P = []; this.S = []; this.O = []; this.K = []; this.I = []; }
  point(x, y, sx, sy, on, kind, param) { this.P.push(x, 0, -y); this.S.push(sx, -sy); this.O.push(...on); this.K.push(kind, param); return this.P.length / 3 - 1; }
  /** A strip along points, `half` metres to each side. */
  strip(pts, half, kind, param = 0) {
    pts = pts.filter((p, i) => !i || Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > .05); const n = pts.length; if (n < 2) return; const s = [0]; for (let i = 1; i < n; i++) s.push(s[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); let before;
    for (let i = 0; i < n; i++) {
      const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], p = pts[i], u = [p[0] - a[0], p[1] - a[1]], v = [b[0] - p[0], b[1] - p[1]], l = Math.hypot(...u) || 1, m = Math.hypot(...v) || 1; let tx = u[0] / l + v[0] / m, ty = u[1] / l + v[1] / m; const t = Math.hypot(tx, ty) || 1; tx /= t; ty /= t; const wide = Math.min(1.7, 1 / Math.max(.4, i && i < n - 1 ? tx * u[0] / l + ty * u[1] / l : 1));
      const q = [1, -1].map(e => this.point(p[0], p[1], -ty * wide * e, tx * wide * e, [half * e, half, s[i], s[n - 1]], kind, param)); if (before) this.I.push(before[0], before[1], q[0], q[0], before[1], q[1]); before = q;
    }
  }
  area(rings, param) {
    const v = rings.map(r => r.map(([x, y]) => new THREE.Vector2(x, y))); if (THREE.ShapeUtils.isClockWise(v[0])) v[0].reverse(); v.slice(1).forEach(r => { if (!THREE.ShapeUtils.isClockWise(r)) r.reverse(); }); let long = 0, way = [1, 0]; v[0].forEach((p, i) => { const q = v[0][(i + 1) % v[0].length], l = p.distanceTo(q); if (l > long) { long = l; way = [(q.x - p.x) / l, (q.y - p.y) / l]; } });   // slabs lie along the longest edge
    const at = this.P.length / 3; for (const p of v.flat()) this.point(p.x, p.y, 0, 0, [p.x * way[0] + p.y * way[1], 1, p.y * way[0] - p.x * way[1], 1], APRON, param); for (const f of THREE.ShapeUtils.triangulateShape(v[0], v.slice(1))) this.I.push(at + f[0], at + f[1], at + f[2]);
  }
  text(word, x, y, hx, hy, size) {   // read by somebody who comes along h, from its foot at x, y
    [...word].forEach((c, i) => { const left = (i - word.length / 2) * 9 + 1.5; for (const line of GLYPHS[c].split('|')) this.strip(line.split(' ').map(q => { const [a, b] = q.split(',').map(Number), u = (left + a) * size, v = b * size; return [x + hy * u + hx * v, y - hx * u + hy * v]; }), .85 * size, PAINT); });
  }
}

const inside = (r, x, y) => { let yes = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > y) !== (r[j][1] > y) && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) yes = !yes; return yes; };
/** `fields`: from works.json, `airports`: from planes.json. Built into the group `all`, in steps, since the whole takes a tenth of a second and more. */
export function* airfield(fields, airports, all) {
  all.material = material();
  for (const [code, f] of Object.entries(fields)) { const s = new Sheet();
    const lines = f.lines.map(([kind, hard, d]) => [kind, hard, pairs(d)]), runs = Object.entries(airports[code].runways), stands = f.stands.map(([size, d]) => [size, pairs(d)]);
    for (const [kind, hard, p] of lines) if (kind === 1) s.strip(p, 21, SHOULDER, hard);
    yield; f.aprons.forEach((r, i) => s.area(r.map(pairs), (i * .37 + .1) % 1)); yield;
    for (const [, p] of stands) s.strip([...p.slice(0, -1), p.at(-1)], 7, STAIN);
    const slabs = f.aprons.map(r => r.map(pairs)), bare = p => { let n = 0, all = 0; for (let i = 1; i < p.length; i++) for (const t of [.2, .5, .8]) { const x = p[i - 1][0] + (p[i][0] - p[i - 1][0]) * t, y = p[i - 1][1] + (p[i][1] - p[i - 1][1]) * t, l = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); all += l; if (slabs.some(r => inside(r[0], x, y) && !r.slice(1).some(h => inside(h, x, y)))) n += l; } return n > all * .55; };
    const paved = lines.filter(([kind, , p]) => kind === 1 || !bare(p));   // a lane between the stands is only a line on the slabs
    yield;
    for (const [kind, hard, p] of paved) s.strip(p, kind === 1 ? 12.2 : 11.6, TAXI, hard); for (const [kind, hard, p] of paved) s.strip(p, kind === 1 ? 10.9 : 11.2, INNER, hard); yield;
    const done = []; runs.forEach(([name, [x, y, hx, hy, long, wide]], i) => { const k = [[x, y], [x + hx * long * 10, y + hy * long * 10]].map(v => v.map(n => n / 10)).sort((a, b) => a[0] - b[0]); if (done.some(([a, b]) => Math.hypot(a[0] - k[0][0], a[1] - k[0][1]) + Math.hypot(b[0] - k[1][0], b[1] - k[1][1]) < 300)) return; done.push(k); s.strip([[x / 10, y / 10], [x / 10 + hx * long, y / 10 + hy * long]], wide / 2 + 9, RUNWAY, Math.floor(wide / 2) + (f.paved[i] ? .5 : 0)); });
    for (const [name, [x, y, hx, hy, long, wide, inset]] of runs) {   // what one reads and aims at when landing
      const at = (u, v) => [x / 10 + hx * u + hy * v, y / 10 + hy * u - hx * v], from = inset + 6, bars = wide > 50 ? 8 : 6;
      for (let k = 0; k < bars; k++) for (const e of [-1, 1]) { const v = e * (1.8 + 3.6 * k * (wide / 2 - 4) / (3.6 * (bars - 1) + 1.8)); s.strip([at(from, v), at(from + 45, v)], .9, PAINT); } s.strip([at(inset, -wide / 2), at(inset, wide / 2)], 1.5, PAINT);
      const [, n, side] = name.match(/(\d+)(\w?)/), foot = side ? from + 52 + 26 : from + 54; s.text(n, ...at(foot, 0), hx, hy, 1.1); if (side) s.text(side, ...at(from + 52, 0), hx, hy, 1.1);
      for (const [d, k] of [[150, 3], [300, 0], [450, 2], [600, 2], [750, 1], [900, 1]]) for (const e of [-1, 1]) if (!k) s.strip([at(inset + 310, e * 14), at(inset + 356, e * 14)], 4.5, PAINT); else for (let j = 0; j < k; j++) { const v = e * (10 + j * 3.3); s.strip([at(inset + d, v), at(inset + d + 22.5, v)], .95, PAINT); }
      for (let d = 60; d < inset - 60; d += 60) for (const e of [-1, 1]) s.strip([at(d, e * 4), at(d + 30, 0)], .5, PAINT);   // arrows on the part before the threshold
    }
    yield; for (const [, , p] of lines) s.strip(p, .6, CENTRE); for (const b of f.bars) s.strip(pairs(b), 2.2, BAR);
    for (const [size, p] of stands) { s.strip(p, .5, LEAD); const [x, y] = p.at(-1), q = p.at(-2), l = Math.hypot(x - q[0], y - q[1]), hx = (x - q[0]) / l, hy = (y - q[1]) / l, w = [17, 21, 33][size], b = [30, 38, 62][size], at = (u, v) => [x + hx * u - hy * v, y + hy * u + hx * v]; for (const e of [-1, 1]) s.strip([at(6, 4 * e), at(5, 9 * e), at(-b * .45, w * e), at(-b * .86, w * e)], .35, BOX); s.strip([at(0, -1.6), at(0, 1.6)], .35, LEAD); }
  yield; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(s.P, 3)); g.setAttribute('side', new THREE.Float32BufferAttribute(s.S, 2)); g.setAttribute('on', new THREE.Float32BufferAttribute(s.O, 4)); g.setAttribute('kind', new THREE.Float32BufferAttribute(s.K, 2)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(s.I), 1));
  const m = new THREE.Mesh(g, all.material); g.computeBoundingSphere(); m.renderOrder = -12; all.add(m); yield;
  }
}

function material() {
  return floored(new THREE.ShaderMaterial({ side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { ...shared, uPixel: { value: .001 }, uShow: { value: 1 } },
    vertexShader: `attribute vec2 side, kind; attribute vec4 on; uniform float uPixel; varying vec4 vOn; varying vec2 vKind; varying vec3 vAt; void main() {   // thin lines never get thinner than a pixel: they fade instead
        float px = distance(position, cameraPosition) * uPixel, wide = on.y; if (kind.x != ${APRON}. && wide < 3.) wide = max(wide, px * .7); vOn = on; vKind = kind; vAt = position; if (kind.x != ${APRON}.) { vAt.xz += side * wide; vOn.x = sign(on.x) * wide; } gl_Position = projectionMatrix * viewMatrix * vec4(vAt, 1.); }`,
    fragmentShader: `uniform float uDay, uHazeNear, uHazeFar, uShow; uniform vec3 uHaze, uTone; ${AIR} ${NOISE} varying vec4 vOn; varying vec2 vKind; varying vec3 vAt;
      float line(float x, float at, float half_, float w) { return clamp((half_ - abs(x - at)) / w + .5, 0., 1.) * min(1., 2. * half_ / w + .15); }
      /** Slabs with their joints, each a little different, some of them new. */
      vec3 slabs(vec2 q, vec3 c, float size, float px) { vec2 g = q / size, i = floor(g), f = abs(fract(g) - .5) * size; float one = dice(i + 7.), few = dice(floor(g / vec2(6., 4.)) + 31.), joint = max(line(f.x, size * .5, .07, max(px, .02)), line(f.y, size * .5, .07, max(px, .02)));
        float near_ = 1. - smoothstep(1., 6., px); c *= (1. + .16 * (one - .5) * near_) * (.94 + .12 * few); if (one > .97) c *= 1. + .16 * near_; return c * (1. - .42 * joint * (1. - smoothstep(.5, 1.6, px))); }
      vec3 tar(vec2 q, float px, float old) { float a = cloudy(q / vec2(3.7, 41.)), b = cloudy(q / 17.), n = px < .2 ? dice(floor(q * 9.)) : .5; vec3 c = mix(vec3(.108, .112, .113), vec3(.182, .186, .183), clamp(old + .7 * (b - .5) + .5 * (a - .5), 0., 1.)); return c * (.92 + .16 * n); }
      void main() {
        vec3 ray = vAt - cameraPosition; float far = length(ray), px = max(length(dFdx(vAt)), length(dFdy(vAt))) * .75, night = 1. - uDay, a = 1., x = vOn.x, s = vOn.z, half_ = vOn.y; vec2 p = vAt.xz; vec3 c, glow = vec3(0.); int kind = int(vKind.x + .5);
        float blot = cloudy(p / 29.) * .5 + cloudy(p / 7.3) * .3 + cloudy(p / 113.) * .4;
        if (kind == ${APRON}) { c = slabs(vOn.xz, mix(vec3(.318, .322, .310), vec3(.268, .273, .264), vKind.y), 7.62, px); c *= .80 + .32 * blot; float oil = smoothstep(.62, .82, cloudy(p / 5.1) * .6 + cloudy(p / 1.7) * .4); c *= 1. - .14 * oil; glow = c * vec3(1., .90, .72) * night * .34; }
        else if (kind == ${SHOULDER}) { c = tar(p, px, .35) * .92; float edge = half_ - abs(x); a = smoothstep(0., 1.1, edge + 1.6 * (cloudy(p / 23.) - .5) - .3); glow = c * .05 * night; }
        else if (kind == ${TAXI} || kind == ${INNER}) { bool hard = vKind.y > .5; c = hard ? slabs(vec2(s, x), vec3(.268, .272, .262), 7.62, px) * (.82 + .28 * blot) : tar(vec2(x, s), px, .72) * 1.12; c *= 1. - .10 * exp(-pow((abs(x) - 3.4) / 1.9, 2.)) * (.5 + cloudy(p / 40.));
          if (kind == ${TAXI}) { float w = max(px, .02), y = line(abs(x), 11.35, .15, w) + line(abs(x), 11.8, .15, w); c = mix(c, vec3(.60, .40, .035), min(y, 1.) * .9 * (1. - smoothstep(1.5, 5., px))); float d = abs(mod(s + 15., 30.) - 15.); glow = vec3(.05, .12, 1.) * night * 2.4 * smoothstep(max(.35, px), 0., length(vec2(d, abs(x) - 12.))) * min(1., .8 / max(px, .1)); } glow += c * .06 * night; }
        else if (kind == ${RUNWAY}) { float wide = floor(vKind.y * 2. + .25) * .5; bool hard = fract(wide) > .3; wide = floor(wide); float off = abs(x), end = min(s, vOn.w - s), w = max(px, .02); vec3 base = hard ? slabs(vec2(s, x), vec3(.30, .295, .285), 7.62, px) * (.80 + .3 * blot) : tar(vec2(x, s), px, .25) * .92;
          c = off < wide + .5 ? base : tar(p, px, .4) * .95; a = smoothstep(0., 1.5, half_ - off); float touch = smoothstep(180., 330., end) * (1. - smoothstep(520., 1150., end)), streak = .55 + .75 * cloudy(vec2(x * 1.7, s / 60.)); c = mix(c, vec3(.045), clamp(touch * streak * exp(-pow(off / 8.5, 2.)) * .85, 0., .82)); c *= 1. - .16 * exp(-pow((off - 4.) / 2.5, 2.));
          float dash = step(mod(s, 61.), 36.); float white = line(off, 0., .45, w) * dash * step(110., end) + line(off, wide - 1.2, .5, w); c = mix(c, vec3(.74), min(white, 1.) * (.86 - .25 * blot)); c = mix(c, vec3(.60, .40, .035), .8 * step(wide + 1., off) * step(off, half_ - 1.) * step(end, 0.));
          float d = abs(mod(s + 30., 60.) - 30.), m = abs(mod(s + 7.5, 15.) - 7.5), spot = max(.35, px); glow = night * (vec3(1., .93, .78) * 3.2 * smoothstep(spot, 0., length(vec2(d, off - wide - 1.5))) + vec3(1., .96, .9) * 2.2 * smoothstep(spot, 0., length(vec2(m, off)))) * min(1., .8 / max(px, .1)); }
        else if (kind == ${CENTRE} || kind == ${LEAD}) { float w = max(px, .02); c = vec3(.66, .43, .03); a = line(x, 0., .16, w) * .92; float rim = line(x, 0., .42, w) * (1. - a) * (1. - smoothstep(.3, .9, px)); if (rim > a) { c = vec3(.03); } a = max(a, rim * .6); a *= 1. - smoothstep(2., 7., px) * .7; if (kind == ${CENTRE}) { float d = abs(mod(s + 7.5, 15.) - 7.5), on = smoothstep(max(.3, px), 0., length(vec2(d, x))) * night * min(1., .7 / max(px, .1)); glow = vec3(.03, 1., .35) * on * 1.6; a = max(a, on); } }
        else if (kind == ${PAINT}) { c = vec3(.76); a = line(x, 0., half_, max(px, .02)) * (.92 - .45 * smoothstep(.45, .85, cloudy(p / 2.3))); a *= 1. - .5 * smoothstep(5., 12., px); }
        else if (kind == ${BAR}) { float w = max(px, .02), y = x + 2.2; float solid = line(y, .3, .15, w) + line(y, .9, .15, w), dash = (line(y, 1.5, .15, w) + line(y, 2.1, .15, w)) * step(mod(s, 1.8), .9); a = min(1., solid + dash) * .95; c = vec3(.66, .43, .03); if (a < .3 && px < .3) { c = vec3(.03); a = .7 * step(y, 2.6); } }
        else if (kind == ${BOX}) { a = line(x, 0., .10, max(px, .02)) * .7; c = vec3(.62, .05, .035); a *= 1. - smoothstep(.12, .5, px); }
        else { float back = vOn.w - s; c = vec3(.055, .052, .048); float path = max(exp(-pow(x / 1.1, 2.)) * .5, exp(-pow((abs(x) - 3.1) / 1.1, 2.)) * .30), drip = smoothstep(.45, .75, cloudy(p / 2.3)) * smoothstep(7., 1., length(vec2(x, max(abs(back - 14.) - 8., 0.) * .5))); a = clamp(path * (.3 + .7 * cloudy(p / 11.)) * .55 + drip * .30, 0., .38) * smoothstep(0., 18., s) * smoothstep(-1., 6., back); }
        a *= uShow; if (a < .01) discard; c = c * uTone * mix(1., .55, night) + glow; gl_FragColor = vec4(mix(aired(film(c), ray), uHaze, smoothstep(uHazeNear, uHazeFar, far)), a);
        #include <colorspace_fragment>
      }` }));
}
