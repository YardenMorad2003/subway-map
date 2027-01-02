import * as THREE from 'three';
import { MapControls } from '../vendor/MapControls.js';
import { Network, toXY, bullet, serves } from './network.js';
import { Timetable, newYork } from './timetable.js';
import { join, isRail } from './rail.js';
import { Live } from './live.js';
import { RAILROADS } from './rails.js';
import { locate, glide } from './motion.js';
import { Tracks, Trains, shared } from './railway.js';
import { platformLife } from './platform-life.js';
import { Cuts } from './cuts.js'; import { Junctions } from './junctions.js'; import { HighwayThings } from './highway-things.js';
import { City } from './city.js';
import { TwoShadows, mood, setLight, blueness } from './light.js';
import { pave } from './above.js';
import { OpenSky } from './open-sky.js';
import { Mirror } from './mirror.js';
import { Weather, degrees, words as sayWeather } from './weather.js'; import { Tide } from './tide.js'; import { Closures } from './closures.js'; import { OpenStreets, dayOf } from './open-streets.js';
import { develop } from './picture.js';
import { Labels } from './labels.js';
import { Sheet, distance } from './sheet.js';
import { Week } from './week.js';
import { Riders, hourOfWeek } from './riders.js';
import { People, say, widen } from './people.js';
import { Schools } from './schools.js';
import { Homes, house, touch as touched } from './homes.js';
import { Firms, SIZES } from './firms.js';
import { Employers, OWNERS } from './employers.js';
import { TwoFingers } from './fingers.js';
import { Keys } from './keys.js';
import { LOW, StreetLevel } from './street-level.js';
import { Tourists } from './tourists.js';
import { Persons } from './persons.js';
import { Planes } from './planes.js';
import { Careful } from './careful.js';
import { LADDER, Pace } from './pace.js';
import { Night } from './night.js';
import { Sooner } from './sooner.js';
import { art } from './car-paint.js';
import { Ready } from './ready.js';
import { breath } from './helper.js';
import { touch, small } from './small.js';
import { Flow, Followed, Docks, Gates, FEET, BIKES, CARS } from './walk.js';

const $ = id => document.getElementById(id), calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const SIDE = matchMedia('(min-width: 800px), (max-height: 500px) and (orientation: landscape)');   // SIDE: panels sit beside the map, not under it
const params = new URLSearchParams(location.search), shift = params.has('at') ? +params.get('at') - Date.now() / 1000 : 0;   // ?at=<epoch> replays a moment
const careful = new Careful(touch);
const clockNow = () => week?.on ? week.now : Date.now() / 1000 + shift;

const saved = k => { try { return localStorage.getItem(k); } catch { return null; } };
shared.uFall.value = Math.min(1, Math.max(0, +params.get('fall') || 0));   // ?fall=0.6: how far autumn has come, 0 to 1
const S = { rails: new Set(), trains: new Map(), list: [], selected: null, group: null, only: null, street: null, dock: null, area: null, site: null, firm: null, employer: null, employers: null, walker: null, person: null, plane: null, airport: null, top: 'feet', hour: 12, lens: [0, 0], screen: [1, 1], follow: false, ride: false, live: false, fly: null, night: false, still: 0, tall: 'auto', look: params.get('look') || (careful.level > 1 ? 'plain' : saved('look')) || 'real', solid: 1, dark: .3, squash: 1 };
let roadside = null, hills = null, finer = null, stairs = null, net, timetable, live, tracks, trains, cuts, night, city, labels, sheet, week, docks, gates, people, firms, persons, planes, homes, schools, employers, street, ready;
const flows = {}, showing = () => Object.values(flows).filter(f => f.on);

// --- scene ---------------------------------------------------------------------
const renderer = new THREE.WebGLRenderer({ canvas: $('scene'), antialias: true, powerPreference: 'high-performance' }); renderer.capabilities.getMaxAnisotropy();   // asked while the graphics card has nothing else to do: later the answer would take a tenth of a second
renderer.debug.checkShaderErrors = /^(localhost|127\.)/.test(location.hostname);   // asking after each program makes the browser wait for it
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, 1, 5, 90000);
scene.background = new THREE.Color(); scene.fog = new THREE.Fog('#fff', 1, 2);
const sky = new THREE.HemisphereLight('#ffffff', '#8d8578', 1.7), sun = new THREE.DirectionalLight('#fff3dd', 2.3);
const weather = new Weather(params, small, calm), tide = new Tide(), closures = new Closures(), openStreets = new OpenStreets(); scene.add(weather.object, closures.object, openStreets.object); weather.on = saved('weather') !== 'off';
sun.castShadow = true; const shadows = new TwoShadows(sun, small ? 704 : 2048), openSky = new OpenSky(renderer, small), mirror = small || params.get('mirror') === '0' ? null : new Mirror(renderer);
scene.add(sky, sun, sun.target);
const controls = new MapControls(camera, renderer.domElement);
Object.assign(controls, { enableDamping: !calm, dampingFactor: .12, minDistance: 9, maxDistance: 520000, maxPolarAngle: 1.36, zoomToCursor: true, zoomSpeed: 1.1, rotateSpeed: .55 });
const fingers = new TwoFingers(camera, controls), keys = new Keys(camera, controls, calm);
const dist = () => camera.position.distanceTo(controls.target);
function look(x, y, D, az, polar, h = 0) {
  controls.target.set(x, h, -y); camera.position.setFromSphericalCoords(D, polar, az).add(controls.target); camera.lookAt(controls.target);
}
look(...toXY(40.7535, -73.968), 3900, .95, 1.19);
try { const v = JSON.parse(sessionStorage.getItem('view')); sessionStorage.removeItem('view'); if (v) look(...v); } catch {}   // see webglcontextrestored

const DAY = { sky: '#d3dadb', water: '#7890a0', land: '#aaa399', park: '#95a083', street: '#cbc5bb', wall: '#cfc7bb', pier: '#c4bdb1', hemi: 1.75, sun: 2.4 };
const VIEWS = { 'Midtown skyline': [40.7535, -73.972, 3000, .95, 1.27], 'Downtown skyline': [40.709, -74.004, 2800, 1.0, 1.28], 'Whole city': [40.735, -73.94, 42000, 0, .35], 'JFK Airport': [40.6405, -73.7815, 6200, .5, .95], 'Whole metro area': [40.86, -73.72, 235000, 0, .2] };
const NIGHT = { sky: '#0e1319', water: '#111f2d', land: '#25282d', park: '#212c26', street: '#3b3f46', wall: '#454952', pier: '#5a5d63', hemi: .95, sun: .55 };
/** The city by day, whatever the hour is: eleven in the morning in September, when the light is clear and reaches the streets. Trains, planes and all numbers stay in the present. */
const MORNING = Date.UTC(2026, 8, 10, 15) / 1000, sunny = () => S.sunny && !week?.on;
function daylight(now) {
  if (sunny()) now = MORNING;
  // Rough position of the sun over New York.
  const t = new Date(now * 1000), day = (Date.UTC(t.getUTCFullYear(), t.getUTCMonth(), t.getUTCDate()) - Date.UTC(t.getUTCFullYear(), 0, 0)) / 864e5;
  const decl = -.4093 * Math.cos(2 * Math.PI * (day + 10) / 365), hour = ((t.getUTCHours() + t.getUTCMinutes() / 60 - 73.95 / 15) - 12) * Math.PI / 12, lat = .711;
  const up = Math.sin(lat) * Math.sin(decl) + Math.cos(lat) * Math.cos(decl) * Math.cos(hour);
  const east = -Math.cos(decl) * Math.sin(hour), north = Math.cos(lat) * Math.sin(decl) - Math.sin(lat) * Math.cos(decl) * Math.cos(hour);
  const d = THREE.MathUtils.smoothstep(up, -.1, .12), mix = k => new THREE.Color(NIGHT[k]).lerp(new THREE.Color(DAY[k]), d);
  shared.uDay.value = d; { const h = (hour * 12 / Math.PI + 36) % 24; shared.uLate.value = h < 12 ? 1 - THREE.MathUtils.smoothstep(h, 4.8, 6.3) : THREE.MathUtils.smoothstep(h, 21.5, 24.2); }   // uLate: the small hours, when most homes sleep and offices are dark but for the floors that are being cleaned (night.js)
  city.water.material.color.copy(mix('water')); city.landMat.color.copy(mix('land')); city.parkMat.color.copy(mix('park'));
  for (const m of [city.streetMat, city.roadMat]) m.uniforms.uColor.value.copy(mix('street')); city.countyMat.uniforms.uColor.value.set(d < .45 ? '#8d95a0' : '#6d6459'); city.wallMat.color.copy(mix('wall')); tracks.concrete.color.copy(mix('pier'));
  S.plain = { air: mix('sky'), sky: new THREE.Color('#ffffff'), ground: new THREE.Color('#8d8578'), soft: NIGHT.hemi + (DAY.hemi - NIGHT.hemi) * d, sun: new THREE.Color('#fff3dd'), strong: NIGHT.sun + (DAY.sun - NIGHT.sun) * d };
  S.mood = weather.tint(mood(up)); S.up = up; S.way = [d > .1 ? east : .5, d > .1 ? -north : -.5]; S.day = d;
  S.dark = .1 + .24 * d; S.night = d < .45; document.body.classList.toggle('night', S.night);
  document.querySelector('meta[name=theme-color]').content = S.night ? '#1b1d21' : '#ece9e3';
}

/** Colour sun, sky and air: even and pale in the plain look, by the hour in the realistic one. */
function shine(D, ms, dt) {
  const k = city.earth.amount, a = S.plain, b = S.mood, blend = (to, name) => to.copy(a[name]).lerp(b[name], k), low = S.day > .1 && S.up < .42 ? .23 + .19 * Math.max(S.up, 0) / .42 : Math.max(S.up, .42);   // a sun lower than that would leave all streets in shade
  blend(scene.fog.color, 'air'); { const c = scene.fog.color, f = blueness(S.up, S.day, k, D); c.setRGB(c.r * (1 - .13 * f), c.g * (1 - .03 * f), Math.min(c.b * (1 + .06 * f), 1)); } scene.background.copy(scene.fog.color); shared.uHaze.value.copy(scene.fog.color); blend(sky.color, 'sky'); { const c = sky.color, grey = c.r * .3 + c.g * .59 + c.b * .11, calm_ = k * (.6 + .1 * THREE.MathUtils.smoothstep(D, 60, 320)) * THREE.MathUtils.smoothstep(S.up, .02, .25); c.setRGB(c.r + (grey - c.r) * calm_, c.g + (grey - c.g) * calm_, c.b + (grey - c.b) * calm_); }   // down in a street the eye takes the shade for grey, not blue
  blend(sky.groundColor, 'ground'); blend(sun.color, 'sun'); const high = k * S.day * THREE.MathUtils.smoothstep(D, 60, 320) * (.4 + .6 * THREE.MathUtils.smoothstep(S.up, .04, .36)), above = 1 + 1.15 * high + k * (1 - S.day) * (.3 + 1.1 * THREE.MathUtils.smoothstep(D, 60, 320)), far = THREE.MathUtils.smoothstep(D, 700, 2400), gold = small ? 0 : (1 - THREE.MathUtils.smoothstep(S.up, .08, .30)) * (1 - .6 * far), less = 1 - high * (.6 + .08 * THREE.MathUtils.smoothstep(S.up, .42, .95) - .14 * far) * (1 - .5 * gold);   // from above the light is as soft as in aerial photos: much from the sky, less and whiter from the sun, so that a sunny wall gives back about 1.2 times its own brightness, one in the shade .45, level ground 1. Evenings keep more of their glow; at night the glow of the city's own sky shows roofs and walls.
  sky.intensity = (a.soft + (b.soft - a.soft) * k) * above * (1 - .14 * gold * high); if (!small) sky.intensity *= 1 + .9 * k * S.day * far * (1 - THREE.MathUtils.smoothstep(S.up, .04, .24));   // shortly before sunset, seen from far, the city was nearly black: the bright evening sky lights it
  sun.intensity = (a.strong + (b.strong - a.strong) * k) * less * (1 + .3 * gold * high); sun.shadow.radius = 1.4 + 1.8 * high; { const c = sun.color, l = c.r * .3 + c.g * .59 + c.b * .11, g = Math.max(high * .95 * (1 - .4 * gold), small ? 0 : .7 * k * S.day * THREE.MathUtils.smoothstep(S.up, .10, .34));   /* a camera in the street sets its white by the sun: measured, sunlit brick came out 15 to 20 degrees too yellow */ c.setRGB(c.r + (l - c.r) * g, c.g + (l - c.g) * g, c.b + (l - c.b) * g); } { const c = sky.groundColor, l = c.r * .3 + c.g * .59 + c.b * .11, g = high * .5; c.setRGB(c.r + (l - c.r) * g, c.g + (l - c.g) * g, c.b + (l - c.b) * g); }
  S.sun = (S.sun || new THREE.Vector3()).set(S.way[0], Math.max(S.up, .42) * (1 - k) + low * k, S.way[1]).normalize(); city.wind.sun = S.sun;
  const got = setLight(b, S.sun, S.day, k, D, city.wind.value), sky_ = got.sky.multiplyScalar(above), pale = sky_.r * .3 + sky_.g * .59 + sky_.b * .11, all = got.sun.multiplyScalar(less).clone().add(sky_.lerp(new THREE.Color(pale, pale, pale), .4)), own = city.shadow.material.own, u = city.earth.sky.material.uniforms; own.uSunPart.value.set([got.sun.r / all.r, got.sun.g / all.g, got.sun.b / all.b]); own.uAmount.value = k; u.uSunTint.value.copy(b.sun).multiplyScalar(.10 + .90 * S.day); u.uSkyTint.value.copy(b.sky).multiplyScalar(.07 + .93 * S.day);
  if (ms > (S.lit?.due || 0) || dt > 1) {   // is the sun in view, and how much of the street ahead does it reach?
    const p = camera.position, t = controls.target, w = S.sun, far = 700 / Math.hypot(w.x, w.z), dx = t.x - p.x, dz = t.z - p.z, l = Math.hypot(dx, dz) || 1, dark = (x, z, y = 1) => city.hidden({ x: x + w.x * far, y: y + w.y * far, z: z + w.z * far }, x, -z, y); let n = 0;
    if (D < 420) for (let i = 0; i < 6; i++) { const d = l * .6 + 8 + i * 9; if (dark(p.x + dx / l * d, p.z + dz / l * d)) n++; } S.lit = { due: ms + 200, seen: D < 420 && !dark(p.x, p.z, p.y), shaded: n / 6 + (D < 200 ? .55 * (1 - THREE.MathUtils.smoothstep(D, 110, 200)) * openSky.leafy(city, p.x + dx / l * 20, p.z + dz / l * 20) : 0)   /* comes in between 200 and 110 m: all at once it made the whole picture a sixth lighter in one step while flying down beside a park (job 218) */ };
  }
  develop(k, D, S.day, S.up, S.lit.seen && weather.deck < .6, S.lit.shaded * (1 - .6 * weather.deck), dt, renderer.domElement); weather.air(k, D);
}

