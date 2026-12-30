// Real hills, on computers: the city on a grid of 20 m, its suburbs on one of 160 m (tools/hills/heights.py). ?hills=0 in the address is the way back to the flat map; then none of this is loaded.
// Hills switch themselves off when the graphics card refuses the test program below or reports an error in the first pictures, and on a slow computer: they are the first thing pace.js gives up after pixels.
// What may go first here: the shadows of hills (shades()), then the levels of houses (the picture of pads()), then hills as a whole.
//
// The whole map goes on living in a flat world: places, shadows, what hides what, the camera, the mirror of the water. Only at the very end, when the graphics card
// works out where on the screen a corner lies, is it lifted by the height of the ground there, less the height of the ground one looks at. So the middle of the picture stays where it was.
// Two things make that work without touching a single one of the map's shaders:
//  - What stands: LIFT is put behind the last line of every vertex shader on its way to the graphics card. From the place on the screen it works out where in the world the corner is.
//    Great bridges, which are as high above the sea as they really are, say SPAN and stay level.
//  - What lies flat (streets, lawns, water, photos, shade): these are large pieces, painted one over the other. They are drawn first, flat as ever, into a picture of their own, and that is then laid over the ground: a net of
//    triangles that are small nearby and large far away.
import * as THREE from 'three';
import { light } from './light.js';
import { LEVEL } from './water.js';
import { aside, blank } from './ready.js';
import { AIR, Cliffs, FINE, HOLE, STONE } from './cliffs.js';

const UNIT = 31, AROUND = 192, OUT = 168;   // the last of the graphics card's places for textures, which three.js never reaches; the net
const HEIGHT = `
layout(std140) uniform Hills { vec4 hEye, hRight, hUp, hBack, hLens, hBox, hMore, hWide, hPad, hLevel, hShade, hCliff; }; uniform highp sampler2D hHeights, hAround, hPads, hLevels, hShades, hHomes, hCliffs;${FINE}float evenAt(vec2 w, bool span) { vec2 p = vec2(w.x, -w.y), q = (p - hBox.xy) * hBox.zw, e = min(q, 1. - q), both = vec2(1., span ? 1. : 0.); float near = e.x <= 0. || e.y <= 0. ? 0. : smoothstep(0., .04, e.x) * smoothstep(0., .04, e.y), h = 0.;   // the city's fine grid, and around it the coarse one of the suburbs
  if (near < 1.) { vec2 r = (p - hWide.xy) * hWide.zw, f = min(r, 1. - r); if (f.x > 0. && f.y > 0.) h = dot(textureLod(hAround, r, 0.).rg, both) * smoothstep(0., .04, f.x) * smoothstep(0., .04, f.y); }
  return near > 0. ? mix(h, dot(textureLod(hHeights, q, 0.).rg, both), near) : h; }
float hillAt(vec2 w, bool span) { return evenAt(w, span) + (span ? 0. : fineAt(w)); }
float topAt(vec2 w) { float h = hillAt(w, false); if (cliffOf(w).x < 0) return h; vec2 e = vec2(2.5, 0.), g = vec2(fineAt(w + e) - fineAt(w - e), fineAt(w + e.yx) - fineAt(w - e.yx)); float l = length(g); if (l < 4.) return h; g /= l; for (float r = 2.; r < 8.; r += 2.) h = max(h, hillAt(w + g * r, false)); return h; }   // the cliffs of cliffs.js are not for bridges and raised roads, whose heights go by the smooth ground
float hillAt(vec2 w) { return hillAt(w, false); }
float levelAt(vec2 s) { float l = hillAt(s, false); vec2 q = (floor(s - hLevel.xy + .5) + .5) * hLevel.z, e = min(q, 1. - q); if (hLevel.w <= 0. || e.x <= 0. || e.y <= 0.) return l; vec4 t = textureLod(hLevels, q, 0.); if (t.r > 1e3) return l;
  bool door = t.a > .5, street = t.r < .06; float lo = door ? t.b : street ? t.r * 4096. : t.r - 1., hi = door ? t.a - 1. : 256. - (street ? t.g * 4096. : t.g); return mix(l, hi - min(.5 * (hi - lo), door || street ? 1.2 : 1.5), smoothstep(0., .1, min(e.x, e.y))); }   // the level of the house whose spot is s, where the picture of levels knows it: see dots in pads()
float homeAt(float n, vec2 s) { float l = n < .5 ? 0. : texelFetch(hHomes, ivec2(int(n) & 255, int(n) >> 8), 0).r; return l > 0. ? l - 1. : levelAt(s); }   // the same for a drawn building, which has a number: see homes()
float shadeAt(vec3 p) { vec2 q = (p.xz - hShade.xy) * hShade.z, e = min(q, 1. - q); if (hShade.w <= 0. || e.x <= 0. || e.y <= 0.) return 0.; return hShade.w * smoothstep(-1.5, 2.5, textureLod(hShades, q, 0.).r - p.y) * smoothstep(0., .08, min(e.x, e.y)); }   // how much darker a place is, x and z of the map and height above the sea, because a hill stands between it and the sun: see shades()
vec2 padAt(vec2 w) { vec2 q = (w - hPad.xy) * hPad.z, e = min(q, 1. - q); if (hPad.w <= 0. || e.x <= 0. || e.y <= 0.) return vec2(0.); vec2 t = textureLod(hPads, q, 0.).rg; return vec2(t.r, t.g * smoothstep(0., .12, min(e.x, e.y))); }   // the level a house stands on, and how much it counts here
`;
/** hMore: the height that counts as nothing, whether to lift, the third number of the lens.
 *  A house stands level, as a whole, on the ground before its street door (further out: at the height of the ground at its `spot`); where the ground is lower than that, the feet of its walls reach down to it, and where it is higher, the ground covers them.
 *  What belongs to a house but knows nothing of it (things on roofs, shops, signs, stoops: ON_HOUSE) asks the picture of levels, see pads(). Further out than that picture reaches these lean with the ground, as all else does that stands on it. */
