#version 300 es
#define varying in
layout(location = 0) out highp vec4 pc_fragColor;
#define gl_FragColor pc_fragColor
#define gl_FragDepthEXT gl_FragDepth
#define texture2D texture
#define textureCube texture
#define texture2DProj textureProj
#define texture2DLodEXT textureLod
#define texture2DProjLodEXT textureProjLod
#define textureCubeLodEXT textureLod
#define texture2DGradEXT textureGrad
#define texture2DProjGradEXT textureProjGrad
#define textureCubeGradEXT textureGrad
precision highp float;
	precision highp int;
	precision highp sampler2D;
	precision highp samplerCube;
	precision highp sampler3D;
	precision highp sampler2DArray;
	precision highp sampler2DShadow;
	precision highp samplerCubeShadow;
	precision highp sampler2DArrayShadow;
	precision highp isampler2D;
	precision highp isampler3D;
	precision highp isamplerCube;
	precision highp isampler2DArray;
	precision highp usampler2D;
	precision highp usampler3D;
	precision highp usamplerCube;
	precision highp usampler2DArray;
	
#define HIGH_PRECISION
#define SHADER_TYPE MeshLambertMaterial
#define SHADER_NAME 
#define CLOSE 
#define USE_FOG
#define FLAT_SHADED
#define DOUBLE_SIDED
#define USE_SHADOWMAP
#define SHADOWMAP_TYPE_PCF
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;
uniform bool isOrthographic;
vec4 LinearTransferOETF( in vec4 value ) {
	return value;
}
vec4 sRGBTransferEOTF( in vec4 value ) {
	return vec4( mix( pow( value.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), value.rgb * 0.0773993808, vec3( lessThanEqual( value.rgb, vec3( 0.04045 ) ) ) ), value.a );
}
vec4 sRGBTransferOETF( in vec4 value ) {
	return vec4( mix( pow( value.rgb, vec3( 0.41666 ) ) * 1.055 - vec3( 0.055 ), value.rgb * 12.92, vec3( lessThanEqual( value.rgb, vec3( 0.0031308 ) ) ) ), value.a );
}
vec4 linearToOutputTexel( vec4 value ) {
	return sRGBTransferOETF( vec4( mat3( 1.0000,0.0000,-0.0000,-0.0000,1.0000,-0.0000,-0.0000,0.0000,1.0000 ) * value.rgb, value.a ) );
}
float luminance( const in vec3 rgb ) {
	const vec3 weights = vec3( 0.2126, 0.7152, 0.0722 );
	return dot( weights, rgb );
}

#define LAMBERT
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float opacity;
#define PI 3.141592653589793
#define PI2 6.283185307179586
#define PI_HALF 1.5707963267948966
#define RECIPROCAL_PI 0.3183098861837907
#define RECIPROCAL_PI2 0.15915494309189535
#define EPSILON 1e-6
#ifndef saturate
#define saturate( a ) clamp( a, 0.0, 1.0 )
#endif
#define whiteComplement( a ) ( 1.0 - saturate( a ) )
float pow2( const in float x ) { return x*x; }
vec3 pow2( const in vec3 x ) { return x*x; }
float pow3( const in float x ) { return x*x*x; }
float pow4( const in float x ) { float x2 = x*x; return x2*x2; }
float max3( const in vec3 v ) { return max( max( v.x, v.y ), v.z ); }
float average( const in vec3 v ) { return dot( v, vec3( 0.3333333 ) ); }
highp float rand( const in vec2 uv ) {
	const highp float a = 12.9898, b = 78.233, c = 43758.5453;
	highp float dt = dot( uv.xy, vec2( a,b ) ), sn = mod( dt, PI );
	return fract( sin( sn ) * c );
}
#ifdef HIGH_PRECISION
	float precisionSafeLength( vec3 v ) { return length( v ); }
#else
	float precisionSafeLength( vec3 v ) {
		float maxComponent = max3( abs( v ) );
		return length( v / maxComponent ) * maxComponent;
	}
#endif
struct IncidentLight {
	vec3 color;
	vec3 direction;
	bool visible;
};
struct ReflectedLight {
	vec3 directDiffuse;
	vec3 directSpecular;
	vec3 indirectDiffuse;
	vec3 indirectSpecular;
};
#ifdef USE_ALPHAHASH
	varying vec3 vPosition;