// --- moving the camera -----------------------------------------------------------
function fly(goal, ms = 1300) {
  const a = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target));
  S.fly = { goal, ms: calm ? 1 : ms, t: 0, x: controls.target.x, y: -controls.target.z, h: controls.target.y, D: a.radius, az: a.theta, polar: a.phi };
}
function stepFly(dt) {
  const f = S.fly; f.t = Math.min(1, f.t + dt * 1000 / f.ms); const g = f.goal(), k = f.t * f.t * (3 - 2 * f.t), m = (a, b) => a + (b - a) * k;
  let turn = ((g.az ?? f.az) - f.az) % (2 * Math.PI); if (turn > Math.PI) turn -= 2 * Math.PI; if (turn < -Math.PI) turn += 2 * Math.PI;
  const hop = Math.hypot(g.x - f.x, g.y - f.y), arc = Math.sin(Math.PI * k) * Math.min(hop * .5, 9000);
  look(m(f.x, g.x), m(f.y, g.y), Math.exp(m(Math.log(f.D), Math.log(g.D))) + arc, f.az + turn * k, m(f.polar, g.polar ?? f.polar), m(f.h, g.h || 0));
  if (f.t >= 1) S.fly = null;
}
/** Lift the point of interest clear of the bottom panel on phones. */
function aim() {
  const s = $('sheet'), wide = SIDE.matches, classes = document.body.classList, open = !s.hidden;
  if (classes.contains('open') !== open || classes.contains('weekly') !== !!week?.on) { classes.toggle('open', open); classes.toggle('weekly', !!week?.on); if (week?.on) week.size(); }
  const up = wide ? (innerHeight < 500 && week?.on ? -$('week').getBoundingClientRect().bottom / 2 : 0) :   // sideways phone: the week covers the top
    ((s.hidden ? 0 : s.offsetHeight) - (week?.on ? $('week').offsetHeight : 0)) / 2, left = s.hidden || !wide ? 0 : s.offsetWidth / 2;
  document.body.style.setProperty('--sheet', (s.hidden || wide ? 0 : s.offsetHeight) + 'px');
  S.blocks = [...document.querySelectorAll('#layers, #layers .scale'), ...(wide ? [$('bar'), $('week'), s] : [])].map(e => e.getBoundingClientRect()).filter(r => r.width).map(r => [r.left, r.top, r.right, r.bottom]);
  S.lens = [-left, up];
}
const eye = p => Math.max(p.y - 4, -12);   // the height to look at for a train; for one in the deepest tunnels a little above it, or the camera would come down between the houses
const behind = t => Math.atan2(-t.pos.tx, t.pos.ty);
const act = {
  train(t, ride = false) {
    act.street(null); S.selected = t; S.group = null; S.follow = true; S.ride = ride; if (S.only && !serves(S.only, t.run.route)) act.only(null);
    const D = ride ? 150 : Math.min(dist(), 430);
    fly(() => ({ x: t.pos.x, y: -t.pos.z, h: eye(t.pos), D, az: ride ? behind(t) : undefined, polar: ride ? 1.27 : 1.08 })); S.panel = 0;
  },
  key(k) { const t = S.trains.get(k); t ? act.train(t) : toast('That train hasn’t left its first stop yet.'); },
  ride() { S.ride ? (S.ride = false, S.panel = 0) : S.plane ? act.plane(S.plane, true) : act.train(S.selected, true); },
  station(g) {
    act.street(null); S.selected = null; S.follow = S.ride = false; S.group = g; if (S.only) act.only(null); S.panel = 0;
    fly(() => ({ x: g.x, y: g.y, h: g.h, D: Math.min(Math.max(dist(), 700), 1100), polar: .98 }));
  },
  /** Someone on the street: follow them, and guess who they might be. */
  async person(hit) {
    act.street(null); S.selected = S.group = null; S.ride = false; if (S.only) act.only(null);
    const w = S.walker = new Followed(hit); scene.add(w.object); S.person = null; S.guess = 0; S.asked = S.hour; S.spot = [hit.x, hit.y]; S.panel = 0; act.follow();
    try { await crowd(); } catch (e) { console.warn(e); if (S.walker === w) { S.person = false; S.panel = 0; } return; }
    if (S.walker === w) act.another();
  },
  follow() { S.follow = true; const w = S.walker, near = { feet: 80, bikes: 105, cars: 170 }[w.flow.style.kind]; fly(() => ({ x: w.pos.x, y: -w.pos.z, h: w.pos.y, D: Math.min(dist(), near), polar: Math.min(controls.getPolarAngle(), .85) }), 1000); S.panel = 0; },
  /** The same figure at the same hour always starts with the same guess. */
  another() { const w = S.walker; S.guess++; S.person = persons.choose(...S.spot, w.flow.style.kind, S.asked, [w.id, Math.floor(S.asked), S.guess].join()); S.panel = 0; },
  /** A plane, and its path across the sky. */
  plane(p, ride = false) {
    act.street(null); S.selected = S.group = null; if (S.only) act.only(null); S.plane = p; S.follow = true; S.ride = ride; planes.follow(p); S.panel = 0;
    const D = ride ? p.length * 7 : p.pos.up > 0 ? Math.max(700, Math.min(dist(), 1600)) : Math.min(dist(), 700); fly(() => ({ x: p.pos.x, y: -p.pos.z, h: p.pos.y, D, az: ride ? behind(p) : undefined, polar: ride ? 1.3 : 1.08 }), 1300);
  },
  flight(i) { const p = planes.list.find(p => p.i === i && p.pos.on); p ? act.plane(p) : toast('That plane isn’t on the map yet.'); },
  airport(a) {
    act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.airport = a; S.panel = 0;
    fly(() => ({ x: a.x, y: a.y, D: Math.max(3500, Math.min(dist(), 6500)), polar: .85 }), 1300);
  },
  street(s) {
    if (S.plane) { S.plane = null; planes.follow(null); } S.airport = null;
    if (S.walker) { S.walker.end(); S.walker = S.person = null; S.follow = false; }
    S.sky = false; S.closed = null; S.dock = null; S.area = S.home = S.site = S.firm = S.district = S.school = S.employer = S.employers = null; people?.pick(null); schools?.pick(null); schools?.mark(null); firms?.pick(null); if (!s && !S.street) return; S.street = s; for (const f of Object.values(flows)) f.pick(f === s?.flow ? s : null); if (!s) return;
    S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.panel = 0;
    const D = Math.min(dist(), 900); fly(() => ({ x: s.x, y: s.y, D, polar: Math.min(controls.getPolarAngle(), 1.05) }));
  },
  dock(d) {
    act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.dock = d; S.panel = 0;
    const D = d.gate ? 2600 : Math.min(dist(), 900); fly(() => ({ x: d.x, y: d.y, D, polar: Math.min(controls.getPolarAngle(), 1.05) }));
  },
  /** A neighborhood's census profile. */
  area(a, move = true) {
    act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.area = a; people.pick(a.hood); S.panel = 0;
    if (move) { const D = Math.max(dist(), 4200); fly(() => ({ x: a.hood.x, y: a.hood.y, D, polar: Math.min(controls.getPolarAngle(), 1) })); }
  },
  /** One home, or a building of homes. */
  home(l) {
    act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); l.spot ??= house(l, new THREE.Raycaster(), city); S.home = l; S.panel = 0;
    const D = Math.min(dist(), 700); fly(() => ({ x: l.x, y: l.y, D, polar: Math.min(controls.getPolarAngle(), 1) }));
  },
  /** A school district, first in the list of those at one spot. */
  district(list, spot, move = false) {
    act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.district = { list, spot }; schools.pick(list[0]); S.panel = 0;
    if (move) { const D = Math.max(dist(), 9000); fly(() => ({ ...spot, D, polar: Math.min(controls.getPolarAngle(), 1) })); }
  },
  /** A private school, or one of the city's public schools. */
  school(s, move = true) {
    const shown = schools.on && schools.measure.spot; if (shown && shown !== s.kind) act.measure(schools.measures.find(m => m.spot === s.kind).key);
    act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.school = s; schools.mark(s); S.panel = 0;
    if (move) { const D = Math.min(dist(), s.kind === 'public' ? 3000 : 9000); fly(() => ({ x: s.x, y: s.y, D, polar: Math.min(controls.getPolarAngle(), 1.05) })); }
  },
  /** The companies in one building, or one of them. */
  site(s, firm = null, move = true) {
    act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.site = s; S.firm = firm || (s.list.length === 1 ? s.list[0] : null); firms.pick(s); S.panel = 0;
    if (move) { const D = Math.min(dist(), 1500); fly(() => ({ x: s.x, y: s.y, D, polar: Math.min(controls.getPolarAngle(), 1.05) })); }
  },
  /** One big employer. */
  employer(e, move = true) {
    act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.employer = e; S.panel = 0;
    if (move && e.x !== null) { const D = Math.min(dist(), 1800); fly(() => ({ x: e.x, y: e.y, D, polar: Math.min(controls.getPolarAngle(), 1.05) })); }
  },
  /** Show only the employers with one kind of owner, or all of them. */
  owner(o) { employers.choose(o); $('employers-scale').firstChild.textContent = o ? `Only ${OWNERS[o][0].toLowerCase()}` : 'See the whole list'; S.panel = 0; S.still = performance.now(); },
  /** Several employers behind one pin, or without a list, all of them. */
  employers(list = null) {
    act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.employers = list || employers.all; S.panel = 0; if (!list) return;
    const box = new THREE.Box2().setFromPoints(list.map(e => new THREE.Vector2(e.x, e.y))), c = box.getCenter(new THREE.Vector2()), D = Math.min(dist(), Math.max(900, box.getSize(new THREE.Vector2()).length() * 2.6)); fly(() => ({ x: c.x, y: c.y, D, polar: Math.min(controls.getPolarAngle(), .9) }));
  },
  measure(key) { (painted() === 'schools' ? schools : people).choose(key); S.panel = 0; S.still = performance.now(); legend(); },
  only(r) { S.only = r; tracks.highlight(r); },
  line(r, keep = true) {
    act.only(r); S.ride = false; S.panel = 0; if (!keep) { S.selected = null; S.group = null; }
    if (!r) { if (S.selected) act.train(S.selected); return; }
    S.follow = false; const b = new THREE.Box2(); for (const t of net.tracks) if (t.routes.some(q => serves(r, q))) for (const [x, y] of t.pts) b.expandByPoint(new THREE.Vector2(x, y));
    const c = b.getCenter(new THREE.Vector2()), s = b.getSize(new THREE.Vector2());
    fly(() => ({ x: c.x, y: c.y, D: Math.max(s.y / .62, s.x / (.62 * camera.aspect), 2500), az: 0, polar: .55 }), 1600);
  },
  /** The weather and the tide. */
  weather() { act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.sky = true; S.panel = 0; tide.refresh(Date.now() / 1000).then(() => { S.panel = 0; }); },
  /** The weather on the map, or a fair sky. */
  fair() { weather.on = !weather.on; try { localStorage.setItem('weather', weather.on ? 'on' : 'off'); } catch {} S.panel = 0; S.still = performance.now(); },
  /** A block that may be closed to cars. */
  closed(b) { act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); S.closed = b; S.panel = 0; const D = Math.min(dist(), 900); fly(() => ({ x: b.x, y: b.y, D, polar: Math.min(controls.getPolarAngle(), 1.05) })); },
  /** Down to where every home carries its price. */
  houses(hood) { act.clear(); fly(() => ({ x: hood.x, y: hood.y, D: 1000, polar: .75 })); },
  clear() { act.street(null); S.selected = S.group = null; S.follow = S.ride = false; if (S.only) act.only(null); sheet.close(); $('sheet').classList.remove('tall'); aim(); },
};
function toast(s) { const t = $('toast'); t.textContent = s; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => t.hidden = true, 4500); }

