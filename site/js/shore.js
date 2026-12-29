// The line where land and water meet, as one sees it from the air: the light coping of sea walls and piers with the dark foot of the wall beside it, a paler, broken fringe along natural banks, and surf on the beaches.
// rims() in lawn-shapes.js makes the shapes in the worker, from the outlines of the land and the piers; Shore draws them in blocks of 4 km. Up close, lawns.js draws the walls themselves.
import * as THREE from 'three';
import { floored, shared } from './railway.js';
import { AIR } from './light.js';

const NOISE = 'float dice(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); } float cloudy(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(dice(i), dice(i + vec2(1., 0.)), f.x), mix(dice(i + vec2(0., 1.)), dice(i + 1.), f.x), f.y); }';

/** Where the sea runs up a beach: a colour, and how much of it covers what lies below. d: metres from the edge of the land out to sea; t: seconds. Wet sand, pale shallow water, and rows of breaking waves that come in and go out like lace. */
export const SURF = `vec4 surf(vec2 p, float d, float t) {
    float bay = cloudy(p / 41.), wave = cloudy(p / 8.), lace = .45 * cloudy(p / 1.7 + vec2(0., t * .12)) + .35 * cloudy(p * 1.4) + .2 * cloudy(p * 3.7), m = d + 9. * (bay - .5) + 1.8 * (wave - .5), run = -1.5 + 1.8 * sin(t * .42 + 7. * bay), wet = smoothstep(-8., -3.5, m) * (1. - smoothstep(run - .3, run + .3, m)), sea = smoothstep(run - .3, run + .3, m);
    float foam = smoothstep(0., .4, m - run) * (1. - smoothstep(.5, 3.2, m - run)) * mix(smoothstep(.36, .6, lace), 1., .25), row = m / 12.5 + t * .055, at = fract(row), own = cloudy(p / 27. + 5.3 * floor(row));
    foam = max(foam, smoothstep(0., .03, at) * max((1. - smoothstep(.03, .10, at)) * smoothstep(.22, .42, lace), .8 * smoothstep(.38 + 1.1 * at, .52 + 1.1 * at, lace)) * smoothstep(.36 + .011 * m, .56 + .011 * m, own + .22 * (wave - .5)) * smoothstep(1., 5., m) * (1. - smoothstep(22., 34., m)));
    vec3 c = mix(vec3(.205, .168, .115), mix(vec3(.150, .160, .125), vec3(.062, .092, .080), smoothstep(0., 24., m)), sea); return vec4(mix(c, vec3(.66, .69, .67), foam * .9), max(max(wet * .6, sea * .85 * (1. - smoothstep(8., 40., m))), foam * .92));
  }`;