#endif
vec3 transformDirection( in vec3 dir, in mat4 matrix ) {
	return normalize( ( matrix * vec4( dir, 0.0 ) ).xyz );
}
#define inverseTransformDirection transformDirectionByInverseViewMatrix
vec3 transformNormalByInverseViewMatrix( in vec3 normal, in mat4 viewMatrix ) {
	return normalize( ( vec4( normal, 0.0 ) * viewMatrix ).xyz );
}
vec3 transformDirectionByInverseViewMatrix( in vec3 dir, in mat4 viewMatrix ) {
	return normalize( ( vec4( dir, 0.0 ) * viewMatrix ).xyz );
}
bool isPerspectiveMatrix( mat4 m ) {
	return m[ 2 ][ 3 ] == - 1.0;
}
vec2 equirectUv( in vec3 dir ) {
	float u = atan( dir.z, dir.x ) * RECIPROCAL_PI2 + 0.5;
	float v = asin( clamp( dir.y, - 1.0, 1.0 ) ) * RECIPROCAL_PI + 0.5;
	return vec2( u, v );
}
vec3 BRDF_Lambert( const in vec3 diffuseColor ) {
	return RECIPROCAL_PI * diffuseColor;
}
vec3 F_Schlick( const in vec3 f0, const in float f90, const in float dotVH ) {
	float fresnel = exp2( ( - 5.55473 * dotVH - 6.98316 ) * dotVH );
	return f0 * ( 1.0 - fresnel ) + ( f90 * fresnel );
}
float F_Schlick( const in float f0, const in float f90, const in float dotVH ) {
	float fresnel = exp2( ( - 5.55473 * dotVH - 6.98316 ) * dotVH );
	return f0 * ( 1.0 - fresnel ) + ( f90 * fresnel );
} // validated
        uniform float uTintOn, uSolid, uGlassTo, uHole; uniform vec3 uHaze, uSkyTop; uniform sampler2D uTint; uniform vec4 uTintBox; varying vec3 vWall, vPaint, vBy, vFrom; varying float vTop, vKindAt, vSeedAt, vTone, vFrontAt, vWay, vAxis; varying vec2 vOwnAt; float vKind, vSeed, vFront, vStyle, vHouse, glow, shine;
        float hash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
        
  uniform sampler2D uP0, uP1, uP2, uP3, uP4; uniform highp sampler2D uS0, uS1, uS2, uS3; uniform vec4 uSlots; uniform float uReal, uMute, uDay;
  
  float above() { return smoothstep(120., 450., cameraPosition.y) * uReal; }
  /** More or less contrast around a middle brightness, and more or less colour. */
  vec3 graded(vec3 c, float middle, float steep, float colour) { float l = max(dot(c, vec3(.3, .59, .11)), .002); return max(mix(vec3(l), c, colour), 0.) * pow(l / middle, steep - 1.); }
  /** The photos blur the edges between roofs, so each gets a little of one even tone of its own (made up; most of what one sees is still the photo). */
  vec3 roofAbove(vec3 c, float own) { float tone = fract(own * 37.7); c = mix(c, (tone < .45 ? vec3(.44, .43, .42) : tone < .8 ? vec3(.30, .30, .30) : vec3(.15, .15, .16)) * (.9 + .2 * fract(own * 91.3)), .30 * above()); return mix(c, min(graded(c, .30, 1.18, .86) * vec3(1.31, 1.24, 1.13), vec3(.88)), above()); }
  /** Woods and lawns are drab in the photos, which were taken in flat light; here they get the green of the trees that stand on them closer by. */
  vec3 groundAbove(vec3 c) { float l = dot(c, vec3(.3, .59, .11)), leaf = smoothstep(1.03, 1.30, c.g / max(max(c.r, c.b), .004)); return mix(c, mix(graded(c, .30, 1.22, .90) * vec3(.84, .87, .92), l * vec3(1.02, 1.42, .46), leaf * .7), above()); }
  /** What is left of the sky's light in the shade, bluer and darker between the houses than in the open. */
  vec3 shadeAbove() { return mix(vec3(1.), vec3(1.02, 1.10, 1.36), above() * uDay); }
  void level(inout vec3 c, sampler2D tiles, highp sampler2D slots, float n, float size, float skip, vec2 w, vec2 dx, vec2 dy, float px) {
    if (px > skip) return; vec2 q = floor(w / size); vec4 e = texelFetch(slots, ivec2(mod(q, n)), 0); if (e.z <= 0. || e.x != q.x || e.y != q.y) return;
    float k = 1. / (size * n); c = mix(c, textureGrad(tiles, w * k, dx * k, dy * k).rgb, e.z * (1. - smoothstep(skip * .6, skip, px)));
  }
  vec3 photo(vec2 w, vec2 dx, vec2 dy) {
    float px = max(length(dx), length(dy)), k = 1. / 320000., crisp = 1. - .35 * above(); dx *= crisp; dy *= crisp; vec3 c = textureGrad(uP4, (w - vec2(-125000., -162000.)) * k, dx * k, dy * k).rgb;
    level(c, uP3, uS3, uSlots.w, 8000., 400., w, dx, dy, px); level(c, uP2, uS2, uSlots.z, 2000., 100., w, dx, dy, px);
    level(c, uP1, uS1, uSlots.y, 500., 26., w, dx, dy, px); level(c, uP0, uS0, uSlots.x, 250., 2.5, w, dx, dy, px);
    c = pow(c, vec3(2.2)); return mix(c, vec3(dot(c, vec3(.3, .59, .11))) * mix(.55, .42, uDay) + mix(.10, .30, uDay), uMute);
  } 
  /** Glass keeps its colour, brick and stone lose some. */
  vec3 wallAbove(vec3 c, float own, bool glass) { return mix(c, graded(c, .42, glass ? 1.04 : 1.08, glass ? 1.05 : .84) * vec3(1.03, 1., .96) * (.90 + .20 * own) * mix(.80, 1., smoothstep(0., 45., vWall.y)), above()); } 
  uniform highp sampler2DArray uSurface; uniform highp sampler2D uStyle; uniform vec3 uSunAt; uniform float uIron;   // uIron: how near fire escapes are real ones, hung by fronts.js
  // What closeUp() leaves for the lights: a tilt of the surface, how much of the sun is kept off, the colour of lamps, unevenness of glass, and how near it is (0 to 1).
  vec3 bend = vec3(0.), lampTone = vec3(1., .74, .40), warp = vec3(0.), facing = vec3(0., 0., 1.); float veil = 0., near = 0., lamp = 0., lampOn = 0.; vec2 tilt = vec2(0.); vec4 slope = vec4(0.);
  // Kinds of wall: 0 brick 1 row house 2 stone 3 glass 4 post-war slab 5 house 6 works 7 cast iron 8 panels (9: no windows). wall-styles.js has several styles of each; here is where those of a kind begin.
  const int START[9] = int[9](0, 13, 25, 34, 39, 46, 53, 57, 60);
  const vec2 SIZE[9] = vec2[9](vec2(1.68, 1.608), vec2(2.6), vec2(2.2), vec2(3.6), vec2(2.4), vec2(2.), vec2(1.1), vec2(7., 9.), vec2(3.7, 2.56));   // metres to one square of the materials: 0 brick 1 limestone 2 brownstone 3 concrete 4 stucco 5 painted metal 6 granite 7 grime 8 rough blocks
  /** How much of a stretch w wide around x lies between a and b of every whole number: what a pixel sees of a pattern, however small it gets. */
  float share(float x, float a, float b, float w) { vec2 e = x + vec2(-.5, .5) * w, f = floor(e) * (b - a) + clamp(fract(e) - a, 0., b - a); return clamp((f.y - f.x) / w, 0., 1.); }
  float inside(float a, float b, float x, float w) { return smoothstep(a - w, a + w, x) - smoothstep(b - w, b + w, x); }
  float line(float x, float half_, float w) { return 1. - smoothstep(half_ - w, half_ + w, abs(x)); }
  /** Finds where along its wall a place is: metres from one end, and the wall's length, or 0 if unknown. Corners are on whole tenths of a metre, which gives the wall's exact direction back: without that, bricks close by would tremble. */
  vec2 measure(inout vec3 fn, vec3 dx, vec3 dy) {
    vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6), d = vec2(dFdx(vWay), dFdy(vWay)) / 6., a = vec2(dot(dx.xz, t), dot(dy.xz, t)), run = vec2(0.); float k = dot(a, d), share = (vWay - 1.) / 6.;
    if (vWay > .9 && abs(k) > 1e-12 && abs(fn.y) < .02) { float l = dot(a, a) / abs(k);
      if (vFrom.z < 1e-4 && min(abs(share), abs(1. - share)) > 2e-4) { vec2 u = (vBy.xz - vFrom.xy) / share - vFrom.xy / (1. - share); l = length(u); t = u * (dot(u, t) < 0. ? -1. : 1.) / l; }   // from both ends themselves: between two pixels a millimetre apart the digits run out
      vec2 v = floor(t * l * 10. + .5) / 10.; l = length(v); if (l > .3 && l < 400.) { t = v / l; fn = vec3(t.y, 0., -t.x); run = vec2((k < 0. ? 1. - share : share) * l, l); } }
    slope = vec4(dot(dx.xz, t), dx.y, dot(dy.xz, t), dy.y); facing = fn; return run;
  }
  vec4 surface(vec2 q, int m) { return textureGrad(uSurface, vec3(q / SIZE[m], float(m)), slope.xy / SIZE[m], slope.zw / SIZE[m]); }
  /** The sun itself in a pane, where nothing stands between them. */
  vec3 sunOn(vec3 r) { float s = max(dot(r, uSunAt), 0.); return uDay * uReal * (pow(s, 700.) * 2.4 + pow(s, 40.) * .16) * vec3(1., .86, .62); }
  /** A fire escape hanging a metre in front of the wall: platforms, railings and stairs. g counts windows and floors, cell is the size of one. */
  float escape(vec2 g, vec2 cell, vec2 aa) {
    float bay = mod(floor(g.x), 5.), x = (g.x - 5. * floor(g.x / 5.) - 1.) / 2.; if (bay < 1. || bay > 2. || g.y < 0.) return 0.;
    float y = fract(g.y), w = max(aa.y, .012), floorLine = inside(.10, .15, y, w), rail = inside(.40, .425, y, w), bars = inside(.15, .40, y, w) * mix(.22, 1. - smoothstep(.14, .2, abs(fract(g.x * cell.x / .16) - .5)), 1. - smoothstep(.2, .6, aa.x * cell.x / .16));
    float way = mod(floor(g.y), 2.) < 1. ? x : 1. - x, stair = 1. - smoothstep(.035, .035 + w * 1.5, abs(way * .9 + .1 - fract(y - .12)));
    return clamp(max(max(floorLine, rail), max(bars * .8, stair * .85)), 0., 1.);
  }

  // ---- From close by. Directions: x along the wall, y up. "slip" is how far the view moves along the wall for each metre into it, "ray" the same for the sun's light, w half the width of a pixel.
  /** Something that sticks out of the wall by "far" metres, from lo to hi: how much of the pixel it covers. "turn" is the way the side one sees faces, "spot" the place on it. */
  float jut(vec2 at, vec2 slip, vec2 lo, vec2 hi, float far, vec2 w, out vec2 turn, out vec2 spot) {
    vec2 size = (hi - lo) * .5, mid = (lo + hi) * .5, s = slip * far, gap = size + abs(s) * .5 - abs(at - mid - s * .5), late = (abs(at - s - mid) - size) / max(abs(slip), 1e-4); float back = max(max(late.x, late.y), 0.);
    vec2 side = sign(at - s - mid); turn = back <= 0. ? vec2(0.) : late.x > late.y ? vec2(side.x * 5., 0.) : vec2(0., side.y * 5.); spot = at - slip * (far - back); return back > far ? 0. : smoothstep(-w.x, w.x, gap.x) * smoothstep(-w.y, w.y, gap.y);
  }
  /** The shadow such a thing throws on the wall. */
  float shade(vec2 at, vec2 ray, vec2 lo, vec2 hi, float far, vec2 w) { vec2 s = -ray * far, gap = (hi - lo) * .5 + abs(s) * .5 - abs(at - (lo + hi) * .5 - s * .5); w += .008; return smoothstep(-w.x, w.x, gap.x) * smoothstep(-w.y, w.y, gap.y); }

  /** What is behind a pane: a room, worked out from the direction one looks in. q is a place on glass that goes from 0 to box. Its brightness by lamplight is in w. */
  vec4 room(vec2 q, vec2 box, vec2 slip, vec3 id, float deep, float low) {
    vec2 lo = vec2(-.6, -low), hi = box + vec2(.6, .35), d2 = mix(q - lo, hi - q, step(0., slip)) / max(abs(slip), 1e-3); float d = min(min(d2.x, d2.y), deep), a = hash(id), b = hash(id + 3.7); vec2 h = q + slip * d, mid = (lo + hi) * .5;
    vec3 paint = a < .5 ? vec3(.66, .60, .49) : a < .8 ? vec3(.62, .62, .60) : vec3(.40, .47, .50), c; float glare = 0.;
    if (d >= deep) { float x = h.x - mid.x - (b - .5) * 1.2; c = paint * (1. - .55 * line(x, .42, .03) * step(h.y, 1.3)) ; c = mix(c, vec3(b, .4, .5 - .4 * b) * .5, line(x + (b < .5 ? 1.2 : -1.2), .35, .02) * inside(.5, 1.1, h.y, .02)); }   // a door and a picture
    else if (d2.x < d2.y) c = paint * .78; else if (slip.y > 0.) { c = vec3(.74); glare = exp(-6. * dot(vec2(h.x - mid.x, d - deep * .45), vec2(h.x - mid.x, d - deep * .45))); } else c = vec3(.30, .21, .14);
    return vec4(c, .55 / (1. + .16 * d) + 1.4 * glare);
  }
  /** Sets how a lit window shines: its lamp, seen on "c". Bulbs are warm, strip lights and screens are not. */
  void light(vec3 c, float strength, float a, bool work) { lampTone = (a < .5 ? vec3(1., .54, .17) : a < .8 ? vec3(1., .68, .33) : a < .95 ? vec3(1., .87, .66) : vec3(.62, .78, 1.)); if (work) lampTone = mix(lampTone, vec3(1., .93, .78), .6); lampTone *= .16 + 1.25 * c; lamp = strength; }

  
  // The building's style, a row of wall-styles.js: A bay, floor, depth of the windows, sash; B the window in its bay; C rhythm, how much it shifts, arch, which floors have it; D lintel, sill, corner stones, courses; E frames, panels between floors, piers, top of the wall;
  // F height of the top floor, floors of stone, balcony, fire escape; G trim, glass, rough stone, no high stoop.
  vec4 sA, sB, sC, sD, sE, sF, sG;
  /** One of two or three choices, see choice() in wall-styles.js. */
  float choice(float v, float a) { float b = floor(fract(v) * 16. + .001), c = floor(fract(v * 16.) * 16. + .01); return c > 0. && a > .72 ? c - 1. : b > 0. && a > .45 ? b - 1. : floor(v); }
  void style(int k) {
    int id = START[k] + int(vStyle + .5); sA = texelFetch(uStyle, ivec2(6, id), 0); sB = texelFetch(uStyle, ivec2(7, id), 0); sC = texelFetch(uStyle, ivec2(8, id), 0); sD = texelFetch(uStyle, ivec2(9, id), 0); sE = texelFetch(uStyle, ivec2(10, id), 0); sF = texelFetch(uStyle, ivec2(11, id), 0); sG = texelFetch(uStyle, ivec2(12, id), 0);
    float a = fract(vSeed * 61.7); sA.w = choice(sA.w, fract(vSeed * 23.3)); sD.x = choice(sD.x, a); sD.w = choice(sD.w, fract(vSeed * 47.9)); sE.x = choice(sE.x, fract(vSeed * 13.7)); sE.w = choice(sE.w, fract(vSeed * 31.1)); sG.x = choice(sG.x, a);
    if (vFront < .9 && k != 3 && k != 4 && k != 6 && k != 8) { if (sC.x != 3.) sC.x = 0.; sC.zw = vec2(min(sC.z, .14), 0.); sD = vec4(k == 5 ? sD.x : sC.z > 0. ? 4. : 1., min(sD.y, .05), 0., 0.); sE.yzw = vec3(1., 0., 0.); sF = vec4(0.); }   // back walls and those between houses are plainer
  }
  bool has(float bits, float one) { return mod(floor(bits / one + .01), 2.) > .5; }
  float tall = 0.; float faced = 0.; vec2 storeys = vec2(0.);   // tall: the building's height, rounded; faced: the stone in front of this spot: 1 the building's trim, 2 brownstone; and foundation() for the whole building
  bool brownstone(int k) { return k == 1 && vPaint.g / max(vPaint.r, .001) > .33 && dot(vPaint, vec3(.3, .59, .11)) < .2; }
  /** Neighbours were built of different brick. This only shifts the colour a building already has (it was read from photos): redder, browner, darker, never from dark to light. */
  vec3 ownShade(vec3 wall, int k) {
    float a = fract(vSeed * 17.3), b = fract(vSeed * 71.9), warm = smoothstep(1.25, 1.7, vPaint.r / max(vPaint.g, .01)) * (k < 2 || k == 6 ? 1. : k == 4 ? .5 : 0.); vec3 t = a < .22 ? vec3(1.02, .92, .92) : a < .40 ? vec3(.82, .98, 1.06) : a < .58 ? vec3(.66, .70, .80) : a < .74 ? vec3(1.02, 1.10, 1.02) : a < .88 ? vec3(.74, .88, 1.) : vec3(.90, .76, .78);
    if (brownstone(k)) t = vec3(.80, .92, 1.);
    return wall * mix(vec3(1.), t * (.86 + .28 * b), warm) * mix(1., .93 + .14 * b, 1. - warm);
  }
  /** What sills, lintels, courses and cornices are made of: brownstone, limestone, cast stone, or painted; the style may say which. */
  vec3 trimOf(int k, vec3 wall) {
    float f = fract(vSeed * 37.7), light_ = dot(vPaint, vec3(.3, .59, .11)); if (k == 5) return vec3(.78); if (k == 3) return vPaint * .55;
    if (sG.x > 1.5 && sG.x < 2.5) return light_ > .40 ? wall * 1.12 : f < .5 ? vec3(.58, .54, .46) : vec3(.48, .45, .39); if (sG.x > .5 && sG.x < 1.5 || k == 2 || k == 6 || k == 8) return wall * (f < .5 ? .86 : 1.06); if (k == 7) return mix(wall, vec3(.60, .55, .47), .38);
    if (brownstone(k)) return wall * vec3(1.05, 1.03, 1.02); if (sG.x > 2.5) return vec3(.25, .155, .11) * (.8 + .5 * f);
    if (light_ > .33) return f < .5 ? wall * 1.08 : f < .8 ? vec3(.58, .54, .46) : vec3(.36, .33, .29);
    return f < .30 ? vec3(.25, .155, .11) : f < .56 ? vec3(.50, .46, .38) : f < .74 ? vec3(.60, .56, .47) : f < .88 ? vec3(.36, .345, .315) : wall * .80;
  }
  /** Where the window lies in its bay: as the style says, a little different from house to house. i counts bays from one end, n is how many there are, y the floor. */
  vec4 pane(float i, float n, float y, float last) {
    vec4 p = sB; float d = sC.y, e = (fract(vSeed * 43.1) - .5) * .07; if (p.y - p.x < .85) p.xy += vec2(-e, e); if (p.w < .9) p.w += (fract(vSeed * 57.7) - .5) * .06; if (sF.x > .5 && last > 2.5 && y > last - 1.5) p.w -= .13 * sF.x;
    if (n < 2.5 || sC.x < .5) return p; float j = min(i, n - 1. - i), one = i < n * .5 ? 1. : -1., off = abs(i - (n - 1.) * .5); vec2 wide = vec2(-d, d);
    if (sC.x < 1.5) { if (off > .2) p.xy += one * (mod(j, 2.) < .5 ? d : -d); }
    else if (sC.x < 2.5) p.xy += d * (1. - mod(i, 3.));
    else if (sC.x < 3.5) { float q = hash(vec3(j, floor(vSeed * 255. + .5), 5.)); if (q < .22) { p.xy = vec2(.39, .61); p.z += .15; } else if (q > .58) p.xy += wide; }
    else if (sC.x < 4.5) { if (j < .5) p.xy += wide; }
    else if (sC.x < 5.5) { if (mod(j, 2.) > .5) p.xy -= wide; }
    else if (sC.x < 6.5) { if (off < .7) p.xy += wide; }
    else if (i < .5) p.x = 0.; else if (i > n - 1.5) p.y = 1.;
    return p;
  }
  /** Which bays have a balcony. */
  bool balcony(float i, float n) { float s = fract(vSeed * 83.1), j = min(i, n - 1. - i); return n < 2.5 ? i > n - 1.5 : s < .4 ? mod(i, 3.) > .5 && mod(i, 3.) < 1.5 : s < .7 ? j < .5 || j > 2.5 && mod(j, 3.) < .5 : mod(i, 2.) > .5; }
  /** How many floors above the ground are of stone (x), and how many at the top (y). */
  vec2 foundation(float high, float last, float shop) {
    if (sF.y == 0. || high < 11. || sF.y < 0. && high < 19. || vFront < .9) return vec2(0.); float low = sF.y > 0. ? sF.y : high > 45. ? 3. : high > 28. ? 2. : 1.;
    return vec2(vFront > 1.5 ? max(low - shop * (sF.y > 0. || high > 28. ? 1. : 0.), 0.) : 0., sF.y < 0. && last > 6.5 && fract(vSeed * 29.9) > .5 ? (high > 40. ? 2. : 1.) : 0.);
  }
  vec3 trimmed(vec3 wall, vec3 trim) { return dot(trim, vec3(.33)) > dot(wall, vec3(.33)) * 1.15 ? mix(trim, wall, .15) : mix(wall, vec3(.47, .43, .36), dot(wall, vec3(.33)) < .3 ? .75 : .15); }
  /** Less light under a ledge: d metres below it, one that sticks out by "far". */
  float under(float d, float far) { return step(0., d) * exp(-max(d, 0.) / far); }
  /** Windows in threes between wide piers: these buildings need a number of bays that three goes into. */
  bool threes() { return sC.x > 1.5 && sC.x < 2.5; }

  /** The wall's own surface: grain, joints and relief of its material. "cut" is how deep the joints between blocks of stone are. */
  vec3 skin(vec3 wall, int m, vec2 at, vec2 wide, float face, float cut) {
    vec2 w = max(wide * .6, .002); float px = max(wide.x * .5, wide.y); vec4 s = surface(at, m); vec3 c = wall; vec2 rough = (s.gb - .5) * 2.;
    if (m == 0) {   // bricks; in many walls every sixth row shows their short ends
      float row = floor(at.y / .067), along = at.x / .21 - .5 * mod(row, 2.), ends = step(.5, fract(vSeed * 3.3)) * step(mod(row, 6.), .5), id = floor(along * (1. + ends)), a = hash(vec3(id, row, face)), fine = 1. - smoothstep(.018, .045, px), age = fract(vSeed * 5.7); vec3 joint = age > .8 ? wall * .50 : age < .25 ? wall * .85 : mix(wall, vec3(.42, .39, .34), .6), brick = max((wall - .17 * joint) / .83, wall * .6);
      float burnt = step(.90, a), even = 1. - .6 * smoothstep(.14, .40, dot(wall, vec3(.3, .59, .11))); brick *= 1. + fine * even * ((a - .5) * .36 - .38 * burnt) + (s.r - .5) * 1.0; brick = mix(brick, brick * vec3(1.12, .95, .84), (fract(a * 17.) - .5) * 1.6 * fine * even);   // pale bricks differ less than red ones
      float split = ends * line(fract(along) - .5, .022, w.x / .21) * fine; c = mix(brick, joint * (.75 + .5 * s.r), max(smoothstep(.62, .22, s.a), split)); tilt += rough * .85;
      float cluster = hash(vec3(floor(at.x / .84 - .5 * mod(floor(at.y / .268), 2.)), floor(at.y / .268), face + 9.)) - .5; c *= 1. + cluster * .13 * smoothstep(.014, .04, px) * (1. - smoothstep(.10, .25, px));   // from where single bricks can't be told apart, uneven patches still can
    } else if (m == 8) { c *= (1. + (s.r - .5) * 1.1) * (.62 + .62 * s.a); tilt += rough * 1.5;   // blocks left rough
    } else {
      c *= 1. + (s.r - .5) * (m == 5 ? .5 : m == 1 ? .75 : 1.); tilt += rough * (m == 5 ? .35 : .9);
      if (cut > 0.) {   // blocks in courses, their joints a little open
        vec2 size = m == 2 ? vec2(1.05, .52) : vec2(1.22, .61); float row = floor(at.y / size.y), x = at.x / size.x + .5 * mod(row, 2.), id = floor(x); vec2 d = (.5 - abs(vec2(fract(x), fract(at.y / size.y)) - .5)) * size; float a = hash(vec3(id, row, face + 2.)), fade = 1. - smoothstep(.2, .6, wide.y);
        c *= mix(vec3(1.), vec3(1.02, 1., .95), (fract(a * 7.) - .5) * 2. * fade) * (1. + (a - .5) * .15 * fade); vec2 j = 1. - smoothstep(cut * .5 - w, cut * .5 + w, d); j *= min(vec2(1.), cut / max(wide, .001)); c *= 1. - .55 * max(j.x, j.y);
        vec2 lip = (1. - smoothstep(vec2(cut * .5), cut * 1.5 + w, d)) * step(.015, cut); tilt += (vec2(fract(x), fract(at.y / size.y)) - .5) * 4. * lip * (1. - j);
      }
    }
    return c;
  }
  /** Large stains, read the cheap way: they are soft anyway. */
  float stain(vec2 q, vec2 size) { vec2 a = slope.xy / size, b = slope.zw / size; return textureLod(uSurface, vec3(q / size, 7.), clamp(9. + .25 * log2(dot(a, a) * dot(b, b) + 1e-18), 0., 8.)).r; }
  /** Weather: soot, runs of rain and patches mended with other brick. Returns what to multiply a wall with. "below" is how far down from its top a place is. */
  vec3 weather(vec2 at, vec2 wide, float face, int m, float below, out float dirt) {
    float a = stain(at + face * 3.1, SIZE[7]) - .5, runs = stain(at + face * vec2(1.7, 2.3), vec2(4.6, 21.)) - .5; dirt = a;
    float strong = m == 7 || m == 5 ? .5 : m == 3 || m == 4 ? .7 : 1.; vec3 c = vec3(1. + strong * (a * .40 + runs * .24) * (1. - .35 * smoothstep(.25, .6, vPaint.g))); c *= 1. - strong * .30 * smoothstep(.0, .22, runs + .10 * exp(-below / 4.)) * exp(-below / 7.);
    if (m == 0 && below > 1.5) {   // mended patches, their edges along the courses
      vec2 q = at / vec2(3.36, 2.68), i = floor(q), f = fract(q); float h = hash(vec3(i, face + 51.)); if (h < .055) { vec2 lo = vec2(.05 + .3 * fract(h * 97.), .1 + .3 * fract(h * 231.)), hi = lo + vec2(.25 + .4 * fract(h * 411.), .2 + .35 * fract(h * 713.)), w = wide / vec2(3.36, 2.68) + .004; c *= mix(vec3(1.), h < .028 ? vec3(1.18, 1.16, 1.12) : vec3(.84, .86, .90), inside(lo.x, hi.x, f.x + .016 * mod(floor(at.y / .067), 2.), w.x) * inside(lo.y, hi.y, f.y, w.y)); }
    }
    return max(c, .25);
  }
  
  float downtown = 0.;   // 1 for the towers of icons.js: they mirror stone and glass, not brick houses
  vec3 reflected(vec3 r, float rough); uniform vec3 uSunTint, uSkyTint;   // see light.js and sky.js
  /** What glass on a wall reflects in a direction: the surroundings from light.js, moved up or down as they look from this height, and close by the houses across the street, 20 m away, in the same colours and the same light as in open-sky.js, so that windows and cars mirror one street. */
  vec3 mirrored(vec3 r) {
    float across = max(abs(dot(r, facing)), .1), rise = vWall.y + r.y / across * 20.; vec3 c = reflected(vec3(r.x, clamp((rise - cameraPosition.y) / 20. * across, -1., 3.), r.z), 0.); float day = mix(.05, 1., uDay);
    if (near > 0.) {   // the houses across the street, 20 m away
      vec2 t = vec2(-facing.z, facing.x); float x = dot(vBy.xz, t) + vSeed * 60. + dot(r.xz, t) / across * 20., y = rise, home = floor(x / 9.), a = hash(vec3(home, 3., 5.)), b = hash(vec3(home, 7., 2.));
      vec3 wall = (b < .45 ? mix(vec3(.30, .19, .14), vec3(.25, .30, .34), downtown) : b < .8 ? vec3(.48, .42, .33) : vec3(.34)) * (.8 + .4 * a) * (uSkyTint * (.32 + .010 * clamp(y, 0., 20.)) + uSunTint * max(-dot(uSunAt, facing), 0.) * smoothstep(3., 18., y) * 1.5); vec2 g = fract(vec2(x / 2.6, y / 3.4)); float pane = inside(.3, .7, g.x, .06) * inside(.25, .8, g.y, .05) * step(.8, y);
      wall = mix(wall, mix(vec3(.05), uHaze * .5, smoothstep(6., 22., y)), pane * .8) * (1. + .5 * inside(.17, .25, g.y, .03)); wall *= 1. - .55 * smoothstep(9., 1., y + 3. * sin(x * .9) + 2. * sin(x * 2.3 + 1.));   // darker low down, where trees and cars stand
      vec3 open_ = reflected(vec3(r.x, max(r.y, .32), r.z), 0.); c = mix(c, mix(mix(vec3(.10, .10, .105) * day, wall, smoothstep(-.4, .1, y)), open_, smoothstep(-.3, .3, y - 10. - 16. * a * a)), near * smoothstep(.10, .25, across));
    }
    return c;
  }
  /** The paint of a building's window frames. */
  vec3 framePaint() {
    float f = fract(vSeed * 13.7), a = fract(vSeed * 97.3);
    if (sE.x < .5) return f < .34 ? vec3(.70, .69, .65) : f < .48 ? vec3(.56, .51, .41) : f < .72 ? vec3(.030, .029, .028) : f < .80 ? vec3(.03, .07, .05) : f < .90 ? vec3(.11, .06, .04) : vec3(.29, .30, .29);
    if (sE.x < 1.5) return a < .55 ? vec3(.030, .029, .028) : a < .8 ? vec3(.055, .036, .028) : vec3(.026, .050, .040); if (sE.x < 2.5) return vec3(.74, .74, .72); if (sE.x < 3.5) return a < .6 ? vec3(.44, .45, .45) : vec3(.30, .31, .32); if (sE.x < 4.5) return vec3(.060, .050, .043) * (.7 + .6 * a);
    if (sE.x < 5.5) return a < .5 ? vec3(.08, .13, .11) : a < .75 ? vec3(.15, .055, .035) : vec3(.27, .25, .20); return a < .4 ? vec3(.70, .69, .65) : a < .7 ? vec3(.56, .51, .41) : vec3(.030, .055, .042);
  }
  /** How a window of this size is divided: units side by side, or a wide one between two narrow ones (split: how wide those are), whether two sashes slide in each, and the panes in each sash. */
  void sashes(vec2 size, out float units, out float split, out bool two, out vec2 parts) {
    float s = sA.w; split = 0.; parts = vec2(1.); two = s < 3.5 || s > 8.5 && s < 10.5; units = size.x > 2.35 ? 3. : size.x > 1.6 ? 2. : 1.;
    if (s < .5) return; if (s < 1.5) parts.x = 2.; else if (s < 2.5) parts = vec2(3., 2.); else if (s < 3.5) parts = vec2(4., 1.); else if (s < 4.5) { units = max(1., floor(size.x / .62 + .5)); parts = vec2(2., max(2., floor(size.y / .42 + .5))); } else if (s < 5.5) { units = max(1., floor(size.x / 1.7 + .3)); parts = max(vec2(2.), floor(size / vec2(units, 1.) / vec2(.5, .42) + .5)); }
    else if (s < 6.5) units = size.x > 2.5 ? 3. : 2.; else if (s < 7.5) split = .21; else if (s < 8.5) units = max(1., floor(size.x / 1.35 + .5)); else if (s < 9.5) parts = vec2(3., 3.); else if (s < 10.5) parts.y = 2.; else if (s < 11.5) split = .24; else units = size.x > 2.4 ? 2. : 1.;
    if (units > 1.5 && s > .5 && s < 2.5) parts.x = 2.; if (split > 0.) units = 1.;
  }
  /** How far a blind is drawn down in a window, 0 to 1. The same number near and far, so that nothing changes as one comes closer. */
  float shades = 1., lampAlways = 0.;   // for icons.js: fewer blinds; every window lit, because it says by itself which are
  float drawn(vec2 id, float face) { float b = hash(vec3(id, face + 23.)); return shades * (b < .40 ? 0. : b < .86 ? .10 + .62 * fract(b * 9.) : 1.); }
  vec3 blindPaint(vec2 id, float face) { float a = fract(hash(vec3(id, face + 11.)) * 7.3); return a < .62 ? vec3(.80, .79, .74) : a < .80 ? vec3(.70, .62, .46) : a < .92 ? vec3(.46, .47, .47) : vec3(.30, .22, .15); }

  /** A window: frame, sashes, blinds or curtains, and the room behind. u is a place on it, from 0 to size; "top" is its height right here, less under an arch. */
  vec3 window(int k, vec2 u, vec2 size, float top, vec2 w, vec2 slip, vec2 id, float face) {
    float a = hash(vec3(id, face + 11.)), b = hash(vec3(id, face + 23.)), on = max(lampAlways, step(.70, hash(vec3(id + .5, face)))), px = max(w.x, w.y); vec3 paint = framePaint();
    // Units side by side with a post between them, sashes above each other, bars across and up in each.
    float X = u.x / size.x, l = 0., r = 1., units, split; bool two, steel = sA.w > 4.5 && sA.w < 5.5; vec2 parts; sashes(size, units, split, two, parts); if (split > 0.) { l = X < split ? 0. : X < 1. - split ? split : 1. - split; r = l <= 0. ? split : l < .5 ? 1. - split : 1.; two = sA.w < 7.5 && (l <= 0. || r >= 1.); } else { l = clamp(floor(X * units), 0., units - 1.) / units; r = l + 1. / units; }
    float meet = size.y * (sA.w < .5 && fract(vSeed * 41.9) > .8 ? .64 : .5); bool low = two && u.y < meet; if (low && sA.w > 2.5 && sA.w < 3.5) parts = vec2(1.); vec2 q = u + slip * (low ? .045 : 0.), lo = vec2(l * size.x, two && !low ? meet - .02 : 0.), hi = vec2(r * size.x, low ? meet + .02 : top), rim = steel || sA.w > 3.5 && sA.w < 4.5 ? vec2(.032) : two ? vec2(.075, .06) : vec2(.05);
    vec2 e = min(q - lo, hi - q), e2 = min(q + slip * .04 - lo, hi - q - slip * .04), g = (hi - lo) / parts, d = abs(fract((q - lo) / g + .5) - .5) * g; float thin = steel ? .013 : .010;
    float edge = 1. - smoothstep(rim.x - w.x, rim.x + w.x, e.x) * smoothstep(rim.y - w.y, rim.y + w.y, e.y), side = 1. - smoothstep(rim.x - w.x, rim.x + w.x, e2.x) * smoothstep(rim.y - w.y, rim.y + w.y, e2.y);
    vec2 bar2 = (1. - smoothstep(vec2(thin) - w, vec2(thin) + w, d)) * min(vec2(1.), thin * 1.6 / w) * step(1.5, parts); float bars = max(bar2.x, bar2.y), frame = max(edge, bars);
    vec2 pane = floor((q - lo) / g) + (low ? 7. : 0.) + floor(l * 9.); vec3 c; float level;
    // Behind the glass: a blind drawn part of the way, curtains, or neither.
    float part = k == 6 ? 0. : drawn(id, face); vec2 h = u + slip * .10; float cloth = smoothstep(-w.y, w.y, h.y - size.y * (1. - part)) * step(.01, part), open_ = .08 + .27 * fract(a * 31.), curtain = k == 6 || k == 2 || a > .36 ? 0. : 1. - inside(size.x * open_, size.x * (1. - open_), h.x + .03 * sin(h.y * 3.), w.x + .01);
    if (px < .07) { vec4 room_ = room(h, size, slip, vec3(id, face), k == 6 ? 7. : 4., .8); c = room_.rgb; level = room_.w; } else { c = vec3(.45, .40, .33); level = .5; }
    vec3 shade_ = blindPaint(id, face), lace = a < .24 ? vec3(.76, .75, .71) : a < .30 ? vec3(.40, .33, .22) : vec3(.22, .10, .08); float slats = step(.45, fract(b * 57.));
    c = mix(c, lace * (.80 + .20 * sin(h.x * 46. + 3. * sin(h.x * 11.)) * (1. - smoothstep(.01, .04, w.x))), curtain); c = mix(c, shade_ * (1. - .22 * slats * step(.6, fract(h.y / .05)) * (1. - smoothstep(.008, .022, w.y))) * (1. - .35 * line(h.y - size.y * (1. - part) - .015, .015, w.y) * min(1., .02 / w.y)), cloth); level = mix(mix(level, .42, curtain), .48, cloth);
    light(c, on * level * 1.5 * (1. - frame), fract(a * 7. + b), k == 2 && vTop > 0. && vWall.y > 25. || k == 8 && sF.z < 1.);
    c *= mix(.025 + .06 * a, mix(.46, .60, fract(a * 5.)), max(curtain * .8, cloth)) * (1. - .45 * smoothstep(.40, 0., top - u.y) - .25 * smoothstep(.12, 0., u.x)); if (low) c *= 1. - .45 * inside(meet - .12, meet + .02, u.y, w.y + .02);   // the upper sash shades the lower one
    vec3 wood = paint * (.66 + .34 * smoothstep(.0, .06, min(e.x, e.y))) * (1. - .25 * step(edge, bars) * step(edge, .5)); c = mix(c, paint * .42, side * (1. - frame)); c = mix(c, wood, frame);
    warp = (vec3(hash(vec3(id + pane * .37, face + 1.)), hash(vec3(id + pane * .53, face + 2.)), hash(vec3(id - pane * .71, face + 4.))) - .5) * (k == 6 ? .030 : .045) + vec3(sin(u.y * 5.1 + a * 40.), sin(u.x * 6.3 + b * 40.), sin(u.y * 4.3 + b * 40.)) * (k == 4 || k == 8 ? .0015 : .003); shine = .80 * (1. - frame) * (1. - side); return c;
  }
  /** Rolling shutters. */
  vec3 shutter(vec2 u, vec2 w, float a) { float f = u.y / .085, fine = 1. - smoothstep(.007, .022, w.y); tilt.y += cos(f * 6.2832) * .8 * fine; vec4 s = surface(u, 7); return mix(vec3(.36, .37, .37), vec3(.24, .27, .30), step(.6, a)) * (.8 + .5 * s.r) * (1. - .3 * fine * step(.85, fract(f))); }
  const vec3 CLOTH[8] = vec3[8](vec3(.03, .10, .06), vec3(.20, .02, .03), vec3(.02, .035, .10), vec3(.025, .025, .028), vec3(.36, .03, .02), vec3(.03, .12, .09), vec3(.16, .07, .03), vec3(.30, .28, .24));

  const vec3 GOODS[8] = vec3[8](vec3(.62, .55, .42), vec3(.05, .07, .14), vec3(.42, .08, .05), vec3(.52, .33, .08), vec3(.09, .18, .10), vec3(.74, .72, .66), vec3(.07, .065, .06), vec3(.36, .20, .11));

  /** A shop. q: metres from its left edge and up, wide_: its width, top: where the opening ends and the sign begins. */
  vec3 shopFront(vec3 c, vec3 tone, vec2 q, float wide_, float id, vec2 w, vec2 slip, vec2 ray, float top, float face) {
    float a = hash(vec3(id, face, 11.)), b = hash(vec3(id, face, 12.)), d = hash(vec3(id, face, 13.)), e = hash(vec3(id, face, 14.)), L = .24, R = wide_ - .24; vec2 turn, spot;
    vec3 metal = e < .42 ? vec3(.035, .035, .038) : e < .72 ? vec3(.42, .43, .44) : e < .86 ? vec3(.05, .09, .07) : vec3(.17, .08, .04);
    float band = inside(top, top + 1.14, q.y, w.y) * inside(.06, wide_ - .06, q.x, w.x); c = mix(c, tone * (1. - .25 * inside(top + .10, top + 1.02, q.y, w.y) * inside(.2, wide_ - .2, q.x, w.x)), band); tilt = mix(tilt, vec2(0.), band); float ledge = jut(q, slip, vec2(.02, top + 1.1), vec2(wide_ - .02, top + 1.22), .14, w, turn, spot); c = mix(c, tone * .8 + .06, ledge); tilt = mix(tilt, turn, ledge);
    veil = max(veil, shade(q, ray, vec2(.02, top + 1.1), vec2(wide_ - .02, top + 1.22), .14, w)); lamp = 0.;
    float open = inside(L, R, q.x, w.x) * (1. - smoothstep(top - w.y, top + w.y, q.y));
    if (open > 0.) {
      vec3 s; float gloss = 0., bright = 0.; vec2 h = q + slip * .15, bow = vec2(0.); bool shut = d < (uDay < .5 ? .17 : .04); float deep = .15; s = metal;
      if (shut) { bow = tilt; tilt = vec2(0.); s = shutter(h, w, b); vec2 z = tilt; tilt = bow; bow = z; s = mix(s, metal, 1. - inside(L + .06, R - .06, h.x, w.x)); }
      else {
        float dw = 1.05, dx = a < .4 ? L + .12 : a < .75 ? R - dw - .12 : wide_ * .5 - dw * .5, way = inside(dx - .08, dx + dw + .08, h.x, w.x), panes = max(1., floor((R - L) / 1.7 + .5)), pw = (R - L) / panes, sill = .28 + .34 * b; vec4 r; vec2 p = h; bool door = way > .5;
        if (door) { p = q + slip * .95; deep = .95; }
        float gap = door ? line(p.x - dx - dw * .5, dw * .5, w.x) : 1.;
        if (p.y < 0.) s = vec3(.26, .25, .24);
        else {
          // Goods stand right behind the glass, shelves with more along the walls further in.
          r = room(vec2(p.x - L, p.y), vec2(R - L, top - .2), slip, vec3(id, face, 5.), 4.5, 0.); vec2 in_ = p + slip * .4; float col = .34 + .5 * fract(b * 7.), n = floor(in_.x / col), g = hash(vec3(n, id, face + 31.)), x = (in_.x / col - n - .5) * col, tall = .25 + 1.05 * g * (.4 + .6 * step(.3, b)), y = in_.y - sill - .05;
          vec3 hue = GOODS[int(hash(vec3(n, id, face + 37.)) * 7.99)] * (.8 + .4 * fract(g * 13.)) * (.55 + .6 * smoothstep(-.1, 1.4, y));
          float body = b < .45 ? line(x, col * .40, w.x) * inside(0., tall, y, w.y) : max(line(x, col * .30 * (1. - .35 * smoothstep(tall * .5, tall * .8, y)), w.x) * inside(0., tall * .8, y, w.y), 1. - smoothstep(.085 - w.x, .085 + w.x, length(vec2(x, y - tall * .92))));
          vec2 back = p + slip * 2.6, sh = vec2(back.x / .22, back.y / .46), si = floor(sh), sf = fract(sh); float has = hash(vec3(si, face + id)); vec3 goods = GOODS[int(fract(has * 23.) * 7.99)]; vec3 shelves = mix(r.rgb * .8, goods, inside(.06, .94, sf.x, w.x * 4.) * inside(.08, .40 + .45 * has, sf.y, w.y * 2.)) * (.55 + .45 * smoothstep(1., .55, sf.y)) ; shelves *= 1. - .5 * inside(0., .07, sf.y, w.y * 2.);
          vec3 in3 = back.y > .1 && back.y < 2.4 && b < .75 ? mix(shelves, r.rgb, smoothstep(.10, .3, max(w.x, w.y) * 4.)) : r.rgb; in3 = mix(in3, hue, body * (door ? 0. : 1.)); in3 = mix(in3, vec3(.45, .38, .30), door ? 0. : inside(sill - .1, sill + .05, in_.y, w.y)); bright = mix(max(r.w, .5), .95, body);
          float rim = door ? max(1. - inside(dx + .07, dx + dw - .07, p.x, w.x), max(line(p.y - 2.2, .05, w.y), max(line(p.y - .12, .14, w.y), line(p.y - 1.02, .025, w.y)))) : max(max(1. - inside(L + .05, R - .05, h.x, w.x), line(abs(fract((h.x - L) / pw + .5) - .5) * pw, .025, w.x)), max(line(h.y - sill, .035, w.y), max(line(h.y - top + .03, .06, w.y), top > 2.9 ? line(h.y - 2.6, .03, w.y) : 0.)));
          float poster = door || a > .55 ? 0. : inside(.25, .75, h.x - L - floor(a * 9.) * .3, w.x) * inside(sill + .5, sill + 1.2, h.y, w.y); in3 = mix(in3, mix(vec3(.75, .72, .62), hue * 1.2, step(.3, a)) , poster);
          float low = door ? 0. : 1. - smoothstep(sill - w.y, sill + w.y, h.y); s = in3 * vec3(1.12, .97, .76) * (.16 + .46 * bright); gloss = .34 * (1. - rim) * (1. - low) * (1. - .7 * poster); s = mix(s, metal, rim); s = mix(s, mix(metal, tone, step(.5, fract(e * 9.))) * (.75 + .25 * inside(.06, .94, fract((h.x - L) / pw), .02)), low);
          if (door && gap < .5) { s = mix(metal, r.rgb * .3, .6 * step(sill, p.y)); gloss = .35; }
          bright *= (1. - rim) * (1. - low); light(in3, bright * (d < .30 ? 0. : 1.15), fract(e * 5. + a) * .94, b > .7);
        }
      }
      // The sides of the opening, and the shadow of its upper edge.
      float seen = inside(L, R, h.x, w.x) * (1. - smoothstep(top - w.y, top + w.y, h.y)); if (seen < 1.) { s = mix(c * .75, s, seen); gloss *= seen; lamp *= seen; bow = mix(h.y > top ? vec2(0., -4.) : vec2(h.x < L ? 4. : -4., 0.), bow, seen); }
      vec2 sun = h + ray * deep; c = mix(c, s, open); tilt = mix(tilt, bow, open); shine = mix(shine, gloss, open); lamp *= open; veil = mix(veil, 1. - inside(L, R, sun.x, w.x + .01) * (1. - smoothstep(top - .01 - w.y, top + .01 + w.y, sun.y)), open);
    }
    float fold = hash(vec3(id, face, 17.));
    if (fold < .34 && top > 2.7) {   // an awning, a metre out
      const float OUT = 1.05; float hi = top + .06, lo = top - .52, fall = (hi - lo) / OUT, far = (q.y - hi) / (slip.y - fall); vec2 f = q - slip * OUT, u = q - slip * far; vec3 cloth = CLOTH[int(fold * 23.5)]; float side = inside(.1, wide_ - .1, f.x, w.x), flap = side * inside(lo - .22 - .03 * abs(sin(f.x * 12.)), lo, f.y, w.y), roof = far > 0. && far < OUT ? inside(.1, wide_ - .1, u.x, w.x) : 0., cover = max(flap, roof);
      if (fract(fold * 97.) < .4) cloth = mix(cloth, vec3(.62, .60, .54), step(.5, fract((roof > flap ? u.x : f.x) / .5))); veil = max(veil, shade(q, ray, vec2(.1, lo - .1), vec2(wide_ - .1, hi - .1), OUT, w));
      bool under = roof > flap && slip.y > fall; c = mix(c, cloth * (under ? .5 : 1.) * (.94 + .06 * sin(u.x * 9.)), cover); tilt = mix(tilt, roof > flap ? vec2(0., under ? -1.6 : 1.6) : vec2(0., .1), cover); shine *= 1. - cover; veil *= 1. - cover; lamp *= 1. - cover * (under ? .5 : .85);
    }
    return c;
  }
  /** A door in an opening from 0 to size. Kinds: 0 a panelled house door with a light above, 1 a glazed lobby door. */
  vec3 doorway(vec2 u, vec2 size, vec2 w, vec2 slip, int kind, float a) {
    float leaf = kind == 0 ? size.x : size.x * .5, x = mod(u.x, leaf), rim = max(1. - inside(.07, leaf - .07, x, w.x), 1. - inside(-1., size.y - .07, u.y, w.y)), head = size.y - (kind == 0 ? .52 : .45); vec3 paint = kind == 1 ? (a < .5 ? vec3(.05, .045, .04) : vec3(.36, .25, .10)) : a < .25 ? vec3(.03, .035, .035) : a < .45 ? vec3(.03, .08, .05) : a < .6 ? vec3(.17, .03, .025) : a < .8 ? vec3(.16, .075, .035) : vec3(.05, .08, .14), c = paint;
    vec4 r = room(u, size, slip, vec3(a, 3., 9.), 6., 0.); float pane = (1. - rim) * inside(head + .05, size.y - .07, u.y, w.y);
    if (kind == 1) pane = max(pane, (1. - rim) * inside(.24, head - .05, u.y, w.y) * (1. - line(u.y - 1.05, .03, w.y)));
    else { vec2 v = abs(vec2(x - leaf * .5, 0.)); float in1 = inside(.16, leaf - .16, x, w.x), low = in1 * inside(.22, .85, u.y, w.y), high = in1 * inside(1.02, head - .16, u.y, w.y), inner = inside(.20, leaf - .20, x, w.x) * max(inside(.26, .81, u.y, w.y), inside(1.06, head - .20, u.y, w.y)); if (a > .5) pane = max(pane, inner * step(1., u.y)); c *= 1. - .35 * (max(low, high) - inner); }
    light(r.rgb, pane * r.w * 1.3, a * .7, false); shine = .5 * pane; return mix(c, r.rgb * .22, pane);
  }

  /** Balconies: slabs that stick out, with bars, panels or glass around them. Returns their colour, and how much of the pixel they cover. "last" is the number of floors. */
  vec4 porches(vec2 at, vec2 run, vec2 g, vec2 cell, float n, float foot, float last, vec2 slip, vec2 ray, vec2 w, vec3 wall, inout float shadow, out vec2 turn) {
    float FAR = 1.4, s = fract(vSeed * 71.3); vec2 b = g - slip * FAR / cell, spot, t2; turn = vec2(0.); float two = cell.x < 2.2 ? 2. : 1., x = floor(b.x / two), y = floor(b.y + .08); n = floor(n / two); if (!balcony(x, n) || x < 0. || x > n - .5) x = floor(g.x / two); if (slip.y > 0. && b.y - y > .42) y += 1.; bool here = balcony(x, n) && x > -.5 && x < n - .5 && y > .5 && y < last - .5; vec4 c = vec4(0.); if (!here) return c;
    vec2 q = vec2(g.x * cell.x, at.y); float l = (x * two + .06) * cell.x, r = (x * two + two - .06) * cell.x, up = foot + y * cell.y; vec3 slab = mix(vec3(dot(wall, vec3(.33))), vec3(.50, .49, .46), .7), rail = s < .45 ? vec3(.035) : s < .72 ? mix(wall, vec3(.45), .35) : vec3(.22, .30, .32);
    float a = jut(q, slip, vec2(l, up - .16), vec2(r, up + .04), FAR, w, turn, spot), fence = jut(q, slip, vec2(l, up + .04), vec2(r, up + 1.08), FAR, w, t2, spot), bars = s < .45 ? mix(.34, max(line(fract((abs(t2.x) > 1. ? slip.x * 0. + spot.y * 0. + q.x : spot.x) / .12) - .5, .10, w.x / .12), step(up + 1.02, spot.y)), 1. - smoothstep(.02, .05, w.x)) : s < .72 ? 1. : .45;
    shadow = max(shadow, max(shade(q, ray, vec2(l, up - .16), vec2(r, up + .04), FAR, w), .6 * shade(q, ray, vec2(l, up), vec2(r, up + 1.), FAR, w)));
    c = vec4(rail * (t2.y < 0. ? .5 : 1.), fence * bars); c.rgb = mix(c.rgb, slab * (turn.y < 0. ? .45 : 1.), a); c.a = max(c.a, a); turn = a > .5 ? turn : t2; return c;
  }
  /** How far an arch comes down at x, -1 to 1 across the window; high: from its foot to its top. */
  float bow(float x, float high) { x = min(abs(x), 1.); return sC.z > 1.5 ? high * 1.25 * (1. - sqrt(1. - x * .96)) : high * (1. - sqrt(max(0., 1. - x * x))); }
  /** How high the arch over a window on this floor is, 0 for none. */
  float arched(int k, float y, float last, float foot, float wide_) {
    if (sC.z <= 0.) return 0.; bool top = y > last - 1.5, yes = sC.w < .5 || (sC.w < 2.5 ? top || sC.w > 1.5 && y < .5 && (k != 1 || foot > 0.) : tall > 17. && (top || storeys.x > .5 && abs(y - storeys.x + 1.) < .1)); if (!yes) return 0.; return sC.z < .9 ? sC.z : min(wide_ * .5, 1.15);
  }

  /** The wall from close by. n: how many windows fit between its ends, 0 if unknown. */
  vec3 closeUp(int k, vec2 at, vec2 wide, vec2 run, vec2 g, vec2 cell, vec4 p, float n, float start, bool holes, float last, float face, vec3 fn, float high, float foot, vec3 wall, vec3 trim, vec3 board, float unit) {
    vec3 v = normalize(vWall - cameraPosition); vec2 t = vec2(-fn.z, fn.x), w = max(wide * .6, .002), turn, spot; float sun = dot(uSunAt, fn); vec2 slip = vec2(dot(v.xz, t), v.y) / max(abs(dot(v, fn)), .14), ray = clamp(vec2(dot(uSunAt.xz, t), uSunAt.y) / max(sun, .1), -4., 4.);
    float below = high - at.y, own = vSeed, own2 = fract(vSeed * 7.31), own3 = fract(vSeed * 29.3), fine = 1. - smoothstep(.03, .07, max(wide.x * .4, wide.y)); bool street = vFront > 1.5, over = vFront > .9, shops = vFront > 3.5; tilt = vec2(0.); veil = 0.; lamp = 0.;
    float warmth = vPaint.g / max(vPaint.r, .001), bright = dot(vPaint, vec3(.3, .59, .11));
    int m = k == 0 ? 0 : k == 1 ? (bright > .3 ? (own2 < .5 ? 1 : 0) : warmth > .33 && bright < .2 ? 2 : warmth < .6 ? 0 : 4) : k == 2 ? (bright < .42 ? 6 : 1) : k == 4 ? (warmth < .64 || bright > .5 ? 0 : 3) : k == 5 ? (warmth < .6 ? 0 : 7) : k == 6 ? (warmth < .5 || own2 < .3 ? 0 : own2 < .65 ? 3 : 4) : 5;
    if (faced > 1.5) m = 2; else if (faced > .5) m = at.y < foot + storeys.x * cell.y && fract(vSeed * 11.3) < (k == 2 ? .18 : .40) + sG.z ? 8 : k == 2 ? m : 1; vec3 c = wall; bool base = (k == 2 || k == 0 && faced > .5) && street && at.y < foot + max(storeys.x, 1.) * cell.y + .1 && !shops;
    if (m == 7) { float lap = own2 < .5 ? .115 : .19, y = fract(at.y / lap); c = wall * (.97 + .06 * hash(vec3(floor(at.y / lap), floor(at.x / 3.6 + hash(vec3(floor(at.y / lap), 1., face))), face))) * (1. - .42 * (1. - smoothstep(.02, .05, wide.y)) * inside(-.2, .10, y, w.y / lap)); tilt.y -= .10 * fine; c *= .96 + .08 * surface(at, 5).r; }
    else if (k == 3) c = wall; else c = skin(wall, m, at, wide, face, m == 1 || m == 6 ? (base ? .045 : k == 1 ? .005 : .010) : m == 2 && own3 > .4 ? .006 : 0.);
    if (sG.z > .5 && k == 1 && faced < .5 && at.y < foot + cell.y * .96 && vFront > .9) c = skin(wall, 8, at, wide, face, 0.);
    if (k == 8 && m == 5) { vec2 d = vec2(line(abs(fract(g.x + .5) - .5) * cell.x, .008, w.x), line(abs(fract(g.y + .5) - .5) * cell.y, .008, w.y)) * min(vec2(1.), .02 / wide); c *= 1. - .55 * max(d.x, d.y); }
    float dirt; vec3 worn = weather(at, wide, face, m, below, dirt); c *= mix(vec3(1.), worn, k == 3 || k == 8 ? .25 : k == 7 ? .5 : m == 1 ? .75 : 1.);
    vec3 plain = c;

    vec2 id = floor(g), q = (g - id) * cell, lo = p.xz * cell, hi = p.yw * cell; float D = sA.z, arch = 0.; bool ribbon = p.y - p.x > .985; if (ribbon) { lo.x = -9.; hi.x = cell.x + 9.; } int what = holes && at.y > foot && id.y < last ? 1 : 0;   // 0 nothing 1 a window 2 a house door 3 a lobby 4 a low window with bars 5 a gate
    float topY = foot + hi.y + id.y * cell.y; if (what == 1 && (topY < 1.4 || foot + lo.y + id.y * cell.y < .3)) what = 0;
    if (k == 5 && hash(vec3(id, face)) < (street ? .06 : .32)) what = 0;
    float doorBay = vFront > 2.2 && vFront < 3.5 ? -9. : own2 < .5 ? 0. : n - 1.;
    if (what == 1) {
      if (k == 1 && foot > 0. && id.y < .5) lo.y = .10 * cell.y;                                             // tall parlour windows
      arch = arched(k, id.y, last, foot, hi.x - lo.x);
    }
    if (street && !shops && n > .5) {
      if (k == 1 && foot > 0.) {   // a stoop leads up to the parlour floor; below it is a low floor with bars
        if (at.y < foot) { what = id.x == doorBay ? 0 : 4; q.y = at.y; lo.y = .55; hi.y = min(foot - .45, 1.95); arch = 0.; }
        if (id.x == doorBay && at.y >= foot && id.y < .5) { what = 2; lo.y = 0.; lo.x = cell.x * .5 - .62; hi.x = cell.x * .5 + .62; hi.y = min(2.75, cell.y * .84); }
      } else if (k == 5 || k == 1) { if (id.x == doorBay && id.y < .5) { what = 2; ribbon = false; lo = vec2(cell.x * .5 - .47, .3); hi = vec2(cell.x * .5 + .47, 2.62); arch = 0.; } }
      else if (k == 6 && id.y < .5) { if (hash(vec3(id.x, face, 9.)) < .4) { what = 5; lo = vec2(.10 * cell.x, 0.); hi = vec2(.90 * cell.x, 3.3); } }
      else if (run.y > 8. && k != 3 && k != 7 && k != 6 && at.y < min(cell.y, 4.)) { float x = run.x - run.y * .5; vec2 mid = (vec2(id.x, id.x + 1.) * cell.x) - run.y * .5; if (abs(x) < 2.) { what = 3; ribbon = false; arch = 0.; q = vec2(x + 2., at.y); lo = vec2(.9, 0.); hi = vec2(3.1, 2.65); } else if (mid.x < 2. && mid.y > -2.) what = 0; }
    }

    // Ornament of the wall itself: courses of stone, corners, a plinth, columns.
    float sillDepth = sD.y;
    if (over && k != 3 && sD.w > .5 && tall > 6.) {   // courses of stone: over the lowest floors, under the top one, at the sills, or the edge of every floor
      for (int i = 0; i < 3; i++) {
        if (!has(sD.w, i < 2 ? float(i + 1) : sD.w > 7.5 ? 8. : 4.)) continue; float y = i == 0 ? (storeys.x > 0. ? foot + storeys.x * cell.y : shops ? foot + .12 : foot + cell.y * (k == 1 && foot > 0. ? .02 : 1.02)) : i == 1 ? foot + (last - max(storeys.y, 1.)) * cell.y : foot + (sD.w > 7.5 ? floor(g.y + .5) * cell.y : (floor(g.y - p.z + .5) + p.z) * cell.y - .06), h = i < 2 ? .13 : sD.w > 7.5 ? .11 : .075, far = i < 2 ? .09 : sD.w > 7.5 ? .02 : .05;
        if (i == 1 && last < 3.5 || i > 1 && (y < foot + .1 || y > foot + last * cell.y + .2) || abs(at.y - y) > 1.1) continue; vec3 stone = sD.w > 7.5 && i > 1 ? mix(wall, vec3(.46, .45, .42), .8) : trim; float b = jut(at, slip, vec2(-1e4, y - h), vec2(1e4, y + h), far, w, turn, spot); c = mix(c, stone * (1. + dirt * .3), b); tilt = mix(tilt, turn + vec2(0., (spot.y - y) * 5.), b); veil = max(veil, shade(at, ray, vec2(-1e4, y - h), vec2(1e4, y + h), far, w) * (1. - b)); c *= 1. - .30 * (1. - b) * under(y - h - at.y, .30) * step(.05, far);
      }
    }
    if (over && run.y > 5. && own2 < sD.z && tall > 6. && at.y > foot && below > .9) { float row = floor(at.y / .42), long_ = mod(row, 2.) < 1. ? .62 : .40, d = min(run.x, run.y - run.x), f = fract(at.y / .42) * .42; float b = 1. - smoothstep(long_ - w.x, long_ + w.x, d); c = mix(c, trim * (1. - .4 * (1. - inside(.012, .408, f, w.y))) * (1. + dirt * .3), b); tilt *= 1. - b; }   // corner stones
    if (street && !shops && k != 3 && k != 5 && k != 7 && foot < .1 && at.y < 1.1) { float b = jut(at, slip, vec2(-1e4, -1.), vec2(1e4, .82), .05, w, turn, spot); vec3 stone = k == 0 || k == 4 ? mix(trim, vec3(.33, .32, .30), .6) : trim * .82; c = mix(c, stone * (.8 + .4 * surface(at, 6).r), b); tilt = mix(tilt, turn, b); }   // the plinth
    if (k == 7 && over) {   // columns between the windows, a ledge over every floor
      float x = (abs(fract(g.x + .5) - .5)) * cell.x * sign(fract(g.x + .5) - .5), r = min(p.x * cell.x * .62, .22), y = q.y, shaft = line(x, r, w.x), cap = max(inside(hi.y - .05, hi.y + .22, y, w.y), inside(lo.y - .42, lo.y - .05, y, w.y)) * line(x, r * 1.3, w.x); if (at.y > foot) { tilt = mix(tilt, vec2(x / r * 1.6, 0.), shaft * step(lo.y - .4, y) * step(y, hi.y + .2)); c *= 1. - .35 * smoothstep(.55, 1., abs(x) / r) * shaft - .4 * inside(r, r * 1.35, abs(x), w.x); tilt = mix(tilt, vec2(0., (fract(y / .11) - .5) * 1.4 * fine), cap); }
      float e = foot + floor((at.y - foot) / cell.y + .5) * cell.y, b = jut(at, slip, vec2(-1e4, e - .11), vec2(1e4, e + .10), .28, w, turn, spot) * step(foot - .1, e); c = mix(c, wall * (1. + dirt * .3), b); tilt = mix(tilt, turn + vec2(0., (fract((spot.y - e) / .1) - .5) * 1.2 * fine), b); veil = max(veil, shade(at, ray, vec2(-1e4, e - .11), vec2(1e4, e + .10), .28, w) * (1. - b));
    }

    if (k == 3) {   // a curtain wall: thin posts, a panel in front of each floor slab, glass, and offices with strip lights
      bool hall = street && at.y < 5.; vec2 key = id + vec2(start, 0.); float who = hash(vec3(key, face + vSeed * 91.)), area = hash(vec3(floor(key / vec2(4., 3.)), face)), y = hall ? at.y : q.y, slab = hall ? line(at.y - 4.85, .28, w.y) : 1. - smoothstep(lo.y - w.y, lo.y + w.y, y), post = jut(vec2(q.x < cell.x * .5 ? q.x : q.x - cell.x, 0.), vec2(slip.x, 0.), vec2(-.035, -9.), vec2(.035, 9.), ribbon ? .01 : .06 + sE.z, w, turn, spot) * (ribbon ? step(lo.y, y) : 1.), rail = max(line(y - (hall ? 2.7 : lo.y), .03, w.y), hall ? line(y - .06, .08, w.y) : line(y, .02, w.y)); post *= min(1., .16 / wide.x); rail *= min(1., .08 / wide.y);
      vec3 tint = clamp(vPaint * 1.25, 0., 1.), pan = vPaint * (1. + sG.y) * (.34 + .46 * (.25 + .35 * who + .3 * area)); float drop = who < .4 ? .15 + .7 * fract(who * 17.) : 0., on = hall ? 1. : max(step(.84, hash(vec3(key + .5, face))), step(.93, area));
      vec2 u = vec2(q.x, hall ? at.y : q.y - lo.y); vec2 far = u + slip * .1; float d = (slip.y > 0. ? (hall ? 4.6 : hi.y - lo.y + .25) - u.y : u.y + (hall ? 0. : .5)) / max(abs(slip.y), .02), deep = min(d, hall ? 9. : 8.); vec2 h = at + slip * deep; vec3 in_ = deep < d ? vec3(.55, .54, .50) * (.8 + .2 * step(.5, fract(h.x / 5.))) : slip.y > 0. ? vec3(.62) : vec3(.24, .23, .22); float strips = slip.y > 0. && deep >= d ? line(fract(deep / 2.4) - .5, .06, .02) * step(.2, fract(h.x / 1.5)) : 0.;
      float blind = hall ? 0. : smoothstep(-w.y, w.y, u.y - (hi.y - lo.y) * (1. - drop)); in_ = mix(in_, vec3(.7), blind); light(in_, on * (1. - slab) * (mix(.50 / (1. + .06 * deep) + strips, .5, blind)), .85, true); lampTone = mix(lampTone, lampTone * tint * 1.6, .35);
      c = mix(pan, in_ * tint * .30, hall ? .7 : .30 + .3 * blind); c = mix(c, vPaint * .50 * sE.y * (1. + dirt * .2), slab); if (has(sD.w, 8.) && !hall) c = mix(c, vec3(.55, .55, .53), line(q.y - step(.5, g.y - id.y) * cell.y, .13, w.y)); c = mix(c, sE.z > .1 ? framePaint() : vPaint * .55 + .03, max(rail, post)); tilt = mix(vec2(0.), turn, post); shine = mix(.85, .45, slab) * (1. - .8 * max(rail, post)); lamp *= 1. - max(rail, post); warp = (vec3(who, area, fract(who * 13.)) - .5) * .03; if (sF.z > 1.5 && vFront > .4 && n > .5) { vec2 t2; vec4 b = porches(at, run, g, cell, n, foot, last, slip, ray, w, vPaint, veil, t2); c = mix(c, b.rgb, b.a); shine *= 1. - b.a; lamp *= 1. - b.a; } bend = vec3(t.x * tilt.x, tilt.y, t.y * tilt.x); return c;
    }

    if (sE.y != 1. && holes && at.y > foot + max(storeys.x * cell.y, lo.y) && id.y < last && k != 3) {   // panels between a window and the one above it
      float x = inside(lo.x - .01, hi.x + .01, q.x, w.x) * (1. - inside(lo.y - .02, hi.y + .02, q.y, w.y)); c = mix(c, plain * sE.y, x); float d = q.y < lo.y ? lo.y - q.y : q.y - hi.y, e = min(d - .10, min(q.x - lo.x, hi.x - q.x) - .10); c *= 1. - .25 * x * line(e, .012, w.y) * min(1., .02 / w.y); c *= 1. - .3 * x * exp(-max(min(q.x - lo.x, hi.x - q.x), 0.) / .08) * step(.05, sE.z);
    }
    if (what > 0) {
      vec2 mid = (lo + hi) * .5, half_ = (hi - lo) * .5; float over_ = arch > 0. ? bow((q.x - mid.x) / half_.x, arch) : 0., open = inside(lo.x, hi.x, q.x, w.x) * inside(lo.y, hi.y - over_, q.y, w.y); vec2 h = q + slip * D; bool door = what == 2 || what == 3 || what == 5;
      if (open < 1.) {   // what frames the opening
        if (!door && sillDepth > 0. && q.y < lo.y + .35) {
          vec2 a = vec2(lo.x - .07, lo.y - .13), b = vec2(hi.x + .07, lo.y); if (sD.x < .5) { a.x = lo.x; b.x = hi.x; } if (sD.x > 6.5 && sD.x < 7.5) a.y -= .05; float s = jut(q, slip, a, b, sillDepth, w, turn, spot); c = mix(c, k == 5 ? vec3(.78) : trim * (1.04 + dirt * .3), s); tilt = mix(tilt, turn, s); veil = max(veil, shade(q, ray, a, b, sillDepth, w) * (1. - s)); c *= 1. - .30 * step(q.y, lo.y - .13) * smoothstep(1.3, .0, lo.y - .13 - q.y) * inside(lo.x, hi.x, q.x, .10) * max(0., .15 - dirt * 1.6);   // the sill, and where the rain runs off it
        }
        float rise = q.y - hi.y + over_, along = q.x - mid.x;
        float kind = what == 2 && k != 5 ? 2. : sD.x; if (rise < -1.4 && kind < 4.5) {}
        else if (kind > .5 && kind < 1.5) { float band = inside(lo.x - .10, hi.x + .10, q.x, w.x) * inside(0., .20, rise, w.y); c = mix(c, trim * (1. + dirt * .3), band); tilt *= 1. - band; }   // a flat stone
        else if (kind > 1.5 && kind < 2.5 || kind > 6.5 && kind < 7.5) {   // a lintel that sticks out like a small roof, or a hood on two brackets
          bool hood = kind > 3.; float far = hood ? .26 : k == 1 ? .15 : .10, e = hood ? .19 : .12; vec2 a = vec2(lo.x - e, hi.y + (hood ? .24 : .14)), b = vec2(hi.x + e, hi.y + (hood ? .38 : .28));
          if (arch < .3) { c = mix(c, trim * (1. + dirt * .3) * .96, inside(lo.x - e * .6, hi.x + e * .6, q.x, w.x) * inside(0., a.y - hi.y, rise, w.y)); if (hood) { float side = along < 0. ? lo.x - .10 : hi.x + .10; vec2 a2 = vec2(side - .07, hi.y - .24), b2 = vec2(side + .07, hi.y + .24); float s = jut(q, slip, a2, b2, .16, w, turn, spot); c = mix(c, trim * (1. + dirt * .3), s); tilt = mix(tilt, turn, s); veil = max(veil, shade(q, ray, a2, b2, .16, w) * (1. - s)); }
            float s = jut(q, slip, a, b, far, w, turn, spot); c = mix(c, trim * (1. + dirt * .3), s); tilt = mix(tilt, turn, s); veil = max(veil, shade(q, ray, a, b, far, w) * (1. - s)); }
          else { float ring = smoothstep(-w.x, w.x, .16 - abs(length(vec2(along, q.y - hi.y + half_.x)) - half_.x - .08)) * step(hi.y - half_.x, q.y); c = mix(c, trim, ring); }
        } else if (kind > 2.5 && kind < 3.5) {   // a wedge of bricks or stones with a keystone
          float lean = abs(along) - half_.x - max(rise, 0.) * .36, band = (1. - smoothstep(-w.x, w.x, lean)) * inside(0., .27, rise, w.y), key = (1. - smoothstep(-w.x, w.x, abs(along) - .075 - max(rise, 0.) * .16)) * inside(-.01, .35, rise, w.y), j = fract(along / .075 - along * rise * 1.4); c = mix(c, wall * mix(.90, 1.05, step(.1, j) * fine), band); vec2 a = vec2(mid.x - .10, hi.y), b = vec2(mid.x + .10, hi.y + .35); c = mix(c, trim * (1.04 + dirt * .3), arch > .3 ? 0. : key); if (own2 > .5) c = mix(c, trim * (1. + dirt * .3) * mix(.86, 1., step(.06, j)), band * (1. - key)); veil = max(veil, shade(q, ray, a, b, .05, w) * (1. - key) * (1. - open)); if (arch > .3) { float ring = smoothstep(-w.x, w.x, .20 - abs(length(vec2(along, q.y - hi.y + half_.x)) - half_.x - .10)) * step(hi.y - half_.x, q.y); c = mix(c, trim, max(ring, key)); }
        } else if (kind > 3.5 && kind < 4.5) { float band = inside(lo.x - .10, hi.x + .10, q.x, w.x) * inside(0., .21, rise, w.y), t = (q.x - lo.x) / .067 - along * rise * 1.2; c = mix(c, wall * (.82 + .24 * hash(vec3(floor(t), id.y, face))) * (1. - .3 * fine * (1. - inside(.08, .92, fract(t), w.x / .067))), band * step(.5, fine + .5)); tilt *= 1. - band; }   // bricks on end
        else if (kind > 7.5 && kind < 8.5) {   // stone all round, on the best floors with a small ledge above
          float e = .17, s = inside(lo.x - e, hi.x + e, q.x, w.x) * (arch > .3 ? step(q.y, hi.y - half_.x) * step(lo.y, q.y) : inside(lo.y - .02, hi.y + e, q.y, w.y)); if (arch > .3) s = max(s, smoothstep(-w.x, w.x, e - max(length(vec2(along, q.y - hi.y + half_.x)) - half_.x, 0.)) * step(hi.y - half_.x, q.y)); c = mix(c, trim * (1.03 + dirt * .3), s); tilt *= 1. - s; c *= 1. - .18 * s * line(max(abs(along) - half_.x, rise) - .11, .012, w.x) * min(1., .02 / w.x);
          if (id.y < storeys.x + 1.5 && arch < .3) { vec2 a = vec2(lo.x - .24, hi.y + e + .08), b = vec2(hi.x + .24, hi.y + e + .20); float j = jut(q, slip, a, b, .18, w, turn, spot); c = mix(c, trim * (1.05 + dirt * .3), j); tilt = mix(tilt, turn, j); veil = max(veil, shade(q, ray, a, b, .18, w) * (1. - j)); }
        } else if (kind > 8.5) {   // rough stone, and a band where the arches spring
          float s = inside(lo.x - .22, hi.x + .22, q.x, w.x) * inside(-.02, .40, rise, w.y); if (arch > .3) s = smoothstep(-w.x, w.x, .17 - abs(length(vec2(along, q.y - hi.y + half_.x)) - half_.x - .17)) * step(hi.y - half_.x, q.y); vec4 t = surface(q + id * 1.7, 8); c = mix(c, trim * (.62 + .62 * t.a) * (1. + dirt * .3), s); tilt = mix(tilt, (t.gb - .5) * 3., s);
        } else if (kind > 4.5 && k == 5) {   // white boards around it, shutters on some
          float s = inside(lo.x - .10, hi.x + .10, q.x, w.x) * inside(lo.y - .02, hi.y + .12, q.y, w.y); c = mix(c, vec3(.78), s); tilt *= 1. - s; if (what == 1 && kind > 5.5) { float x = abs(along) - half_.x - .10, b = inside(0., .34, x, w.x) * inside(lo.y, hi.y, q.y, w.y); vec3 paint = own2 < .3 ? vec3(.03, .035, .04) : own2 < .6 ? vec3(.03, .09, .06) : own2 < .8 ? vec3(.04, .07, .15) : vec3(.20, .03, .03); c = mix(c, paint * (1. - .5 * fine * step(.6, fract(q.y / .05)) * inside(.05, .29, x, w.x)), b); tilt = mix(tilt, vec2(0., -.3 * fine), b); }
        }
      }
      if (open > 0.) {
        vec2 lift = tilt; tilt = vec2(0.); float over2 = arch > 0. ? bow((h.x - mid.x) / half_.x, arch) : 0., seen = inside(lo.x, hi.x, h.x, w.x) * inside(what == 1 || what == 4 ? lo.y : -9., hi.y - over2, h.y, w.y); vec2 u = h - lo, size = hi - lo; vec2 pid = id; if (ribbon) { u.x = h.x; size.x = cell.x; if (u.x < 0. || u.x > cell.x) { pid.x += u.x < 0. ? -1. : 1.; u.x -= (pid.x - id.x) * cell.x; } } vec3 s; float a = hash(vec3(id, face + 41.));
        if (what == 1 || what == 4) s = window(k, u, size, size.y - over2, w, slip, pid + (what == 4 ? 60. : 0.), face); else if (what == 5) s = shutter(u, w, a); else s = doorway(u, size, w, slip, what - 2, what == 3 ? fract(face * .37) : k == 1 || k == 5 ? fract(face * .37 + own) : a);
        if (what > 1 && at.y + slip.y * D < 0.) s = vec3(.22);
        // The sides of the opening, and the shadow of its edge on what lies back in it.
        vec2 lit = h + ray * D; veil = 1. - inside(lo.x, hi.x, lit.x, w.x + .01) * (1. - smoothstep(-.01 - w.y, .01 + w.y, lit.y - hi.y + over2));
        if (seen < 1.) { vec2 away = max(lo - h, h - hi); vec3 side = (h.y < lo.y ? trim : plain) * .82; s = mix(side, s, seen); shine *= seen; lamp *= seen; tilt = mix(away.x > away.y ? vec2(h.x < mid.x ? 4. : -4., 0.) : vec2(0., h.y < mid.y ? 4. : -4.), tilt, seen); veil *= seen; }
        s *= .72 + .28 * smoothstep(0., .22, min(min(h.x - lo.x, hi.x - h.x), hi.y - over2 - h.y) + .06);   // less light gets into corners
        if ((k == 0 && sF.z < 1. || k == 4 && own2 > .4 && sF.z < 1.) && what == 1 && a < .11 && hi.x - lo.x > .8 && !ribbon) { vec2 lo2 = vec2(mid.x - .31, lo.y + .02), hi2 = vec2(mid.x + .31, lo.y + .43); float b = jut(q, slip, lo2, hi2, .24, w, turn, spot); vec2 e = spot - lo2; s = mix(s, vec3(.40, .40, .37) * (turn == vec2(0.) ? 1. - .45 * fine * step(.5, fract(e.y / .035)) * inside(.05, .57, e.x, w.x) : 1.), b); tilt = mix(tilt, turn, b); shine *= 1. - b; lamp *= 1. - b; veil *= 1. - b; }   // air conditioner
        if (what == 4) { float b = max(line(fract(q.x / .13) - .5, .010 / .13, w.x / .13) * min(1., .04 / wide.x), line(fract((q.y - lo.y) / .6) - .5, .02, w.y / .6)); s = mix(s, vec3(.02), b); shine *= 1. - b; lamp *= 1. - b; }
        c = mix(c, s, open); tilt = mix(lift, tilt, open); shine *= open; lamp *= open;
      }
    }
    if (sE.z > 0. && n > .5 && (over || k == 6) && k != 3 && at.y > foot + storeys.x * cell.y && !ribbon) {   // piers run up between the windows, or between groups of three, and the panels under these lie back a little
      float each = threes() ? 3. : 1., nth = floor(g.x / each + .5); vec2 lane = vec2((g.x / each - nth) * each * cell.x, at.y); if (sC.x > 6.5 && (nth < .5 || nth > n - .5)) lane.x = 99.; float wide_ = (sB.x + (each > 2. ? sC.y : 0.)) * cell.x - .03, far = sE.z, b = jut(lane, slip, vec2(-wide_, -9.), vec2(wide_, 1e4), far, w, turn, spot), s = shade(lane, ray, vec2(-wide_, -9.), vec2(wide_, 1e4), far, w) * (1. - b);
      c *= 1. - .35 * (1. - b) * exp(-max(abs(lane.x) - wide_, 0.) / .10); c = mix(c, plain * (1. - .22 * (1. - smoothstep(.0, .05, wide_ - abs(spot.x)))), b); tilt = mix(tilt, turn, b); shine *= 1. - b; lamp *= 1. - b; veil = max(veil * (1. - b), s);
    }
    if (sF.z > .5 && sF.z < 1.5 && over && what == 1 && (id.y == max(storeys.x, 1.) || last > 6. && id.y == last - 2.) && mod(id.x + floor(own3 * 3.), n > 4. ? 2. : 1.) < .5) {   // an iron railing before the best windows
      vec2 a = vec2(lo.x - .12, lo.y - .10), b = vec2(hi.x + .12, lo.y + .86); float s = jut(q, slip, a, vec2(b.x, lo.y - .02), .34, w, turn, spot); c = mix(c, trim * .95, s); shine *= 1. - s; float e = jut(q, slip, a, b, .32, w, turn, spot) * max(line(fract(spot.x / .11) - .5, .10, w.x / .11) * min(1., .05 / w.x), line(b.y - spot.y - .03, .025, w.y)); c = mix(c, vec3(.02), e); shine *= 1. - e; lamp *= 1. - e; veil = max(veil, .4 * shade(q, ray, a, b, .32, w) * (1. - s));
    }
    if (k == 1 && street && !shops && foot > 0. && n > .5 && at.y < foot) {   // the stoop, seen from the front: steps between two low walls
      float x = run.x - (doorBay + .5) * cell.x, step_ = foot / 11., y = fract(at.y / step_), b = line(x, .95, w.x), wing = b - line(x, .72, w.x); vec3 stone = wall * (m == 0 ? vec3(.8) : vec3(1.)) * (.85 + .3 * surface(at, 2).r); stone = mix(stone, vec3(dot(stone, vec3(.33))), m == 0 ? .7 : 0.);
      c = mix(c, mix(stone * (1. - .45 * (1. - smoothstep(.0, .35, y))) * (1. + .35 * smoothstep(.8, .95, y)), stone * .92, wing), b); tilt = mix(tilt, vec2(0., (1. - wing) * .5 * smoothstep(.75, .95, y)), b); shine *= 1. - b; lamp *= 1. - b; veil = mix(veil, 0., b); c *= 1. - .35 * inside(.95, 1.2, abs(x), .06) * step(sun, 10.);
    }
    if (what == 3 || street && !shops && run.y > 8. && k != 3 && k != 1 && k < 5) {   // the lobby's surround, two lamps, and on some a canopy
      float x = run.x - run.y * .5, frame = line(x, 1.42, w.x) * (1. - smoothstep(-w.y, w.y, at.y - 3.05)) * (1. - line(x, 1.1, w.x) * (1. - smoothstep(-w.y, w.y, at.y - 2.65))); c = mix(c, trim * (1.02 + dirt * .3), frame); tilt *= 1. - frame; vec2 l = vec2(abs(x) - 1.75, at.y - 2.15); float bulb = 1. - smoothstep(.10 - w.x, .10 + w.x, length(l * vec2(1., .62))); c = mix(c, vec3(.30, .28, .23) * (.6 + .8 * smoothstep(.1, -.1, l.x + l.y)), bulb); shine *= 1. - bulb; float gleam = bulb + .22 * exp(-dot(l, l) * 2.2) * (1. - lamp); if (gleam > lamp) { lampTone = vec3(1., .76, .46); lamp = gleam; }
      if (hash(vec3(face, 3., 77.)) < .5) { vec2 a = vec2(-1.25, 2.72), b = vec2(1.25, 3.05); float s = jut(vec2(x, at.y), slip, a, b, 2.4, w, turn, spot); vec3 cloth = CLOTH[int(fract(face * .173) * 6.)]; c = mix(c, cloth, s); tilt = mix(tilt, turn, s); shine *= 1. - s; lamp *= 1. - s; veil = max(veil * (1. - s), shade(vec2(x, at.y), ray, a, b, 2.4, w) * (1. - s)); }
    }
    if (shops && at.y < foot + .3) { float X = (run.y > 0. ? run.x : at.x) / unit, nr = floor(X); c = shopFront(c, board, vec2((X - nr) * unit, at.y), unit, nr, w, slip, ray, foot - 1.24, face); }

    if (sF.z > 1.5 && vFront > .4 && n > .5) { vec2 t2; vec4 b = porches(at, run, g, cell, n, foot, last, slip, ray, w, wall, veil, t2); c = mix(c, b.rgb * (1. + dirt * .3), b.a); tilt = mix(tilt, t2, b.a); shine *= 1. - b.a; lamp *= 1. - b.a; veil *= 1. - b.a; }

    // The top: a cornice on brackets, or a plain coping.
    if (k != 8 && k != 5 && tall > 5. && below < 3.) {
      bool stone = sE.w > 1.5 && sE.w < 2.5, wooden = sE.w > 3.5 && sE.w < 4.5, grand = over && (sE.w > .5 && sE.w < 2.5 || wooden) && below > -.5, edge = sE.w > 4.5; vec3 paint = k == 0 && !stone && own2 > .5 ? (own3 < .4 ? vec3(.17, .20, .16) : own3 < .7 ? vec3(.30, .26, .19) : vec3(.13, .08, .06)) : trim; paint *= 1. + dirt * .3; vec2 a = vec2(-1e4, high - .24), b = vec2(1e4, high + 9.);
      if (sE.w > 2.5 && sE.w < 3.5 && over && tall > 6. && at.y > high - 1.15) {   // a parapet: a pattern of bricks between two courses, and here and there a raised stone
        float x = (run.y > 0. ? run.x : at.x) / cell.x, f = abs(fract(x) - .5) * cell.x, y = high - .66 - at.y, d = own3 < .4 ? f + abs(y) : own3 < .7 ? max(f, abs(y) * 1.6) : 9., mark = 1. - smoothstep(.26 - w.x, .26 + w.x, d); c = mix(c, trim * (1. + dirt * .3), max(mark * .85, line(at.y - high + 1.10, .05, w.y))); if (own3 >= .7) c *= 1. - .16 * fine * step(.5, fract(at.x / .134 + .5 * mod(floor(at.y / .067), 2.))) * step(abs(y), .3);
      }
      if (!grand) { a.y = high - (edge ? .14 : .24); float s = jut(at, slip, a, b, edge ? .02 : .05, w, turn, spot); c = mix(c, (edge ? mix(framePaint(), vec3(.30), .4) : trim) * (1. + dirt * .3), s); tilt = mix(tilt, turn, s); veil = max(veil, shade(at, ray, a, b, .05, w) * (1. - s)); }
      else {
        float out_ = stone ? .62 : wooden ? .24 : .48, each = stone ? .42 : wooden ? .30 : own < .5 ? .82 : cell.x * .5, step_ = run.y > 0. ? run.y / max(1., floor(run.y / each + .5)) : .8, thick = stone ? .20 : wooden ? .12 : .16, tall = stone ? .22 : wooden ? .12 : .50, i, f; a.y = high - .36; float low = wooden ? .62 : 1.02, frieze = inside(high - low, high + 9., at.y, w.y); c = mix(c, paint, frieze); tilt = mix(tilt, vec2(0.), frieze); shine *= 1. - frieze; lamp *= 1. - frieze; float dark = shade(at, ray, a, b, out_, w); c *= 1. - .38 * under(high - low - at.y, .55) * (1. - frieze);
        vec2 e = vec2((run.y > 0. ? run.x : at.x), at.y); float back = e.x - slip.x * out_ * .8; i = floor(back / step_); e.x -= (i + .5) * step_; vec2 lo2 = vec2(-thick * .5, high - .36 - tall), hi2 = vec2(thick * .5, high - .34); float s = jut(e, slip, lo2, hi2, out_ * .8, w, turn, spot); c = mix(c, paint * 1.03, s); tilt = mix(tilt, turn == vec2(0.) ? vec2(0., (spot.y - high + .36 + tall * .5) / tall * 2.2) : turn, s); dark = max(dark, shade(e, ray, lo2, hi2, out_ * .8, w)) * (1. - s);   // brackets, or small teeth of stone
        s = jut(at, slip, a, b, out_, w, turn, spot); f = spot.y - high + .36; c = mix(c, paint * (turn.y < 0. ? .85 : 1.05), s); tilt = mix(tilt, turn == vec2(0.) ? vec2(0., mix(-.9, .7, step(.5, fract(f / .24))) * (.4 + .6 * fine)) : turn, s); veil = max(veil * (1. - frieze), dark * (1. - s));
      }
    }
    c *= 1. - (street ? .22 * exp(-max(at.y, 0.) * 6.) : 0.);   // where wall and ground meet
    veil = max(veil, 1. - smoothstep(.0, .06, sun));   // on a wall that faces away from the sun, the sides of its windows get none either
    bend = vec3(t.x * tilt.x, tilt.y, t.y * tilt.x); return c;
  }

  /** The colour of a wall. "run" is what measure() found. */
  vec3 facade(vec2 at, vec2 wide, float face, vec3 fn, vec2 run) {
    if (vKind > 8.5) return vPaint * (vPaint.r > vPaint.b * 1.2 ? 1. : .86 + .14 * smoothstep(.1, .3, fract(at.x / .9)) * (1. - smoothstep(.2, .6, wide.x)));   // machine rooms and tanks; ribs on the metal ones
    int k = int(clamp(vKind, 0., 8.)); style(k); vec2 cell = sA.xy * vec2(.92 + .16 * fract(vSeed * 3.7), .95 + .10 * vSeed); vec4 p = sB;
    float high = vWall.y / max(vTop, .002), below = high - vWall.y, half_ = floor(high * 2. + .5) * .5;   // to the half metre, for decisions: the exact height trembles from pixel to pixel
    tall = half_ + .13; float shop = step(3.5, vFront), roofline = k == 3 || k == 8 ? .4 : .9, foot = shop > 0. ? max(2.6, min(4.6, high - .1)) : k == 1 && vFront > 1.5 && tall > 8. && sG.w < .5 ? 2.2 : 0., n = 0.;   // height of the building; metres down from its top; where its floors start
    // Whole bays fill the wall and whole floors its height, if both are known.
    if (run.y > 0.) { n = max(floor(run.y / cell.x + .5), step(k == 3 || k == 8 ? 0. : .42 * cell.x, run.y)); if (n > 2.5 && threes()) n = max(1., floor(n / 3. + .5)) * 3.; cell.x = run.y / max(n, 1.); } float room_ = high - foot - roofline; if (tall < 40. && room_ > cell.y * .6) cell.y = room_ / max(1., floor((half_ - foot - roofline) / cell.y + .5)); bool holes = run.y <= 0. || n > .5;
    vec2 g = vec2((run.y > 0. ? run.x : at.x) / cell.x, (at.y - foot) / cell.y), f = fract(g), aa = wide / cell; float fine = max(aa.x, aa.y), last = floor((tall < 40. ? room_ : half_ - foot - roofline) / cell.y + .02), start = run.y > 0. ? floor((at.x - run.x) / cell.x + .37) : 0.; vec2 key = floor(g) + vec2(start, 0.);   // key tells windows apart on neighbouring walls too
    float sharp = 1. - smoothstep(.30, .85, fine), all = (p.y - p.x) * (p.w - p.z); p = pane(floor(g.x), n, floor(g.y), last);
    vec3 wall = mix(vec3(dot(vPaint, vec3(.3, .59, .11))), vPaint, k == 3 ? 1. : .72) * (k == 3 ? 1. : 1.16); wall = ownShade(wall, k); float grain = hash(vec3(floor(at / vec2(.9, .45)), face)) - .5, blotch = hash(vec3(floor(at / vec2(7., 9.)), face + 3.)) - .5;
    wall *= 1. + (grain * .10 * (1. - smoothstep(.2, .9, wide.y)) * smoothstep(.02, .10, wide.y) + blotch * .05 * smoothstep(.02, .2, wide.y)) * (k == 3 ? .3 : 1.);
    float base = shop * (1. - step(foot, vWall.y)), own2 = fract(vSeed * 7.31), own3 = fract(vSeed * 29.3);
    float body = step(floor(g.y) + .5, last) * step(k == 5 ? .6 : 1., vWall.y) * (holes ? 1. : 0.); if (below > high * .999) body = 0.;
    float who = hash(vec3(key, face + vHouse * 91.)); vec3 pan = mix(vec3(.030, .040, .052), vec3(.16, .17, .17), who * who * .7);   // blinds and dark rooms
    float area = hash(vec3(floor(key / vec2(4., 3.)), face)); if (k == 3) pan = mix(vPaint * .34, vPaint * .80, .25 + .35 * who + .3 * area);
    vec3 trim = trimOf(k, wall), brick = wall; faced = 0.; storeys = foundation(tall, last, shop);
    if (vFront > .9 && at.y < foot + storeys.x * cell.y && at.y >= foot * shop || at.y > foot + (last - storeys.y) * cell.y && storeys.y > 0.) { faced = 1.; wall = trimmed(wall, trim); }   // the lowest floors, and on some the top ones, are of stone
    if (k == 1 && foot > 0. && shop < 1. && at.y < foot && fract(vSeed * 7.31) < .66 && vPaint.g / max(vPaint.r, .001) < .6 && !brownstone(k)) { faced = 2.; wall = fract(vSeed * 23.9) < .72 ? vec3(.215, .135, .098) : vec3(.42, .385, .33); }   // the low floor of a brick row house
    bool bare = (k == 0 || k == 1 || k == 7) && vFront > .4 && vFront < .6 && tall < 32. && hash(vec3(floor(g.x), face, vHouse)) > .16; if (bare) holes = false;   // most side walls between neighbours have few windows
    float unit = 5.2, nr = 0.; vec3 tone = vec3(0.); if (base > 0.) { if (run.y > 0.) unit = run.y / max(1., floor(run.y / 5.6 + .5)); float X = (run.y > 0. ? run.x : at.x) / unit; nr = floor(X); tone = mix(wall * .6, (vec3(hash(vec3(nr, face, 1.)), hash(vec3(nr, face, 2.)), hash(vec3(nr, face, 3.))) * .6 + .25) * vec3(.42, .30, .26), .5); }
    float px = max(wide.y, wide.x * .4), close = 1. - smoothstep(.075, .12, px), iron = 0., ironShade = 0., dim = mix(.86, 1., smoothstep(0., min(14., high * .6 + 1.), vWall.y)); vec3 c;   // less sky reaches the foot of a wall
    if (sharp > 0. && !bare && (k == 0 || k == 1) && tall > 12.5 && tall < 25. && vFront > 1.5 && hash(vec3(face, vHouse, 7.)) < sF.w && vWall.y > 4.6 && below > 1.4) { vec3 v = normalize(vWall - cameraPosition); vec2 slip = vec2(dot(v.xz, vec2(-fn.z, fn.x)), v.y) / max(abs(dot(v, fn)), .22); iron = escape(g - slip * .9 / cell, cell, aa) * smoothstep(uIron * .93, uIron + .01, distance(vWall, cameraPosition)); ironShade = escape(g - vec2(.45, -.6) / cell, cell, aa * 2.); }
    #ifndef CLOSE
    close = 0.;   // this program stands in for the one that has it, while that is being made
    #endif
    if (close < 1.) {
      // How much of the pixel is glass, frame, panel, pier or stone, worked out exactly rather than sampled: so the rhythm of a front holds as far away as there are pixels for it, and beyond that its tone.
      float w = clamp(fine * .6, .012, .25), far_ = smoothstep(.5, 1.1, aa.x), arch = arched(k, floor(g.y), last, foot, (p.y - p.x) * cell.x); vec2 e = aa * 1.15 + .004; p = mix(p, vec4(sB.xy, p.zw), far_); if (arch > 0.) p.w -= bow((f.x - (p.x + p.y) * .5) / (p.y - p.x) * 2., arch) / cell.y * (1. - .4 * far_);
      float X = share(g.x, p.x, p.y, e.x), Y = share(g.y, p.z, p.w, e.y), floors = step(0., g.y) * step(floor(g.y) + .5, last) * step(below, high * .999), pane = X * Y * body, soft = max(w, .02);
      if (k == 5 && hash(vec3(floor(g), face)) < (vFront > 1.5 ? .06 : .32) || bare) { pane = 0.; X = 0.; }                       // not every bay of a house has a window
      float up = sD.x < .5 ? 0. : sD.x < 1.5 ? .20 : sD.x < 2.5 ? .28 : sD.x < 4.5 ? .24 : sD.x < 6.5 ? .10 : sD.x < 7.5 ? .38 : sD.x < 8.5 ? .18 : .42, round_ = sD.x > 4.5 && sD.x < 6.5 || sD.x > 7.5 && sD.x < 8.5 ? up : 0.;
      float wider = share(g.x, p.x - (round_ + .06) / cell.x, p.y + (round_ + .06) / cell.x, e.x), frame = wider * (share(g.y, p.w, min(p.w + up / cell.y, 1.4), e.y) + share(g.y, p.z - (round_ + .12) / cell.y, p.z, e.y) * step(.01, sD.y)) + round_ / max(up, .01) * (wider - X) * Y; frame = clamp(frame, 0., 1.) * body * step(.001, X + far_);
      if (k == 5) wall *= 1. - .10 * step(.8, fract(vWall.y / .28)) * (1. - smoothstep(.05, .2, wide.y));     // siding
      vec3 shut = wall; if (k == 5 && sD.x > 5.5 && !bare) { float b = (share(g.x, p.x - .46 / cell.x, p.x - .10 / cell.x, e.x) + share(g.x, p.y + .10 / cell.x, p.y + .46 / cell.x, e.x)) * Y * body * step(.001, X + far_); shut = mix(wall, own2 < .3 ? vec3(.03, .035, .04) : own2 < .6 ? vec3(.03, .09, .06) : own2 < .8 ? vec3(.04, .07, .15) : vec3(.20, .03, .03), b); }
      float dim_ = .60 + .28 * fract(vHouse * 7.7); vec3 even = k == 3 ? mix(vPaint * .34, vPaint * .80, .40 + .3 * area) * (1. + sG.y) : mix(wall, vec3(.05, .06, .075), dim_);
      if (sharp > 0. && !bare) {   // what depth does: the sides of the opening show, and the pane moves behind them
        vec3 v = normalize(vWall - cameraPosition); vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6); float into = max(abs(dot(v, fn)), .22); vec2 slip = vec2(dot(v.xz, t), v.y) / into, h = f + slip * sA.z / cell; bool ribbon = p.y - p.x > .985;
        float seen = (ribbon ? 1. : inside(p.x, p.y, h.x, w)) * inside(p.z, p.w, h.y, w); vec3 side = wall * (h.y < p.z ? .95 : h.y > p.w ? .34 : .55);
        if (k == 0 && sF.z < 1. && hash(vec3(floor(g), face + 5.)) < .10) pan = mix(pan, vec3(.34, .34, .33), inside(p.z, p.z + .13, h.y, w) * inside(p.x + .05, p.y - .05, h.x, w));     // air conditioner
        if (k != 3) {
          vec2 size = vec2(p.y - p.x, p.w - p.z) * cell, u = (h - p.xz) * cell, parts; float part = drawn(floor(g), face), units, split; bool two; sashes(size, units, split, two, parts); pan = mix(vec3(.035, .042, .050), blindPaint(floor(g), face) * .52, step(1. - part, u.y / size.y) * step(.01, part) * (k == 6 ? 0. : 1.));
          float post = split > 0. ? line(abs(u.x - size.x * .5) - size.x * (.5 - split), .045, wide.x * .6) : units > 1.5 ? line((fract(u.x / size.x * units + .5) - .5) * size.x / units, .045, wide.x * .6) : 0., meet = two ? line(u.y - size.y * .5, .04, wide.y * .6) : 0., rim_ = 1. - smoothstep(.05, .05 + wide.y, min(min(u.x, size.x - u.x) + (ribbon ? 9. : 0.), min(u.y, size.y - u.y)));
          vec2 bars = parts * vec2(split > 0. ? 1. : units, two ? 2. : 1.); float fill = clamp(dot(bars - 1., vec2(.028) / size), 0., .35) * (sA.w > 4.5 && sA.w < 5.5 ? 1.5 : 1.); pan = mix(pan, framePaint(), max(max(post * min(1., .10 / wide.x), max(meet, rim_) * min(1., .10 / wide.y)) * .85, fill));
        }
        pan *= mix(.55, 1., smoothstep(0., .13, p.w - h.y)); pan = mix(side, pan, seen);
      }
      pan = mix(even, pan, sharp); bool streetish = vFront > .9 || k == 6;
      // The wall between the windows: panels, courses of stone, corner stones, piers.
      float band = 0.; if (streetish && sD.w > .5 && tall > 6.) {
        vec2 y = vec2(storeys.x > 0. ? foot + storeys.x * cell.y : shop > 0. ? foot + .12 : foot + cell.y * (k == 1 && foot > 0. ? .02 : 1.02), foot + (last - max(storeys.y, 1.)) * cell.y); vec2 b = clamp((.15 + wide.y * .5 - abs(at.y - y)) / max(wide.y, .02), 0., 1.) * min(vec2(1.), .30 / wide.y); band = max(has(sD.w, 1.) ? b.x : 0., has(sD.w, 2.) && last > 3.5 ? b.y : 0.);
        if (sD.w > 3.5) band = max(band, floors * (sD.w > 7.5 ? share(g.y + .11 / cell.y, 0., .22 / cell.y, e.y) : share(g.y, p.z - .13 / cell.y, p.z + .02, e.y)));
      }
      vec3 stone = sD.w > 7.5 ? mix(wall, vec3(.46, .45, .42), .8) : trim, mid = mix(shut, sD.x > 3.5 && sD.x < 4.5 ? wall * .84 : trim, frame * (k == 3 ? 0. : 1.)); if (sE.y != 1.) mid = mix(mid, (k == 3 ? vPaint * .50 : wall) * sE.y, X * (1. - Y) * (k == 3 ? 1. : floors)); mid = mix(mid, stone, band);
      if (streetish && run.y > 5. && own2 < sD.z && tall > 6. && at.y > foot) mid = mix(mid, trim, .8 * (1. - smoothstep(.5 - wide.x * .5, .5 + wide.x * .5, min(run.x, run.y - run.x))) * min(1., .52 / wide.x));
      c = mix(mid, pan, pane * (bare ? .3 : 1.)); shine = (k == 3 ? .85 : .5) * pane * mix(k == 3 ? 1. : .45, 1. - iron, sharp);
      if (sE.z > 0. && n > .5 && streetish && k != 3 && at.y > foot + storeys.x * cell.y && below > .9) {   // piers catch the light, and shade what lies beside them
        float each = threes() ? 3. : 1., lane = (sB.x + (each > 2. ? sC.y : 0.) - .02) / each, P = share(g.x / each + lane, 0., 2. * lane, e.x / each) * (sC.x > 6.5 ? inside(.5, n - .5, g.x, .01) : 1.); c = mix(c * (1. - .20 * min(1., sE.z * 5.)), wall * 1.05, P); shine *= 1. - P;
      }
      if (sF.z > 1.5 && vFront > .4 && n > .5) {   // balconies
        vec3 v = normalize(vWall - cameraPosition); vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6), slip = vec2(dot(v.xz, t), v.y) / max(abs(dot(v, fn)), .22), t2; float dark = 0., sun = dot(uSunAt, fn), l = 1. - smoothstep(.5, 1.2, aa.y), few = fract(vSeed * 83.1) < .4 ? .33 : .45; vec4 b = vec4(0.); if (l > 0.) b = porches(at, run, g, cell, n, foot, last, slip, clamp(vec2(dot(uSunAt.xz, t), uSunAt.y) / max(sun, .1), -4., 4.), wide * .6, wall, dark, t2);
        c = mix(mix(c, mix(c * .8, vec3(.42), .25), few * floors), mix(c * (1. - .5 * dark), b.rgb * (t2.x != 0. ? .7 : 1.), b.a), l); shine *= 1. - b.a * l;
      }
      if (base > 0.) { float bay = (run.y > 0. ? run.x : at.x) / unit - nr, glassy = inside(.06, .94, bay, .02) * inside(.5, foot - 1.3, vWall.y, .1), sign = inside(foot - 1.2, foot - .2, vWall.y, .08), s = 1. - smoothstep(.12, .5, wide.x / unit); c = mix(c, mix(mix(wall * .7, vec3(.05, .055, .06), glassy), tone, sign), s); shine = mix(shine, glassy * .4, s); lamp = glassy * .42 * s * step(.30, hash(vec3(nr, face, 13.))); lampOn = 1.; }
      else if (uDay < 1.) { vec2 id = k == 3 ? key : floor(g); float a = hash(vec3(id, face + 11.)), b = hash(vec3(id, face + 23.)); light(vec3(.62), pane * (k == 3 ? max(step(.84, hash(vec3(id + .5, face))), step(.93, area)) : step(.70, hash(vec3(id + .5, face)))) * (.30 + .75 * fract(b * 5.)), fract(a * 7. + b), k == 3); lampOn = sharp; }   // no two lamps alike, in the same colours as from close by, see window()
      if (k != 3 && k != 5 && high > 5.) {   // the top of the wall, and the shade under it if it sticks out
        float deep = vFront < .9 ? .24 : sE.w < .5 ? .24 : sE.w < 1.5 ? 1.0 : sE.w < 2.5 ? 1.25 : sE.w < 3.5 ? .5 : sE.w < 4.5 ? .62 : .16, out_ = vFront > .9 && (sE.w > .5 && sE.w < 2.5 || sE.w > 3.5 && sE.w < 4.5) ? 1. : 0.; vec3 paint = k == 0 && sE.w < 1.5 && own2 > .5 ? (own3 < .4 ? vec3(.17, .20, .16) : own3 < .7 ? vec3(.30, .26, .19) : vec3(.13, .08, .06)) : sE.w > 4.5 ? framePaint() : trim;
        c = mix(c, paint, .85 * clamp((deep - below) / max(wide.y, .02) + .5, 0., 1.) * min(1., .3 + deep / max(wide.y, .02))); c *= 1. - .42 * out_ * inside(deep, deep + .55, below, .05 + wide.y * .5);
      }
    }
    #ifdef CLOSE
    if (close > 0.) {
      float shine0 = shine, lamp0 = lamp; near = close; shine = 0.; vec3 d = closeUp(k, at, wide, run, g, cell, p, n, start, holes, last, face, fn, high, foot, wall, trim, tone, unit); lampOn = mix(lampOn, 1., close); lamp = mix(lamp0, lamp, close); shine = mix(shine0, shine, close); veil *= close; bend *= close;
      c = mix(c, d, close);
    }
    #endif
    c = mix(c * (1. - .3 * ironShade), vec3(.035, .036, .04), iron); shine *= 1. - iron; lamp *= 1. - .8 * iron; return c * dim;
  }
  /** Lit windows after dark. Where facade() drew them one by one it has already said which are lit. */
  void lights(vec2 at, vec2 wide, float face) {
    vec2 g = at / vec2(3.4, 3.7), f = fract(g), aa = wide / vec2(3.4, 3.7); float sharp = 1. - smoothstep(.35, .9, max(aa.x, aa.y)), pane = step(.22, f.x) * step(f.x, .78) * step(.28, f.y) * step(f.y, .8) * step(3., vWall.y);
    float on = step(.70, hash(vec3(floor(g) + .5, face)));
    // Far off, single windows blur together, so light patches of them instead, always a little larger than a pixel, some brighter than others.
    float l = max(log2(max(aa.x, aa.y) * 1.6), 0.), l0 = floor(l), k = l - l0; vec2 G0 = floor(g / exp2(l0)), G1 = floor(g / exp2(l0 + 1.)); float h0 = hash(vec3(G0 + 7.5, face + l0)), h1 = hash(vec3(G1 + 7.5, face + l0 + 1.)), busy = (.5 + .9 * hash(vec3(floor(g / vec2(9., 5.)), face + 3.))) * mix(1., .45 + .85 * fract(vSeed * 29.), uReal);
    float patchOn = mix(smoothstep(.62, .98, h0), smoothstep(.62, .98, h1), k) * busy * .85 / (1. + .22 * l) * step(3., vWall.y); if (sharp < .5) lampTone = mix(mix(vec3(1., .66, .34), vec3(1., .88, .70), step(.55, fract(h0 * 41.))), mix(vec3(1., .56, .22), vec3(1., .84, .60), .75 * step(.6, fract(vSeed * 17.)) + .25 * fract(h0 * 41.)), uReal);   // homes warm, offices whiter, some houses busier than others: from afar that tells them apart
    float own = lampOn * uReal;
    glow = mix(mix(.012 + patchOn, on * pane, sharp * (1. - own)), lamp, own) * min((1. + .5 * uReal) * (1. - uDay), 1.);
  } 
  #ifdef CLOSE
  /** A pane of glass between posts, and the office behind it: its ceiling with strips of light, a blind here and there. u: a place on it, from 0 to size. Wide ones are divided, and so are those that run past several floors. */
  vec3 office(vec2 u, vec2 size, vec2 w, vec2 slip, vec2 id, float face, vec3 glass, vec3 metal, out float level, inout float seen) {
    vec2 many = max(vec2(1.), floor(size / vec2(1.9, 3.9) + vec2(.4, .35))), part = size / many, nr = clamp(floor(u / part), vec2(0.), many - 1.), q = u - nr * part, key = id * many + nr; float who = hash(vec3(key, face + 3.)), drop = who < .36 ? .12 + .75 * fract(who * 17.) : 0., rim = 1. - inside(.03, part.x - .03, q.x, w.x) * inside(.03, part.y - .03, q.y, w.y), gap_ = (1. - inside(.045, part.x - .045, q.x, w.x) * inside(.045, part.y - .045, q.y, w.y)) * (1. - rim);
    float d = (slip.y > 0. ? part.y + .25 - q.y : q.y + .4) / max(abs(slip.y), .02), deep = min(d, 7.); vec2 h = u + id * size + slip * deep; vec3 in_ = deep < d ? vec3(.52, .50, .46) * (.72 + .28 * step(.45, fract(h.x / 3.7 + who * .1))) * (1. - .5 * step(h.y - id.y * size.y - nr.y * part.y, .9)) : slip.y > 0. ? vec3(.62) : vec3(.24, .23, .22);
    float strips = slip.y > 0. && deep >= d ? line(fract(deep / 2.4) - .5, .06, .02) * step(.2, fract(h.x / 1.5)) : 0., blind = smoothstep(-w.y, w.y, q.y - part.y * (1. - drop)); in_ = mix(in_, vec3(.66, .65, .61) * (1. - .16 * step(.6, fract(q.y / .05)) * (1. - smoothstep(.008, .022, w.y))), blind);
    float shut = max(rim, gap_); level = (1. - shut) * mix(.62 / (1. + .06 * deep) + strips, .5, blind); lampTone = (who < .7 ? vec3(1., .84, .58) : vec3(.92, .93, .90)) * (.16 + 1.25 * in_); vec3 tint = glass / max(max(glass.r, max(glass.g, glass.b)), .004);
    vec3 c = mix(glass, in_ * mix(vec3(1.), tint, .6) * .26, .34 + .26 * blind) * (1. - .30 * smoothstep(.22, 0., part.y - q.y)); c = mix(mix(c, vec3(.012), gap_), metal * (.7 + .3 * smoothstep(0., .02, q.x)), rim); seen *= 1. - shut; return c;
  }
  #endif
  vec3 styled(int id_, float fit, vec2 at, vec2 wide, float face, vec3 fn) {
    #define S(k) texelFetch(uStyle, ivec2(k, id_), 0)
    vec4 a = S(0), b = S(1), wall = S(2), sill = S(3), glass = S(4), more = S(5); int kind = int(a.z + .5); vec2 cell = vec2(a.x * max(fit, .01), a.y), g = vec2(at.x, at.y - more.z) / cell, aa = max(wide / cell, .003);
    float px = max(wide.y, wide.x * .4), close = 1. - smoothstep(.075, .12, px), grain = hash(vec3(floor(at / vec2(1.4, .7)), face)) - .5, foot = mix(.72, 1., smoothstep(0., 14., vWall.y));
    vec3 v = normalize(vWall - cameraPosition); vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6), slip = vec2(dot(v.xz, t), v.y) / max(abs(dot(v, fn)), .2);
    #ifdef CLOSE
    if (close > 0.) {   // from close by, the materials of facade.js: brick if it is red, else blocks of light or dark stone; not on metal
      near = close; if (wall.a < .3) { vec3 skinned = skin(wall.rgb, wall.g < wall.r * .55 ? 0 : wall.g > .3 ? 1 : 6, at, wide, face, .010); bend = close * vec3(-fn.z * tilt.x, tilt.y, fn.x * tilt.x); wall.rgb = mix(wall.rgb, skinned * (1. + .2 * (surface(at + face, 7).r - .5)), close); }
    }
    #endif
    vec3 c = wall.rgb * (1. + grain * .05 * (1. - smoothstep(.2, .9, wide.y)));
    // After dark a crown is lit by floodlights, which show what it is made of, and what is brighter than those is a lamp itself; each window has a lamp of its own, warm or cool, bright or dim, and whole floors are left.
    const vec3 FLOOD = vec3(1., .80, .54); glow = more.w * (1. - uDay); shine = wall.a; lampTone = FLOOD * mix(.06 + 1.25 * c, vec3(1.), smoothstep(.55, .85, more.w)); if (kind == 3 || fit < .01) return c * foot;
    float X = share(g.x, b.x, b.y, aa.x), Y = share(g.y, b.z, b.w, aa.y), pier = a.w > 0. ? share(g.x / a.w + sill.a * .5, 0., sill.a, aa.x / a.w) : 0., sharp = 1. - smoothstep(.3, .85, max(aa.x, aa.y)), who = hash(vec3(floor(g), face)), area = hash(vec3(floor(g / vec2(3., 2.)), face));
    vec2 G = at / vec2(9., 7.8), F = fract(G), wideG = wide / vec2(9., 7.8);   // far off, single lit windows blur together, so light larger patches, as facade.js does
    float lit = mix(.05, step(.66, hash(vec3(floor(G) + 7.5, face))) * step(.12, F.x) * step(.18, F.y) * .5, 1. - smoothstep(.5, 1.4, max(wideG.x, wideG.y)));
    vec3 pane = glass.rgb * (1. + more.x * (mix(area, who, .5 * sharp + .2) - .5)); float hole = X * Y, seen = hole;
    vec2 size = vec2(b.y - b.x, b.w - b.z) * cell; bool old = kind < 2 && wall.a < .3 && more.y > .05 && size.x > .5 && size.x < 3.4 && size.y > .8 && size.y < 3.3; shades = .6; downtown = 1.;   // windows in a wall of stone or brick; all others are panes of glass from post to post
    if (old) pane = mix(pane, vec3(.32, .31, .28), .16 * (1. - sharp));
    if (kind == 2) {   // a net of triangles; the floors show through it
      float up = g.x + g.y, down = g.x - g.y, w = aa.x + aa.y, net = max(max(share(up, 0., sill.a, w), share(down, 0., sill.a, w)), share(g.y * 2. + sill.a * .5, 0., sill.a, aa.y * 2.)), floors = share(at.y / a.w, b.z, b.w, max(wide.y / a.w, .003));
      shine = mix(glass.a, wall.a, net); { float at_ = lit * floors * (1. - net) * (1. - uDay) * .7; if (at_ > glow) { glow = at_; lampTone = vec3(1., .72, .42); } } return mix(mix(sill.rgb, pane, floors), c, net) * foot;
    }
    if (more.y > 0. && sharp > 0.) {   // the glass lies back in the wall
      vec2 h = g + slip * more.y / cell; if (old) { float down = drawn(floor(g), face), y = (fract(h.y) - b.z) / (b.w - b.z); pane = mix(pane, blindPaint(floor(g), face) * .42, step(1. - down, y) * step(.01, down) * sharp); } float Xs = share(h.x, b.x, b.y, aa.x), Ys = share(h.y, b.z, b.w, aa.y);
      if (kind == 1) Xs = X; vec3 side = wall.rgb * (Ys < .5 && fract(h.y) > b.w ? .32 : .55); float back = (kind == 0 ? X : hole) * (1. - (kind == 0 ? Xs : Ys * Xs)) * sharp;
      vec3 in0 = kind == 1 ? mix(c, mix(sill.rgb, pane, X), Y) : mix(c, mix(sill.rgb, pane, Y), X); c = mix(mix(in0, side, back), wall.rgb, pier); seen = hole * (1. - back) * (1. - pier);
      float sun = dot(uSunAt, fn); if (sun > .02) {   // and what stands out from it keeps the sun off
        vec2 l = h + clamp(vec2(dot(uSunAt.xz, t), uSunAt.y) / max(sun, .1), -4., 4.) * more.y / cell; float across = share(l.x, b.x, b.y, aa.x), up = share(l.y, b.z, b.w, aa.y); veil = sharp * (1. - pier) * (kind == 0 ? X * (1. - across * mix(1., up, Y)) : hole * (1. - up)); }
    } else { c = kind == 1 ? mix(c, mix(sill.rgb, pane, X), Y) : mix(c, mix(sill.rgb, pane, Y), X); c = mix(c, wall.rgb, pier); seen = hole * (1. - pier); }
    float inner = -1.; vec3 innerTone = vec3(1.);   // how bright a lit window is right here, once one sees into the room
    #ifdef CLOSE
    if (close > 0.) {
      vec2 id = floor(g), w = max(wide * .6, .002), q = (g - id - b.xz) * cell, u = q + slip * more.y; float plate = (1. - hole) * (1. - pier);
      if (old) {
        if ((1. - b.w + b.z) * cell.y > .35 && dot(abs(sill.rgb - wall.rgb), vec3(1.)) < .02) {   // a sill of stone under it
          vec2 turn, spot, lo = vec2(-.07, -.13), hi = vec2(size.x + .07, 0.); float s = jut(q, slip, lo, hi, .07, w, turn, spot); c = mix(c, min(wall.rgb * 1.12 + .02, .8), s * close); tilt = mix(tilt, turn, s); bend = mix(bend, vec3(-fn.z * tilt.x, tilt.y, fn.x * tilt.x), s * close); c *= 1. - .3 * close * (1. - s) * inside(-.07, size.x + .07, q.x, w.x) * inside(-.30, -.12, q.y, .03);
        }
        if (seen > 0.) { float some = fract(float(id_) * .618); sA.w = size.x > 1.75 ? (some < .4 ? 6. : some < .7 ? 8. : 12.) : size.y < size.x * 1.15 ? 12. : some < .72 ? 0. : some < .86 ? 1. : 2.; sE.x = size.x > 1.75 ? (some < .5 ? 1. : 3.) : 0.; lampAlways = 1.;
          vec3 inside_ = window(some < .5 ? 2 : 0, u, size, size.y, w, slip, id, face); c = mix(c, inside_, seen * close); inner = lamp; innerTone = lampTone; lamp = 0.; seen = mix(seen, seen * shine / .8, close); }
      } else if (hole > 0.) {
        vec3 inside_ = office(u, size, w, slip, id, face, pane, mix(wall.rgb, vec3(.25), .35), inner, seen); innerTone = lampTone; c = mix(c, inside_, hole * (1. - pier) * close); lamp = 0.;
      }
      if (wall.a >= .2 && cell.y > 2.4 && cell.y < 6.5) { vec2 d = vec2(line(abs(fract(g.x + .5) - .5) * cell.x, .007, w.x), line(abs(fract(g.y + .5) - .5) * cell.y, .007, w.y)) * min(vec2(1.), .02 / wide); c *= 1. - .5 * close * plate * max(d.x, d.y); }   // joints between plates of metal
    }
    #endif
    bend *= 1. - hole; warp = close * (vec3(who, area, fract(who * 13.)) - .5) * .03; shine = mix(wall.a, glass.a, seen); if (uDay < 1.) {
      vec3 key = vec3(floor(g), face); float floor_ = hash(vec3(floor(g.y), face, 4.5)), on = step(floor_ > .93 ? .12 : .60 + .32 * area, hash(key + .5)), q = hash(key + 2.7), dim = .16 + .52 * hash(key + 5.1) * hash(key + 8.3) + .10 * step(.93, floor_), at_ = mix(lit * .62 * smoothstep(.12, .22, seen), on * seen * dim, sharp) * (1. - uDay); if (inner >= 0.) at_ = mix(at_, on * inner * (.5 + .9 * dim) * (1. - uDay), close);
      vec3 flood = FLOOD * mix(.06 + 1.25 * c, vec3(1.), smoothstep(.55, .85, more.w)); lampTone = at_ > glow ? (q < .52 ? vec3(1., .64, .30) : q < .80 ? vec3(1., .76, .46) : q < .94 ? vec3(1., .90, .72) : vec3(.70, .84, 1.)) : flood; if (at_ > glow && inner >= 0.) lampTone = mix(lampTone, innerTone, close); glow = max(glow, at_);
    }
    return c * foot;
  } 
  float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(vec3(i, 3.)), hash(vec3(i + vec2(1., 0.), 3.)), f.x), mix(hash(vec3(i + vec2(0., 1.), 3.)), hash(vec3(i + 1., 3.)), f.x), f.y); }
  /** How much of a pixel w wide lies within h of a line at 0. */
  float seam(float x, float h, float w) { return clamp((min(x + w * .5, h) - max(x - w * .5, -h)) / w, 0., 1.); }
  float grey(vec3 c) { return dot(c, vec3(.3, .59, .11)); }
  vec4 stuff(vec2 q, float size, int layer, vec2 dx, vec2 dy) { return textureGrad(uSurface, vec3(q / size, float(layer)), dx / size, dy / size); }

  vec3 roof(vec3 dx, vec3 dy, vec3 fn, bool steep) {
    float px = max(length(dx.xz), length(dy.xz)), close = 1. - smoothstep(.13, .40, px); vec3 raw = vec3(0.); if (close < 1.) { raw = photo(vWall.xz, dx.xz, dy.xz); if (steep) raw = mix(raw, vPaint, .7); if (close <= 0.) return raw; }
    float turn = vAxis * 1.5707963, w = max(px * .8, .002), own = vSeed, own2 = fract(vSeed * 7.31), own3 = fract(vSeed * 29.3), low = abs(fn.y); vec2 t = vec2(cos(turn), -sin(turn)), n = vec2(-t.y, t.x), q = vec2(dot(vBy.xz, t), dot(vBy.xz, n)), gx = vec2(dot(dx.xz, t), dot(dx.xz, n)), gy = vec2(dot(dy.xz, t), dot(dy.xz, n)); vec3 c; vec2 tip = vec2(0.);
    if (low > .985) {
      vec3 wide = photo(vWall.xz, vec2(5., 0.), vec2(0., 5.)); float tone = grey(wide); bool office = vKind > 1.5 && vKind < 4.5 || vKind > 7.5;
      // Sheets a metre wide, laid side by side, of uneven length. Each has the photo's colour at its middle.
      if (own2 > .5) { q = q.yx; gx = gx.yx; gy = gy.yx; } float broad = tone > .30 ? 1.9 : .98, row = floor(q.y / broad), long_ = 6.5 + 5. * hash(vec3(row, own * 91., 1.)), s = q.x / long_ + hash(vec3(row, own * 57., 2.)), col = floor(s), one = hash(vec3(row, col, own * 33.)); vec2 mid = vec2((.5 - fract(s)) * long_, (row + .5) * broad - q.y) * .72; if (own2 > .5) mid = mid.yx;
      vec3 sheet = photo(vWall.xz + t * mid.x + n * mid.y, vec2(1.1, 0.), vec2(0., 1.1)); c = wide * clamp(pow(max(sheet, .003) / max(wide, .003), vec3(.46)), .5, 1.8); c.g = mix(c.g, min(c.g, (c.r + c.b) * .515), step(wide.g, wide.r * 1.16) * .7);
      float light = grey(c), y = (fract(q.y / broad) - .5) * broad, edge = broad * .5 - abs(y), ends = (.5 - abs(fract(s) - .5)) * long_, fine = 1. - smoothstep(.02, .06, px), blot = puff(q / 3.1) * .6 + puff(q / 1.13 + 7.) * .4, spread = puff(q / 7.7 + own * 40.);
      bool pebbles = own3 < (office ? .5 : .16) && tone > .06 && tone < .42, tiles = !pebbles && office && own3 > .80 && tone > .12;
      if (pebbles) {   // loose gravel: brown or grey, thin in places
        vec4 a = stuff(q, .85, 6, gx, gy), b = stuff(q.yx + 3.7, 2.3, 6, gx.yx, gy.yx); float stone = (a.r - .5) * 1.5 + (b.r - .5) * .7; c = mix(wide, c, .55) * mix(vec3(1.), vec3(1.09, 1., .86), fract(own * 13.)) * (1. + stone * 1.05) * (.86 + .28 * blot); tip += (a.gb - .5) * 2.4 * fine;
        c *= 1. - .30 * smoothstep(.60, .74, puff(q / 2.6 + 19.)) * (.6 + a.r * .5);
      } else if (tiles) {   // concrete pavers on small feet, with open joints
        vec2 g = q / .61, i = floor(g), f = (.5 - abs(g - i - .5)) * .61; float k = hash(vec3(i, own * 11.)), j = max(seam(f.x, .006, w), seam(f.y, .006, w)); c = mix(wide, c, .35) * (.90 + .20 * k) * (1. + (stuff(q + k * 5., 2.4, 3, gx, gy).r - .5) * .55) * (.90 + .2 * blot); c *= 1. - .62 * j;
      } else {
        // The darker it is, the more it is bare bitumen with its mineral grains; brighter ones have a silver or white coat, worn off in places.
        float coat = smoothstep(.07, .20, light), white = smoothstep(.34, .50, tone); vec4 grit = stuff(q, .55, 6, gx, gy), brush = stuff(vec2(q.y, q.x) , 5.2, 7, gx.yx, gy.yx), rub = stuff(q, 2.7, 4, gx, gy);
        vec3 bare = min(c * .72, vec3(.10)) * (1. + (grit.r - .5) * 1.1) * (.9 + .25 * one), silver = c * 1.10 * (1. + (brush.r - .5) * .34 * (1. - white)) * (1. + (rub.r - .5) * .5) * (.93 + .14 * one);
        float worn = smoothstep(.60, .74, blot * .75 + brush.r * .25 + (one - .5) * .16 + (1. - white) * .035) * (1. - white * .85); c = mix(bare, silver, coat * (1. - .72 * worn)); tip += (grit.gb - .5) * mix(1.3, .25, coat) * fine;
        // Seams: the edge of the upper sheet, with tar squeezed out along it.
        float wander = .012 + .035 * puff(vec2(q.x * 2.3, row)) * (1. - white), lap = seam(edge, wander, w) + seam(ends, wander, w); c = mix(c, mix(vec3(.035), c * .72, white), clamp(lap, 0., 1.) * (.35 + .5 * step(.35, one)) * (1. - .35 * coat)); tip.y += .5 * (smoothstep(.10, 0., edge) * sign(y)) * fine * (1. - .5 * white);
        // Repairs: a square of new felt, or a brush of tar.
        vec2 g = vec2(6.7, 5.3), i = floor(q / g), h = q - i * g, half_ = vec2(.35 + 1.2 * hash(vec3(i, own * 5. + 1.)), .3 + .5 * hash(vec3(i, own * 5. + 2.))), at = half_ + .2 + (g - 2. * half_ - .4) * vec2(hash(vec3(i, own * 5. + 3.)), hash(vec3(i, own * 5. + 4.)));
        if (hash(vec3(i, own * 5. + 5.)) < .30 - .15 * white) { vec2 d = abs(h - at) - half_; float e = max(d.x, d.y) + (blot - .5) * .10, in_ = 1. - smoothstep(-w * .5, w * .5, e), kind = hash(vec3(i, own * 5. + 6.)); vec3 felt = kind < .5 ? vec3(.045, .046, .050) : c * (kind < .8 ? 1.32 : .66); c = mix(c, felt * (1. + (grit.r - .5) * .7), in_ * .82); c *= 1. - .4 * seam(e, .02, w); }
      }
      // Where water stands after rain: a pale floor with a dark rim, and now and then the water itself.
      float pool = spread * .72 + blot * .28 - .66, rim = exp(-abs(pool) * 42.); if (!pebbles && !tiles) { float in_ = smoothstep(0., .03, pool); c *= 1. - .30 * rim; c = mix(c, c * .80 + vec3(.018, .016, .012), in_ * .8); if (own > .84) { float water = smoothstep(.115, .13, pool); c *= 1. - .40 * water; shine = .15 * water * close; tip *= 1. - water; } }
      c *= .90 + .20 * puff(q / 19. + 5.);
      if (wide.g > wide.r * 1.16 && wide.g > wide.b * 1.25) c *= (1. + (stuff(q, 1.3, 6, gx, gy).r - .5) * .9);   // planted roofs
      if (own2 > .5) tip = tip.yx;
      bend = (vec3(t.x, 0., t.y) * tip.x + vec3(n.x, 0., n.y) * tip.y) * .55 * close;
    } else {
      // Down the slope runs along one of the building's two directions: taking that, not the measured slope, keeps the courses still.
      bool first = abs(dot(fn.xz, t)) > abs(dot(fn.xz, n)); vec2 p = first ? q.yx : q; float down = first ? dot(fn.xz, t) : dot(fn.xz, n); if (fn.y < 0.) down = -down; if (down < 0.) p.y = -p.y; vec2 px2 = first ? vec2(gx.y, gy.y) : vec2(gx.x, gy.x), py2 = first ? vec2(gx.x, gy.x) : vec2(gx.y, gy.y); float wx = max(length(px2), .002), wy = max(length(py2), .002);
      vec3 wide = photo(vWall.xz, vec2(3.2, 0.), vec2(0., 3.2)); if (steep) wide = mix(wide, vPaint, .7); float tone = grey(wide); bool copper = wide.g > wide.r * 1.13 && wide.g > wide.b * 1.02 && vKind != 5. && tone > .1; if (!copper) wide.g = mix(wide.g, min(wide.g, (wide.r + wide.b) * .515), .7); bool metal = !copper && (vKind == 6. || vKind == 3. || vKind == 8.) ; c = wide * (.90 + .20 * puff(p / 4.3 + own * 30.));
      vec4 grit = stuff(p, .7, 6, vec2(wx, 0.), vec2(0., wy));
      if (copper || metal) {   // standing seams
        float r = p.x / .46, x = (fract(r) - .5) * .46, one = hash(vec3(floor(r), own * 7., 1.)), e = .23 - abs(x); c *= (.93 + .14 * one) * (1. + (stuff(p, 3.1, 7, vec2(wx, 0.), vec2(0., wy)).r - .5) * .55); c *= 1. - .5 * seam(e, .014, wx); tip.x = -sign(x) * smoothstep(.05, 0., e) * 1.6 * clamp(.05 / wx, 0., 1.);
      } else {
        bool slate = own2 > .86 && vKind != 5., clay = !slate && wide.r > wide.g * 1.45 && own3 < .6; float course = slate ? .21 : clay ? .30 : .127, tab = slate ? .27 : clay ? .24 : .305, r = floor(p.y / course), x = p.x / tab + (slate ? .5 * mod(r, 2.) : clay ? 0. : hash(vec3(r, own * 3., 9.))), i = floor(x), f = fract(p.y / course), a = hash(vec3(i, r, own * 17.)), b = hash(vec3(floor(x / 3.), r, own * 19.)); float show = clamp(1.6 - wy / course * 1.7, 0., 1.), show2 = clamp(1.5 - wx / tab * 1.5, 0., 1.);
        c *= 1. + ((a - .5) * (slate ? .42 : .30) + (b - .5) * .18) * show * show2 + (grit.r - .5) * .55; c *= 1. - .48 * show * (1. - smoothstep(0., clay ? .30 : .20, f)); c *= 1. - .36 * show * seam((.5 - abs(fract(x) - .5)) * tab, slate ? .005 : .004 + .004 * b, wx) * step(.12, f); tip.y = .22 * show; if (clay) { float k = (fract(x) - .5) * 2.; tip.x = k * 1.3 * show2; c *= 1. - .35 * show2 * k * k * k * k; }
        c *= 1. - .22 * smoothstep(.55, .8, puff(vec2(p.x / .55, p.y / 5.)));   // streaks down the slope
      }
      vec2 a1 = first ? n : t, a2 = (first ? t : n) * sign(down); bend = (vec3(a1.x, 0., a1.y) * tip.x + vec3(a2.x, 0., a2.y) * tip.y) * close;
    }
    return close < 1. ? mix(raw, c, close) : c;
  }
