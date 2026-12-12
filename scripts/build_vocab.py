"""
Builds app/src/data/vocab.json from the hand-transcribed pages in data/pdf/*.txt.

Row format (one word per line, '|' separated):
    arabic | english | note | frequency | category
Verb rows use ';' inside the arabic field:
    past ; present ; imperative ; active participle ; verbal noun | ...
Lines starting with '## <page> | <section title>' open a new section.

Run from the repo root:  python scripts/build_vocab.py
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "pdf")
OUT = os.path.join(ROOT, "web", "src", "data", "vocab.json")

# Page ranges (PDF page numbers) for each module.
MODULES = {
    1: {"name": "High-Frequency Words", "pages": (8, 13),
        "description": "Pronouns, particles, prepositions and question words. Covers 41.5% of the Qur'an."},
    2: {"name": "Key Nouns & Attributes", "pages": (14, 21),
        "description": "Names and attributes of Allah, prophets, the Last Day, faith, family, people and the world."},
    3: {"name": "Essential Verbs", "pages": (22, 41),
        "description": "The most frequent Qur'anic verbs with their past, present, imperative, participle and verbal noun."},
}
VERB_FORM_LABELS = ["past", "present", "imperative", "active_participle", "verbal_noun"]
PRINTED_KEYS = VERB_FORM_LABELS + ["english"]

# The booklet abbreviates "someone"/"something" as ss, sb and st ("to make ss enter"). The app
# shows them written out; the .txt files and urdu.txt keep the booklet's text.
ABBREVIATIONS = [(r"\b(ss|sb)\b", "someone"), (r"\bst\b", "something")]


def expand(english):
    for pattern, full in ABBREVIATIONS:
        english = re.sub(pattern, full, english)
    return english

# The PDF prints a second form in brackets after many words: "أُنْثَى (إِنَاث)". The build
# splits it off as `aside` = {kind, text} so the app can show the word large and the
# bracketed form small. The transcription keeps the bracket exactly as printed.
ASIDE_KIND_BY_NOTE = {"pl": "plural", "dl": "dual", "fg": "feminine"}
# Brackets whose kind isn't given by the note column, classified by reading the page.
ASIDE_KIND_BY_WORD = {
    "مَثَل": "plural",      # p. 11, printed without a tag
    "صَاحِب": "plural",     # p. 17, printed without a tag
    "وَلِيّ": "plural",     # p. 21, printed without a tag
    "آخَر": "feminine",     # p. 14 prints (fg
    "مَكَان": "variant",    # p. 21 مَكَان (مَكَانَة)
    "أَخ": "variant",       # p. 20 case forms أَخُو، أَخَا، أَخِي
    "لٰكِنَّ": "variant",   # p. 13 lighter form لٰكِنْ
    "...ي": "variant",      # p. 9 ...ي (نِي)
}
# Notes that only describe the bracketed form; they move to the aside instead of
# tagging the headword (otherwise أُنْثَى would be shown with a "pl" tag).
ASIDE_NOTES = set(ASIDE_KIND_BY_NOTE)


def split_aside(arabic, note, where):
    """'أُنْثَى (إِنَاث)' -> ('أُنْثَى', {'kind': 'plural', 'text': 'إِنَاث'}). Only a trailing bracket splits."""
    m = re.fullmatch(r"(.+?)\s*\(([^()]+)\)", arabic)
    if not m:
        return arabic, None
    head, inner = m.group(1).strip(), m.group(2).strip()
    if "فعل" in inner or inner == "أَمْر":
        kind = "usage"        # (+فعل) followed by a verb; (أَمْر) with the imperative
    elif "+" in inner:
        kind = "breakdown"    # (مِن+مَنْ)
    elif head in ASIDE_KIND_BY_WORD:
        kind = ASIDE_KIND_BY_WORD[head]
    elif note in ASIDE_KIND_BY_NOTE:
        kind = ASIDE_KIND_BY_NOTE[note]
    else:
        sys.exit(f"{where}: can't tell what the bracket in {arabic!r} is; add it to ASIDE_KIND_BY_WORD")
    return head, {"kind": kind, "text": inner}


def module_for(page):
    for module_id, info in MODULES.items():
        lo, hi = info["pages"]
        if lo <= page <= hi:
            return module_id
    raise ValueError(f"page {page} is outside every module")


def parse():
    entries = []
    for path in sorted(glob.glob(os.path.join(SRC, "*.txt"))):
        page, section = None, None
        with open(path, encoding="utf-8") as f:
            for lineno, raw in enumerate(f, 1):
                line = raw.strip()
                if not line or line.startswith("#") and not line.startswith("##"):
                    continue
                if line.startswith("##"):
                    head, _, title = line[2:].partition("|")
                    page, section = int(head.strip()), title.strip()
                    continue
                cols = [c.strip() for c in line.split("|")]
                if len(cols) != 5:
                    sys.exit(f"{path}:{lineno}: expected 5 columns, got {len(cols)}: {line}")
                arabic, english, note, freq, category = cols
                # "printed: imperative=خِفْ, present=..." marks a likely misprint in the booklet:
                # the row holds the standard form, the booklet's form is kept for reference.
                # A real note may come first: "mg; printed: english=them".
                printed = None
                if "printed:" in note:
                    note, _, spec = note.partition("printed:")
                    note = note.strip(" ;")
                    printed = {}
                    for part in spec.split(","):
                        key, _, value = part.strip().partition("=")
                        if key not in PRINTED_KEYS or not value:
                            sys.exit(f"{path}:{lineno}: 'printed:' needs key=text with a key from {PRINTED_KEYS}")
                        printed[key] = value.strip()
                entry = {
                    "page": page,
                    "section": section,
                    "english": english,
                    "note": note or None,
                    "frequency": int(freq) if freq else None,
                    "category": category,
                    "module": module_for(page),
                    "src": f"{os.path.basename(path)}:{lineno}",  # for review tools; not written out
                }
                if printed:
                    entry["printed"] = printed
                if ";" in arabic:
                    forms = [p.strip() for p in arabic.split(";")]
                    if len(forms) != len(VERB_FORM_LABELS):
                        sys.exit(f"{path}:{lineno}: verb row needs 5 forms: {line}")
                    entry["arabic"] = forms[0]
                    entry["forms"] = dict(zip(VERB_FORM_LABELS, forms))
                else:
                    entry["arabic"], aside = split_aside(arabic, entry["note"], f"{path}:{lineno}")
                    if aside:
                        entry["aside"] = aside
                entries.append(entry)
    return entries


def load_urdu():
    """Supplementary Urdu glosses (not from the PDF), keyed by page then position."""
    path = os.path.join(ROOT, "data", "supplement", "urdu.txt")
    pages, page = {}, None
    with open(path, encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line or (line.startswith("#") and not line.startswith("##")):
                continue
            if line.startswith("##"):
                page = int(line[2:].strip())
                pages[page] = []
                continue
            english, _, urdu = line.rpartition(" | ")
            if not english or not urdu:
                sys.exit(f"{path}:{lineno}: expected 'english | urdu': {line}")
            pages[page].append((english.strip(), urdu.strip()))
    return pages


def attach_urdu(entries):
    urdu = load_urdu()
    by_page = {}
    for e in entries:
        by_page.setdefault(e["page"], []).append(e)
    for page, rows in by_page.items():
        glosses = urdu.get(page, [])
        if len(glosses) != len(rows):
            sys.exit(f"urdu.txt page {page}: {len(glosses)} glosses for {len(rows)} entries")
        for i, (entry, (english, gloss)) in enumerate(zip(rows, glosses), 1):
            if entry["english"] != english:
                sys.exit(f"urdu.txt page {page} #{i}: '{english}' != PDF '{entry['english']}'")
            entry["urdu"] = gloss


def grammatical_info(entry):
    parts = [entry["section"]]
    if entry["note"] and not ("aside" in entry and entry["note"] in ASIDE_NOTES):
        parts.append(entry["note"])
    return " · ".join(parts)


def main():
    entries = parse()
    entries.sort(key=lambda e: e["page"])  # stable: keeps file order within a page
    attach_urdu(entries)
    out = {
        "metadata": {
            "source": "80% of Quranic Words by Dr. Abdulazeez Abdulraheem (Islamic Book Trust)",
            "total_words": len(entries),
            "coverage_percentage": 82.6,
            "modules": len(MODULES),
            "note": "Transcribed by hand from the PDF; proofread twice against the page and compared with the "
                    "Quranic Arabic Corpus (docs/arabic-review-plan.md); a human Arabic-literate check is still advised. "
                    "english, frequency, forms and Arabic come from the PDF; urdu is a supplementary "
                    "gloss added afterwards (data/supplement/urdu.txt) and is not from the PDF.",
        }
    }
    next_id = 1
    for module_id, info in MODULES.items():
        words = []
        for e in (e for e in entries if e["module"] == module_id):
            word = {
                "id": next_id,
                "arabic": e["arabic"],
                "english": expand(e["english"]),
                "urdu": e["urdu"],
                "grammatical_info": grammatical_info(e),
                "frequency": e["frequency"],
                "category": e["category"],
                "page": e["page"],
            }
            if "aside" in e:
                word["aside"] = e["aside"]
            if "forms" in e:
                word["forms"] = e["forms"]
            if "printed" in e:
                word["printed"] = e["printed"]
            words.append(word)
            next_id += 1
        out[f"module_{module_id}"] = {
            "name": info["name"],
            "description": info["description"],
            "pages": f"{info['pages'][0]}-{info['pages'][1]}",
            "words": words,
        }
        print(f"module {module_id}: {len(words)} words")

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"wrote {len(entries)} words -> {OUT}")


if __name__ == "__main__":
    main()
