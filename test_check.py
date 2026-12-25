"""Run with python -m unittest -v in this directory."""
import unittest
from datetime import datetime
from decimal import Decimal
from itertools import permutations
from xml.etree import ElementTree as ET

from check import HERE, NS, TARGET, epoch_of, group, read_example, show_time


class TwoWorkbooks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = [HERE / n for n in ("A.xlsx", "B.xlsx")]
        cls.before = [p.read_bytes() for p in cls.files]
        cls.rows = [r for p in cls.files for r in read_example(p)]

    def test_no_write(self):
        group(self.rows)
        self.assertEqual(self.before, [p.read_bytes() for p in self.files])

    def test_systems(self):
        self.assertEqual([r.epoch for r in self.rows], [1900, 1900, 1904, 1904])
        for flag, system in (("false", 1900), ("0", 1900), ("1", 1904), ("true", 1904)):
            root = ET.Element(NS + "workbook")
            ET.SubElement(root, NS + "workbookPr", date1904=flag)
            self.assertEqual(epoch_of(root), system)

    def test_unknown_flag(self):
        root = ET.Element(NS + "workbook")
        self.assertEqual(epoch_of(root), 1900)
        prop = ET.SubElement(root, NS + "workbookPr")
        self.assertEqual(epoch_of(root), 1900)
        prop.set("date1904", "maybe")
        with self.assertRaises(ValueError):
            epoch_of(root)

    def test_equal_numbers_different_sessions(self):
        a, b = self.rows[0], self.rows[2]
        self.assertEqual(a.value, b.value)
        self.assertEqual(group([a, b]), {datetime(2022,12,26,18): 3, TARGET: 7})

    def test_different_numbers_one_session(self):
        a, b = self.rows[1:3]
        self.assertEqual(a.value - b.value, 1462)
        self.assertEqual(group([a, b]), {TARGET: 11})

    def test_total_alone_cannot_catch_the_error(self):
        correct = group(self.rows)
        wrong = group(self.rows, pretend_1900=True)
        self.assertEqual((sum(correct.values()), sum(wrong.values())), (16, 16))
        self.assertEqual((correct[TARGET], wrong[TARGET]), (11, 4))

    def test_all_orders(self):
        expected = {datetime(2022,12,26,18): 3, TARGET: 11, datetime(2026,12,28,12): 2}
        for order in permutations(self.rows):
            self.assertEqual(group(order), expected)

    def test_reject_out_of_scope_dates(self):
        for value in ("60", "44921.750001"):
            with self.assertRaises(ValueError):
                show_time(Decimal(value), 1900)
