# Arabic text review plan

Goal: every Arabic string in the app matches the PDF (`source/80_percent.pdf`) and displays correctly, and every English meaning is checked for anomalies.

## Findings that started this (2026-12-11)

- The broken words in the screenshots (`أُنْثَى (إِنَاث)`, `مِمَّنْ (مِن+مَنْ)`, `بَيْت (بُيُوت)`, `كَثِير (كَثِيرَة)`) are stored correctly in `vocab.json` (checked codepoint by codepoint). They break when displayed: brackets, `+`, `،`, `...` around Arabic come out jumbled or reversed.
- Affected entries: 75 with brackets (plural or variant), 27 listing several words with `،`, 12 suffixes (`...هُ`), 8 with `+`.
- Underlying cause: the `arabic` field is one string holding "word (plural)" or "word (part+part)", and it is shown as the headword.
- The rest of the Arabic (570 headwords plus 206 verbs × 5 forms) was typed from page images by a model and proofread by the same model. No human pass yet. One row is marked `check` (`حَسِبَ`).
- 27 English meanings are shared by more than one word ("not" ×4, "your" ×4, "their" ×4, "that" ×5, "when" ×3), so some meaning→Arabic quiz questions have two right answers. 30 Arabic words repeat with different meanings (as in the book).

## Phases (in priority order)

### Phase 1: Fix the display
1. Reproduce on Chrome, Edge, Android and iOS Safari with the four screenshot words plus one `،`, `...` and `+` entry.
2. Find the exact cause (font coverage of brackets in the bundled Amiri subset, bidi of mixed runs).
3. Fix it once so it holds on every screen: Practice, Study, Library, Today, Verbs, WordForms.
4. Exit: all affected entries render correctly on those browsers.

### Phase 2: Review tools and data structure
1. Render PDF pages 8-45 at 300 dpi (PyMuPDF) and build a local review page: PDF row next to our transcription, displayed in Amiri.
2. Split the combined Arabic field: `arabic` (headword only), `plural`, `variants[]`, `breakdown` (e.g. `مِن+مَنْ`), `usage` (e.g. `+فعل`). Update `build_vocab.py`, `types.ts`, screens. The quiz shows the headword large and the plural on a smaller line.
3. Keep every `id` unchanged (saved progress is keyed by id).
4. Exit: app looks the same or better, tests pass, no id changed.

### Phase 3: Automatic Arabic checks
A check script that ranks suspect rows:
- Encoding: mark order (shadda then vowel), two vowels on one letter, marks on spaces, stray tatweel.
- Spelling slips: ى/ي, ة/ه, hamza seats, superscript alef consistency.
- Verb patterns: from the category (نصر ينصر, فتح يفتح, Form IV أَفْعَلَ...) predict present, imperative, participle, verbal noun; flag mismatches (e.g. `وَسِعَ يَوْسَعُ اِيْسَعْ`).
- Participles off the فَاعِل pattern; Form IV rows off مُفْعِل / إِفْعَال.
Output: a ranked list that Phase 4 starts with.

### Phase 4: Check every headword and meaning against the PDF
Page order by impact: 8-13 (Module 1), 14-21 (Module 2), 22-41 (Module 3). For each row compare letters, vowels, plural and English against the page image. Log every change (page, row, old, new, reason). Edit `data/pdf/*.txt` and rebuild; never edit `vocab.json` by hand. Resolve the `check` row and odd printed spellings.

### Phase 5: Verb forms and tables
All 5 forms of the 206 verbs, and the sample tables on pp. 42-45. Phase 3 flags set the order.

### Phase 6: Second source for disputed cases
Where the scan is unclear or Phases 3-4 disagree with the PDF, compare with the Quranic Arabic Corpus / Tanzil text (e.g. أُولُو vs أُولُوا). Used to resolve disputes only; the PDF stays the main source (see decision 1).

### Phase 7: Meanings and quiz problems
1. Look for odd translations: typos, truncated meanings, placeholders ("nothing --- but"), wrong plural/gender tags.
2. Quiz: never offer a distractor with the same meaning as the answer; show a hint (mg/fg, "for past", "for future") in the question.
3. Recheck Urdu (`data/supplement/urdu.txt`) wherever English changed; mark for native review.

