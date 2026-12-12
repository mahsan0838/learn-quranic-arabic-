import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildQuiz, senses, weakWords } from '../src/lib/quiz.ts';

const vocab = JSON.parse(readFileSync(new URL('../src/data/vocab.json', import.meta.url), 'utf8'));
const ALL = ['module_1', 'module_2', 'module_3'].flatMap((k) => vocab[k].words);

for (const direction of ['toMeaning', 'toArabic']) {
  test(`real vocab, ${direction}: a single unambiguous correct option per question`, () => {
    for (let run = 0; run < 20; run++) {
      for (const q of buildQuiz(ALL, 10, 4, { direction, pool: ALL })) {
        assert.equal(q.options.length, 4);
        assert.equal(new Set(q.options).size, 4);
        assert.ok(q.options.includes(q.answer));
        // No wrong option may also be a valid answer for the same word.
        const validLabels = new Set(
          ALL.filter((w) => w.english === q.word.english || w.arabic === q.word.arabic)
            .map((w) => (direction === 'toArabic' ? w.arabic : w.english))
        );
        for (const o of q.options.filter((o) => o !== q.answer)) {
          assert.ok(!validLabels.has(o), `${o} is also valid for ${q.word.english}`);
        }
      }
    }
  });
}

for (const direction of ['toMeaning', 'toArabic']) {
  test(`every word, ${direction}: no wrong option shares a sense with the answer`, () => {
    const label = (w) => (direction === 'toArabic' ? w.arabic : w.english);
    for (const word of ALL) {
      const [q] = buildQuiz([word], 1, 4, { direction, pool: ALL });
      assert.equal(q.options.length, 4, `${word.english}: not enough distinct options`);
      const mine = senses(word.english);
      for (const o of q.options.filter((o) => o !== q.answer)) {
        const owners = ALL.filter((w) => label(w) === o);
        for (const w of owners) {
          const shared = senses(w.english).filter((s) => mine.includes(s));
          assert.deepEqual(shared, [], `"${word.english}" offered "${o}" (${w.english}), sharing ${shared}`);
        }
      }
    }
  });
}

test('senses splits a gloss and ignores notes and punctuation', () => {
  assert.deepEqual(senses('when?, the time when'), ['when', 'the time when']);
  assert.deepEqual(senses('good (deed)'), ['good']);
  assert.deepEqual(senses('to see; to watch'), ['to see', 'to watch']);
});

test('questions are drawn from the given scope only', () => {
  const m2 = vocab.module_2.words;
  const ids = new Set(m2.map((w) => w.id));
  for (const q of buildQuiz(m2, 10, 4, { pool: ALL })) assert.ok(ids.has(q.word.id));
});

test('weak words: reviewed and (lapsed or low box), worst first', () => {
  const words = [{ id: 1 }, { id: 2 }, { id: 3 }, { id: 4 }];
  const srs = {
    1: { box: 4, lapses: 0, reviews: 5 },
    2: { box: 1, lapses: 0, reviews: 1 },
    3: { box: 3, lapses: 2, reviews: 6 },
  };
  assert.deepEqual(weakWords(words, srs).map((w) => w.id), [3, 2]);
});
