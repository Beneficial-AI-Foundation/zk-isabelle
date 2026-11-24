"""Regression cases for the parsers of theory_graph.py (run by build.sh).

    python3 -m unittest discover -s docs/graph -p 'test_*.py'
"""

import os
import sys
import tempfile
import unittest
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from theory_graph import Graph, GraphError, parse_header  # noqa: E402


class Header(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse_header("theory X imports A B begin end", "X"), ["A", "B"])

    def test_comment_without_spaces(self):
        self.assertEqual(parse_header("theory Real(*comment*)imports Actual_Parent begin end", "Real"),
                         ["Actual_Parent"])

    def test_comment_marker_inside_a_cartouche(self):
        text = "section \\<open>The token (* starts a comment.\\<close>\ntheory X imports A begin"
        self.assertEqual(parse_header(text, "X"), ["A"])

    def test_decoy_header_inside_a_unicode_cartouche(self):
        text = "section ‹theory Decoy imports Main begin›\ntheory X imports B begin"
        self.assertEqual(parse_header(text, "X"), ["B"])

    def test_nested_comments(self):
        self.assertEqual(parse_header("(* a (* theory Y imports Z begin *) c *)\ntheory X imports A begin", "X"),
                         ["A"])

    def test_quoted_names_and_keywords(self):
        text = 'theory "X"\nimports "Lib.Lib" "$L4V_ARCH/Foo" Bar\nkeywords "foo" :: thy_decl\nbegin'
        self.assertEqual(parse_header(text, "X"), ["Lib.Lib", "$L4V_ARCH/Foo", "Bar"])

    def test_comment_marker_inside_a_string(self):
        self.assertEqual(parse_header('text "(*"\ntheory X imports A begin', "X"), ["A"])

    def test_no_imports(self):
        self.assertEqual(parse_header("theory X begin end", "X"), [])

    def test_wrong_name(self):
        with self.assertRaises(GraphError):
            parse_header("theory Y imports A begin", "X")

    def test_no_header(self):
        with self.assertRaises(GraphError):
            parse_header("text \\<open>nothing\\<close>", "X")

    def test_no_begin(self):
        with self.assertRaises(GraphError):
            parse_header("theory X imports A B", "X")

    def test_unterminated_comment(self):
        with self.assertRaises(GraphError):
            parse_header("(* theory X imports A begin", "X")


class Root(unittest.TestCase):
    def parse(self, text):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "ROOT"), "w") as f:
            f.write(text)
        g = Graph.__new__(Graph)
        g.isa, g.l4v, g.vars = d, d, {}
        g.sessions, g.dir_owner = {}, defaultdict(list)
        g.parse_root(os.path.join(d, "ROOT"))
        return g.sessions

    def test_quoted_section_words_and_global(self):
        s = self.parse('session Foo = HOL +\n  description "theories"\n  sessions "HOL-Library"\n'
                       '  theories\n    Bar (global)\n    "Baz"\n'
                       'session Qux in "q" = Foo +\n  description \\<open>about (* sessions\\<close>\n'
                       '  theories [condition = "X"] Skipped\n  theories Quux\n')
        self.assertEqual(s["Foo"]["parent"], "HOL")
        self.assertEqual(s["Foo"]["deps"], ["HOL-Library"])
        self.assertEqual(s["Foo"]["roots"], [dict(name="Bar", global_theory=True),
                                             dict(name="Baz", global_theory=False)])
        self.assertEqual(s["Qux"]["roots"], [dict(name="Quux", global_theory=False)])
        self.assertTrue(s["Qux"]["dirs"][0].endswith(os.sep + "q"))

    def test_session_without_parent(self):
        s = self.parse("session Pure =\n  description \\<open>The Pure logic\\<close>\n  theories Pure\n")
        self.assertIsNone(s["Pure"]["parent"])
        self.assertEqual(s["Pure"]["roots"], [dict(name="Pure", global_theory=False)])


if __name__ == "__main__":
    unittest.main()
