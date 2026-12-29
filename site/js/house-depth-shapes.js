// The shapes of house-depth.js: a block that takes any size, and the bracket of a cornice. fronts.js draws them, house-depth.js says where they go.
import { MADE, slab } from './front-kit.js';

const TONE = MADE.CLOTH, WHITE = '#ffffff', free = null, all = { x: free, y: free, z: free };
/** One metre each way, on the wall from its foot upwards; the side against the wall is left out. */
const CORE = [-2, .5, 0];   // every face looks mostly away from the wall, as the wall does, and only a little to its own side: a thin thing that juts from a wall is lit as the wall is. With true directions the under sides and ends fell into the wall's own shadow and stayed grey in the sun
const block = k => { for (const p of [[[1, 0, -.5], [1, 0, .5], [1, 1, .5], [1, 1, -.5]], [[0, 1, -.5], [1, 1, -.5], [1, 1, .5], [0, 1, .5]], [[0, 0, .5], [1, 0, .5], [1, 0, -.5], [0, 0, -.5]], [[0, 0, .5], [0, 1, .5], [1, 1, .5], [1, 0, .5]], [[0, 0, -.5], [1, 0, -.5], [1, 1, -.5], [0, 1, -.5]]]) k.face(p, WHITE, TONE, CORE); };
/** A bracket of sheet metal, hanging from y = 0 down to -1 and reaching 1 out: a scroll from the side, straight in the cheap shape. */
function bracket(k, fine) {
  if (!fine) { k.box(0, 1, -.38, 0, -.5, .5, WHITE, TONE, 'xY'); k.box(0, .42, -1, -.38, -.5, .5, '#e4e4e4', TONE, 'xY'); return; }
  slab(k, [[0, 0], [0, -1], [.14, -1], [.20, -.86], [.34, -.74], [.44, -.56], [.56, -.40], [.80, -.32], [.96, -.22], [1, -.10], [1, 0]], -.5, .5, WHITE, TONE); k.box(0, .30, -.94, -.80, -.62, .62, '#f2f2f2', TONE, 'x'); k.box(.84, 1.03, -.12, -.02, -.62, .62, '#f2f2f2', TONE, 'x');
}
/** Half a round column against the wall: one metre tall and wide, half a metre out before it is stretched. */
function column(k, fine) { const n = fine ? 8 : 4, at = i => { const a = Math.PI * i / n; return [Math.sin(a), -Math.cos(a) / 2]; }; for (let i = 0; i < n; i++) { const [x0, z0] = at(i), [x1, z1] = at(i + 1); k.face([[x0, 0, z0], [x0, 1, z0], [x1, 1, z1], [x1, 0, z1]], WHITE, TONE); } }
/** What stands round a balcony: its front one metre out and its two sides, one metre tall and wide before it is stretched. Bars, or a closed parapet. */
const round = made => k => { k.face([[1, 0, -.5], [1, 0, .5], [1, 1, .5], [1, 1, -.5]], WHITE, made); k.face([[0, 0, .5], [0, 1, .5], [1, 1, .5], [1, 0, .5]], WHITE, made); k.face([[0, 0, -.5], [1, 0, -.5], [1, 1, -.5], [0, 1, -.5]], WHITE, made); };
export const HOUSE_KINDS = [
  { name: 'block', draw: block, flat: true, near: 0, far: 58, size: [1, 1, 1], hold: all },
  { name: 'small block', draw: block, flat: true, near: 0, far: 36, size: [1, 1, 1], hold: all },
  { name: 'cornice bracket', draw: bracket, flat: true, near: 24, far: 58, size: [1, 1, 1], hold: all },
  { name: 'half column', draw: column, flat: true, near: 22, far: 58, size: [1, 1, 1], hold: all },
  { name: 'balcony bars', draw: round(MADE.BARS), flat: true, both: true, near: 0, far: 58, size: [1, 1, 1], hold: all },
  { name: 'balcony parapet', draw: round(TONE), flat: true, both: true, near: 0, far: 58, size: [1, 1, 1], hold: all },
];
