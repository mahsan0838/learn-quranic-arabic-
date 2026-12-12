"""
Second-source check (Phase 6 of docs/arabic-review-plan.md): compare the transcribed Arabic with
the Quranic Arabic Corpus morphology (every word of the Qur'an with its voweled lemma and root).

    python scripts/compare_corpus.py      # writes source/corpus-report.txt, prints a summary

Needs source/corpus/quran-morphology.txt (tab-separated: location, form, tag, features with
ROOT:/LEM:). It is not committed (like the PDF); get it from the corpus project or a mirror, e.g.
https://raw.githubusercontent.com/mustafa0x/quran-morphology/master/quran-morphology.txt

For every Arabic form in the app (headwords, bracketed forms, the five verb forms) it reports:
    exact         the same letters and vowels occur in the Qur'an (as a lemma or a word stem)
    vowels-differ the same letters occur, but only with other vowels  <- worth a look
    not-attested  the letters don't occur at all (normal for many imperatives and plurals)
Verb forms are compared only with Qur'anic words of the verb's own root.
Comparison ignores spelling style, including the corpus's Uthmani spelling (small alif for long ā,
recitation marks, ءَا for آ), and: sukun (this corpus copy mostly omits it), a final case vowel or
tanween, fatha before a long alif (the corpus writes قالَ), the vowel of a word-initial alif, alif
wasla, ىٰ for ى, a shadda on the first letter (assimilated article), and final ة/ت.
The PDF stays the source: a difference is a pointer to look at the page again, not a correction.
"""
import collections
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_vocab import ROOT, VERB_FORM_LABELS, parse  # noqa: E402

CORPUS = os.path.join(ROOT, "source", "corpus", "quran-morphology.txt")
OUT = os.path.join(ROOT, "source", "corpus-report.txt")

FATHA = "\N{ARABIC FATHA}"
KASRA = "\N{ARABIC KASRA}"
FATHATAN = "\N{ARABIC FATHATAN}"
SHADDA = "\N{ARABIC SHADDA}"
SUKUN = "\N{ARABIC SUKUN}"
DAGGER = "\N{ARABIC LETTER SUPERSCRIPT ALEF}"
ALIF = "\N{ARABIC LETTER ALEF}"
ALIF_WASLA = "\N{ARABIC LETTER ALEF WASLA}"
ALIF_MAQSURA = "\N{ARABIC LETTER ALEF MAKSURA}"
TA = "\N{ARABIC LETTER TEH}"
TA_MARBUTA = "\N{ARABIC LETTER TEH MARBUTA}"
TATWEEL = "\N{ARABIC TATWEEL}"
SHORT_VOWELS = "\N{ARABIC FATHA}\N{ARABIC DAMMA}\N{ARABIC KASRA}"
TANWEEN = "\N{ARABIC FATHATAN}\N{ARABIC DAMMATAN}\N{ARABIC KASRATAN}"
MARKS = set(SHORT_VOWELS + TANWEEN + SHADDA + SUKUN + DAGGER)


def norm(word):
    """Voweled form with spelling-style differences removed."""
    w = word.replace("\u06e6", "\N{ARABIC LETTER YEH}").replace("\u06e5", "\N{ARABIC LETTER WAW}")  # small ي / و
    w = w.replace("\u0653", "")                                      # elongation mark (before NFC merges ا+ٓ into آ)
    w = re.sub(f"{TATWEEL}([{SHORT_VOWELS}]?)\u0654", "\N{ARABIC LETTER YEH WITH HAMZA ABOVE}\\1", w)  # ـَٔ = ئَ
    w = unicodedata.normalize("NFC", w).replace(ALIF_WASLA, ALIF).replace(TATWEEL, "")
    w = w.replace(SUKUN, "")
    # Uthmani spelling (the corpus) vs ours: recitation marks, maddah/hamza signs, ءَا = آ
    w = re.sub("[\u06d6-\u06ed\u0653\u0654\u0655]", "", w)
    w = re.sub(f"\N{ARABIC LETTER HAMZA}{FATHA}?{ALIF}", "\N{ARABIC LETTER ALEF WITH MADDA ABOVE}", w)
    w = w.replace(ALIF_MAQSURA + DAGGER, ALIF_MAQSURA)
    # Uthmani dotless ى used for ي: after kasra, or carrying a mark (نَبِىّ, هِىَ, أُولِى)
    w = re.sub(f"(?<={KASRA}){ALIF_MAQSURA}|{ALIF_MAQSURA}(?=[{SHORT_VOWELS}{SHADDA}])",
               "\N{ARABIC LETTER YEH}", w)
    w = re.sub(f"{FATHATAN}{ALIF}$", FATHATAN, w)  # final ًا
    w = re.sub(f"^{ALIF}[{SHORT_VOWELS}]", ALIF, w)                     # helping alif's vowel
    w = re.sub(f"^(.)([{SHORT_VOWELS}]?){SHADDA}", r"\1\2", w)            # assimilated first letter
    w = re.sub(f"{FATHA}(?={SHADDA}?[{ALIF}{DAGGER}])", "", w)          # fatha before long alif (NFC puts it before shadda)
    w = re.sub(f"(?<!{ALIF_MAQSURA}){DAGGER}", ALIF, w)                  # small alif = long alif (هٰذا / هاذا)
    w = re.sub(f"[{SHORT_VOWELS}{TANWEEN}]*({SHADDA}?)[{SHORT_VOWELS}{TANWEEN}]*$", r"\1", w)  # final case vowel
    w = re.sub(f"{TA}$", TA_MARBUTA, w)                                  # final ة written ت
    return unicodedata.normalize("NFC", w)


def skeleton(word):
    return "".join(c for c in norm(word) if c not in MARKS)


