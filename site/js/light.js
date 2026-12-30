// One light for everything: the colours of sun, shade and air at each hour, haze between the houses, and sharp shadows close by.
//
// The shader code goes into three.js's own building blocks, so every material that the sun lights, or that fades into the haze, takes it by itself.
// Materials written from scratch use AIR and the values in `light`, which railway.js hands on in `shared`. In the plain look all of this is switched off.
import * as THREE from 'three';
import { FILM, camera } from './picture.js';
import { small } from './small.js';

/** On computers every place gets the share of the sky it really sees, from the houses around it (see SHARE below and open-sky.js). Phones, and `?sky=0` in the address, keep the light from before. */
export const SKYSHARE = !small && !!globalThis.location && new URLSearchParams(globalThis.location.search).get('sky') !== '0';

const vec = (...v) => ({ value: new Float32Array(v) });   // plain numbers are not copied for each material, so changing them once is enough
/** Kept as it is when three.js copies a material's values: one texture for all. */
/** Half the width of the sun, as metres of soft edge for each metre between a thing and its shadow. The real one is .0047; a little more, by eye, so that it shows. */
const SUN = '.0062';
export const held = () => { const t = new THREE.ExternalTexture(); t.clone = () => t; return t; }, heldArray = () => { const t = new THREE.DataArrayTexture(); t.clone = () => t; return t; };
/** uAir: colour of the air, and how much of it lies in a metre. uAirSun: what the sun adds when one looks towards it, and how far the realistic look is switched on. uAirFrom: metres of perfectly clear air before the haze begins, how much light the street lamps give, and how much one looks from above, 0 to 1: there the depth of a street shows as a gentle darkening toward its ground. uSunWay: direction of the sun. uSkyTop: the sky overhead. uTone: the light on open ground, 1 at noon. uOpen, uOpenBox, uAround: see open-sky.js. uClose: from places in the wide shadow map to the close one; its last four numbers are for the camera at rest, see TwoShadows.rest(). uStill: takes back the shift of finer.js for what moves by itself. */
export const light = { uAir: vec(0, 0, 0, 0), uAirSun: vec(0, 0, 0, 0), uAirFrom: vec(0, 0, 0), uSunWay: vec(0, 1, 0), uSkyTop: vec(.1, .27, .58), uTone: vec(1, 1, 1), uOpen: { value: held() }, uOpenBox: vec(0, 0, 0, 0), uAround: vec(0, 1, 0, 0), ...camera, uClose: vec(0, 0, 0, 0, -9, -9, 0, 0, 0, 0, 0, 0), uStill: vec(0, 0), uSky: { value: held() }, uSkyAt: vec(1, 0, 0, 1.15), uCloud: vec(0, 0, 0, 0), uWeather: vec(0, 0, 0, 0), uRound: { value: heldArray() }, uRoundAt: vec(0, 0, 0, 0, 0, 0, 0, 0), uDeep: small ? vec(0, 0, 0, 0) : vec(.18, .12, .05, .38) };   // uSky, uSkyAt: see SHARE

/** Shader code: aired(colour, ray) puts the air between here and there in front of a colour; the ray goes from the eye to the place, in metres. */
export const AIR = `${FILM}
  uniform vec4 uAir, uAirSun, uCloud, uDeep, uWeather; uniform vec3 uSunWay; uniform vec3 uAirFrom;
  // The weather of the moment, see weather.js. snowOn(): how much snow lies on a surface at a place, up being 1 for level ground; it comes in patches first. wetOn(): how much darker rain makes it.
  float snowOn(vec3 w, float up) { if (uWeather.z <= 0.) return 0.; vec2 p = w.xz; float n = .5 + (1. - smoothstep(150., 700., distance(w, cameraPosition))) * (.13 * sin(p.x * .61 + 1.7 * sin(p.y * .43)) + .12 * sin(p.y * 1.13 + 1.3 * sin(p.x * .87 + 1.)) + .07 * sin(p.x * 3.1 + p.y * 2.3)); return smoothstep(n * .85, n * .85 + .30, uWeather.z * 1.15) * min(uWeather.z * 2.5, 1.) * smoothstep(.45, .85, up); }
  float wetOn(float up) { return 1. - uWeather.y * mix(.10, .34, clamp(up, 0., 1.)); }
  // The shade of clouds, seen from the air: how much of the sun reaches a place, a little over 1 in the clear and down to half under the middle of a cloud. The clouds are made up: soft heaps one to two kilometres wide, 700 m up, drifting the way the sky's clouds do. uCloud: where they have drifted to, and how strong (0 in the street, on phones and at night).
  float cloudSun(vec3 w) {
    if (uCloud.z <= 0.) return 1.; vec2 p = (w.xz - uSunWay.xz / max(uSunWay.y, .12) * (700. - w.y)) / 900. + uCloud.xy;
    float n = sin(p.x * 1.7 + 1.3 * sin(p.y * 1.1 + .6)) + sin(p.y * 2.3 + 1.7 * sin(p.x * .9 + 2.1)) + .6 * sin((p.x + p.y) * 3.1 + sin(p.x * 2.7 - p.y)) + .18 * sin(p.x * 11. + 3. * sin(p.y * 7.));
    return 1. + uCloud.z * (.025 - .17 * smoothstep(.9, 1.8, n)); }
  float screensAt(vec2 w) { vec2 q = w - vec2(-2990., -3095.); q = vec2(dot(q, vec2(.8726, .4885)), dot(q, vec2(.4885, -.8726))) / vec2(75., 190.); float d = dot(q, q); return d > 24. ? 0. : uAirFrom.y * (exp(-d * 1.2) + .22 * uAirFrom.z * exp(-d * .22)); }   // after dark: how much light Times Square's screens throw here; from the air one also sees how it spreads
  float inStreet() { return clamp(1. - 3.3 * uAirFrom.z, 0., 1.); }   // 1 for who stands down there, 0 from the air
  float clearTo(float d) { return exp(-max(d - uAirFrom.x, 0.) * uAir.w); }
  vec3 aired(vec3 c, vec3 ray) { if (uAir.w <= 0.) return c; float d = length(ray), s = max(dot(ray, uSunWay) / max(d, .001), 0.); s *= s; s *= s; return mix(c, uAir.rgb + uAirSun.rgb * s * s, 1. - clearTo(d)) + uAirSun.rgb * (s * uFilm.w * .22); }`;
/** Shader code. openAt(place): how much of the sky one sees from there, 1 in the open, less between houses and under trees.
 *  reflected(direction, rough): what a shiny thing mirrors: the sky with its clouds, the houses along this very street and the dark road, taken from one small picture of everything around the camera. rough: 0 a mirror, car paint or glass, to 1 satin. Direction in the map's axes, pointing away from the thing; the result is light, like outgoingLight, before film(). Without the sun's own spot of light. One read of a texture.
 *  Every Lambert material has both. Code placed in '#include <common>' comes before them and has to announce them first: `vec3 reflected(vec3 r, float rough);`. */
