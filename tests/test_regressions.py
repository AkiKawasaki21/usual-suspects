"""One test per bug found in review, so none of them comes back."""
import os
import subprocess
import sys
import tempfile
import unicodedata
import unittest

import patterns
import sampler
import visual

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(ROOT, "scripts", "suspects.py")


class Families(unittest.TestCase):
    def test_unrelated_words_stay_apart(self):
        for a, b in (("content", "contest"), ("market", "marker"), ("planet", "plane"), ("intern", "internal"),
                     ("flower", "flow"), ("party", "part"), ("mark", "marketing")):
            self.assertFalse(patterns.same_family(a, b), f"{a} / {b}")

    def test_related_words_group(self):
        for a, b in (("box", "boxes"), ("berry", "berries"), ("echo", "echoes"), ("shoe", "shoes"),
                     ("moon", "moonlight"), ("glow", "glowing"), ("ledger", "ledgerly"),
                     ("ledgerly", "ledgerlight"), ("lanternfall", "lanternwood")):
            self.assertTrue(patterns.same_family(a, b), f"{a} / {b}")


class Languages(unittest.TestCase):
    def test_words_keep_their_vowel_signs(self):
        self.assertEqual(patterns.words("काली चाय"), ["काली", "चाय"])
        self.assertEqual(patterns.words("ร้านกาแฟ"), ["ร้านกาแฟ"])

    def test_two_character_words_count_outside_latin(self):
        found = patterns.word_patterns(["晨光", "晨光"], "")
        self.assertEqual([p["label"] for p in found], ["晨光"])

    def test_composed_and_decomposed_letters_match(self):
        self.assertEqual(patterns.words(unicodedata.normalize("NFD", "Café")), ["café"])


class Colors(unittest.TestCase):
    def test_every_way_to_write_purple(self):
        for css in ("background:purple", "color:hsl(270 80% 50%)", "color:hsl(270, 80%, 50%)", "color:#7c3aed",
                    "color:oklch(60% .2 300)", "background:rgb(50%,0%,100%)", "--brand: rebeccapurple"):
            self.assertIn("color: purple", visual.features(f"<style>a{{{css}}}</style>"), css)
            self.assertIn("color: purple", visual.features(f'<p style="{css}">x</p>'), css)
        self.assertIn("color: purple", visual.features('<rect fill="rebeccapurple"/>'))

    def test_words_in_the_text_are_not_colors(self):
        self.assertEqual(visual.features("<p>Order #123, issue #bad #cafe, a purple circle</p>"), set())


class Fonts(unittest.TestCase):
    def test_reads_shorthand_entities_and_important(self):
        self.assertIn("font: inter", visual.features("<style>a{font: 16px/1.5 'Inter', sans-serif}</style>"))
        self.assertEqual(visual.features('<text font-family="&quot;Space Grotesk&quot;, serif"/>'),
                         {"font: space grotesk"})
        self.assertEqual(visual.features("<style>a{font-family: sans-serif !important}</style>"), set())


class Marks(unittest.TestCase):
    def test_none_means_none(self):
        self.assertEqual(visual.features("<style>a{box-shadow: none;border-radius: 0}</style>"), set())
        self.assertEqual(visual.features('<b class="shadow-none drop-shadow-none rounded-none">x</b>'), set())

    def test_utility_classes(self):
        found = visual.features('<b class="shadow md:rounded-xl text-center bg-violet-600">x</b>')
        self.assertEqual(found, {"drop shadow", "rounded corners", "centered text", "color: purple"})

    def test_one_shared_mark_is_not_the_same_look(self):
        circle = "<svg><circle r='1'/></svg>"
        self.assertFalse(visual.compare(circle, [circle, circle])["same_look"])


