// The weather in New York right now: clouds, rain, snow, fog and wet or white ground, from the National Weather Service's station in Central Park.
//
// Measured: cloud cover, how far one can see, whether it rains or snows and how hard, temperature, wind, and once a day how deep the snow lies.
// Made up: the shape of clouds, every drop and flake, where snow lies first, how wet a road looks. One station stands for the whole map, so it can rain in Queens while the map is dry.
// From the air fog is thinner than the real one and clouds never lie below the camera, or on many days there would be no city to see.
//
// Only while the map shows the present: not in the week simulation, not with ?at= (a moment replayed) or ?test. ?weather=rain in the address shows one of TRIALS instead.
import * as THREE from 'three';
import { light } from './light.js';
import { shared } from './railway.js';
import { goes } from './picture.js';

const NOW = 'https://api.weather.gov/stations/KNYC/observations?limit=8', DEPTH = 'https://data.rcc-acis.org/StnData', { smoothstep, clamp } = THREE.MathUtils;
const EVERY = 10 * 60, OLD = 3 * 3600;   // seconds: how often the station is asked, and how old a report may be
const COVER = { CLR: 0, SKC: 0, NCD: 0, NSC: 0, FEW: .18, SCT: .42, BKN: .78, OVC: 1, VV: 1 }, POWER = { light: .35, moderate: .65, heavy: 1 };
/** cloud: share of the sky, 0 to 1; rain, snow: how hard, 0 to 1; sight: how many metres one can see; wet: the ground, 0 to 1; white: how much of it snow covers. */
export const CLEAR = { cloud: 0, rain: 0, snow: 0, sight: 16000, wet: 0, white: 0, wind: 8, from: 270 };
export const TRIALS = {
  clear: CLEAR, clouds: { ...CLEAR, cloud: .5 }, overcast: { ...CLEAR, cloud: 1 }, rain: { ...CLEAR, cloud: 1, rain: .65, sight: 7000, wet: 1, wind: 20 }, wet: { ...CLEAR, cloud: .4, wet: .9 },
  storm: { ...CLEAR, cloud: 1, rain: 1, sight: 3000, wet: 1, wind: 45 }, snow: { ...CLEAR, cloud: 1, snow: .5, sight: 3000, wet: .3, white: .6, wind: 12 }, white: { ...CLEAR, cloud: .2, white: 1 }, fog: { ...CLEAR, cloud: 1, sight: 700, wet: .3 },
};
const value = v => typeof v?.value === 'number' && Number.isFinite(v.value) ? v.value : null;

/** What the station's reports say, newest first, as numbers for the map; null when none of them is recent. `inches`: how deep the snow lay this morning, null if nobody knows. `now` in seconds. */
export function read(features, inches, now) {
  const all = (features || []).map(f => f.properties).filter(p => p?.timestamp).map(p => ({ ...p, at: Date.parse(p.timestamp) / 1000 })).filter(p => now - p.at < OLD && p.at - now < 900).sort((a, b) => b.at - a.at);
  const p = all.find(p => value(p.temperature) !== null) || all[0]; if (!p) return null;
  const falls = (p, what) => (p.presentWeather || []).filter(w => what.test(w.weather || '') && w.intensity !== 'vicinity' && !w.inVicinity).reduce((m, w) => Math.max(m, POWER[w.intensity] ?? .65), 0), RAIN = /rain|drizzle|thunder|freezing|unknown_precip|spray/, SNOW = /snow|ice_pellets|ice_crystals|hail/;
  const rain = falls(p, RAIN), snow = falls(p, SNOW), temp = value(p.temperature), layers = (p.cloudLayers || []).filter(l => l.amount in COVER), lid = layers.reduce((m, l) => { const h = value(l.base); return Math.max(m, COVER[l.amount] * (h !== null && h > 5500 ? .6 : 1)); }, 0);   // high thin cloud lets most of the sun through
  // Roads stay wet for a while: what fell in each of the last three hours, less the older it is.
  let wet = rain ? .6 + .4 * rain : snow && (temp ?? 0) > -1 ? .35 : 0; for (const q of all) { const age = (p.at - q.at) / 3600, fell = falls(q, RAIN) || (value(q.precipitationLastHour) || 0) > .2; if (fell && age >= 0) wet = Math.max(wet, .8 - .3 * age); }
  // How deep the snow lies is measured once a day, at seven in the morning. Until then, snow that has been falling in the frost for a while counts as a thin cover: our guess.
  const hours = all.filter(q => falls(q, SNOW)).reduce((m, q) => Math.max(m, (p.at - q.at) / 3600), 0), fresh = snow && (temp ?? 0) <= 1.2 ? Math.min(.45, .12 + .2 * hours) * (.5 + snow) : 0, lies = inches === null ? 0 : inches <= 0 ? 0 : clamp(.35 + inches / 4, 0, 1);
  return { cloud: layers.length || !(rain || snow) ? lid : 1, rain, snow, sight: value(p.visibility) ?? 16000, wet: clamp(wet, 0, 1), white: Math.max(lies, fresh), wind: value(p.windSpeed) ?? 8, from: value(p.windDirection) ?? 270, temp, inches, text: p.textDescription || '', at: p.at };
}