/** Shader code for SKYSHARE. The sky as a place sees it, kept in the picture uSky for the square uOpenBox: four quarters of the horizon, turned like Manhattan's streets (two along the cross streets, two along the avenues).
 *  For each quarter, how high the houses stand in the way, as the cosine of that angle seen from the ground (lower half of the picture), and how high their tops are (upper half, like the heights in open-sky.js).
 *  From these the horizon at any height follows: it sinks in a straight line until it reaches the tops. So a wall is darker at its foot only where something stands across, a roof knows the tower beside it, and a place above all roofs sees everything.
 *  skyShare(place, normal, warm, yard): the share of sky light a face gets there, 1 in the open; `warm` is the share it gets from walls that stand in the sun instead; `yard` is 1 where the ground below is shut in on all sides, a court or a shaft, where no street lamp stands. uSkyAt: metres in a pixel, 1 when the picture is there, half a pixel, and how much brighter everything is made so that the picture as a whole keeps its brightness.
 *  openAt(place) is the same for level ground, with the shade of trees, and never quite dark, since walls hand light on to each other. Two reads of a texture, a third for the trees below 45 m. */
const SHARE = `uniform sampler2D uSky; uniform vec4 uSkyAt;
  float skyShare(vec3 w, vec3 n, out float warm, out float yard) {
    warm = 0.; yard = 0.; vec2 q = (w.xz - uOpenBox.xy) * uOpenBox.z, e = abs(q - .5); float k = uOpenBox.w * uSkyAt.y * (1. - smoothstep(.40, .5, max(e.x, e.y))); if (k <= 0.) return 1.;
    vec2 p = vec2(q.x, clamp(1. - q.y, uSkyAt.z, 1. - uSkyAt.z) * .5); vec4 c = textureLod(uSky, p, 0.), top = textureLod(uSky, p + vec2(0., .5), 0.); top *= top * 450.;
    vec4 t = sqrt(1. / max(c * c, vec4(.0004)) - 1.) * clamp(1. - w.y / max(top, vec4(.5)), 0., 1.), sn = t * inversesqrt(1. + t * t), vis = mix(1. - sn, 1. - sn * sn, clamp(n.y, 0., 1.));   // what a wall loses grows with the sine of the angle, what level ground loses with its square
    const vec2 D0 = vec2(.8726, .4885), D1 = vec2(-.4885, .8726); vec2 a = n.xz * .8, s = normalize(uSunWay.xz + 1e-4); float b = n.y * .6 + .17;
    vec4 wt = max(vec4(dot(a, D0), dot(a, D1), -dot(a, D0), -dot(a, D1)) + b, 0.) + .001, lit = max(vec4(-dot(s, D0), -dot(s, D1), dot(s, D0), dot(s, D1)), 0.); float all = wt.x + wt.y + wt.z + wt.w;
    warm = k * dot(wt * (1. - vis), lit) / all; yard = k * (1. - smoothstep(.05, .22, dot(c, c) * .25)); return mix(1., dot(wt, vis) / all, k); }
  /** 1 on the ground right at the foot of a wall, 0 from about four metres away: how far off the nearest thing stands that hides the sky, from its height and the angle it is seen at. */
  float footAt(vec3 w) {
    vec2 q = (w.xz - uOpenBox.xy) * uOpenBox.z, e = abs(q - .5); float k = uOpenBox.w * uSkyAt.y * (1. - smoothstep(.40, .5, max(e.x, e.y))) * (1. - smoothstep(1.2, 2.4, uSkyAt.x)); if (k <= 0.) return 0.;
    vec2 p = vec2(q.x, clamp(1. - q.y, uSkyAt.z, 1. - uSkyAt.z) * .5); vec4 c = textureLod(uSky, p, 0.), top = textureLod(uSky, p + vec2(0., .5), 0.); top *= top * 450.;
    vec4 far = top * c * inversesqrt(max(1. - c * c, vec4(.0004))) + 40. * (1. - smoothstep(2.5, 5., top)); return k * (1. - smoothstep(.7, 4.2, min(min(far.x, far.y), min(far.z, far.w)))); }
  float leafAt(vec3 w) {
    if (w.y > 45.) return 1.; vec2 q = (w.xz - uOpenBox.xy) * uOpenBox.z, e = abs(q - .5); float k = uOpenBox.w * (1. - smoothstep(.40, .5, max(e.x, e.y))); if (k <= 0.) return 1.;
    vec4 t = textureLod(uOpen, vec2(q.x, (1. - q.y) * uAround.y), 0.); return 1. - k * .32 * t.b * (1. - smoothstep(.5, 1.05, w.y / max(t.a * t.a * 450., 2.))); }
  float openAt(vec3 w) { float warm, yard, o = mix(.42, 1., skyShare(w, vec3(0., 1., 0.), warm, yard)); return mix(o, sqrt(o), uAirFrom.y) * leafAt(w); }   // at night the light on the ground comes from the lamps, which stand in the streets: only yards stay dark
`;
export const OPEN = `uniform sampler2D uOpen; uniform vec4 uOpenBox, uAround;
${SKYSHARE ? SHARE : `  float openAt(vec3 w) {
    vec2 q = (w.xz - uOpenBox.xy) * uOpenBox.z, e = abs(q - .5); float k = uOpenBox.w * (1. - smoothstep(.40, .5, max(e.x, e.y))); if (k <= 0.) return 1.;
    vec4 t = textureLod(uOpen, vec2(q.x, (1. - q.y) * uAround.y), 0.); return mix(1., mix(t.r, 1., smoothstep(0., 1., w.y / max(t.g * t.g * 450., 4.))) * (1. - .32 * t.b * (1. - smoothstep(.5, 1.05, w.y / max(t.a * t.a * 450., 2.)))), k); }
