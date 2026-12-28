// How much of the sky one sees from each place on the ground near the camera, so that courtyards, narrow streets and the feet of walls are darker than open squares.
//
// Worked out on the graphics chip from the houses as they are drawn: a picture of their heights from above, then for each place how high the houses stand all around it, then a little blur. Only done anew after the view has moved some way.
import * as THREE from 'three';
import { light } from './light.js';

const TOP = 450, quad = 'varying vec2 vUv; void main() { vUv = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }';
export class OpenSky {
  constructor(renderer, small) {
    this.renderer = renderer; this.n = small ? 512 : 768; const target = (depthBuffer, filter) => new THREE.WebGLRenderTarget(this.n, this.n, { depthBuffer, minFilter: filter, magFilter: filter, generateMipmaps: false });
    this.high = target(true, THREE.NearestFilter); this.rough = target(false, THREE.NearestFilter); this.done = target(false, THREE.LinearFilter); this.key = ''; this.due = 0;
    this.stage = new THREE.Scene(); this.stage.matrixWorldAutoUpdate = false; this.stage.overrideMaterial = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: 'varying float vY; void main() { vec4 w = modelMatrix * vec4(position, 1.); vY = w.y; gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: `varying float vY; void main() { gl_FragColor = vec4(sqrt(clamp(vY / ${TOP}., 0., 1.)), 0., 0., 1.); }` });
    this.above = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 1000); this.above.up.set(0, 0, -1);
    const pass = (from, body) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uFrom: { value: from.texture }, uSize: { value: 1000 } }, vertexShader: quad, fragmentShader: `uniform sampler2D uFrom; uniform float uSize; varying vec2 vUv; ${body}` })); m.frustumCulled = false; const s = new THREE.Scene(); s.add(m); s.material = m.material; return s; };
    this.look = pass(this.high, `float high(vec2 p) { float v = texture2D(uFrom, p).r; return v * v * ${TOP}.; }
      void main() {
        float turn = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) * .5236, open = 0., rise = 0.;
        for (int i = 0; i < 12; i++) {
          float a = float(i) * .5236 + turn, steep = 0., top = 0.; vec2 d = vec2(cos(a), sin(a)) / uSize; float r = 1.6 + turn * 1.2;
          for (int k = 0; k < 6; k++) { float h = high(vUv + d * r), t = h / r; if (t > steep) { steep = t; top = h; } r *= 2.15; }
          open += 1. / (1. + steep * steep); rise += top;
        }
        gl_FragColor = vec4(open / 12., sqrt(clamp(rise / 12. / ${TOP}., 0., 1.)), step(high(vUv), 2.5), 1.);
      }`);
    this.blur = pass(this.rough, `void main() {   // places inside houses count for nothing, so that walls find the light of the street in front of them
        vec3 sum = vec3(0.); for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++) { vec3 t = texture2D(uFrom, vUv + vec2(i, j) / ${this.n}.).rgb; float w = (t.b + .002) * (i * i + j * j > 7 ? .4 : 1.); sum += vec3(t.rg, 1.) * w; }
        float o = sum.r / sum.b; gl_FragColor = vec4(mix(.55, 1., pow(o, .8)), sum.g / sum.b, 0., 1.);   // walls hand light on to each other, so it never gets quite dark
      }`);
    this.eye = new THREE.Camera(); renderer.domElement.addEventListener('webglcontextrestored', () => this.key = '');
  }
  /** `x`, `z`: the middle; `strong`: 0 to 1. */
  update(city, x, z, D, strong, ms, force) {
    const box = light.uOpenBox.value; strong *= 1 - THREE.MathUtils.smoothstep(D, 1500, 2600); if (strong <= 0) { box[3] = 0; return; }
    const size = D < 350 ? 1200 : D < 900 ? 2000 : 3600, grid = size / this.n * 32, cx = Math.round(x / grid) * grid, cz = Math.round(z / grid) * grid, key = [cx, cz, size, city.near.children.length, city.icons.children.length, city.scale].join(); box[3] = this.key ? strong : 0;
    if (key === this.key || !force && ms < this.due) return; this.key = key; this.due = ms + 400;
    const r = this.renderer, was = r.getRenderTarget(), clear = r.getClearAlpha(), colour = r.getClearColor(new THREE.Color()), auto = r.shadowMap.autoUpdate, a = this.above; r.setClearColor(0, 0); r.shadowMap.autoUpdate = false;
    a.left = a.bottom = -size / 2; a.right = a.top = size / 2; a.position.set(cx, 800, cz); a.lookAt(cx, 0, cz); a.updateProjectionMatrix(); a.updateMatrixWorld();
    city.whole(); city.object.updateMatrixWorld(); this.stage.children = [city.near, city.icons, city.tall]; for (const [target, what, eye] of [[this.high, this.stage, a], [this.rough, this.look, this.eye], [this.done, this.blur, this.eye]]) { if (what.material) what.material.uniforms.uSize.value = size; r.setRenderTarget(target); r.clear(); r.render(what, eye); } this.stage.children = [];
    r.setRenderTarget(was); r.setClearColor(colour, clear); r.shadowMap.autoUpdate = auto; light.uOpen.value.sourceTexture = r.properties.get(this.done.texture).__webglTexture; box.set([cx - size / 2, cz - size / 2, 1 / size, strong]);
  }
}
