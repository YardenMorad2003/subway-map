// Land, water, parks, streets and buildings, loaded in squares around the point you are looking at.
import * as THREE from 'three';
import { floored, ribbon, ribbonMaterial, shared } from './railway.js';
import { Earth, PHOTO } from './earth.js';
import { Helper, breath } from './helper.js';
import { small as SMALL } from './small.js';
import { ABOVE, OVER, WALLS_ABOVE, asphalt, split, WET, wet as rivers } from './above.js';
import { FACADE, surfaces } from './facade.js';
import { ROOF } from './roof.js';
import { Roofs, TIDY } from './roof-things.js';
import { RoofLife } from './roof-life.js';
import { STEP, WIDE, felled, unzip } from './shapes.js';
import { FAMOUS } from './famous-list.js';
import { Signs } from './signs.js';
import { Lettering } from './lettering.js';
import { Public } from './public.js';
import { HouseNumbers } from './house-numbers.js';
import { Sites } from './sites.js';
import { OWN, STYLED, cell, table } from './icons.js';
import { ROOM, Relief } from './relief.js';
import { Trees } from './trees.js';
import { suburban } from './suburb-trees.js';
import { FALLEN } from './litter.js';
import { Things } from './things.js';
import { Streets } from './streets.js';
import { groundShade } from './light.js';
import { Water } from './water.js';
import { Shore } from './shore.js';
import { AFLOAT, Boats } from './boats.js';
import { LIVE, Life } from './life.js';
import { FarCars } from './far-cars.js';
import { BIG, FarCity } from './far-city.js';
import { CARS } from './cars.js';
import { Fronts } from './fronts.js';
import { Shops } from './shops.js';
import { CornerSigns } from './corner-signs.js';
import { Bridges } from './bridges.js';
import { Places } from './places.js';
import { Hidden, both, raise } from './hidden.js';
import { known, lanes } from './street-walls.js';
import { Tiled, boxOf, gap, within } from './cull.js';
import { Lawns, NEAR, TELL } from './lawns.js';
import { NewParks } from './new-parks.js';
import { Famous } from './famous.js';
import { KINDS as THINGS } from './thing-shapes.js';
import { KINDS as FRONTS } from './front-shapes.js';
import { KINDS as LAWNS } from './lawn-shapes.js';
import { SECTORS, faced, free, lean, once, shaded } from './bytes.js';
import { sort } from './tiling.js';
const WHOLE = 1 / 3;   // nearer than this many times `crisp` (some 260 m) a drawn building keeps its walls at the back: in our data walls often miss each other by a few decimetres, and through such a crack one would look right through the house
const SKYLINE = 3.1;   // from as many times `crisp` away the simple shapes for the skyline stand in for the drawn buildings: a pixel covers more than 2.7 m there
const GAP = 2000, GAP2 = 3000;   // corners: a stretch of a drawn building's list that is out of sight is drawn all the same if it is shorter than this, in the view and in shadows and mirror, because another call costs the graphics card more than a thousand triangles do; and what shadows and mirror draw too much are real houses
const NOTHING = [{ start: 0, count: 0, materialIndex: 1 }], T = 14, CELL = 2000, AFAR = 30000, LATER = { 'bridges.json': 700, 'tall_nj.json': 800, 'piers.json': 900, 'tall_metro.json': 5200, 'wide.json': 5200 }, COST = { bridges: .2, packed: .4, icons: 5, block: 3 }, PINNED = new Set(['solids', 'casts', 'relief', 'block', 'whole']), FIRST = 2500, NEAREST = 1500;   // metres: the side of a square; how far away the large buildings outside it still show. T: the numbers for each tile of a part, see Pile.done() in shapes.js. COST: how much of a worker's time some kinds of work take, next to a square of houses. LATER: files for the whole map that can wait as long as a square so far away; others come first. PINNED: work for the worker that keeps the drawn buildings

