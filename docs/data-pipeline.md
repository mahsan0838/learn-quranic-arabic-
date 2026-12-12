# Data pipeline

The PDF (`source/80_percent.pdf`, git-ignored) is the single source of truth. It is image-only, so the text was transcribed by reading each rendered page.

```
source/80_percent.pdf
   -> data/pdf/*.txt          hand-transcribed pages (edit these to fix mistakes)
   -> scripts/build_vocab.py  parses + validates + assigns ids/modules
   -> web/src/data/vocab.json generated; do not edit by hand
data/pdf/conjugation.json     sample verb tables from pp. 42-45 (copied to web/src/data/)
```

## Booklet misprints

Where the booklet prints a verb form that is a likely misprint, the row holds the standard form and the note column records the printed one: `printed: imperative=خِفْ` (several: `printed: present=يَوْسَعُ, imperative=اِيْسَعْ`; keys are the verb form names, or `english` for the gloss, after any real note: `mg; printed: english=them`). The build turns it into `printed` in vocab.json and the word detail shows it small under the form. The list is in `docs/arabic-review-plan.md` (Phase 4).

## Abbreviations

The booklet writes "ss"/"sb" for someone and "st" for something; `build_vocab.py` writes them out in vocab.json (`ABBREVIATIONS`). The `.txt` files and `urdu.txt` keep the booklet's text.

## Bracketed forms

The PDF prints a second form in brackets after many words: `أُنْثَى (إِنَاث)`. The `.txt` files keep it exactly as printed; `build_vocab.py` splits a trailing bracket into `aside: {kind, text}` (`plural`, `dual`, `feminine`, `variant`, `breakdown`, `usage`) so the app shows the word large and the bracketed form small. The kind comes from the note column (`pl`, `dl`, `fg`), from the bracket itself (`+فعل`, `أَمْر` = usage; `+` = breakdown), or from `ASIDE_KIND_BY_WORD` for brackets printed without a tag. The build stops on a bracket it can't classify. A note that only describes the bracket (`pl`, `dl`, `fg`) is not shown as a tag on the word.

## Proofreading page

`python scripts/make_review.py` renders the PDF pages to `source/pages/` (300 dpi) and writes `source/review.html`: each PDF page next to the rows transcribed from it, with `file.txt:line` for every row. Local only (git-ignored, like the PDF). Needs PyMuPDF and `web/node_modules`.

## Qur'an corpus comparison

`python scripts/compare_corpus.py` compares every Arabic word with the Quranic Arabic Corpus morphology (needs `source/corpus/quran-morphology.txt`, not committed; the script's docstring says where to get it) and writes `source/corpus-report.txt`: words whose letters occur in the Qur'an only with other vowels, words not attested, and book-vs-corpus frequency outliers. The PDF stays the source; a difference is a reason to look at the page again.

## Automatic Arabic checks

`python scripts/check_arabic.py` flags rows that look like typing slips or break their verb group's pattern (ranked error / warn / info) and writes `source/flags.json`; re-run `make_review.py` afterwards to see the flags on the review page. `python -m unittest scripts/test_check_arabic.py` confirms the checks still catch planted slips. A flag is a pointer, not a verdict: the PDF decides.

## Edit a word

1. Fix the row in `data/pdf/*.txt` (`arabic | english | note | frequency | category`; verb rows use `past ; present ; imperative ; participle ; verbal noun`).
2. `python scripts/build_vocab.py`
3. `python scripts/validate_vocab.py web/src/data/vocab.json`
4. `python scripts/check_arabic.py`

## Coverage

| Module | PDF pages | Words |
| --- | --- | --- |
| 1 High-Frequency Words | 8-13 | 144 |
| 2 Key Nouns & Attributes | 14-21 | 192 |
| 3 Essential Verbs | 22-41 | 234 (+ 5 forms each) |

Frequencies are the counts printed in the PDF; module 1 pages print none, so `frequency` is `null` there (never estimated). The PDF has no Urdu: the `urdu` field comes from `data/supplement/urdu.txt`, written afterwards as a secondary aid (English from the PDF always wins; the build fails if a supplement line doesn't match the PDF English).

## Proofreading log

All pages 8-41 were re-read against 190-dpi renders of the PDF. Corrections made: pausal forms matched to the PDF on pp. 10-11 (e.g. فَوْق, بَعْد, قَبْل), `غَيْر`, `ذَات`, `بِئْس`, `عَلِيّ`, `حَيَّ`, `بَصُرَ يَبْصُرُ اُبْصُرْ`, `وَسِعَ يَوْسَعُ اِيْسَعْ` (as printed), imperatives `اُتْلُ/اُدْعُ/اُعْفُ`, `اِئْبَ`, `رَأْي`, `جَاءٍ`, `أَتْمِمْ`, `أَحْبِبْ`. The proofreader was the same model that transcribed, so a human pass is still advised. Rows carrying `check` in the note column (e.g. `حَسِبَ`) were ambiguous in the scan (all resolved in the second pass below).

Second full pass (2026-12-11, pp. 8-41, every row against 330-dpi crops): no wrong letters, frequencies or meanings; 73 entries corrected (wrong vowel in `حَسْب`, final fatha in `بِئْسَ`/`قَبْلَ`, missing `fg` on `آخَر`, voweled helping alif on imperatives and Forms VII-X, and a few printed spellings). Details, the rule used, and the book's own typos are in `docs/arabic-review-plan.md` (Phase 4).

Later in the same review (details per phase in `docs/arabic-review-plan.md`): the booklet's 9 verb-form misprints now show the standard form with the printed one kept (`printed:`; this supersedes "`وَسِعَ يَوْسَعُ اِيْسَعْ` as printed" above); verb tables pp. 42-45 checked, 2 feminine-table misprints corrected (Phase 5); every word compared with the Quranic Arabic Corpus, which caught `نَهَر` (river) and `بَلَى` (Phase 6); 4 English glosses corrected, abbreviations written out, quiz distractors no longer share a sense with the answer (Phase 7).

## Regression checks

CI (`.github/workflows/ci.yml`) fails if: `vocab.json` is out of date with `data/`; the two `conjugation.json` copies differ; `check_arabic.py --strict` finds any error or warning (a warning the PDF confirms goes into its `CONFIRMED` list); the checker stops catching its planted slips; or the web tests fail (ids stable, brackets split off, feminine table not a copy of the masculine, no quiz option sharing a sense with the answer, and `tests/fonts.test.js`: the Amiri CSS keeps brackets out of the Arabic font subset).

## Known gaps / to verify

- The Arabic and its diacritics were typed from images by a model, not copy-pasted, and both proofreading passes were also done by a model (the Qur'an corpus comparison is an independent check of the Arabic, but not of the booklet's own choices). A human, Arabic-literate check of the rows listed in `docs/arabic-review-plan.md` is still advised.
- Verbs in the PDF are listed under their root, so some words (e.g. `جَاءَ`) appear more than once with different meanings; this is faithful to the PDF.

## Verb tables
`data/pdf/conjugation.json` (copied to the app) holds the PDF's sample verb table (pp. 42-45, فَعَلَ). One evident PDF typo is corrected: the هُمَا (they two) present rows are glossed "You do/will do." in the print; the app shows "They two do/will do."
