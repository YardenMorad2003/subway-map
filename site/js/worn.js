// Shader code: how steel looks that stood in the weather for a hundred years. For elevated lines (viaduct.js) and raised roads (bridges.js), which both have `vPlace`, the place in the map, and cloud(), a soft noise.
export const WORN = `
  /** Old paint on steel, close by: chalky patches, rust that eats its way in from the edges and joints and runs down from there, soot under the flanges. How far gone it is changes from one stretch to the next. All of it is made up. */
  vec3 worn(vec3 base, vec2 q, float tall, float a, vec3 way) {
    float near = 1. - smoothstep(.05, .22, a); if (near <= 0.) return base; float along = mix(vPlace.x * .8 + vPlace.z * .6, vPlace.z * .8 - vPlace.x * .6, step(.7, abs(way.x * .8 + way.z * .6))); vec2 p = vec2(along + vPlace.y * abs(way.y) * .3, mix(vPlace.y, vPlace.z * .8 - vPlace.x * .6, step(.6, abs(way.y))));
    float old = .30 + .70 * smoothstep(.2, .7, cloud(vPlace.xz / 140. + 3.)), big = cloud(p * 1.3), mid = cloud(p * 5.1 + 11.), tiny = cloud(p * 23.), rim = 1. - smoothstep(.0, .11, min(abs(q.y), abs(tall - q.y))), under = smoothstep(.5, .95, -way.y);
    float run = cloud(vec2(p.x * 9., p.y * .55)) * (1. - abs(way.y)), rust = smoothstep(.66 - .14 * old, .84 - .14 * old, big * .42 + mid * .30 + tiny * .16 + rim * .20 + under * .13 + .10 * old * run), drip = smoothstep(.62, .95, run) * smoothstep(.35, .7, big);
    base = mix(base, base * 1.22 + .012, near * .55 * smoothstep(.5, .85, cloud(p * .9 + 31.)) * (1. - rust)); base *= 1. - near * (.22 * drip + .16 * under * big);
    return mix(base, mix(vec3(.20, .075, .028), vec3(.075, .036, .022), tiny * .6 + mid * .4), near * rust * (.55 + .35 * old)); }
`;
