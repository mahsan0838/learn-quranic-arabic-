import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildConjugationDrill } from '../src/lib/conjugation.ts';

const data = JSON.parse(readFileSync(new URL('../src/data/conjugation.json', import.meta.url), 'utf8'));

test('conjugation drill: answer matches the table and options are distinct', () => {
  const drill = buildConjugationDrill(data, 8);
  assert.equal(drill.length, 8);
  for (const q of drill) {
    const rows = data[q.gender].active.filter((r) => r.pronoun === q.pronoun);
    assert.ok(rows.some((r) => r.past === q.answer || r.present === q.answer));
    assert.ok(q.options.includes(q.answer));
    assert.equal(new Set(q.options).size, q.options.length);
    assert.equal(q.options.length, 4);
  }
});

test('table has every pronoun in both genders', () => {
  assert.equal(data.masculine.active.length, 8);
  assert.equal(data.feminine.active.length, 8);
  for (const g of ['masculine', 'feminine']) {
    assert.equal(data[g].imperative.length, 3);
    assert.equal(data[g].negativeImperative.length, 3);
  }
});

test('app copy of the verb tables matches data/pdf/conjugation.json', () => {
  const source = readFileSync(new URL('../../data/pdf/conjugation.json', import.meta.url), 'utf8');
  assert.deepEqual(data, JSON.parse(source));
});

test('feminine participles are not copies of the masculine ones (p. 45 misprint)', () => {
  for (const kind of ['active', 'passive']) {
    for (const n of ['dual', 'plural']) {
      assert.notEqual(data.feminine.participles[kind][n], data.masculine.participles[kind][n], `${kind} ${n}`);
    }
  }
});

test('each past form in a gender table is distinct (catches one copied by mistake)', () => {
  for (const gender of ['masculine', 'feminine']) {
    const byPronoun = new Map();
    for (const r of data[gender].active) {
      if (!byPronoun.has(r.past)) byPronoun.set(r.past, new Set());
      byPronoun.get(r.past).add(r.pronoun);
    }
    for (const [past, pronouns] of byPronoun) {
      assert.equal(pronouns.size, 1, `${gender}: ${past} used for ${[...pronouns].join(', ')}`);
    }
  }
});
