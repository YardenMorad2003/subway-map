// How the realistic look is developed, as a camera would: a film's curve of tones, the exposure, light scattered in the lens, slightly darker corners.
//
// All of it happens inside the shaders of what is drawn, never in an extra pass over the screen. So it costs next to nothing, and lines, labels and layers, which do not call film(), keep their exact colours.
import { MathUtils, CustomBlending, OneFactor, ZeroFactor } from 'three';
import { small } from './small.js';

const vec = (...v) => ({ value: new Float32Array(v) }), { smoothstep } = MathUtils;
/** uFilm: exposure, how far the look is switched on, how much darker the corners are, light scattered in the lens when the sun is in view. uFrame: one over the size of the picture in pixels, how much one looks from above by day, 0 to 1, and how much one stands in a street in the shade by day. */
export const camera = { uFilm: vec(1, 0, 0, 0), uFrame: vec(1, 1, 0, 0) };

/** Shader code: film(colour) turns light into what a film shows of it. Middle greys stay as they are, shade gets deeper but not black, bright places lose detail slowly without turning pale, colours in the shade are a little calmer. To be called once, on the finished colour of a surface, before the air is put in front of it. */
export const FILM = `uniform vec4 uFilm, uFrame;
  vec3 film(vec3 c) {
    if (uFilm.y <= 0.) return c; vec2 q = gl_FragCoord.xy * uFrame.xy - .5; float most = max(c.r, max(c.g, c.b)); vec3 x = max(mix(c, vec3(dot(c, vec3(.3, .59, .11))), .12 - .12 * smoothstep(.2, .9, most)), 0.) * uFilm.x * mix(vec3(1.), vec3(.990, .998, 1.028), uFrame.z) * (1. - uFilm.z * smoothstep(.12, .62, dot(q, q)));
    x = x * (1.076 * x + .0353) / (x * (x + .667) + .0699);
    float top = max(x.r, max(x.g, x.b)), full = (top - min(x.r, min(x.g, x.b))) / max(top, .001);   // 0 for grey, 1 for a pure colour: those get no fuller, or brick would glow
    x = max(mix(vec3(dot(x, vec3(.3, .59, .11))), x, 1.14 + uFrame.z * (.26 - .42 * full)), 0.);
    float half_ = x.r / max(x.g, .001), green = uFrame.z * smoothstep(.02, .22, (x.g - max(x.r, x.b)) / max(x.g, .001)), lawn = smoothstep(.72, .92, half_);   // from a plane leaves are duller than from below, and lawns are fresh: measured beside federal summer photos (USDA) of five places, where leaves have .63 as much red as green and .55 as much blue. dull: river water, which has more blue, stays as it was
    green *= smoothstep(.3, .55, half_); float dull = 1. - smoothstep(.48, .64, x.b / max(x.g, .001)), leaf = green * (1. - lawn) * dull; x *= mix(vec3(1.), mix(mix(vec3(1.02, .84, .86), vec3(1.15, 1.03, 1.28), dull), vec3(.86, 1.26, 1.10), lawn), green);
    float red = (x.r - x.g) / max(x.r, .001); x *= mix(vec3(1.), vec3(1.22, 1.21, 1.09), uFrame.z * step(x.b, x.r) * smoothstep(.16, .42, red) * (1. - smoothstep(.72, .86, red)));   // brick: lighter and more orange than in the shade of a street, but not the red of a train line
    if (uFrame.w > 0.) x = mix(x, mix(.13 * pow(x / .13, vec3(1.32)), 1. - .87 * pow(max(1. - x, 0.) / .87, vec3(1.16)), step(.13, x)), uFrame.w);   // in the shade of a street nothing is lit from one side, so the difference between dark and light things has to be clear
    if (uFrame.z > 0.) x = mix(x, mix(.2 * pow(x / .2, vec3(${small ? '1.42 - .34' : '1.30 - .22'} * leaf)), 1. - .8 * pow(max(1. - x, 0.) / .8, vec3(1.32)), step(.2, x)), uFrame.z);   // from the air by day: fuller colours and deeper windows, as in pictures taken from a plane
    return mix(c, x, uFilm.y); }`;

let glare = 0, dim = 0;
/** Before each frame. `amount`: how far the realistic look is switched on; `D`: how far away the camera is; `day` 1 to 0; `up` how high the sun stands; `seen`: is the sun in view of the camera; `shaded`: how much of the street ahead lies in the shade of houses, 0 to 1; `dt` seconds since the last frame. */
export function develop(amount, D, day, up, seen, shaded, dt, canvas) {
  const street = 1 - smoothstep(D, 60, 420), low = 1 - smoothstep(up, .02, .30), dusk = smoothstep(up, -.15, -.07) * (1 - smoothstep(up, -.07, .04)), ease = Math.min(1, dt * 2); glare += ((seen ? 1 : 0) - glare) * ease; dim += (shaded - dim) * ease;   // like an eye, the camera takes a moment to get used to shade; where part of the street is in the sun, it goes by the sunny part, and an evening should look like one
  camera.uFilm.value.set([1.02 + (.30 + .10 * smoothstep(up, .04, .36)) * day * (1 - street) + day * street * (-.01 + (1.65 - 1.1 * low) * dim * Math.sqrt(Math.min(dim, 1))) + .10 * (1 - day) + .7 * dusk, amount, .17 * street, glare * street * day]); camera.uFrame.value.set([1 / canvas.width, 1 / canvas.height, day * (1 - street), day * street * Math.max(Math.min(dim, 1), .45)]);   // a street in the sun gets some of that curve too: in photographs its darks are as deep
}

/** The materials of what moves by itself: trains, cars, people, boats. While the camera rests, finer.js adds up many pictures, and these stay out of the sum. Each with the distance of the camera up to which that holds, and with its own number to take back the shift of the picture, if it has one. */
export const moving = [];
/** For such a material: it looks as before, and leaves the picture's alpha alone until finer.js says otherwise. Only for opaque ones, and for those with their own way of blending. GOES: see light.js. With `within`, for leaves in the wind, it only counts as moving from closer than that. `thin`: rain and snow. */
export function goes(m, within = Infinity, still = null, thin = false) {
  if (small) return m; m.defines = { ...m.defines, GOES: '' }; if (m.blending !== CustomBlending) Object.assign(m, { blending: CustomBlending, blendSrc: OneFactor, blendDst: ZeroFactor });
  m.blendSrcAlpha = ZeroFactor; m.blendDstAlpha = OneFactor; if (thin) m.blendAlpha = .9; moving.push({ m, within, still, thin }); return m;
}
