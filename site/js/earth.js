// The realistic look: aerial photos on the ground and roofs, real wall colours, sky and water.
//
// The photos come in levels, from half a metre to 78 metres to a pixel. Each but the last
// is one texture that wraps around: a piece of the city always lands in the same slot, so moving only replaces what has gone out of sight,
// and memory never grows. A small table per level says which piece is in each slot, and how far it has faded in.
import * as THREE from 'three';
import { sky } from './sky.js';
import { Helper } from './helper.js';
import { ABOVE } from './above.js';
import { free } from './bytes.js';

const PIECE = 512, COPIES = 8, WHOLE = { x: -125000, z: -162000, size: 320000 };
const LEVELS = [{ size: 250, below: 750, zoom: 18, fine: true }, { size: 500, below: 5600, zoom: 16 }, { size: 2000, below: 26000, zoom: 14 }, { size: 8000, below: 150000 }];   // metres to a piece; shown when nearer than; live tiles outside the city

/** Shader code: photo(place, dx, dy) is the colour of the ground there, for a place in the scene's x and z. */
export const PHOTO = `
  uniform sampler2D uP0, uP1, uP2, uP3, uP4; uniform highp sampler2D uS0, uS1, uS2, uS3; uniform vec4 uSlots; uniform float uReal, uMute, uDay;
  ${ABOVE}
  void level(inout vec3 c, sampler2D tiles, highp sampler2D slots, float n, float size, float skip, vec2 w, vec2 dx, vec2 dy, float px) {
    if (px > skip) return; vec2 q = floor(w / size); vec4 e = texelFetch(slots, ivec2(mod(q, n)), 0); if (e.z <= 0. || e.x != q.x || e.y != q.y) return;
    float k = 1. / (size * n); c = mix(c, textureGrad(tiles, w * k, dx * k, dy * k).rgb, e.z * (1. - smoothstep(skip * .6, skip, px)));
  }
  vec3 photo(vec2 w, vec2 dx, vec2 dy) {
    float px = max(length(dx), length(dy)), k = 1. / ${WHOLE.size}., crisp = 1. - .35 * above(); dx *= crisp; dy *= crisp; vec3 c = textureGrad(uP4, (w - vec2(${WHOLE.x}., ${WHOLE.z}.)) * k, dx * k, dy * k).rgb;
    level(c, uP3, uS3, uSlots.w, 8000., 400., w, dx, dy, px); level(c, uP2, uS2, uSlots.z, 2000., 100., w, dx, dy, px);
    level(c, uP1, uS1, uSlots.y, 500., 26., w, dx, dy, px); level(c, uP0, uS0, uSlots.x, 250., 2.5, w, dx, dy, px);
    c = pow(c, vec3(2.2)); return mix(c, vec3(dot(c, vec3(.3, .59, .11))) * mix(.55, .42, uDay) + mix(.10, .30, uDay), uMute);
  }`;

export class Earth {
  constructor(base, small, renderer, wind) {
    this.base = base; this.small = small; this.renderer = renderer; this.gl = renderer.getContext(); this.jobs = new Map(); this.next = 0; this.done = []; this.on = false; this.amount = 0; this.live = true;
    this.uniforms = { uReal: { value: 0 }, uMute: { value: 0 }, uSlots: { value: new THREE.Vector4(1, 1, 1, 1) } };
    this.levels = LEVELS.map((l, i) => {
      const n = small ? [4, 5, 5, 6][i] : [6, 8, 7, 7][i], table = new THREE.DataTexture(new Float32Array(n * n * 4), n, n, THREE.RGBAFormat, THREE.FloatType), v = { ...l, i, n, table, texture: new THREE.ExternalTexture(), held: new Map(), sheets: new Set() };
      table.needsUpdate = true; this.uniforms.uSlots.value.setComponent(i, n); this.uniforms['uP' + i] = { value: v.texture }; this.uniforms['uS' + i] = { value: table }; return v;
    });
    this.whole = new THREE.ExternalTexture(); this.uniforms.uP4 = { value: this.whole };
    this.object = new THREE.Group(); this.object.add(this.sky = sky(wind));
  }
  get waiting() { return this.jobs.size + this.done.length; }

