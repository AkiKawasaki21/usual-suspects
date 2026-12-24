import unittest

import patterns

FESTIVALS = [
    "Lantern Tide Music Festival", "Lantern Coast Music Festival", "Lantern Coast Music Festival",
    "Lantern Tide Music Festival", "Lantern Coast Festival", "Lumen Tides Festival",
    "Lanternfall Music Festival", "Lantern Tide Music Festival",
]
BRIEF = "Name a new music festival."


def by_label(found):
    return {p["label"]: p["count"] for p in found}


class WordPatterns(unittest.TestCase):
    def test_counts_runs_that_share_a_word_not_total_uses(self):
        found = by_label(patterns.word_patterns(["Echo Echo Echo", "Echo Bay", "Plain Hill"], ""))
        self.assertEqual(found["echo"], 2)

    def test_groups_word_variants_into_one_family(self):
        found = by_label(patterns.word_patterns(FESTIVALS, BRIEF))
        self.assertEqual(found["lantern"], 7)
        self.assertEqual(found["tide"], 4)

    def test_groups_words_that_only_share_a_stem(self):
        found = patterns.word_patterns(["Ledgerly", "Ledgerlight", "Penny Pilot"], "")
        self.assertEqual(found[0]["count"], 2)
        self.assertEqual(found[0]["words"], ["ledgerlight", "ledgerly"])

    def test_ignores_words_taken_from_the_brief(self):
        labels = by_label(patterns.word_patterns(FESTIVALS, BRIEF))
        self.assertNotIn("festival", labels)
        self.assertNotIn("music", labels)

    def test_splits_camel_case(self):
        found = by_label(patterns.word_patterns(["PennyWise", "Penny Harbor"], ""))
        self.assertEqual(found["penny"], 2)

    def test_a_single_run_is_never_a_pattern(self):
        self.assertEqual(patterns.word_patterns(["Copper Kite", "Salt Drum", "Moss Bell"], ""), [])

    def test_unrelated_words_with_a_short_shared_start_stay_apart(self):
        self.assertFalse(patterns.same_family("paper", "paprika"))
        self.assertFalse(patterns.same_family("comet", "company"))

    def test_keeps_letters_outside_ascii(self):
        found = by_label(patterns.word_patterns(["Šuma Kafe", "Šuma Bar"], ""))
        self.assertEqual(found["šuma"], 2)


class ShapePatterns(unittest.TestCase):
    def test_finds_the_the_opening(self):
        found = by_label(patterns.shape_patterns(["The Paper Moths", "The Hollow Pines"], "name"))
        self.assertEqual(found['opens with "the"'], 2)

    def test_finds_the_ampersand_pair(self):
        found = by_label(patterns.shape_patterns(["Ember & Oak", "Bean and Bloom", "Kettle"], "name"))
        self.assertEqual(found["two things joined by &"], 2)

    def test_finds_text_habits(self):
        runs = ["Your money. Your rules. Your life!", "Budget better. Live better. Today!"]
        found = by_label(patterns.shape_patterns(runs, "text"))
        self.assertEqual(found["ends with an exclamation mark"], 2)
        self.assertEqual(found["three short beats"], 2)


class Compare(unittest.TestCase):
    def test_flags_a_candidate_that_uses_a_suspect_word(self):
        hits = patterns.compare("Lanternwood", FESTIVALS, BRIEF, "name")
        self.assertEqual([h["label"] for h in hits if h["type"] == "word"], ["lantern"])

    def test_clears_a_candidate_with_nothing_in_common(self):
        self.assertEqual(patterns.compare("Third Rail Weekend", FESTIVALS, BRIEF, "name"), [])


if __name__ == "__main__":
    unittest.main()