#ifdef DITHERING
	vec3 dithering( vec3 color ) {
		float grid_position = rand( gl_FragCoord.xy );
		vec3 dither_shift_RGB = vec3( 0.25 / 255.0, -0.25 / 255.0, 0.25 / 255.0 );
		dither_shift_RGB = mix( 2.0 * dither_shift_RGB, -2.0 * dither_shift_RGB, grid_position );
		return color + dither_shift_RGB;
	}
#endif
#if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#endif
#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	varying vec2 vUv;
#endif
#ifdef USE_MAP
	varying vec2 vMapUv;
#endif
#ifdef USE_ALPHAMAP
	varying vec2 vAlphaMapUv;
#endif
#ifdef USE_LIGHTMAP
	varying vec2 vLightMapUv;
#endif
#ifdef USE_AOMAP
	varying vec2 vAoMapUv;
#endif
#ifdef USE_BUMPMAP
	varying vec2 vBumpMapUv;
#endif
#ifdef USE_NORMALMAP
	varying vec2 vNormalMapUv;
#endif
#ifdef USE_EMISSIVEMAP
	varying vec2 vEmissiveMapUv;
#endif
#ifdef USE_METALNESSMAP
	varying vec2 vMetalnessMapUv;
#endif
#ifdef USE_ROUGHNESSMAP
	varying vec2 vRoughnessMapUv;
