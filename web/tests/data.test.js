import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const vocab = JSON.parse(readFileSync(new URL('../src/data/vocab.json', import.meta.url), 'utf8'));
const ALL = ['module_1', 'module_2', 'module_3'].flatMap((k) => vocab[k].words);
const KINDS = new Set(['plural', 'dual', 'feminine', 'variant', 'breakdown', 'usage']);

test('ids are 1..N with no gaps (saved progress is keyed by id)', () => {
  assert.deepEqual(ALL.map((w) => w.id), ALL.map((_, i) => i + 1));
});

test('the bracketed form is split off the word (shown small, not as part of the word)', () => {
  // Only a trailing bracket splits; يَعْقُوب (إِسْرَائِيل) يُوسُف has one mid-way and stays whole.
  const trailing = ALL.filter((w) => /\)\s*$/.test(w.arabic));
  assert.deepEqual(trailing.map((w) => w.arabic), []);
});

test('every aside has a known kind and Arabic text without brackets', () => {
  for (const w of ALL.filter((x) => x.aside)) {
    assert.ok(KINDS.has(w.aside.kind), `${w.id}: kind ${w.aside.kind}`);
    assert.ok(w.aside.text && !/[()]/.test(w.aside.text), `${w.id}: text ${w.aside.text}`);
  }
});