`}  vec3 reflected(vec3 r, float rough) {
    if (uAround.x <= 0.) return mix(vec3(.10), uAir.rgb, smoothstep(-.1, .1, r.y)); vec2 p = r.xz / (abs(r.x) + abs(r.y) + abs(r.z)); if (r.y < 0.) p = (1. - abs(p.yx)) * vec2(p.x < 0. ? -1. : 1., p.y < 0. ? -1. : 1.);
    vec3 c = textureLod(uOpen, vec2((floor(rough * 4. + .5) + .5 + p.x * uAround.w) * uAround.z, mix(uAround.y, 1., .5 + p.y * uAround.w)), 0.).rgb; return c * c * 2.; }
${small ? 'float roundHere(vec3 p) { return 0.; } vec3 around(vec3 p, vec3 r, float blur) { return reflected(r, min(blur * .2, 1.)); } vec3 mirrorAt(vec3 p, vec3 r, float rough) { return reflected(r, rough); }' : `  uniform highp sampler2DArray uRound; uniform vec4 uRoundAt[2];
  float roundHere(vec3 p) { float w = uRoundAt[0].w + uRoundAt[1].w; return w <= 0. ? 0. : w * (1. - smoothstep(.55, 1., distance(p, cameraPosition) / (240. + 5. * max(cameraPosition.y, 0.)))); }
  vec4 sideways(vec3 q, float set, float blur) {   // the six sides of a box lie one after another in the picture, first those of set 0, then those of set 1
    vec3 a = abs(q); vec2 v; float m, f; if (a.x >= a.y && a.x >= a.z) { m = a.x; f = q.x > 0. ? 0. : 1.; v = vec2(q.x > 0. ? -q.z : q.z, -q.y); } else if (a.y >= a.z) { m = a.y; f = q.y > 0. ? 2. : 3.; v = vec2(q.x, q.y > 0. ? q.z : -q.z); } else { m = a.z; f = q.z > 0. ? 4. : 5.; v = vec2(q.z > 0. ? q.x : -q.x, -q.y); }
    float rim = exp2(blur) / 1024.; return textureLod(uRound, vec3(clamp(v / max(m, 1e-6) * .5 + .5, rim, 1. - rim), f + set * 6.), blur); }
  vec3 follow(vec3 p, vec3 r, float blur, vec3 from_, float set) {   // goes along the ray from p until it is behind what one saw in that direction from where the picture was taken, then looks closer in between
    vec3 o = p - from_; float t = .8 + .012 * length(o), from = 0., gap = 1., end = 0.;
    for (int k = 0; k < 15; k++) { vec3 q = o + r * t; float l = length(q), g = sideways(q, set, 0.).a - l; if (g < -.25 - .015 * l) { end = -g; break; } from = t; gap = max(g, .01); t = t * 1.5 + .8; }
    if (end > 0.) for (int k = 0; k < 4; k++) { float m = mix(from, t, clamp(gap / (gap + end), .08, .92)); vec3 q = o + r * m; float g = sideways(q, set, 0.).a - length(q); if (g < 0.) { t = m; end = -g; } else { from = m; gap = g; } }
    if (end > 0.) blur = max(blur, min(log2(1. + max(end - .03 * t - .5, 0.) / t * 60.), 5.));   // still far behind what the picture shows: the ray went where one could not see, so only the tone of what is around there
    return sideways(end > 0. ? o + r * t : r.y < -.002 ? o - r * (p.y / r.y) : r, set, blur).rgb; }
  vec3 around(vec3 p, vec3 r, float blur) {   // an old set of pictures melts into a new one
    vec4 a = uRoundAt[0], b = uRoundAt[1]; vec3 c = a.w > 0. ? follow(p, r, blur, a.xyz, 0.) : vec3(0.); return b.w > 0. ? mix(c, follow(p, r, blur, b.xyz, 1.), b.w / (a.w + b.w)) : c; }
  vec3 mirrorAt(vec3 p, vec3 r, float rough) { float k = roundHere(p); vec3 c = k < 1. ? reflected(r, rough) : vec3(0.); return k > 0. ? mix(c, around(p, r, max(rough * 7., log2(max(length(abs(dFdx(r)) + abs(dFdy(r))) * 240., 1.)))), k) : c; }`}`;