const KINDS = {
  ground: 'float h_ = hillAt(w_.xz, false);', span: 'float h_ = hillAt(w_.xz, true);',
  deck: 'float h_ = hillAt(w_.xz, DECKED);',   // walk.js: some of its lines and figures are on a bridge, the others on the ground; DECKED says which
  wall: 'float l_ = homeAt(home, (modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz), u_ = hillAt(w_.xz, false), h_ = position.y <= .01 ? min(l_, u_) : l_; FOOT',   // FOOT: tells the pixels how far a corner was pulled down, and where the ground is, so that windows stay in level rows and what shows below them is a base (city.js)
  house: 'float h_ = hillAt(w_.xz, false); vec2 p_ = padAt(w_.xz); if (p_.y > 0.) h_ = mix(h_, w_.y <= .06 ? min(p_.x, h_) : p_.x, p_.y);',
  front: 'vec3 q_ = (modelMatrix * vec4(spot.xyz, 1.)).xyz; vec2 p_ = padAt(q_.xz + vec2(-cos(spot.w), sin(spot.w)) * .7); float u_ = hillAt(w_.xz, false), o_ = hillAt(q_.xz, false), l_ = mix(o_, p_.x, p_.y), h_ = held < -1.5 ? spot.y > .4 ? l_ : o_ : held < -.5 ? w_.y <= .06 ? min(l_, u_) : l_ : held > 2.25 && l_ - o_ < -.5 ? -1e5 : held > 0. ? mix(u_, held > 2.25 && l_ - o_ > 2.7 ? o_ : l_, clamp(w_.y / held, 0., 1.)) : u_;',   // fronts.js: what hangs on a wall takes the level of the house behind it; a stoop or a canopy reaches from the ground up to that level, the canopy goes with the lobby door in facade.js: down to the sidewalk where that is in the base, away (far under the ground) where there is none, see entered(); bins and pots stand upright on the ground; fences and sidewalk sheds run along with it. `held` says which, HELD in fronts.js
  thing: 'vec2 s_ = (modelMatrix * vec4(spot.x, 0., spot.z, 1.)).xz, p_ = padAt(s_); float h_ = mix(hillAt(s_, false), p_.x, p_.y);',   // what stands on a roof, as a whole
  edge: 'vec2 a_ = from.xz, e_ = EDGE - a_, n_ = e_ / max(length(e_), .01), p_ = padAt((modelMatrix * vec4(a_.x + e_.x * .5 + n_.y * 1.5, 0., a_.y + e_.y * .5 - n_.x * 1.5, 1.)).xz); float h_ = mix(hillAt(w_.xz, false), p_.x, p_.y);',   // the edge of a roof, as a whole: asked for 1.5 m inside its house, for its corners may lie over the neighbour's
  tree: 'vec2 s_ = (modelMatrix * vec4(tree.x, 0., tree.y, 1.)).xz; float h_ = hillAt(s_, false); { float i_ = fineAt(s_ + vec2(2.5, 0.)) - fineAt(s_ - vec2(2.5, 0.)), j_ = fineAt(s_ + vec2(0., 2.5)) - fineAt(s_ - vec2(0., 2.5)); if (i_ * i_ + j_ * j_ > 42.) h_ = -1e5; else if (i_ == 0. && j_ == 0.) h_ = hillAt(w_.xz, false); }',   // a tree at a cliff stands as a whole on the ground at its trunk, and none stands on a sheer face; elsewhere it leans with the ground
  words: 'vec2 s_ = (modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz; float h_ = hillAt(s_, false); vec2 p_ = padAt(s_); if (p_.y > 0.) h_ = mix(h_, p_.x, p_.y);',   // lettering.js: a whole line of words takes the level of one spot inside its house, or its letters would bend where they reach past the wall
  rail: 'float h_ = uKind >= RAILS && uKind <= GUARDS ? topAt(w_.xz) : hillAt(w_.xz, false);',   // lawns.js: a wall or a railing at the edge of a cliff keeps to the top, for at its feet in the map the ground may fall away already
  place: 'float h_ = topAt((modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz); h_ = h_ > hillAt((modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz, false) ? h_ : hillAt(w_.xz, false); if (more.y >= 512.) { float o_ = hillAt((modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz, false); h_ = position.y <= .01 ? min(h_, o_) : o_; }',   // places.js: a part marked level (a terrace, a house in a park) stands as a whole on the ground at its middle, its feet reach down
};
const LIFT = (kind, foot) => `
  hShade_ = 1.; if (hMore.y > 0. && gl_Position.xyz != vec3(2.)) { vec4 g_ = gl_Position; vec3 v_ = vec3((g_.x - hLens.z * g_.w) / hLens.x, (g_.y - hLens.w * g_.w) / hLens.y, -g_.w), w_ = hEye.xyz + hRight.xyz * v_.x + hUp.xyz * v_.y + hBack.xyz * v_.z; ${(KINDS[kind.replace(/^rim$/, 'edge')]).replace('FOOT', foot ? 'vFoot = vec2(h_ - l_, u_ - l_);' : '').replace('EDGE', kind === 'rim' ? 'vec2(from.w, to.x)' : 'to.xy')} hShade_ -= shadeAt(vec3(w_.x, h_ + max(w_.y, 0.), w_.z));
    vec3 d_ = (h_ - hMore.x) * vec3(hRight.y, hUp.y, hBack.y); gl_Position += vec4(hLens.x * d_.x - hLens.z * d_.z, hLens.y * d_.y - hLens.w * d_.z, hMore.z * d_.z, -d_.z); }
`;
const FRONT = 'attribute vec4 tint, spot, size, tone;', WALL = /attribute vec4 wall, look;\s*attribute vec2 spot;/, SIDE = 2048;   // how the programs for walls are known; corners of the picture of levels

/** Row `j` of a grid of whole numbers, from the bytes tools/hills wrote at `from`, all low ones and then all high ones: each number less the one before it (the row's first less the one below) or, in the smaller files (`plain`), less where the plane through its neighbours before, below and before that one would be, with the sign in the last bit. */
export function row(d, from, a, j, w, n, plain) {
  let i = j * w; const end = i + w; if (!plain) { a[i] = (j ? a[i - w] : 0) + (d[from + i] | d[from + n + i] << 8); while (++i < end) a[i] = a[i - 1] + (d[from + i] | d[from + n + i] << 8); return; }
  const of = i => { const v = d[from + i] | d[from + n + i] << 8; return v & 1 ? -(v + 1 >> 1) : v >> 1; }; a[i] = (j ? a[i - w] : 0) + of(i); if (!j) while (++i < end) a[i] = a[i - 1] + of(i); else while (++i < end) a[i] = a[i - 1] + a[i - w] - a[i - w - 1] + of(i);
}