class Cleaning(unittest.TestCase):
    def test_finds_the_name_in_a_chatty_reply(self):
        for reply in ("Sure! Here's a name:\n\nLantern Vale", "**Lantern Vale** - a warm name", "# Lantern Vale",
                      "Name: Lantern Vale", "- Lantern Vale", "1. Lantern Vale"):
            self.assertEqual(sampler.clean(reply, "name"), "Lantern Vale", reply)

    def test_finds_code_with_talk_around_it(self):
        self.assertEqual(sampler.clean("Here you go:\n```svg\n<svg/>\n```\nEnjoy!", "visual"), "<svg/>")


class Commands(unittest.TestCase):
    def test_built_in_runners_never_put_the_brief_on_the_command_line(self):
        for runner in sampler.RUNNERS:
            self.assertFalse([p for p in sampler.template(runner, "", "") if "{prompt}" in p])

    def test_model_cannot_be_an_option(self):
        with self.assertRaises(sampler.SampleError):
            sampler.template("codex", "--dangerous", "")


class Store(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = os.path.join(self.tmp.name, "lineups")
        os.mkdir(self.folder)
        self.calls = os.path.join(self.tmp.name, "calls")
        os.mkdir(self.calls)
        fake = os.path.join(self.tmp.name, "fake.py")
        with open(fake, "w", encoding="utf-8") as f:
            f.write(f"import tempfile; tempfile.mkstemp(dir={self.calls!r}); print('Copper Kite')")
        self.cmd = f'"{sys.executable}" "{fake}" {{prompt}}'

    def run_cli(self, *args, stdin=""):
        env = {**os.environ, "USUAL_SUSPECTS_HOME": self.tmp.name}
        return subprocess.run([sys.executable, CLI, *args], capture_output=True, text=True,
                              encoding="utf-8", env=env, input=stdin)

    def test_one_broken_file_does_not_break_the_rest(self):
        for name, body in (("bad.json", "{"), ("deep.json", "[" * 200000)):
            with open(os.path.join(self.folder, name), "w", encoding="utf-8") as f:
                f.write(body)
        out = self.run_cli("find", "Name my coffee shop")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("skipped", out.stderr)
        self.assertEqual(self.run_cli("show", "deep").returncode, 2)

    def test_a_bad_id_is_refused_before_any_run(self):
        out = self.run_cli("sample", "Name a kite.", "--n", "2", "--cmd", self.cmd, "--id", "Bad_ID")
        self.assertEqual(out.returncode, 2)
        self.assertEqual(os.listdir(self.calls), [])

    def test_any_brief_gets_a_usable_id(self):
        for brief in ("Name a café", "Назови кофейню", "Give me a name"):
            out = self.run_cli("sample", brief, "--n", "2", "--cmd", self.cmd)
            self.assertEqual(out.returncode, 0, brief + out.stderr)
        self.assertEqual(len(os.listdir(self.folder)), 3)

    def test_an_existing_lineup_is_kept_unless_forced(self):
        first = ("sample", "Name a kite.", "--n", "2", "--cmd", self.cmd, "--id", "kite")
        self.assertEqual(self.run_cli(*first).returncode, 0)
        self.assertEqual(self.run_cli(*first).returncode, 2)
        self.assertEqual(self.run_cli(*first, "--force").returncode, 0)
        self.assertEqual(len(os.listdir(self.calls)), 4)

    def test_find_does_not_offer_names_for_a_tagline(self):
        self.assertEqual(self.run_cli("find", "Write a tagline for a coffee shop").returncode, 3)
        self.assertEqual(self.run_cli("find", "Something for a coffee shop", "--kind", "text").returncode, 3)

    def test_nothing_to_compare_is_not_clear(self):
        self.assertEqual(self.run_cli("check", "coffee-shop-name", "!!!").returncode, 4)
        self.run_cli("add", "Name a cat.", "--id", "cat", "--model", "t", stdin="Moss\nBiscuit\n")
        self.assertEqual(self.run_cli("check", "cat", "Kettle").returncode, 4)


if __name__ == "__main__":
    unittest.main()