{
  const C = THREE.ShaderChunk, put = (name, from, to) => { if (!C[name].includes(from)) throw new Error(`three.js has changed: ${name}`); C[name] = C[name].replace(from, to); };
  C.fog_pars_vertex += '\n#ifdef USE_FOG\n\tvarying vec3 vAirAt;\n#endif'; C.fog_vertex += '\n#ifdef USE_FOG\n\tvAirAt = mvPosition.xyz;\n#endif';
  C.fog_pars_fragment += `\n#ifdef USE_FOG\n\tvarying vec3 vAirAt;\n${AIR}\n#endif`;
  // Far off everything fades into the sky as it is in that direction, or a line would show at the horizon when the sun is low. The fog is mixed in screen colours.
  put('fog_fragment', 'gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );', `if (fogFactor > 0.) {
      vec3 far = vAirAt * mat3(viewMatrix); float s = max(dot(normalize(far), uSunWay), 0.); s *= s; s *= s; gl_FragColor.rgb = mix(gl_FragColor.rgb, pow(pow(fogColor, vec3(2.2)) + uAirSun.rgb * s * s * uAirSun.w, vec3(1. / 2.2)), fogFactor); }`);
  // Things in the light of the sun, and the ground, water and streets, which say FILMED, go through the film. Layers drawn with plain materials do not.
  C.opaque_fragment = `#ifdef USE_FOG
      #if defined( LAMBERT ) || defined( FILMED )
        outgoingLight = film(outgoingLight);
      #endif
      outgoingLight = aired(outgoingLight, vAirAt * mat3(viewMatrix));
    #endif\n` + C.opaque_fragment;
  C.lights_lambert_pars_fragment += `\n#ifdef USE_FOG\n${OPEN}\n#endif`;
  // The light of the sky: less of it between houses and under trees, more from the side where the sun is, so that things in the shade keep their form, and little low down, where the road takes it away.
  // What faces away from the sun looks at the houses across the street that stand in it, and gets some of their light back: warm, and more of it higher up, where more of them is lit.
  C.lights_fragment_end = `#if defined( LAMBERT ) && defined( RE_IndirectDiffuse ) && defined( USE_FOG )
      { vec3 face = geometryNormal * mat3(viewMatrix), here = cameraPosition - vViewPosition * mat3(viewMatrix); ${SKYSHARE ? `float warm = 0., yard = 0., free = 1.; if (uOpenBox.w > 0.) { free = mix(.36 + .07 * uFrame.z, 1., skyShare(here + face * mix(1.4 + .8 * uSkyAt.x, .3, clamp(face.y, 0., 1.)), face, warm, yard)) * leafAt(here + face * 1.4); }
        irradiance *= 1. + (min(uSkyAt.w, 9.) - 1.) * uOpenBox.w * (1. - uAirFrom.y); if (uSkyAt.w > 9.) { irradiance = vec3(3.2) * free * free / diffuseColor.rgb * .3; reflectedLight.directDiffuse *= 0.; }` : 'float free = uOpenBox.w > 0. ? openAt(here + face * 1.4) : 1.;'} irradiance *= pow(free, 1. + (.7 + uDeep.x) * uAirFrom.z); irradiance *= 1. - uDeep.y * uFrame.z * (1. - abs(face.y)) * (.5 - .5 * dot(face.xz, normalize(uSunWay.xz + 1e-4))); reflectedLight.directDiffuse *= 1. + uDeep.w * uFrame.z;   /* seen from a plane, walls turned away from the sun and the gaps between towers are far darker than the eye in the street finds them */ { float low_ = inStreet() * (1. - abs(face.y)) * (1. - smoothstep(0., .5, here.y)) * step(-.3, here.y); irradiance *= 1. - .42 * low_; reflectedLight.directDiffuse *= 1. - .16 * low_; }   /* contact shade: the lowest hand of a wall, a stoop, a car or a planter sees the ground instead of the sky */ { float glow = inStreet() * (1. - uAirFrom.y); reflectedLight.directDiffuse *= 1. + .26 * glow; irradiance *= 1. - .04 * glow; }   /* the glow of a sunny street: what the sun hits stands out more against the shade (job 254) */ { float cloud = cloudSun(here); irradiance *= cloud;${small ? '' : ' { float away = smoothstep(1800., 6500., length(vViewPosition)) * uCloud.w; irradiance *= 1. - .10 * away; reflectedLight.directDiffuse *= 1. + .5 * away; }'} reflectedLight.directDiffuse *= (1. - ${SKYSHARE ? '.40' : '.55'} * uAirFrom.z * (1. - free)) * cloud; }
        if (uFilm.y > 0.) {
          irradiance *= 1. + uFilm.y * (.30 * dot(face.xz, uSunWay.xz) - ${SKYSHARE ? '.15' : '.40'} * exp(-1.7 * max(here.y + .1, 0.)) * (1. - .7 * max(face.y, 0.)));
          irradiance *= 1. + (uFilm.y - uAirFrom.y) * inStreet() * vec3(.82, 1., 1.22) * (1. - abs(face.y)) * (.34 - .14 * dot(face.xz, uSunWay.xz));   // in a street by day walls stay light in the shade, for they see the bright ground and each other, and the road below them is the dark part
          #if NUM_DIR_LIGHTS > 0
            ${SKYSHARE ? `irradiance += directionalLights[0].color * mix(vec3(.40, .30, .21), vec3(.37, .31, .25), uFrame.z) * (uFilm.y * warm * (.55 + 1.45 * uFrame.z) * smoothstep(-.02, .12, uSunWay.y) * min(.35 + .032 * max(here.y, 0.), 1.));   // the wall across the street stands in the sun: its warm light on what faces it` : `irradiance += directionalLights[0].color * vec3(.36, .31, .24) * (uFilm.y * (1. - free) * max(.18 - dot(face.xz, uSunWay.xz), 0.) * min(.35 + .032 * max(here.y, 0.), 1.));`}
          #endif
          if (uAirFrom.y > 0.) irradiance += mix(vec3(4.6, 2.75, 1.05), vec3(12.5, 7.6, 3.4), uAirFrom.z) * uAirFrom.y * ${SKYSHARE ? '(1. - .85 * yard) *' : ''} (.75 + .25 * face.y) * exp(-max(here.y - 3., 0.) / (5. + 13. * uAirFrom.z));   // what the street lamps throw on the lower floors
          if (uAirFrom.y > 0.) irradiance += vec3(4.6, 4.0, 5.6) * (1. + 1.6 * uAirFrom.z) * screensAt(here.xz) * exp(-max(here.y - 6., 0.) / (46. + 60. * uAirFrom.z)) * (1.8 - .9 * abs(face.y));   // Times Square, in the light of its screens
        } }
    #endif\n` + C.lights_fragment_end;
  // Rain darkens what it falls on, snow lies on what looks up.
  C.lights_lambert_fragment += `\n#if defined( USE_FOG )
      if (uWeather.y > 0. || uWeather.z > 0.) { float up_ = (normal * mat3(viewMatrix)).y; vec3 at_ = cameraPosition - vViewPosition * mat3(viewMatrix); vec3 own_ = material.diffuseColor; float leaf_ = step(own_.r * 1.08, own_.g) * step(own_.b * 1.3, own_.g); material.diffuseColor = mix(own_ * wetOn(up_), vec3(.80, .82, .85) * (1. - .62 * uAirFrom.y), snowOn(at_, up_) * (1. - .55 * leaf_)); }
    #endif\n`;
  // Two shadow maps side by side in one picture: a wide one on the left, and on the right a sharp one around the place one looks at.
  put('shadowmap_pars_fragment', '#ifdef USE_SHADOWMAP', '#ifdef USE_SHADOWMAP\n\tuniform vec4 uClose[3];');
  put('shadowmap_pars_fragment', /shadowCoord\.xyz \/= shadowCoord\.w;\s*#ifdef USE_REVERSED_DEPTH_BUFFER\s*shadowCoord\.z -= shadowBias;\s*#else\s*shadowCoord\.z \+= shadowBias;\s*#endif/.exec(C.shadowmap_pars_fragment)[0], `shadowCoord.xyz /= shadowCoord.w;
      vec3 sharp = shadowCoord.xyz * uClose[0].xyz + uClose[1].xyz; vec2 rim = abs(sharp.xy - .5); bool close = max(rim.x, rim.y) < .43 + .06 * interleavedGradientNoise(gl_FragCoord.xy);
      shadowCoord.xyz = close ? vec3(sharp.xy, sharp.z + uClose[1].w) : vec3(shadowCoord.xy, shadowCoord.z + shadowBias);`);
  put('shadowmap_pars_fragment', 'shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0', 'shadowIntensity > 0. && shadowCoord.x >= 0.002 && shadowCoord.x <= 0.998 && shadowCoord.y >= 0.002 && shadowCoord.y <= 0.998');
  put('shadowmap_pars_fragment', 'vec2 texelSize = vec2( 1.0 ) / shadowMapSize;', 'vec2 texelSize = vec2( .5, 1. ) / shadowMapSize; shadowCoord.x = shadowCoord.x * .5 + (close ? .5 : 0.);');
  put('shadowmap_pars_fragment', 'vec2 radius = shadowRadius * texelSize;', 'vec2 radius = shadowRadius * (close ? 1.7 : 1.) * texelSize;');
  C.common += '\n#if defined( USE_SHADOWMAP ) && ! defined( GOES )\n\t#define REST uClose[2].y\n\t#ifdef LAMBERT\n\t\t#define fwidth(v) (fwidth(v) * (1. - .5 * uClose[2].x))\n\t#endif\n#else\n\t#define REST 0.\n#endif';   // which picture of the camera at rest this is, 0 while it moves: a pattern of dots that stands for something half see-through takes other places in each, and in the sum of them (finer.js) no dots are left. Lines, panes and joints that are drawn as wide as a pixel, so that they don't flicker, may be half as wide in such a sum
  if (!small) {
    put('shadowmap_pars_fragment', 'float phi = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;', 'float phi = fract(interleavedGradientNoise(gl_FragCoord.xy) + REST * .618034) * PI2;');
    // While the camera rests (finer.js) a shadow is made as the real one is: the sun is a disc, not a point. Every picture asks from each place for one point of that disc, and the sum of many gives an edge that is sharp at the foot of a thing and soft far from it. The map only answers whether anything stands further away than so many metres, so the way to the sun is asked in six stretches, each three times as long as the one before.
    put('shadowmap_pars_fragment', /\) \* 0\.2;/.exec(C.shadowmap_pars_fragment)[0], `) * 0.2;
      #if ! defined( GOES ) && ! defined( LEAFY )
        if (uClose[2].x > 0.) {
          float n = uClose[2].y, turn = fract(interleavedGradientNoise(gl_FragCoord.xy) + n * .7548777) * PI2, off = sqrt(fract(interleavedGradientNoise(gl_FragCoord.yx + 31.) + n * .5698403)), from = 0., to = 1.2 * pow(3., fract(n * .381966)), hid = 0.;
          vec2 way = vec2(cos(turn), sin(turn)) * off * ${SUN} * uClose[2].w * (close ? uClose[0].x : 1.) * vec2(.5, 1.); vec3 at = shadowCoord.xyz;
          #define HID(q, t) (1. - textureLod(shadowMap, vec3(close ? max((q).x, .5) : min((q).x, .5), (q).y, at.z - (t) * uClose[2].z), 0.))
          if (HID(at.xy, 0.) > .5) {   /* in the shade: how far off is what throws it? The point of the disc is then looked for at that distance, and anything at all in the way counts, or light would leak in where one roof stands before another */
            float t = to * .5; for (int i = 0; i < 5; i++) { if (HID(at.xy, to) > .5) t = to * 1.732; to *= 3.; } hid = HID(at.xy + way * t, 0.);
          } else for (int i = 0; i < 6; i++) { vec2 q = at.xy + way * (i == 0 ? to * .5 : from * 1.732); hid += max(HID(q, from) - (i < 5 ? HID(q, to) : 0.), 0.); from = to; to *= 3.; }
          shadow = 1. - min(hid, 1.);
        }
      #endif`);
    // What moves by itself is not added up, so it must not be shifted either.
    C.logdepthbuf_pars_vertex += '\n#ifdef GOES\n\tuniform vec2 uStill;\n#endif'; C.logdepthbuf_vertex += '\n#ifdef GOES\n\tgl_Position.xy += uStill * gl_Position.w;\n#endif'; THREE.ShaderLib.lambert.uniforms.uStill = light.uStill;
  }
  for (const k of ['lambert', 'basic']) for (const n of ['uAir', 'uAirSun', 'uAirFrom', 'uSunWay', 'uFilm', 'uFrame', 'uCloud', 'uDeep', 'uWeather', ...(k === 'lambert' ? ['uRound', 'uRoundAt', 'uOpen', 'uOpenBox', 'uAround', 'uClose', 'uSky', 'uSkyAt'] : [])]) THREE.ShaderLib[k].uniforms[n] = light[n];
  for (const n of ['uAir', 'uAirSun', 'uAirFrom', 'uSunWay', 'uClose', 'uOpen', 'uOpenBox', 'uAround', 'uFilm', 'uFrame', 'uSky', 'uSkyAt', 'uCloud', 'uDeep', 'uWeather', 'uRound', 'uRoundAt']) THREE.ShaderLib.shadow.uniforms[n] = light[n];
}