  /** Load the coarse picture of everything; the rest follows as you move. */
  async start() {
    if (this.started) return this.started;
    this.worker = new Helper(new URL('./earth-worker.js', import.meta.url), this.small ? 4000 : 0, ({ data }) => { const j = this.jobs.get(data.id); this.jobs.delete(data.id); if (data.error) { if (data.live) this.live = false; j?.no(new Error(data.error)); } else j ? j.ok(data.piece) : data.piece.close?.(); });
    return this.started = (async () => {
      const list = await fetch(this.base + 'p/index.json').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); this.levels.forEach((l, i) => l.sheets = new Set(list[Math.max(0, i - 1)] || [])); this.wooded = new Set(list[3] || []); this.light = list[4];
      this.etc = this.small && this.gl.getExtension('WEBGL_compressed_texture_etc'); const im = await this.ask({ url: `${this.base}p/3${this.small ? 's' : ''}.webp` }); this.room(); this.store(this.whole, im.width, im); im.close?.(); this.ready = true;
    })().catch(e => { this.started = null; throw e; });
  }
  /** Each state was photographed in another light; this evens it out. */
  gain(x, z) { const t = this.light; return t.gain[t.rows[Math.floor(z / 8000) - t.z]?.[Math.floor(x / 8000) - t.x] || 0]; }
  ask(what) { return new Promise((ok, no) => { const id = this.next++; this.jobs.set(id, { ok, no }); this.worker.send({ id, tight: !!this.etc, ...what }); }); }

  /** Make the empty textures. On phones a pixel takes half a byte instead of four, see etc.js, or where that is not possible two. */
  room() { for (const l of this.levels) { l.held.clear(); l.table.image.data.fill(0); l.table.needsUpdate = true; this.store(l.texture, l.n * PIECE, null); } }
  store(t, side, image) {
    const { gl, etc } = this, tight = this.small, inside = etc ? etc.COMPRESSED_RGB8_ETC2 : tight ? gl.RGB565 : gl.RGBA8; if (t.sourceTexture) gl.deleteTexture(t.sourceTexture);
    t.sourceTexture = gl.createTexture(); this.renderer.state.bindTexture(gl.TEXTURE_2D, t.sourceTexture); this.plain();
    gl.texStorage2D(gl.TEXTURE_2D, etc ? COPIES : Math.floor(Math.log2(side)) + 1, inside, side, side); const wrap = image ? gl.CLAMP_TO_EDGE : gl.REPEAT;
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, wrap]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    const more = gl.getExtension('EXT_texture_filter_anisotropic'); if (more) gl.texParameterf(gl.TEXTURE_2D, more.TEXTURE_MAX_ANISOTROPY_EXT, tight ? 4 : 8);
    if (image?.parts) image.parts.forEach((v, k) => this.put(k % (side / PIECE) * PIECE, Math.floor(k * PIECE / side) * PIECE, v)); else if (image) { this.put(0, 0, image); gl.generateMipmap(gl.TEXTURE_2D); } this.renderer.state.unbindTexture();
  }
  plain() { const gl = this.gl; gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); }
  put(x, y, image) {
    const { gl, etc } = this; if (!(image instanceof Uint8Array)) return gl.texSubImage2D(gl.TEXTURE_2D, 0, x, y, this.small ? gl.RGB : gl.RGBA, gl.UNSIGNED_BYTE, image);
    for (let l = 0, o = 0, s = PIECE; l < COPIES; l++, s >>= 1) { const n = s * s / 2; gl.compressedTexSubImage2D(gl.TEXTURE_2D, l, x >> l, y >> l, s, s, etc.COMPRESSED_RGB8_ETC2, image.subarray(o, o + n)); o += n; } free(image);   // with its smaller copies
  }

  /** Ask for the pieces around (x, y), nearest first. `D` is how far away the camera is. */
  want(x, y, D) {
    if (!this.ready || !this.on || this.jobs.size > 10) return; const z = -y, now = performance.now(), list = [];
    for (const l of this.levels) {
      if (D > l.below) continue; const h = (l.n - 1) / 2, cx = Math.round(x / l.size - .5), cz = Math.round(z / l.size - .5), far = Math.max(D * 1.5, l.size);
      for (let i = Math.ceil(cx - h); i <= cx + h; i++) for (let j = Math.ceil(cz - h); j <= cz + h; j++) {
        const slot = ((i % l.n) + l.n) % l.n + (((j % l.n) + l.n) % l.n) * l.n, at = l.held.get(slot); if (at && at.i === i && at.j === j) { at.used = now; continue; }
        const d = Math.hypot((i + .5) * l.size - x, (j + .5) * l.size - z); if (d < far + l.size) list.push([d / l.size + [5, 2.5, 1, 0][l.i], l, i, j, slot]);
      }
    }
    list.sort((a, b) => a[0] - b[0]); for (const [, l, i, j, slot] of list.slice(0, 12 - this.jobs.size)) this.load(l, i, j, slot);
  }
  load(l, i, j, slot) {
    const mine = { i, j, used: performance.now(), fade: 0 }, north = -j * l.size, of = l.size * 4, I = Math.floor(i / 4), J = -1 - Math.floor(j / 4), k = I + '_' + J; let what = null;
    if (l.fine) { const a = Math.floor(i / 8), b = Math.floor(j / 8), f = a + '_' + (-1 - b); if (this.live && l.sheets.has(f)) what = { live: [i * l.size, north, l.size, l.zoom], url: `${this.base}p/0/${f}.webp`, sx: (i - a * 8) * 256, sy: (j - b * 8) * 256, side: 256 }; }
    else if (l.sheets.has(k)) what = { url: `${this.base}p/${l.i - 1}/${k}.webp`, sx: (i - I * 4) * PIECE, sy: (j - (-1 - J) * 4) * PIECE };
    else if (l.zoom && this.live) what = { live: [i * l.size, north, l.size, l.zoom], gain: this.gain((i + .5) * l.size, (j + .5) * l.size) };
    l.held.set(slot, mine); this.mark(l, slot, mine, 0); if (!what) return;
    this.ask(what).then(piece => { if (l.held.get(slot) === mine) this.done.push({ l, slot, mine, piece }); else piece.close?.(); }, () => { if (l.held.get(slot) === mine) setTimeout(() => l.held.get(slot) === mine && l.held.delete(slot), what.live ? 6e4 : 4000); });
  }
  mark(l, slot, m, fade) { l.table.image.data.set([m.i, m.j, fade, 0], slot * 4); l.table.needsUpdate = true; }

  /** Every frame: hand a few finished pieces to the graphics chip, and fade in the newest. True while something is still changing. */
  step(dt, force) {
    const goal = this.on && this.ready && !this.hush ? 1 : 0; this.amount += Math.max(-dt * 2.5, Math.min(dt * 1.6, goal - this.amount)); if (force) this.amount = goal; const mute = this.uniforms.uMute; mute.value += Math.max(-dt * 2, Math.min(dt * 2, (this.quiet ? .62 : 0) - mute.value)); if (force) mute.value = this.quiet ? .62 : 0;
    this.uniforms.uReal.value = this.amount; this.sky.visible = this.amount > 0; this.sky.material.uniforms.uReal.value = this.amount;
    if (!this.ready) return false; const gl = this.gl, dirty = new Set(); let n = force ? 99 : this.small ? 1 : 3;
    while (this.done.length && n--) {
      const { l, slot, mine, piece } = this.done.shift(); if (l.held.get(slot) !== mine) { piece.close?.(); n++; continue; }
      this.renderer.state.bindTexture(gl.TEXTURE_2D, l.texture.sourceTexture); this.plain(); this.put(slot % l.n * PIECE, Math.floor(slot / l.n) * PIECE, piece); piece.close?.(); mine.fade = .01; dirty.add(l);
    }
    if (!this.etc) for (const l of dirty) { this.renderer.state.bindTexture(gl.TEXTURE_2D, l.texture.sourceTexture); gl.generateMipmap(gl.TEXTURE_2D); } if (dirty.size) this.renderer.state.unbindTexture();
    let busy = dirty.size > 0; for (const l of this.levels) for (const [slot, m] of l.held) if (m.fade > 0 && m.fade < 1) { m.fade = force ? 1 : Math.min(1, m.fade + dt * 3); this.mark(l, slot, m, m.fade); busy = true; }
    return busy;
  }
}
