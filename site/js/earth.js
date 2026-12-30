// The realistic look: aerial photos on the ground and roofs, real wall colours, sky and water.
//
// The photos come in levels, from 12 centimetres (on computers; 24 on phones) to 78 metres to a pixel. Each but the last
// is one texture that wraps around: a piece of the city always lands in the same slot, so moving only replaces what has gone out of sight,
// and memory never grows. A small table says which piece is in each slot, and how far it has faded in.
import * as THREE from 'three';
import { sky } from './sky.js';
import { Helper } from './helper.js';
import { ABOVE } from './above.js';
import { small as SMALL } from './small.js';
import { free } from './bytes.js';

const PIECE = 512, COPIES = 8, WHOLE = { x: -125000, z: -162000, size: 320000 };
const CT = [[24752, 28317], [18779, 41143], [39484, 53614], [33748, 62798], [39112, 146553]];   // its border with New York, from the Sound to the north, in metres of the map
/** size: metres to a piece. n: the texture holds n x n pieces. below: loaded when the camera is nearer than this. skip: not drawn where a pixel of the screen covers more metres. to: how far the square of pieces is moved from the place looked at towards the camera, as roofs near it need the sharpest photo. from: which of our own sheets, 2 to 32 km wide, has the place.
 *  live: the city's own photo at this zoom of the web map, and those of the states of New Jersey and (on computers) New York; zoom: the federal photo outside the city. Phones get the same photos as computers, but fewer pieces: packed, their levels take 30 MB on the graphics chip. */
const LEVELS = SMALL
  ? [{ size: 125, n: 6, below: 800, skip: .85, from: 0, live: 19, to: .3 }, { size: 250, n: 5, below: 1500, skip: 2.5, from: 0, live: 18 }, { size: 500, n: 7, below: 5600, skip: 26, from: 0, zoom: 16, to: .15 }, { size: 2000, n: 5, below: 26000, skip: 100, from: 1, zoom: 14 }, { size: 8000, n: 6, below: 150000, skip: 400, from: 2 }]
  : [{ size: 62.5, n: 8, below: 480, skip: .42, from: 0, live: 20, to: .45 }, { size: 125, n: 12, below: 1300, skip: .85, from: 0, live: 19 }, { size: 250, n: 12, below: 2800, skip: 2.5, from: 0, live: 18 }, { size: 500, n: 8, below: 5600, skip: 60, from: 0, live: 17, zoom: 16 }, { size: 2000, n: 11, below: 26000, skip: 420, from: 1, zoom: 14 }, { size: 8000, n: 7, below: 150000, skip: 1800, from: 2 }];   // towards the horizon a pixel covers a long strip of ground: it is the strip's length that `skip` looks at, while the graphics card reads several places along it
const ROWS = LEVELS.map((l, i) => LEVELS.slice(0, i).reduce((t, v) => t + v.n, 0)), LAST = LEVELS.length, float = v => Number.isInteger(v) ? v + '.' : String(v);