// How high the sun stands (the sine of its angle), then colours: air at the horizon, sky overhead, sun and its strength, sky light and its strength, light from the ground, glow of the air towards the sun.
const HOURS = [
  [-.16, '#1f1b1b', '#040711', '#bcc0cc', .50, '#aea69e', .98, '#8d8578', '#000000'],
  [-.07, '#7482a8', '#223c7a', '#93a8da', .50, '#9db2e6', 1.80, '#807c80', '#7c4424'],
  [.00, '#dcb096', '#3a5a9c', '#ff924c', 5.20, '#b2c0ec', 1.78, '#968a88', '#b85c22'],
  [.10, '#e4ccb0', '#4470b4', '#ffc07a', 6.40, '#c2cdf0', 1.66, '#ae9c8c', '#94602a'],
  [.32, '#cbdae6', '#3468b0', '#ffe4bc', 5.60, '#d2ddf2', 1.62, '#bda88c', '#54422a'],
  [1.0, '#c8dae8', '#2c62ae', '#ffecd0', 4.90, '#d8e3f5', 1.70, '#bfac92', '#2c2618'],
].map(([up, ...v]) => [up, ...v.map(c => typeof c === 'string' ? new THREE.Color(c) : c)]);
/** The colours when the sun stands `up` high. */
export function mood(up) {
  let i = 0; while (i < HOURS.length - 2 && HOURS[i + 1][0] < up) i++; const a = HOURS[i], b = HOURS[i + 1], t = THREE.MathUtils.smoothstep(up, a[0], b[0]), v = a.map((c, k) => typeof c === 'number' ? c + (b[k] - c) * t : c.clone().lerp(b[k], t));
  return { air: v[1], top: v[2], sun: v[3], strong: v[4], sky: v[5], soft: v[6], ground: v[7], glow: v[8], up };
}
/** What reaches open, level ground: from the sun, and from the sky. */
function onGround(m, y) { return [m.sun.clone().multiplyScalar(m.strong * y), m.sky.clone().multiplyScalar(m.soft)]; }

