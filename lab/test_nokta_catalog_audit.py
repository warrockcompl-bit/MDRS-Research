import unittest
from nokta_catalog_audit import parse_catalog

class CatalogTests(unittest.TestCase):
    def test_score(self):
        self.assertEqual(parse_catalog('no;\nv1.01;\nv1.02;')['versions'], ['v1.01','v1.02'])
    def test_legend(self):
        self.assertEqual(len(parse_catalog('no; v1.09; v1.11; v1.13; v1.15; v1.17;')['versions']), 5)
    def test_preserve_literal(self):
        self.assertEqual(parse_catalog('no;v1.01;')['other_tokens'], ['no'])
    def test_no_versions(self):
        with self.assertRaises(ValueError): parse_catalog('no;')
    def test_html(self):
        with self.assertRaises(ValueError): parse_catalog('<html>403</html>;')
    def test_duplicate(self):
        with self.assertRaises(ValueError): parse_catalog('v1.01;v1.01;')
    def test_missing_terminator(self):
        with self.assertRaises(ValueError): parse_catalog('v1.01')
    def test_empty_token(self):
        with self.assertRaises(ValueError): parse_catalog('v1.01;;')
    def test_unknown(self):
        with self.assertRaises(ValueError): parse_catalog('v1.01;https://example.com/a;')
    def test_length(self):
        with self.assertRaises(ValueError): parse_catalog(' '*65536+'v1.01;')