// --- trains --------------------------------------------------------------------------
function sync(now) {
  const status = live.status(now), was = S.live; S.live = status.ok && !week.on;
  const rails = week.on ? new Set() : live.railroads(now), changed = was !== S.live || [...rails].join() !== [...S.rails].join(), runs = [...S.live ? live.runs(now) : [], ...rails.size ? live.railRuns(now) : [], ...timetable.runs(now, now, S.live, rails)], keep = new Set(); S.rails = rails;
  for (const run of runs) {
    keep.add(run.key); let t = S.trains.get(run.key);
    if (!t) S.trains.set(run.key, t = { key: run.key, run, d: undefined, pos: {}, info: {} });
    if (t.run.pattern !== run.pattern) t.d = undefined; t.run = run;
  }
  for (const [k, t] of S.trains) if (!keep.has(k)) { S.trains.delete(k); if (S.selected === t) { act.clear(); if (!changed) toast(`The ${bullet(t.run.route).letter} train to ${t.run.head} has finished its trip.`); } }
  S.list = [...S.trains.values()];
  const b = $('status'); b.className = 'plain ' + (week.on ? 'sim' : S.live ? 'live' : 'plan'); b.lastElementChild.textContent = week.on ? 'Typical week' : S.live ? innerWidth < 440 ? 'Live' : `Live · ${Math.round(status.age)} s ago` : 'Timetable';
  $('clock').textContent = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).format(now * 1000);
  $('source').textContent = week.on ? 'You’re watching a typical week without holidays, following the MTA’s published timetable.' : !S.live ? 'Live data isn’t available here right now, so trains are moving to the MTA’s published timetable. Delays and changes won’t show.'
    : `${S.list.filter(t => !isRail(t.run.route)).length} subway trains from the MTA’s live feeds, checked every 20 seconds. ${rails.size ? `${S.list.filter(t => t.run.feedTime && isRail(t.run.route)).length} trains of ${RAILROADS.filter(([k]) => rails.has(k)).map(([, n]) => n === 'LIRR' ? 'the LIRR' : n).join(' and ')} are live too; the other railroads` : 'The railroads (Metro-North, LIRR, PATH, NJ Transit and Amtrak)'} follow their timetables.` + (status.missing.length ? ` No live data at the moment for: ${status.missing.join(', ')}.` : '');
  $('railnews').textContent = rails.size ? `Trains of ${RAILROADS.filter(([k]) => rails.has(k)).map(([, n]) => n === 'LIRR' ? 'the LIRR' : n).join(' and ')} are live, from the MTA’s feeds: we place each one by its latest times at the stations, so between stations its position is worked out. The other railroads follow their published timetables, and delays won’t show there.` : 'These trains follow their published timetables, so delays won’t show.';
}
function move(now, dt) {
  for (const t of S.list) {
    if (t.rest > 0) { t.slept = (t.slept || 0) + dt; continue; }   // out of sight, see Trains.update()
    const i = locate(t.run, now), p = t.run.pattern; t.run.feedTime ? glide(t, i.d, dt + (t.slept || 0), isRail(p.route) ? 60 : 30) : t.d = i.d; t.slept = 0;
    i.left = Math.max(0, p.pos[i.next] + p.length / 2 - t.d); t.info = i;
  }
}
const tag = t => {
  const n = net.stations[t.run.pattern.stops[t.info.next]].name; if (n === '~edge') return ['To ' + t.run.head];
  return t.info.state === 'station' ? ['At ' + n] : [n, '· ' + distance(t.info.left)];
};
/** The button that takes you down to the street and up again, just above the layer buttons on phones. */
function way() {
  $('fold').style.bottom = above(); const b = $('down'), hide = !street.roads || !street.on && (dist() > 5000 || !$('sheet').hidden && !SIDE.matches) || week.on; if (b.hidden !== hide) b.hidden = hide; if (hide) return;
  if (b.classList.contains('up') !== street.on) { b.classList.toggle('up', street.on); b.lastElementChild.textContent = street.on ? 'Back up' : 'Street level'; }
  const key = !SIDE.matches && [...document.querySelectorAll('.top .scale')].find(e => e.offsetWidth); b.style.bottom = key ? innerHeight - key.getBoundingClientRect().top + 8 + 'px' : above();   // over the colour key, if one shows
}
/** Just over the layer buttons, where they are at the bottom; the style sheet knows the place without them. */
const above = () => { const l = $('layers').getBoundingClientRect(); return l.width && l.top > innerHeight / 2 ? innerHeight - l.top + 10 + 'px' : ''; };
/** Phones can fold the layer buttons away. */
function fold(on) { document.body.classList.toggle('folded', on); const b = $('fold'); b.setAttribute('aria-expanded', String(!on)); b.setAttribute('aria-label', on ? 'Show the layer buttons' : 'Hide the layer buttons'); b.style.bottom = on ? '' : above(); S.panel = 0; S.still = performance.now(); }
function panel(now) {
  { const w = weather.asleep || week.on ? null : weather.trial || weather.found, b = $('weather'); if (b.hidden !== !w) b.hidden = !w; if (w) { const t = degrees(w), s = sayWeather({ text: '', ...w }), k = t + s; if (b.title !== k) { b.title = k; b.setAttribute('aria-label', `Weather: ${s} ${t}`); b.firstChild.textContent = t || s; b.lastChild.textContent = t ? s : ''; } } else if (S.sky) act.clear(); }
  if (S.sky) sheet.weather(weather, tide, now);
  else if (S.closed) S.closed.open ? sheet.openStreet(S.closed, openStreets.at(S.closed, S.hour, S.date)) : sheet.closed(S.closed);
  else if (S.plane) sheet.plane(S.plane, S);
  else if (S.airport) sheet.airport(S.airport, planes, S.hour * 3600);
  else if (S.walker) sheet.person(S.walker, S.person, S.follow);
  else if (S.selected) sheet.train(S.selected, now, S);
  else if (S.street) sheet.street(S.street, S.hour);
  else if (S.dock) S.dock.gate ? sheet.gate(S.dock, S.hour) : sheet.dock(S.dock, docks, S.hour);
  else if (S.site) sheet.site(S.site, S.firm, firms);
  else if (S.employer) sheet.employer(S.employer);
  else if (S.employers) sheet.employers(S.employers, employers);
  else if (S.home) sheet.home(S.home, people.find(S.home.x, S.home.y)?.hood, people, homes, schools);
  else if (S.district) sheet.district(S.district, schools);
  else if (S.school) S.school.kind === 'public' ? sheet.publicSchool(S.school, schools) : sheet.school(S.school, schools);
  else if (S.area) people.homes ? sheet.prices(S.area.hood, people, homes) : people.votes ? sheet.votes(S.area, people) : sheet.area(S.area, people);
  else if (S.group) sheet.station(S.group, [...S.live ? live.all(now) : [], ...S.rails.size ? live.railAll(now) : [], ...timetable.runs(now, now + 3600, S.live, S.rails)], now);
  else if (S.only) sheet.line(S.only, S.list, now);
  way();
  if (week.on) {
    const about = n => (n >= 10000 ? Math.round(n / 1000) * 1000 : Math.round(n / 100) * 100).toLocaleString('en-US'), aboard = sheet.total(S.list, now), entering = sheet.riders?.week[Math.floor(hourOfWeek(now)) % 168];
    week.note.textContent = `${S.list.length} trains running` + (aboard ? `, about ${about(aboard)} riders aboard (estimate)` : '') + '.' + (entering ? ` ${about(entering)} people enter stations this hour.` : '') + showing().map(f => ` About ${about(f.everyone(S.hour))} ${f === flows.cars ? 'vehicles are on the move' : f === flows.feet ? 'people are out walking' : 'people are riding bikes'} (estimate).`).join('');
  }
  aim();
}

// --- frame -----------------------------------------------------------------------------
let lens = 40, sharp = 0, whole = 0, turn = 0, late = 0;
/** On a slow device the detail follows the time each picture takes, down and up again: see pace.js. Only pictures of the realistic look count, while the map moves and nothing is loading. */
/** Phones: shapes nobody has looked at yet go to the graphics card a few at a time, so that their lists do not wait on the page (sooner.js). */
const sooner = small ? new Sooner(scene) : null;
const pace = new Pace(step => { if (whole) pixels(Math.max(Math.min(whole, .75), whole * step.pixels)); city.spare(Math.min(step.share, careful.level ? .5 : 1)); S.still = performance.now(); },
  () => { S.look = 'plain'; document.querySelector('[name=look][value=plain]').checked = true; toast('Switched to the plain look, because the realistic one runs slowly here. You can change it back under the i button.'); });
