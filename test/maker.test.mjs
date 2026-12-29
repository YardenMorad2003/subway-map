// Two geometries made from the same lists share them: the first that goes to the graphics card takes its lists away from the page, and a second with lists of its own would stay empty.
import assert from 'node:assert/strict'; import { register } from 'node:module'; import test from 'node:test';
const root = new URL('../site/', import.meta.url); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
test('a second geometry from the same lists is not left empty', async () => {
  const { geometry } = await import('../site/js/maker.js'), s = { position: { array: new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0]), itemSize: 3 }, index: { array: new Uint16Array([0, 1, 2]), itemSize: 1 } }, a = geometry(s), b = geometry(s);
  assert.equal(a.attributes.position, b.attributes.position); assert.equal(a.index, b.index); assert.notEqual(a, b); a.attributes.position.onUploadCallback(); assert.equal(b.attributes.position.count, 3);
});
