import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';

// Regression guard for the first bug of the Arabic review (docs/arabic-review-plan.md, Phase 1):
// importing Amiri's arabic-only CSS drew brackets, '+' and '.' from the Arabic subset, whose
// bracket glyphs don't mirror in right-to-left text, so "أُنْثَى (إِنَاث)" showed a reversed bracket.

const require = createRequire(import.meta.url);
const main = readFileSync(new URL('../src/main.tsx', import.meta.url), 'utf8');
const amiriImports = [...main.matchAll(/import '(@fontsource\/amiri\/[^']+)'/g)].map((m) => m[1]);
const NEUTRAL = ['(', ')', '+', '.', '،'];

// "U+0028, U+0600-06FF" -> [[0x28, 0x28], [0x600, 0x6ff]]
const ranges = (css) =>
  (css.match(/unicode-range:\s*([^;]+);/)?.[1] ?? '')
    .split(',')
    .map((r) => r.trim().replace(/^U\+/i, '').split('-').map((h) => parseInt(h, 16)))
    .map(([a, b]) => [a, b ?? a]);
const covers = (rs, ch) => rs.some(([a, b]) => ch.codePointAt(0) >= a && ch.codePointAt(0) <= b);

test('main.tsx imports the per-weight Amiri CSS, not the arabic-only files', () => {
  assert.ok(amiriImports.length > 0, 'no Amiri import found');
  for (const path of amiriImports) {
    assert.doesNotMatch(path, /\/arabic(-\d+)?\.css$/, `${path} has no unicode-range; brackets would come from the Arabic subset`);
  }
});

test('each Amiri face has a unicode-range, and brackets come from a non-Arabic subset', () => {
  for (const path of amiriImports) {
    const css = readFileSync(require.resolve(path), 'utf8');
    const faces = css.split('@font-face').slice(1);
    assert.ok(faces.length > 1, `${path}: expected several subsets`);
    for (const face of faces) assert.ok(ranges(face).length && !Number.isNaN(ranges(face)[0][0]), `${path}: a face without unicode-range`);
    const arabic = faces.find((f) => /arabic/.test(f));
    assert.ok(arabic, `${path}: no Arabic subset`);
    for (const ch of NEUTRAL.slice(0, 4)) {
      assert.ok(!covers(ranges(arabic), ch), `${path}: the Arabic subset would draw "${ch}"`);
      assert.ok(faces.some((f) => covers(ranges(f), ch)), `${path}: no subset draws "${ch}"`);
    }
    assert.ok(covers(ranges(arabic), '،'), `${path}: the Arabic comma should come from the Arabic subset`);
  }
});