const moving = ms => !!(S.fly || S.ride || fingers.active || keys.active || week.on && week.playing || ms - S.still < 1500) && S.look === 'real' && city.earth.amount >= .9 && !params.has('look') && !city.earth.waiting && city.inbox.length < 8 && !document.hidden;
const pixels = v => { sharp = v; renderer.setPixelRatio(v); renderer.setSize(innerWidth, innerHeight, false); };
let last = performance.now(), drawn = 0, ticked = -1, lightAt = -1e9, hourAt = 0, hourSet = 0;
/** Behind the loading screen nobody sees the pictures. They are drawn all the same, since programs and shapes get to the graphics card with them, but until the drawn buildings stand the building of the city gets twice the time that each has taken. */
let covered = true, uncover, rest = 0, gate = null, aheadAt = 0, shown = 0; const SLOW = 150, uncovered = new Promise(ok => uncover = ok);   // uncovered: what the first picture does not need waits for this
const drive = ms => { if (!covered) return frame(ms); gate?.(); const from = performance.now(); if (from < rest && !city.drawn) { if (rest > 1e8 && from > aheadAt) { ready.ahead(); aheadAt = performance.now() + 400; } return; } frame(ms); shown++; const now = performance.now(); rest = now + (now - from > SLOW && !small ? 1e9 : 6 * (now - from)); };   // where a picture takes that long, without a graphics card for instance, it takes the processors from the workers: none then until the drawn buildings stand
function frame(ms, force) {
  if (!force && !covered) pace.beat(ms, moving(ms) && !finer?.on);
  const D = dist(), busy = S.fly || S.ride || fingers.active || keys.active || week.on && week.playing || ms - S.still < 1500; if (!force && !busy && ms - drawn < (D < (small ? 1500 : 4000) ? 30 : small && D > 4000 ? 90 : 60)) return; if (!force) ready.collect();   // first of all, see there
  const dt = Math.max(0, Math.min(.25, (ms - last) / 1000)); last = drawn = ms; week.step(dt); const now = clockNow(), sec = Math.floor(now);
  if (sec !== ticked) { ticked = sec; S.date = dayOf(now); sync(now); if (!week.on) { hourAt = hourOfWeek(now); hourSet = now; } } if (weather.step(force ? 9 : dt, !week.on, force)) lightAt = -1e9; if (Math.abs(now - lightAt) > 60) { lightAt = now; daylight(now); }
  S.hour = week.on ? week.at / 3600 : hourAt + (now - hourSet) / 3600; if (openStreets.on && openStreets.update(S.hour, S.date)) S.still = performance.now();
  move(now, dt);
  S.walker?.step(calm ? 0 : dt);
  const t = S.selected, lead = t || S.plane || S.walker, before = lead && { ...lead.pos };
  trains.real = city.earth.on && city.earth.amount > .5 && !city.earth.quiet && !city.earth.hush; trains.solid = !!hills && !hills.flat; trains.update(S.list, camera, S.only, D, city.cover, S.selected, force);
  if (planes?.object.visible) { planes.real(city.earth.amount > .5 && !painted(), camera, renderer.domElement.height); planes.update(S.hour * 3600, camera, D, S.night, S.plane, city.cover); if (S.plane && !S.plane.pos.on) { const a = S.plane.about; act.clear(); toast(a.arriving ? `The plane from ${a.city} is done for now.` : `The plane to ${a.city} has left the map.`); } }
  if (keys.held.size) S.fly = null;
  if (S.fly) stepFly(dt);
  else {
    if (lead && S.follow && before?.x !== undefined) {
      const d = new THREE.Vector3(lead.pos.x - controls.target.x, (t ? eye(t.pos) : lead.pos.y) - controls.target.y, lead.pos.z - controls.target.z);
      controls.target.add(d); camera.position.add(d);
      if (S.ride) {
        const s = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target)); let turn = (behind(lead) - s.theta) % (2 * Math.PI);
        if (turn > Math.PI) turn -= 2 * Math.PI; if (turn < -Math.PI) turn += 2 * Math.PI;
        s.theta += turn * Math.min(1, dt * 1.6); camera.position.setFromSpherical(s).add(controls.target);
      }
    } else if (!S.follow) { const d = ((street.ground + 2.1) * (1 - THREE.MathUtils.smoothstep(D, 25, 140)) - controls.target.y) * (force ? 1 : .1); if (Math.abs(d) > .001) { controls.target.y += d; camera.position.y += d; } }   // down in the street, look at what is at eye level
    controls.maxPolarAngle = 1.535 - .175 * THREE.MathUtils.smoothstep(D, 60, 260) + 1.1 * (1 - THREE.MathUtils.smoothstep(D, 22, LOW));   // close to the ground the view may be level, and in the street it may go up the walls
    if (fingers.active) { if (fingers.step(S.follow) && S.ride) { S.ride = false; S.panel = 0; } } else controls.update();
    const low = keys.low = street.on, by = keys.step(dt); if (street.step(dt, !S.follow)) S.still = ms; if (low !== street.on) { S.panel = 0; aside(street.on); }
    if (by) { S.still = ms; if (by.moved && S.follow) { S.follow = S.ride = false; S.panel = 0; } else if (by.turned && S.ride) { S.ride = false; S.panel = 0; } }
  }
  if (camera.position.y < 1.7) camera.position.y = 1.7;
  street.come(force ? 9 : dt, !S.follow); camera.updateMatrixWorld();
  camera.fov = lens + 20 * (1 - THREE.MathUtils.smoothstep(D, 18, LOW));   // someone in the street sees more to both sides
  { const [w, h] = S.screen, x = S.lens[0], y = S.lens[1] - (h > w ? h * .13 * (1 - THREE.MathUtils.smoothstep(D, 18, LOW)) : 0); if (x || y) camera.setViewOffset(w, h, x, y, w, h); else camera.clearViewOffset(); }   // an upright phone in the street shows less of the asphalt and more of the houses, which stay upright too
  camera.near = D < 90 ? Math.max(.4, D / 60) : Math.max(1.5, D / 60); const horizon = !city.farCity ? 0 : 36000 * THREE.MathUtils.smoothstep(camera.position.y, 60, 400) * city.earth.amount; camera.far = Math.max(16000 + horizon, D * 7); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  shine(D, ms, force ? 9 : dt); { const k = city.earth.amount, far = Math.max(13000, D * 5.5), near = Math.max(2500, D * 1.7); scene.fog.near = shared.uHazeNear.value = near + (Math.max(9000 + D * 1.1 + horizon * .5, D * 1.7) - near) * k; scene.fog.far = shared.uHazeFar.value = far + (camera.far * .97 - far) * k; shared.uLineHaze.value = [near, near + (far - near) * .75, .72 * k]; }   // in the realistic look this only hides the end of the world: the air in front of far houses is aired() in light.js
  const close = city.shadow.visible = D < 6800; sun.shadow.intensity = 1 - THREE.MathUtils.smoothstep(D, 5600, 6800); tracks.piers.visible = D < 5000;   // the sun keeps casting: without it, three.js makes every drawing program a second time
  if (close) {
    shadows.aim(S.sun, camera, controls.target, D); city.shadow.position.set(controls.target.x, .02, controls.target.z); city.shadow.scale.setScalar(Math.max(1, D / 3300));
  } sun.position.copy(S.sun).multiplyScalar(2200);
  if (D > 170 || street.eye) S.blocked = false; else if (force || !(ms < S.peek)) { S.peek = ms + 180; const x = controls.target.x, y = -controls.target.z; S.own = city.own(camera.position, x, y); S.blocked = city.hidden(camera.position, x, y, 0, Math.max(S.own, D * Math.sin(controls.getPolarAngle()) - 45), true); }   // a wall right in front of the camera; one farther off stays, as in any city seen from the air, and so do the house that one looks at and the famous ones
  tracks.sink(city.earth.amount, city.lanes.object.visible && D < 1500, D);
  // Buildings keep their real height. What stands in front of the thing being looked at turns see-through instead.
  const auto = S.tall === 'auto', still = calm || force, ease = (now, goal) => { const v = now + (goal - now) * (still ? 1 : Math.min(1, dt * 3.5)); return Math.abs(goal - v) < .003 ? goal : v; }, one = S.walker || S.selected || S.group || S.closed || S.plane?.pos.up === 0;
  city.squash = S.squash = ease(S.squash, auto ? 1 : +S.tall); S.solid = ease(S.solid, !auto ? 1 : one || showing().length || firms?.on ? .25 : painted() ? .75 : S.blocked ? .08 : 1);
  const clear = S.own ? Math.max(2, (D * Math.sin(controls.getPolarAngle()) - S.own - 2) / 1.25) : D * .96; city.blocked = S.blocked && clear * .94; city.see(S.solid, S.blocked && !one ? clear : one && !showing().length ? D * 1.05 : D * 3, S.blocked && !one ? .17 : 0); city.shadow.material.opacity = S.dark * (S.blocked ? 1 : .35 + .65 * S.solid) * sun.shadow.intensity;
  if (ms - (S.city || 0) > 350 || force) { S.city = ms; surround(D); }
  for (const f of showing()) f.update(controls.target.x, -controls.target.z, D, S.hour, calm ? 0 : dt);
  S.walker?.draw(camera);
  if (!S.told && D < 1000 && showing().length && $('toast').hidden) { S.told = true; crowd().catch(() => {}); if (!S.walker) toast(`${touch ? 'Tap' : 'Click'} anyone to see who they might be.`); }
  if (flows.bikes?.on) docks.update(D, S.hour, S.night, S.dock); if (flows.cars?.on) gates.update(D, S.night, S.dock);
  const again = ready.dim && late++ % 8 === 7;   // while the map opens, more things throw shadows from moment to moment
  if (close && (force || again || !(D > 1500) && shadows.lost || turn++ % (city.share < 1 ? 6 : small ? 3 : 2) === 0)) shadows.next(force || again, D > 1500, city.near.children.length + city.icons.children.length * 1e4 + city.casts.children.length * 1e8 + city.scale); shadows.before ||= (f, step, way, falls, few) => { city.shade(f, step, way, falls); city.bridges.shaded(); tracks.shade(f); ready.shade(few, city.near.children, city.icons.children, city.casts.children, tracks.piers.children, city.bridges.casters || []); };   // shadows are costly, and nobody sees them lag a frame
  const ground = painted() && painter(); if (ground) { ground.update(D, S.night); if (S.keyed !== S.night) { S.keyed = S.night; legend(); } }
  if (firms?.on) firms.update(D, S.night);
  if (employers?.on && (force || ms - (S.roofs || 0) > 200)) { S.roofs = ms; employers.raise(controls.target.x, -controls.target.z, D, city); }
  realism(ms, dt, D, force);
  if (weather.draw(camera, D, painted() ? 0 : city.earth.amount, ms / 1000)) S.still = Math.max(S.still, ms - 1300);
  night?.update(camera, city.bridges?.level, city.bridges?.items);
  { const lx = controls.target.x - camera.position.x, lz = controls.target.z - camera.position.z, l = Math.hypot(lx, lz) || 1, go = D < 130 ? 190 : D < 350 ? 380 : 0; openSky.update(city, controls.target.x + lx / l * go, controls.target.z + lz / l * go, D, city.earth.amount * (.45 + .55 * S.day), camera, city.earth.sky.material.uniforms, ms, force); }
  city.boats.update(S.hour * 3600, city.wind.value, camera, D, city.earth.amount > .5 && !city.earth.quiet);
  city.water.update(camera, controls.target, D, city.wind.value, sun.color.clone().multiplyScalar(sun.intensity), sky.color.clone().multiplyScalar(sky.intensity), force, sun.shadow.needsUpdate);
  mirror?.update(city, openSky, camera, D, city.earth.quiet ? 0 : city.earth.amount, sun.color.clone().multiplyScalar(sun.intensity), sky.color.clone().multiplyScalar(sky.intensity), ms, dt, force, pace.step > 0, sun.shadow.needsUpdate);
  city.shore.update(camera, D, city.earth.amount > .5 && !city.earth.quiet, city.earth.amount * 2 - 1);
  if (hills) hills.off = !LADDER[pace.step].hills || careful.level > 0;   // the first thing a slow computer gives up after pixels, see pace.js
  if (hills) hills.forced = !!force; const wide = hills ? hills.look(camera, controls.target.x, -controls.target.z, D, street.aloft) : camera; city.cull(wide, controls.target.x, -controls.target.z, D); tracks.cull(wide, D, city.cover); if (!force) ready.hold(sun.shadow.needsUpdate); cuts.lids(!hills || hills.flat); if (sooner && !force) sooner.work(renderer, camera, ms); shared.uLevel.value = !hills || hills.flat ? 1 : 0; shared.uRun.value = performance.now() / 1000 % 3600; finer?.before(camera, S.look === 'real' && city.earth.amount >= .9 && !city.earth.quiet && !painted() && !careful.level && !(week.on && week.playing), ms, force, D); shadows.rest(finer?.on ? finer.count : 0); try { if (hills) hills.draw(camera); else { finer?.mark(true); renderer.render(scene, camera); } } finally { finer?.after(camera); ready.release(); } if (ready.queue) S.still = Math.max(S.still, ms - 1300);
  const s = $('sheet'), streets = [], unseen = n => { if (force || !(ms < n.due)) { n.due = ms + 150 + Math.abs(n.x) % 100; n.behind = city.hidden(camera.position, n.x, n.y); } return n.behind; };   // looked up now and then, a few names a frame
  if (D < 2600) for (const c of city.cells.values()) if (city.apart(c, controls.target.x, -controls.target.z) < D * 1.1 + 200) for (const n of c.names) if (Math.hypot(n.x - controls.target.x, n.y + controls.target.z) < D * 1.1 && (S.solid < .98 || !unseen(n))) { if (n.up === undefined && city.bridges.great) n.up = city.bridges.carries(n); streets.push(n); }
  streets.sort((a, b) => b.major - a.major);
  const low = street.on, by = (x, y) => Math.hypot(x - controls.target.x, y + controls.target.z) < 350;   // down in the street, only what is near
  labels.draw({ patient: !force, camera, dist: D, trains: low ? S.list.filter(v => v === t || !v.pos.deep && by(v.pos.x, -v.pos.z)) : S.list, groups: low ? net.groups.filter(g => g === S.group || by(g.x, g.y)) : net.groups, streets, landmarks: low ? [] : city.landmarks, towns: city.towns, counties: city.counties, tall: city.scale, selected: t, planes: planes?.object.visible ? planes : null, plane: S.plane, focusGroup: S.group, only: S.only, night: S.night, photo: city.earth.amount > .5, tag,
    blocks: S.blocks, places: painted() && (D > 2200 || painter().measure.spot) && D < 150000 && !S.selected ? S.places : [], homes: people?.on && people.homes && D < 1700 && !S.selected ? homes.tags(controls.target.x, -controls.target.z, D) : [], home: S.home, exams: painted() === 'schools' && D < 90000 && !S.selected ? S.exams : [], employers: employers?.on && !S.selected && !S.only ? employers.pins : [], employer: S.employer, squash: city.squash, top: SIDE.matches ? 0 : $('bar').offsetHeight + (week.on ? $('week').offsetHeight : 0), bottom: s.hidden || SIDE.matches ? 0 : s.offsetHeight });
  if (ms - (S.panel || 0) > (week.on ? 250 : 1000) || !S.panel) { S.panel = ms; panel(now); }
  if (week.on) week.draw();
  street.back();
}
/** The realistic look gives way to layers that colour the ground, and stays in the background behind street colours. */
function realism(ms, dt, D, force) {
  const e = city.earth; e.on = S.look === 'real'; e.hush = !!painted(); e.quiet = showing().length > 0; if (e.on && !e.started) e.start().catch(err => { console.warn('Photos did not load', err); });
  if (force || ms - (S.earth || 0) > 180) { S.earth = ms; const v = camera.position.clone().sub(controls.target), lean = D < 26000 ? .22 : 0; e.want(controls.target.x - v.x * lean, -controls.target.z + v.z * lean, D, camera); }
  city.signs.update(controls.target.x, -controls.target.z, D, (S.solid > .98 || S.blocked) && S.squash > .98 && !painted() && !city.modest, force); city.signs.letters.send(renderer); if (city.signs.changed) { city.signs.changed = false; S.still = Math.max(S.still, ms - 1300); }
  careful.note(street.on ? 'Street level' : D > 2000 ? 'from above' : 'close', ms); if (e.step(dt, force)) S.still = Math.max(S.still, ms - 1300); const real = e.amount > .5, fine = real && !e.quiet && !painted() && !city.modest; if (tracks.update(camera, real && !e.quiet && !painted(), force ? 60 : 2)) S.still = Math.max(S.still, ms - 1300); if (cuts.update(camera, real)) S.still = Math.max(S.still, ms - 1300); roadside?.update(camera, real, city.bridges.roads, city.bridges.dip); if (stairs) { stairs.update(camera, real && !e.quiet && !painted()); if (stairs.changed) { stairs.changed = false; S.still = Math.max(S.still, ms - 1300); } } city.trees.files = e.wooded; city.trees.update(controls.target.x, -controls.target.z, D, real && !e.quiet, camera, force ? 9 : dt); city.lanes.update(camera.position.x, -camera.position.z, camera.position.y, fine, Math.min(1, e.amount * 2 - 1), 2 * Math.tan(camera.fov * Math.PI / 360) / renderer.domElement.height, D);
  platformLife(city.life.moves, tracks?.viaduct); city.life.update(camera, fine, sunny() ? Math.floor(S.hour / 24) * 24 + 11 : S.hour, S.date);
  city.farCars.update(camera, real && !e.quiet && !painted(), sunny() ? 11 : S.hour, city.things.object.visible ? city.things.cars.reach : city.modest ? 40 : 0, city.life.object.visible ? city.life.moves.far : city.modest ? 40 : 0, 2 * Math.tan(camera.fov * Math.PI / 360) / renderer.domElement.height, city.share, city.cover); if (city.farCars.changed) { city.farCars.changed = false; S.still = Math.max(S.still, ms - 1300); }
  city.famous.update(camera.position.x, -camera.position.z, camera.position.y, real && !e.quiet && !painted() && S.squash > .98 && (S.solid > .98 || S.blocked), city.jobs.size > 0); if (city.famous.changed) { city.famous.changed = false; S.still = Math.max(S.still, ms - 1300); }
  const high = renderer.domElement.height; city.bridges.update(camera, 2 * Math.tan(camera.fov * Math.PI / 360) / high, high, real && !e.quiet && !painted(), ms / 1000, D, sunny() ? 11 : S.hour); if (city.bridges.changed) { city.bridges.changed = false; S.still = Math.max(S.still, ms - 1300); }
  city.places.update(camera, real && !e.quiet && !painted(), D, calm ? 0 : ms); city.grounds?.update(camera, real && !e.quiet && !painted(), D, calm ? 0 : ms); if (real) city.plazas?.update(camera, !e.quiet && !painted(), D, calm ? 0 : ms); else if (city.plazas) city.plazas.object.visible = false; if (city.places.changed || city.grounds?.changed || city.plazas?.changed) { city.places.changed = false; if (city.grounds) city.grounds.changed = city.plazas.changed = false; S.still = Math.max(S.still, ms - 1300); }
  city.works?.update(camera, real && !e.quiet && !painted(), D, calm ? 0 : ms / 1000); if (city.works?.changed) { city.works.changed = false; S.still = Math.max(S.still, ms - 1300); }
  city.corners.update(camera, fine, city.things.most); if (city.corners.changed) { city.corners.changed = false; S.still = Math.max(S.still, ms - 1300); }
  city.newParks?.update(real && !painted(), D); city.newPlazas?.update(real && !painted() && D < 4000, D); city.lawns.eye = camera; city.lawns.update(camera.position.x, -camera.position.z, camera.position.y, real && !e.quiet && !painted(), Math.min(1, e.amount * 2 - 1), fine); if (city.lawns.changed) { city.lawns.changed = false; S.still = Math.max(S.still, ms - 1300); }
  if (city.lanes.changed) { city.lanes.changed = false; S.still = Math.max(S.still, ms - 1300); }
  city.roadMat.visible = !real; pave(city.streetMat, real, real && !e.quiet && !painted(), D); if (!calm) city.wind.value = (ms / 1000) % 4000;
  city.countyMat.uniforms.uOpacity.value = real ? .3 * THREE.MathUtils.smoothstep(D, 1500, 4000) : .5;
}
/** Tells the city which squares are needed around here. */
function surround(D = dist()) {
  const v = camera.position.clone().sub(controls.target), lean = D < 7500 ? .3 : 0;   // the more the view leans, the more of it lies ahead
  city.update(controls.target.x - v.x * lean, -controls.target.z + v.z * lean, D < 1500 ? 2600 : D < 7500 ? D * 1.2 + 900 : 1e5, D, camera);
}
function resize() {
  const w = innerWidth, h = innerHeight, dpr = Math.min(devicePixelRatio || 1, 2, small ? Math.max(1, Math.sqrt((careful.level ? 6e5 : 1.9e6) / (w * h))) : 2); whole = dpr; sharp = Math.max(Math.min(dpr, .75), dpr * LADDER[pace.step].pixels); renderer.setPixelRatio(sharp); renderer.setSize(w, h, false);
  S.screen = [w, h]; camera.aspect = w / h; lens = w < h ? 48 : 40; aim(); if (week.on) week.size(); camera.updateProjectionMatrix(); labels.resize(w, h, dpr); S.still = performance.now();
}

