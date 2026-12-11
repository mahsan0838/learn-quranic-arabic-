"""Planted typing slips that scripts/check_arabic.py must catch, and clean words it must pass.

    python -m unittest scripts/test_check_arabic.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_arabic import check_string, check_verb  # noqa: E402


def levels(flags):
    return {lv for lv, _ in flags}


def verb(category, past, present, imperative, participle, noun):
    forms = dict(past=past, present=present, imperative=imperative, active_participle=participle, verbal_noun=noun)
    return {"forms": forms, "category": category, "arabic": past}


class Spelling(unittest.TestCase):
    def test_catches_slips(self):
        cases = {
            "رَبَِّ": "error",        # two vowels on one letter
            "جَنَّةُك": "error",      # ة inside a word
            "عَلَىه": "error",        # ى inside a word
            "سَيِّئَاتًك": "error",   # tanween before the end
            "عَلی": "error",          # Persian ye (U+06CC)
            "كِتِاب": "warn",         # kasra before ا
            "الرَحْمٰن": "warn",      # sun letter after ال without shadda
            "أِنَّ": "warn",          # أ with kasra
            "إَلَّا": "warn",         # إ with fatha
            "فِى": "warn",            # kasra before final ى
            "َكِتَاب": "error",       # mark with no letter
        }
        for text, level in cases.items():
            with self.subTest(text=text):
                self.assertIn(level, levels(check_string(text)))

    def test_passes_clean_words(self):
        for text in ["الرَّحْمٰن", "أَبَدًا", "كِتَاب", "أُولُوا", "إِلَّا", "عِيسَى", "مِمَّنْ (مِن+مَنْ)",
                     "لَ+فعل+نَّ", "...هُ", "بَيْنَ أَيْدِي، بَيْنَ يَدَيْ", "الْكِتَاب"]:
            with self.subTest(text=text):
                self.assertEqual(check_string(text), [])


class Verbs(unittest.TestCase):
    def test_catches_pattern_breaks(self):
        cases = [
            verb("verb-nasara-yansuru", "نَصَرَ", "يَنْصَرُ", "اُنْصُرْ", "نَاصِر", "نَصْر"),   # wrong present vowel
            verb("verb-daraba-yadribu", "ضَرَبَ", "يَضْرِبُ", "اضْرُبْ", "ضَارِب", "ضَرْب"),   # wrong imperative vowel
            verb("verb-form-4", "أَخْرَجَ", "يَخْرِجُ", "أَخْرِجْ", "مُخْرِج", "إِخْرَاج"),     # يَ for يُ
            verb("verb-form-2", "بَدَّلَ", "يُبَدِّلُ", "بَدِّلْ", "بَدِّل", "تَبْدِيل"),        # participle without مُ
            verb("verb-form-10", "اسْتَغْفَرَ", "يَسْتَغْفِرُ", "اسْتَغْفِرْ", "مُسْتَغْفِر", "اسْتِغْفَر"),  # noun missing ا
            verb("verb-fataha-yaftahu", "فَتَحَ", "يَفْتَحُ", "افْتَحْ", "فَاتِح", "فَحْت"),     # root letters out of order
        ]
        for v in cases:
            with self.subTest(past=v["arabic"], present=v["forms"]["present"]):
                self.assertIn("warn", levels(check_verb(v)))

    def test_passes_correct_verbs(self):
        for v in [
            verb("verb-nasara-yansuru", "نَصَرَ", "يَنْصُرُ", "اُنْصُرْ", "نَاصِر", "نَصْر"),
            verb("verb-form-4", "أَخْرَجَ", "يُخْرِجُ", "أَخْرِجْ", "مُخْرِج", "إِخْرَاج"),
            verb("verb-form-10", "اسْتَغْفَرَ", "يَسْتَغْفِرُ", "اسْتَغْفِرْ", "مُسْتَغْفِر", "اسْتِغْفَار"),
            verb("verb-weak-last", "دَعَا", "يَدْعُو", "اُدْعُ", "دَاعٍ", "دُعَاء"),
        ]:
            with self.subTest(past=v["arabic"]):
                self.assertEqual(check_verb(v), [])


if __name__ == "__main__":
    unittest.main()
