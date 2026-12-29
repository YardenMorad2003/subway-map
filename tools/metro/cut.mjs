// Cuts the land around the city into triangles ahead of time: node tools/metro/cut.mjs site/data      (again after a new wide.json; a test says so, and until then the map does it by itself, which takes it three seconds longer)
import fs from 'fs'; import zlib from 'zlib'; import { prepared } from '../../site/js/cut.js';
const data = process.argv[2] + '/', out = {}; for (const [k, b] of Object.entries(prepared(JSON.parse(fs.readFileSync(data + 'wide.json')).land, 1000))) out[k] = zlib.deflateRawSync(b, { level: 9 }).toString('base64');
fs.writeFileSync(data + 'wide-cut.json', JSON.stringify(out)); console.log(Object.keys(out).length + ' outlines, ' + fs.statSync(data + 'wide-cut.json').size + ' bytes');
