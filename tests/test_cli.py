import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import sampler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(ROOT, "scripts", "suspects.py")
FAKE = "import sys; print('Lantern ' + ('Tide' if len(sys.argv[1]) else ''))"


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fake = os.path.join(self.tmp.name, "fake model.py")
        with open(self.fake, "w", encoding="utf-8") as f:
            f.write(FAKE)

    def run_cli(self, *args, stdin=""):
        env = {**os.environ, "USUAL_SUSPECTS_HOME": os.path.join(self.tmp.name, "home")}
        return subprocess.run([sys.executable, CLI, *args], capture_output=True, text=True,
                              encoding="utf-8", env=env, input=stdin)

    def test_check_fails_on_a_suspect_and_passes_on_a_fresh_name(self):
        bad = self.run_cli("check", "music-festival-name", "Lantern Bay")
        self.assertEqual(bad.returncode, 1, bad.stderr)
        self.assertIn("7 of 8", bad.stdout)
        good = self.run_cli("check", "music-festival-name", "Third Rail Weekend")
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)

    def test_find_matches_a_longer_brief_in_the_users_own_words(self):
        out = self.run_cli("find", "I need a name for my coffee shop in Belgrade")
        self.assertIn("coffee-shop-name", out.stdout)

    def test_find_says_so_when_nothing_matches(self):
        out = self.run_cli("find", "Slogan for a submarine repair yard")
        self.assertEqual(out.returncode, 3)
        self.assertIn("no lineup", out.stdout)

    def test_sample_saves_a_lineup_that_check_can_use(self):
        cmd = f'"{sys.executable}" "{self.fake}" {{prompt}}'
        made = self.run_cli("sample", "Name a night market.", "--n", "3", "--cmd", cmd, "--id", "night-market")
        self.assertEqual(made.returncode, 0, made.stderr)
        self.assertEqual(self.run_cli("check", "night-market", "Lantern Row").returncode, 1)

    def test_sample_never_passes_the_brief_through_a_shell(self):
        marker = os.path.join(self.tmp.name, "owned")
        cmd = f'"{sys.executable}" "{self.fake}" {{prompt}}'
        self.run_cli("sample", f"Name; touch '{marker}' $(touch '{marker}')", "--n", "2", "--cmd", cmd, "--id", "x1")
        self.assertFalse(os.path.exists(marker))

    def test_sample_reports_failed_runs_and_saves_nothing_when_all_fail(self):
        cmd = f'"{sys.executable}" -c "import sys; sys.exit(\'not signed in\')" {{prompt}}'
        out = self.run_cli("sample", "Name a boat.", "--n", "2", "--cmd", cmd, "--id", "boat")
        self.assertEqual(out.returncode, 2)
        self.assertIn("not signed in", out.stderr)
        self.assertEqual(self.run_cli("show", "boat").returncode, 2)

    @unittest.skipIf(os.name == "nt", "uses shell scripts as stand-ins")
    def test_sample_moves_on_when_the_first_command_is_signed_out(self):
        folder = os.path.join(self.tmp.name, "bin")
        os.mkdir(folder)
        for name, body in (("claude", "echo signed out >&2; exit 1"), ("codex", "echo Copper Kite")):
            path = os.path.join(folder, name)
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"#!/bin/sh\n{body}\n")
            os.chmod(path, 0o755)
        with mock.patch.dict(os.environ, {"PATH": f"{folder}{os.pathsep}/bin{os.pathsep}/usr/bin"}):
            out = self.run_cli("sample", "Name a kite.", "--n", "2", "--id", "kite")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("codex", out.stdout)
        self.assertIn("signed out", out.stderr)

    def test_add_reads_samples_from_stdin(self):
        out = self.run_cli("add", "Name a cat.", "--id", "cat", "--model", "test", stdin="Luna\nLuna\nMilo\n")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("2 of 3", self.run_cli("show", "cat").stdout)

    def test_ids_cannot_leave_the_lineup_folder(self):
        out = self.run_cli("add", "Name a cat.", "--id", "../../evil", "--model", "t", stdin="A\nB\n")
        self.assertEqual(out.returncode, 2)

    def test_shipped_lineups_are_valid(self):
        out = self.run_cli("validate")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_validate_rejects_a_broken_lineup(self):
        path = os.path.join(self.tmp.name, "broken.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"id": "broken", "samples": ["one"]}, f)
        out = self.run_cli("validate", path)
        self.assertEqual(out.returncode, 1)
        self.assertIn("brief", out.stdout)


class Template(unittest.TestCase):
    def test_model_goes_right_after_the_command(self):
        parts = sampler.template("codex", "some-model", "")
        self.assertEqual(parts[:4], ["codex", "exec", "--model", "some-model"])
        self.assertEqual(sampler.template("claude", "", "")[:2], ["claude", "-p"])

    def test_custom_command_needs_a_place_for_the_prompt(self):
        with self.assertRaises(sampler.SampleError):
            sampler.template("", "", "mytool --fast")

    def test_clean_strips_code_fences_and_name_decoration(self):
        self.assertEqual(sampler.clean('**"Kettle"**\n', "name"), "Kettle")
        self.assertEqual(sampler.clean("```svg\n<svg/>\n```", "visual"), "<svg/>")


if __name__ == "__main__":
    unittest.main()