/** Which layer colours the ground, if any: 'people', 'homes', 'votes' or 'schools'. */
const painted = () => schools?.on ? 'schools' : people?.on ? people.family : null;
const PAINTS = ['people', 'homes', 'votes', 'schools'], painter = (kind = painted()) => kind === 'schools' ? schools : people;
/** Show or hide the colours of one such layer. */
function paint(kind, on) {
  const p = painter(kind); p.object.visible = on; Object.assign(city.tint.uTint, { value: p.map.texture }); city.tint.uTintBox.value.copy(p.window); city.tint.uTintOn.value = on ? 1 : 0; for (const k of PAINTS) $(k + '-scale').hidden = !on || k !== kind; S.keyed = null; S.panel = 0; S.still = performance.now();
  top(kind, on); if (!on) { if (S.area || S.home || S.district || S.school) act.clear(); const f = S.from; S.from = null; if (f && Math.abs(dist() - 15000) < 2500 && Math.hypot(controls.target.x - f.x, controls.target.z + f.y) < 3000) fly(() => f, 1500); return; } legend();   // back to where the layer lifted the view from
  if (dist() < 9000 && kind === 'people' && !S.back && !S.selected && !S.group && !S.street && !S.dock) { const p = controls.target; S.from = { x: p.x, y: -p.z, D: dist(), az: controls.getAzimuthalAngle(), polar: controls.getPolarAngle() }; fly(() => ({ x: p.x, y: -p.z, D: 15000, az: 0, polar: .5 }), 1500); }
}
/** Show or hide the company circles. */
function business(on) { firms.object.visible = on; $('firms-scale').hidden = !on; S.panel = 0; S.still = performance.now(); top('firms', on); if (!on && S.site) act.clear(); if (on) key(); }
/** Show or hide the pins on big employers. */
function hiring(on) { employers.on = on; $('employers-scale').hidden = !on; S.panel = 0; S.still = performance.now(); top('employers', on); if (!on && (S.employer || S.employers)) act.clear(); }
/** What the circles stand for. */
function key() { const box = $('firms-scale'); box.querySelector('b').textContent = `Circle size: ${firms.size.title.toLowerCase()}`; box.querySelector('.ends2').textContent = `${firms.trade === null ? 'All industries' : firms.industries[firms.trade]}, ${firms.count.toLocaleString('en-US')}`; }
/** Open the list of choices for a layer: groups of [heading, [[label, chosen, action]…]]. */
function choices(title, groups) {
  $('pick').querySelector('h2').textContent = title;
  $('topics').replaceChildren(...groups.flatMap(([g, list]) => {
    const h = document.createElement('h3'), row = document.createElement('div'); h.textContent = g; row.className = 'choices';
    row.append(...list.map(([label, chosen, go]) => { const b = document.createElement('button'); b.className = 'pill'; b.textContent = label; b.setAttribute('aria-pressed', String(chosen)); b.onclick = () => { $('pick').close(); go(); S.panel = 0; S.still = performance.now(); }; return b; })); return [h, row];
  })); $('pick').showModal(); $('pick').focus(); $('pick').scrollTop = 0;
}
/** The colour key for the chosen figure, and the names to write on the map. */
function legend() {
  const p = painter(), m = p.measure, [a, b, c] = p.ramp(S.night), box = $(painted() + '-scale'); box.querySelector('b').textContent = m.title; box.querySelector('i').style.background = `linear-gradient(90deg, ${a}, ${b}, ${c})`;
  box.querySelector('.ends2').replaceChildren(...[p.lo, (p.lo + p.hi) / 2, p.hi].map((v, i) => { const s = document.createElement('span'); s.textContent = m.unit === 'lead' && i === 1 ? '' : say(m, m.unit === 'usd' ? Math.round(v / 10) * 10 : v, true) + (i === 2 && m.unit !== 'lead' && !/\+$|^100%/.test(say(m, v, true)) ? '+' : ''); return s; }));
  S.places = m.spot ? p.tags(v => say(m, v, true)) : p.hoods.filter(h => (h.values?.[p.at] ?? null) !== null && !(h.layer === 1 && m.key !== 'graduate'))   // upper grades are painted under lower ones
    .sort((a, b) => b.pop - a.pop).map(h => ({ name: p === schools ? h.name : h.name.split('-')[0].trim(), value: say(m, h.values[p.at], true), x: h.x, y: h.y }));
  if (p === schools) S.exams = p.exams(v => say(m, v, true));
}
/** Which layer's colour key a phone shows: the one switched on last. */
function top(kind, on) {
  const lit = k => PAINTS.includes(k) ? painted() === k : k === 'firms' ? firms?.on : k === 'employers' ? employers?.on : flows[k]?.on; S.key = on ? kind : S.key !== kind && lit(S.key) ? S.key : Object.keys(LAYERS).find(lit);
  for (const k in LAYERS) $(k).parentNode.classList.toggle('top', k === S.key);
}