### Phase 8: Prevent regressions
Run the Phase 3 checks in CI and tests; add a display test for mixed Arabic entries; update the proofreading log in `docs/data-pipeline.md`; deploy and check the live site.

## Open decisions

1. ~~When the PDF itself has a typo or non-standard form~~ **Decided:** show the standard form, keep the printed one (`printed:`), shown small in the word detail.
2. Who signs off the rows flagged as uncertain (an Arabic-literate person; a short list, not all entries).
3. Keep the PDF's pausal forms (`رَبّ`, `بَعْد`): recommended yes.

## Progress log

### Phase 1: done in code (2026-12-11), not yet deployed

- **Cause:** `main.tsx` imported `@fontsource/amiri/arabic-400.css` / `arabic-700.css`. Those declare no `unicode-range`, so the Arabic subset file drew every character, brackets included, and its bracket glyphs don't mirror in RTL text: the opening bracket of `أُنْثَى (إِنَاث)` came out reversed. The data was never wrong.
- **Fix:** import `@fontsource/amiri/400.css` and `700.css`. They declare the Arabic, Latin and Latin-ext files with their own ranges, so brackets, `+` and `.` come from the Latin file and mirror correctly. Applies to every screen because all Arabic uses the `.arabic` class and the `Amiri` family. Extra download: about 30 KB woff2 per weight.
- **Verified:** headless Edge (Chromium) render of all 105 entries containing `( ) + . ،` with the built CSS: all correct. Library page checked in the real built app. Build, tests and lint pass.
- **Not verified here:** Firefox, iOS Safari, Android Chrome (no devices or engines on this machine). The fix is at font level, so it should behave the same in every engine; check on a phone after deploy.
- **Deploy note:** the PWA uses `registerType: 'autoUpdate'`, so installed copies pick up the new fonts on their next load.
- Suffix entries (`...هُ`) show the letter in its standalone form, as the PDF does (p. 9), so no change.

### Phase 2: done (2026-12-11)

- `scripts/make_review.py`: renders pp. 8-45 at 300 dpi to `source/pages/` and writes `source/review.html` (PDF page beside its transcribed rows, with `file.txt:line`; shows Phase 3 flags from `source/flags.json` when present). Local only.
- `build_vocab.py` splits a trailing bracket into `aside: {kind, text}`: 74 entries (53 plural, 9 feminine, 5 usage, 4 variant, 2 breakdown, 1 dual). Untagged brackets classified by reading pp. 11, 13, 14, 17, 20, 21 (`ASIDE_KIND_BY_WORD`). `يَعْقُوب (إِسْرَائِيل) يُوسُف` (id 198) stays whole: its bracket is mid-way.
- `pl`/`dl`/`fg` notes that describe the bracket are no longer shown as the word's tag (59 entries), so the quiz hint no longer reads "People · pl" for أُنْثَى.
- App: `components/Aside.tsx` shows it small under the word in Library tiles, word detail, Study cards and the Arabic→meaning quiz prompt. Meaning→Arabic options show the word only. Library search also matches the bracketed form.
- Checked: ids, English, Urdu, pages, frequencies and verb forms identical to before; `word (aside)` rebuilds every original string. New `tests/data.test.js`. Build, 18 tests, lint pass. Library tiles, word detail and quiz prompt checked in the built app (headless Edge).

### Phase 3: done (2026-12-11)

