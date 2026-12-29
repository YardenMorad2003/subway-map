// The wear on walls (job 155): the piece of shader text must stay cheap and must be wired into the close program.
import test from 'node:test'; import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';
import { WEAR } from '../site/js/wall-wear.js';

test('wear is one function for all materials, without slow steps', () => {
  assert.match(WEAR, /vec3 aged\(vec3 c, int m,/); assert.match(WEAR, /float sillRun\(/);
  assert.ok(!/smoothstep|pow\(|sin\(|for \(/.test(WEAR), 'straight ramps only: Windows translates the rest slowly');
  const reads = WEAR.slice(WEAR.indexOf('vec3 aged')).match(/blot\(/g).length; assert.ok(reads <= 3, `the grime picture is read ${reads} times`);
});
test('the close program uses it, glass is left alone', () => {
  const f = readFileSync(new URL('../site/js/facade.js', import.meta.url), 'utf8');
  assert.ok(f.includes("import { WEAR } from './wall-wear.js'")); assert.ok(f.includes('${WEAR}')); assert.ok(f.includes('if (k != 3) c = aged('));
});
test('what people do with a window (job 203) stays inside window() and uses straight ramps', async () => {
  const { WINDOWS } = await import('../site/js/windows.js'), a = WINDOWS.indexOf('What people do with a window'), b = WINDOWS.indexOf('vec3 wood = paint'); assert.ok(a > 0 && b > a);
  assert.ok(!/smoothstep|pow\(|for \(|texture/.test(WINDOWS.slice(a, b))); assert.match(WINDOWS, /\(1\. - bare\); return c;/);
});