/** Lay the aerial photo over a flat surface. */
function photographed(m, real, kind, lawns) {
  const near = NEAR(kind); m.customProgramCacheKey = () => 'land' + kind;
  m.onBeforeCompile = s => {
    for (const k of ['uTone', 'uDay', 'uFall', 'uLitter', 'uLitterBox', 'uLeaves']) s.uniforms[k] = shared[k]; Object.assign(s.uniforms, real, { uGround: lawns.lanes.ground, uLawn: lawns.close, uBeyond: lawns.beyond }); s.fragmentShader = '#define FILMED\n' + s.fragmentShader;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vSpot;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSpot = (modelMatrix * vec4(position, 1.)).xz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec2 vSpot; uniform vec3 uTone; precision highp sampler2DArray; ${PHOTO} ${FALLEN} ${near.code}`)
      .replace('#include <color_fragment>', `if (uReal > 0.) { vec3 found = turnedPhoto(photo(vSpot, dFdx(vSpot), dFdy(vSpot)), vSpot); float keen = finely; ${kind === TELL.DECK ? 'float sea = smoothstep(.12, .36, (max(found.g, found.b) - found.r) / max(dot(found, vec3(.3, .59, .11)), .02)); found = mix(found, vec3(.30, .285, .25) * (.92 + .12 * fract(sin(dot(floor(vSpot / 3.), vec2(12.99, 78.23))) * 437.6)), sea);' : ''} ${near.use} ${kind === TELL.YARD && !SMALL ? 'found *= 1. - .30 * smoothstep(3300., 8000., distance(vSpot, cameraPosition.xz)) * above() * uDay;   /* far off one looks along the streets, not into them: what shows between the houses lies in their shade (by eye) */' : ''} found = strewn(found, vSpot, length(fwidth(vSpot)) * .7); ${kind === TELL.YARD && !SMALL ? 'vec3 yard = graded(found, .30, 1.12, 1.15);' : ''} found = groundAbove(found${kind === TELL.GREEN ? ', lawnAbove(photo(vSpot, vec2(10., 0.), vec2(0., 10.)))' : ''}); ${kind === TELL.YARD && !SMALL ? 'found = mix(found, yard, .65 * keen * (1. - smoothstep(.6, 1.2, length(fwidth(vSpot)) * .7)));   /* yards that the photo shows sharply keep more of their own colours (by eye) */' : ''} diffuseColor.rgb = mix(diffuseColor.rgb, found * uTone * wetOn(1.), uReal); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.72, .74, .78) * uTone, uReal * snowOn(vec3(vSpot.x, 0., vSpot.y), 1.)); }`);
  };
}

export class City {
  constructor(base, small, renderer) {
    this.built = small ? null : new Promise(ok => this.up = ok); /* on computers what the first picture does not show waits until the drawn buildings in it stand */ this.base = new URL(base, location.href).href; this.small = small; this.modest = false; this.object = new THREE.Group();
    this.cells = new Map(); this.jobs = new Map(); this.next = 0; this.cover = new Hidden(); this.stands = new Map(); this.version = 0; this.view = new THREE.Frustum(); this.streetNames = []; this.towers = []; this.towns = []; this.counties = [];
    this.trees = new Trees(this.base, small, renderer); this.trees.near.cover = this.cover; if (!small) this.trees.plant = (k, i, j) => this.plant(k, i, j); this.earth = new Earth(this.base, small, renderer, this.trees.near.wind); this.signs = new Signs(this.base, small); this.lettering = new Lettering(this.base, this.signs, small); this.public = new Public(this.base, this.signs, this.lettering, small, () => this.shops); this.numbers = new HouseNumbers(this.base, this.signs, this.lettering, small); this.numbers.squares = () => this.index?.l; this.sites = new Sites(this.base, this.signs, small); this.things = new Things(this.base, small); this.things.cover = this.cover;
    this.lanes = new Streets(this.base, small, (kind, file, extra) => this.ask(kind, file, extra), this.earth.uniforms, this.trees.near.wind); this.lanes.onalong = (k, list) => this.things.more(k, list); this.life = new Life(this.lanes, this.things, small); this.farCars = new FarCars(small, (kind, file, extra) => this.ask(kind, file, extra)); this.farCity = small || new URLSearchParams(location.search).get('horizon') === '0' ? null : new FarCity(this.base, this.earth.uniforms); if (this.farCity) this.farCity.onmore = () => this.changed = true;
    const near = surfaces(this.base, this.trees.near.wind, this.built), { uSunTint, uSkyTint } = this.earth.sky.material.uniforms; Object.assign(near, { uSunTint, uSkyTint }); this.fronts = new Fronts(this.base, small, (kind, file, extra) => this.ask(kind, file, extra), near); this.fronts.cover = this.cover; this.life.moves.fronts = this.fronts; if (!small) this.fronts.outside = { has: (i, j) => (known(i, j) || this.shopped?.has(i + '_' + j)) && this.have.m.has(`${Math.floor(i / 6)}_${Math.floor(j / 6)}`), about: (i, j) => this.outside(i, j) };
    this.shops = new Shops(this.base, small, this.signs, this.fronts); this.shops.open = (x, y) => this.over(x, y) < 4; this.shops.queue = (...q) => this.life.moves.queue(...q); this.shops.trade = (x, y) => this.life.moves.trade(x, y); this.life.moves.hid = (x, y) => this.cover.box(x - 4, y - 4, x + 4, y + 4, 3.5);   // may a car join the traffic here without being seen to appear? Only behind houses
    this.corners = new CornerSigns(this.base, small, renderer); this.places = new Places(this.base, small); this.harbours = small ? null : import('./works.js').then(({ Works }) => { this.works = new Works(); this.object.add(this.works.object); return this.works; }); this.grounds = small ? null : new Places(this.base, small, 'grounds.json'); this.plazas = small ? null : new Places(this.base, small, 'y/plazas.json', .35);   // parks and stadiums as one sees them from the air; tables, planters and beds on plazas and in community gardens (tools/opendata/plazas.py)
    this.hurry = !small && new URLSearchParams(location.search).get('hurry') !== '0'; const helper = this.helper = (rest = small ? 4000 : 0) => new Helper(new URL('./city-worker.js', import.meta.url), rest, ({ data }) => { this.inbox.push(data); const j = this.jobs.get(data.id); if (j?.on) j.on.load -= j.cost; this.hand(); this.late ||= setTimeout(() => this.take(), 50); }); this.workers = Array.from({ length: small ? 1 : Math.min(4, Math.max(1, navigator.hardwareConcurrency >> 1)) }, helper); if (small) this.brief = helper();   // on phones work on the drawn buildings gets a worker of its own, which ends right after it: what it took comes back at once
    this.places.after = this.built; if (this.grounds) this.grounds.after = this.plazas.after = this.built;
    this.queue = []; this.inbox = []; this.focus = { x: 0, y: 0, ex: 0, ey: 0 };
    const flat = color => new THREE.MeshBasicMaterial({ color, fog: true, side: THREE.DoubleSide }), real = this.earth.uniforms;
    this.wind = this.trees.near.wind; this.water = new Water(this, renderer, small); this.boats = new Boats(this, small); this.shore = new Shore(this); this.water.carry(this.boats.object, AFLOAT, this.boats.uniforms.uWave);
    this.landMat = flat('#a39c92'); this.parkMat = flat('#8f9a7e'); this.pierMat = flat('#a39c92');
    this.shadow = new THREE.Mesh(new THREE.PlaneGeometry(7000, 7000).rotateX(-Math.PI / 2), floored(groundShade(OVER, rivers)));
    this.lawns = new Lawns(this.base, small, (kind, file, extra) => this.ask(kind, file, extra), real, this.trees.near, this.lanes, this.shadow.material, renderer); this.life.moves.lawns = this.lawns; this.lawns.real = () => this.things.records(); this.trees.raised = this.lawns.island; this.lawns.paved = this.fronts.paved; this.fronts.onyards = (c, v) => this.lawns.yard(c, v); if (!small) this.newParks = new NewParks(this.base, real, this.lawns.close); this.newPlazas = new NewParks(this.base, real, this.lawns.close, 'y/ground.json'); this.lawns.cover = this.cover; for (const [m, kind] of [[this.landMat, TELL.YARD], [this.parkMat, TELL.GREEN], [this.pierMat, TELL.DECK]]) { photographed(m, real, kind, this.lawns); floored(m); }
    { const { water } = this; Object.assign(this.lawns.edge.uniforms, { uShoreBox: water.uniforms.uShoreBox, uCoast: { get value() { return water.plan?.texture || null; } } }); }   // which land lies off a beach: a pier
    this.streetMat = ribbonMaterial({ color: '#c3bdb3', min: 3200 }); this.roadMat = ribbonMaterial({ color: '#c3bdb3', min: 5200 }); this.countyMat = ribbonMaterial({ color: '#6d6459', min: 2600, opacity: .5 });
    for (const m of [this.streetMat, this.roadMat, this.countyMat]) floored(m); asphalt(this.streetMat); this.streetMat.uniforms.uLate = shared.uLate; this.streetMat.uniforms.uRun = shared.uRun;
    this.tint = { uTint: { value: null }, uTintBox: { value: new THREE.Vector4(0, 0, 1, 0) }, uTintOn: { value: 0 } };
    this.wallMat = new THREE.MeshLambertMaterial({ color: '#c4bcb0', flatShading: true, side: THREE.DoubleSide, shadowSide: THREE.BackSide });
    // See-through walls cover only some of each pixel's samples, so they need no sorting (see() switches that on). The canvas itself stays solid: its alpha is left alone.
    Object.assign(this.wallMat, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    this.glass = this.signs.glass; this.styles = { uStyle: { value: table() } };
    this.roofs = new Roofs(small, this, near); this.roofLife = small ? null : new RoofLife(this.base, this, near); if (this.roofLife) this.object.add(this.roofLife.object); this.famous = new Famous(this.base, small, near, this.glass); this.relief = small ? null : new Relief(this); if (this.relief) this.object.add(this.relief.object);
    this.wallFar = this.wallMat.clone(); this.wallOwn = this.wallMat.clone(); this.wallNew = this.wallMat.clone(); this.wallMat.defines = { CLOSE: '' }; this.wallOwn.defines = { OWN: '' }; this.wallNew.defines = { OWN: '', CLOSE: '' }; this.wallFar.color = this.wallOwn.color = this.wallNew.color = this.wallMat.color;   // see facade.js
    this.wallPlain = this.wallMat.clone(); this.wallPlain.defines = {}; this.wallPlain.color = this.wallMat.color; this.instead = new Map([[this.wallNew, this.wallOwn], [this.wallMat, this.wallFar], [this.wallOwn, this.wallPlain], [this.wallFar, this.wallPlain]]);   // see ready.js
    this.wallPlain.onBeforeCompile = s => {   // each house in its colour, with windows as mere shades: a small program, there in a moment
      s.uniforms.uDay = shared.uDay; Object.assign(s.uniforms, this.glass, this.styles, real);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 wall, look; attribute vec2 spot; varying vec4 vPlain; varying vec3 vWallAt; varying vec2 vFoot; varying float vShade; uniform highp sampler2D uStyle;').replace('#include <begin_vertex>', `#include <begin_vertex>
        vFoot = vec2(0.); float kindOf = floor(wall.a * 255. / 16. + .5), row = floor(wall.a * 255. + .5) - kindOf * 16.; bool drawn = kindOf == ${OWN}.; vPlain = vec4(pow(wall.rgb, vec3(2.2)), kindOf == 9. ? 0. : kindOf > 10.5 ? -1. : .22); vWallAt = vec3(modelMatrix * vec4(position, 1.)); vShade = drawn || kindOf == 9. && row < .5 ? look.r : (.804 + .0196 * floor(look.b * 8.96)) * (.72 + .28 * look.g);
        if (drawn) { int id_ = int(look.b * 255. + .5) + 256 * int(look.a * 255. + .5); vec4 b = texelFetch(uStyle, ${cell(1, 'id_')}, 0); float some = (b.y - b.x) * (b.w - b.z); vPlain = vec4(mix(texelFetch(uStyle, ${cell(2, 'id_')}, 0).rgb, texelFetch(uStyle, ${cell(4, 'id_')}, 0).rgb, clamp(some, 0., 1.) * .8), 0.); }`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uReal, uDay, uSolid, uGlassTo, uHole; varying vec4 vPlain; varying vec3 vWallAt; varying vec2 vFoot; varying float vShade; vec3 vWall; ' + ABOVE + WALLS_ABOVE)
        .replace('#include <color_fragment>', `vWall = vWallAt; vWall.y += vFoot.x; diffuseColor.rgb *= vShade; { float up = abs(fract(vWall.y / 3.7) - .54), w = fwidth(vWall.y / 3.7); vec3 n = cross(dFdx(vWall), dFdy(vWall)); bool level = abs(n.y) > .6 * length(n); diffuseColor.rgb = mix(diffuseColor.rgb, wallAbove(level && vPlain.a > -.5 ? vec3(.30, .29, .28) : vPlain.rgb * (1. - max(vPlain.a, 0.) * mix(smoothstep(.26 + w, .26 - w, up), .52, smoothstep(.3, .8, w))), .5, false) * mix(vec3(.16, .19, .27), vec3(1.), uDay), uReal); }`)
        .replace('#include <opaque_fragment>', `diffuseColor.a = mix(uSolid, 1., max(smoothstep(uGlassTo, uGlassTo * 1.25 + 1., length(vViewPosition)), uHole > 0. ? smoothstep(uHole, uHole * 1.5, length(vViewPosition.xy) / max(vViewPosition.z, .1)) : 0.)); if (uHole > 0. && diffuseColor.a < 1.) diffuseColor.a += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))) + REST * .618034) - .5) * min(.25, min(1. - diffuseColor.a, diffuseColor.a - uSolid) * 2.);\n#include <opaque_fragment>`);
    };
    const unit = small ? ' * modelMatrix[0][0]' : '';   // phones keep the corners of drawn buildings in steps of 5 cm, see tiling.js
    this.wallMat.onBeforeCompile = this.wallFar.onBeforeCompile = this.wallOwn.onBeforeCompile = this.wallNew.onBeforeCompile = s => {
      s.uniforms.uDay = shared.uDay; s.uniforms.uLate = shared.uLate; s.uniforms.uHaze = shared.uHaze; s.uniforms.uSkyTop = shared.uSkyTop; Object.assign(s.uniforms, this.tint, this.glass, this.styles, real, near, this.roofs.uniforms, { uIron: this.fronts.iron });
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 wall, look; attribute vec2 spot; ' + (small ? 'const float home = 0.;' : 'attribute float home;') + ' varying float vTower; varying vec3 vBy, vFrom; varying vec3 vWallAt, vPaint; varying float vTop, vKindAt, vSeedAt, vTone, vFrontAt, vWay, vAxis; varying vec2 vOwnAt, vFoot; uniform vec4 uTidy;').replace('#include <begin_vertex>', `#include <begin_vertex>
        vFoot = vec2(0.); vWallAt = vec3(modelMatrix * vec4(position, 1.)); vWallAt.y = position.y${unit}; vBy = (position - vec3(spot.x, 0., spot.y))${unit}; vTower = fract(sin(dot(home > .5 ? vec2(home, 7.) : floor(spot * 4.), vec2(12.9898, 78.233))) * 43758.5453);   /* spot of a drawn building is the start of each wall, so home, its number, keeps all its sides alike */ vKindAt = floor(wall.a * 255. / 16. + .5); vWay = wall.a * 255. - vKindAt * 16.; vFrom = vec3(vBy.xz * step(vWay, 1.5), step(1.5, vWay) * step(vWay, 6.5)); vPaint = vKindAt == ${OWN}. ? wall.rgb : pow(wall.rgb, vec3(2.2)); bool drawn = vKindAt == ${OWN}. || vKindAt == 9. && vWay < .5; vTone = drawn ? look.r : (.804 + .0196 * floor(look.b * 8.96)) * (.72 + .28 * look.g); vAxis = drawn ? .675 : look.r; ${TIDY} vTop = look.g; vSeedAt = look.b;
        float place = floor(look.a * 255. + .5), kindOfHouse = floor(place / 6. + .01), house = floor(dot(spot, vec2(37., 101.))${unit} + .5); place -= kindOfHouse * 6.; vFrontAt = vKindAt == ${OWN}. ? look.a : place > 4.5 ? 1. : (place + step(2.5, place)) * 32. / 255.; vOwnAt = vec2(vKindAt == ${OWN}. ? 0. : kindOfHouse, (house - 251. * floor((house + .5) / 251.)) / 255.);`);   // both are the same all over a building; "flat" would say so, but is slow on Windows
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        uniform float uTintOn, uSolid, uGlassTo, uHole; uniform vec3 uHaze, uSkyTop; uniform sampler2D uTint; uniform vec4 uTintBox; varying float vTower; varying vec3 vWallAt, vPaint, vBy, vFrom; varying float vTop, vKindAt, vSeedAt, vTone, vFrontAt, vWay, vAxis; varying vec2 vOwnAt, vFoot; vec3 vWall;   // vWallAt: as stored; vWall: with hills the foot of a wall reaches below its own ground floor, by vFoot.x; vFoot.y: how high the ground lies there (hills.js)
        float vKind, vSeed, vFront, vStyle, vHouse, glow, shine;
        float hash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
        ${PHOTO} ${WALLS_ABOVE} ${FACADE} ${STYLED}
#ifndef CLOSE
${ROOF}
#endif
`)
        .replace('#include <color_fragment>', `
          vWall = vWallAt; vWall.y += vFoot.x; vKind = floor(vKindAt + .5); vSeed = floor(vSeedAt * 255. + .5) / 255.; vFront = floor(vFrontAt * 255. + .5) / 64.; vStyle = floor(vOwnAt.x + .5); vHouse = floor(vOwnAt.y * 255. + .5) / 255.;
          diffuseColor.rgb *= pow(vTone, 1.);
          glow = 0.; shine = 0.; vec3 ddx = dFdx(vBy), ddy = dFdy(vBy),   // measured from the building itself: far from the map's middle there are too few digits left
            fn = normalize(cross(ddx, ddy)); bool upright = abs(fn.y) < .5; vec2 run = measure(fn, ddx, ddy);
          #ifdef OWN
          if (upright && vKind == ${OWN}.) { float a = floor(vPaint.b * 255. + .5) * 6.2831853 / 256.; vec2 e = vec2(cos(a), sin(a)); fn.xz = e * length(fn.xz) * (dot(e, fn.xz) < 0. ? -1. : 1.); facing = fn; }   // as stored: measured between pixels a few millimetres apart it would tremble
          #endif
          vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6); vec2 at = vec2(dot(vBy.xz, t) + 500., vWall.y), wide = fwidth(at); float face = floor(dot(vBy.xz, fn.xz) / 7. + .3) + vHouse * 57. + .5;
          vec3 real = vec3(0.);
          if (uReal > 0. || vKind == ${OWN}. && uDay < 1.) {   // also for the lights of the plain look
            #ifdef OWN
            if (vKind == ${OWN}.) { vec2 own = vec2(dot(vBy.xz, t), vWall.y); towerKey = vTower; real = styled(int(vSeed * 255. + .5) + 256 * int(vFront * 64. + .5), floor(vPaint.r * 255. + .5) / 64. + floor(floor(vPaint.g * 255. + .5) / 4.) / 4096., int(vPaint.g * 255. + .5) & 3, own, fwidth(own), face, fn); if (upright && own.y < 0.) { vec4 w_ = texelFetch(uStyle, ${cell(2, '(int(vSeed * 255. + .5) + 256 * int(vFront * 64. + .5))')}, 0); glow = 0.; real = cellar(own, fwidth(own), vec2(0.), w_.a < .3 && w_.g > .06 ? w_.rgb : vec3(.27, .265, .25)); } real = upright ? wallAbove(real, .8, true) : real; }
            else if (upright) real = wallAbove(vPaint, vHouse, false);
            #else
            if (upright) real = wallAbove(at.y < 0. ? cellar(at, wide, run, footOf(at, fn)) : facade(at, wide, face, fn, run), vHouse, vKind == 3.);
            #endif
            
            #ifdef CLOSE
            else real = vPaint * .8;   // roofs are left to the other programs: see tiles() above and pick(); without them this one is ready in half the time
            #else
            else { bool own = vKind > 10.5, lid = abs(fn.y) > .985; real = roof(ddx, ddy, fn, own ? !lid : abs(fn.y) < .8 && vKind != 5.); if (own && lid && vWall.y < 1.) real = mix(real, vPaint, .7); real = vWall.y < 1. ? real * .8 : own ? mix(real, graded(real, .30, 1.18, 1.) * vec3(1.02, 1.01, 1.), above()) : roofAbove(real, vHouse); }
            #endif

            real *= mix(vec3(.16, .19, .27), vec3(1.), uDay);
          }
          if (upright && uReal < 1. && (vKind < 8.5 || vKind == ${OWN}. && texelFetch(uStyle, ${cell(0, '(int(vSeed * 255. + .5) + 256 * int(vFront * 64. + .5))')}, 0).z < 2.5)) {
            vec2 g = at / vec2(3.4, 3.7), f = fract(g), aa = wide / vec2(3.4, 3.7);
            float sharp = 1. - smoothstep(.35, .9, max(aa.x, aa.y)), pane = step(.22, f.x) * step(f.x, .78) * step(.28, f.y) * step(f.y, .8) * step(3., vWall.y);
            diffuseColor.rgb *= 1. - .26 * pane * sharp * uDay;
          }
          diffuseColor.rgb = mix(diffuseColor.rgb, real, uReal); shine *= uReal;
          if (upright && vKind < 8.5 && at.y > 0.) lights(at, wide, face);
          if (uTintOn > 0.) { vec4 t = texture2D(uTint, vec2(vWall.x - uTintBox.x, -vWall.z - uTintBox.y) / uTintBox.z); diffuseColor.rgb = mix(diffuseColor.rgb, pow(t.rgb, vec3(2.2)) * (.7 + .3 * vTone), .8 * t.a * uTintOn); }`)
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(normal + mat3(viewMatrix) * bend * uReal);').replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse *= 1. - veil * uReal; reflectedLight.indirectDiffuse *= shadeAbove();')
        .replace('#include <opaque_fragment>', `diffuseColor.a = mix(uSolid, 1., max(smoothstep(uGlassTo, uGlassTo * 1.25 + 1., length(vViewPosition)), uHole > 0. ? smoothstep(uHole, uHole * 1.5, length(vViewPosition.xy) / max(vViewPosition.z, .1)) : 0.)); if (uHole > 0. && diffuseColor.a < 1.) diffuseColor.a += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))) + REST * .618034) - .5) * min(.25, min(1. - diffuseColor.a, diffuseColor.a - uSolid) * 2.);
          if (shine > 0.) { vec3 v = normalize(vWall - cameraPosition), n = normalize((dot(fn, v) > 0. ? -fn : fn) + warp * (1. - .8 * smoothstep(.5, .9, shine) * uReal * uDay)), r = reflect(v, n); float edge = pow(1. - max(dot(-v, n), 0.), 3.); vec3 mir = mirrored(r), sheet = mir * mix(vec3(1.), .62 * clamp(diffuseColor.rgb / max(dot(diffuseColor.rgb, vec3(.3, .59, .11)), .02), .45, 1.6), step(.2, shine) * (1. - smoothstep(.34, .5, shine)) * aloft() * uReal * uDay), old_ = mix(outgoingLight, sheet, shine * (.34 + .5 * edge));   // from the air a dull metal or tiled roof mirrors the sky in its own colour: the brown roof of the Public Library had turned purple
             float glassy = smoothstep(.5, .9, shine) * uReal * uDay; if (shine > .2 && uReal * uDay > 0.) { float l = max(dot(diffuseColor.rgb, vec3(.3, .59, .11)), .02), low_ = 1. - aloft(), f = .44 + (.56 - .40 * low_) * edge; vec3 tint = mix(vec3(1.), clamp(diffuseColor.rgb / l, .45, 1.6), .75 + .15 * aloft()) * mix(1., clamp(l / .034, .62, 1.55), .7 * aloft());
            mir = mix(mir, uHaze * .15 + vec3(.018, .019, .021), .85 * low_ * (1. - rounded) * (1. - smoothstep(16., 52., vWall.y))); mir = mix(mir, min(mir, uSkyTop * .85), .8 * low_ * (1. - rounded) * smoothstep(.25, .7, r.y)); mir = mix(mir, min(mir, mix(uHaze * .34, uSkyTop * .85, smoothstep(.08, .5, r.y))), .85 * low_ * (1. - rounded) * inStreet());   // seen along a street a pane mirrors the houses across and down the street, not the pale horizon: that made glass milky (job 240)
            float dark_ = 1. - smoothstep(.02, .04, l), wy = fwidth(vWall.y / 3.9), band = smoothstep(.80 - wy, .80 + wy, fract(vWall.y / 3.9)) * (1. - smoothstep(.25, .7, wy)); mir += dot(uHaze, vec3(.3, .59, .11)) * vec3(.67, .64, .60) * dark_ * (.11 + .10 * band) * (1. - low_) * (1. - .7 * rounded); glassy = max(glassy, dark_ * smoothstep(.2, .5, shine) * uReal * uDay);
            mir = mix(mir, vec3(dot(mir, vec3(.3, .59, .11))) * vec3(.99, 1., 1.03), .66 * aloft() * (1. - .45 * rounded));   // from the air real glass is greyer than the sky it mirrors: it is coated, and hazy air lies between
            { float fy_ = vWall.y / 3.9, room = hash(vec3(floor((vBy.x + vBy.z * .7) / 1.7), floor(fy_), floor(vTower * 91.))), seen_ = (1. - smoothstep(.35, 1.1, fwidth(fy_))) * glassy * step(.12, fract(fy_)) * step(fract(fy_), .8); mir = mix(mir, uHaze * .62, .38 * step(.89, room) * seen_); mir += vec3(.115, .095, .055) * step(room, .035) * seen_; }
            { float t = vTower * 6.; vec3 hue = t < 1.5 ? vec3(.74, 1.02, .90) : t < 2.7 ? vec3(.98, 1., 1.02) : t < 3.5 ? vec3(1.22, .98, .70) : t < 4.6 ? vec3(.84, .97, 1.14) : t < 5.3 ? vec3(1.16, 1.17, 1.18) : vec3(.70, .92, 1.34); float own = glassy * step(dot(tint, vec3(1.)), 3.6) * step(tint.r, tint.b * 1.02) * step(.5, abs(vKind - ${OWN}.)); mir = mix(mir, dot(mir, vec3(.3, .59, .11)) * hue * (.72 + .5 * fract(vTower * 37.)), .85 * own); tint = mix(tint, vec3(1.), own); }   // blue glass is rare: green, grey, bronze, blue-grey and silver towers, a few blue, each its own. Which is which is made up. Drawn buildings have their tint from tools/icons/glass_tints.py and keep it.
            { float by_ = near * low_; f = mix(f, clamp(.09 + warp.x * 1.1 + .7 * edge, .04, .9), by_); old_ = mix(old_, outgoingLight * mix(.32, .92, by_) * (1. - f) + mir * tint * f, glassy * (1. - .5 * aloft())); } }   // from the street and close by a pane shows what is behind it, and mirrors more or less from pane to pane (job 203), from the air only half of it, or whole towers become one flat blue without their panes   // glass by day: what lies behind it is dark, and most of what one sees is the mirror image, in the tint of the pane
            outgoingLight = old_ + sunOn(r) * shine * (1. - .85 * glassy * (1. - aloft())); }
          outgoingLight *= mix(1., paneTone, smoothstep(.15, .4, shine) * uReal * uDay * (1. - .55 * rounded));   // panes seen from the air differ (afar() in windows.js), less so where they mirror what really stands there, which breaks from pane to pane by itself
          if (uReal * uDay > 0.) { float l_ = dot(diffuseColor.rgb, vec3(.3, .59, .11)), black = (1. - smoothstep(.012, .05, l_)) * aloft() * uReal * uDay * (1. - abs(fn.y)); if (black > 0.) { float fy = vWall.y / 3.9, wy_ = fwidth(fy), line_ = smoothstep(.78 - wy_, .78 + wy_, fract(fy)) * (1. - smoothstep(.3, .9, wy_)), drawn = step(.80, fract(sin(floor(fy) * 12.9898 + vTower * 78.2) * 43758.5)) * (1. - smoothstep(.5, 1.2, wy_)); outgoingLight += vec3(.50, .52, .55) * black * (.075 * line_ + .022 * drawn + .004); } }   // a black tower from the air: a pale line where each floor slab meets the glass, a floor here and there with its blinds down, and never quite black
          outgoingLight = outgoingLight * (1. - .7 * uReal * min(glow, 1.)) + lampTone * glow * .9;\n#include <opaque_fragment>`);
    };
    this.shadow.receiveShadow = true; this.shadow.renderOrder = -10.5; this.shadow.position.y = .02;
    this.tall = new THREE.Group(); this.near = new THREE.Group(); this.streets = new THREE.Group(); this.icons = new THREE.Group(); this.casts = new THREE.Group(); this.skyline = new THREE.Group(); this.mid = new THREE.Group(); this.large = new Map(); this.landmarks = []; this.flats = [];
    this.bridges = new Bridges(small, (kind, file, extra) => this.ask(kind, file, extra), real.uReal, this.base, real);
    this.object.add(this.sites.object, this.earth.object, this.water, this.boats.object, this.shore.object, this.lanes.object, this.lawns.object, ...(this.newParks ? [this.newParks.object, this.newPlazas.object] : []), this.lawns.high.object, this.lawns.island.object, this.trees.object, this.things.object, this.life.object, this.farCars.object, ...(this.farCity ? [this.farCity.object] : []), this.corners.object, this.places.object, ...(this.grounds ? [this.grounds.object, this.plazas.object] : []), this.fronts.object, this.shops.object, this.signs.object, this.roofs.object, this.famous.object, this.bridges.object, this.streets, this.tall, this.mid, this.near, this.icons, this.casts, this.skyline, this.shadow);
  }
  /** On the Claude page small files are joined into larger ones, and the index says which. */
  ask(kind, file, extra, alone) { const late = extra?.what && !extra.what.plan ? extra.far : kind === 'solids' ? 700 : kind === 'casts' ? 900 : LATER[file], real = f => this.index?.joined?.[f] || f; file = real(file); if (kind === 'fronts') extra = { ...extra, roads: extra.roads && this.base + real(extra.roads), real: this.base + extra.real }; const data = { id: this.next++, kind, url: this.base + file, looks: kind === 'base' ? null : this.base + 'looks.json', by: extra?.cell || file.replace('.json', ''), few: this.small, ...extra };
    const at = kind === 'base' || kind === 'piers' ? 0 : [...file].reduce((a, c) => a + c.charCodeAt(0), 0) % this.workers.length;   // the worker that probably has the file already
    return new Promise((ok, no) => { this.jobs.set(data.id, { ok, no }); if (alone) return alone.send(data); if (this.brief && (kind === 'icons' || kind === 'solids')) return this.brief.send(data); this.queue.push({ data, late, home: this.workers[at], cell: extra?.cell?.split('_').map(Number) }); this.hand(); }); }
  /** How long a piece of work can wait: that is, how far its square is from the place looked at or the camera. What lies behind the camera comes later, as do small things that a house may hide. */
  wait({ data, late, cell }) {
    if (!cell) return late ?? -1; const [i, j] = cell, { x, y, ex, ey } = this.focus, box = [i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL], behind = ((i + .5) * CELL - ex) * (x - ex) + ((j + .5) * CELL - ey) * (y - ey) < 0;
    return Math.min(gap(box, x, y), gap(box, ex, ey)) + (behind ? 1200 : 0) + (data.kind === 'fronts' ? 500 : data.kind === 'far' ? 400 : data.kind === 'lawns' ? 250 : 0);
  }
  /** Gives the workers the most pressing work, and only a little at a time, so that after a jump the new place does not queue behind the old one. What can wait does so until the first squares have been asked for. */
  hand() {
    while (this.queue.length) {
      const free = this.workers.reduce((a, w) => w.load < a.load ? w : a); if (free.load >= (this.small ? 2 : this.workers.length > 2 ? 3 : 5) - .01) return;
      const hurry = this.hurry && !this.drawn && performance.now() < 12000; let best = -1, least = Infinity; this.queue.forEach((q, i) => { const v = this.wait(q); if (v < least && (this.begun || !q.late) && !(hurry && (q.cell ? gap([q.cell[0] * CELL, q.cell[1] * CELL, (q.cell[0] + 1) * CELL, (q.cell[1] + 1) * CELL], this.focus.x, this.focus.y) : v) > (this.arrived || !this.index?.icons ? FIRST : NEAREST))) { least = v; best = i; } }); if (best < 0) return;   // hurry: on a computer, until the drawn buildings stand, only what the first view waits for is worked on, the squares around the place looked at; the rest of the city would take their workers' time
      if (this.small && this.stale(free)) { free.renew(); this.stale(free); }
      const [{ data, home }] = this.queue.splice(best, 1), on = PINNED.has(data.kind) && this.drew || (home.load === free.load ? home : free), cost = this.small ? 1 : COST[data.kind] || 1; if (data.kind === 'icons' || data.kind === 'block') this.drew = on; Object.assign(this.jobs.get(data.id), { on, cost }); on.load += cost; on.send(data);
    }
  }
  /** Phones: has this worker done 14 pieces of work, or 5 for a place over 2.5 km from where the visitor looks now? Then a new one goes on: what the old one left lying about and what the engine made of its program comes back at once, 65 MB on average and up to 100 at the peaks. A slow phone, where a new one needs over 1.5 s for its first answer (`warm`), changes only after 40. */
  stale(w) { const { x, y } = this.focus; if (!w.real) w.done = 0; if (w.done >= (w.warm > 1500 ? 40 : 14) || w.done >= 5 && Math.hypot(w.at.x - x, w.at.y - y) > 2500) return true; if (!w.done) w.at = this.focus; w.done++; return false; }
  /** Are houses still on their way that stand right where you look? */
  get bare() { const { x, y } = this.focus; return !this.begun || !this.drawn || [...this.cells.values()].some(c => c.wait && this.apart(c, x, y) < 1200); }
  /** Tells the worker how much of the drawn buildings the graphics card has taken since the last time; `left` bytes are still in our lists. */
  took(left) { const n = this.came - left - this.gone; if (n > 0 && this.brief?.real) { this.gone += n; this.brief.real.postMessage({ took: n }); } }
  came = 0; gone = 0;
  /** Receives finished parts, a few megabytes for each picture, so that none has to wait for many at once. */
  take(room = 6e6) {
    clearTimeout(this.late); this.late = 0; while (this.inbox.length && room > 0) { const { id, out, size, error, part } = this.inbox.shift(), j = this.jobs.get(id); room -= size || 0; if (part) { this.came += size; this.stand(part); continue; } this.jobs.delete(id); error ? j.no(new Error(error)) : j.ok(out); }
    if (this.inbox.length) this.late = setTimeout(() => this.take(), 50);
  }

  async start(first) {
    const mesh = ({ position, index }, mat, order, size = 2000) => {
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(position, 3)); g.setIndex(new THREE.BufferAttribute(index, 1)); const m = new THREE.Mesh(g, mat); m.renderOrder = order; const t = new Tiled(m, size); t.bridge = 900; free(index); lean(g); this.flats.push(t); m.userData.parts = () => t.parts(); m.userData.tiled = t; return m;
    }, stand = this.stand = async (g, own = true) => {   // cut into tiles by tiling.js; phones get the drawn buildings in several parts
      if (g.styles) { this.styles.uStyle.value.dispose(); this.styles.uStyle.value = table(g.styles, this.small ? 0 : ROOM); }
      let from = performance.now(); const cut = own ? this.cut = [] : null; for (const t of g.tiles) { if (performance.now() - from > 25) { this.changed = true; await breath(); from = performance.now(); } const m = this.solid(t, own ? this.wallOwn : this.wallFar), [x, y, z, r] = t.ball; m.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(x, y, z), r); m.geometry.parts = t.parts; m.geometry.boxes = t.boxes; m.geometry.leans = t.leans; m.geometry.axes = t.axes; lean(m.geometry); if (t.at) { m.position.set(t.at[0], 0, t.at[1]); m.scale.setScalar(t.unit); } m.userData.box = t.box; m.userData.on = true; m.userData.drawn = own; m.userData.size = [t.position, t.wall, t.look, t.spot, t.index].reduce((n, v) => n + v.byteLength, 0); m.frustumCulled = false; if (own) cut.push(m); this.pair(m, own); this.icons.add(m); if (t.famous) m.geometry.gone = t.famous.map(f => { if (f < 0) return null; const own = { parent: m, userData: {} }; this.famous.stand(this.famous.places[f], own); return own; }); } this.changed = true; return cut;
    };
    const base = this.ask('base', 'base.json'); base.catch(() => {});
    this.share = 1; this.index = await fetch(this.base + 'index.json').then(r => r.json());
    this.have = { d: new Set(this.index.d), m: new Set(this.index.m), f: new Set(this.index.f), r: new Set(this.index.r), q: new Set(this.index.q), z: new Set(this.index.z) }; this.lanes.have = new Set(this.index.g); this.farCity?.start(this.index.x); if (!this.small) fetch(this.base + 'w/index.json').then(r => r.ok ? r.json() : {}).then(v => { this.lanes.more = new Set(v.cells || []); this.lanes.yards = new Set(v.yards || []); this.lanes.grounds = new Set(v.grounds || []); this.shopped = new Set(v.shops || []); /* squares of the suburbs with shops, tools/suburbs/shops.py */ }).catch(() => {}); /* streets of the suburbs, see suburb-streets.js */ this.farCars.have = new Set([...this.index.g, ...this.index.v || []]); this.lawns.have = new Set(this.index.l);
    this.roads = fetch(this.base + 'streets.json').then(r => r.json()); this.roads.then(v => this.trees.near.roads = v).catch(() => {});
    const put = async (g, own) => { const cut = await stand(g, own); if (g.high) this.towers.push(g.high); if (g.feet) (this.feet ||= []).push(g.feet); if (g.ground) await this.shops.ground(g.ground, g.lobby, g.names, g.plain); return cut; };
    const next = file => this.ask('solids', file).then(({ solid, high }) => { this.towers.push(...high); for (const q of solid) { const k = q.i + '_' + q.j; this.stands.set(k, q); raise(this.cells.get(k)?.low, q); } this.version++; }).catch(() => {}).then(() => this.small ? this.brief.end() : this.ask('casts', file).then(l => this.thrown(l)).catch(e => console.warn(e))), there = () => { this.drawn = true; this.up?.(); this.hand(); };   // what needs all drawn buildings; what waits until those of the first view stand
    const drawn = (kind, file) => this.ask(kind, file).then(g => put(g, kind === 'icons')).catch(() => {}).then(() => { if (kind === 'icons') { there(); this.whole = true; return next(file); } });
    if (!this.index.icons || this.small) drawn('icons', 'icons.json');
    first?.(); for (const [kind, file] of [['models', 'landmarks.json'], ['buildings', 'tall_nj.json']]) drawn(kind, file);   // the drawn buildings take longest; then the squares around the first view, before anything else is ready
    this.spans = this.bridges.start().catch(e => console.warn('Bridges did not load', e));
    fetch(this.base + 'landmark-names.json').then(r => r.json()).then(v => this.landmarks = v).catch(() => {});
    this.signs.start().catch(() => {}); this.boats.start(this.base).catch(e => console.warn(e));
    this.ask('buildings', 'tall.json').then(g => { const m = this.solid(g); lean(m.geometry); this.tall.add(m); }).catch(() => {});
    if (this.index.icons && !this.small) this.blocks(this.index.icons, put, there).catch(e => console.warn('Some drawn buildings did not load', e)).then(() => { there(); return next('icons.json'); });   // after the small files above, which then don't queue behind it on a slow line
    const b = await base;
    const land = mesh(b.land, this.landMat, -20); await breath(); const parks = mesh(b.parks, this.parkMat, -19); this.water.lands.push(land); this.object.add(land, parks); this.lawns.under(land.userData.parts(), TELL.YARD); this.lawns.under(parks.userData.parts(), TELL.GREEN);
    this.lawns.start().then(v => { const g = mesh(v, this.pierMat, -19.5); this.water.lands.push(g); this.object.add(g); this.lawns.under(g.userData.parts(), TELL.DECK); this.shore.add(this.lawns.rims); }).catch(e => console.warn("The piers did not load", e));
    this.around(mesh, stand);
  }
  /** Computers read the drawn buildings from files by place (tools/icons/parts.mjs). The first `near` of them are what the first view shows: these come first and are shaped by several workers at once, and on a slow line, where they take more than about a second, only the squares nearest to the place looked at are asked for beside them (NEAREST, see hand()).
   *  The others follow, on a slow line only once those stand. The first goes to one of the usual workers, which keeps the faces of all for what comes later, the others to workers of their own that end afterwards. */
  async blocks({ near, files, from, styles }, put, there) {
    const get = f => fetch(this.base + f).then(r => { if (!r.ok) throw new Error(f); return r; }), read = f => get(f).then(r => r.arrayBuffer()), cut = [], shown = [], parts = [], walls = get(styles).then(r => r.json()).then(v => { this.styles.uStyle.value.dispose(); this.styles.uStyle.value = table(v.styles, ROOM); }), first = files.slice(0, near).map(read), asked = performance.now(); Promise.all(first).catch(() => {}).then(() => { this.arrived = performance.now() - asked < 1200; this.hand(); });
    const N = Math.max(1, Math.min(near, (navigator.hardwareConcurrency || 4) - 2)), help = Array.from({ length: N - 1 }, () => this.helper(4000)), one = async (k, bytes, on) => { const b = await bytes, g = await this.ask('block', styles, { part: { bytes: b, k, from: from[k], keeps: !on }, move: [b] }, on); await walls; shown[k] = g.tiles.map(({ box, who }) => ({ box: [...box], who })); parts[k] = g.raw || null; cut[k] = await put(g, true); };
    let k = 0, left = near, rest = null, up; const stand = new Promise(ok => up = ok), ends = on => on || !help.length || this.arrived ? files.length : near;   // which of them this worker may take: on a slow line the usual one has other work by then
    await Promise.all([null, ...help].map(async on => { while (k < ends(on)) { if (k >= near && !this.arrived) { await stand; if (k >= ends(on)) return; } const i = k++; if (i >= near) rest ||= files.slice(near).map(read); await one(i, i < near ? first[i] : rest[i - near], on); if (i < near && !--left) { there(); up(); } } }));
    this.cut = cut.flat(); await this.ask('whole', styles, { part: { parts, shown: shown.flat() }, move: parts.flatMap(p => p ? [p.faces.buffer] : []) }); this.whole = true;
  }
  /** The rest of the metro area: land, parks, main roads, county lines, towns and tall buildings. It comes after the city, which needs none of it. */
  async around(mesh, stand) {
    const json = f => fetch(this.base + f).then(r => { if (!r.ok) throw new Error(f); return r.json(); }), unpack = v => { const pts = []; let x = 0, y = 0; for (let q = 0; q < v.length; q += 2) pts.push([(x += v[q]) / 10, (y += v[q + 1]) / 10, 0]); return pts; };
    const flat = (lines, mat, order) => { const m = ribbon(lines, mat); m.renderOrder = order; m.frustumCulled = false; this.object.add(m); };
    await Promise.allSettled([
      this.small ? null : this.ask('base', 'crossings.json').then(b => { const land = mesh(b.land, this.landMat, -20.1, 10000); this.water.lands.push(land); this.object.add(land); }),   // strips where streets cross water, whose bridges only the photo shows
      this.ask('base', 'wide.json').then(b => { const land = mesh(b.land, this.landMat, -20.2, 10000); this.water.lands.push(land); this.object.add(land, mesh(b.parks, this.parkMat, -19.2, 10000)); }),
      json('roads.json').then(async v => { await this.spans; const all = []; for (let i = 0; i < v.length; i++) { const [kind, , ...line] = v[i]; for (const pts of this.bridges.ashore(unpack(line))) all.push({ pts, half: kind ? 7 : 11 }); if (i % 400 === 399) await breath(); } await breath(); flat(all, this.roadMat, -15.5); }),
      json('counties.json').then(v => { flat(v.lines.map(r => ({ pts: unpack(r), half: 5 })), this.countyMat, -13); this.counties = v.names; }),
      json('towns.json').then(v => this.towns = v.map(([name, x, y, people]) => ({ name, x: x / 10, y: y / 10, people })).sort((a, b) => b.people - a.people)),
      this.ask('buildings', 'tall_metro.json', { size: 20000 }).then(g => stand(g, false)),
    ]);
    this.changed = true;
  }
  solid({ position, wall, look, spot, home, index }, material = this.wallFar) {
    const g = new THREE.BufferGeometry(), four = v => new THREE.BufferAttribute(v, 4, true);
    g.setAttribute('position', new THREE.BufferAttribute(position, position.length / wall.length * 4)); g.setAttribute('wall', four(wall)); g.setAttribute('look', four(look)); g.setAttribute('spot', new THREE.BufferAttribute(spot, 2)); if (home) g.setAttribute('home', new THREE.BufferAttribute(home, 1)); g.setIndex(new THREE.BufferAttribute(index, 1));
    const m = new THREE.Mesh(g, material); m.castShadow = m.receiveShadow = true; m.renderOrder = -39; return m;   // before the ground, see floored()
  }

  /** Once the graphics card has a part of a square, forget its numbers here: 140 of 170 MB. lend() can still ask for its shape. */
  lighten(m) {
    const { gl } = this.earth, { attributes: { position, wall, look, spot, home }, index } = m.geometry; for (const a of [wall, look, spot, home]) if (a) once(a);
    for (const [a, bound] of [[position, gl.ARRAY_BUFFER_BINDING], [index, gl.ELEMENT_ARRAY_BUFFER_BINDING]]) a.onUpload(function () { this.there = gl.getParameter(bound); this.type = this.array.constructor; free(this.array); this.array = null; });
    return m;
  }
  /** Fetches the corners and triangles of a part back from the graphics card, for the last three parts asked for and for two seconds. */
  lend(m) {
    const { gl } = this.earth, both = [m.geometry.attributes.position, m.geometry.index], back = m => { this.lent.delete(m); for (const a of [m.geometry.attributes.position, m.geometry.index]) if (a.there) { free(a.array); a.array = null; } }; this.lent ||= new Set();
    if (!both[0].array || !both[1].array) for (const a of both) { gl.bindBuffer(gl.COPY_READ_BUFFER, a.there); gl.getBufferSubData(gl.COPY_READ_BUFFER, 0, a.array = new a.type(a.count * a.itemSize)); gl.bindBuffer(gl.COPY_READ_BUFFER, null); }
    this.lent.delete(m); this.lent.add(m); if (this.lent.size > 3) back(this.lent.values().next().value); clearTimeout(this.lending); this.lending = setTimeout(() => this.lent.forEach(back), 2000);
  }
  /** Where a ray (of a THREE.Raycaster) meets the houses, the nearest first. */
  struck(ray) {
    const hits = [], box = new THREE.Box3(), high = Math.min(1, this.scale ?? 1);
    for (const m of [...this.near.children, ...this.mid.children]) { const { on, box: b, whole } = m.userData; if (!on || !ray.ray.intersectsBox(box.set(box.min.set(b[0], -1, -b[3]), box.max.set(b[2], b[4] * high + 1, -b[1])))) continue; this.lend(m); const was = m.geometry.groups; m.geometry.groups = whole; m.raycast(ray, hits); m.geometry.groups = was; }
    return hits.sort((a, b) => a.distance - b.distance);
  }
  /** Remember the box around a mesh, as [x, y, x, y, height] of the map: cull() draws it only when that is in sight. */
  boxed(m) {
    m.userData.box = boxOf(m.geometry.attributes.position.array, m.geometry.index.array, m.position); m.userData.on = true; m.frustumCulled = false; return m;
  }
  /** Prepares walls of towers or drawn buildings for dress(): from afar all of it is drawn as one. */
  pair(m, own) { m.material = own ? [this.wallNew, this.wallOwn] : [this.wallMat, this.wallFar]; m.userData.lists = [m.geometry.groups = [{ start: 0, count: m.geometry.index.count, materialIndex: 1 }], []]; }
  /** A mesh of only the triangles `list` of another one, walls before roofs. */
  some(m, list) { const g = new THREE.BufferGeometry(), part = m.clone(), { list: own, parts } = sort(m.geometry.attributes.position.array, list, [0]); for (const [name, a] of Object.entries(m.geometry.attributes)) g.setAttribute(name, a); g.setIndex(once(new THREE.BufferAttribute(own, 1))); part.geometry = g; part.userData = {}; this.boxed(part); g.parts = parts; g.boxes = Float32Array.from(part.userData.box); this.pair(part, m.material === this.wallOwn); const [x0, y0, x1, y1, h] = part.userData.box, { x, z } = part.position; g.boundingSphere = new THREE.Sphere(new THREE.Vector3((x0 + x1) / 2 - x, h / 2, -(y0 + y1) / 2 - z), Math.hypot(x1 - x0, y1 - y0, h) / 2); return part; }
  /** A part of a square, in 3 x 3 tiles. The shape from afar comes first in its list of triangles, tall buildings before low ones, then the full shape of each tile (see Pile.done() in shapes.js). Which of them to draw is written into its groups anew for each picture, and for each shadow map. */
  levels(m, { tiles, tall, big, far, front, turned, turned2 }) {
    const { x, z } = m.position; let box = [Infinity, Infinity, -Infinity, -Infinity, 0]; for (let t = 0; t < 9 * T; t += T) { tiles[t] += x; tiles[t + 2] += x; tiles[t + 1] -= z; tiles[t + 3] -= z; box = box.map((v, k) => (k < 2 ? Math.min : Math.max)(v, tiles[t + k])); }
    const g = m.geometry, own = m.userData = { tiles, tall, big, far, front, box, turned, turned2, on: true, whole: [{ start: 0, count: far, materialIndex: 1 }], lists: [0, 1].map(() => ({ all: Array.from({ length: front ? 56 : 36 }, () => ({ start: 0, count: 0, materialIndex: 0 })), used: [] })) };
    m.material = [this.wallMat, this.wallFar]; g.groups = own.whole; m.frustumCulled = false; g.boundingSphere = new THREE.Sphere(new THREE.Vector3((box[0] + box[2]) / 2 - x, box[4] / 2, -(box[1] + box[3]) / 2 - z), Math.hypot(box[2] - box[0], box[3] - box[1], box[4]) / 2);
  }
  /** Before each picture: draw only the houses in sight, those close by in their full shape. (x, y) is the place looked at from D metres away. */
  cull(camera, x, y, D) {
    if (this.inbox.length) this.take(); this.casts.visible = false; this.skyline.visible = true;
    const e = camera.position, { cover, view, scale } = this, { planes } = view.setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), low = D < 1500 && e.y < 250 && !(scale < .999) && this.glass.uSolid.value > .98;
    this.eye = { x: e.x, y: -e.z, h: e.y }; this.relief?.update(this.eye, this.earth.amount > .5 && !this.earth.quiet && !this.modest && !(scale < .999)); this.crisp = .35 * this.earth.gl.drawingBufferHeight * camera.projectionMatrix.elements[5]; this.look = { x, y, D }; if (low) cover.look(e.x, -e.z, e.y, (i, j) => this.cells.get(i + '_' + j)?.low, this.version); else cover.on = false;
    const high = Math.min(1, scale ?? 1), sees = (b, at = 0) => within(planes, b[at], b[at + 1], b[at + 2], b[at + 3], b[at + 4] * high) && !cover.box(b[at], b[at + 1], b[at + 2], b[at + 3], b[at + 4]);
    const flat = [0, 0, 0, 0, 22], squat = low && ((b, at) => { for (let k = 0; k < 4; k++) flat[k] = b[at + k]; return cover.box(flat[0], flat[1], flat[2], flat[3], 22); });   // low houses are at most that high
    // Further away than this a pixel covers more than 12 cm of a wall, wherever in the picture it is, and closeUp() in facade.js has nothing to say.
    const P = camera.projectionMatrix.elements, reach = .06 * this.earth.gl.drawingBufferHeight * P[5] * (1 + P[0] ** -2 + P[5] ** -2), plain = (b, at = 0) => Math.hypot(Math.max(b[at] - e.x, 0, e.x - b[at + 2]), Math.max(b[at + 1] + e.z, 0, -e.z - b[at + 3]), Math.max(0, e.y - b[at + 4] * high)) > reach;
    const drawn = this.drawnHere ||= new Map(), blocks = this.farCity?.on, small = blocks ? BIG : 3900; drawn.clear();   // with the blocks of far-city.js behind them, the houses themselves can end sooner
    for (const group of [this.near, this.mid]) for (const m of group.children) {
      const u = m.userData, list = u.lists[0]; list.used.length = 0; m.geometry.groups = list.used; if (group === this.near && group.visible && u.on) { const k = `${m.position.x / CELL}_${-m.position.z / CELL}`, all = u.box[2] - u.box[0] > 1100 && Math.hypot(gap(u.box, e.x, -e.z), e.y) <= small ? 2 : 1; if (!(drawn.get(k) > all)) drawn.set(k, all); }   /* for far-city.js */ if (!(m.visible = u.on && sees(u.box))) continue;
      const far = Math.hypot(gap(u.box, e.x, -e.z), e.y), rest = far > (blocks ? this.farCity.tall : 10500) ? 'tall' : far > (group === this.near ? small : 7800) ? 'big' : 'far';   // small houses cover less than two pixels there
      this.pick(u, list, D, far < (low ? 9000 : 6000), sees, group === this.near && D < 1500 ? 350 + D * .35 : -1, rest, squat, plain); if (u.turned && far > 2000) this.back(u, list, rest, far);
    }
    this.farCity?.update(camera, planes, this.earth.amount > .5 && !this.earth.quiet && !(scale < .98) && !(this.tint.uTintOn.value > 0), drawn);
    let spare = !this.small ? 0 : this.drawn ? 3e6 : 12e6, left = 0;   // on phones, some of those out of sight go to the graphics card with each picture too, so that their lists are not kept here; the worker is told, see portion() in city-worker.js
    this.distant(sees); for (const m of this.icons.children) { m.visible = m.userData.on && !m.userData.away && sees(m.userData.box); if (m.userData.simple) { m.visible = false; continue; } if (m.visible) this.dress(m, plain, sees); else if (spare > 0 && m.geometry.index.array) { spare -= m.userData.size; m.visible = true; m.geometry.groups = NOTHING; } if (this.small && m.geometry.index.array) left += m.userData.size; } this.took(left); for (const t of this.flats) t.pick(sees); this.bridges.cull(cover); const { land, x: X, z: Z } = this.lawns.island; if (land) land.visible = !cover.box(X - 95, -Z - 95, X + 95, 95 - Z, 22);
  }
  /** Towers and drawn buildings, each for itself: only what is in sight, written into list `k` (the shadows need one of their own, since the view's is still in use), and the walls close by get the program that shows what is in their windows; those of famous buildings step aside for the detail. `less`: 0 for all of it, 1 without what is too thin to be seen, 2 without small faces, 3 only the large ones. Shadows and the mirror leave out level roofs: light that comes in there meets a wall before it leaves the house, and from below nobody sees them. The picture from above, list 4, is of roofs, and of walls only where they lean. */
  dress(m, plain, sees, k = 1, less = this.afar(m.userData.box), sun = null, eye = this.eye) {
    const { parts, boxes, gone, leans, axes } = m.geometry, B = boxes.length / 5, S = axes ? 56 : 24, list = m.geometry.groups = m.userData.lists[k] ||= [], far = plain(m.userData.box), by = this.shown ||= []; let n = 0;
    let apart = false; const put = (start, count, by) => { if (!count) return; const last = list[n - 1]; if (n && !apart && last.materialIndex === by && start - last.start - last.count < (this.small || k === 5 ? 3000 : k === 1 ? GAP : GAP2)) { last.count = start + count - last.start; return; } const g = list[n++] ||= {}; g.start = start; g.count = count; g.materialIndex = by; apart = false; };   // a few hundred triangles out of sight cost less than another call, but never those of a famous building that has stepped aside
    for (let i = 0; i < B; i++) by[i] = k === 1 && gone?.[i]?.userData.away ? -2 : B > 1 && !sees(boxes, i * 5) ? -1 : far || plain(boxes, i * 5) ? 1 : 0;
    if (axes && k !== 4 && less < 4) {   // the walls that surely look outwards, without those at the back
      const faces = this.facing(boxes, axes, by, k === 2 && sun, eye); for (let s = 0; s < 4; s++) for (let q = 0; q < 4; q++) for (let i = 0, at = (12 + s * 4 + q) * 2; i < B; i++, at += S) if (by[i] >= 0) { if (faces[i] >> s & 1) put(parts[at], parts[at + 1], by[i]); } else if (by[i] === -2 && parts[at + 1]) apart = true;
    }
    for (let q = less; q < 12 - 2 * less; q++) if (k === 1 || k > 3 || q !== 5 && q !== 6 && q !== 8 && q !== 11) for (let i = 0, at = q * 2; i < B; i++, at += S) if (by[i] >= 0 && (k !== 4 || q > 3 || leans?.[i])) put(parts[at], parts[at + 1], q < 4 ? by[i] : 1); else if (by[i] === -2 && parts[at + 1]) apart = true;
    list.length = n;
  }
  /** Which of the four sides of each building the eye can see, as four bits; or, given the way to the sun, which look away from it: a shadow map draws no others. Walls may be off the ways in `axes` by 3.5 degrees (OFF in outward.js), so 4 are allowed for. */
  facing(b, axes, by, sun, eye) {
    let out = this.faces; if (!(out?.length >= axes.length)) out = this.faces = new Uint8Array(Math.max(1024, axes.length)); if (!sun && !eye) return out.fill(15); const { x, y, h } = eye || {}; for (let i = 0, o = 0; i < axes.length; i++, o += 5) { if (!(by[i] >= 0)) continue; const c = Math.cos(axes[i]), s = Math.sin(axes[i]);
      if (sun) { const l = Math.hypot(sun.x, sun.z) * .07 + 1e-6, u = c * sun.x + s * sun.z, w = c * sun.z - s * sun.x; out[i] = (u < l ? 1 : 0) | (w < l ? 2 : 0) | (u > -l ? 4 : 0) | (w > -l ? 8 : 0); continue; }
      const wide = (b[o + 2] - b[o]) / 2, deep = (b[o + 3] - b[o + 1]) / 2, dx = x - b[o] - wide, dz = b[o + 1] + deep - y; if (Math.hypot(Math.max(0, Math.abs(dx) - wide), Math.max(0, Math.abs(dz) - deep), Math.max(0, h - b[o + 4])) < this.crisp * WHOLE) { out[i] = 15; continue; } const more = .07 * (Math.hypot(dx, dz) + wide + deep), p = Math.abs(c) * wide + Math.abs(s) * deep + more, q = Math.abs(s) * wide + Math.abs(c) * deep + more, u = c * dx + s * dz, w = c * dz - s * dx; out[i] = (u > -p ? 1 : 0) | (w > -q ? 2 : 0) | (u < p ? 4 : 0) | (w < q ? 8 : 0);
    } return out;
  }
  /** From SKYLINE on the simple shapes for the skyline stand in for the drawn buildings, tile by tile, as soon as the graphics card has them. Those tiles are marked as `simple`. */
  distant(sees, from = SKYLINE, to = Infinity) {
    let room = 1;   // the small pictures for the glass send no more than one to the graphics card at a time
    const { pair, parts } = this.halves ||= { pair: [0, 1].map(() => ({ start: 0, count: 0 })), parts: [] };
    const { x, y, h } = this.eye, high = Math.min(1, this.scale ?? 1), off = b => Math.hypot(gap(b, x, y), Math.max(0, h - b[4] * high)); for (const m of this.skyline.children) {
      const { box, tiles } = m.userData, { starts, index, groups } = m.geometry, here = !index.array, seen = sees(box); let n = 0, open = false; for (let i = 0; i < tiles.length; i++) {
        const u = tiles[i].userData, far = off(u.box); if (!(u.simple = far > this.crisp * from && here)) { open = false; continue; } if (!seen || far > to || !sees(u.box)) continue;
        faced(starts[i], { x: x - (u.box[0] + u.box[2]) / 2, z: (u.box[1] + u.box[3]) / 2 - y }, Math.min(.5, Math.hypot(u.box[2] - u.box[0], u.box[3] - u.box[1]) / far / Math.PI / 2), pair, parts, starts[i][SECTORS + 1]); if (parts.length > 1 && parts[0].start > parts[1].start) parts.reverse();   // no walls at the back
        for (const { start, count } of parts) { const last = groups[n - 1]; if (open && start - last.start - last.count < 900) last.count = start + count - last.start; else { const g = m.userData.all[n]; g.start = start; g.count = count; groups[n++] = g; } open = true; }   // a few out of sight cost less than another call
      }
      if (!here && seen && off(box) > this.crisp * (from === SKYLINE ? from - 1.2 : from) && (from === SKYLINE || room-- > 0)) { groups[0] = m.userData.all[0]; groups[0].count = 0; n = 1; } groups.length = n; m.visible = n > 0;
    }
  }
  /** How little of what is in this box can be seen, as `less` for dress(): 1 where a pixel covers more than 70 cm of it, so that parapets and narrow strips don't show, 2 where it covers more than 1.7 m, 3 from SKYLINE on. `rough` is for pictures with larger pixels. */
  afar(b, rough = 1) { const { x, y, h } = this.eye, d = Math.hypot(gap(b, x, y), Math.max(0, h - b[4] * Math.min(1, this.scale ?? 1))) * rough; return d > this.crisp * SKYLINE ? 3 : d > this.crisp * 2.4 ? 2 : d > this.crisp ? 1 : 0; }
  /** Takes the simple shapes of the drawn buildings: those that throw their shadows from afar, see casts.js, which nothing else ever shows, and those for the skyline, see skyline.js, which stand in for a tile far away. */
  thrown(list) {
    const look = [new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, shadowSide: THREE.BackSide })]; this.casts.visible = false;
    for (const g of list) if (g.which) { const m = this.solid(g, [this.wallOwn]); m.castShadow = m.frustumCulled = m.visible = false; m.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6); lean(m.geometry); m.geometry.starts = g.starts; m.userData.all = [...g.which, ...g.which].map(() => ({ start: 0, count: 0, materialIndex: 0 })); m.userData.box = g.box; m.userData.tiles = g.which.map(i => this.cut[i]); this.skyline.add(m); }
    for (const { at: [x, z], unit, rough, position, index, starts, box } of list.filter(g => !g.which)) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(position, 4)); g.setIndex(new THREE.BufferAttribute(index, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6); lean(g); g.starts = starts; g.pair = [0, 1].map(() => ({ start: 0, count: 0, materialIndex: 0 })); const m = new THREE.Mesh(g, look); m.position.set(x, 0, z); m.scale.setScalar(unit); m.castShadow = true; m.frustumCulled = false; m.userData.box = box; m.userData.rough = rough; this.casts.add(m); } this.changed = true;
  }
  /** Before each shadow map: only what can throw a shadow into it, in its full shape right where you look, and else as from afar. `step`: how many metres each of its pixels covers; `way`: towards the sun; `falls`: whether the shadow of what is in a box can be seen. From afar the drawn buildings have simple shapes for this, and of those only the walls that face away from the sun. */
  shade({ planes }, step = 0, way, falls) {
    const { D } = this.look, less = step > 2 || D > this.crisp * 2.9 ? 2 : step > .6 || D > this.crisp ? 1 : 0, high = Math.min(1, this.scale ?? 1), sees = (b, at = 0) => within(planes, b[at], b[at + 1], b[at + 2], b[at + 3], b[at + 4] * high) && (!falls || falls(b, at));
    for (const m of this.near.children) { const u = m.userData; m.visible = u.on && sees(u.box); const list = u.lists[1]; list.used.length = 0; m.geometry.groups = list.used; if (!m.visible) continue; if (D < 1800 || !u.turned) this.pick(u, list, D, true, sees, D < 900 ? 150 : -1, D < 1800 ? 'far' : 'tall', undefined, undefined, this.small ? 0 : GAP2); else { for (const g of list.all) g.materialIndex = 1; shaded(u.turned, way, list.all, list.used); } if (D < 1800 && step > .8 && u.turned2 && !this.small) this.lee(u, list, way); }
    const simple = this.casts.visible = (step > .7 || D > 1100) && this.casts.children.length > 0; for (const m of this.icons.children) { m.visible = !(simple && m.userData.drawn) && sees(m.userData.box); if (m.visible) this.dress(m, () => true, sees, 2, less, way); }
    const rough = (step > 2.4 || D > 3000) && this.casts.children.some(m => m.userData.rough); if (simple) for (const m of this.casts.children) if (m.visible = m.userData.rough === rough && sees(m.userData.box)) shaded(m.geometry.starts, way, m.geometry.pair, m.geometry.groups, m.geometry.starts[SECTORS + 1]);
  }
  /** For the shadow of a square in a map whose pixels cover 80 cm or more: only the walls that face away from the sun, with outlines that forgive 2.8 m, and all low houses as they are, instead of what pick() has chosen if that is more. */
  lee(u, list, way) {
    const { all, used } = this.shadowed ||= { all: Array.from({ length: 3 }, () => ({ start: 0, count: 0, materialIndex: 1 })), used: [] }, work = l => l.reduce((n, g) => n + g.count, 0) + l.length * 3000; shaded(u.turned2, way, all, used);
    if (u.far > u.big) { all[2].start = u.big; all[2].count = u.far - u.big; used.push(all[2]); } if (work(used) < work(list.used)) { list.used.length = 0; used.forEach((g, i) => { Object.assign(list.all[i], g); list.used.push(list.all[i]); }); }
  }
  /** The houses of a square far away in a few calls, without the walls at the back and with fewer corners, instead of what pick() has chosen if that is more: often half of a square is out of sight. */
  back(u, list, rest, far) {
    const { box: b } = u, { x, y } = this.eye, way = { x: x - (b[0] + b[2]) / 2, z: (b[1] + b[3]) / 2 - y }, wide = Math.min(.5, Math.hypot(b[2] - b[0], b[3] - b[1]) / far / Math.PI / 2), work = l => l.reduce((n, g) => n + g.count, 0) + l.length * 3000, { all, used } = this.behind ||= { all: Array.from({ length: 3 }, () => ({ start: 0, count: 0, materialIndex: 1 })), used: [] }, those = rest === 'tall' ? u.turned : u.turned2;
    faced(those, way, wide, all, used, those[SECTORS + 1]); if (rest === 'far' && u.far > u.big) { all[2].start = u.big; all[2].count = u.far - u.big; used.push(all[2]); }
    if (work(used) < work(list.used)) { list.used.length = 0; used.forEach((g, i) => { list.all[i].start = g.start; list.all[i].count = g.count; list.all[i].materialIndex = 1; list.used.push(list.all[i]); }); }
  }
  /** Is this so near to the eye that a pixel covers less than 80 cm of it? */
  close(b, at) { const { x, y, h } = this.eye; return Math.hypot(Math.max(b[at] - x, 0, x - b[at + 2]), Math.max(b[at + 1] - y, 0, y - b[at + 3]), Math.max(0, h - b[at + 4])) < this.crisp * 1.15; }
  /** Write the triangles to draw of one part into `list`: tiles nearer than `full` to the place looked at in their full shape, the others as `rest` says: 'far', 'big' without small houses, or 'tall' ones only. */
  pick(u, list, D, fine, sees, full, rest, squat, plain = () => true, join = 0) {
    const { tiles } = u, { x, y } = this.look, put = (start, count, by) => { if (!count) return; const last = list.used[list.used.length - 1]; if (last && last.materialIndex === by && start >= last.start + last.count && start - last.start - last.count <= join) { last.count = start + count - last.start; return; } /* `join`: as GAP2 above, for shadows and mirror */ const g = list.all[list.used.length]; g.start = start; g.count = count; g.materialIndex = by; list.used.push(g); };
    if (D >= 2000) full = -1; if (!fine) return put(0, u[rest], 1); const some = this.chosen ||= new Uint8Array(9), by = this.drawnBy ||= [];
    for (let k = 0, t = 0; k < 9; k++, t += T) { some[k] = 0; if (tiles[t] > tiles[t + 2] || !sees(tiles, t)) continue; by[k] = plain(tiles, t); some[k] = tiles[t + 12] && this.close(tiles, t) && Math.hypot(Math.max(tiles[t] - x, 0, x - tiles[t + 2]), Math.max(tiles[t + 1] - y, 0, y - tiles[t + 3])) < full ? 2 : squat && squat(tiles, t) ? 3 : 1; }
    for (let q = 5; q <= (rest === 'tall' ? 5 : rest === 'big' ? 7 : 9); q += 2) for (let k = 0, t = q; k < 9; k++, t += T) if (some[k] === 1 || some[k] === 3 && q < 6) { const walls = u.front && full > 0 && !by[k] ? u.front[(q - 5) / 2 * 9 + k] : 0; put(tiles[t], walls, 0); put(tiles[t] + walls, tiles[t + 1] - walls, 1); }   // outside the city there is one shape only, with its walls first
    for (let k = 0, t = 11; k < 9; k++, t += T) if (some[k] === 2) { const walls = by[k] ? 0 : tiles[t + 2]; put(tiles[t], walls, 0); put(tiles[t] + walls, tiles[t + 1] - walls, 1); }
  }
  /** What the mirror of the water shows: other houses than the camera sees. Before cull(), which chooses anew. */
  seen(sight, D, inland) {
    this.look ||= { x: 0, y: 0, D }; const high = Math.min(1, this.scale ?? 1), { x, y } = this.eye || this.look, sees = (b, at = 0) => within(sight.planes, b[at], b[at + 1], b[at + 2], b[at + 3], b[at + 4] * high) && !inland?.(b, at, high);
    for (const group of [this.near, this.mid]) for (const m of group.children) {
      const u = m.userData, list = u.lists[1], far = gap(u.box, x, y); list.used.length = 0; m.geometry.groups = list.used; if (!(m.visible = u.on && far < 7000 && sees(u.box))) continue;
      this.pick(u, list, D, group === this.near && far < 2500, sees, D < 700 ? 150 : -1, group === this.near && far < (this.small ? 1200 : 700) && D < 700 ? 'far' : 'tall', undefined, undefined, this.small ? 0 : GAP2); if (u.turned && !this.small && far > 700) this.back(u, list, 'tall', far);   // low houses hardly show from further away
    }
    if (this.eye) this.distant(sees, SKYLINE * .5, 9000); for (const m of this.icons.children) { const b = m.userData.box; m.visible = gap(b, x, y) < 9000 && sees(b); if (m.userData.simple) { m.visible = false; continue; } if (m.visible) this.dress(m, () => true, sees, 3, this.eye ? Math.max(1, this.afar(b, 2.5)) : 1); }   // a pixel of the mirror covers two of the view across and four up and down, and ripples smear it
  }
  /** One side of the picture of all that stands around `from`, for mirror.js: with roofs, coarser the further away, as each of its pixels covers three times as much as one of the view. Before cull(), which chooses anew. */
  about(sight, from, side, half) {
    if (!this.eye) this.eye = { x: from.x, y: -from.z, h: from.y }; this.look ||= { x: from.x, y: -from.z, D: 1000 }; const high = Math.min(1, this.scale ?? 1), { cover } = this, x = from.x, y = -from.z, hides = cover.on && Math.abs(cover.x - x) + Math.abs(cover.y - y) + Math.abs(cover.h - from.y) < 30, reach = Math.min(1600 + from.y * 9, 4500);
    const sees = (b, at = 0) => within(sight.planes, b[at], b[at + 1], b[at + 2], b[at + 3], b[at + 4] * high) && !(hides && cover.box(b[at], b[at + 1], b[at + 2], b[at + 3], b[at + 4])), rough = this.crisp / (side * .35) * (1 + Math.min(from.y / 400, .8));   // a pixel covers 70 cm at so many metres; from high up less will do
    if (!half) for (const group of [this.near, this.mid]) for (const m of group.children) {
      const u = m.userData, list = u.lists[1], far = Math.hypot(gap(u.box, x, y), from.y * .5); list.used.length = 0; m.geometry.groups = list.used; if (!(m.visible = u.on && far < reach && sees(u.box))) continue; const rest = far > 1300 ? 'tall' : far > 500 ? 'big' : 'far';
      this.pick(u, list, 1e4, group === this.near && far < 2500, sees, -1, rest, undefined, undefined, GAP2); if (u.turned && far > 500) this.back(u, list, rest, far);
    }
    if (!half) return; this.skyline.visible = true; this.distant(sees, SKYLINE / rough / (from.y < 40 ? 1 : 1.7), reach * 1.5); for (const m of this.icons.children) { const b = m.userData.box; m.visible = !m.userData.simple && gap(b, x, y) < reach && sees(b); if (m.visible) this.dress(m, () => true, sees, 5, from.y < 45 ? this.afar(b, rough) : Math.max(2, this.afar(b, rough * 1.7)), null, { x, y, h: from.y }); }
  }
  /** The roofs in a square around (x, y), for open-sky.js, which looks at them from above. `step`: how many metres a pixel covers there. `rest`, `less`: which houses and how simple, as in pick() and dress(), for very wide squares. */
  above(x, y, size, step, rest = 'far', less = step > 3 ? 1 : 0) {
    this.look ||= { x, y, D: size }; const r = size / 2 + 20, sees = (b, at = 0) => b[at] < x + r && b[at + 2] > x - r && b[at + 1] < y + r && b[at + 3] > y - r;
    for (const m of this.near.children) { const u = m.userData, list = u.lists[1]; list.used.length = 0; m.geometry.groups = list.used; if (m.visible = u.on && sees(u.box)) this.pick(u, list, 1e4, true, sees, -1, rest); }
    this.skyline.visible = false; for (const m of this.icons.children) if (m.visible = sees(m.userData.box)) this.dress(m, () => true, sees, 4, less);
  }

  /** Load what is near (x, y) and drop what is far. `reach` is how far the view needs detail. */
  /** Large buildings alone, around the squares that show every building. */
  updateLarge(x, y, D) {
    const on = D < AFAR; this.mid.visible = on; this.tall.visible = !on; if (!on) return;
    const R = Math.min(D * 1.6 + 5000, this.small ? 14000 : 26000), n = Math.ceil(R / CELL), cx = Math.floor(x / CELL), cy = Math.floor(y / CELL), want = [];
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const d = Math.hypot((i + .5) * CELL - x, (j + .5) * CELL - y), file = `${Math.floor(i / 12)}_${Math.floor(j / 12)}`; if (d < R && this.have.f.has(file)) want.push([d, i + '_' + j, i, j, file]);
    }
    want.sort((a, b) => a[0] - b[0]); const now = performance.now(); let fresh = 0;
    for (const [, k, i, j, file] of want) {
      let c = this.large.get(k); if (c) { c.used = now; continue; } if (++fresh > 40) break;
      this.large.set(k, c = { used: now, mesh: null });
      this.ask('packed', `f/${file}.json`, { cell: k, ox: i * CELL, oy: j * CELL, tops: this.roofed(i, j), facts: this.told(i, j), shapes: this.shaped(i, j) }).then(g => {
        if (c.dead || !g.index.length) return; const m = c.mesh = this.lighten(this.solid(g)); m.castShadow = false; m.position.set(i * CELL, 0, -j * CELL); this.levels(m, g); this.mid.add(m); this.changed = true;
      }).catch(() => this.large.delete(k));
    }
    for (const [k, c] of this.large) if (c.used < now) { if (this.large.size > want.length * 1.4) { c.dead = true; this.large.delete(k); if (c.mesh) { this.mid.remove(c.mesh); c.mesh.geometry.dispose(); } } }
    for (const [k, c] of this.large) if (c.mesh) { const all = this.near.visible && this.cells.get(k); c.mesh.userData.on = !(all && all.wait === 0 && all.on); }
  }
  /** Where the colours of the roofs outside the city are, see tools/photo/roofs.py; phones do without. */
  /** The list of what is known about the houses of Hudson County and Newark, for squares there; phones do without. */
  told(i, j) { return this.small ? undefined : known(i, j) ? this.base + (this.index.joined?.['fronts-nj.json'] || 'fronts-nj.json') : this.shopped?.has(i + '_' + j) ? `${this.base}w/f_${Math.floor(i / 6)}_${Math.floor(j / 6)}.json` : undefined; }
  /** What the worker needs for the houses of a square outside the city: the colours of the roofs, and near the Hudson what else is known, with the streets they stand on. */
  outside(i, j) { const tops = this.roofed(i, j), shapes = this.shaped(i, j), facts = this.told(i, j), e = `e/${Math.floor(i / 24)}_${Math.floor(j / 24)}.json`, doors = this.small ? undefined : this.base + (this.index.joined?.[e] || e); if (facts && !known(i, j)) return Promise.resolve({ tops, facts, doors, shapes, streets: `${this.base}w/${Math.floor(i / 6)}_${Math.floor(j / 6)}.json` }); /* a square of the suburbs with shops: the worker reads its streets itself */ return facts ? this.roads.then(all => ({ tops, facts, doors, shapes, lanes: lanes(all, i, j, CELL) }), () => ({ tops, facts, doors, shapes, lanes: new Float32Array(0) })) : { tops, doors, shapes }; }
  /** What the federal laser scan says of the houses' shapes (scanned.js), for squares of northern New Jersey; phones do without. */
  shaped(i, j) { const f = `${Math.floor(i / 6)}_${Math.floor(j / 6)}`, file = `q/${f}.json`; return !this.small && this.have.q.has(f) ? this.base + (this.index.joined?.[file] || file) : undefined; }
  roofed(i, j) { const f = `${Math.floor(i / 24)}_${Math.floor(j / 24)}`, file = `r/${f}.json`; return !this.small && this.have.r.has(f) ? this.base + (this.index.joined?.[file] || file) : undefined; }
  /** Trees for a square outside the city: measured, where the federal laser scan was read (tools/trees/crowns.py, files z/), else from the photo of it, see suburb-trees.js. Null if there is no photo to be had. */
  async plant(k, i, j) {
    const block = `m/${Math.floor(i / 6)}_${Math.floor(j / 6)}.json`; if (!this.have?.m.has(block.slice(2, -5)) || !suburban(i, j)) return null;
    const seen = `${Math.floor(i / 2)}_${Math.floor(j / 2)}`; if (this.have.z.has(seen)) try { const file = `z/${seen}.json`, all = await (this.woods ||= new Map()).get(seen) || await fetch(this.base + (this.index.joined?.[file] || file)).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); this.woods.set(seen, all); if (this.woods.size > 6) this.woods.delete(this.woods.keys().next().value); if (all[k]) return felled(await unzip(all[k])); } catch (e) { console.warn('No measured trees for a square outside the city', e); }
    try {
      await this.earth.start(); const sheet = `${Math.floor(i / 4)}_${Math.floor(j / 4)}`, own = this.earth.levels.find(l => l.from === 1).sheets.has(sheet) && `${this.base}p/1/${sheet}.webp`, far = `${Math.floor(i / 16)}_${Math.floor(j / 16)}`, last = own || this.earth.levels.find(l => l.from === 2).sheets.has(far) && `${this.base}p/2/${far}.webp`, land = [Math.abs(i + .5) < 23.5 && j > -25 && j < 20 && 'base.json', !(Math.abs(i + .5) < 22 && j > -24 && j < 19) && 'wide.json'].filter(Boolean).map(f => this.base + (this.index.joined?.[f] || f));   // the first ends, and the other begins, in the middle of a square
      const from = photo => this.ask('grove', block, { cell: k, wood: { from: photo, hurry: !!own, i, j, land, roads: (this.lanes.have.has(k) || this.lanes.more?.has(k)) && (this.lanes.have.has(k) ? `${this.base}g/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json` : `${this.base}w/${Math.floor(i / 6)}_${Math.floor(j / 6)}.json`), sub: !this.lanes.have.has(k), hazy: this.earth.state((i + .5) * CELL, (-j - .5) * CELL) === 1 || this.earth.abroad((i + .5) * CELL, (j + .5) * CELL) === 'ct23' } }); if (this.earth.open('usgs')) try { return await from(null); } catch { /* the federal photo is out of reach: our own coarser one, if it covers this place */ }
      return last ? await from(last) : null;   // from the coarsest one only the thick woods come, but none where there are no trees
    } catch (e) { console.warn('No trees for a square outside the city', e); return null; }
  }
  /** `modest`: without the small things in the streets, signs, shops, cars and people that move. A phone that closed the map before gets this, see careful.js: from the air it looks nearly the same. */
  update(x, y, reach, D, camera) {
    this.focus = { x, y, ex: camera.position.x, ey: -camera.position.z }; if (!this.have) return; this.at = null; this.updateNear(x, y, reach, D); this.updateLarge(x, y, D); this.things.update(x, y, D, this.earth.amount > .5 && !this.earth.quiet && !this.modest, Date.now() / 1000); this.roofs.update(D); this.roofLife?.update(D);
    this.fronts.update(x, y, D, !this.modest && this.earth.amount > .5 && !this.earth.quiet && !(this.scale < .98) && (this.glass.uSolid.value > .98 || this.blocked), this.have.d, this.lanes.have, this.blocked || 0);
    this.shops.update(D, this.fronts.object.visible && this.signs.object.visible, this.fronts.most); if (this.shops.changed) { this.shops.changed = false; this.changed = true; }
    for (const [k, c] of this.cells) if (c.low?.[0]) { const [i, j] = k.split('_').map(Number), gap = Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)); if (gap > 900) { free(c.low[0]); c.low[0] = null; } }   // the finest map takes most of the room, and is of use only close by
    if (!this.begun) { this.begun = true; this.hand(); }
  }
  updateNear(x, y, reach, D) {
    const far = reach > 5e4; this.near.visible = this.streets.visible = !far; if (far) return;   // whole-city view
    const want = [], R = Math.min(reach, !this.small ? 5200 : D < 900 ? 1800 : 2300), n = Math.ceil(R / CELL), cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);   // low down on a phone only the large houses show from further away
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const dx = Math.max(i * CELL - x, 0, x - (i + 1) * CELL), dy = Math.max(j * CELL - y, 0, y - (j + 1) * CELL), d = Math.hypot(dx, dy);
      if (d < R) want.push([d, i, j]);
    }
    want.sort((a, b) => a[0] - b[0]); const now = performance.now();
    for (const [, i, j] of want.slice(0, this.small ? 14 : 36)) {
      const k = i + '_' + j; let c = this.cells.get(k);
      if (!c) this.cells.set(k, c = this.load(k, i, j)); c.used = now;
    }
    for (const c of this.cells.values()) { const on = c.used === now; if (on !== c.on) { c.on = on; for (const [, m] of c.parts) { m.userData.on = on; if (m.material === this.streetMat) m.visible = on; } } }   // the others are only kept in case one comes back
    const limit = this.small ? Math.min(want.length, 14) + 2 : 45;
    if (this.cells.size > limit) for (const [k, c] of [...this.cells].sort((a, b) => a[1].used - b[1].used).slice(0, this.cells.size - limit)) this.drop(k, c);
  }
  load(k, i, j) {
    const c = { used: 0, parts: [], names: [], wait: 0, i, j };   // wait: building files still on their way
    const keep = (group, m) => { if (c.dead) m.geometry.dispose(); else { group.add(m); c.parts.push([group, m]); m.userData.on = c.on !== false; this.changed = true; } };
    const stand = (kind, file, more) => ++c.wait && Promise.resolve(more).then(more => this.ask(kind, file, { cell: k, ox: i * CELL, oy: j * CELL, ...more })).then(g => {
      c.wait--; if (kind === 'city') c.high = g[0]?.high; const low = kind === 'city' ? g[0]?.low : g.low; if (low) { c.low = both(c.low, low); raise(c.low, this.stands.get(k)); this.version++; } for (const part of kind === 'city' ? g : [g]) { if (!part.index.length) continue; const m = this.lighten(this.solid(part)); m.position.set(i * CELL, 0, -j * CELL); m.updateMatrixWorld(); if (kind === 'city') this.famous.take(m, i, j, l => { const own = this.some(m, l); keep(this.icons, own); return own; }); this.levels(m, part); keep(this.near, m); }
    }).catch(() => this.cells.delete(k));
    if (this.have.d.has(k)) stand('city', `d/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, this.small ? null : Promise.all([this.roads, this.rails ||= fetch(this.base + 'rails.json').then(r => r.json()).catch(() => ({}))]).then(all => ({ lanes: Float32Array.from(all.flatMap(v => [...lanes(v, i, j, CELL)])) }), () => null));   // the streets and railways, for the yards
    const block = `${Math.floor(i / 6)}_${Math.floor(j / 6)}`; if (this.have.m.has(block) && !(this.have.d.has(k) && this.index.mixed && !this.index.mixed.includes(k))) stand('packed', `m/${block}.json`, this.outside(i, j));   // all other buildings
    this.roads.then(all => {
      const list = all[k]; if (!list) return;
      const wet = new Map(), over = this.index.wet?.[k] || []; for (let q = 0; q < over.length; q += 3) wet.get(over[q])?.push(over[q + 1], over[q + 2]) || wet.set(over[q], [over[q + 1], over[q + 2]]);
      const lines = list.flatMap(([kind, name, ...v], l) => {
        const pts = []; let x = 0, y = 0; for (let q = 0; q < v.length; q += 2) { x += v[q]; y += v[q + 1]; pts.push([x / 10, y / 10, 0]); }
        if (name && pts.length > 1) { const m = pts.length >> 1, a = pts[m - 1], b = pts[m]; if (Math.hypot(b[0] - a[0], b[1] - a[1]) > 45) c.names.push({ name, major: kind < 2, x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2, tx: b[0] - a[0], ty: b[1] - a[1] }); }
        const half = [9, 7, 4.5][kind] ?? 4.5; return wet.has(l) ? split(pts, wet.get(l)).map(([pts, on]) => ({ pts, half: half + on * WET })) : { pts, half };
      });
      return this.spans.then(() => { const m = ribbon(lines.flatMap(l => this.bridges.ashore(l.pts).map(pts => ({ ...l, pts }))), this.streetMat); m.renderOrder = -15; keep(this.streets, m); });
    }).catch(() => {});
    return c;
  }
  /** How far a place is from a loaded square, so that lists need not look into all of them. */
  apart(c, x, y) { return gap([c.i * CELL, c.j * CELL, (c.i + 1) * CELL, (c.j + 1) * CELL], x, y); }
  /** Once the map stands still, make the shapes of all that stands in a street, one at a time, and let the graphics card translate its programs, so that the first walk does not stop for them. */
  async warm(ready, scene) {
    const rest = () => new Promise(r => window.requestIdleCallback ? requestIdleCallback(r, { timeout: 400 }) : setTimeout(r, 60)), parts = [[this.things, [...THINGS.keys()].filter(q => THINGS[q].draw)], [this.life, LIVE], [this.things.cars.fleet, CARS], [this.life.cars, CARS], [this.fronts, [...FRONTS.keys()]], ...this.lawns.small ? [] : [[this.lawns, [...Array(LAWNS).keys()]]]];
    for (const [part, kinds] of parts) for (const q of kinds) { await rest(); await part.kind(q); }
    while (ready.waiting) await new Promise(ok => setTimeout(ok, 200));   // what is in sight comes first
    for (const o of scene.children.flatMap(o => o === this.object ? [...o.children] : [o])) { await rest(); await ready.prepare(o); }
  }
  /** For slow devices: draw this share of the trees, things, fronts and passers-by, 0 to 1. */
  spare(share) { this.share = share; this.bridges.most = share; this.lanes.most = share; /* suburb-yards.js: yards go with the first step that takes things away */ if (this.relief) this.relief.most = share; this.trees.most = this.things.most = this.fronts.most = this.places.most = share; if (this.grounds) this.grounds.most = this.plazas.most = share; this.life.whole ??= this.life.budget; this.life.budget = this.life.whole * share; }
  /** Height of the city building or landmark tower at a place, 0 where there is none, to the nearest 5 m. */
  over(x, y) {
    const i = Math.floor(x / CELL), j = Math.floor(y / CELL); if (!this.at?.high || this.at.i !== i || this.at.j !== j) this.at = { i, j, high: this.cells.get(i + '_' + j)?.high };
    const { high } = this.at, X = Math.floor(x / STEP), Y = Math.floor(y / STEP); let top = high ? high[Math.floor((y - j * CELL) / STEP) * WIDE + Math.floor((x - i * CELL) / STEP)] * 2 : 0;
    for (const t of this.towers) { let a = 0, b = t.length / 3; while (a < b) { const m = a + b >> 1, k = m * 3; if (t[k] < X || t[k] === X && t[k + 1] < Y) a = m + 1; else b = m; } if (t[a * 3] === X && t[a * 3 + 1] === Y) top = Math.max(top, t[a * 3 + 2]); } return top;
  }
  /** How far the house that stands at a place goes on toward the camera, with its neighbours unless they are much higher; 0 where there is none. */
  own(from, x, y) {
    let dx = from.x - x, dy = -from.z - y, d = 0; const far = Math.hypot(dx, dy), high = this.over(x, y); if (high < 4 || far < 1) return 0; dx /= far; dy /= far;
    for (; d < far; d += STEP) { const h = this.over(x + dx * d, y + dy * d); if (h < 4 || h > high * 1.3 + 6) break; } return d;
  }
  /** Does a city building or landmark tower stand between the camera and a place on the ground, or `foot` metres above it? Looked for from `start` metres on, from there to the camera. With `keep` the famous buildings are not in the way: people came to look at them. */
  hidden(from, x, y, foot = 0, start = STEP * 2, keep = false) {
    let dx = from.x - x, dy = -from.z - y; const far = Math.hypot(dx, dy), rise = (from.y - foot) / Math.max(far, 1); dx /= far; dy /= far;
    for (let d = Math.max(start, STEP * 2); d < far; d += STEP) {
      const h = foot + d * rise, X = x + dx * d, Y = y + dy * d; if (h > 420) return false; if (this.over(X, Y) > h + 3 && !(keep && FAMOUS.some(p => Math.hypot(p.x - X, p.y - Y) < p.r))) return true;
    }
    return keep && this.over(from.x, -from.z) > from.y + 3;   // never from inside a house
  }
  drop(k, c) { c.dead = true; this.version++; for (const v of c.low || []) free(v); for (const [g, m] of c.parts) { g.remove(m); m.geometry.dispose(); } this.cells.delete(k); }
  /** How solid buildings look, 0 to 1, up to `reach` metres from the camera. Further off they stay solid, and with a `hole` also what lies further than that from the middle of the view (the tangent of the angle). */
  see(solid, reach, hole = 0) {
    this.wallMat.alphaToCoverage = this.wallFar.alphaToCoverage = this.wallOwn.alphaToCoverage = this.wallNew.alphaToCoverage = this.wallPlain.alphaToCoverage = solid < 1; this.roofs.see(solid); this.roofLife?.see(solid); this.famous.see(solid);   // while it is on, the graphics card also draws the walls behind other walls: a third more time on a laptop
    this.glass.uSolid.value = solid; this.glass.uGlassTo.value = reach; this.glass.uHole.value = hole;
  }
  set squash(v) { this.scale = this.near.scale.y = this.tall.scale.y = this.mid.scale.y = this.icons.scale.y = this.casts.scale.y = this.skyline.scale.y = this.roofs.object.scale.y = this.bridges.object.scale.y = Math.max(v, .001); }
}