export class Hills {
  constructor(renderer, scene) {
    this.renderer = renderer; this.scene = scene; const gl = this.gl = renderer.getContext(); this.data = new Float32Array(48); this.on = false; this.zero = 0; this.triangles = 0;
    // First a small program with all that is added to others: where the graphics card won't have it, the map stays flat, and nothing else is touched.
    { const p = gl.createProgram(), part = (type, text) => { const s = gl.createShader(type); gl.shaderSource(s, '#version 300 es\nprecision highp float; precision highp int;\n' + text); gl.compileShader(s); gl.attachShader(p, s); return s; };
      const a = part(gl.VERTEX_SHADER, `uniform mat4 modelMatrix; in vec3 position; in vec2 spot; in float home; out float hShade_;\n${HEIGHT}\nvoid main() { gl_Position = vec4(position, 1.); ${LIFT('wall')} ${LIFT('house')} ${LIFT('span')} }`), b = part(gl.FRAGMENT_SHADER, 'in float hShade_; out vec4 c; void main() { c = vec4(hShade_); }');
      gl.linkProgram(p); this.broken = !gl.getProgramParameter(p, gl.LINK_STATUS); if (this.broken) console.warn('No hills on this graphics card', gl.getShaderInfoLog(a), gl.getProgramInfoLog(p)); gl.deleteShader(a); gl.deleteShader(b); gl.deleteProgram(p); if (this.broken) return; }
    const source = gl.shaderSource.bind(gl), use = gl.useProgram.bind(gl), known = new WeakSet(); this.rise = (x, y) => this.lift(x, y); this.checks = 0;
    // three.js hands over the two halves of a program one after the other, first the one for corners, then the one for pixels: the second learns from the first whether a hill may shade what it draws.
    const create = gl.createShader.bind(gl), kinds = new WeakMap(); let shaded = false; gl.createShader = type => { const s = create(type); if (s) kinds.set(s, type); return s; };
    gl.shaderSource = (s, text) => { if (kinds.get(s) === gl.FRAGMENT_SHADER) return source(s, shaded ? this.dimmed(text) : text); const out = this.lifted(text); shaded = out !== text; source(s, out); };
    gl.useProgram = p => { use(p); if (p && !known.has(p)) { known.add(p); ['hHeights', 'hAround', 'hPads', 'hLevels', 'hShades', 'hHomes', 'hCliffs'].forEach((name, k) => { const at = gl.getUniformLocation(p, name); if (at) gl.uniform1i(at, UNIT - k); }); } };
    this.block = gl.createBuffer(); gl.bindBuffer(gl.UNIFORM_BUFFER, this.block); gl.bufferData(gl.UNIFORM_BUFFER, 192, gl.DYNAMIC_DRAW); gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, this.block);
    const { shadowMap } = renderer, shade = shadowMap.render.bind(shadowMap); shadowMap.render = (lights, scene, camera) => { const { mask } = camera.layers, was = this.on; camera.layers.mask = -1; this.say(false); shade(lights, scene, camera); camera.layers.mask = mask; this.say(was); };   // shadows belong to the flat world
    this.net(); this.prepare();
  }
  lifted(text) {
    if (!text.includes('gl_Position') || text.includes('hillAt(') || text.includes('#define FLATLAND') || text.includes('gl_Position.w * .999;')) return text;   // the sky stays where it is
    const main = text.search(/void\s+main\s*\(/), end = text.lastIndexOf('}'); const wall = WALL.test(text) && !text.includes('#define SPAN'), front = text.includes(FRONT), old = text.includes('#define varying'); return text.slice(0, main) + HEIGHT + (wall && !text.includes('float home') ? (old ? 'attribute' : 'in') + ' float home;\n' : wall ? '' : front ? (old ? 'attribute' : 'in') + ' float held;\n' : '') + (old ? 'varying' : 'out') + ' float hShade_;\n' + text.slice(main, end) + LIFT(front ? 'front' : text.includes('#define SPAN') ? 'span' : text.includes('#define DECKED') ? 'deck' : wall ? 'wall' : /attribute vec4 tree\b/.test(text) ? 'tree' : text.includes('#define LETTERED') ? 'words' : text.includes('#define ON_HOUSE') ? (/attribute vec4 (share, )?spot, size;/.test(text) ? 'thing' : text.includes('attribute vec4 from, to;') ? 'rim' : /attribute vec4 (part, )?from; attribute vec4 to;/.test(text) ? 'edge' : 'house') : text.includes('#define PLACED') ? 'place' : text.includes('#define RAILS') ? 'rail' : 'ground', /\bvFoot\b/.test(text)) + text.slice(end);
  }
  /** The half of a program that colours the pixels: what a hill shades is darker. */
  dimmed(text) {
    const main = text.search(/void\s+main\s*\(/); if (main < 0 || !text.includes('gl_FragColor')) return text; let end = text.indexOf('{', main), deep = 0; if (end < 0) return text;
    for (; end < text.length; end++) { const c = text[end]; if (c === '{') deep++; else if (c === '}' && !--deep) break; } if (end >= text.length) return text;
    return text.slice(0, main) + (text.includes('#define varying') ? 'varying' : 'in') + ' float hShade_;\n' + text.slice(main, end) + '\n  gl_FragColor.rgb *= hShade_;\n' + text.slice(end);
  }
  /** Reads the heights, in small steps, so that the map does not stand still meanwhile; until they are there the map is drawn flat. `city`: the file with the city alone (tools/hills/parts.mjs), after which the suburbs' own comes when `later` says so; without these, `all` has both. */
  async load(all, city, suburbs, later) {
    const first = await fetch(city); if (!first.ok) return this.read(await fetch(all).then(r => { if (!r.ok) throw new Error(all); return r.arrayBuffer(); }));
    this.bound(1, () => { const { gl } = this; gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); });   // the suburbs are flat until their heights are here
    await this.read(await first.arrayBuffer()); later?.().then(() => fetch(suburbs)).then(r => { if (!r.ok) throw new Error(suburbs); return r.arrayBuffer(); }).then(b => this.read(b)).then(() => this.more?.()).catch(e => console.warn('The hills of the suburbs did not load', e)); return this;
  }
  async read(file) {
    const all = new Uint8Array(file), cut = all.indexOf(10), areas = JSON.parse(new TextDecoder().decode(all.subarray(0, cut)));
    const d = new Uint8Array(await new Response(new Blob([all.subarray(cut + 1)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()), { gl } = this, grids = this.grids?.slice() || []; let from = 0, busy = performance.now();
    const breath = async () => { if (performance.now() - busy > 12) { await new Promise(r => setTimeout(r)); busy = performance.now(); } };
    for (const [x, y, step, w, h, per, plain] of areas) {
      const n = w * h, a = new Int16Array(n), rg = new Uint16Array(n * 2), half = new Uint16Array(65536); for (let v = -8192; v < 24576; v++) half[v & 65535] = THREE.DataUtils.toHalfFloat(v / per);
      for (let plane = 0; plane < 2; plane++, from += 2 * n) { const at = plane ? new Int16Array(n) : a; for (let j = 0; j < h; j++) { row(d, from, at, j, w, n, plain); if (j % 64 === 63) await breath(); }   // the ground, and what to add to it for bridges
        for (let i = 0; i < n; i++) { const v = at[i]; if (v) rg[i * 2 + plane] = half[v & 65535]; if (i % 400000 === 1) await breath(); } }
      const t = gl.createTexture(), k = grids.length; this.bound(k, () => { gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
        const kept = [gl.UNPACK_FLIP_Y_WEBGL, gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, gl.UNPACK_ALIGNMENT].map(k => [k, gl.getParameter(k)]); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 2); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG16F, w, h, 0, gl.RG, gl.HALF_FLOAT, rg); for (const [k, v] of kept) gl.pixelStorei(k, v); });
      this.data.set([x - step / 2, y - step / 2, 1 / (w * step), 1 / (h * step)], k ? 28 : 20); grids.push({ x: x - step / 2, y: y - step / 2, step, w, h, per, heights: a, texture: t }); await breath();
    } this.grids = grids; if (this.pad) this.pad.side = 0; if (this.shade) this.shade.side = 0; return this;
  }
  /** Cliffs come after the hills. Without them the ground stays as smooth as it is. */
  steep(file) { return this.cliffs.load(file).then(() => { if (this.pad) this.pad.side = 0; if (this.shade) this.shade.side = 0; this.more?.(); }); }
  bound(k, what) { const { gl } = this, was = gl.getParameter(gl.ACTIVE_TEXTURE); gl.activeTexture(gl.TEXTURE0 + UNIT - k); what(); gl.activeTexture(was); }
  /** The height of the ground at a place of the map, the same as hillAt() above. */
  at(x, y) {
    let z = 0; if (!this.grids) return 0;
    for (let k = this.grids.length - 1; k >= 0; k--) {
      const { w, h, step, heights, per, x: x0, y: y0 } = this.grids[k], u = (x - x0) / step - .5, v = (y - y0) / step - .5; if (u < -.5 || v < -.5 || u > w - .5 || v > h - .5) continue;
      const c = (i, n) => i < 0 ? 0 : i > n - 1 ? n - 1 : i, i = Math.floor(u), j = Math.floor(v), s = u - i, t = v - j, g = (i, j) => heights[c(j, h) * w + c(i, w)], edge = q => THREE.MathUtils.smoothstep(Math.min(q, 1 - q), 0, .04), near = edge((u + .5) / w) * edge((v + .5) / h);
      z += (((g(i, j) * (1 - s) + g(i + 1, j) * s) * (1 - t) + (g(i, j + 1) * (1 - s) + g(i + 1, j + 1) * s) * t) / per - (k ? 0 : z)) * near;
    } return z + this.cliffs.at(x, y);
  }
  /** By how much something on the ground at (x, y) shows higher than the flat world says. */
  lift(x, y) { return this.idle ? 0 : this.at(x, y) - this.zero; }
  /** The flat place that shows under a ray, for taps: the ray is followed until it meets the ground. Turns the ray so that it leads there in the flat world. */
  bend(ray) {
    const { origin: o, direction: d } = ray; let a = 0; if (this.idle) return false; const under = t => o.y + d.y * t < this.lift(o.x + d.x * t, -o.z - d.z * t);
    for (let t = 2; t < 6e4; t *= 1.02) { if (!under(t)) { a = t; continue; } let b = t; for (let k = 0; k < 20; k++) { const m = (a + b) / 2; if (under(m)) b = m; else a = m; } d.set(o.x + d.x * a, 0, o.z + d.z * a).sub(o).normalize(); return true; } return false;
  }
  /** The first house under a ray that has not been bent, as `city.struck` tells it. A house stands as high as the ground at its feet, which may be well above or below the ground behind it that bend() goes by:
   *  so the ray is sent through the flat map once for each height the ground has under it, two metres at a time, and only houses at about that height count. */
  struck(ray, city) {
    const { origin: o, direction: d } = ray.ray, from = o.y, levels = new Map(), up = h => this.lift(h.point.x, -h.point.z); if (this.idle) return city.struck(ray)[0];
    for (let t = 2, over; t < 6e4 && (over = o.y + d.y * t - this.lift(o.x + d.x * t, -o.z - d.z * t)) > -1; t += Math.max(4, Math.min(12, over / 8))) if (over < 450) { const l = Math.round(this.lift(o.x + d.x * t, -o.z - d.z * t) / 2) * 2; if (!levels.has(l)) levels.set(l, t); } else if (d.y > -.01) break;
    let best; for (const [l, t] of levels) {
      if (best && t > best.distance) break; o.y = from - l; let hit = city.struck(ray).find(h => Math.abs(up(h) - l) < 1.6); if (!hit) continue;
      o.y = from - up(hit); hit = city.struck(ray).find(h => Math.abs(h.distance - hit.distance) < 25) || hit; if (!(best?.distance < hit.distance)) best = hit;
    } o.y = from; return best;
  }
  say(on) { const { gl } = this; this.on = on; this.data[25] = on ? 1 : 0; gl.bindBuffer(gl.UNIFORM_BUFFER, this.block); gl.bufferSubData(gl.UNIFORM_BUFFER, 0, this.data); }
  /** What the hills draw for themselves, and the orders for its programs. They are given as soon as the map starts: a program that is used in the picture that orders it makes the page wait until the graphics card has translated it, on Windows up to some seconds. Until all are there the map is drawn flat, behind the loading screen (`waits`). */
  prepare() {
    const { renderer: r } = this; if (r.extensions.has('EXT_color_buffer_float') || r.extensions.has('EXT_color_buffer_half_float')) {
      const target = () => new THREE.WebGLRenderTarget(SIDE, SIDE, { format: THREE.RGFormat, type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, generateMipmaps: false });
      const paint = new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthTest: false, depthWrite: false, uniforms: { uPad: { value: new THREE.Vector4() } }, vertexShader: `${HEIGHT} attribute vec2 spot; attribute float home; uniform vec4 uPad; varying float vLevel;
        void main() { vLevel = homeAt(home, (modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz); gl_Position = vec4(((modelMatrix * vec4(position, 1.)).xz - uPad.xy) * uPad.z * 2. - 1., 0., 1.); }`, fragmentShader: 'varying float vLevel; void main() { gl_FragColor = vec4(vLevel, 1., 0., 1.); }' });
      const wider = new THREE.ShaderMaterial({ defines: { FLATLAND: 1 }, depthTest: false, depthWrite: false, uniforms: { uFrom: { value: null }, uReach: { value: 1 } }, vertexShader: 'void main() { gl_Position = vec4(position.xy, 0., 1.); }',
        fragmentShader: `uniform highp sampler2D uFrom; uniform int uReach; void main() { ivec2 p = ivec2(gl_FragCoord.xy), m = textureSize(uFrom, 0) - 1; vec2 c = texelFetch(uFrom, p, 0).rg;
          for (int k = 1; k <= 2 && c.g < .5; k++) for (int i = 0; i < 8 && c.g < .5; i++) { float a = float(i) * .7854; c = texelFetch(uFrom, clamp(p + ivec2(round(vec2(cos(a), sin(a)) * float(uReach * k) * .5)), ivec2(0), m), 0).rg; } gl_FragColor = vec4(c, 0., 1.); }` });
      // Before that, the levels: for each house the lowest and the highest ground at the feet of its walls, written where its `spot` lies, a metre for each dot. Every corner of every wall is drawn as a dot there, and the card keeps the least and the most.
      // The fourth number keeps the most, the others the least. Blue and the fourth: the lowest and highest ground before walls with a door or shops (the fourth plus one). Red and green: lowest h and lowest 256 - h, that is the highest, of walls on a street, both divided by 4096 so that they win over those of all other walls, which are kept as h + 1 and 256 - h.
      // The house then stands halfway between the two, but its highest corner never more than 1.2 m in the ground (without a street wall 1.5 m): it would hide the door.
      const dots = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.MinEquation, blendEquationAlpha: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, uniforms: { uLevel: { value: new THREE.Vector4() } },
        vertexShader: `${HEIGHT} attribute vec4 wall, look; attribute vec2 spot; uniform vec4 uLevel; varying vec4 vGround;
        void main() { vec2 s = (modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz; float h = hillAt((modelMatrix * vec4(position, 1.)).xz), at = mod(floor(look.a * 255. + .5), 6.); bool house = floor(wall.a * 255. / 16. + .5) < 8.5, street = house && at > 2.5, door = street && abs(at - 4.) > .5; vGround = vec4(street ? vec2(h, 256. - h) / 4096. : vec2(h + 1., 256. - h), door ? vec2(h, h + 1.) : vec2(1e4, 0.)); gl_PointSize = 1.; gl_Position = position.y <= .01 ? vec4((floor(s - uLevel.xy + .5) + .5) * uLevel.z * 2. - 1., 0., 1.) : vec4(2., 2., 2., 1.); }`, fragmentShader: 'varying vec4 vGround; void main() { gl_FragColor = vGround; }' });   // the places of walls are those of PLACE in shapes.js: 3 on a street, 4 the same without a door, 5 with shops
      const levels = new THREE.WebGLRenderTarget(SIDE, SIDE, { format: THREE.RGBAFormat, type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, generateMipmaps: false }), points = new THREE.Scene(); points.matrixWorldAutoUpdate = false;
      const all = new THREE.Scene(), one = new THREE.Scene(); all.matrixWorldAutoUpdate = one.matrixWorldAutoUpdate = false; const whole = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), wider); whole.frustumCulled = false; one.add(whole);
      this.pad = { first: target(), last: target(), paint, wider, all, one, dots, levels, points, dotted: [], eye: new THREE.Camera(), spare: [], x: 1e9, y: 1e9, side: 0, sign: '', due: 0 };
      const s = this.shade = { target: new THREE.WebGLRenderTarget(1024, 1024, { format: THREE.RGFormat, type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false }), x: 1e9, y: 1e9, side: 0, sun: [0, 0, 0], scene: new THREE.Scene(),
        paint: new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uBox: { value: new THREE.Vector3() }, uSun: { value: new THREE.Vector3() } }, vertexShader: `${HEIGHT} void main() { gl_Position = vec4(position.xy, 0., 1.); }`,
          fragmentShader: `${HEIGHT} uniform vec3 uBox, uSun; void main() { vec2 p = uBox.xy + gl_FragCoord.xy / 1024. * uBox.z, way = normalize(uSun.xz); float fall = uSun.y / length(uSun.xz), top = -1e4;
            for (int i = 0; i < 40; i++) { float t = 6. * pow(1.155, float(i)); top = max(top, hillAt(p + way * t) - t * fall); } gl_FragColor = vec4(top, 0., 0., 1.); }` }) };
      { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), s.paint); m.frustumCulled = false; s.scene.add(m); s.scene.matrixWorldAutoUpdate = false; }
    }
    const eye = new THREE.Camera(), own = this.pad ? [[blank(), this.pad.paint], [new THREE.Points(blank().geometry, this.pad.dots), this.pad.dots], [this.pad.one.children[0], this.pad.wider], [this.shade.scene.children[0], this.shade.paint]] : [], there = aside(r, eye, new THREE.Scene(), own), { ground, scene } = this;
    r.compile({ traverseVisible() {}, traverse(f) { f(ground); } }, eye, scene); const all = [...r.properties.get(ground.material).programs.values()]; this.ordered = () => there() && all.every(p => p.isReady());
  }
  get waits() { return !!this.grids && !this.off && !this.dead && !!this.ordered; }
  /** The ground: a fan of triangles from the foot of the camera to the horizon. */
  net() {
    this.cliffs = new Cliffs(this);     const P = new Float32Array((AROUND + 1) * (OUT + 1) * 3), I = new Uint32Array(AROUND * OUT * 9); let n = 0; for (let j = 0; j <= OUT; j++) for (let i = 0; i <= AROUND; i++) { P[n++] = i / AROUND * 2 - 1; P[n++] = j / OUT; n++; }
    n = 0; for (let j = 0; j < OUT; j++) for (let i = 0; i < AROUND; i++) { const a = j * (AROUND + 1) + i, b = a + AROUND + 1; I.set([a, a + 1, b, a + 1, b + 1, b], n); n += 6; }
    for (let j = 0; j < OUT; j++) for (let i = 0; i < AROUND; i += 2) { const a = j * (AROUND + 1) + i, b = a + AROUND + 1; I.set([a, a + 2, b, a + 2, b + 2, b], n); n += 6; } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(new THREE.BufferAttribute(I, 1));
    const u = this.uniforms = { uFlat: { value: null }, uFan: { value: new THREE.Vector4() }, uFlatLens: { value: new THREE.Matrix4() }, uSunWay: light.uSunWay, uAirSun: light.uAirSun, uAir: light.uAir, uAirFrom: light.uAirFrom, uFilm: light.uFilm, uFrame: light.uFrame, uCloud: light.uCloud, uDeep: light.uDeep, ...this.cliffs.uniforms };
    const own = { side: THREE.DoubleSide, uniforms: u, vertexShader: `${HEIGHT} uniform vec4 uFan; uniform mat4 uFlatLens; varying vec4 vFlat; varying vec3 vAt;
      #ifdef NET
      attribute vec2 square;
      #endif
      void main() {
        #ifdef NET
        vec2 w = square + position.xz * 4.; float h = hillAt(w), low = ${LEVEL.toFixed(2)} * smoothstep(1., 0., h), drop = position.y * 9.;
        #else
        float drop = 0.; float turn = uFan.x + position.x * uFan.y, far = position.y <= 0. ? 0. : uFan.z * exp(position.y * uFan.w); /* the first ring closes at the point below the eye, or a round hole of 3 % of the height showed the sky there from straight above */ vec2 w = hEye.xz + vec2(cos(turn), sin(turn)) * far; float h = hillAt(w), low = ${LEVEL.toFixed(2)} * smoothstep(1., 0., h);
        #endif
        vec3 p = vec3(w.x, low, w.y); vFlat = uFlatLens * vec4(p, 1.); vAt = vec3(w.x, h, w.y); p.y += h - hMore.x - drop; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.);
        vec4 back = projectionMatrix * viewMatrix * vec4(p + (p - hEye.xyz) * min(.5 / max(distance(p, hEye.xyz), 1.) + .004, .2), 1.); gl_Position.z = back.z / back.w * gl_Position.w; }`,   // a little behind, so that what lies on the ground is not cut by it
      fragmentShader: `${HEIGHT} uniform sampler2D uFlat; ${AIR} varying vec4 vFlat; varying vec3 vAt;
      float dice(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
      float lump(vec3 p) { vec3 i = floor(p), f = p - i; f *= f * (3. - 2. * f); vec2 o = vec2(0., 1.); return mix(mix(mix(dice(i), dice(i + o.yxx), f.x), mix(dice(i + o.xyx), dice(i + o.yyx), f.x), f.y), mix(mix(dice(i + o.xxy), dice(i + o.yxy), f.x), mix(dice(i + o.xyy), dice(i + o.yyy), f.x), f.y), f.z); }
      ${STONE}
      void main() {
        #ifndef NET
        ${HOLE}
        #endif
        vec2 q = vFlat.xy / vFlat.w * .5 + .5; vec4 flat_ = texture2D(uFlat, clamp(q, .001, .999)); vec3 c = flat_.rgb; { float open = min(min(c.r, c.b) - c.g, ${this.gl.getContextAttributes()?.alpha ? '1. - flat_.a' : '1.'}); if (open > .5) discard; open = clamp(open, 0., .5); c = (c - open * vec3(1., 0., 1.)) / (1. - open); }   // an open cut, marked by cuts.js in a colour and with no alpha: the ground leaves it out. By the colour alone the purple line of the 7 turned grey
        #ifdef NET
        float s = 3.;
        #else
        float s = 24.;
        #endif
        float clear = exp(-max(distance(vAt, hEye.xyz) - uAirFrom.x, 0.) * uAir.w);   // the haze lies in the picture already, so far off neither grain nor shade may stand out
        vec2 size = 1. / vec2(textureSize(uFlat, 0)); float few = smoothstep(.5, .12, abs(determinant(mat2(dFdx(q) / size, dFdy(q) / size)))) * smoothstep(1., 4., vAt.y);   // where one pixel of the flat picture covers many of the screen, as on a cliff seen from the river, it would be drawn out into streaks
        if (few > 0.) { float px = max(length(dFdx(vAt)), length(dFdy(vAt))), g = 0., all = 0.; for (float w = 14.; w > .6; w *= .47) { float k = clamp(w / px - 1.6, 0., 1.) * (.4 + w / 14.); g += (lump(vAt / w) - .5) * k; all += k; } c = mix(c, textureLod(uFlat, clamp(q, .001, .999), 0.).rgb * (1. + 1.1 * clear * g / max(all, .8)), few); } vec3 n = normalize(vec3(hillAt(vAt.xz - vec2(s, 0.)) - hillAt(vAt.xz + vec2(s, 0.)), 2. * s, hillAt(vAt.xz - vec2(0., s)) - hillAt(vAt.xz + vec2(0., s))));
        float sun = max(uSunWay.y, .15), lit = clamp(dot(n, uSunWay) / sun, .35, 1.5); c *= pow(mix(1., lit, .6 * uAirSun.w * clear), .45) * (1. - shadeAt(vAt));
        #ifdef NET
        c = stone(c, n, max(length(dFdx(vAt)), length(dFdy(vAt))), shadeAt(vAt));
        #endif   // slopes turned to the sun are brighter, and hills throw shadows
        gl_FragColor = vec4(c, 1.); }` }, m = this.ground = new THREE.Mesh(g, new THREE.ShaderMaterial(own)); this.cliffs.dress(new THREE.ShaderMaterial({ ...own, defines: { NET: 1 } })); this.scene.add(this.cliffs.group);
    m.frustumCulled = false; m.renderOrder = -20; m.visible = false; this.scene.add(m);
  }
  /** The picture of levels: seen from straight above, each house of the map around (x, y) painted with the height it stands at, and a little beyond its walls, for what hangs on them.
   *  It is painted anew when the view has moved on, or houses have come or gone. */
  pads(x, y, D, camera) {
    const { city, renderer: r, gl, data } = this; if (!city || !this.pad) return;
    // Only houses whose shapes the graphics card has already (`forced`: a picture that is wanted whole at once, as for tests, has no such list): this picture must not send them all at once, ready.js does that a few at a time (`sent`, from main.js). As more arrive the picture is made again.
    const p = this.pad, side = D < 260 ? 1024 : D < 620 ? 2048 : 4096, groups = [city.near, city.mid, city.icons], now = performance.now();
    let sign = ''; sign = (this.homed || 0) + ' '; for (const g of groups) { let on = 0; for (const m of g.children) if (m.userData.on !== false && (this.forced || !this.sent || this.sent(m.geometry))) on++; sign += g.children.length + '.' + on + ' '; }
    { const e = camera.matrixWorld.elements, l = Math.hypot(e[8], e[10]) || 1, ahead = side * .22 * Math.min(1, l * 3); x -= e[8] / l * ahead; y += e[10] / l * ahead; }   // more of it lies ahead than behind
    const moved = side !== p.side || Math.max(Math.abs(x - p.x), Math.abs(y - p.y)) > side * .2; if (!moved && (sign === p.sign || now < p.due)) return; p.due = now + 400; p.sign = sign; const step = side / 32; p.x = Math.round(x / step) * step; p.y = Math.round(y / step) * step; p.side = side;
    const x0 = p.x - side / 2, z0 = -p.y - side / 2; p.paint.uniforms.uPad.value.set(x0, z0, 1 / side, 1); let n = 0; p.all.children.length = 0;
    for (const g of groups) for (const m of g.children) {
      const b = m.userData.box, a = m.geometry?.attributes; if (m.userData.on === false || !a?.spot || !b || !this.forced && this.sent && !this.sent(m.geometry) || b[0] > p.x + side / 2 || b[2] < p.x - side / 2 || b[1] > p.y + side / 2 || b[3] < p.y - side / 2) continue;
      const c = p.spare[n] ||= Object.assign(new THREE.Mesh(m.geometry, p.paint), { frustumCulled: false, matrixAutoUpdate: false }), d = p.dotted[n] ||= Object.assign(new THREE.Points(m.geometry, p.dots), { frustumCulled: false, matrixAutoUpdate: false }); n++; c.geometry = d.geometry = m.geometry; m.updateWorldMatrix(true, false); c.matrixWorld.copy(m.matrixWorld); c.matrixWorld.elements[5] = 1; d.matrixWorld.copy(c.matrixWorld); p.all.children.push(c); if (g !== city.icons || !this.homed) p.points.children.push(d);
    }
    const target = r.getRenderTarget(), color = r.getClearColor(new THREE.Color()), alpha = r.getClearAlpha(), auto = r.autoClear, shade = r.shadowMap.autoUpdate, fresh = r.shadowMap.needsUpdate; r.shadowMap.autoUpdate = false; r.shadowMap.needsUpdate = false; r.autoClear = true; r.setClearColor(0, 0); this.say(false); this.grids.forEach((g, k) => this.bound(k, () => gl.bindTexture(gl.TEXTURE_2D, g.texture)));
    const info = r.info.autoReset, lx = p.x - SIDE / 2, lz = -p.y - SIDE / 2; r.info.autoReset = false; p.dots.uniforms.uLevel.value.set(lx, lz, 1 / SIDE, 1); data.set([lx, lz, 1 / SIDE, 0], 36); this.say(false);
    r.setRenderTarget(p.levels); r.autoClear = false; gl.colorMask(true, true, true, true); gl.clearBufferfv(gl.COLOR, 0, [1e4, 1e4, 1e4, 0]); r.render(p.points, p.eye); r.autoClear = true; p.points.children.length = 0; this.bound(3, () => gl.bindTexture(gl.TEXTURE_2D, r.properties.get(p.levels.texture).__webglTexture)); data[39] = 1; this.say(false);
    r.setRenderTarget(p.first); r.render(p.all, p.eye); p.wider.uniforms.uFrom.value = p.first.texture; p.wider.uniforms.uReach.value = Math.max(2, Math.round(1.3 * SIDE / side)); r.setRenderTarget(p.last); r.render(p.one, p.eye);
    r.setRenderTarget(target); r.setClearColor(color, alpha); r.autoClear = auto; r.shadowMap.autoUpdate = shade; r.shadowMap.needsUpdate = fresh; r.info.autoReset = info; p.all.children.length = 0; for (let i = n; i < p.spare.length; i++) p.spare[i].geometry = p.dotted[i].geometry = null;
    p.texture = r.properties.get(p.last.texture).__webglTexture; data.set([x0, z0, 1 / side, 1], 32);
  }
  /** The levels of drawn buildings (icons.json): each stands as a whole on the ground before it, on the street where its ground is highest. For that every wall that meets the ground is taken in pieces of 12 m, those with a street 12 m in front of them count, or 25 m if none has,
   *  and of the walls that face the same way the mean ground. Without a street: halfway between its lowest and highest corner, but on a gentle slope the highest no more than 1.5 m in the ground. Kept in a small picture, by the building's number: `home` in city-worker.js. */
  async homes() {
    const { city, gl } = this, lists = city?.feet; if (!lists || !this.grids || this.homing || (this.footed || 0) >= lists.length) return; this.homing = true;
    try {
      const all = this.houses ||= new Map(), roads = await Promise.resolve(city.roads).catch(() => null) || {}, KEY = (x, y) => Math.round(x / 14) * 1e4 + Math.round(y / 14); let busy = performance.now(); const breath = async () => { if (performance.now() - busy > 8) { await new Promise(r => setTimeout(r)); busy = performance.now(); } };
      const pieces = []; for (this.footed ||= 0; this.footed < lists.length; this.footed++) { const f = lists[this.footed]; for (let i = 0; i < f.length; i += 7) { const [n, a, b, c, d, u, v] = f.subarray(i, i + 7), l = Math.hypot(c - a, d - b), k = Math.max(1, Math.ceil(l / 12)); for (let q = 0; q < k; q++) { const t = (q + .5) / k, x = a + (c - a) * t, y = b + (d - b) * t; pieces.push([n, x, y, l / k, x + u * 12, y + v * 12, u, v, a, b, c, d]); } if (i % 700 === 0) await breath(); } }
      const near = new Map(), FAR = (x, y) => Math.floor(x / 200) * 1e4 + Math.floor(y / 200), here = new Set(); let q = 0; for (const p of pieces) { if (++q % 1000 === 0) await breath(); for (let i = -1; i < 2; i += 2) for (let j = -1; j < 2; j += 2) here.add(FAR(p[4] + i * 27, p[5] + j * 27)); }
      for (const cell in roads) { for (const r of roads[cell]) { if (!r[0]) continue; let x = r[2] / 10, y = r[3] / 10; for (let i = 4; i < r.length; i += 2) { const dx = r[i] / 10, dy = r[i + 1] / 10, k = Math.max(1, Math.ceil(Math.hypot(dx, dy) / 10)); for (let q = 1; q <= k; q++) { const X = x + dx * q / k, Y = y + dy * q / k; if (!here.has(FAR(X, Y))) continue; const c = KEY(X, Y); let l = near.get(c); if (!l) near.set(c, l = []); l.push(X, Y); } x += dx; y += dy; } } await breath(); }
      const street = (x, y) => { for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) { const l = near.get(KEY(x + i * 14, y + j * 14)); if (l) for (let q = 0; q < l.length; q += 2) if (Math.hypot(l[q] - x, l[q + 1] - y) < 13) return true; } return false; };
      let turn = 0; for (const [n, x, y, l, X, Y, u, v, a, b, c, d] of pieces) {
        if (++turn % 200 === 0) await breath();
        let h = all.get(n); if (!h) all.set(n, h = { lo: 1e9, hi: -1e9, ways: [] }); for (const z of [this.at(a, b), this.at(c, d)]) { h.lo = Math.min(h.lo, z); h.hi = Math.max(h.hi, z); }
        const wide = !street(X, Y); if (wide && !street(X + u * 13, Y + v * 13)) continue; let w = h.ways.find(w => w.wide === wide && w.u * u + w.v * v > .8); if (!w) h.ways.push(w = { u, v, l: 0, z: 0, wide }); w.l += l; w.z += this.at(x, y) * l;
      }
      await breath(); let most = 0; for (const n of all.keys()) most = Math.max(most, n); const high = Math.ceil((most + 2) / 256), data = new Float32Array(256 * high);
      for (const [n, h] of all) { if (n % 500 === 0) await breath(); if (h.ways.some(w => !w.wide && w.l > 4)) h.ways = h.ways.filter(w => !w.wide); const long = Math.max(0, ...h.ways.map(w => w.l)), ways = h.ways.filter(w => w.l >= .3 * long); data[n + 1] = 1 + (ways.length ? Math.max(...ways.map(w => w.z / w.l)) : h.hi - Math.min(.5 * (h.hi - h.lo), 1.5 + .25 * Math.max(0, h.hi - h.lo - 3))); }
      this.home = this.numbers(data, 256, high, this.home); this.homed = (this.homed || 0) + 1; city.changed = true;
    } catch (e) { console.warn('Drawn buildings stand unevenly', e); this.footed = 1e9; } this.homing = false;
  }
  /** A picture of plain numbers, for texelFetch(). */
  numbers(data, w, h, t = this.gl.createTexture()) {
    const { gl } = this; this.bound(5, () => { gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
        const kept = [gl.UNPACK_FLIP_Y_WEBGL, gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, gl.UNPACK_ALIGNMENT].map(k => [k, gl.getParameter(k)]); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, w, h, 0, gl.RED, gl.FLOAT, data); for (const [k, v] of kept) gl.pixelStorei(k, v); }); return t;
  }
  /** The shadows of the hills: a picture from above that says for each place below which height the sun does not reach it, because higher ground lies on the way to the sun. Made anew when the view or the sun has moved on. */
  shades(x, y, D, camera) {
    const { renderer: r, gl, data } = this, sun = light.uSunWay.value, strong = sun[1] > .02 ? .42 * light.uAirSun.value[3] * Math.min(1, sun[1] * 12) : 0; if (!(strong > 0) || !this.pad) { data[43] = 0; return; }
    const s = this.shade;
    const side = D < 700 ? 4096 : 16384, e = camera.matrixWorld.elements, l = Math.hypot(e[8], e[10]) || 1, ahead = side * .22 * Math.min(1, l * 3); x -= e[8] / l * ahead; y += e[10] / l * ahead; data[43] = strong;
    if (side === s.side && Math.max(Math.abs(x - s.x), Math.abs(y - s.y)) < side * .2 && Math.abs(sun[0] - s.sun[0]) + Math.abs(sun[1] - s.sun[1]) + Math.abs(sun[2] - s.sun[2]) < .01) return;
    s.side = side; s.x = x; s.y = y; s.sun = [...sun]; const x0 = x - side / 2, z0 = -y - side / 2; s.paint.uniforms.uBox.value.set(x0, z0, side); s.paint.uniforms.uSun.value.set(sun[0], Math.max(sun[1], .02), sun[2]);
    const target = r.getRenderTarget(), shade = r.shadowMap.autoUpdate, fresh = r.shadowMap.needsUpdate, info = r.info.autoReset; r.shadowMap.autoUpdate = false; r.shadowMap.needsUpdate = false; r.info.autoReset = false; this.bind(); this.say(false);
    r.setRenderTarget(s.target); r.render(s.scene, this.pad.eye); r.setRenderTarget(target); r.shadowMap.autoUpdate = shade; r.shadowMap.needsUpdate = fresh; r.info.autoReset = info; s.texture = r.properties.get(s.target.texture).__webglTexture; data.set([x0, z0, 1 / side], 40);
  }
  /** Says of everything that belongs to a house that it does. */
  mark() {
    const { city } = this, known = this.marked ||= new WeakSet(); if (!city) return;
    for (const part of [city.roofs, city.roofLife, city.shops, city.signs, city.fronts, city.famous]) part?.object?.traverse(o => { if (!o.material) return; for (const m of Array.isArray(o.material) ? o.material : [o.material]) if (m && !known.has(m) && !m.grounded) { known.add(m); m.defines = { ...m.defines, ON_HOUSE: 1 }; m.needsUpdate = true; } });
  }
  /** Before anything is chosen for the picture. (x, y): the place looked at, D metres away. `aloft`, 0 to 1: how far the visitor is on the way to the deck of a great bridge, which stands as high above the sea as it is, whatever the ground below; there the sea is what counts as nothing. Gives a camera that sees a little more, for choosing: hills may bring things into view that would be just outside. */
  look(camera, x, y, D, aloft = 0) {
    this.mark(); this.homes(); if (this.ordered && (this.forced || this.ordered())) this.ordered = null; this.idle = this.off || this.dead || !this.grids || !!this.ordered; if (this.city) this.city.cover.ground = this.idle ? null : this.rise; if (this.idle) { this.flat = true; return camera; } this.pads(x, y, D, camera); this.shades(x, y, D, camera);
    const e = camera.position, r = Math.min(400, D * .06); let z = 0; for (const [i, j] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) z += this.at(x + i * r, y + j * r) / 5; const own = this.at(e.x, -e.z), up = Math.max(z, own - Math.max(e.y - Math.min(e.y, 1.6 + D * .05), 0)) * (1 - aloft); this.zero = up;
    // Whether anything moves on the screen at all: where all in sight is as flat as before, the map is drawn as before. And what a hill brings into the picture from below its lower edge, or a valley from above its upper one.
    camera.updateMatrixWorld(); const d = camera.getWorldDirection(this.way ||= new THREE.Vector3()), mid = Math.atan2(d.z, d.x), P = camera.projectionMatrix.elements, half = d.y < -.8 ? Math.PI : Math.atan(1 / P[0]) * 1.4, M = camera.matrixWorldInverse.elements; let below = 0, above = 0, aside = 0, moved = 0, low = up;
    for (let i = -7; i <= 7; i++) for (let k = 0; k < 26; k++) {
      const l = Math.max(8, e.y * .1) * 1.32 ** k, x = Math.cos(mid + i / 7 * half) * l, z = Math.sin(mid + i / 7 * half) * l, up = this.lift(e.x + x, -e.z - z), on = y => { const w = -(M[2] * x + M[6] * y + M[10] * z); return w > 0 ? [(P[0] * (M[0] * x + M[4] * y + M[8] * z)) / w - P[8], (P[5] * (M[1] * x + M[5] * y + M[9] * z)) / w - P[9]] : null; }, was = on(-e.y), is = on(up - e.y);
      if (!is || Math.abs(is[0]) > 1 || Math.abs(is[1]) > 1) continue; if (up + this.zero < low) low = up + this.zero; if (!was) { below = 1; moved = 1; continue; } moved = Math.max(moved, Math.abs(is[1] - was[1])); below = Math.max(below, -1 - was[1]); above = Math.max(above, was[1] - 1); aside = Math.max(aside, Math.abs(was[0]) - 1);
    }
    this.low = low; this.flat = moved < .003; if (this.flat) return camera; const more = v => v > 0 ? Math.min(1, v + .05) : .02, down = more(below), top = more(above); this.crop = [1 + more(aside), 1 + (down + top) / 2, (top - down) / 2]; return this.widen(this.wide ||= camera.clone(), camera);
  }
  widen(c, camera) { c.copy(camera); const [x, y, by] = this.crop, L = c.projectionMatrix.copy(camera.projectionMatrix).elements; L[0] /= x; L[8] /= x; L[5] /= y; L[9] = (L[9] + by) / y; c.projectionMatrixInverse.copy(c.projectionMatrix).invert(); c.updateMatrixWorld(); return c; }
  /** For the mirror of the water (water.js): from here on things are lifted as `camera` sees them, with the lowest ground in view, which is the water's, staying where it is; until done(). */
  aim(camera) {
    if (this.idle || this.flat || !this.grids) return false; const { data, gl } = this, E = camera.matrixWorld.elements, L = camera.projectionMatrix.elements; this.kept = data.slice();
    data.set([E[12], E[13], E[14], 0, E[0], E[1], E[2], 0, E[4], E[5], E[6], 0, E[8], E[9], E[10], 0, L[0], L[5], -L[8], -L[9]]); data[24] = this.low; data[26] = L[10]; gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, this.block); this.bind(); this.say(true); return true;
  }
  done() { this.data.set(this.kept); this.say(false); }
  bind() { const { gl } = this; this.grids.forEach((g, k) => this.bound(k, () => gl.bindTexture(gl.TEXTURE_2D, g.texture))); if (this.pad?.texture) { this.bound(2, () => gl.bindTexture(gl.TEXTURE_2D, this.pad.texture)); this.bound(3, () => gl.bindTexture(gl.TEXTURE_2D, this.renderer.properties.get(this.pad.levels.texture).__webglTexture)); } this.bound(5, () => gl.bindTexture(gl.TEXTURE_2D, this.home ||= this.numbers(new Float32Array(1), 1, 1))); if (this.cliffs.texture) this.bound(6, () => gl.bindTexture(gl.TEXTURE_2D, this.cliffs.texture)); if (this.shade?.texture) this.bound(4, () => gl.bindTexture(gl.TEXTURE_2D, this.shade.texture)); }
  /** The picture: first what lies flat, then all else with the ground. */
  draw(camera) {
    const { renderer: r, scene, gl, data, uniforms: u, ground } = this; if (this.flat) return r.render(scene, camera);
    const E = camera.matrixWorld.elements, L = camera.projectionMatrix.elements, e = camera.position; data.set([E[12], E[13], E[14], 0, E[0], E[1], E[2], 0, E[4], E[5], E[6], 0, E[8], E[9], E[10], 0, L[0], L[5], -L[8], -L[9]]); data[24] = this.zero; data[26] = L[10]; gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, this.block); this.bind(); const check = this.checks < 4 && ++this.checks; if (check) while (gl.getError() !== gl.NO_ERROR);   // the first pictures are checked: a graphics card that objects gets the flat map
    const tiles = scene.matrixWorldAutoUpdate; scene.updateMatrixWorld(); scene.matrixWorldAutoUpdate = false;   // now, not while drawing: lamps, bikes and the like choose in there what is in sight, and that must be done before it is written down below
    const flat = [], chosen = []; const sort = o => { chosen.push(o, o.visible, o.geometry?.groups); if (!o.visible) return; if (o.isLight) o.layers.mask |= 2; else if (o.material && o.layers.mask) { const m = Array.isArray(o.material) ? o.material.find(v => v) : o.material; if (m && (m.flat || m.depthTest === false && o.renderOrder < 0 && o.renderOrder > -39)) flat.push(o, o.layers.mask); } for (const c of o.children) sort(c); }; for (const c of scene.children) sort(c);
    const lens = this.widen(this.lens ||= camera.clone(), camera); lens.layers.mask = 2; /* at rest this one is shifted too, see finer.js: a part of a pixel, whatever the size */ if (this.finer?.on) for (const k of [0, 1]) lens.projectionMatrix.elements[8 + k] += this.finer.flat[k]; u.uFlatLens.value.multiplyMatrices(lens.projectionMatrix, camera.matrixWorldInverse);
    const size = r.getDrawingBufferSize(new THREE.Vector2()); if (!u.uFlat.value || u.uFlat.value.image.width !== size.x || u.uFlat.value.image.height !== size.y) { u.uFlat.value?.dispose(); const t = u.uFlat.value = new THREE.FramebufferTexture(size.x, size.y); t.minFilter = t.magFilter = THREE.LinearFilter; }
    for (let i = 0; i < flat.length; i += 2) flat[i].layers.mask = 2;
    this.say(false); r.render(scene, lens); this.triangles = r.info.render.triangles; this.calls = r.info.render.calls; r.copyFramebufferToTexture(u.uFlat.value);
    for (let i = 0; i < chosen.length; i += 3) { chosen[i].visible = chosen[i + 1]; if (chosen[i + 2]) chosen[i].geometry.groups = chosen[i + 2]; }   // the shadow map, drawn on the way, chooses other houses than the view
    this.fan(camera, e); this.cliffs.choose(camera); ground.visible = true; ground.updateMatrixWorld(); this.say(true); this.finer?.mark(true); try { r.render(scene, camera); } finally { this.say(false); ground.visible = this.cliffs.group.visible = false; scene.matrixWorldAutoUpdate = tiles; for (let i = 0; i < flat.length; i += 2) flat[i].layers.mask = flat[i + 1]; }
    r.info.render.triangles += this.triangles; r.info.render.calls += this.calls; if (check) { const e = gl.getError(); if (e !== gl.NO_ERROR) { this.dead = true; console.warn('Hills switched off, the graphics card said', e); } }
  }
  /** Which part of the ground the net has to cover. */
  fan(camera, e) {
    const v = new THREE.Vector3(), d = camera.getWorldDirection(v).clone(), mid = Math.atan2(d.z, d.x); let half = 0, steep = 0; for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1], [0, -1], [0, 1]]) { v.set(x, y, .5).unproject(camera).sub(e).normalize(); steep = Math.max(steep, -Math.asin(v.y)); half = Math.max(half, Math.abs(Math.atan2(Math.sin(Math.atan2(v.z, v.x) - mid), Math.cos(Math.atan2(v.z, v.x) - mid)))); }
    const over = steep > 1.25 || -d.y > .97, near = over ? e.y * .03 : Math.max(e.y * .03, e.y / Math.tan(Math.min(steep + .12, 1.5)) * .35), far = camera.far * 2; const wide = over ? Math.PI : Math.min(Math.PI, half + .15), few = e.y > 60 && wide < 1.3; this.ground.geometry.setDrawRange(few ? AROUND * OUT * 6 : 0, AROUND * OUT * (few ? 3 : 6));   // from the air every second spoke will do: the rings lie further apart than those
    this.uniforms.uFan.value.set(mid, wide, near, Math.log(far / near));
  }
}