#endif
#ifdef USE_DIFFUSE_ROUGHNESSMAP
	varying vec2 vDiffuseRoughnessMapUv;
#endif
#ifdef USE_ANISOTROPYMAP
	varying vec2 vAnisotropyMapUv;
#endif
#ifdef USE_CLEARCOATMAP
	varying vec2 vClearcoatMapUv;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	varying vec2 vClearcoatNormalMapUv;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	varying vec2 vClearcoatRoughnessMapUv;
#endif
#ifdef USE_IRIDESCENCEMAP
	varying vec2 vIridescenceMapUv;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	varying vec2 vIridescenceThicknessMapUv;
#endif
#ifdef USE_SHEEN_COLORMAP
	varying vec2 vSheenColorMapUv;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	varying vec2 vSheenRoughnessMapUv;
#endif
#ifdef USE_SPECULARMAP
	varying vec2 vSpecularMapUv;
#endif
#ifdef USE_SPECULAR_COLORMAP
	varying vec2 vSpecularColorMapUv;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	varying vec2 vSpecularIntensityMapUv;
#endif
#ifdef USE_TRANSMISSIONMAP
	uniform mat3 transmissionMapTransform;
	varying vec2 vTransmissionMapUv;
#endif
#ifdef USE_THICKNESSMAP
	uniform mat3 thicknessMapTransform;
	varying vec2 vThicknessMapUv;