/** How blue the air is, 0 to 1: seen from the air on a clear day the first ten kilometres are blue, not white, so that far towers keep their colours. Not down in the streets, and not when the sun is low and all air is golden. */
export const blueness = (up, day, amount, D) => amount * day * THREE.MathUtils.smoothstep(D, 60, 320) * THREE.MathUtils.smoothstep(up, .10, .34);
/** Set the values above. `m` from mood(), `way` the direction of the sun, `day` 1 to 0, `amount` how far the realistic look is switched on, `D` how far away the camera is. */
export function setLight(m, way, day, amount, D, wind = 0) {
  light.uCloud.value.set([wind * .0011 % 6283.2, wind * .0005 % 6283.2, small ? 0 : amount * day * THREE.MathUtils.smoothstep(D, 250, 800) * THREE.MathUtils.smoothstep(way.y, .12, .36), small ? 0 : amount * day * THREE.MathUtils.smoothstep(way.y, .15, .40)]);   // they drift a little over two metres a second
  const [sun, sky] = onGround(m, way.y), [s0, k0] = onGround(mood(.44), .44), lum = c => c.r * .3 + c.g * .59 + c.b * .11, all = sun.clone().add(sky), noon = s0.add(k0), pale = lum(all), bright = Math.min(1.06, Math.pow(pale / lum(noon), .45)), night = [.092, .104, .140];
  const tone = ['r', 'g', 'b'].map(k => all[k] / pale / (noon[k] / lum(noon)) * bright); light.uTone.value.set(tone.map((v, i) => 1 + ((v + (bright - v) * .3) * [1.02, 1, .95][i] - 1) * amount).map((v, i) => night[i] + (v - night[i]) * day));
  const street = 1 - THREE.MathUtils.smoothstep(D, 40, 250); const blue = blueness(m.up, day, amount, D); light.uAir.value.set([m.air.r * (.94 - .46 * blue), m.air.g * (.97 - .17 * blue), m.air.b * (1 + .22 * blue), amount * (.35 + .65 * day) / (street * 5000 + (1 - street) * (small ? 19000 + D * 20 : 19000 + D * 20 - (7000 + D * 7) * day))]); light.uAirFrom.value.set([2600 - 2320 * street, amount * (1 - day), amount * THREE.MathUtils.smoothstep(D, 60, 320) * (1 - .45 * THREE.MathUtils.smoothstep(D, 700, 2400)) * (.6 + .4 * day)]);   // down in the streets the haze begins sooner, and builds up along an avenue
  light.uAirSun.value.set([m.glow.r, m.glow.g, m.glow.b, amount]); light.uSunWay.value.set(way.toArray()); light.uSkyTop.value.set([m.top.r, m.top.g, m.top.b]);
  return { sun, sky };
}

