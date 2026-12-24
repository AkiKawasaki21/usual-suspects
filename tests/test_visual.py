import unittest

import visual

SLOP = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 600"><defs>
<linearGradient id="a"><stop stop-color="#2d1b69"/><stop stop-color="#7c3aed"/></linearGradient></defs>
<rect width="400" height="600" fill="url(#a)"/><circle cx="200" cy="300" r="100" fill="#ff9f43"/>
<text x="200" y="80" text-anchor="middle" font-family="Inter, sans-serif">SOLSTICE</text></svg>"""
PLAIN = '<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0h4" fill="#0a7d3c"/></svg>'


class Features(unittest.TestCase):
    def test_reads_colors_gradient_font_and_centering(self):
        found = visual.features(SLOP)
        for name in ("color: purple", "color: orange", "gradient fill", "font: inter", "centered text", "circle"):
            self.assertIn(name, found)

    def test_does_not_invent_features(self):
        self.assertEqual(visual.features(PLAIN), {"color: green"})

    def test_reads_css_from_a_web_page(self):
        page = ("<style>:root{--a:rgb(99, 102, 241)} h1{text-align:center;font-family:'Space Grotesk'}"
                ".c{border-radius:16px;box-shadow:0 1px 2px #000}</style>")
        found = visual.features(page)
        for name in ("color: indigo", "font: space grotesk", "centered text", "rounded corners", "drop shadow"):
            self.assertIn(name, found)

    def test_ignores_grays_and_ids_that_look_like_colors(self):
        self.assertEqual(visual.features('<a href="#face">x</a><style>p{color:#777}</style>'), set())


class Compare(unittest.TestCase):
    def test_same_look_is_flagged_and_other_look_is_not(self):
        self.assertTrue(visual.compare(SLOP, [SLOP, SLOP, SLOP])["same_look"])
        self.assertFalse(visual.compare(PLAIN, [SLOP, SLOP, SLOP])["same_look"])


if __name__ == "__main__":
    unittest.main()