#endif
#ifdef USE_MAP
	uniform sampler2D map;
#endif
#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif
#ifdef USE_ALPHATEST
	uniform float alphaTest;
#endif
#ifdef USE_ALPHAHASH
	const float ALPHA_HASH_SCALE = 0.05;
	float hash2D( vec2 value ) {
		return fract( 1.0e4 * sin( 17.0 * value.x + 0.1 * value.y ) * ( 0.1 + abs( sin( 13.0 * value.y + value.x ) ) ) );
	}
	float hash3D( vec3 value ) {
		return hash2D( vec2( hash2D( value.xy ), value.z ) );
	}
	float getAlphaHashThreshold( vec3 position ) {
		float maxDeriv = max(
			length( dFdx( position.xyz ) ),
			length( dFdy( position.xyz ) )
		);
		float pixScale = 1.0 / ( ALPHA_HASH_SCALE * maxDeriv );
		vec2 pixScales = vec2(
			exp2( floor( log2( pixScale ) ) ),
			exp2( ceil( log2( pixScale ) ) )
		);
		vec2 alpha = vec2(
			hash3D( floor( pixScales.x * position.xyz ) ),
			hash3D( floor( pixScales.y * position.xyz ) )
		);
		float lerpFactor = fract( log2( pixScale ) );
		float x = ( 1.0 - lerpFactor ) * alpha.x + lerpFactor * alpha.y;
		float a = min( lerpFactor, 1.0 - lerpFactor );
		vec3 cases = vec3(
			x * x / ( 2.0 * a * ( 1.0 - a ) ),
			( x - 0.5 * a ) / ( 1.0 - a ),
			1.0 - ( ( 1.0 - x ) * ( 1.0 - x ) / ( 2.0 * a * ( 1.0 - a ) ) )
		);
		float threshold = ( x < ( 1.0 - a ) )
			? ( ( x < a ) ? cases.x : cases.y )
			: cases.z;
		return clamp( threshold , 1.0e-6, 1.0 );
	}