/** The planes, loaded once the trains are running. */
async function flights() {
  const lost = e => console.warn('The airports did not load', e);
  try {
    while (covered) await new Promise(ok => setTimeout(ok, 150));   // the city first: planes are small, and making them holds the page for a moment
    const [raw, v] = await Promise.all([fetch('data/planes.json').then(r => { if (!r.ok) throw new Error('planes'); return r.json(); }), small ? null : city.harbours.then(w => w.file).catch(lost)]), p = new Planes(raw); await breath();
    if (v) { for (const [code, f] of Object.entries(v.fields)) p.settle(code, f); p.park(); } await breath(); planes = await p.prepare(hourOfWeek(clockNow()) * 3600); scene.add(planes.object); ready.minor.add(planes.object); if (v) planes.dress(v.fields).then(() => { S.still = performance.now(); }).catch(lost);
    $('planes').setAttribute('aria-pressed', 'true'); S.still = performance.now();
  } catch (e) { console.warn('Planes did not load', e); $('planes').setAttribute('aria-pressed', 'false'); }
}

/** The invented people, loaded the first time someone is close enough to tap. */
let meeting = null;
const crowd = () => meeting ||= Promise.all(['persons', 'places', 'tourists'].map(f => fetch(`data/${f}.json`).then(r => { if (!r.ok) throw new Error(f); return r.json(); }))).then(v => { persons = new Persons(v[0], v[1], new Tourists(v[2])); }).catch(e => { meeting = null; throw e; });
/** The walker, cyclist or driver under a tap, if any is close enough to make out. */
function someone(px, py) {
  if (dist() > 1000) return null; const v = new THREE.Vector3(), toScreen = (x, h, y) => { v.set(x, h + (hills?.lift(x, y) || 0), -y).project(camera); return v.z > 1 ? null : [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; };
  let best = null, reach = touch ? 20 : 12; for (const f of showing()) { const hit = f.tapped(px, py, reach, camera, toScreen); if (hit) { best = hit; reach = hit.gap; } } return best;
}

/** Show the person, dock, street or neighborhood under a tap. */
function tapStreet(px, py) {
  const hit = someone(px, py); if (hit) return act.person(hit);
  const ray = new THREE.Raycaster(), at = new THREE.Vector3(); ray.setFromCamera(new THREE.Vector2(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2), camera); const seen = ray.ray.clone(); hills?.bend(ray.ray);
  if (!ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), at)) return;
  const reach = Math.max(15, camera.position.distanceTo(at) * .025), shut = closures.on && (closures.nearest(at.x, -at.z, reach) || openStreets.nearest(at.x, -at.z, reach)); if (shut) return act.closed(shut); const d = flows.bikes?.on && dist() < 6500 && docks.nearest(at.x, -at.z, reach * .8); if (d) return act.dock(d);
  const gate = flows.cars?.on && gates.nearest(at.x, -at.z, reach * .8); if (gate) return act.dock(gate);
  const site = firms?.on && dist() < 9000 && firms.nearest(at.x, -at.z, reach * .4); if (site) return act.site(site);
  let best = null, gap = Infinity;
  for (const f of showing()) { const s = f.nearest(at.x, -at.z, reach), g = f.gap - (f === flows[S.top] ? 6 : 0); if (s && g < gap) { gap = g; best = { ...s, flow: f }; } }
  if (best) return act.street(best);
  if (firms?.on && !painted() && dist() >= 9000) return toast('Zoom in to tap a company.');
  const homely = people?.on && people.homes; if (homely && dist() < 3000) {
    ray.ray.copy(seen); const p = touched(ray, city, hills) || at, lot = homes.nearest(p.x, -p.z, 38); if (lot) return act.home(lot);
  }
  const school = schools?.on && schools.nearest(at.x, -at.z, reach * .4); if (school) return act.school(school, dist() > 3000);
  if (schools?.on) { const spot = { x: at.x, y: -at.z }, list = schools.over(spot.x, spot.y); return list.length ? act.district(list, spot) : null; }
  const a = people?.on && people.find(at.x, -at.z); if (!a) return; if (people.votes) return a.hood.values?.[people.at] != null ? act.area(a, dist() > 9000) : toast(a.hood.outer ? 'Election results cover the five boroughs of New York City only.' : 'Nobody votes here: election results are shown where people live.'); if (homely) return a.hood.values?.[people.at] != null ? act.area(a, dist() > 3000) : toast(`We don’t have home prices for ${a.hood.name}.`); if (a.hood.mix) return act.area(a);
  toast(a.hood.kind === 'beyond' ? `${a.hood.name} is outside the Census Bureau’s New York metro area, so it only has home prices.` : a.hood.kind === 'withheld' ? `The Census Bureau hasn’t published recent survey figures for ${a.hood.name}.` : a.hood.kind === 'park' ? `${a.hood.name} is a park, so it has no figures.` : `${a.hood.name} isn’t a residential area, so it has no figures here.`);
}
/** A name as short and plain as the signs have it, so that "42nd Street", "Times Square" and "St. George" are found the way people write them. */
const SIGNS = { street: 'st', streets: 'st', sts: 'st', avenue: 'av', avenues: 'av', avs: 'av', ave: 'av', square: 'sq', heights: 'hts', center: 'ctr', centre: 'ctr', boulevard: 'blvd', parkway: 'pkwy', highway: 'hwy', road: 'rd', place: 'pl', turnpike: 'tpke', washington: 'wash', saint: 'st', mount: 'mt', junction: 'jct', drive: 'dr', lane: 'ln', fort: 'ft', first: '1', second: '2', third: '3', fourth: '4', fifth: '5', sixth: '6', seventh: '7', eighth: '8', ninth: '9', tenth: '10' };
const words = t => t.toLowerCase().replace(/[.'’]/g, '').replace(/[^a-z0-9&]+/g, ' ').trim(), plainly = t => words(t).replace(/\b(\d+)(st|nd|rd|th)\b/g, '$1').replace(/\b(e|w)(?:a|e)st (?=\d)/g, '$1 ').replace(/\b[a-z]+\b/g, w => SIGNS[w] || w);
/** Stations by what somebody types, best first. The last word may be unfinished ("times squ"). */
function stationsBy(typed) {
  const raw = words(typed), last = raw.split(' ').pop(), whole = last.length > 1 && Object.keys(SIGNS).find(k => k.startsWith(last)), all = [...new Set([raw, plainly(typed), ...whole ? [plainly(raw.slice(0, raw.length - last.length) + whole)] : []])].filter(Boolean);
  const good = g => { g.plainly ??= [words(g.name), plainly(g.name)].map(n => ` ${n} `); let best = 0; for (const s of all) for (const n of g.plainly) if (n.includes(s)) best = Math.max(best, 1 + 4 * n.startsWith(' ' + s) + 2 * n.includes(' ' + s) + n.includes(` ${s} `)); return best; };
  return net.groups.map(g => [good(g), g]).filter(v => v[0]).sort((a, b) => b[0] - a[0] || b[1].routes.length - a[1].routes.length).map(v => v[1]);
}
const inCity = () => Math.hypot(controls.target.x - 1500, controls.target.z + 1000) < 32000;   // roughly the five boroughs
const waiting = {}, LAYERS = { feet: { style: FEET, files: ['walk'], name: 'Foot traffic' }, bikes: { style: BIKES, files: ['bike', 'docks'], name: 'Bikes' }, cars: { style: CARS, files: ['cars', 'gates'], name: 'Cars' }, people: { files: ['people', 'people_metro'], name: 'Census figures' }, firms: { files: ['firms'], name: 'Businesses' }, homes: { files: ['people', 'people_metro', 'homes'], name: 'Home prices' }, votes: { files: ['people', 'people_metro', 'votes'], name: 'Election results' }, schools: { files: ['schools', 'public_schools'], name: 'Schools' }, employers: { files: ['employers'], name: 'Big employers' } };
const learn = (raw, open) => { if (!schools) { schools = new Schools(raw, open, renderer); scene.add(schools.object); } };
/** Switch a layer on or off. */
async function layer(kind, on, back) { doze(kind); await switched(kind, on, back); doze(kind); }
const idle = {}, lit = kind => $(kind).getAttribute('aria-pressed') === 'true', doze = kind => { clearTimeout(idle[kind]); if (small && !lit(kind)) idle[kind] = setTimeout(drop, 20000, kind); };
/** Phones let go of a layer that has been off for a while; the next time it comes from the browser's cache. Those that only wait until the visitor is back up from the street stay: to read them again would take more than it saves. */
function drop(kind) {
  const rid = o => { scene.remove(o); o.traverse(q => { q.geometry?.dispose(); for (const m of [q.material].flat()) m?.dispose(); }); }, f = flows[kind], off = p => { if (city.tint.uTint.value === p.map.texture) city.tint.uTint.value = null; p.map.dispose(); p.flat.children[0].material.dispose(); rid(p.object); };
  const wanted = k => lit(k) || S.waiting?.includes(k); if (wanted(kind)) return; if (f) { rid(f.object); f.uniforms.uShapes.value.dispose(); delete flows[kind]; if (kind === 'bikes') docks = null; if (kind === 'cars') gates = null; }
  if (kind === 'firms' && firms) { S.sorted = [firms.size.key, firms.trade]; rid(firms.object); firms = null; }
  if (people && !wanted('people') && !wanted('homes') && !wanted('votes')) { off(people); people = homes = null; } if (schools && !wanted('schools') && !wanted('homes')) { off(schools); schools = null; }
}
/** The same, loading it the first time. `back`: it was on before, and nothing needs to be said or moved. */
async function switched(kind, on, back) {
  const b = $(kind), get = f => fetch(f).then(r => { if (!r.ok) throw new Error(f); return r.json(); }).catch(e => { e.missing = f; throw e; }); b.setAttribute('aria-pressed', String(on)); S.still = performance.now();
  if (on && !(kind === 'homes' ? homes && people : kind === 'votes' ? people?.ballot >= 0 : kind === 'people' ? people : kind === 'firms' ? firms : kind === 'schools' ? schools : kind === 'employers' ? employers : flows[kind])) {
    b.classList.add('busy');
    try {
      waiting[kind] ||= Promise.all(LAYERS[kind].files.map(f => people && f.startsWith('people') ? null : get(`data/${f}.json`)));
      const [v, d, own] = await waiting[kind]; delete waiting[kind]; if (kind === 'people' || kind === 'homes' || kind === 'votes') { if (kind === 'homes' && own && !homes) homes = new Homes(own); if (!people && v) { people = new People(widen(v, d), renderer); scene.add(people.object); } if (homes && people && !people.census) people.addHomes(homes.raw); if (kind === 'votes' && own && people && !(people.ballot >= 0)) people.addVotes(own); }
      else if (kind === 'schools') learn(v, d);
      else if (kind === 'employers') employers ||= new Employers(v);
      else if (kind === 'firms') { if (!firms) { firms = new Firms(v); scene.add(firms.object); if (S.sorted) firms.choose(...S.sorted); } }
      else if (!flows[kind]) {
        flows[kind] = new Flow(v, LAYERS[kind].style, small); scene.add(flows[kind].object);
        if (kind === 'bikes') docks = new Docks(d); if (kind === 'cars') gates = new Gates(d); if (d) flows[kind].object.add((kind === 'bikes' ? docks : gates).mesh);
      }
    } catch (e) { console.warn(e); delete waiting[kind]; b.setAttribute('aria-pressed', 'false'); toast(`${LAYERS[kind].name} couldn’t load. Check your connection and try again.`); return; }
    finally { b.classList.remove('busy'); }
    on = lit(kind);
  }
  if (kind === 'homes' && on && !schools) (waiting.schools ||= Promise.all(LAYERS.schools.files.map(f => get(`data/${f}.json`)))).then(([v, d]) => { delete waiting.schools; if (lit('homes') || lit('schools')) learn(v, d); S.panel = 0; }, () => delete waiting.schools);   // to name the district on a home's card
  if (PAINTS.includes(kind)) { S.back = back; colours(kind, on); S.back = false; if (kind === 'homes' && on && !back && dist() > 1700) toast('Zoom in close to see a price on every home, or tap a neighborhood.'); return; } if (kind === 'employers') { if (employers) hiring(on); return; } if (kind === 'firms') { if (firms) business(on); if (firms && on && !back && !inCity()) toast('Businesses cover the five boroughs only. Move to the city to see them.'); return; }
  if (!flows[kind]) return; if (on && !back && !inCity()) toast(`${LAYERS[kind].name} covers the five boroughs only. Move to the city to see it.`); flows[kind].object.visible = on; $(kind + '-scale').hidden = !on; S.top = on ? kind : S.top !== kind ? S.top : Object.keys(flows).find(k => flows[k].on) || 'feet'; top(kind, on); if (!on && (S.street?.flow === flows[kind] || S.walker?.flow === flows[kind] || S.dock && kind === (S.dock.gate ? 'cars' : 'bikes'))) act.clear(); S.panel = 0; S.still = performance.now();
}

/** Census figures, home prices and school districts colour the same ground, so only one of them shows at a time. */
function colours(kind, on) {
  const p = painter(kind), now = painted(); if (!p || !on && now !== kind) return;
  if (on && now !== kind) {
    if (S.area || S.home || S.district || S.school) act.clear(); S.last ??= {};
    if (now) { S.last[now] = painter(now).measure.key; painter(now).object.visible = false; $(now).setAttribute('aria-pressed', 'false'); doze(now); }
    p.choose(S.last[kind] || (kind === 'homes' ? homes.raw.measures[0] : kind === 'votes' ? p.measures[p.ballot] : p.measures[0]).key);
  }
  paint(kind, on);
}

/** Someone who stands in the street sees the street: the list of layers folds away, and layers that are on wait until the visitor is back up. */
function aside(on) {
  document.documentElement.classList.toggle('low', on); if (on) { S.waiting = Object.keys(LAYERS).filter(k => $(k).getAttribute('aria-pressed') === 'true'); const now = painted(); if (now) (S.last ??= {})[now] = painter(now).measure.key; for (const k of S.waiting) layer(k, false); return; }
  const list = S.waiting || []; S.waiting = null; for (const k of list) layer(k, true, true);
}

/** Drag the bottom panel by its title: down closes it, up shows more. */
function swipe(s) {
  let from = null, by = 0;
  s.addEventListener('pointerdown', e => { if (SIDE.matches || !e.target.closest('header') || e.target.closest('button')) return; from = e.clientY; by = 0; s.setPointerCapture(e.pointerId); s.classList.add('held'); });
  s.addEventListener('pointermove', e => { if (from === null) return; by = e.clientY - from; s.style.transform = `translateY(${Math.max(0, by)}px)`; });
  for (const k of ['pointerup', 'pointercancel']) s.addEventListener(k, () => {
    if (from === null) return; from = null; s.classList.remove('held'); s.style.transform = '';
    if (k === 'pointercancel') return; if (by < -30) s.classList.add('tall'); else if (by > 45) s.classList.contains('tall') && by < 260 ? s.classList.remove('tall') : act.clear(); aim();
  });
}

// --- touch, mouse, keyboard ---------------------------------------------------------------
function input() {
  const c = renderer.domElement, down = new Map(); let start = null;
  c.addEventListener('pointerdown', e => { if (e.pointerType === 'touch') fingers.down(e); down.set(e.pointerId, 1); start = down.size === 1 ? { x: e.clientX, y: e.clientY, t: performance.now(), h: labels.pick(e.clientX, e.clientY) } : null; S.fly = null; S.still = performance.now(); });
  addEventListener('pointermove', e => {
    fingers.move(e); if (!down.size) return; S.still = performance.now();
    if (start && down.size === 1 && Math.hypot(e.clientX - start.x, e.clientY - start.y) > (e.pointerType === 'touch' ? 13 : 9)) { const pan = e.button !== 2 && !(e.buttons & 2) && !e.ctrlKey && !e.metaKey && !e.shiftKey; start = null; if (pan && S.follow) { S.follow = S.ride = false; S.panel = 0; } }
  });
  for (const k of ['pointerup', 'pointercancel']) addEventListener(k, e => {
    fingers.up(e); if (down.delete(e.pointerId) && k === 'pointerup' && start && performance.now() - start.t < 600) {
      const h = start.h; if (h) h.train ? act.train(h.train) : h.plane ? act.plane(h.plane) : h.airport ? act.airport(h.airport) : h.home ? act.home(h.home) : h.school ? act.school(h.school, dist() > 3000) : h.employers ? h.employers.length > 1 ? act.employers(h.employers) : act.employer(h.employers[0]) : act.station(h.group); else if (showing().length || painted() || firms?.on || closures.on) tapStreet(start.x, start.y);
    } if (!down.size) start = null;
  });
  c.addEventListener('wheel', () => { S.fly = null; S.still = performance.now(); }, { passive: true });
  addEventListener('keydown', e => { if (e.key === 'Escape' && !document.querySelector('dialog[open]')) act.clear(); });
  addEventListener('resize', resize); addEventListener('orientationchange', () => setTimeout(resize, 350));   // iPhones report the old size at first
  c.addEventListener('touchend', e => e.cancelable && e.preventDefault(), { passive: false });   // or the click that follows a tap lands on a button that moved under the finger
  c.addEventListener('touchmove', e => e.preventDefault(), { passive: false }); for (const k of ['gesturestart', 'gesturechange']) document.addEventListener(k, e => e.preventDefault());
  c.addEventListener('webglcontextlost', () => { if (small && !document.hidden && careful.leave('graphics')) return; toast('Your phone paused the map to save memory. If it stays blank, reopen the page.'); });   // while nobody looks, phones take the graphics memory of any page
  c.addEventListener('webglcontextrestored', () => {   // most shapes and pictures were only on the graphics card, so start again, at the same place
    const { x, y, z } = controls.target; try { sessionStorage.setItem('view', JSON.stringify([x, -z, dist(), controls.getAzimuthalAngle(), controls.getPolarAngle(), y])); } catch {} location.reload();
  });
  swipe($('sheet'));
  $('north').onclick = () => { S.ride = false; const p = controls.target; fly(() => ({ x: p.x, y: -p.z, h: p.y, D: dist(), az: 0 }), 700); };
  fold(saved('layers') === 'folded'); $('fold').onclick = () => { const on = !document.body.classList.contains('folded'); fold(on); try { localStorage.setItem('layers', on ? 'folded' : 'open'); } catch {} };
  $('down').onclick = () => {
    const p = controls.target, az = controls.getAzimuthalAngle(); if (S.follow) { S.follow = S.ride = false; }
    if (street.on) return fly(() => ({ x: p.x, y: -p.z, D: 700, polar: .95 }), 1500);
    const g = street.goal(p.x, -p.z, az); if (!g) return toast('There is no street near here. Move the map over some streets first.');
    act.clear(); fly(() => g, 2600); if (!S.walked) { S.walked = true; toast(touch ? 'Drag up or down to walk, left or right to look around. Slide two fingers to look up.' : 'Drag up or down to walk, left or right to look around, or use the arrow keys. Hold the right button to look up.'); }
  };
  $('planes').onclick = () => { const on = $('planes').getAttribute('aria-pressed') !== 'true'; if (on && !planes) return flights(); $('planes').setAttribute('aria-pressed', String(on)); if (planes) planes.object.visible = on; if (!on && (S.plane || S.airport)) act.clear(); S.still = performance.now(); };
  $('weather').onclick = () => S.sky ? act.clear() : act.weather();
  $('closures').onclick = async () => {
    const b = $('closures'), on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', String(on)); closures.object.visible = openStreets.object.visible = on; S.still = performance.now(); if (!on) { if (S.closed) act.clear(); return; }
    b.classList.add('busy'); try { const list = openStreets.load().catch(e => console.warn('No open streets', e)); await closures.load(Date.now() / 1000); await list; openStreets.update(S.hour, S.date); if (b.getAttribute('aria-pressed') === 'true') toast(!inCity() ? 'Closed streets cover the five boroughs only. Move to the city to see them.' : `${closures.all.length ? `Orange: ${closures.all.length} blocks may be closed to cars today for construction.` : 'The city lists no construction closures today.'}${openStreets.all.length ? ' Green: Open Streets from the city’s last list.' : ''} ${touch ? 'Tap' : 'Click'} one to read more.`); }
    catch (e) { console.warn(e); b.setAttribute('aria-pressed', 'false'); closures.object.visible = openStreets.object.visible = false; toast('Closed streets couldn’t load. Check your connection and try again.'); } finally { b.classList.remove('busy'); S.still = performance.now(); }
  };
  for (const k in LAYERS) $(k).onclick = () => layer(k, $(k).getAttribute('aria-pressed') !== 'true');
  for (const k of PAINTS) $(k + '-scale').onclick = () => { const p = painter(), list = p.measures.filter(m => (m.family || 'people') === p.family); choices('Color the map by', [...new Set(list.map(m => m.group))].map(g => [g, list.filter(m => m.group === g).map(m => [m.title, m === p.measure, () => act.measure(m.key)])])); };
  $('firms-scale').onclick = () => { const set = (size, trade) => () => { if (S.site) act.clear(); firms.choose(size, trade); key(); }; choices('Show businesses by', [['Circle size', SIZES.map(z => [z.title, z === firms.size, set(z.key)])], ['Industry', [['All industries', firms.trade === null, set(null, null)], ...firms.industries.map((n, i) => [n, i === firms.trade, set(null, i)])]]]); };
  $('employers-scale').onclick = () => act.employers();
  $('about').onclick = $('status').onclick = () => { $('info').showModal(); $('info').focus(); $('info').scrollTop = 0; };
  for (const d of document.querySelectorAll('dialog')) d.addEventListener('click', e => { if (e.target === d) d.close(); });
  const sunlit = on => { S.sunny = on; lightAt = -1e9; $('sunny').setAttribute('aria-pressed', on); for (const r of document.querySelectorAll('[name=light]')) r.checked = (r.value === 'day') === on; S.still = performance.now(); };
  sunlit(params.has('day') || params.has('test') || saved('light') === 'day'); const choose = on => { sunlit(on); try { localStorage.setItem('light', on ? 'day' : 'now'); } catch {} };
  $('sunny').onclick = () => { choose(!S.sunny); toast(S.sunny ? weather.goal(!week.on) ? 'The city by day, in the weather of this moment. The trains stay live.' : 'The city by day. The trains stay live.' : 'The light of this moment in New York.'); }; for (const r of document.querySelectorAll('[name=light]')) r.onchange = () => choose(r.value === 'day');
  for (const r of document.querySelectorAll('[name=look]')) { r.checked = r.value === S.look; r.onchange = () => { S.look = r.value; pace.again(); if (whole) pixels(whole); city.spare(1); city.modest = false; careful.again(); try { localStorage.setItem('look', S.look); } catch {} S.still = performance.now(); }; }
  for (const r of document.querySelectorAll('[name=tall]')) r.onchange = () => { S.tall = r.value; S.still = performance.now(); };
  $('near').onclick = () => {
    const no = () => { toast('Your location isn’t available here. Search for your station instead.'); search(); };
    if (!navigator.geolocation) return no();
    navigator.geolocation.getCurrentPosition(p => {
      const [x, y] = toXY(p.coords.latitude, p.coords.longitude), far = g => Math.hypot(g.x - x, g.y - y), g = net.groups.reduce((a, b) => far(b) < far(a) ? b : a);
      if (far(g) > 60000) return toast('You’re too far from New York for this one. Search for a station instead.');
      act.station(g); toast(`${g.name} is your nearest station, ${distance(far(g))} away.`);
    }, no, { timeout: 9000, maximumAge: 60000 });
  };
  const list = $('results'), q = $('q');
  const fill = () => {
    $('search').classList.toggle('typed', !!q.value.trim()); const s = q.value.trim().toLowerCase(), hit = stationsBy(s);
    list.replaceChildren(...hit.slice(0, 12).map(g => { const li = document.createElement('li'), b = document.createElement('button'), r = document.createElement('span'); r.className = 'bullets'; r.append(...g.routes.map(k => sheet.badge(k === 'S' ? 'GS' : k === 'SIR' ? 'SI' : k, true))); b.append(g.name, r); b.onclick = () => { $('search').close(); act.station(g); }; li.append(b); return li; }));
    const found = s.length > 1 && firms?.on ? firms.search(q.value.trim().toLowerCase()) : [];
    list.append(...found.map(f => { const li = document.createElement('li'), b = document.createElement('button'), t = document.createElement('small'); t.textContent = firms.industries[f.trade]; b.append(f.name, t); b.onclick = () => { $('search').close(); if (firms.trade !== null) { firms.choose(null, null); key(); } act.site(f.site, f); }; li.append(b); return li; }));
    const taught = s.length > 1 && schools?.on ? schools.search(q.value.trim().toLowerCase()) : [];
    list.append(...taught.map(v => { const li = document.createElement('li'), b = document.createElement('button'), t = document.createElement('small'); t.textContent = v.title ? 'School district' : v.kind === 'public' ? `Public, ${v.place}` : `Private, ${v.place}`; b.append(v.title || v.name, t); b.onclick = () => { $('search').close(); v.title ? act.district([v], { x: v.x, y: v.y }, true) : act.school(v); }; li.append(b); return li; }));
    const hiring = s.length > 1 && employers?.on ? employers.search(q.value.trim().toLowerCase()) : [];
    list.append(...hiring.map(v => { const li = document.createElement('li'), b = document.createElement('button'), t = document.createElement('small'); t.textContent = 'Big employer'; b.append(v.name, t); b.onclick = () => { $('search').close(); act.employer(v); }; li.append(b); return li; }));
    const ports = s && planes ? Object.values(planes.airports).filter(a => `${a.name} ${a.code}`.toLowerCase().includes(s)) : [];
    list.prepend(...ports.map(a => { const li = document.createElement('li'), b = document.createElement('button'), t = document.createElement('small'); t.textContent = 'Planes'; b.append(a.name, t); b.onclick = () => { $('search').close(); if (!planes.object.visible) $('planes').click(); act.airport(a); }; li.append(b); return li; }));
    if (s && !hit.length && !found.length && !taught.length && !hiring.length && !ports.length) { const li = document.createElement('li'); li.textContent = `No ${sought()} by that name.`; list.append(li); }
  };
  const sought = () => ['station', 'airport', firms?.on && 'company', schools?.on && 'school', employers?.on && 'big employer'].filter(Boolean).join(', ').replace(/, (?=[^,]*$)/, ' or ');
  // On a phone the keyboard would cover the lines and views, so it waits for a tap on the box.
  const search = () => { q.placeholder = sought().replace(/^s/, 'S'); q.value = ''; fill(); $('search').showModal(); (touch ? $('search') : q).focus(); $('search').scrollTop = 0; };
  const room = () => { $('search').style.maxHeight = visualViewport && innerHeight - visualViewport.height > 120 ? Math.max(180, visualViewport.height - $('search').offsetTop - 8) + 'px' : ''; }; visualViewport?.addEventListener('resize', room); q.addEventListener('blur', () => scrollTo(0, 0));
  $('find').onclick = search; q.oninput = fill; q.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); list.querySelector('button')?.click(); } };
  $('views').append(...Object.entries(VIEWS).map(([n, [la, lo, D, az, polar]]) => { const b = document.createElement('button'); b.className = 'pill'; b.textContent = n; b.onclick = () => { $('search').close(); act.clear(); const [x, y] = toXY(la, lo); fly(() => ({ x, y, D: D * (camera.aspect < 1 && D > 9000 ? 1.6 : 1), az, polar }), 1900); }; return b; }));
  $('lines').append(...'1 2 3 4 5 6 7 A C E B D F M G J Z L N Q R W GS FS H SI LIRR MNR PATH NJT Amtrak'.split(' ').filter(r => net.routes[r]).map(r => { const b = document.createElement('button'); b.append(sheet.badge(r)); b.title = net.routes[r].name; b.onclick = () => { $('search').close(); act.line(r, false); }; return b; }));
}