export class Shore {
  constructor(city) {
    this.city = city; this.object = new THREE.Group(); this.object.visible = false; const w = city.water.uniforms;
    this.uniforms = { ...shared, uShoreBox: w.uShoreBox, uPlan: { value: null }, uPixel: { value: .001 }, uShow: { value: 0 }, uTime: city.wind };
  }
  add(blocks) {
    this.material ||= floored(new THREE.ShaderMaterial({ transparent: true, side: THREE.DoubleSide, uniforms: this.uniforms, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      vertexShader: `attribute vec4 away; uniform float uPixel; varying vec4 vOn; varying vec3 vAt; varying vec2 vProbe; void main() {   // away: outwards to the water, side, wall (0), bank (1) or beach (2). It gets wider in metres as it gets smaller on the screen
          float px = distance(position, cameraPosition) * uPixel, bank = min(away.w, 1.), sand = max(away.w - 1., 0.), real = away.z > 0. ? mix(mix(.7, 3., bank), 46., sand) : mix(mix(1.1, 2.4, bank), 9., sand), wide = max(real, away.z > 0. ? px : 1.3 * px); vOn = vec4(away.z * wide, away.w, real / wide, wide); vProbe = position.xz + away.xy / 8192. * max(6., px * 2.); vAt = position; vAt.xz += away.xy / 8192. * wide * away.z; vOn.w = px; gl_Position = projectionMatrix * viewMatrix * vec4(vAt, 1.); }`,
      fragmentShader: `uniform float uShow, uHazeNear, uHazeFar, uTime; uniform vec3 uHaze, uTone; uniform vec4 uShoreBox; uniform sampler2D uPlan; ${AIR} ${NOISE} ${SURF} varying vec4 vOn; varying vec3 vAt; varying vec2 vProbe;
        void main() {
          if (uShoreBox.w > 0.) { vec2 q = (vProbe - uShoreBox.xy) * uShoreBox.z; if (max(abs(q.x - .5), abs(q.y - .5)) < .5 && textureLod(uPlan, vec2(q.x, 1. - q.y), 0.).r > .5) discard; }   // more land on the other side: a seam, not a shore
          vec3 ray = vAt - cameraPosition; float far = length(ray), a = uShow * min(1., .35 + .65 * vOn.z), bank = min(vOn.y, 1.); vec2 p = vAt.xz;
          float part = dice(floor(p / 90.)), stain = cloudy(p / 3.1), old = cloudy(p / 17.);
          if (vOn.y > 1.002) { if (vOn.x > 2. && uShoreBox.w > 0.) { vec2 q = (p - uShoreBox.xy) * uShoreBox.z; if (max(abs(q.x - .5), abs(q.y - .5)) < .5 && textureLod(uPlan, vec2(q.x, 1. - q.y), 0.).r > .5) discard; }   // piers stand above the surf
            vec4 c = surf(p, vOn.x, uTime); gl_FragColor.rgb = c.rgb; a *= c.a * smoothstep(1., 1.5, vOn.y); }
          else if (vOn.x < 0.) { vec3 wall = mix(vec3(.56, .55, .50), vec3(.30, .25, .20), step(.80, part)) * (.72 + .42 * stain) * (.82 + .3 * old), rock = mix(vec3(.30, .285, .25), vec3(.17, .17, .13), smoothstep(.35, .65, cloudy(p / 1.7)));
            gl_FragColor.rgb = mix(wall, rock, bank); a *= mix(.92, .70 * smoothstep(.22, .55, old + .25 * stain), bank); }
          else { gl_FragColor.rgb = mix(vec3(.018, .022, .020), mix(vec3(.10, .10, .08), vec3(.34, .36, .33), step(.60, stain)), bank); a *= mix(.62, .45 * smoothstep(.3, .6, old), bank) * (1. - .5 * vOn.x / max(vOn.x + vOn.w, .01)); }
          a *= 1. - smoothstep(2600., 5200., far); if (a < .01) discard; gl_FragColor = vec4(mix(aired(film(gl_FragColor.rgb * uTone), ray), uHaze, smoothstep(uHazeNear, uHazeFar, far)), a);
          #include <colorspace_fragment>
        }` }));
    for (const b of blocks) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(b.position, 3)); g.setAttribute('away', new THREE.BufferAttribute(b.away, 4)); g.setIndex(new THREE.BufferAttribute(b.index, 1)); g.computeBoundingSphere(); g.computeBoundingBox(); for (const v of [g.attributes.position, g.attributes.away, g.index]) v.onUpload(function () { this.array = null; }); const m = new THREE.Mesh(g, this.material); m.renderOrder = -16.5; this.object.add(m); }
  }
  update(camera, D, on, amount) {
    const h = camera.position.y, show = on ? Math.max(0, Math.min(1, amount)) * THREE.MathUtils.smoothstep(h, 25, 90) * (1 - THREE.MathUtils.smoothstep(D, 3000, 5000)) : 0; this.object.visible = show > 0; if (!show) return;
    this.uniforms.uShow.value = show; this.uniforms.uPlan.value = this.city.water.plan?.texture; this.uniforms.uPixel.value = 2 * Math.tan(camera.fov * Math.PI / 360) / innerHeight; for (const m of this.object.children) m.visible = m.geometry.boundingBox.distanceToPoint(camera.position) < 5200;   // from there on it is all faded out
  }
}