#endif
#ifdef USE_AOMAP
	uniform sampler2D aoMap;
	uniform float aoMapIntensity;
#endif
#ifdef USE_LIGHTMAP
	uniform sampler2D lightMap;
	uniform float lightMapIntensity;
#endif
#ifdef USE_EMISSIVEMAP
	uniform sampler2D emissiveMap;
#endif
#ifdef USE_ENVMAP
	uniform float envMapIntensity;
	uniform mat3 envMapRotation;
	uniform samplerCube envMap;
	#ifdef ENVMAP_TYPE_PMREM
		float roughnessToMip( const in float roughness ) {
			float r = clamp( roughness, 0.0, 1.0 );
			return ENVMAP_MAX_LOD * r * ( 2.0 - r );
		}
	#endif
#endif
#ifdef USE_ENVMAP
	uniform float reflectivity;
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		varying vec3 vWorldPosition;
		uniform float refractionRatio;
	#else
		varying vec3 vReflect;
	#endif
#endif
#ifdef USE_ENVMAP
	vec3 getIBLIrradiance( const in vec3 normal ) {
		#ifdef ENVMAP_TYPE_PMREM
			vec3 worldNormal = transformNormalByInverseViewMatrix( normal, viewMatrix );
			vec4 envMapColor = textureLod( envMap, envMapRotation * worldNormal, ENVMAP_MAX_LOD );
			return PI * envMapColor.rgb * envMapIntensity;
		#else
			return vec3( 0.0 );
		#endif
	}
	vec3 getIBLRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness ) {
		#ifdef ENVMAP_TYPE_PMREM
			vec3 reflectVec = reflect( - viewDir, normal );
			reflectVec = normalize( mix( reflectVec, normal, pow4( roughness ) ) );
			reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );
			vec4 envMapColor = textureLod( envMap, envMapRotation * reflectVec, roughnessToMip( roughness ) );
			return envMapColor.rgb * envMapIntensity;
		#else
			return vec3( 0.0 );
		#endif
	}
	#ifdef USE_RETROREFLECTION
		vec3 getIBLRetroRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness ) {
			#ifdef ENVMAP_TYPE_PMREM
				vec3 retroVec = normalize( mix( viewDir, normal, pow4( roughness ) ) );
				retroVec = transformDirectionByInverseViewMatrix( retroVec, viewMatrix );
				vec4 envMapColor = textureLod( envMap, envMapRotation * retroVec, roughnessToMip( roughness ) );
				return envMapColor.rgb * envMapIntensity;
			#else
				return vec3( 0.0 );
			#endif
		}
	#endif
	#ifdef USE_ANISOTROPY
		vec3 getIBLAnisotropyRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness, const in vec3 bitangent, const in float anisotropy ) {
			#ifdef ENVMAP_TYPE_PMREM
				vec3 bentNormal = cross( bitangent, viewDir );
				bentNormal = normalize( cross( bentNormal, bitangent ) );
				bentNormal = normalize( mix( bentNormal, normal, pow2( pow2( 1.0 - anisotropy * ( 1.0 - roughness ) ) ) ) );
				return getIBLRadiance( viewDir, bentNormal, roughness );
			#else
				return vec3( 0.0 );
			#endif
		}
		#ifdef USE_RETROREFLECTION
			vec3 getIBLAnisotropyRetroRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness, const in vec3 bitangent, const in float anisotropy ) {
				#ifdef ENVMAP_TYPE_PMREM
					vec3 bentNormal = cross( bitangent, viewDir );
					bentNormal = normalize( cross( bentNormal, bitangent ) );
					bentNormal = normalize( mix( bentNormal, normal, pow2( pow2( 1.0 - anisotropy * ( 1.0 - roughness ) ) ) ) );
					return getIBLRetroRadiance( viewDir, bentNormal, roughness );
				#else
					return vec3( 0.0 );
				#endif
			}
		#endif
	#endif
