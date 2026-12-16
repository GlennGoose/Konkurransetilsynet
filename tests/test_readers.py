"""Tests for data/readers.py: messy CSV input must be cleaned or give a clear error."""
import tempfile
import unittest
from pathlib import Path

from data.readers import clean_municipality, clean_number, read


class CleaningTests(unittest.TestCase):

    def test_decimal_comma_and_spaces(self):   # '1 250,5' is how Norwegian Excel writes 1250.5
        self.assertEqual(clean_number("1 250,5"), "1250.5")

    def test_plain_number_is_unchanged(self):
        self.assertEqual(clean_number("60.08648"), "60.08648")

    def test_text_is_not_a_number(self):
        with self.assertRaises(ValueError):
            clean_number("abc")

    def test_municipality_gets_leading_zero(self):   # Excel turns 0301 (Oslo) into 301
        self.assertEqual(clean_municipality("301"), "0301")

    def test_four_digit_municipality_is_unchanged(self):
            self.assertEqual(clean_municipality("0301"), "0301")

    def test_empty_municipality_stays_empty(self):   # some tenders have no municipality
        self.assertEqual(clean_municipality(""), "")


class ReadTests(unittest.TestCase):
    """Reads real CSV files from a temporary folder."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def write(self, name, text):
        (self.folder / name).write_text(text, encoding="utf-8-sig")

    def test_semicolon_file_with_messy_values(self):
        # Norwegian Excel saves CSV with ";" because "," is the decimal sign
        self.write("establishments.csv",
                   "year;est_id;orgnr;nace;municipality_no;lat;lon;employees\n"
                   "2023;1;100;42.110;301;59,91;10,75;1 250\n")
        row = read("establishments.csv", self.folder)[0]
        self.assertEqual(row["municipality_no"], "0301")
        self.assertEqual(row["lat"], "59.91")
        self.assertEqual(row["employees"], "1250")
        self.assertEqual(row["lon"], "10.75")

    def test_bad_number_names_file_line_and_column(self):
        self.write("accounts.csv", "year,orgnr,revenue\n2023,100,abc\n")
        with self.assertRaises(ValueError) as error:
            read("accounts.csv", self.folder)
        self.assertIn("accounts.csv, line 2", str(error.exception))
        self.assertIn("revenue", str(error.exception))

    def test_missing_column_is_named(self):
        self.write("units.csv", "year,orgnr\n2023,100\n")
        with self.assertRaises(ValueError) as error:
            read("units.csv", self.folder)
        self.assertIn("missing column(s) name", str(error.exception))

    def test_missing_file_is_named(self):
        with self.assertRaises(FileNotFoundError) as error:
            read("tenders.csv", self.folder)
        self.assertIn("tenders.csv", str(error.exception))


if __name__ == "__main__":
    unittest.main()