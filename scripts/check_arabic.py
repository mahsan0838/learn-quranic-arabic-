"""
Automatic checks on the transcribed Arabic (Phase 3 of docs/arabic-review-plan.md).

    python scripts/check_arabic.py            # ranked report on stdout, flags -> source/flags.json
    python scripts/check_arabic.py --strict   # exit 1 on any error or warning (CI runs this)

It only points at rows worth a closer look; the PDF decides. Each flag has a level:
    error  almost certainly a typing slip (impossible mark combination, stray character)
    warn   breaks the pattern the row's own category says it follows
    info   inconsistent with the rest of the data, or worth a glance
Flags are keyed by "file.txt:line" so scripts/make_review.py can show them beside the page.
A warning that the PDF confirms (the book itself breaks the pattern) is accepted by adding the
verb to CONFIRMED with the page reference, so --strict passes again.
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_vocab import ROOT, VERB_FORM_LABELS, parse  # noqa: E402

OUT = os.path.join(ROOT, "source", "flags.json")
CONJ = os.path.join(ROOT, "data", "pdf", "conjugation.json")

FATHATAN, DAMMATAN, KASRATAN = "ً", "ٌ", "ٍ"
FATHA, DAMMA, KASRA, SHADDA, SUKUN, DAGGER = "َ", "ُ", "ِ", "ّ", "ْ", "ٰ"
TATWEEL = "ـ"
TANWEEN = {FATHATAN, DAMMATAN, KASRATAN}
VOWELS = {FATHA, DAMMA, KASRA, SUKUN} | TANWEEN
MARKS = VOWELS | {SHADDA, DAGGER}
LETTERS = set("ءآأؤإئابةتثجحخدذرزسشصضطظعغفقكلمنهوىي")
SEPARATORS = " .،+()/"
ALLOWED = LETTERS | MARKS | set(SEPARATORS) | {TATWEEL}
SUN = set("تثدذرزسشصضطظلن")
WEAK = set("اويىءأإؤئآ")
LEVELS = {"error": 0, "warn": 1, "info": 2}
STATS = defaultdict(int)


def strip(s):
    return "".join(c for c in s if c not in MARKS)


def clusters(word):
    """'رَبّ' -> [('ر', 'َ'), ('ب', 'ّ')]: each letter with the marks that follow it."""
    out = []
    for ch in word:
        if ch in MARKS:
            if out:
                out[-1] = (out[-1][0], out[-1][1] + ch)
            else:
                out.append(("", ch))
        else:
            out.append((ch, ""))
    return out


# --------------------------------------------------------------------------- spelling checks

def check_word(word, bound):
    """One space-separated word. `bound` = a suffix or the piece after '+', so it may start oddly."""
    flags = []
    cl = clusters(word)
    for i, (letter, marks) in enumerate(cl):
        where = f"{letter}{marks} in {word}"
        last = i == len(cl) - 1
        if not letter:
            flags.append(("error", f"mark with no letter before it: {word}"))
            continue
        vowels = [m for m in marks if m in VOWELS]
        if len(vowels) > 1:
            flags.append(("error", f"two vowel marks on one letter: {where}"))
        if marks.count(SHADDA) > 1:
            flags.append(("error", f"double shadda: {where}"))
        if SHADDA in marks and SUKUN in marks:
            flags.append(("error", f"shadda with sukun: {where}"))
        if SHADDA in marks and i == 0 and not bound:
            flags.append(("warn", f"shadda on the first letter: {where}"))
        if letter in "اى" and vowels and not (letter == "ا" and i == 0):
            flags.append(("error", f"vowel mark on {letter} (a long vowel carries none): {where}"))
        if letter == "ة" and not last:
            flags.append(("error", f"ة in the middle of a word: {word}"))
        if letter == "ى" and not last:
            flags.append(("error", f"ى in the middle of a word: {word}"))
        if letter == "إ" and vowels and vowels[0] not in (KASRA, KASRATAN):
            flags.append(("warn", f"إ (hamza below) without kasra: {where}"))
        if letter == "أ" and KASRA in marks:
            flags.append(("warn", f"أ with kasra (expected إِ): {where}"))
        if vowels and vowels[0] in TANWEEN and not last:
            # only fathatan before a final ا/ى is normal: أَبَدًا
            if not (vowels[0] == FATHATAN and i + 2 == len(cl) and cl[-1][0] in "اى"):
                flags.append(("error", f"tanween before the end of the word: {where}"))
        if i + 1 < len(cl) and cl[i + 1][0] == "ا" and (KASRA in marks or DAMMA in marks):
            if not (letter == "و" and i + 2 == len(cl)):  # أُولُوا: silent alif after و
                flags.append(("warn", f"{'kasra' if KASRA in marks else 'damma'} before ا: {where}"))
        if last and letter == "ى" and i > 0 and KASRA in cl[i - 1][1]:
            flags.append(("warn", f"kasra before final ى (ي intended?): {word}"))
    # the definite article: a sun letter after ال takes shadda
    if len(cl) > 3 and cl[0][0] == "ا" and cl[1][0] == "ل" and cl[1][1] == "" and cl[2][0] in SUN:
        if SHADDA not in cl[2][1]:
            flags.append(("warn", f"sun letter after ال without shadda: {word}"))
    return flags


def check_string(text, suffix=False):
    """Checks that hold for any Arabic string in the data. Returns [(level, message)]."""
    flags = []
    for ch in text:
        if ch not in ALLOWED:
            flags.append(("error", f"unexpected character U+{ord(ch):04X} {unicodedata.name(ch, '?')}"))
    pieces = re.split(r"([ .،+()/]+)", text.replace(TATWEEL, ""))
    for n, word in enumerate(pieces):
        if not word or n % 2:
            continue
        bound = suffix or text.startswith("...") or (n > 0 and "+" in pieces[n - 1])
        flags += check_word(word, bound)
    return flags


# --------------------------------------------------------------------------- verb patterns

# Templates use 1, 2, 3 for the root letters. A word-initial alif's mark is ignored when
# comparing (the booklet writes the imperative's helping alif sometimes bare, sometimes voweled).
FORM_I = {
    "verb-fataha-yaftahu": ("1َ2َ3َ", "يَ1ْ2َ3ُ", "ا1ْ2َ3ْ", "1َا2ِ3", None),
    "verb-nasara-yansuru": ("1َ2َ3َ", "يَ1ْ2ُ3ُ", "ا1ْ2ُ3ْ", "1َا2ِ3", None),
    "verb-daraba-yadribu": ("1َ2َ3َ", "يَ1ْ2ِ3ُ", "ا1ْ2ِ3ْ", "1َا2ِ3", None),
    "verb-sami'a-yasma'u": ("1َ2ِ3َ", "يَ1ْ2َ3ُ", "ا1ْ2َ3ْ", "1َا2ِ3", None),
}
DERIVED = {  # category: (positions of the root letters in the bare past, templates)
    "verb-form-2": ((0, 1, 2), ("1َ2َّ3َ", "يُ1َ2ِّ3ُ", "1َ2ِّ3ْ", "مُ1َ2ِّ3", "تَ1ْ2ِي3")),
    "verb-form-3": ((0, 2, 3), ("1َا2َ3َ", "يُ1َا2ِ3ُ", "1َا2ِ3ْ", "مُ1َا2ِ3", None)),
    "verb-form-4": ((1, 2, 3), ("أَ1ْ2َ3َ", "يُ1ْ2ِ3ُ", "أَ1ْ2ِ3ْ", "مُ1ْ2ِ3", "إِ1ْ2َا3")),
    "verb-form-5": ((1, 2, 3), ("تَ1َ2َّ3َ", "يَتَ1َ2َّ3ُ", "تَ1َ2َّ3ْ", "مُتَ1َ2ِّ3", "تَ1َ2ُّ3")),
    "verb-form-6": ((1, 3, 4), ("تَ1َا2َ3َ", "يَتَ1َا2َ3ُ", "تَ1َا2َ3ْ", "مُتَ1َا2ِ3", "تَ1َا2ُ3")),
    "verb-form-7": ((2, 3, 4), ("انْ1َ2َ3َ", "يَنْ1َ2ِ3ُ", "انْ1َ2ِ3ْ", "مُنْ1َ2ِ3", "انْ1ِ2َا3")),
    "verb-form-8": ((1, 3, 4), ("ا1ْتَ2َ3َ", "يَ1ْتَ2ِ3ُ", "ا1ْتَ2ِ3ْ", "مُ1ْتَ2ِ3", "ا1ْتِ2َا3")),
    "verb-form-9": ((1, 2, 3), ("ا1ْ2َ3َّ", "يَ1ْ2َ3ُّ", None, "مُ1ْ2َ3ّ", "ا1ْ2ِ3َا3")),
    "verb-form-10": ((3, 4, 5), ("اسْتَ1ْ2َ3َ", "يَسْتَ1ْ2ِ3ُ", "اسْتَ1ْ2ِ3ْ", "مُسْتَ1ْ2ِ3", "اسْتِ1ْ2َا3")),
}
PRESENT_YU = {"verb-form-2", "verb-form-3", "verb-form-4"}  # present starts يُ, not يَ
# Verbs that break their group's pattern in the PDF itself, confirmed by eye (Phase 4).
# Their pattern warnings become notes.
CONFIRMED = {
    "بَصُرَ": "p. 26 prints بَصُرَ يَبْصُرُ اُبْصُرْ (a فَعُلَ verb) under سمع يسمع",
}


def norm(s):
    s = unicodedata.normalize("NFC", s)
    return re.sub("^ا[َُِ]", "ا", s)


def fill(template, root):
    return "".join(root[int(c) - 1] if c in "123" else c for c in template)


def root_of(past, category):
    bare = strip(past)
    if category in FORM_I:
        return list(bare) if len(bare) == 3 else None
    if category in DERIVED:
        try:
            return [bare[p] for p in DERIVED[category][0]]
        except IndexError:
            return None
    return None


def sound(root):
    return bool(root) and not (set(root) & WEAK) and root[1] != root[2]


def check_verb(entry):
    flags = []
    forms, cat = entry["forms"], entry["category"]
    values = [forms[k] for k in VERB_FORM_LABELS]
    past, present, imperative, participle, _noun = values
    defective = strip(past)[-1] in "اىي"  # last root letter weak: the imperative drops it (اُدْعُ، اخْشَ)

    # Checks that hold whatever the root letters are.
    if cat in PRESENT_YU:
        if not present.startswith("يُ"):
            flags.append(("warn", f"Forms II-IV take يُ in the present: {present}"))
    elif not present.startswith("يَ"):
        flags.append(("warn", f"present should start with يَ: {present}"))
    if cat.startswith("verb-form-") and not participle.startswith("مُ"):
        flags.append(("warn", f"derived-form participle should start with مُ: {participle}"))
    if (not cat.startswith("verb-form-") and participle and not set("اآ") & set(strip(participle)[:3])
            and cat not in ("verb-hollow", "verb-doubled")):
        flags.append(("info", f"Form I participle usually has the فَاعِل ا: {participle}"))
    end = clusters(present)[-1]
    if end[0] not in "ويىا" and DAMMA not in end[1]:
        flags.append(("warn", f"present should end in damma: {present}"))
    if imperative and not defective and cat not in ("verb-doubled", "verb-form-9"):
        end = clusters(imperative)[-1]
        if SUKUN not in end[1] and SHADDA not in end[1]:
            flags.append(("info", f"imperative usually ends in sukun: {imperative}"))

    # Pattern templates, only where the root is sound (no weak letter, hamza or doubling).
    root = root_of(past, cat)
    templates = FORM_I.get(cat) or (DERIVED[cat][1] if cat in DERIVED else None)
    if templates and sound(root):
        STATS["pattern-checked"] += 1
        for label, actual, template in zip(VERB_FORM_LABELS, values, templates):
            if template and actual:
                want = fill(template, root)
                if norm(actual) != norm(want):
                    level = "info" if past in CONFIRMED else "warn"
                    flags.append((level, f"{label.replace('_', ' ')} {actual}, pattern gives {want}"))
        if past in CONFIRMED:
            flags.append(("info", f"checked against the PDF: {CONFIRMED[past]}"))
        if cat in FORM_I:  # Form I verbal nouns vary, but keep the root letters in order
            letters = iter(strip(_noun))
            if not all(r in letters for r in root):
                flags.append(("warn", f"verbal noun {_noun} doesn't contain the root {'-'.join(root)}"))
    elif templates and root:
        # weak, hamzated or doubled root: at least the strong root letters should survive in order
        hard = [r for r in root if r not in WEAK]
        for label, actual in zip(VERB_FORM_LABELS, values):
            letters = iter(strip(actual))
            if actual and hard and not all(r in letters for r in hard):
                flags.append(("info", f"{label.replace('_', ' ')} {actual}: root letters {'-'.join(root)} not all there"))
    return flags


# --------------------------------------------------------------------------- whole-data checks

def core(word):
    """The word without its last letter's marks or an initial alif's mark."""
    cl = clusters(unicodedata.normalize("NFC", word))
    cl[-1] = (cl[-1][0], SHADDA if SHADDA in cl[-1][1] else "")  # إِنَّ and إِنْ stay apart
    if cl[0][0] == "ا":
        cl[0] = ("ا", "")
    return "".join(a + b for a, b in cl)


def cross_checks(entries):
    """The same word written with and without its final vowel in different rows."""
    flags = defaultdict(list)
    by_core = defaultdict(set)
    for e in entries:
        if "forms" in e:
            continue
        for part in re.split(r"[ ،]+", e["arabic"]):
            if len(strip(part)) > 1 and not part.startswith("..."):
                by_core[core(part)].add((unicodedata.normalize("NFC", part), e["src"]))
    for variants in by_core.values():
        spellings = sorted({p for p, _ in variants})
        # only "with vs without the final vowel" (بَيْن / بَيْنَ); أَنْتَ / أَنْتِ are two words
        if len(spellings) > 1 and any(not clusters(s)[-1][1] for s in spellings):
            for _, src in variants:
                flags[src].append(("info", f"written differently elsewhere: {' / '.join(spellings)}"))
    return flags


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--strict", action="store_true")
    args = p.parse_args()

    entries = parse()
    flags = defaultdict(list)
    for e in entries:
        texts = [e["arabic"]] + ([e["aside"]["text"]] if "aside" in e else []) + list((e.get("forms") or {}).values())
        for t in texts:
            flags[e["src"]] += check_string(t)
        if "forms" in e:
            flags[e["src"]] += check_verb(e)
        if e["note"] and ("check" in e["note"] or "as printed" in e["note"]):
            flags[e["src"]].append(("info", f"marked '{e['note']}' in the transcription"))
    for src, fl in cross_checks(entries).items():
        flags[src] += fl

    # Every Arabic string in the verb tables, however deeply nested (rows, passive,
    # participles, verbal noun, printed forms).
    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                yield from walk(v, f"{path}/{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from walk(v, f"{path}/{i}")
        elif isinstance(node, str) and any(c in LETTERS for c in node):
            yield path, node

    conj = json.load(open(CONJ, encoding="utf-8"))
    for gender in ("masculine", "feminine"):
        for path, text in walk(conj[gender], gender):
            STATS["table-strings"] += 1
            for fl in check_string(text, suffix=path.endswith("/suffix")):
                flags[f"conjugation.json:{path}"].append(fl)

    report = {src: sorted(set(fl), key=lambda f: (LEVELS[f[0]], f[1])) for src, fl in flags.items() if fl}
    by_src = {e["src"]: e for e in entries}

    counts = {}
    for level in LEVELS:
        rows = [(src, [m for lv, m in fl if lv == level]) for src, fl in report.items()]
        rows = [(s, m) for s, m in rows if m]
        counts[level] = len(rows)
        if rows:
            print(f"\n=== {level.upper()}: {len(rows)} rows ===")
        for src, msgs in rows:
            e = by_src.get(src)
            print(f"{src}  {e['arabic']} ({e['english']}), p. {e['page']}" if e else src)
            for m in msgs:
                print(f"    - {m}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({src: [f"{lv}: {m}" for lv, m in fl] for src, fl in report.items()}, f, ensure_ascii=False, indent=1)

    verbs = sum(1 for e in entries if "forms" in e)
    non_nfc = sum(1 for e in entries for t in [e["arabic"]] + list((e.get("forms") or {}).values())
                  if unicodedata.normalize("NFC", t) != t)
    print()
    print(f"verbs checked against a full pattern template: {STATS['pattern-checked']} of {verbs} "
          "(the rest have a weak letter, hamza or doubled root and get lighter checks)")
    print(f"verb-table strings checked: {STATS['table-strings']}")
    print(f"strings with shadda typed before its vowel (renders the same, not flagged): {non_nfc}")
    print(f"{counts['error']} rows with errors, {counts['warn']} with warnings, {counts['info']} with notes -> {OUT}")
    if args.strict and (counts["error"] or counts["warn"]):
        sys.exit(1)


if __name__ == "__main__":
    main()