#endif
#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif
#ifdef USE_FOG
	varying vec3 vAirAt;
uniform vec4 uFilm; uniform vec2 uFrame;
  vec3 film(vec3 c) {
    if (uFilm.y <= 0.) return c; vec2 q = gl_FragCoord.xy * uFrame - .5; float most = max(c.r, max(c.g, c.b)); vec3 x = max(mix(c, vec3(dot(c, vec3(.3, .59, .11))), .12 - .12 * smoothstep(.2, .9, most)), 0.) * uFilm.x * (1. - uFilm.z * smoothstep(.12, .62, dot(q, q)));
    x = x * (1.076 * x + .0353) / (x * (x + .667) + .0699);
    return mix(c, max(mix(vec3(dot(x, vec3(.3, .59, .11))), x, 1.14), 0.), uFilm.y); }
  uniform vec4 uAir, uAirSun; uniform vec3 uSunWay; uniform vec2 uAirFrom;
  float clearTo(float d) { return exp(-max(d - uAirFrom.x, 0.) * uAir.w); }
  vec3 aired(vec3 c, vec3 ray) { if (uAir.w <= 0.) return c; float d = length(ray), s = max(dot(ray, uSunWay) / max(d, .001), 0.); s *= s; s *= s; return mix(c, uAir.rgb + uAirSun.rgb * s * s, 1. - clearTo(d)) + uAirSun.rgb * (s * uFilm.w * .22); }
#endif
float G_BlinnPhong_Implicit( ) {
	return 0.25;
}
float D_BlinnPhong( const in float shininess, const in float dotNH ) {
	return RECIPROCAL_PI * ( shininess * 0.5 + 1.0 ) * pow( dotNH, shininess );
}
vec3 BRDF_BlinnPhong( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in vec3 specularColor, const in float shininess ) {
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNH = saturate( dot( normal, halfDir ) );
	float dotVH = saturate( dot( viewDir, halfDir ) );
	vec3 F = F_Schlick( specularColor, 1.0, dotVH );
	float G = G_BlinnPhong_Implicit( );
	float D = D_BlinnPhong( shininess, dotNH );
	return F * ( G * D );
} // validated
uniform bool receiveShadow;
uniform vec3 ambientLightColor;
#if defined( USE_LIGHT_PROBES )
	uniform vec3 lightProbe[ 9 ];
#endif
vec3 shGetIrradianceAt( in vec3 normal, in vec3 shCoefficients[ 9 ] ) {
	float x = normal.x, y = normal.y, z = normal.z;
	vec3 result = shCoefficients[ 0 ] * 0.886227;
	result += shCoefficients[ 1 ] * 2.0 * 0.511664 * y;
	result += shCoefficients[ 2 ] * 2.0 * 0.511664 * z;
	result += shCoefficients[ 3 ] * 2.0 * 0.511664 * x;
	result += shCoefficients[ 4 ] * 2.0 * 0.429043 * x * y;
	result += shCoefficients[ 5 ] * 2.0 * 0.429043 * y * z;
	result += shCoefficients[ 6 ] * ( 0.743125 * z * z - 0.247708 );
	result += shCoefficients[ 7 ] * 2.0 * 0.429043 * x * z;
	result += shCoefficients[ 8 ] * 0.429043 * ( x * x - y * y );
	return result;
}
vec3 getLightProbeIrradiance( const in vec3 lightProbe[ 9 ], const in vec3 normal ) {
	vec3 worldNormal = transformNormalByInverseViewMatrix( normal, viewMatrix );
	vec3 irradiance = shGetIrradianceAt( worldNormal, lightProbe );
	return irradiance;
}
vec3 getAmbientLightIrradiance( const in vec3 ambientLightColor ) {
	vec3 irradiance = ambientLightColor;
	return irradiance;
}
float getDistanceAttenuation( const in float lightDistance, const in float cutoffDistance, const in float decayExponent ) {
	float distanceFalloff = 1.0 / max( pow( lightDistance, decayExponent ), 0.01 );
	if ( cutoffDistance > 0.0 ) {
		distanceFalloff *= pow2( saturate( 1.0 - pow4( lightDistance / cutoffDistance ) ) );
	}
	return distanceFalloff;
}
float getSpotAttenuation( const in float coneCosine, const in float penumbraCosine, const in float angleCosine ) {
	return smoothstep( coneCosine, penumbraCosine, angleCosine );
}
#if 0 > 0
	struct SunLight {
		vec3 direction;
		vec3 color;
	};
	uniform SunLight sunLights[ 0 ];
	void getSunLightInfo( const in SunLight sunLight, out IncidentLight light ) {
		light.color = sunLight.color;
		light.direction = sunLight.direction;
		light.visible = true;
	}
#endif
#if 1 > 0
	struct DirectionalLight {
		vec3 direction;
		vec3 color;
	};
	uniform DirectionalLight directionalLights[ 1 ];
	void getDirectionalLightInfo( const in DirectionalLight directionalLight, out IncidentLight light ) {
		light.color = directionalLight.color;
		light.direction = directionalLight.direction;
		light.visible = true;
	}
#endif
#if 0 > 0
	struct PointLight {
		vec3 position;
		vec3 color;
		float distance;
		float decay;
	};
	uniform PointLight pointLights[ 0 ];
	void getPointLightInfo( const in PointLight pointLight, const in vec3 geometryPosition, out IncidentLight light ) {
		vec3 lVector = pointLight.position - geometryPosition;
		light.direction = normalize( lVector );
		float lightDistance = length( lVector );
		light.color = pointLight.color;
		light.color *= getDistanceAttenuation( lightDistance, pointLight.distance, pointLight.decay );
		light.visible = ( light.color != vec3( 0.0 ) );
	}
#endif
#if 0 > 0
	struct SpotLight {
		vec3 position;
		vec3 direction;
		vec3 color;
		float distance;
		float decay;
		float coneCos;
		float penumbraCos;
	};
	uniform SpotLight spotLights[ 0 ];
	void getSpotLightInfo( const in SpotLight spotLight, const in vec3 geometryPosition, out IncidentLight light ) {
		vec3 lVector = spotLight.position - geometryPosition;
		light.direction = normalize( lVector );
		float angleCos = dot( light.direction, spotLight.direction );
		float spotAttenuation = getSpotAttenuation( spotLight.coneCos, spotLight.penumbraCos, angleCos );
		if ( spotAttenuation > 0.0 ) {
			float lightDistance = length( lVector );
			light.color = spotLight.color * spotAttenuation;
			light.color *= getDistanceAttenuation( lightDistance, spotLight.distance, spotLight.decay );
			light.visible = ( light.color != vec3( 0.0 ) );
		} else {
			light.color = vec3( 0.0 );
			light.visible = false;
		}
	}
#endif
#if 0 > 0
	struct RectAreaLight {
		vec3 color;
		vec3 position;
		vec3 halfWidth;
		vec3 halfHeight;
	};
	uniform sampler2D ltc_1;	uniform sampler2D ltc_2;
	uniform RectAreaLight rectAreaLights[ 0 ];
#endif
#if 1 > 0
	struct HemisphereLight {
		vec3 direction;
		vec3 skyColor;
		vec3 groundColor;
	};
	uniform HemisphereLight hemisphereLights[ 1 ];
	vec3 getHemisphereLightIrradiance( const in HemisphereLight hemiLight, const in vec3 normal ) {
		float dotNL = dot( normal, hemiLight.direction );
		float hemiDiffuseWeight = 0.5 * dotNL + 0.5;
		vec3 irradiance = mix( hemiLight.groundColor, hemiLight.skyColor, hemiDiffuseWeight );
		return irradiance;
	}
#endif
#if 0 > 0
uniform highp sampler3D probesSH[ 0 ];
uniform vec3 probesMin[ 0 ];
uniform vec3 probesMax[ 0 ];
uniform vec3 probesResolution[ 0 ];
bool isInsideLightProbeGrid( vec3 worldPos, vec3 worldNormal, vec3 probesMin, vec3 probesMax, vec3 probesResolution ) {
	vec3 spacing = ( probesMax - probesMin ) / probesResolution;
	vec3 samplePos = worldPos + worldNormal * spacing * 0.5;
	vec3 margin = spacing * 0.01;
	return all( greaterThanEqual( samplePos, probesMin - margin ) ) && all( lessThanEqual( samplePos, probesMax + margin ) );
}
vec3 getLightProbeGridIrradiance( highp sampler3D probesSH, vec3 probesMin, vec3 probesMax, vec3 probesResolution, vec3 worldPos, vec3 worldNormal ) {
	vec3 res = probesResolution;
	vec3 gridRange = probesMax - probesMin;
	vec3 probeSpacing = gridRange / res;
	vec3 samplePos = worldPos + worldNormal * probeSpacing * 0.5;
	vec3 uvw = clamp( ( samplePos - probesMin ) / gridRange, 0.5 / res, 1.0 - 0.5 / res );
	float nz          = res.z;
	float paddedSlices = nz + 2.0;
	float atlasDepth  = 7.0 * paddedSlices;
	float uvZBase     = uvw.z * nz + 1.0;
	vec4 s0 = texture( probesSH, vec3( uvw.xy, ( uvZBase                       ) / atlasDepth ) );
	vec4 s1 = texture( probesSH, vec3( uvw.xy, ( uvZBase +       paddedSlices   ) / atlasDepth ) );
	vec4 s2 = texture( probesSH, vec3( uvw.xy, ( uvZBase + 2.0 * paddedSlices   ) / atlasDepth ) );
	vec4 s3 = texture( probesSH, vec3( uvw.xy, ( uvZBase + 3.0 * paddedSlices   ) / atlasDepth ) );
	vec4 s4 = texture( probesSH, vec3( uvw.xy, ( uvZBase + 4.0 * paddedSlices   ) / atlasDepth ) );
	vec4 s5 = texture( probesSH, vec3( uvw.xy, ( uvZBase + 5.0 * paddedSlices   ) / atlasDepth ) );
	vec4 s6 = texture( probesSH, vec3( uvw.xy, ( uvZBase + 6.0 * paddedSlices   ) / atlasDepth ) );
	vec3 c0 = s0.xyz;
	vec3 c1 = vec3( s0.w, s1.xy );
	vec3 c2 = vec3( s1.zw, s2.x );
	vec3 c3 = s2.yzw;
	vec3 c4 = s3.xyz;
	vec3 c5 = vec3( s3.w, s4.xy );
	vec3 c6 = vec3( s4.zw, s5.x );
	vec3 c7 = s5.yzw;
	vec3 c8 = s6.xyz;
	float x = worldNormal.x, y = worldNormal.y, z = worldNormal.z;
	vec3 result = c0 * 0.886227;
	result += c1 * 2.0 * 0.511664 * y;
	result += c2 * 2.0 * 0.511664 * z;
	result += c3 * 2.0 * 0.511664 * x;
	result += c4 * 2.0 * 0.429043 * x * y;
	result += c5 * 2.0 * 0.429043 * y * z;
	result += c6 * ( 0.743125 * z * z - 0.247708 );
	result += c7 * 2.0 * 0.429043 * x * z;
	result += c8 * 0.429043 * ( x * x - y * y );
	return max( result, vec3( 0.0 ) );
}
#endif
#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif
varying vec3 vViewPosition;
struct LambertMaterial {
	vec3 diffuseColor;
	float specularStrength;
};
void RE_Direct_Lambert( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Lambert( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_Lambert
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Lambert
#ifdef USE_FOG
uniform sampler2D uOpen; uniform vec4 uOpenBox, uAround;
  float openAt(vec3 w) {
    vec2 q = (w.xz - uOpenBox.xy) * uOpenBox.z, e = abs(q - .5); float k = uOpenBox.w * (1. - smoothstep(.40, .5, max(e.x, e.y))); if (k <= 0.) return 1.;
    vec4 t = textureLod(uOpen, vec2(q.x, (1. - q.y) * uAround.y), 0.); return mix(1., mix(t.r, 1., smoothstep(0., 1., w.y / max(t.g * t.g * 450., 4.))) * (1. - .32 * t.b * (1. - smoothstep(.5, 1.05, w.y / max(t.a * t.a * 450., 2.)))), k); }
  vec3 reflected(vec3 r, float rough) {
    if (uAround.x <= 0.) return mix(vec3(.10), uAir.rgb, smoothstep(-.1, .1, r.y)); vec2 p = r.xz / (abs(r.x) + abs(r.y) + abs(r.z)); if (r.y < 0.) p = (1. - abs(p.yx)) * vec2(p.x < 0. ? -1. : 1., p.y < 0. ? -1. : 1.);
    vec3 c = textureLod(uOpen, vec2((floor(rough * 4. + .5) + .5 + p.x * uAround.w) * uAround.z, mix(uAround.y, 1., .5 + p.y * uAround.w)), 0.).rgb; return c * c * 2.; }
#endif
#if 0 > 0
	varying vec4 vSpotLightCoord[ 0 ];
#endif
#if 0 > 0
	uniform sampler2D spotLightMap[ 0 ];
#endif
#ifdef USE_SHADOWMAP
	uniform vec4 uClose[2];
	#if 0 > 0
		#define SUN_LIGHT_CASCADES 2
		#if defined( SHADOWMAP_TYPE_PCF )
			uniform sampler2DShadow sunShadowMap[ 0 ];
		#else
			uniform sampler2D sunShadowMap[ 0 ];
		#endif
		uniform mat4 sunShadowMatrix[ 0 * SUN_LIGHT_CASCADES ];
		uniform vec4 sunShadowCascade[ 0 * SUN_LIGHT_CASCADES ];
		varying vec4 vSunShadowWorldPosition;
		varying vec3 vSunShadowWorldNormal;
		struct SunLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SunLightShadow sunLightShadows[ 0 ];
	#endif
	#if 1 > 0
		#if defined( SHADOWMAP_TYPE_PCF )
			uniform sampler2DShadow directionalShadowMap[ 1 ];
		#else
			uniform sampler2D directionalShadowMap[ 1 ];
		#endif
		varying vec4 vDirectionalShadowCoord[ 1 ];
		struct DirectionalLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform DirectionalLightShadow directionalLightShadows[ 1 ];
	#endif
	#if 0 > 0
		#if defined( SHADOWMAP_TYPE_PCF )
			uniform sampler2DShadow spotShadowMap[ 0 ];
		#else
			uniform sampler2D spotShadowMap[ 0 ];
		#endif
		struct SpotLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SpotLightShadow spotLightShadows[ 0 ];
	#endif
	#if 0 > 0
		#if defined( SHADOWMAP_TYPE_PCF )
			uniform samplerCubeShadow pointShadowMap[ 0 ];
		#elif defined( SHADOWMAP_TYPE_BASIC )
			uniform samplerCube pointShadowMap[ 0 ];
		#endif
		varying vec4 vPointShadowCoord[ 0 ];
		struct PointLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
			float shadowCameraNear;
			float shadowCameraFar;
		};
		uniform PointLightShadow pointLightShadows[ 0 ];
	#endif
	#if defined( SHADOWMAP_TYPE_PCF )
		float interleavedGradientNoise( vec2 position ) {
			return fract( 52.9829189 * fract( dot( position, vec2( 0.06711056, 0.00583715 ) ) ) );
		}
		vec2 vogelDiskSample( int sampleIndex, int samplesCount, float phi ) {
			const float goldenAngle = 2.399963229728653;
			float r = sqrt( ( float( sampleIndex ) + 0.5 ) / float( samplesCount ) );
			float theta = float( sampleIndex ) * goldenAngle + phi;
			return vec2( cos( theta ), sin( theta ) ) * r;
		}
	#endif
	#if defined( SHADOWMAP_TYPE_PCF )
		float getShadow( sampler2DShadow shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
			float shadow = 1.0;
			shadowCoord.xyz /= shadowCoord.w;
      vec3 sharp = shadowCoord.xyz * uClose[0].xyz + uClose[1].xyz; vec2 rim = abs(sharp.xy - .5); bool close = max(rim.x, rim.y) < .43 + .06 * interleavedGradientNoise(gl_FragCoord.xy);
      shadowCoord.xyz = close ? vec3(sharp.xy, sharp.z + uClose[1].w) : vec3(shadowCoord.xy, shadowCoord.z + shadowBias);
			bool inFrustum = shadowIntensity > 0. && shadowCoord.x >= 0.002 && shadowCoord.x <= 0.998 && shadowCoord.y >= 0.002 && shadowCoord.y <= 0.998;
			bool frustumTest = inFrustum && shadowCoord.z <= 1.0;
			if ( frustumTest ) {
				vec2 texelSize = vec2( .5, 1. ) / shadowMapSize; shadowCoord.x = shadowCoord.x * .5 + (close ? .5 : 0.);
				vec2 radius = shadowRadius * (close ? 1.7 : 1.) * texelSize;
				float phi = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;
				shadow = (
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 0, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 1, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 2, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 3, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 4, 5, phi ) * radius, shadowCoord.z ) )
				) * 0.2;
			}
			return mix( 1.0, shadow, shadowIntensity );
		}
	#elif defined( SHADOWMAP_TYPE_VSM )
		float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
			float shadow = 1.0;
			shadowCoord.xyz /= shadowCoord.w;
			#ifdef USE_REVERSED_DEPTH_BUFFER
				shadowCoord.z -= shadowBias;
			#else
				shadowCoord.z += shadowBias;
			#endif
			bool inFrustum = shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0;
			bool frustumTest = inFrustum && shadowCoord.z <= 1.0;
			if ( frustumTest ) {
				vec2 distribution = texture2D( shadowMap, shadowCoord.xy ).rg;
				float mean = distribution.x;
				float variance = distribution.y * distribution.y;
				#ifdef USE_REVERSED_DEPTH_BUFFER
					float hard_shadow = step( mean, shadowCoord.z );
				#else
					float hard_shadow = step( shadowCoord.z, mean );
				#endif
				
				if ( hard_shadow == 1.0 ) {
					shadow = 1.0;
				} else {
					variance = max( variance, 0.0000001 );
					float d = shadowCoord.z - mean;
					float p_max = variance / ( variance + d * d );
					p_max = clamp( ( p_max - 0.3 ) / 0.65, 0.0, 1.0 );
					shadow = max( hard_shadow, p_max );
				}
			}
			return mix( 1.0, shadow, shadowIntensity );
		}
	#else
		float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
			float shadow = 1.0;
			shadowCoord.xyz /= shadowCoord.w;
			#ifdef USE_REVERSED_DEPTH_BUFFER
				shadowCoord.z -= shadowBias;
			#else
				shadowCoord.z += shadowBias;
			#endif
			bool inFrustum = shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0;
			bool frustumTest = inFrustum && shadowCoord.z <= 1.0;
			if ( frustumTest ) {
				float depth = texture2D( shadowMap, shadowCoord.xy ).r;
				#ifdef USE_REVERSED_DEPTH_BUFFER
					shadow = step( depth, shadowCoord.z );
				#else
					shadow = step( shadowCoord.z, depth );
				#endif
			}
			return mix( 1.0, shadow, shadowIntensity );
		}
	#endif
	#if 0 > 0
		float getSunShadow(
			#if defined( SHADOWMAP_TYPE_PCF )
				sampler2DShadow shadowMap,
			#else
				sampler2D shadowMap,
			#endif
			SunLightShadow sunLightShadow,
			int shadowIndex
		) {
			vec4 shadowWorldPosition = vec4( vSunShadowWorldPosition.xyz + vSunShadowWorldNormal * sunLightShadow.shadowNormalBias, 1.0 );
			float viewDepth = vSunShadowWorldPosition.w;
			int cascadeOffset = shadowIndex * SUN_LIGHT_CASCADES;
			float shadow = 1.0;
			for ( int i = SUN_LIGHT_CASCADES - 1; i >= 0; i -- ) {
				vec4 cascade = sunShadowCascade[ cascadeOffset + i ];
				if ( viewDepth >= cascade.x && viewDepth < cascade.y ) {
					float cascadeShadow = getShadow(
						shadowMap,
						sunLightShadow.shadowMapSize,
						sunLightShadow.shadowIntensity,
						sunLightShadow.shadowBias,
						sunLightShadow.shadowRadius,
						sunShadowMatrix[ cascadeOffset + i ] * shadowWorldPosition
					);
					shadow = mix( cascadeShadow, shadow, smoothstep( cascade.z, cascade.y, viewDepth ) );
				}
			}
			return shadow;
		}
	#endif
	#if 0 > 0
	#if defined( SHADOWMAP_TYPE_PCF )
	float getPointShadow( samplerCubeShadow shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord, float shadowCameraNear, float shadowCameraFar ) {
		float shadow = 1.0;
		vec3 lightToPosition = shadowCoord.xyz;
		vec3 bd3D = normalize( lightToPosition );
		vec3 absVec = abs( lightToPosition );
		float viewSpaceZ = max( max( absVec.x, absVec.y ), absVec.z );
		if ( viewSpaceZ - shadowCameraFar <= 0.0 && viewSpaceZ - shadowCameraNear >= 0.0 ) {
			float lightDistance = length( lightToPosition );
			float depthRange = shadowCameraFar - shadowCameraNear;
			#ifdef USE_REVERSED_DEPTH_BUFFER
				float depthA = - shadowCameraNear / depthRange - shadowBias;
				float depthB = shadowCameraNear * shadowCameraFar / ( depthRange * lightDistance );
			#else
				float depthA = shadowCameraFar / depthRange + shadowBias;
				float depthB = - shadowCameraNear * shadowCameraFar / ( depthRange * lightDistance );
			#endif
			float texelSize = shadowRadius / shadowMapSize.x;
			vec3 absDir = abs( bd3D );
			vec3 tangent = absDir.x > absDir.z ? vec3( 0.0, 1.0, 0.0 ) : vec3( 1.0, 0.0, 0.0 );
			tangent = normalize( cross( bd3D, tangent ) );
			vec3 bitangent = cross( bd3D, tangent );
			float phi = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;
			shadow = 0.0;
			for ( int i = 0; i < 5; i ++ ) {
				vec2 offset = vogelDiskSample( i, 5, phi );
				vec3 direction = bd3D + ( tangent * offset.x + bitangent * offset.y ) * texelSize;
				vec3 absDirection = abs( direction );
				float dp = depthA + depthB / max( max( absDirection.x, absDirection.y ), absDirection.z );
				shadow += texture( shadowMap, vec4( direction, dp ) );
			}
			shadow *= 0.2;
		}
		return mix( 1.0, shadow, shadowIntensity );
	}
	#elif defined( SHADOWMAP_TYPE_BASIC )
	float getPointShadow( samplerCube shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord, float shadowCameraNear, float shadowCameraFar ) {
		float shadow = 1.0;
		vec3 lightToPosition = shadowCoord.xyz;
		vec3 absVec = abs( lightToPosition );
		float viewSpaceZ = max( max( absVec.x, absVec.y ), absVec.z );
		if ( viewSpaceZ - shadowCameraFar <= 0.0 && viewSpaceZ - shadowCameraNear >= 0.0 ) {
			float dp = ( shadowCameraFar * ( viewSpaceZ - shadowCameraNear ) ) / ( viewSpaceZ * ( shadowCameraFar - shadowCameraNear ) );
			dp += shadowBias;
			vec3 bd3D = normalize( lightToPosition );
			float depth = textureCube( shadowMap, bd3D ).r;
			#ifdef USE_REVERSED_DEPTH_BUFFER
				depth = 1.0 - depth;
			#endif
			shadow = step( dp, depth );
		}
		return mix( 1.0, shadow, shadowIntensity );
	}
	#endif
	#endif