/** The words for a card or a button: '33°' and 'Light snow'. */
export const degrees = w => w.temp === null || w.temp === undefined ? '' : `${Math.round(w.temp * 9 / 5 + 32)}°`;
export function words(w) { const t = w.text.replace(/Fog\/Mist/, 'fog').replace(/\//g, ' and ').replace(/\s+/g, ' ').trim().toLowerCase(); return t ? t[0].toUpperCase() + t.slice(1) : w.rain ? 'Rain' : w.snow ? 'Snow' : w.cloud > .9 ? 'Overcast' : w.cloud > .6 ? 'Mostly cloudy' : w.cloud > .1 ? 'Partly cloudy' : 'Clear'; }

const KEYS = ['cloud', 'rain', 'snow', 'sight', 'wet', 'white', 'wind'];
export class Weather {
  constructor(params, small, calm) {
    const trial = params.get('weather'); this.trial = Object.hasOwn(TRIALS, trial || '') ? TRIALS[trial] : null; this.asleep = !this.trial && (params.has('at') || params.has('test') || trial === '0');
    this.small = small; this.calm = calm; this.found = null; this.inches = null; this.on = true; this.now = null; this.share = 0; this.turn = new THREE.Vector2(1, 0); this.fall = null; this.object = new THREE.Group();
  }
  /** Ask the station. The last report stays until it is too old. */
  async refresh(get = fetch) {
    if (this.asleep || this.trial) return; const now = Date.now() / 1000, ask = async (url, o = {}) => { const r = await get(url, { ...o, signal: AbortSignal.timeout(12000) }); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); };
    if (!(now - this.asked < 6 * 3600)) try {
      const day = d => new Date((now - d * 86400 - 5 * 3600) * 1000).toISOString().slice(0, 10), v = await ask(DEPTH, { method: 'POST', body: new URLSearchParams({ params: JSON.stringify({ sid: 'KNYC', sdate: day(2), edate: day(0), elems: 'snwd' }) }) });
      const last = v.data.map(r => r[1]).filter(d => d !== 'M').pop(); this.inches = last === undefined ? null : last === 'T' ? .05 : parseFloat(last); if (!Number.isFinite(this.inches)) this.inches = null; this.asked = now;
    } catch (e) { console.warn('Snow depth did not load', e.message); }
    try { this.features = (await ask(NOW)).features; } catch (e) { console.warn('The weather did not load', e.message); }
    this.found = read(this.features, this.inches, now);
  }
  /** What the map should show: null for no weather, that is the map's own made-up fair sky. */
  goal(live) { return !this.on || !live ? null : this.trial || (this.asleep ? null : this.found); }
  /** Every picture: come closer to the goal. True when the light has changed enough to be worked out anew. `live`: the map shows the present. */
  step(dt, live, force) {
    const g = this.goal(live), k = force ? 1 : 1 - Math.exp(-dt * .9), to = g ? 1 : 0; if (g && (!this.now || this.share < .01)) this.now = { ...g }; const s = this.share; this.share = Math.abs(to - s) < .004 ? to : s + (to - s) * k;
    if (g) for (const n of KEYS) this.now[n] += (g[n] - this.now[n]) * k; if (g) { const a = (g.from + 180) * Math.PI / 180; this.turn.set(Math.sin(a), -Math.cos(a)); }   // the way the wind goes, in the scene's x and z
    const v = this.share ? this.now.cloud * this.share + this.now.sight * 1e-5 : 0; if (Math.abs(v - (this.told ?? 0)) < .01 && !(v === 0 && this.told)) return false; this.told = v; return true;
  }
  /** How closed the sky is: 0 up to scattered clouds, 1 under a full cover. */
  get deck() { return this.share * smoothstep(this.now?.cloud || 0, .55, .98); }
  /** The colours of the hour (light.js) under this sky: no sun and an even grey under closed clouds. */
  tint(m) {
    const o = this.deck; this.mist = m.air; if (!o) return m; const day = smoothstep(m.up, -.1, .12), grey = (c, k, to = 1) => { const l = (c.r * .3 + c.g * .59 + c.b * .11) * to; return c.clone().lerp(new THREE.Color(l * .985, l, l * 1.02), k * o); };
    const air = grey(m.air, .92, 1 - .14 * day); if (day < 1) air.lerp(new THREE.Color('#40382f'), .55 * o * (1 - day));   // at night low clouds throw the city's own light back
    this.mist = air; return { ...m, air, top: grey(m.top, .9, 1).lerp(air, .72 * o), sun: grey(m.sun, .9), strong: m.strong * (1 - .95 * o), sky: grey(m.sky, .85), soft: m.soft * (1 + (.30 + .25 * smoothstep(m.up, .05, .4)) * o * day), ground: grey(m.ground, .5), glow: m.glow.clone().multiplyScalar(1 - o) };
  }
  /** After setLight(): clouds, wet and white ground, and air that one sees less far through. `amount`: how far the realistic look is switched on; `D`: how far away the camera is. */
  air(amount, D) {
    const u = light.uWeather.value, s = this.share * amount; if (!s) { u.fill(0); return; } const w = this.now, c = w.cloud;
    u[0] = s * (c < .3 ? -.12 + .4 * c : (c - .3) * .30); u[1] = s * w.wet; u[2] = s * w.white; u[3] = this.deck * amount; light.uCloud.value[2] *= 1 + s * (Math.min(1, 4 * c * (1 - c)) - 1);
    if (w.sight < 14000 || u[3]) { const up = smoothstep(D, 60, 500), see = Math.max(w.sight, (1 - up) * w.sight + up * (8000 + 4 * D)), dense = 3 / see, a = light.uAir.value, thick = s * smoothstep(1 / w.sight, 1 / 14000, 1 / 7000); a[3] = a[3] + Math.max(0, dense - a[3]) * s; light.uAirFrom.value[0] *= 1 - s * (1 - .15 * up) * smoothstep(1 / w.sight, 1 / 14000, 1 / 5000); [this.mist.r, this.mist.g, this.mist.b].forEach((v, i) => { a[i] += (v - a[i]) * Math.max(thick, u[3]); }); }
  }
  /** Drops and flakes round the camera: one list of small sheets that wraps round it, so they cost the same wherever one looks. */
  draw(camera, D, amount, seconds) {
    const s = this.share * amount, w = this.now, rain = s ? w.rain * s : 0, snow = s ? w.snow * s : 0, most = Math.max(rain, snow); if (most < .02 || this.calm) { this.object.visible = false; return false; }
    this.fall ||= this.make(); this.object.visible = true; const u = this.fall.material.uniforms, high = smoothstep(D, 150, 900), flakes = snow >= rain;
    this.fall.geometry.instanceCount = Math.round((this.small ? 2600 : 14000) * (.3 + .75 * most) * (1 - .55 * high)); const gust = w.wind / 3.6;
    u.uSnow.value = flakes ? 1 : 0; u.uWay.value.set(this.turn.x * gust * (flakes ? .55 : .35), flakes ? -1.3 : -8.5, this.turn.y * gust * (flakes ? .55 : .35)); const v = u.uWay.value, size = u.uSize.value = flakes ? 22 : 26, gone = Math.min(.25, Math.max(0, seconds - (this.at ?? seconds))); this.at = seconds;
    u.uGone.value.addScaledVector(v, gone); for (const k of ['x', 'y', 'z']) u.uGone.value[k] %= size; u.uSway.value = seconds % 1000; u.uSolid.value = Math.min(1, most * 3) * (1 - .45 * high); return true;
  }
  make() {
    const most = this.small ? 2600 : 14000, seed = new Float32Array(most * 4), g = new THREE.InstancedBufferGeometry(); let r = 1234567; for (let i = 0; i < seed.length; i++) { r = Math.imul(r ^ r >>> 15, r | 1); r ^= r + Math.imul(r ^ r >>> 7, r | 61); seed[i] = ((r ^ r >>> 14) >>> 0) / 4294967296; r = r + 0x6D2B79F5 | 0; }
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('seed', new THREE.InstancedBufferAttribute(seed, 4));
    const m = new THREE.Mesh(g, goes(new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      uniforms: { uSnow: { value: 0 }, uWay: { value: new THREE.Vector3() }, uGone: { value: new THREE.Vector3() }, uSize: { value: 30 }, uSway: { value: 0 }, uSolid: { value: 1 }, uHaze: shared.uHaze, uDay: shared.uDay, uFrame: light.uFrame },
      vertexShader: `#define FLATLAND
        attribute vec4 seed; uniform vec3 uWay, uGone; uniform vec4 uFrame; uniform float uSnow, uSize, uSway; varying vec2 vAt; varying float vFar;
        void main() {
          vec3 p = mod(seed.xyz * uSize + uGone + uSnow * .35 * vec3(sin(uSway * (.7 + seed.w) + seed.x * 40.), 0., cos(uSway * (.6 + seed.w) + seed.y * 40.)) - cameraPosition, uSize) - uSize * .5; vFar = length(p) / (uSize * .5); vAt = position.xy;
          vec4 v = viewMatrix * vec4(p + cameraPosition, 1.); float px = 2. * uFrame.y / projectionMatrix[1][1] * max(-v.z, .1);   // how many metres a pixel covers there
          vec2 along = normalize((viewMatrix * vec4(uWay, 0.)).xy + 1e-5), side = vec2(-along.y, along.x); float wide = mix(max(.0028, px * .55), max(.010 + .012 * seed.w, px * .9), uSnow), tall = mix(.20 + .22 * seed.w, wide, uSnow);
          v.xy += side * position.x * wide + along * position.y * tall; gl_Position = v.z > -.6 ? vec4(2.) : projectionMatrix * v; }`,
      fragmentShader: `uniform vec3 uHaze; uniform float uSnow, uSolid, uDay; varying vec2 vAt; varying float vFar;
        void main() { float a = mix((1. - vAt.x * vAt.x) * (1. - vAt.y * vAt.y) * .5, 1. - smoothstep(.35, 1., length(vAt)), uSnow) * uSolid * (1. - smoothstep(.7, 1., vFar)); if (a < .01) discard;
          vec3 c = mix(uHaze * mix(1.6, 1.12, uDay) + .06, mix(uHaze * 1.5 + vec3(.20, .19, .17), vec3(.93, .95, .98), uDay), uSnow); gl_FragColor = vec4(min(c, 1.), a * mix(.8, 1., uSnow));
          #include <colorspace_fragment>
        }` }), Infinity, null, true)); /* falling: not to be added up while the camera rests, see finer.js */ m.frustumCulled = false; m.renderOrder = 50; this.object.add(m); return m;
  }
}