- `scripts/check_arabic.py` checks every Arabic string (headwords, bracketed forms, verb forms, verb tables): stray characters, impossible mark combinations, ة/ى mid-word, hamza seats (أِ, إَ), kasra/damma before ا, kasra before final ى, missing shadda on a sun letter after ال, tanween mid-word. Verbs: present prefix (يَ / يُ), مُ participles, final marks, and full pattern templates per group (Form I by bab; Forms II-X). Writes `source/flags.json`, which `make_review.py` shows on the review page. `--strict` exits 1 on any error (for CI in Phase 8).
- `scripts/test_check_arabic.py`: 17 planted slips all caught; correct words and verbs pass.
- **Result:** 0 errors. 1 warning: `بَصُرَ يَبْصُرُ اُبْصُرْ` (p. 26) doesn't follow سمع يسمع, the group it's filed under; the earlier proofread says it matches the PDF, so Phase 4 confirms. 9 notes: pausal vs full forms in phrases (expected), plus the two rows already marked `check` (`حَسِبَ`) and `as printed` (`وَسِعَ`).
- 101 of 206 verbs passed a full pattern check on all their forms. The other 105 (weak letter, hamza or doubled root) got the lighter checks only.
- **Limits:** the rules catch impossible or off-pattern writing. They can't catch a wrong but valid vowel on a noun or particle (e.g. كَتَاب for كِتَاب), on the 364 non-verb rows or the weak verbs. Phase 4 (eye check against the PDF) remains the main safeguard there; Phase 6 (Corpus cross-check) adds a second one.

### Phase 4: done (2026-12-11)

Every row on pp. 8-41 (570 entries, 206 verbs × 5 forms, frequencies, notes, English) compared with 330-dpi crops of the PDF, zooming to ~800 dpi where a mark was unclear.