#endif
#ifdef USE_BUMPMAP
	uniform sampler2D bumpMap;
	uniform float bumpScale;
	vec2 dHdxy_fwd() {
		vec2 dSTdx = dFdx( vBumpMapUv );
		vec2 dSTdy = dFdy( vBumpMapUv );
		float Hll = bumpScale * texture2D( bumpMap, vBumpMapUv ).x;
		float dBx = bumpScale * texture2D( bumpMap, vBumpMapUv + dSTdx ).x - Hll;
		float dBy = bumpScale * texture2D( bumpMap, vBumpMapUv + dSTdy ).x - Hll;
		return vec2( dBx, dBy );
	}
	vec3 perturbNormalArb( vec3 surf_pos, vec3 surf_norm, vec2 dHdxy, float faceDirection ) {
		vec3 vSigmaX = normalize( dFdx( surf_pos.xyz ) );
		vec3 vSigmaY = normalize( dFdy( surf_pos.xyz ) );
		vec3 vN = surf_norm;
		vec3 R1 = cross( vSigmaY, vN );
		vec3 R2 = cross( vN, vSigmaX );
		float fDet = dot( vSigmaX, R1 ) * faceDirection;
		vec3 vGrad = sign( fDet ) * ( dHdxy.x * R1 + dHdxy.y * R2 );
		return normalize( abs( fDet ) * surf_norm - vGrad );
	}
#endif
#ifdef USE_NORMALMAP
	uniform sampler2D normalMap;
	uniform vec2 normalScale;
#endif
#ifdef USE_NORMALMAP_OBJECTSPACE
	uniform mat3 normalMatrix;
#endif
#if ! defined ( USE_TANGENT ) && ( defined ( USE_NORMALMAP_TANGENTSPACE ) || defined ( USE_CLEARCOAT_NORMALMAP ) || defined( USE_ANISOTROPY ) )
	mat3 getTangentFrame( vec3 eye_pos, vec3 surf_norm, vec2 uv ) {
		vec3 q0 = dFdx( eye_pos.xyz );
		vec3 q1 = dFdy( eye_pos.xyz );
		vec2 st0 = dFdx( uv.st );
		vec2 st1 = dFdy( uv.st );
		vec3 N = surf_norm;
		vec3 q1perp = cross( q1, N );
		vec3 q0perp = cross( N, q0 );
		vec3 T = q1perp * st0.x + q0perp * st1.x;
		vec3 B = q1perp * st0.y + q0perp * st1.y;
		float det = max( dot( T, T ), dot( B, B ) );
		float scale = ( det == 0.0 ) ? 0.0 : inversesqrt( det );
		return mat3( T * scale, B * scale, N );
	}
#endif
#ifdef USE_SPECULARMAP
	uniform sampler2D specularMap;
#endif
#if defined( USE_LOGARITHMIC_DEPTH_BUFFER )
	uniform float logDepthBufFC;
	varying float vFragDepth;
	varying float vIsPerspective;
#endif
#if 0 > 0
	varying vec3 vClipPosition;
	uniform vec4 clippingPlanes[ 0 ];
#endif
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
#if 0 > 0
	vec4 plane;
	#ifdef ALPHA_TO_COVERAGE
		float distanceToPlane, distanceGradient;
		float clipOpacity = 1.0;
		
		#if 0 < 0
			float unionClipOpacity = 1.0;
			
			clipOpacity *= 1.0 - unionClipOpacity;
		#endif
		diffuseColor.a *= clipOpacity;
		if ( diffuseColor.a == 0.0 ) discard;
	#else
		
		#if 0 < 0
			bool clipped = true;
			
			if ( clipped ) discard;
		#endif
	#endif
#endif
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
#if defined( USE_LOGARITHMIC_DEPTH_BUFFER )
	gl_FragDepth = vIsPerspective == 0.0 ? gl_FragCoord.z : log2( vFragDepth ) * logDepthBufFC * 0.5;
#endif
#ifdef USE_MAP
	vec4 sampledDiffuseColor = texture2D( map, vMapUv );
	#ifdef DECODE_VIDEO_TEXTURE
		sampledDiffuseColor = sRGBTransferEOTF( sampledDiffuseColor );
	#endif
	diffuseColor *= sampledDiffuseColor;
#endif
	
          vKind = floor(vKindAt + .5); vSeed = floor(vSeedAt * 255. + .5) / 255.; vFront = floor(vFrontAt * 255. + .5) / 64.; vStyle = floor(vOwnAt.x + .5); vHouse = floor(vOwnAt.y * 255. + .5) / 255.;
          diffuseColor.rgb *= pow(vTone, 1.);
          glow = 0.; shine = 0.; vec3 ddx = dFdx(vBy), ddy = dFdy(vBy),   // measured from the building itself: far from the map's middle there are too few digits left
            fn = normalize(cross(ddx, ddy)); bool upright = abs(fn.y) < .5; vec2 run = measure(fn, ddx, ddy);
          #ifdef OWN
          if (upright && vKind == 10.) { float a = floor(vPaint.b * 255. + .5) * 6.2831853 / 256.; vec2 e = vec2(cos(a), sin(a)); fn.xz = e * length(fn.xz) * (dot(e, fn.xz) < 0. ? -1. : 1.); facing = fn; }   // as stored: measured between pixels a few millimetres apart it would tremble
          #endif
          vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6); vec2 at = vec2(dot(vBy.xz, t) + 500., vWall.y), wide = fwidth(at); float face = floor(dot(vBy.xz, fn.xz) / 7. + .3) + vHouse * 57. + .5;
          vec3 real = vec3(0.);
          if (uReal > 0. || vKind == 10. && uDay < 1.) {   // also for the lights of the plain look
            #ifdef OWN
            if (vKind == 10.) { vec2 own = vec2(dot(vBy.xz, t), vWall.y); real = styled(int(vSeed * 255. + .5) + 256 * int(vFront * 64. + .5), floor(vPaint.r * 255. + .5) / 64. + floor(vPaint.g * 255. + .5) / 16384., own, fwidth(own), face, fn); real = upright ? wallAbove(real, .8, true) : real; }
            else if (upright) real = wallAbove(vPaint, vHouse, false);
            #else
            if (upright) real = wallAbove(facade(at, wide, face, fn, run), vHouse, vKind == 3.);
            #endif
            else if (vWall.y < 1.) real = photo(vWall.xz, ddx.xz, ddy.xz) * .8; else real = roofAbove(roof(ddx, ddy, fn, abs(fn.y) < .8 && vKind != 5.), vHouse);
            real *= mix(vec3(.16, .19, .27), vec3(1.), uDay);
          }
          if (upright && uReal < 1. && (vKind < 8.5 || vKind == 10. && texelFetch(uStyle, ivec2(0, int(vSeed * 255. + .5) + 256 * int(vFront * 64. + .5)), 0).z < 2.5)) {
            vec2 g = at / vec2(3.4, 3.7), f = fract(g), aa = wide / vec2(3.4, 3.7);
            float sharp = 1. - smoothstep(.35, .9, max(aa.x, aa.y)), pane = step(.22, f.x) * step(f.x, .78) * step(.28, f.y) * step(f.y, .8) * step(3., vWall.y);
            diffuseColor.rgb *= 1. - .26 * pane * sharp * uDay;
          }
          diffuseColor.rgb = mix(diffuseColor.rgb, real, uReal); shine *= uReal;
          if (upright && vKind < 8.5) lights(at, wide, face);
          if (uTintOn > 0.) { vec4 t = texture2D(uTint, vec2(vWall.x - uTintBox.x, -vWall.z - uTintBox.y) / uTintBox.z); diffuseColor.rgb = mix(diffuseColor.rgb, pow(t.rgb, vec3(2.2)) * (.7 + .3 * vTone), .8 * t.a * uTintOn); }
#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, vAlphaMapUv ).g;
#endif
#ifdef USE_ALPHATEST
	#ifdef ALPHA_TO_COVERAGE
	diffuseColor.a = smoothstep( alphaTest, alphaTest + fwidth( diffuseColor.a ), diffuseColor.a );
	if ( diffuseColor.a == 0.0 ) discard;
	#else
	if ( diffuseColor.a < alphaTest ) discard;
	#endif
#endif
#ifdef USE_ALPHAHASH
	if ( diffuseColor.a < getAlphaHashThreshold( vPosition ) ) discard;
#endif
float specularStrength;
#ifdef USE_SPECULARMAP
	vec4 texelSpecular = texture2D( specularMap, vSpecularMapUv );
	specularStrength = texelSpecular.r;
#else
	specularStrength = 1.0;
#endif
float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;
#ifdef FLAT_SHADED
	vec3 fdx = dFdx( vViewPosition );
	vec3 fdy = dFdy( vViewPosition );
	vec3 normal = normalize( cross( fdx, fdy ) );
#else
	vec3 normal = normalize( vNormal );
	#ifdef DOUBLE_SIDED
		normal *= faceDirection;
	#endif
#endif
#if defined( USE_NORMALMAP_TANGENTSPACE ) || defined( USE_CLEARCOAT_NORMALMAP ) || defined( USE_ANISOTROPY )
	#ifdef USE_TANGENT
		mat3 tbn = mat3( normalize( vTangent ), normalize( vBitangent ), normal );
	#else
		mat3 tbn = getTangentFrame( - vViewPosition, normal,
		#if defined( USE_NORMALMAP )
			vNormalMapUv
		#elif defined( USE_CLEARCOAT_NORMALMAP )
			vClearcoatNormalMapUv
		#else
			vUv
		#endif
		);
	#endif
	#ifdef DOUBLE_SIDED
		tbn[0] *= faceDirection;
		tbn[1] *= faceDirection;
	#endif
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	#ifdef USE_TANGENT
		mat3 tbn2 = mat3( normalize( vTangent ), normalize( vBitangent ), normal );
	#else
		mat3 tbn2 = getTangentFrame( - vViewPosition, normal, vClearcoatNormalMapUv );
	#endif
	#ifdef DOUBLE_SIDED
		tbn2[0] *= faceDirection;
		tbn2[1] *= faceDirection;
	#endif
#endif
vec3 nonPerturbedNormal = normal;
#ifdef USE_NORMALMAP_OBJECTSPACE
	normal = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	#ifdef FLIP_SIDED
		normal = - normal;
	#endif
	#ifdef DOUBLE_SIDED
		normal = normal * faceDirection;
	#endif
	normal = normalize( normalMatrix * normal );
#elif defined( USE_NORMALMAP_TANGENTSPACE )
	vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	#if defined( USE_PACKED_NORMALMAP )
		mapN = vec3( mapN.xy, sqrt( saturate( 1.0 - dot( mapN.xy, mapN.xy ) ) ) );
	#endif
	mapN.xy *= normalScale;
	normal = normalize( tbn * mapN );
#elif defined( USE_BUMPMAP )
	normal = perturbNormalArb( - vViewPosition, normal, dHdxy_fwd(), faceDirection );
#endif
normal = normalize(normal + mat3(viewMatrix) * bend * uReal);
#ifdef USE_EMISSIVEMAP
	vec4 emissiveColor = texture2D( emissiveMap, vEmissiveMapUv );
	#ifdef DECODE_VIDEO_TEXTURE_EMISSIVE
		emissiveColor = sRGBTransferEOTF( emissiveColor );
	#endif
	totalEmissiveRadiance *= emissiveColor.rgb;
#endif
LambertMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularStrength = specularStrength;

vec3 geometryPosition = - vViewPosition;
vec3 geometryNormal = normal;
vec3 geometryViewDir = ( isOrthographic ) ? vec3( 0, 0, 1 ) : normalize( vViewPosition );
vec3 geometryClearcoatNormal = vec3( 0.0 );
#ifdef USE_CLEARCOAT
	geometryClearcoatNormal = clearcoatNormal;
#endif
#ifdef USE_IRIDESCENCE
	float dotNVi = saturate( dot( normal, geometryViewDir ) );
	if ( material.iridescenceThickness == 0.0 ) {
		material.iridescence = 0.0;
	} else {
		material.iridescence = saturate( material.iridescence );
	}
	if ( material.iridescence > 0.0 ) {
		vec3 iridescenceFresnelDielectric = evalIridescence( 1.0, material.iridescenceIOR, dotNVi, material.iridescenceThickness, material.specularColor );
		vec3 iridescenceFresnelMetallic = evalIridescence( 1.0, material.iridescenceIOR, dotNVi, material.iridescenceThickness, material.diffuseColor );
		material.iridescenceFresnel = mix( iridescenceFresnelDielectric, iridescenceFresnelMetallic, material.metalness );
		material.iridescenceF0Dielectric = Schlick_to_F0( iridescenceFresnelDielectric, 1.0, dotNVi );
		material.iridescenceF0Metallic = Schlick_to_F0( iridescenceFresnelMetallic, 1.0, dotNVi );
	}
#endif
#ifdef STANDARD
	float dotNVms = saturate( dot( geometryNormal, geometryViewDir ) );
	material.dfg = texture2D( dfgLUT, vec2( material.roughness, dotNVms ) ).rg;
	#if ( 0 > 0 || 1 > 0 || 0 > 0 || 0 > 0 )
		float EssMs = material.dfg.x + material.dfg.y;
		material.multiScatteringCompensation = 1.0 + material.specularColorBlended * ( 1.0 / EssMs - 1.0 );
	#endif
#endif
IncidentLight directLight;
#if ( 0 > 0 ) && defined( RE_Direct )
	PointLight pointLight;
	#if defined( USE_SHADOWMAP ) && 0 > 0
	PointLightShadow pointLightShadow;
	#endif
	
#endif
#if ( 0 > 0 ) && defined( RE_Direct )
	SpotLight spotLight;
	vec4 spotColor;
	vec3 spotLightCoord;
	bool inSpotLightMap;
	#if defined( USE_SHADOWMAP ) && 0 > 0
	SpotLightShadow spotLightShadow;
	#endif
	
#endif
#if ( 0 > 0 ) && defined( RE_Direct )
	SunLight sunLight;
	#if defined( USE_SHADOWMAP ) && 0 > 0
	SunLightShadow sunLightShadow;
	#endif
	
#endif
#if ( 1 > 0 ) && defined( RE_Direct )
	DirectionalLight directionalLight;
	#if defined( USE_SHADOWMAP ) && 1 > 0
	DirectionalLightShadow directionalLightShadow;
	#endif
	
		directionalLight = directionalLights[ 0 ];
		getDirectionalLightInfo( directionalLight, directLight );
		#if defined( USE_SHADOWMAP ) && ( 0 < 1 )
		directionalLightShadow = directionalLightShadows[ 0 ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap[ 0 ], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowIntensity, directionalLightShadow.shadowBias, directionalLightShadow.shadowRadius, vDirectionalShadowCoord[ 0 ] ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	
#endif
#if ( 0 > 0 ) && defined( RE_Direct_RectArea )
	RectAreaLight rectAreaLight;
	
#endif
#if defined( RE_IndirectDiffuse )
	vec3 iblIrradiance = vec3( 0.0 );
	vec3 irradiance = getAmbientLightIrradiance( ambientLightColor );
	#if defined( USE_LIGHT_PROBES )
		irradiance += getLightProbeIrradiance( lightProbe, geometryNormal );
	#endif
	#if ( 1 > 0 )
		
			irradiance += getHemisphereLightIrradiance( hemisphereLights[ 0 ], geometryNormal );
		
	#endif
	#if 0 > 0
		vec3 probeWorldPos = ( ( vec4( geometryPosition, 1.0 ) - viewMatrix[ 3 ] ) * viewMatrix ).xyz;
		vec3 probeWorldNormal = transformNormalByInverseViewMatrix( geometryNormal, viewMatrix );
		int probeGrid = - 1;
		
		
	#endif
#endif
#if defined( RE_IndirectSpecular )
	vec3 radiance = vec3( 0.0 );
	vec3 clearcoatRadiance = vec3( 0.0 );
#endif
#if defined( RE_IndirectDiffuse )
	#ifdef USE_LIGHTMAP
		vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );
		vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;
		irradiance += lightMapIrradiance;
	#endif
	#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_PMREM )
		#if defined( STANDARD ) || defined( LAMBERT ) || defined( PHONG )
			iblIrradiance += getIBLIrradiance( geometryNormal );
		#endif
	#endif
#endif
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
	#ifdef USE_ANISOTROPY
		vec3 iblRadiance = getIBLAnisotropyRadiance( geometryViewDir, geometryNormal, material.roughness, material.anisotropyB, material.anisotropy );
	#else
		vec3 iblRadiance = getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );
	#endif
	#ifdef USE_RETROREFLECTION
		#ifdef USE_ANISOTROPY
			vec3 retroIBLRadiance = getIBLAnisotropyRetroRadiance( geometryViewDir, geometryNormal, material.roughness, material.anisotropyB, material.anisotropy );
		#else
			vec3 retroIBLRadiance = getIBLRetroRadiance( geometryViewDir, geometryNormal, material.roughness );
		#endif
		iblRadiance = mix( iblRadiance, retroIBLRadiance, saturate( material.retroreflectivity ) );
	#endif
	radiance += iblRadiance;
	#ifdef USE_CLEARCOAT
		clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness );
	#endif
#endif
#if defined( LAMBERT ) && defined( RE_IndirectDiffuse ) && defined( USE_FOG )
      { vec3 face = geometryNormal * mat3(viewMatrix), here = cameraPosition - vViewPosition * mat3(viewMatrix); float free = uOpenBox.w > 0. ? openAt(here + face * 1.4) : 1.; irradiance *= free;
        if (uFilm.y > 0.) {
          irradiance *= 1. + uFilm.y * (.30 * dot(face.xz, uSunWay.xz) - .40 * exp(-1.7 * max(here.y + .1, 0.)) * (1. - .7 * max(face.y, 0.)));
          #if 1 > 0
            irradiance += directionalLights[0].color * vec3(.36, .31, .24) * (uFilm.y * (1. - free) * max(.18 - dot(face.xz, uSunWay.xz), 0.) * min(.35 + .032 * max(here.y, 0.), 1.));
          #endif
          if (uAirFrom.y > 0.) irradiance += vec3(4.6, 2.75, 1.05) * uAirFrom.y * (.75 + .25 * face.y) * exp(-max(here.y - 3., 0.) / 5.);   // what the street lamps throw on the lower floors
          if (uAirFrom.y > 0.) { vec3 w = cameraPosition - vViewPosition * mat3(viewMatrix); vec2 q = vec2(dot(w.xz - vec2(-2990., -3095.), vec2(.8726, .4885)), dot(w.xz - vec2(-2990., -3095.), vec2(.4885, -.8726))) / vec2(75., 190.); irradiance += vec3(4.2, 3.7, 5.0) * uAirFrom.y * exp(-dot(q, q) * 1.2 - max(w.y - 6., 0.) / 26.) * (.8 - .2 * face.y); }   // Times Square, in the light of its screens
        } }
    #endif
#if defined( RE_IndirectDiffuse )
	#if defined( LAMBERT ) || defined( PHONG )
		irradiance += iblIrradiance;
	#endif
	RE_IndirectDiffuse( irradiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#if defined( RE_IndirectSpecular )
	RE_IndirectSpecular( radiance, iblIrradiance, clearcoatRadiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
reflectedLight.directDiffuse *= 1. - veil * uReal; reflectedLight.indirectDiffuse *= shadeAbove();
#ifdef USE_AOMAP
	float ambientOcclusion = ( texture2D( aoMap, vAoMapUv ).r - 1.0 ) * aoMapIntensity + 1.0;
	reflectedLight.indirectDiffuse *= ambientOcclusion;
	#if defined( USE_CLEARCOAT ) 
		clearcoatSpecularIndirect *= ambientOcclusion;
	#endif
	#if defined( USE_SHEEN ) 
		sheenSpecularIndirect *= ambientOcclusion;
	#endif
	#if defined( USE_ENVMAP ) && defined( STANDARD )
		float dotNV = saturate( dot( geometryNormal, geometryViewDir ) );
		reflectedLight.indirectSpecular *= computeSpecularOcclusion( dotNV, ambientOcclusion, material.roughness );
	#endif
#endif
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;
#ifdef USE_ENVMAP
	#ifdef ENV_WORLDPOS
		vec3 cameraToFrag;
		if ( isOrthographic ) {
			cameraToFrag = normalize( vec3( - viewMatrix[ 0 ][ 2 ], - viewMatrix[ 1 ][ 2 ], - viewMatrix[ 2 ][ 2 ] ) );
		} else {
			cameraToFrag = normalize( vWorldPosition - cameraPosition );
		}
		vec3 worldNormal = transformNormalByInverseViewMatrix( normal, viewMatrix );
		#ifdef ENVMAP_MODE_REFLECTION
			vec3 reflectVec = reflect( cameraToFrag, worldNormal );
		#else
			vec3 reflectVec = refract( cameraToFrag, worldNormal, refractionRatio );
		#endif
	#else
		vec3 reflectVec = vReflect;
	#endif
	#ifdef ENVMAP_TYPE_CUBE
		vec4 envColor = textureCube( envMap, envMapRotation * reflectVec );
		#ifdef ENVMAP_BLENDING_MULTIPLY
			outgoingLight = mix( outgoingLight, outgoingLight * envColor.xyz, specularStrength * reflectivity );
		#elif defined( ENVMAP_BLENDING_MIX )
			outgoingLight = mix( outgoingLight, envColor.xyz, specularStrength * reflectivity );
		#elif defined( ENVMAP_BLENDING_ADD )
			outgoingLight += envColor.xyz * specularStrength * reflectivity;
		#endif
	#endif
#endif
	diffuseColor.a = mix(uSolid, 1., max(smoothstep(uGlassTo, uGlassTo * 1.25 + 1., length(vViewPosition)), uHole > 0. ? smoothstep(uHole, uHole * 1.5, length(vViewPosition.xy) / max(vViewPosition.z, .1)) : 0.));
          if (shine > 0.) { vec3 v = normalize(vWall - cameraPosition), n = normalize((dot(fn, v) > 0. ? -fn : fn) + warp), r = reflect(v, n); float edge = pow(1. - max(dot(-v, n), 0.), 3.); outgoingLight = mix(outgoingLight, mirrored(r), shine * (.34 + .5 * edge)); outgoingLight += sunOn(r) * shine; }
          outgoingLight = outgoingLight * (1. - .7 * uReal * min(glow, 1.)) + lampTone * glow * .9;
#ifdef USE_FOG
      #if defined( LAMBERT ) || defined( FILMED )
        outgoingLight = film(outgoingLight);
      #endif
      outgoingLight = aired(outgoingLight, vAirAt * mat3(viewMatrix));
    #endif
#ifdef OPAQUE
diffuseColor.a = 1.0;
#endif
#ifdef USE_TRANSMISSION
diffuseColor.a *= material.transmissionAlpha;
#endif
gl_FragColor = vec4( outgoingLight, diffuseColor.a );
#if defined( TONE_MAPPING )
	gl_FragColor.rgb = toneMapping( gl_FragColor.rgb );
#endif
gl_FragColor = linearToOutputTexel( gl_FragColor );
#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
	#endif
	if (fogFactor > 0.) {
      vec3 far = vAirAt * mat3(viewMatrix); float s = max(dot(normalize(far), uSunWay), 0.); s *= s; s *= s; gl_FragColor.rgb = mix(gl_FragColor.rgb, pow(pow(fogColor, vec3(2.2)) + uAirSun.rgb * s * s * uAirSun.w, vec3(1. / 2.2)), fogFactor); }
#endif
#ifdef PREMULTIPLIED_ALPHA
	gl_FragColor.rgb *= gl_FragColor.a;
#endif
#ifdef DITHERING
	gl_FragColor.rgb = dithering( gl_FragColor.rgb );
#endif
}