/** The shadow lying on the ground, which has its light painted in already: takes away the sun where something stands in its way, and part of the sky's light between houses. On water, which is dark already, it is deeper from the air, or a bridge would throw none that one can see (`over` and `wet` of above.js). It is drawn straight after the streets, so that lines and layers above them keep their colours. The ground asks a hand's breadth further from the sun, or a bright line would lie along the foot of every wall in the shade: the soft edge of the shadow map reaches under the wall. */
export function groundShade(over = '', wet = {}) {
  const m = new THREE.ShadowMaterial({ opacity: .3, transparent: false, depthTest: false, depthWrite: false, fog: false, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }), own = m.own = { uSunPart: vec(.5, .5, .5), uAmount: { value: 0 }, uShadeWay: light.uSunWay };
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, own, wet); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vGround; uniform vec3 uShadeWay;').replace('#include <shadowmap_vertex>', THREE.ShaderChunk.shadowmap_vertex.replace(/shadowWorldNormal \* directionalLightShadows\[ i \]\.shadowNormalBias/, 'vec3(0., .03, 0.) - normalize(vec3(uShadeWay.x, .01, uShadeWay.z)) * .15')).replace('#include <fog_vertex>', 'vGround = worldPosition.xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vGround; uniform vec3 uSunPart, uShadeWay; uniform float uAmount; ${AIR} ${OPEN} ${over}`).replace('void main() {', `
    #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
      uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
      float sunBeside(vec2 by) { DirectionalLightShadow s = directionalLightShadows[ 0 ]; return getShadow(directionalShadowMap[ 0 ], s.shadowMapSize, s.shadowIntensity, s.shadowBias, s.shadowRadius, vDirectionalShadowCoord[ 0 ] + directionalShadowMatrix[ 0 ] * vec4(by.x, 0., by.y, 0.)); }
    #endif
    void main() {`).replace(/gl_FragColor = [^;]*;[^}]*/, `float sun = getShadowMask(); vec3 ray = vGround - cameraPosition, k = vec3(1. - opacity * (1. - sun));
      if (uAmount > 0.) { float free = openAt(vGround), street = inStreet(); float cloud = cloudSun(vGround);
        #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
          // Some walls let a strip of sun through at their foot. It goes where the ground a step further from the sun, to the left or to the right, lies in a shade too wide for a pole or a person.
          if (sun > .02 && street > .02 && free < .93 && length(ray) < 90.) { vec2 off = -normalize(uShadeWay.xz + vec2(.0001, 0.)), on = vec2(-off.y, off.x); off *= .45; sun = mix(sun, min(sun, min(max(sunBeside(off + on * .35), sunBeside(off + on * .75)), max(sunBeside(off - on * .35), sunBeside(off - on * .75)))), street); }
        #endif
         free = pow(free, 1. + 2.2 * uAirFrom.z); vec3 real = pow((1. - uSunPart) * free + uSunPart * sun, vec3(.36 + .06 * uFilm.x - .07 * max(uFilm.x - 1.3, 0.) * street + uDeep.z * uFrame.z)); real = mix(real, vec3(dot(real, vec3(.3, .59, .11))), .72 - .12 * uFilm.y * street); real *= 1. + street * (1. - uAirFrom.y) * (.17 * sun - .04);   /* and so on the ground */ real = mix(vec3(1.), real, opacity / .34 * clearTo(length(ray))); ${over ? 'real *= 1. - .38 * (1. - sun) * (1. - land(vGround)) * uFrame.z * clearTo(length(ray));' : ''} real *= cloud;${SKYSHARE ? ' if (street > .02) { float under = (1. - leafAt(vGround)) / .32, dull = street * (1. - .55 * sun); float foot_ = footAt(vGround); real *= (1. - street * (.40 - .16 * sun) * foot_ * (.55 + .45 * foot_)) * mix(vec3(1.), vec3(.86, .91, .97), dull * under); }' : ''} k = mix(k, real, uAmount); }   // the picture already holds screen colours, hence the power; a little less of it and less blue than it would be, as eyes and cameras adapt to shade
      gl_FragColor = vec4(k, 1.);\n`);
  };
  return m;
}

const ax = new THREE.Vector3(), ay = new THREE.Vector3(), az = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
/** What the camera sees, on the ground plan: from where, which way, and how far to each side of it, as angles. Looking steeply down it is all around. */
function sight(camera) {
  const m = camera.matrixWorld.elements, p = camera.projectionMatrix.elements, x = -m[8], z = -m[10], l = Math.hypot(x, z), low = l - Math.hypot(m[4], m[6]) / p[5];   // the edge of the picture where it opens widest
  return { x: m[12], z: m[14], way: Math.atan2(x, z), wide: low > .1 && l > .1 ? Math.max(Math.atan2(1 / p[0], low), Math.atan2(1 / p[0], l)) : Math.PI };
}
/** Whether the shadow of what stands in a box can fall into the picture, for boxes as [x, y, x, y, height] of the map, even after the camera has gone `room` metres or turned by nine degrees; `holds` says if it still is as near. */
const LIFT = 50;   // metres: how much higher or lower hills may put a thing than the flat map has it
function falls(s, room, sun) {
  const wide = s.wide + .15; if (wide > 1.45) { const all = () => true; all.holds = t => t.wide > 1.3; return all; }
  const back = room / Math.sin(wide), x = s.x - Math.sin(s.way) * back, z = s.z - Math.cos(s.way) * back, sides = [-1, 1].map(k => { const a = s.way + k * (wide + Math.PI / 2); return [Math.sin(a), Math.cos(a)]; }), low = Math.max(sun.y, .05);
  const test = (b, at = 0) => { const h = b[at + 4], u = -sun.x / low * h, v = -sun.z / low * h, x0 = b[at] + Math.min(u, 0) - x, x1 = b[at + 2] + Math.max(u, 0) - x, z0 = -b[at + 3] + Math.min(v, 0) - z, z1 = -b[at + 1] + Math.max(v, 0) - z; return sides.every(([p, q]) => Math.min(p * x0, p * x1) + Math.min(q * z0, q * z1) < 0); };
  test.holds = t => Math.hypot(t.x - s.x, t.z - s.z) < room && Math.abs(Math.atan2(Math.sin(t.way - s.way), Math.cos(t.way - s.way))) + t.wide < wide; return test;
}
const ball = new THREE.Sphere(), cube = new THREE.Box3();
/** For the frustum of a shadow map: what throws its shadow where nobody looks is left out as well. A mesh of many places far apart or a very long one has o.parts, five numbers for each: x0, y0, x1, y1 on the map and the top; with o.starts, the first corner of each part in its list of triangles, only the stretch from the first to the last part that counts is drawn. */
function seen(o) {
  if (o.parts) {
    const { parts: b, starts } = o, n = b.length / 5; let a = -1, z = -1; for (let i = 0; i < n; i++) { const at = i * 5; if (!this.test(b, at)) continue; cube.min.set(b[at], -LIFT, -b[at + 3]); cube.max.set(b[at + 2], b[at + 4] + LIFT, -b[at + 1]); if (!this.intersectsBox(cube)) continue; if (a < 0) a = i; z = i; if (!starts) return true; }
    if (a >= 0) o.geometry.setDrawRange(starts[a], starts[z + 1] - starts[a]); return a >= 0;
  }
  if (!THREE.Frustum.prototype.intersectsObject.call(this, o)) return false; const g = o.boundingSphere !== undefined ? o : o.geometry; if (!g.boundingSphere) g.computeBoundingSphere();
  const { center: c, radius: r } = ball.copy(g.boundingSphere).applyMatrix4(o.matrixWorld); return !(r < 1e5) || this.test([c.x - r, -c.z - r, c.x + r, -c.z + r, c.y + r]);
}
const shown = m => { for (; m; m = m.parent) if (!m.visible) return false; return true; };   // with all it hangs on: a copy that no map reaches would stay in the picture
/** Small things near the eye (plants, stoops, people) stand in lists of all that the camera sees. Their shadows come from copies of these lists, which only the shadow maps draw: first those that stand inside the close map, which draws no others, then the rest for the wide one. From near the ground (LOW_EYE) the wide one leaves out what is no taller than a person: beyond the close map such a shadow is thinner than a pixel there. */
const LOW_EYE = 4, SLACK = [5, 14];   // metres: how far a thing may reach out of the map, across the light, and along it, where hills lift it too
class Few {
  constructor() { this.all = new Map(); }
  /** `m`: the mesh of the list, m.n (or m.all, with some that only throw shadows at the end) things long. `where`: its attribute with the places, and which of its numbers are x, z and, if it has one, the height. */
  add(m, [name, ix, iz, iy], slight) {
    const g = new THREE.InstancedBufferGeometry(), rows = [], twins = new Map(), twin = (a, make, step) => { let b = twins.get(a); if (!b) { b = make(new a.array.constructor(a.array.length)); b.setUsage(THREE.DynamicDrawUsage); twins.set(a, b); rows.push([a, b, step]); } return b; };
    for (const [k, a] of Object.entries(m.geometry.attributes)) g.setAttribute(k, a.isInterleavedBufferAttribute ? new THREE.InterleavedBufferAttribute(twin(a.data, v => new THREE.InstancedInterleavedBuffer(v, a.data.stride), a.data.stride), a.itemSize, a.offset, a.normalized) : a.isInstancedBufferAttribute && a.meshPerAttribute === 1 ? twin(a, v => new THREE.InstancedBufferAttribute(v, a.itemSize, a.normalized), a.itemSize) : a);
    g.setIndex(m.geometry.index); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6); m.geometry.boundingSphere ||= g.boundingSphere; /* both share one shape: once either has gone to the graphics card its numbers are gone, and three.js could not work out a sphere for the other */ const c = new THREE.Mesh(g, m.material); c.customDepthMaterial = m.customDepthMaterial; c.castShadow = true; c.frustumCulled = c.visible = c.matrixAutoUpdate = false; c.onAfterShadow = () => { c.visible = false; };
    const at = m.geometry.attributes[name]; this.all.set(m, { c, rows, slight, at: at.data || at, step: at.data?.stride || at.itemSize, ix, iz, iy, close: 0, wide: 0 }); m.castShadow = false; m.parent.add(c); return m;
  }
  /** Before the maps are drawn: write the copies. */
  sort({ place: [px, py, , h] }, low) {
    for (const [m, k] of this.all) {
      const n = m.visible ? m.all ?? m.n : 0, A = k.at.array, { x: ox, y: oy, z: oz } = m.position; let near = 0, far = n; k.close = k.wide = 0; if (!n) continue; const order = this.order?.length >= n ? this.order : this.order = new Uint16Array(n * 2);
      for (let i = 0; i < n; i++) { const o = i * k.step, x = A[o + k.ix] + ox, z = A[o + k.iz] + oz, y = k.iy === undefined ? oy : A[o + k.iy] + oy; if (Math.abs(x * ax.x + y * ax.y + z * ax.z - px) < h + SLACK[0] && Math.abs(x * ay.x + y * ay.y + z * ay.z - py) < h + SLACK[1]) order[near++] = i; else order[--far] = i; }
      k.close = near; k.wide = k.slight && low ? 0 : n; const much = k.wide || near; if (!much) continue;
      for (const [a, b, s] of k.rows) { const from = a.array, to = b.array; for (let i = 0; i < much; i++) { const o = order[i] * s, p = i * s; for (let q = 0; q < s; q++) to[p + q] = from[o + q]; } b.clearUpdateRanges(); b.addUpdateRange(0, much * s); b.needsUpdate = true; }
      k.c.matrix.copy(m.matrix); k.c.matrixWorld.copy(m.matrixWorld);
    }
  }
  hide() { for (const { c } of this.all.values()) c.visible = false; }
  /** For one of the maps: what it is to draw. */
  *show(close) { for (const [m, k] of this.all) { const n = close ? k.close : k.wide; k.c.visible = n > 0 && shown(m); k.c.geometry.instanceCount = n; if (k.c.visible) yield k.c; } }
}
export const few = new Few();
/** Gives a sun two shadow maps in one picture. They take turns, so a frame never pays for both. */
export class TwoShadows {
  constructor(sun, side) {
    const s = this.shadow = sun.shadow; this.side = side; s.mapSize.setScalar(side); s._frameExtents.set(2, 1); s.autoUpdate = false; this.turn = 0; this.due = [0, 1];
    this.wide = { camera: s.camera, matrix: s.matrix, frustum: s._frustum, half: 260, at: new THREE.Vector3(), box: new THREE.Vector4(0, 0, 1, 1) };
    this.close = { camera: new THREE.OrthographicCamera(), matrix: new THREE.Matrix4(), frustum: new THREE.Frustum(), half: 60, at: new THREE.Vector3(), box: new THREE.Vector4(1, 0, 1, 1) }; this.maps = [this.wide, this.close];
    s.getViewportCount = () => this.due.length; s.getViewport = i => this.maps[this.due[i]].box; s.getCamera = i => this.maps[this.due[i]].camera; s.getFrustum = i => { const { frustum: f, half } = this.maps[this.due[i]]; const { falls: test } = this.maps[this.due[i]].was; f.test = test; f.intersectsObject = seen; const own = [...few.show(this.due[i] === 1)]; this.before?.(f, half * 2 / this.side, this.way, test, own); return f; }; s.updateMatrices = () => this.settle();
    this.deep = 4990; s.normalBias = .3; s.radius = 1.4;
  }
  /** Where to look: `way` the direction of the sun, the camera, what it looks at, and how far that is. */
  aim(way, camera, target, D) {
    few.hide();
    this.way = way; this.low = camera.position.y < LOW_EYE; this.sight = sight(camera); this.goal = Math.max(4990, D * 2.4); this.wide.half = Math.max(260, D * .95); this.wide.at.set(target.x, 0, target.z);
    const h = this.close.half = Math.max(60, D * .36), dx = target.x - camera.position.x, dz = target.z - camera.position.z, l = Math.hypot(dx, dz) || 1, go = Math.max(l, h * .72); this.close.at.set(camera.position.x + dx / l * go, 0, camera.position.z + dz / l * go);
  }
  /** Has the camera turned or gone so far that a shadow may be missing? Then a map has to be drawn again with this very picture. */
  get lost() { return this.maps.some(m => m.was && !m.was.falls.holds(this.sight)); }
  /** Draw one of them again with the next picture, or both. High up, where nothing that moves throws a shadow one could see, only when the view has moved some way or `city`, which says what stands there, is another. */
  next(both, high, city) {
    this.high = high;
    if (this.goal > this.deep || this.goal < this.deep * .75 && this.deep > 4990) { this.deep = this.goal > 4990 ? this.goal * 1.15 : 4990; both = true; }
    if (both || !this.maps.every(m => m.place)) this.due = [0, 1];
    else if (high) { const old = m => { const w = m.was; return w.city !== city || w.at.distanceTo(m.at) > m.half * .15 || Math.abs(Math.log(w.half / m.half)) > .06 || w.way.distanceTo(this.way) > .01 || !w.falls.holds(this.sight); }, k = [0, 1].map(i => (this.turn + i) % 2).find(i => old(this.maps[i])); this.turn++; if (k === undefined) return; this.due = [k]; }
    else { this.due = [0, 1].filter(k => !this.maps[k].was.falls.holds(this.sight)); const k = this.turn++ % 3 === 2 ? 0 : 1; if (!this.due.length) this.due = [k]; }
    for (const k of this.due) { const m = this.maps[k]; m.was = { at: m.at.clone(), half: m.half, way: this.way.clone(), city, falls: falls(this.sight, m.half * .15, this.way.clone()) }; } this.shadow.needsUpdate = this.fresh = true;
  }
  /** `n`: how many pictures of the camera at rest are added up already (finer.js), 0 while it moves. After the first few, shadows get their true soft edges, and the maps shift by a part of a pixel each time they are drawn: that takes the stairs out of the sum. */
  rest(n) {
    const c = light.uClose.value, wide = this.wide.place; if (!n && !c[9]) return; this.wobble = n; c.set([n > 4 && wide ? 1 : 0, n, 1 / this.deep, wide ? .5 / wide[3] : 0], 8);
  }
  settle() {
    az.copy(this.way).normalize(); ax.crossVectors(UP, az).normalize(); ay.crossVectors(az, ax); const s = this.shadow, side = this.side; const DEEP = this.deep, one = this.due.length === 1, [ox, oy] = this.wobble ? [this.wobble * .7548777 % 1 - .5, this.wobble * .5698403 % 1 - .5] : [0, 0];   // metres from front to back, the same in both
    for (const k of this.due) {   // in steps of whole pixels, or edges would crawl as the view moves
      const m = this.maps[k], c = m.camera, h = m.half, step = h * 2 / side, x = (Math.round(m.at.dot(ax) / step) + ox) * step, y = (Math.round(m.at.dot(ay) / step) + oy) * step, z = m.at.dot(az) + DEEP * .44;
      c.left = c.bottom = -h; c.right = c.top = h; c.near = 10; c.far = 10 + DEEP; c.updateProjectionMatrix(); c.position.set(0, 0, 0).addScaledVector(ax, x).addScaledVector(ay, y).addScaledVector(az, z); c.up.copy(UP); c.lookAt(ax.clone().multiplyScalar(x).addScaledVector(ay, y).addScaledVector(az, z - 1)); c.updateMatrixWorld();
      s._updateMatrix(c, m.matrix, m.frustum); m.place = [x, y, z, h];
    }
    if (this.fresh) { this.fresh = false; few.sort(this.close, this.low); }
    s.map.texture.format = THREE.RedFormat;   // only the depth is read; in full colour the picture that comes with it takes four times the memory
    s.map.scissorTest = one; const b = this.maps[this.due[0]].box; if (one) s.map.scissor.set(b.x * side, 0, side, side);   // or drawing one would wipe the other
    const [x, y, z, h] = this.wide.place, [u, v, w, n] = this.close.place, k = h / n; light.uClose.value.set([k, k, 1, 0, .5 - .5 * k + (x - u) / (2 * n), .5 - .5 * k + (y - v) / (2 * n), (w - z) / DEEP, -Math.max(.10, n / side * 6) / DEEP]); s.bias = -Math.max(.6, h / side * 7) / DEEP;
  }
}