**Rule used:** fix substantive differences only: a different vowel, a missing or extra letter, a mark that changes the reading (the helping vowel of an imperative, a word's fixed final vowel), wrong notes, frequencies or meanings. Print style is not copied: the PDF's sukun on long vowels (`دُوْنَ`, `دِيْن`, `تَبْدِيْل`), fatha beside the superscript alif (`هَٰذَا`), and missing final marks are applied inconsistently in the book, and the transcription keeps one consistent standard style.

**Result:** no wrong letters, frequencies or meanings found. 75 edits on 74 lines (73 entries):

| Where | Change |
| --- | --- |
| p. 11 | `بِئْس` → `بِئْسَ`, `قَبْل` → `قَبْلَ` (final fatha printed; the earlier proofread had misread both), `(مِن+مَنْ)` → `(مِنْ+مَنْ)` |
| p. 13 | `لَكِنَّ (لَكِنْ)` → `لٰكِنَّ (لٰكِنْ)` (superscript alif: long ā) |
| p. 14 | `آخَر (أُخْرَى)`: note `fg` added (printed, was missing) |
| p. 20 | `أَبَت` → `أَبَتِ` |
| p. 26 | `حَسِبَ`: verbal noun `حِسْب` → `حَسْب` (wrong vowel); `check` mark resolved |
| p. 31 | `سَاءَ`: verbal noun `سُوء` → `سَوْء` (as printed) |
| pp. 33, 37 | participles printed with final ي: `مُنَجِّي`, `مُوَلِّي`, `مُؤْتِي`, `مُؤْذِي` (were `مُنَجٍّ`, `مُوَلٍّ`, `مُؤْتٍ`, `مُؤْذٍ`) |
| pp. 22-40 | helping alif voweled as printed: kasra on the imperative of Form I (`اِفْعَلْ`, `اِضْرِبْ`, `اِسْمَعْ`, `اِقْرَأْ`...; نصر verbs already had damma), and on every alif-initial form of Forms VII-X (`اِخْتَلَفَ`, `اِخْتَلِفْ`, `اِخْتِلَاف`, `اِسْتَغْفَرَ`...) - 62 rows |

`بَصُرَ يَبْصُرُ اُبْصُرْ` (p. 26) confirmed as printed; `check_arabic.py` now records it as checked (`CONFIRMED`), so `--strict` passes with 0 errors and 0 warnings.

**Book typos or oddities.** Decision 1 taken (2026-12-11): the app shows the standard form; the booklet's form is kept in the row as `printed: form=text` (note column), built into `printed` in vocab.json, and shown small under the form in the word detail ("booklet: …"). Before the decision our rows held:

| Row | PDF prints | Standard form | Our row |
| --- | --- | --- | --- |
| نَظَرَ verbal noun (p. 24) | `نَظَرَ` | `نَظَر` | `نَظَر` |
| كَذَبَ verbal noun (p. 25) | `كَذِبَ` | `كَذِب` | `كَذِب` |
| غَرَّ imperative (p. 27) | `اِغْرُرْ` | `اُغْرُرْ` | `اغْرُرْ` (bare) |
| وَدَّ imperative (p. 27) | `اَوْدَدْ` | `اِيدَدْ` | `اَوْدَدْ` (as printed) |
| وَسِعَ (p. 28) | `يَوْسَعُ ; اِيْسَعْ` | `يَسَعُ ; سَعْ` | as printed |
| وَضَعَ verbal noun (p. 28) | `وُضْع` | `وَضْع` | as printed |
| خَافَ imperative (p. 29) | `خِفْ` | `خَفْ` | `خَفْ` |
| كَادَ يَكَادُ imperative (p. 29) | `كِدْ` | `كَدْ` | `كَدْ` |
| خَشِيَ verbal noun (p. 30) | `خَشِيَّة` (looks like) | `خَشْيَة` | `خَشْيَة` |

Meaning notes for Phase 7 (as printed, not changed): `هُمْ` = "them" (p. 9; "they"), `أَوْلَى` = "nearer, closer; woe" (p. 15), `عَفَا` = "abound" (p. 41).

### Phase 5: done (2026-12-11)

**Verb forms (206 verbs × 5):** covered in Phase 4, which compared every form on pp. 22-41 against the page; the 9 booklet misprints there now show the standard form (decision 1).

**Verb tables, pp. 42-45 (`conjugation.json`, 97 Arabic strings):** every cell compared at 330 dpi. Masculine tables (pp. 42-43) match. Two misprints in the booklet's feminine tables, corrected to the standard form with the printed one kept in `printed` and shown small in the table ("booklet: …"):

| Where | Booklet prints | Standard (now shown) |
| --- | --- | --- |
| p. 44, أَنْتِ past | `فَعَلْتَ` (masculine ending) | `فَعَلْتِ` (our data already had it) |
| p. 45, feminine passive participle, dual / plural | `مَفْعُولَانِ، مَفْعُولَيْنِ` / `مَفْعُولُونَ، مَفْعُولِينَ` (masculine forms repeated) | `مَفْعُولَتَانِ، مَفْعُولَتَيْنِ` / `مَفْعُولَات` (our data had copied the misprint) |

The known English misprint ("You do/will do." for هُمَا, both genders) stays corrected as before. The suffix column prints the vowel before ـهُ / ـهُمْ / ـهُمَا as variable (damma above, kasra below a tatweel); the app's single `ـهُ` etc. is a simplification, not changed.

**Checks extended:** `check_arabic.py` now walks every Arabic string in the tables (it missed the passive, participle and verbal-noun blocks before): 97 strings, 0 errors. New tests in `web/tests/conjugation.test.js`: the app copy equals `data/pdf/conjugation.json`; feminine participles aren't the masculine ones (fails on the old data); no past form is shared by two pronouns in one table.

Not verified on screen: the feminine table view (headless Edge freezes the table's switch animation). Same rendering pattern as the word-detail "booklet:" line, which was checked.

### Phase 6: done (2026-12-12)

Second source: the Quranic Arabic Corpus morphology (every word of the Qur'an with its voweled lemma and root), kept locally in `source/corpus/` (git-ignored). `scripts/compare_corpus.py` compares all 1,496 Arabic words in the app with it (verb forms only against words of the verb's own root), ignoring spelling style, including the corpus's Uthmani spelling. Report: `source/corpus-report.txt`.

**Result:** 1,141 exact, 80 vowels differ, 275 not attested. Every difference was reviewed:
- **Two corrections**: `نَهْر` → `نَهَر` (river, p. 17): the PDF prints `نَهَر`, as the Qur'an does (54:54); Phase 4 had misread it. `بَلٰى` → `بَلَى` (p. 8): the PDF prints `بَلَى`; ours put the superscript alif on the ل.
- **No letter errors:** every headword and plural that is "not attested" is explained by the corpus splitting particles (`بِمَا`, `لَقَدْ`, `الْآخِرَة`, `يَوْمَئِذٍ`) or by Uthmani spelling (`هَٰذَا`, `إِسْرَٰٓءِيل`). All 206 verbs' roots exist in the Qur'an with the same verb form, except Form IV `أَرْجَعَ` (p. 34): the Qur'an uses Form I `رَجَعَ` for "to send back"; the book's choice, left as printed (Phase 7 note).
- **Verb "differences"** are other words of the same root (a passive participle beside our active one, a past form beside our verbal noun, another verb form), not disagreements. `بَصُرَ` (Form I) is attested (`بَصُرَتْ`), supporting the book.
- **Phase 4-5 decisions confirmed** by the Qur'an: `حَسْب`, `سَوْء`, `أَبَتِ`, `بِئْسَ`, `قَبْلَ`, `لٰكِنَّ`, `أُولُوا`, and the standard forms chosen over misprints `خَشْيَة`, `كَذِب`, `نَظَر`, `يَسَعُ`, `سَعَة`.
- **Frequencies:** 37 of 389 counts are outside 0.5x-2x of the corpus lemma count. These are counting-method differences, not errors (all counts match the print, Phase 4): the book counts a verb with its whole word family (`صَلَحَ` 131 vs 2 uses of that exact form), and same-letter noun/verb pairs are merged in the corpus count (`ذَكَر` male / `ذَكَرَ`).

### Phase 7: done (2026-12-12)

**Meanings.** All 570 glosses read against their Arabic, section and note; the four that looked wrong confirmed on the page. Following decision 1, the corrected meaning is shown and the booklet's kept (`printed: english=...` in the note column, shown in the word detail as booklet: "..."):

| Word | Booklet prints | Now shown | Why |
| --- | --- | --- | --- |
| `هُمْ` (p. 9) | them | they | the standalone pronoun; "them" is the suffix `...هُمْ` |
| `...نَا` (p. 9) | us | our; us | in the "Whose?" list beside his, their, my |
| `ضَرَبَ` (p. 41) | stroke | struck | past tense of strike |
| `عَفَا` (p. 41) | abound | abounded; grew in number | the page glosses past tense; 7:95 حَتَّىٰ عَفَوا |

The booklet's "ss"/"sb" (someone) and "st" (something) are written out in the app (12 glosses, e.g. "to make someone enter"); the transcription and `urdu.txt` keep the booklet's text. Checked and left as printed: `أَوْلَى` "…; woe" (Qur'anic أَوْلَىٰ لَكَ, 75:34), `أَرْجَعَ` (Form IV; the Qur'an uses Form I رَجَعَ, Phase 6), "[other]", "nothing --- but".

**Quiz.** Options with an identical meaning were already excluded, but 92 pairs of words share part of a meaning (`رَأَى` "to see" / `أَبْصَرَ` "to see; to watch", `لَنْ` "not" / `غَيْر` "not, other than", `إِذْ` "when" / `مَتَى` "when?, the time when"), so a question could offer two right answers. `quiz.ts` now splits each gloss into senses and never offers a wrong option that shares one with the answer. New test: a question for every word in both directions, none offering an option that shares a sense. The question hint already shows the section and note (mg/fg, "for past", "for future").

**Urdu.** Updated where the English changed (4 lines in `urdu.txt`). The Urdu was also read alongside every gloss: it matches the English throughout; native review is still advised (Settings already says so).

### Phase 8: done (2026-12-12), deploy pending approval

- CI's data job now runs `test_check_arabic.py` (the checker still catches its planted slips) and `check_arabic.py --strict`, which now fails on warnings as well as errors; a pattern break the PDF confirms is accepted through `CONFIRMED`.
- `web/tests/fonts.test.js` guards the Phase 1 bug: the app must import per-weight Amiri CSS, every face must have a unicode-range, and brackets, `+` and `.` must come from a non-Arabic subset. Checked that it fails on the old `arabic-400.css` import.
- Already in CI from earlier phases: vocab.json rebuilt from `data/` must match, conjugation copies must match, and the tests for stable ids, split brackets, the feminine verb table, and quiz options.
- Proofreading log in `docs/data-pipeline.md`, vocab metadata and `plan.md` updated.
- Not in CI: `compare_corpus.py` (the corpus file isn't committed); run it locally after editing Arabic.