/** Shader code: photo(place, dx, dy) is the colour of the ground there, for a place in the scene's x and z. photoOfRoof() is the same for a roof, without the green that our own coarse sheets smear over it, nor the purple beside that green: in these sheets a grey roof has 9 % more green than the mean of its red and blue. */
export const PHOTO = `
  uniform sampler2D ${LEVELS.map((l, i) => 'uP' + i).join(', ')}, uP${LAST}; uniform highp sampler2D uSlots; uniform float uReal, uMute, uDay;
  ${ABOVE}
  float finely = 0.;   // how much of it came from New Jersey's photo of 2025, which shows roofs and yards so well that little is drawn over them
  float roughly = 0.;   // how much of it came from our own sheets, which are there first: in them the green of the yards lies on the roofs beside them
  void level(inout vec3 c, inout float left, sampler2D tiles, int row, float n, float size, float skip, vec2 w, vec2 dx, vec2 dy, float px) {
    if (px > skip || left < .004) return; vec2 q = floor(w / size); vec4 e = texelFetch(uSlots, ivec2(mod(q, n)) + ivec2(0, row), 0); if (e.z <= 0. || e.x != q.x || e.y != q.y) return;
    float k = 1. / (size * n), part = left * e.z * (1. - smoothstep(skip * .6, skip, px)); c += part * textureGrad(tiles, w * k, dx * k, dy * k).rgb; left -= part; finely += part * max(e.w, 0.); roughly += part * max(-e.w, 0.);
  }
  float crisply = 0.;   // how much of the last colour came from photos finer than half a metre to a pixel
  vec3 photo(vec2 w, vec2 dx, vec2 dy) {   // the sharpest first; what lies under a level that covers all is not read. Our own photos are a little brighter than the live ones
    float px = max(length(dx), length(dy)), k = 1. / ${WHOLE.size}., crisp = 1. - .35 * above(), left = 1.; finely = roughly = 0.; dx *= crisp; dy *= crisp; vec3 c = vec3(0.);
    ${LEVELS.map((l, i) => `${l.live || !LEVELS[i - 1]?.live ? '' : 'left *= .95; '}level(c, left, uP${i}, ${ROWS[i]}, ${float(l.n)}, ${float(l.size)}, ${float(l.skip)}, w, dx, dy, px);${l.live === 19 ? ' crisply = 1. - left;' : ''}${!l.from && LEVELS[i + 1]?.from ? ' roughly += left;' : ''}`).join('\n    ')}
    if (left >= .004) c += left * textureGrad(uP${LAST}, (w - vec2(${WHOLE.x}., ${WHOLE.z}.)) * k, dx * k, dy * k).rgb;
    c = pow(c, vec3(2.2)); return mix(c, vec3(dot(c, vec3(.3, .59, .11))) * mix(.55, .42, uDay) + mix(.10, .30, uDay), uMute);
  }
  vec3 photoOfRoof(vec2 w, vec2 dx, vec2 dy) { vec3 c = photo(w, dx, dy); c.g = mix(c.g, clamp(c.g, min(c.r, c.b) * 1.07, (c.r + c.b) * .55), roughly); return c; }`;

const SEEN = new THREE.Frustum(), VIEW = new THREE.Matrix4(), HOUSES = new THREE.Box3();

export class Earth {
  constructor(base, small, renderer, wind) {
    this.base = base; this.small = small; this.renderer = renderer; this.gl = renderer.getContext(); this.jobs = new Map(); this.next = 0; this.done = []; this.on = false; this.dull = 0; this.amount = 0; this.was = [0, 0, 0, 0, 0]; this.moved = 0;
    this.tops = new Map(); this.sites = Object.fromEntries(['city', 'nj', 'ny', 'ct', 'usgs'].map(k => [k, { lost: 0, pause: 0 }]));
    const wide = Math.max(...LEVELS.map(l => l.n)), rows = LEVELS.reduce((t, l) => t + l.n, 0); this.table = new THREE.DataTexture(new Float32Array(wide * rows * 4), wide, rows, THREE.RGBAFormat, THREE.FloatType); this.table.needsUpdate = true;
    this.uniforms = { uReal: { value: 0 }, uMute: { value: 0 }, uSlots: { value: this.table } };
    this.levels = LEVELS.map((l, i) => { const v = { ...l, i, row: ROWS[i], texture: new THREE.ExternalTexture(), held: new Map(), sheets: new Set() }; this.uniforms['uP' + i] = { value: v.texture }; return v; });
    this.whole = new THREE.ExternalTexture(); this.uniforms['uP' + LAST] = { value: this.whole };
    this.object = new THREE.Group(); this.object.add(this.sky = sky(wind));
  }
  /** May this other site be asked now? */
  open(site) { return performance.now() > this.sites[site].pause; }
  get waiting() { return this.jobs.size + this.done.length; }