def load_corpus():
    """Index the corpus by skeleton, overall and per root; count words per lemma."""
    forms = collections.defaultdict(collections.Counter)
    by_root = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    root_of_lemma = {}
    verb_roots = collections.Counter()  # (verb form number, root) -> words
    lemma_count = collections.Counter()
    for line in open(CORPUS, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 4:
            continue
        text, feats = parts[1], parts[3].split("|")
        if "PREF" in feats or "SUFF" in feats:
            continue  # clitics; the stem segment carries the word
        lemma = next((f[4:] for f in feats if f.startswith("LEM:")), None)
        root = next((f[5:] for f in feats if f.startswith("ROOT:")), None)
        for w in (text, lemma):
            if w:
                forms[skeleton(w)][norm(w)] += 1
                if root:
                    by_root[root][skeleton(w)][norm(w)] += 1
        vf = next((f[3:] for f in feats if f.startswith("VF:")), None)
        if parts[2] == "V" and vf and root:
            verb_roots[(vf, root)] += 1
        if lemma:
            lemma_count[norm(lemma)] += 1
            if root:
                root_of_lemma.setdefault(norm(lemma), root)
    return forms, by_root, root_of_lemma, verb_roots, lemma_count


def letters_key(text):
    """Root-letter key: weak letters and hamza seats collapsed (تلو ~ تلا, سأل ~ ساءل)."""
    out = []
    for c in skeleton(text):
        out.append("W" if c in "اويى" else "H" if c in "ءأإؤئآ" else c)
    return "".join(out)


def find_root(past, category, verb_roots):
    """The corpus root of a verb whose lemma the corpus spells differently: same verb form,
    root letters found in order in the past form; the most frequent wins."""
    vf = category.rsplit("-", 1)[-1] if category.startswith("verb-form-") else "1"
    key = letters_key(past)
    best = None
    for (form, root), n in verb_roots.items():
        if form != vf:
            continue
        it = iter(key)
        if all(c in it for c in letters_key(root)) and (best is None or n > best[1]):
            best = (root, n)
    return best[0] if best else None


def judge(text, pool):
    """(status, corpus spellings with the same letters, most frequent first)."""
    seen = pool.get(skeleton(text))
    if not seen:
        return "not-attested", []
    if norm(text) in seen:
        return "exact", []
    return "vowels-differ", [w for w, _ in seen.most_common(4)]


def pieces(text):
    """Arabic words to check in one field: split lists and phrases, drop suffix and usage notes."""
    out = []
    for part in text.split("،"):
        for word in part.replace("...", " ").split():
            if "+" in word or word == "فعل" or len(skeleton(word)) < 2:
                continue
            out.append(word)
    return out


def main():
    if not os.path.exists(CORPUS):
        sys.exit(f"missing {CORPUS}; see the docstring for where to get it")
    forms, by_root, root_of_lemma, verb_roots, lemma_count = load_corpus()
    stats = collections.Counter()
    sections = collections.defaultdict(list)
    freq_rows = []

    for e in parse():
        fields = [("headword", e["arabic"])]
        if "aside" in e:
            fields.append((e["aside"]["kind"], e["aside"]["text"]))
        root = None
        if "forms" in e:
            fields = [(k, e["forms"][k]) for k in VERB_FORM_LABELS] + fields[1:]
            root = root_of_lemma.get(norm(e["forms"]["past"])) or find_root(
                e["forms"]["past"], e["category"], verb_roots)
            if not root:
                sections["verb-root-not-found"].append(f"{e['src']:16} p.{e['page']:<3} {e['forms']['past']}  ({e['english']})")
        for label, text in fields:
            pool = by_root[root] if root and label in VERB_FORM_LABELS else forms
            for word in pieces(text):
                status, alts = judge(word, pool)
                stats[status] += 1
                if status != "exact":
                    note = f"\n{'':40}corpus: {' / '.join(alts)}" if alts else ""
                    sections[status].append(f"{e['src']:16} p.{e['page']:<3} {label:17} {word}  ({e['english']}){note}")
        if e["frequency"]:
            head = e["forms"]["past"] if "forms" in e else e["arabic"]
            if len(pieces(head)) == 1:
                freq_rows.append((e, head, lemma_count.get(norm(head), 0)))

    total = sum(stats.values())
    lines = [f"{total} Arabic words compared: {stats['exact']} exact, {stats['vowels-differ']} vowels differ, "
             f"{stats['not-attested']} not attested in the Qur'an"]
    for status in ("vowels-differ", "not-attested", "verb-root-not-found"):
        lines.append(f"\n=== {status}: {len(sections[status])} ===")
        lines += sections[status]
    odd = [r for r in freq_rows if r[2] and not 0.5 <= r[0]["frequency"] / r[2] <= 2]
    missing = [r for r in freq_rows if not r[2]]
    lines.append(f"\n=== frequency: book count vs corpus lemma count, outside 0.5x-2x: {len(odd)} of {len(freq_rows)} ===")
    lines += [f"{e['src']:16} p.{e['page']:<3} {head:22} book {e['frequency']:>5}  corpus {n:>5}  ({e['english']})"
              for e, head, n in sorted(odd, key=lambda r: r[0]["frequency"] / r[2])]
    lines.append(f"\n=== frequency: no corpus lemma with this exact spelling: {len(missing)} ===")
    lines += [f"{e['src']:16} p.{e['page']:<3} {head}  ({e['english']})" for e, head, _ in missing]

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(lines[0])
    print(f"frequency outliers: {len(odd)}; headwords with no exact corpus lemma: {len(missing)}")
    print(f"report -> {OUT}")


if __name__ == "__main__":
    main()