// --- start ------------------------------------------------------------------------------------
async function start() {
  const bar = document.querySelector('progress'), step = v => bar.value = v, get = f => fetch(f).then(r => { if (!r.ok) throw new Error(f); return r.json(); }).catch(e => { e.missing = f; throw e; });
  if (params.get('finer') !== '0' && !small) { const { Finer } = await import('./finer.js'); finer = new Finer(renderer); }
  if (params.get('hills') !== '0' && !small) { const { Hills } = await import('./hills.js'); hills = new Hills(renderer, scene); hills.finer = finer; if (hills.broken) hills = null; else hills.more = () => { S.still = performance.now(); }, hills.load('data/hills.bin', 'data/hills-city.bin', 'data/hills-wide.bin', () => uncovered).then(() => { S.still = performance.now(); hills.steep('data/cliffs.bin').catch(e => console.warn('Cliffs did not load', e)); }, e => console.warn('Hills did not load', e)); }   // a trial, see hills.js; before any drawing program is made
  city = new City('data/', small, renderer); if (hills) { hills.city = city; city.water.hills = hills; } pace.skip = step => !hills && step === LADDER.findIndex(s => !s.hills); city.modest = careful.level > 0; ready = new Ready(renderer, camera, scene, city.instead); city.earth.hold = () => covered && !small && !city.drawn && performance.now() < 12000; /* the sharper pieces of the photo wait for the drawn buildings: unpacking them takes the processors those need */ if (hills) hills.sent = g => ready.sent.has(g); if (!params.has('still')) ready.early([city.wallPlain, city.wallFar, city.wallOwn, ...small ? [] : [city.water.material, city.shadow.material, city.landMat, city.parkMat, city.countyMat, city.streetMat, city.roadMat, city.bridges.material, city.shore.material, city.pierMat, city.boats.material, city.boats.foam, city.grounds?.material, city.places.material].filter(Boolean)]).catch(() => {}); const land = city.start(D => { surround(D); if (S.look === 'real') city.earth.start().catch(() => {}); }).then(() => { if (careful.level) city.spare(.5); }); land.catch(() => {});   // it needs nothing of what comes next, so both load at once
  const [a, b, c] = await Promise.all([get('data/network.json').then(v => (step(.4), v)), get('data/timetable.json'), get('data/rail.json').catch(e => console.warn('Railroads did not load', e))]); step(.6); if (c) join(a, b, c);
  await breath(); net = new Network(a); await breath(); timetable = new Timetable(b, net); live = new Live(net, timetable);
  await breath(); { const t = new Tracks(net, small, true); for (const _ of t.work) await breath(); t.work = null; tracks = t; } trains = new Trains(net, small); cuts = new Cuts(shared, small); cuts.onhole = m => city.lawns?.opened([m]); roadside = new HighwayThings(shared, small); scene.add(roadside.object); if (hills) { const { StepStreets } = await import('./step-streets.js'); stairs = new StepStreets(shared, hills); stairs.onplaces = l => city.lawns?.opened(l); scene.add(stairs.object); } { const j = new Junctions(cuts); if (small) j.none(); else get('data/junctions.json').then(v => { j.build(v); S.still = performance.now(); }).catch(e => { j.none(); console.warn('Raised junctions did not load', e); }); } if (!small) art.early(false).then(() => { if (art.value) renderer.initTexture(art.value); }).catch(() => {}); if (!small) ready.early([cuts.material, cuts.topMaterial, cuts.lidMaterial, cuts.holeMaterial].filter(Boolean)).catch(() => {}); get('data/cuts.json').then(v => cuts.build(v, net)).then(() => { city.lawns?.opened(cuts.runs.map(r => r.hole).filter(Boolean)); /* no grass blades or shrubs of the old flat ground in the openings */ S.still = performance.now(); }).catch(e => { cuts.none(); console.warn('Open cuts did not load', e); }); labels = new Labels($('labels'), net); labels.hills = hills; sheet = new Sheet($('sheet'), net, act); street = new StreetLevel(renderer.domElement, camera, controls, city);
  scene.add(city.object, tracks.object, trains.object, cuts.object); night = new Night(city.earth.uniforms.uReal, small); scene.add(night.object); ready.minor = new Set([city.shore, city.boats, city.farCars, city.places, city.grounds, city.plazas].map(v => v?.object)); ready.unseen = () => [...tracks.piers.children, ...[city.near, city.mid, city.icons].map(g => g.children[0])];
  week = new Week($('week'), timetable, clockNow(), on => {
    $('clock').setAttribute('aria-expanded', String(on)); S.trains.clear(); S.list = []; ticked = -1; lightAt = -1e9;
    if (S.selected) act.clear(); S.panel = 0; aim();
  });
  $('clock').onclick = () => week.on ? week.close() : week.open(clockNow()); SIDE.addEventListener('change', resize); step(.8);
  (small ? Promise.resolve() : uncovered).then(() => get('data/stations.json')).then(v => { sheet.riders = new Riders(v, net); S.panel = 0; return get('data/loads.json'); }).then(v => { sheet.riders.loads(v); S.panel = 0; return c && get('data/rail_riders.json'); }).then(v => { if (v) sheet.riders.rail(v); S.panel = 0; }).catch(e => console.warn('Rider figures did not load', e));
  input(); resize(); flights();
  const rails = land.then(() => tracks.start('data/', city.roads)); rails.catch(() => {});   // elevated lines as they are built, which the first picture is too far away for
  await Promise.all([(params.has('still') ? Promise.all([rails, city.water.waves]) : land).catch(e => console.warn('City shapes did not load', e)), Promise.race([live.refresh(), new Promise(r => setTimeout(r, 1500))])]); step(1); city.roads?.then(v => { street.roads = v; S.panel = 0; }).catch(() => {});
  const poll = async () => { if (!document.hidden) await live.refresh(); setTimeout(poll, 20000); }; setTimeout(poll, 20000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) live.refresh(); });
  { const look = async () => { if (!document.hidden) await weather.refresh(); setTimeout(look, 6e5); }; look(); }
  window.subway = { mirror, weather, tide, closures, openStreets, roadside, finer, Raycaster: THREE.Raycaster, get labels() { return labels; }, sooner, pace, hills, cuts, ready, openSky, street, fingers, S, act, net, look, frame, controls, camera, renderer, live, city, week, sheet, layer, flows, tracks, trains, get docks() { return docks; }, get gates() { return gates; }, get people() { return people; }, get schools() { return schools; }, get firms() { return firms; }, get persons() { return persons; }, get planes() { return planes; }, get homes() { return homes; }, get employers() { return employers; }, someone };
  if (!params.has('still')) renderer.setAnimationLoop(drive); else frame(performance.now(), true);
  if (careful.fell) toast('Your phone ran out of room last time, so the map now opens in a lighter form.'); else if (touch) toast('Twist two fingers to turn. Slide two fingers up or down to tilt.');
  if (!small && !params.has('still')) setTimeout(() => city.warm(ready, scene).catch(e => console.warn('Not all could be made ahead of time', e)), 1500);
  if (!params.has('still')) await new Promise(ok => { const from = performance.now(); let n = 0, stands = 0; gate = () => { const now = performance.now(); if (!stands && !city.bare) { stands = now; shown = 0; ready.rush = !small; } if (now - from < 10000 && (++n < 3 || !stands || (!shown || ready.lack || ready.queue || hills?.waits) && now - stands < 2000)) return; ready.rush = false; gate = null; clearInterval(also); ok(); }; const also = setInterval(() => gate?.(), 1000); });   // until there is something to see; what has no program two seconds after the city stands appears a moment later. Asked before every picture, drawn or not (`drive`), so that a busy page does not keep the loading screen longer than needed. Once the city stands, pictures are drawn behind the screen until one has left nothing out, and on a computer all shapes go to the graphics card with the first, so that nothing pops up afterwards
  covered = false; uncover(); S.still = performance.now();
  $('loading').classList.add('done'); setTimeout(() => $('loading').remove(), 600);
  if (params.has('test')) import('./phone-test.js').then(m => m.tour({ look, renderer, careful, S }));
}
start().catch(e => { console.error(e); if (!e.missing && careful.leave('error: ' + String(e?.message).slice(0, 120))) return; $('loading').querySelector('p').textContent = 'The map couldn’t load. Check your connection and reload the page.'; });