  /** Load the coarse picture of everything; the rest follows as you move. `listed`: pieces can be asked for, on computers while the coarse picture is still being unpacked; `ready`: it is there. */
  async start() {
    if (this.started) return this.started;
    this.workers = Array.from({ length: this.small ? 1 : 2 }, () => new Helper(new URL('./earth-worker.js', import.meta.url), this.small ? 4000 : 0, ({ data }) => {
      const j = this.jobs.get(data.id); this.jobs.delete(data.id); const site = this.sites[data.site]; if (site) { if (!data.error) site.lost = 0; else if (this.open(data.site) && ++site.lost > 3) site.pause = performance.now() + Math.min(16, 2 ** (site.lost - 4)) * 6e4; }   // where other sites are out of reach or refuse, our own files do; asked again after one minute, then two, four ...
      if (data.error) j?.no(new Error(data.error)); else j ? j.ok(data.piece) : data.piece.close?.();
    }));
    return this.started = (async () => {
      const list = await fetch(this.base + 'p/index.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); for (const l of this.levels) l.sheets = new Set(list[l.from] || []); this.city = new Set(list[0] || []); this.wooded = new Set(list[3] || []); this.light = list[4]; this.sharp = SMALL ? null : new Map((list[5] || []).map(([i, ...v]) => [i, v]));
      const etc = this.small && this.gl.getExtension('WEBGL_compressed_texture_etc'), bc = !this.small && this.gl.getExtension('WEBGL_compressed_texture_s3tc'); this.pack = etc ? 'etc' : bc ? 'bc1' : null; this.inside = etc ? etc.COMPRESSED_RGB8_ETC2 : bc ? bc.COMPRESSED_RGB_S3TC_DXT1_EXT : this.gl.RGB565; if (!this.small) this.heights(); this.listed = !this.small; const im = await this.ask({ url: `${this.base}p/3${this.small ? 's' : ''}.webp` }); this.store(this.whole, im.width, im); im.close?.(); this.ready = this.listed = true;
    })().catch(e => { this.started = null; throw e; });
  }
  /** How high the roofs are, for top(). Phones ask when the camera first comes down. */
  heights() { this.high ||= fetch(this.base + 'p/tall.json').then(r => r.json()).then(v => { this.tall = v; this.tops.clear(); }, () => {}); }
  /** Each state was photographed in another light; this evens it out. */
  gain(x, z) { return this.light.gain[this.state(x, z)]; }
  /** Which state's photo shows a place outside the city, see earth-worker.js; null where there is none. New York lies east of the Hudson and north of a line from there to the north-west; its photo of 2021 is the softest of Westchester and Rockland, that of 2023 of Long Island. Connecticut has one of 2023. */
  abroad(x, y) {
    let west = 24752; for (let i = 0; y > CT[i][1] && i < CT.length - 1; i++) { const [a, b] = CT[i], [c, d] = CT[i + 1]; west = a + (c - a) * (y - b) / (d - b); }   // Connecticut begins east of this
    if (!SMALL && x > west && y > 27000 + (x - 24752) * .2 && y < 145000 && this.state(x, -y) < 2) return 'ct23';
    const s = this.state(x, -y), line = y > 29980 ? 4220 - (y - 29980) * 1.694 : y > 13500 ? (y - 13500) * .256 : 8000; if (s && s !== 5) return null;
    return x > line ? SMALL ? null : y < 15500 + (x - 13000) * .35 ? 'ny23' : 'ny21' : s || x < -5000 ? 'nj20' : null;
  }
  /** The squares of New Jersey's photo of 2025 (tools/photo/jersey25.py, 125 m wide, 15 cm to a pixel) that make up a piece, each with where it goes in the piece; undefined if one is missing. Only near the city, and only on computers. */
  finest(size, i, j) {
    if (!this.sharp?.size || size > 250 || performance.now() < this.dull) return; const n = Math.max(1, size / 125), k = size / 125, w = PIECE / k, a = Math.floor(i * k), b = Math.floor(j * k), out = [];
    for (let x = a; x < a + n; x++) for (let y = b; y < b + n; y++) { const v = this.sharp.get(x); let has = false; for (let q = 0; v && q < v.length; q += 2) has ||= y >= v[q] && y < v[q] + v[q + 1]; if (!has) return; out.push([`${this.base}p/n/${x}_${y}.avif`, (x - i * k) * w, (y - j * k) * w, w, w]); }
    return out;
  }
  /** 5 is New Jersey, 1 to 4 are other states, 0 is New York and wherever two meet (tools/photo/index.py). */
  state(x, z) { const t = this.light; return +(t.rows[Math.floor(z / 8000) - t.z]?.[Math.floor(x / 8000) - t.x] || 0); }
  ask(what) { return new Promise((ok, no) => { const id = this.next++; this.jobs.set(id, { ok, no }); this.workers[(what.live ? Math.floor(what.live[0] / 500) + Math.floor(what.live[1] / 500) & 1 : id) % this.workers.length].send({ id, tight: this.pack, ...what }); }); }

  /** Make the empty texture of a level, when its first piece is there: that keeps the graphics chip busy for a while. A pixel takes half a byte instead of four, see etc.js for phones and bc1.js for computers, or where that is not possible two. */
  room(l) { this.store(l.texture, l.n * PIECE, null); }
  store(t, side, image) {
    const { gl, inside } = this; if (t.sourceTexture) gl.deleteTexture(t.sourceTexture);
    t.sourceTexture = gl.createTexture(); this.renderer.state.bindTexture(gl.TEXTURE_2D, t.sourceTexture); this.plain();
    gl.texStorage2D(gl.TEXTURE_2D, this.pack ? COPIES : Math.floor(Math.log2(side)) + 1, inside, side, side); const wrap = image ? gl.CLAMP_TO_EDGE : gl.REPEAT;
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, wrap]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    const more = gl.getExtension('EXT_texture_filter_anisotropic'); if (more) gl.texParameterf(gl.TEXTURE_2D, more.TEXTURE_MAX_ANISOTROPY_EXT, this.small ? 4 : 8);
    if (image?.parts) image.parts.forEach((v, k) => this.put(k % (side / PIECE) * PIECE, Math.floor(k * PIECE / side) * PIECE, v)); else if (image) { this.put(0, 0, image); gl.generateMipmap(gl.TEXTURE_2D); } this.renderer.state.unbindTexture();
  }
  plain() { const gl = this.gl; gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); }
  put(x, y, image) {
    const { gl } = this; if (!(image instanceof Uint8Array)) return gl.texSubImage2D(gl.TEXTURE_2D, 0, x, y, gl.RGB, gl.UNSIGNED_BYTE, image);
    for (let l = 0, o = 0, s = PIECE; l < COPIES; l++, s >>= 1) { const n = s * s / 2; gl.compressedTexSubImage2D(gl.TEXTURE_2D, l, x >> l, y >> l, s, s, this.inside, image.subarray(o, o + n)); o += n; } free(image);   // with its smaller copies
  }

  /** How high the houses of a piece are at most: in metres, from p/tall.json. */
  top(size, i, j) {
    const key = size + '_' + i + '_' + j; let h = this.tops.get(key); if (h !== undefined || !this.tall) return h ?? 20; h = 20; const n = size / 62.5;
    for (let a = i * n; a < (i + 1) * n; a++) for (let b = j * n; b < (j + 1) * n; b++) { const row = this.tall[(a >> 3) + '_' + (b >> 3)]; if (row) h = Math.max(h, (row.charCodeAt((b & 7) * 8 + (a & 7)) - 40) * 5); } this.tops.set(key, h); return h;
  }
  /** Ask for the pieces around (x, y), nearest first. `D` is how far away the camera is. */
  want(x, y, D, camera) {
    const most = this.small ? 12 : 28; if (!this.listed || !this.on || this.hold?.() || this.jobs.size > most - 2) return; const z = -y, now = performance.now(), list = [], e = camera.position, last = this.levels.length - 1;
    const per = 2 * Math.tan(camera.fov * Math.PI / 360) / this.gl.drawingBufferHeight; SEEN.setFromProjectionMatrix(VIEW.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const g = camera.matrixWorld.elements, at = [e.x, e.y, e.z, g[8], g[9]]; if (at.some((v, i) => Math.abs(v - this.was[i]) > (i < 3 ? .02 * D : .02))) { this.was = at; this.moved = now; } const calm = now - this.moved > 1500;   // while the view moves, what is out of sight waits: on a slow line it would hold up what is in sight
    for (const l of this.levels) {
      const near = l.live > 17; if (D > l.below || l.live > 18 && e.y < 45) continue; if (near) this.heights();   // near the street, streets.js and roof.js draw what no photo shows
      const h = (l.n - 1) / 2, to = l.to || 0, mx = x + (e.x - x) * to, mz = z + (e.z - z) * to, cx = Math.round(mx / l.size - .5), cz = Math.round(mz / l.size - .5), far = Math.max(D * 1.5, l.size);
      for (let i = Math.ceil(cx - h); i <= cx + h; i++) for (let j = Math.ceil(cz - h); j <= cz + h; j++) {
        const slot = ((i % l.n) + l.n) % l.n + (((j % l.n) + l.n) % l.n) * l.n, at = l.held.get(slot); if (at && at.i === i && at.j === j) { at.used = now; continue; }
        const X = (i + .5) * l.size, Z = (j + .5) * l.size, d = Math.hypot(X - mx, Z - mz); if (d >= far + l.size) continue;
        if (near) { const high = this.top(l.size, i, j); HOUSES.min.set(i * l.size, 0, j * l.size); HOUSES.max.set((i + 1) * l.size, high, (j + 1) * l.size); if (!SEEN.intersectsBox(HOUSES) || HOUSES.distanceToPoint(e) * per > l.skip * .9) continue; }   // only what is in sight, and near enough to be seen: a high roof near the camera is, even where the ground below it isn't
        let aside = 0; if (!near && !this.small) { HOUSES.min.set(i * l.size, -100, j * l.size); HOUSES.max.set((i + 1) * l.size, 500, (j + 1) * l.size); if (!SEEN.intersectsBox(HOUSES)) { if (l.live && !calm || l.n > 8 && d > 7000) continue; aside = 20; } }   // far off only what is in sight
        list.push([aside + d / l.size + (last - l.i) * (last > 3 ? 1.3 : 2), l, i, j, slot]);
      }
    }
    list.sort((a, b) => a[0] - b[0]); for (const [, l, i, j, slot] of list.slice(0, most - this.jobs.size)) this.load(l, i, j, slot);
  }
  /** Where in our own coarser photos a piece lies that a state's photo shows: { url, sx, sy, side }, or undefined. Not on phones, which would have to open a large sheet for it. */
  near(west, north, size) {
    if (!SMALL) for (const { from, sheets } of this.levels) if (from) { const wide = 2000 * 4 ** from, I = Math.floor(west / wide), J = Math.ceil(north / wide) - 1, k = I + '_' + J; if (sheets.has(k)) return { url: `${this.base}p/${from}/${k}.webp`, sx: (west - I * wide) / wide * 2048, sy: ((J + 1) * wide - north) / wide * 2048, side: size / wide * 2048, wait: from > 1 ? 6000 : 1500 }; }
  }
  load(l, i, j, slot, alone) {
    const mine = { i, j, used: performance.now(), fade: 0 }, west = i * l.size, north = -j * l.size, wide = 2000 * 4 ** l.from, side = l.size / wide * 2048, I = Math.floor(west / wide), J = Math.ceil(north / wide) - 1, k = I + '_' + J; let what = null, photo, near;
    const own = l.sheets.has(k) && { url: `${this.base}p/${l.from}/${k}.webp`, sx: Math.round((west - I * wide) / wide * 2048), sy: Math.round(((J + 1) * wide - north) / wide * 2048), side };
    const finest = l.live > 17 && !alone && ((near = this.near(west, north, l.size)) || this.open('usgs')) && this.finest(l.size, i, j);
    if (finest) mine.fine = 1;
    if (finest) what = { photo: 'nj25', finest, live: [west, north, l.size, l.live], under: 16, near, gain: this.gain(west, -north) };
    else if (l.live && own && this.open('city') && !alone) what = { ...own, site: 'city', live: [west, north, l.size, l.live], ...!SMALL && (photo = this.abroad(west + l.size / 2, north - l.size / 2)) ? { photo, under: l.live < 20 && 16, near: this.near(west, north, l.size), gain: this.gain(west, -north) } : {} };
    else if (side === PIECE && own) { what = own; mine.fine = -1; }
    else if (l.live && !alone && (photo = this.abroad(west + l.size / 2, north - l.size / 2)) && ((near = this.near(west, north, l.size)) || this.open('usgs')) && this.open(photo.slice(0, 2))) { if (l.live < 20 || photo === 'ct23') what = { site: photo.slice(0, 2), photo, live: [west, north, l.size, l.live], under: 16, near, gain: this.gain(west, -north), lean: !SMALL && photo === 'nj20' && this.base + 'p/lean.json' }; }
    else if (l.zoom && this.open('usgs')) what = { site: 'usgs', live: [west, north, l.size, l.zoom], gain: this.gain(west + l.size / 2, l.size / 2 - north) };
    l.held.set(slot, mine); this.mark(l, slot, mine, 0); if (!what) return;
    this.ask(what).then(piece => { if (l.held.get(slot) === mine) this.done.push({ l, slot, mine, piece }); else piece.close?.(); }, () => {
      if (l.held.get(slot) !== mine) return; if (what.finest) this.dull = performance.now() + 6e4; const again = ms => setTimeout(() => l.held.get(slot) === mine && l.held.delete(slot), ms);
      if (!what.live) again(4000); else if (what.finest) again(100); else if (!alone && (own ? side === PIECE : l.live && l.zoom)) this.load(l, i, j, slot, true); else again(6e4);   // our own photo instead, if there is one of that size
    });
  }
  mark(l, slot, m, fade) { const { data, width } = this.table.image; data.set([m.i, m.j, fade, m.fine || 0], (slot % l.n + (l.row + Math.floor(slot / l.n)) * width) * 4); this.table.needsUpdate = true; }

  /** Every frame: hand a few finished pieces to the graphics chip, and fade in the newest. True while something is still changing. */
  step(dt, force) {
    const goal = this.on && this.ready && !this.hush ? 1 : 0; this.amount += Math.max(-dt * 2.5, Math.min(dt * 1.6, goal - this.amount)); if (force) this.amount = goal; const mute = this.uniforms.uMute; mute.value += Math.max(-dt * 2, Math.min(dt * 2, (this.quiet ? .62 : 0) - mute.value)); if (force) mute.value = this.quiet ? .62 : 0;
    this.uniforms.uReal.value = this.amount; this.sky.visible = this.amount > 0; this.sky.material.uniforms.uReal.value = this.amount;
    if (!this.ready) return false; const gl = this.gl, dirty = new Set(); let n = force ? 99 : this.small ? 1 : 4;
    while (this.done.length && n--) {
      const { l, slot, mine, piece } = this.done.shift(); if (l.held.get(slot) !== mine) { piece.close?.(); n++; continue; }
      if (!l.texture.sourceTexture) { this.room(l); if (!force) { this.done.unshift({ l, slot, mine, piece }); break; } }
      this.renderer.state.bindTexture(gl.TEXTURE_2D, l.texture.sourceTexture); this.plain(); this.put(slot % l.n * PIECE, Math.floor(slot / l.n) * PIECE, piece); piece.close?.(); mine.fade = .01; dirty.add(l);
    }
    if (!this.pack) for (const l of dirty) { this.renderer.state.bindTexture(gl.TEXTURE_2D, l.texture.sourceTexture); gl.generateMipmap(gl.TEXTURE_2D); } if (dirty.size) this.renderer.state.unbindTexture();
    let busy = dirty.size > 0; for (const l of this.levels) for (const [slot, m] of l.held) if (m.fade > 0 && m.fade < 1) { m.fade = force ? 1 : Math.min(1, m.fade + dt * (l.live ? 2 : 3)); this.mark(l, slot, m, m.fade); busy = true; }
    return busy;
  }
}
