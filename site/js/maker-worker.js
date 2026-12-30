// Builds shapes for maker.js.
import { carShape } from './car-shapes.js';
import { adverts, glow, slopes } from './sheets.js';
import { front } from './front-shapes.js';
import { cyclist } from './life-shapes.js';
import { people } from './person-build.js';
import { grow, pit } from './tree-shapes.js';
import { shape } from './thing-shapes.js';
import './thing-models.js';
import './thing-fine.js';
import './thing-records.js';

const makers = { tree: grow, bed: pit, thing: shape, front, bike: cyclist, car: carShape, people, waves: slopes, adverts, glow, ...Object.fromEntries(Object.entries({ work: 'workShape', jets: 'jetBridges', tram: 'tramway' }).map(([k, name]) => [k, async (...how) => (await import('./work-shapes.js'))[name](...how)])) };   // the last three are not for phones
/** The memory of all lists in `v`, to be handed over instead of copied. */
const inside = (v, all = new Set()) => { if (ArrayBuffer.isView(v)) all.add(v.buffer); else if (v && typeof v === 'object') for (const k in v) inside(v[k], all); return all; };
let last = Promise.resolve();
onmessage = ({ data: [id, what, ...how] }) => { last = last.then(async () => { const out = await makers[what](...how); postMessage([id, out], [...inside(out)]); }).catch(e => postMessage([id, null, String(e?.message || e)])); };
